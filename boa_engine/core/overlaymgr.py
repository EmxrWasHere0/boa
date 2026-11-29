from collections import deque, Counter
from dataclasses import replace
import pygame
from .ui.popup import Popup
from .ui.toast import Toast
from .ui.theme import OverlayTheme
from .ui.hud import HUDManager


class OverlayManager:
    def __init__(self, manager):
        self.manager = manager
        self.theme = OverlayTheme()
        self.popups = deque()
        self.toasts = []
        self.hud = HUDManager(self)

    @property
    def active_popup(self):
        return self.popups[0] if self.popups else None

    @property
    def paused(self):
        return bool(self.active_popup and self.active_popup.pause_scene)

    def set_theme(self, **kwargs):
        theme = replace(self.theme, **kwargs)
        if theme.animation_duration < 0 or theme.border_radius < 0:
            raise ValueError("Invalid theme dimensions")
        for color in (theme.accent, theme.background, theme.text_color):
            pygame.Color(color)
        self.theme = theme

    def popup(self, title, message, buttons=None, pause_scene=True):
        obj = Popup(title, message, buttons, pause_scene)
        self.popups.append(obj)
        self.manager.events.post("popup.opened", popup=obj)
        return obj

    def toast(self, title, message="", **kwargs):
        obj = Toast(title, message, **kwargs)
        self.toasts.append(obj)
        return obj

    def close_popup(self):
        obj = self.popups.popleft() if self.popups else None
        if obj is not None:
            self.manager.events.post("popup.closed", popup=obj)
        return obj

    def _activate(self, index):
        obj = self.close_popup()
        callback = obj.buttons[index][1]
        if callback is not None:
            callback()

    def handle_event(self, event):
        if self.hud.handle_event(event):
            return True
        obj = self.active_popup
        if obj is None:
            return False
        delta = 0
        activate = cancel = False
        if event.type == pygame.KEYDOWN and not getattr(event, "repeat", False):
            if event.key in (pygame.K_UP, pygame.K_LEFT):
                delta = -1
            elif event.key in (pygame.K_DOWN, pygame.K_RIGHT, pygame.K_TAB):
                delta = 1
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                activate = True
            elif event.key == pygame.K_ESCAPE:
                cancel = True
        elif event.type == pygame.CONTROLLERBUTTONDOWN:
            scene = self.manager.active_scene
            if scene is not None:
                inp = scene.input
                cid = getattr(event, "instance_id", getattr(event, "which", None))
                if cid in inp.controller_manager.get_all_controllers():
                    pressed = lambda key: inp.just_controller_pressed(key, event, cid)
                    if pressed("A"):
                        activate = True
                    elif pressed("B"):
                        cancel = True
                    elif pressed("DPAD_UP") or pressed("DPAD_LEFT"):
                        delta = -1
                    elif pressed("DPAD_DOWN") or pressed("DPAD_RIGHT"):
                        delta = 1
        elif event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            graphics = self.manager.graphics
            if graphics is None and self.manager.active_scene is not None:
                graphics = self.manager.active_scene._get_graphics()
            if graphics is not None:
                pos = graphics.screen_to_virtual(event.pos)
                _, buttons, _, _ = obj.layout(graphics.virtual_size)
                for i, rect in enumerate(buttons):
                    if pos is not None and rect.collidepoint(pos):
                        obj.selected = i
                        activate = (
                            event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                        )
                        break
        if cancel:
            self.close_popup()
        elif activate:
            self._activate(obj.selected)
        elif delta:
            obj.selected = (obj.selected + delta) % len(obj.buttons)
        return True

    def update(self, dt):
        dt = max(0, dt)
        self.hud.update(dt)
        if self.active_popup:
            self.active_popup.elapsed += dt
        for toast in self.toasts:
            toast.elapsed += dt
        self.toasts[:] = [t for t in self.toasts if t.elapsed < t.duration]

    def render(self, surface):
        if self.active_popup:
            self.active_popup.render(surface, self.theme)
        counts = Counter()
        for toast in self.toasts:
            toast.render(surface, self.theme, counts[toast.position])
            counts[toast.position] += 1
        self.hud.render(surface)
