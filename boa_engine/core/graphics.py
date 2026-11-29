from .eventbus import publish
import pygame

from pygame._sdl2.video import Window, Renderer, Texture
from .profiler import Profiler
from .texturecache import TextureCache


class GraphicsLibrary:
    def __init__(
        self,
        title="BOA Engine",
        virtual_size=(1280, 720),
        window_size=(1280, 720),
        vsync=True,
        accelerated=True,
        fullscreen=False,
    ):
        self.profiler = Profiler()
        self.virtual_size = virtual_size
        self.vsync = vsync
        self.accelerated = accelerated
        self.fullscreen = fullscreen

        self.window = Window(
            title=title,
            size=window_size,
            resizable=True,
        )

        self.renderer = Renderer(
            self.window,
            accelerated=accelerated,
            vsync=vsync,
        )

        self.textures = TextureCache(self.renderer)
        self._gpu_draws = []
        self._composition = None
        self._canvas_upload_pending = False
        self.adaptive_fps = None
        self.fps_target = 0
        self._activity = 0.0
        self.canvas = pygame.Surface(
            virtual_size,
            flags=pygame.SRCALPHA,
            depth=32,
        )

        self.texture = Texture(
            self.renderer,
            virtual_size,
            streaming=True,
        )

        self.scale = 1.0
        self.offset = (0, 0)
        self.viewport = pygame.Rect(
            (0, 0),
            window_size,
        )

        if fullscreen:
            self.set_fullscreen(True)

        self.update_viewport()

    # ---------------- DISPLAY ----------------

    @staticmethod
    def get_desktop_resolution():
        return pygame.display.get_desktop_sizes()[0]

    def get_window_size(self):
        return self.window.size

    def set_window_size(self, width, height):
        self.window.size = (width, height)
        self.update_viewport()

    def set_fullscreen(self, enabled=True):
        if enabled:
            self.window.set_fullscreen(True)
        else:
            self.window.set_windowed()

        self.fullscreen = enabled
        self.update_viewport()
        publish(self, "window.fullscreen", enabled=enabled)

    def is_aspect_ratio(self, size, ratio=(16, 9), tolerance=0.01):
        width, height = size

        if height <= 0:
            return False

        actual = width / height
        expected = ratio[0] / ratio[1]

        return abs(actual - expected) <= tolerance

    def should_suggest_fullscreen(self, ratio=(16, 9)):
        window_size = self.get_window_size()
        monitor_size = self.get_desktop_resolution()

        window_matches = self.is_aspect_ratio(window_size, ratio)
        monitor_matches = self.is_aspect_ratio(monitor_size, ratio)

        return not self.fullscreen and not window_matches and monitor_matches

    def check_aspect_ratio(self, ratio=(16, 9)):
        should_warn = self.should_suggest_fullscreen(ratio)

        if should_warn and not getattr(self, "_fullscreen_warning_shown", False):
            print("[BOA] Your window is not 16:9. Press F11 to enter fullscreen mode.")

        self._fullscreen_warning_shown = should_warn

        return should_warn

    # ---------------- SCALING ----------------

    def update_viewport(self):
        screen_w, screen_h = self.renderer.logical_size
        if screen_w <= 0 or screen_h <= 0:
            screen_w, screen_h = self.window.size

        virtual_w, virtual_h = self.virtual_size

        self.scale = min(
            screen_w / virtual_w,
            screen_h / virtual_h,
        )

        scaled_w = round(virtual_w * self.scale)
        scaled_h = round(virtual_h * self.scale)

        offset_x = (screen_w - scaled_w) // 2
        offset_y = (screen_h - scaled_h) // 2

        self.offset = (offset_x, offset_y)

        self.viewport = pygame.Rect(
            offset_x,
            offset_y,
            scaled_w,
            scaled_h,
        )

    # ---------------- RENDERING ----------------

    def clear(self, color=(0, 0, 0)):
        self.canvas.fill(color)

    def set_adaptive_fps(self, idle=30, active=60, maximum=120):
        if not 0 < idle <= active <= maximum:
            raise ValueError("Expected 0 < idle <= active <= maximum")
        self.adaptive_fps = (idle, active, maximum)

    def disable_adaptive_fps(self):
        self.adaptive_fps = None

    def frame_limit(self, manager, fixed, dt=0.0, changed=False):
        self._activity = max(0.0, self._activity - dt)
        if self.adaptive_fps is None:
            self.fps_target = fixed
        else:
            idle, active, maximum = self.adaptive_fps
            scene = manager.active_scene
            busy = manager.transition is not None or manager.loading_job is not None
            continuous = scene is not None and scene.render_mode == "continuous"
            target = maximum if busy else active if continuous or changed or self._activity else idle
            self.fps_target = min(fixed, target) if fixed else target
        return self.fps_target

    def draw_texture(self, key, surface, rect):
        """Queue a GPU overlay in virtual coordinates for this frame only."""
        self._gpu_draws.append((key, surface, pygame.Rect(rect)))

    def present(self, *, upload=True):
        with self.profiler.measure("Viewport"):
            self.update_viewport()
        self._canvas_upload_pending |= upload
        if self._canvas_upload_pending and self._composition is None:
            with self.profiler.measure("Texture upload"):
                self.texture.update(self.canvas)
                self._canvas_upload_pending = False
        with self.profiler.measure("GPU submit"):
            self.renderer.draw_color = (0, 0, 0, 255)
            self.renderer.clear()
            if self._composition is None:
                self.renderer.blit(self.texture, dest=self.viewport)
            else:
                color, commands = self._composition
                self.renderer.draw_color = (*color[:3], 255)
                self.renderer.fill_rect(self.viewport)
                for key, image, rect in commands:
                    texture = self.textures.get(key, image)
                    dest = pygame.Rect(tuple(round(v) for v in self.virtual_to_screen(rect.topleft)), (round(rect.width*self.scale), round(rect.height*self.scale)))
                    self.renderer.blit(texture, dest=dest)
            draws, self._gpu_draws = self._gpu_draws, []
            for key, surface, rect in draws:
                with self.profiler.measure("GPU texture cache"):
                    texture = self.textures.get(key, surface)
                dest = pygame.Rect(tuple(round(v) for v in self.virtual_to_screen(rect.topleft)), (round(rect.width*self.scale), round(rect.height*self.scale)))
                self.renderer.blit(texture, dest=dest)
        with self.profiler.measure("Present / VSync"):
            self.renderer.present()

    # ---------------- COORDINATES ----------------

    def screen_to_virtual(self, pos):
        if not self.viewport.collidepoint(pos):
            return None

        x = (pos[0] - self.offset[0]) * self.virtual_size[0] / self.viewport.width
        y = (pos[1] - self.offset[1]) * self.virtual_size[1] / self.viewport.height

        return x, y

    def virtual_to_screen(self, pos):
        x = self.offset[0] + pos[0] * self.scale
        y = self.offset[1] + pos[1] * self.scale

        return x, y

    # ---------------- OBJECT PLACEMENT ----------------

    def place(
        self,
        size,
        anchor="center",
        margin=(0, 0),
    ):
        rect = pygame.Rect((0, 0), size)

        screen = pygame.Rect(
            (0, 0),
            self.virtual_size,
        )

        anchors = {
            "center": screen.center,
            "topleft": screen.topleft,
            "topright": screen.topright,
            "bottomleft": screen.bottomleft,
            "bottomright": screen.bottomright,
            "midtop": screen.midtop,
            "midbottom": screen.midbottom,
            "midleft": screen.midleft,
            "midright": screen.midright,
        }

        if anchor not in anchors:
            raise ValueError(f"Unknown anchor: {anchor}")

        setattr(rect, anchor, anchors[anchor])

        rect.move_ip(*margin)

        return rect

    # ---------------- EVENT HANDLER ----------------
    def handle_event(self, event):
        if event.type in (pygame.KEYDOWN, pygame.KEYUP, pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.JOYAXISMOTION, pygame.JOYBUTTONDOWN, pygame.JOYBUTTONUP):
            self._activity = 0.35
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_F11:
                self.set_fullscreen(not self.fullscreen)
                self.check_aspect_ratio()
                return True

        if event.type in (
            pygame.WINDOWRESIZED,
            pygame.WINDOWSIZECHANGED,
        ):
            self.update_viewport()
            publish(self, "window.resized", size=self.get_window_size())
            self.check_aspect_ratio()
            return True

        return False

    # ---------------- CLEANUP ----------------

    def quit(self):
        self._composition = None
        self._canvas_upload_pending = False
        self._gpu_draws.clear()
        self.textures.clear()
        self.textures.renderer = None
        self.texture = None
        self.renderer = None
        self.window = None
