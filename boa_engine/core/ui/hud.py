"""Persistent, non-modal HUD and unified diagnostics."""

from collections import deque
import platform
from time import monotonic
from ..version import __version__
from contextlib import nullcontext
import pygame
from .cache import load_font, _image, load_font_file, load_system_font

try:
    import psutil
except ImportError:
    psutil = None

SECTIONS = (
    "performance",
    "system",
    "graphics",
    "scene",
    "input",
    "overlay",
    "cache",
    "graphs",
    "engine",
    "profiler",
    "assets",
    "audio",
    "events",
    "mods",
    "plugins",
)


class HUDItem:
    def __init__(
        self,
        text="",
        anchor="topleft",
        margin=(15, 15),
        font_size=24,
        color="#ffffff",
        background="#000000",
        opacity=0.8,
        refresh_rate=0.25,
        font=None,
        system_font=False,
        visible=True,
        render=None,
        auto_scale=False,
        min_font_size=12,
        max_columns=2,
        compact=False,
    ):
        self.text, self.anchor, self.margin = text, anchor, margin
        self.font_size, self.font, self.system_font = font_size, font, system_font
        self.color, self.background = color, background
        self.opacity = max(0, min(1, opacity))
        self.refresh_rate = max(0, refresh_rate)
        self.visible, self.callback = visible, render
        self.elapsed, self.image = 0, None
        self.cache_unchanged = False
        self._last_value = None
        self.auto_scale = auto_scale
        self.min_font_size = max(1, min(font_size, min_font_size))
        self.max_columns = max(1, int(max_columns))
        self.compact = compact
        self.bounds = None
        self.revision = 0
        self._rows = {}
        self._style = None

    def update(self, dt):
        self.elapsed += dt
        if not self.visible or self.callback:
            return
        if self.image is not None and self.elapsed < self.refresh_rate:
            return
        self.elapsed = 0
        value = self.text() if callable(self.text) else self.text
        style = (self.font, self.font_size, self.system_font, str(self.color),
                 str(self.background), self.opacity, self.bounds, self.compact,
                 self.auto_scale, self.min_font_size, self.max_columns)
        if self.image is not None and value == self._last_value and style == self._style and self.cache_unchanged:
            return
        if style != self._style:
            self._rows.clear()
        self._last_value, self._style = value, style
        texts = str(value).split("\n")
        pad = 4 if self.compact else 8
        size = self.font_size
        limit = self.bounds if self.auto_scale else None
        while True:
            font = load_font(self.font, size, system=self.system_font)
            step = max(font.get_height(), font.get_linesize() - (2 if self.compact else 0))
            widths = [font.size(t)[0] for t in texts]
            for columns in range(1, self.max_columns + 1 if limit else 2):
                count = (len(texts) + columns - 1) // columns
                col_widths = [max(widths[i:i+count]) for i in range(0, len(texts), count)]
                w = sum(col_widths) + pad * (len(col_widths) + 1)
                h = count * step + 2 * pad
                if not limit or (w <= limit[0] and h <= limit[1]):
                    break
            if not limit or (w <= limit[0] and h <= limit[1]) or size <= self.min_font_size:
                break
            size -= 1
        # Keep only current rows, rather than accumulating changing metrics.
        rows = {}
        for t in texts:
            key = (size, t)
            if key not in rows:
                rows[key] = self._rows.get(key)
                if rows[key] is None:
                    rows[key] = font.render(t, True, self.color)
        self._rows = rows
        # Reuse backing surface; revision participates in dirty-frame signature.
        dims = (max(1, w), max(1, h))
        if limit:
            dims = (min(dims[0], limit[0]), min(dims[1], limit[1]))
        if self.image is None or self.image.get_size() != dims:
            self.image = pygame.Surface(dims, pygame.SRCALPHA)
        c = pygame.Color(self.background) if self.background is not None else pygame.Color(0, 0, 0, 0)
        if self.background is not None:
            c.a = round(255 * self.opacity)
        self.image.fill(c)
        x = pad
        for j, cw in enumerate(col_widths):
            for i, t in enumerate(texts[j*count:(j+1)*count]):
                self.image.blit(rows[(size, t)], (x, pad + i * step))
            x += cw + pad
        self.revision += 1

    def render(self, surface):
        if not self.visible:
            return
        if self.callback:
            self.callback(surface)
            return
        if self.image is None:
            return
        rect = self.image.get_rect()
        setattr(rect, self.anchor, getattr(surface.get_rect(), self.anchor))
        rect.move_ip(*self.margin)
        if self.auto_scale:
            rect.clamp_ip(surface.get_rect())
        surface.blit(self.image, rect)


class HUDManager:
    def __init__(self, overlay):
        self.overlay = overlay
        self.items = {}
        self.history = deque(maxlen=120)
        self.clock = None
        self.toggle_key = "F3"
        self.toggle_controller = None
        self.minimal_key = "F4"
        self.sections = SECTIONS
        self._system_sample = None
        self._system_at = float("-inf")
        self.system_refresh_rate = 1.0
        self.process = psutil.Process() if psutil else None
        if self.process:
            self.process.cpu_percent(None)

    def add(self, name, **kwargs):
        if name in self.items:
            raise ValueError(f"Duplicate HUD: {name}")
        item = HUDItem(**kwargs)
        self.items[name] = item
        return item

    def get(self, name):
        return self.items.get(name)

    def remove(self, name):
        return self.items.pop(name, None)

    def show(self, name):
        self.items[name].visible = True
        self.items[name].image = None

    def hide(self, name):
        self.items[name].visible = False
        if name in ("debug", "__debug_fps__"):
            self.items[name].image = None
            self.items[name]._rows.clear()
            self._system_sample = None

    def toggle(self, name):
        if self.items[name].visible:
            self.hide(name)
        else:
            self.show(name)

    @property
    def debug_mode(self):
        for name, mode in (("debug", "full"), ("__debug_fps__", "minimal")):
            item = self.get(name)
            if item is not None and item.visible:
                return mode
        return "off"

    def set_debug_mode(self, mode):
        if mode not in ("off", "minimal", "full"):
            raise ValueError("Unknown debug mode")
        for name, target in (("debug", "full"), ("__debug_fps__", "minimal")):
            item = self.get(name)
            if item is not None and item.visible != (mode == target):
                if mode == target:
                    self.show(name)
                else:
                    self.hide(name)

    def enable_debug(
        self,
        clock=None,
        sections="all",
        toggle_key="F3",
        toggle_controller=None,
        *,
        minimal_key="F4",
        default_mode="off",
        minimal_font_size=16,
        minimal_refresh_rate=0.5,
        system_refresh_rate=1.0,
        **kwargs,
    ):
        if default_mode not in ("off", "minimal", "full"):
            raise ValueError("Unknown debug mode")
        selected = (
            SECTIONS
            if sections == "all"
            else ((sections,) if isinstance(sections, str) else tuple(sections))
        )
        if set(selected) - set(SECTIONS):
            raise ValueError("Unknown debug section")
        self.clock, self.toggle_key = clock, toggle_key
        self.toggle_controller, self.minimal_key = toggle_controller, minimal_key
        self.sections = selected
        self.system_refresh_rate = max(0.1, system_refresh_rate)
        self._system_sample = None
        self.remove("debug")
        self.remove("__debug_fps__")
        # Legacy explicit visible setting overrides the initial mode.
        if "visible" in kwargs:
            default_mode = "full" if kwargs.pop("visible") else "off"
        kwargs.setdefault("color", "#55ff88")
        kwargs.setdefault("auto_scale", True)
        kwargs.setdefault("compact", True)
        full = self.add("debug", text=self.debug_text, visible=False, **kwargs)
        full.cache_unchanged = True
        minimal = {
            k: kwargs[k]
            for k in (
                "anchor",
                "margin",
                "color",
                "background",
                "opacity",
                "font",
                "system_font",
            )
            if k in kwargs
        }
        fps_item = self.add(
            "__debug_fps__",
            text=self.fps_text,
            visible=False,
            font_size=minimal_font_size,
            refresh_rate=minimal_refresh_rate,
            **minimal,
        )
        fps_item.cache_unchanged = True
        self.set_debug_mode(default_mode)
        return full

    def fps_text(self):
        avg = sum(self.history) / len(self.history) if self.history else 0
        fps = (
            self.clock.get_fps() if self.clock is not None else (1 / avg if avg else 0)
        )
        return f"{fps:.0f} FPS"

    def handle_event(self, event):
        if "debug" not in self.items:
            return False
        scene = self.overlay.manager.active_scene
        input_manager = getattr(scene, "input", None)

        def pressed(key):
            if (
                key is None
                or event.type != pygame.KEYDOWN
                or getattr(event, "repeat", False)
            ):
                return False
            if isinstance(key, int):
                return event.key == key
            return input_manager is not None and input_manager.just_pressed(key, event)

        controller = (
            input_manager is not None
            and self.toggle_controller is not None
            and input_manager.just_controller_pressed(self.toggle_controller, event)
        )
        if pressed(self.toggle_key) or controller:
            self.set_debug_mode("off" if self.debug_mode == "full" else "full")
            return True
        if pressed(self.minimal_key):
            self.set_debug_mode("off" if self.debug_mode == "minimal" else "minimal")
            return True
        return False

    def update(self, dt):
        if "debug" in self.items and dt > 0:
            self.history.append(dt)
        profiler = getattr(self.overlay.manager.graphics, "profiler", None)
        with profiler.measure("HUD update") if profiler else nullcontext():
            for item in list(self.items.values()):
                if item.visible and item.auto_scale:
                    vw, vh = getattr(self.overlay.manager.graphics, "virtual_size", (1280, 720))
                    bounds = (max(1, vw - 2 * abs(item.margin[0])), max(1, vh - 2 * abs(item.margin[1])))
                    if bounds != item.bounds:
                        item.bounds = bounds
                        item.elapsed = item.refresh_rate
                if item.visible:
                    item.update(dt)

    def debug_text(self):
        m = self.overlay.manager
        g = m.graphics
        scene = m.active_scene
        history = self.history
        avg = sum(history) / len(history) if history else 0
        fps = self.clock.get_fps() if self.clock else (1 / avg if avg else 0)
        out = [f"BOA ENGINE {__version__}"]
        for section in self.sections:
            if section == "performance":
                out += [
                    f"FPS: {fps:.1f}",
                    f"Frame time: {(history[-1] if history else 0) * 1000:.2f} ms",
                    f"Average FPS: {1 / avg if avg else 0:.1f}",
                ]
            elif section == "system":
                now = monotonic()
                if self._system_sample is None or now - self._system_at >= self.system_refresh_rate:
                    cpu = ram = "N/A"
                    if self.process:
                        try:
                            cpu = f"{self.process.cpu_percent(None):.1f}%"
                            ram = f"{self.process.memory_info().rss / 1048576:.1f} MiB"
                        except psutil.Error:
                            pass
                    self._system_sample = [f"Process CPU: {cpu}", f"RAM: {ram}", platform.system()]
                    self._system_at = now
                out += self._system_sample
            elif section == "graphics" and g:
                out += [
                    f"Virtual: {g.virtual_size}",
                    f"Window: {g.get_window_size()}",
                    f"VSync requested: {g.vsync}",
                    f"Fullscreen: {g.fullscreen}",
                    f"GPU cache: {g.textures.stats()}",
                    f"FPS target: {g.fps_target}",
                    f"Layers: {scene.layer_stats}" if scene else "Layers: N/A",
                    f"Camera zoom: {scene.camera.zoom:.2f}" if scene else "Camera: N/A",
                ]
            elif section == "scene":
                out += [
                    f"Scene: {'/'.join(m.current) if m.current else 'None'}",
                    f"Objects (top-level): {len(scene.objects) if scene else 0}",
                ]
            elif section == "input":
                pos = pygame.mouse.get_pos()
                focus = getattr(scene, "focus", None)
                out += [
                    f"Mouse: {g.screen_to_virtual(pos) if g else pos}",
                    f"Input: {getattr(focus, 'mode', 'N/A')}",
                    f"Controller: {getattr(focus, 'controller', None)}",
                ]
            elif section == "overlay":
                out += [
                    f"Popups (incl. queue): {len(self.overlay.popups)}",
                    f"Toasts: {len(self.overlay.toasts)}",
                ]
            elif section == "cache":
                for name, fn in [
                    ("Images", _image),
                    ("File fonts", load_font_file),
                    ("System fonts", load_system_font),
                ]:
                    c = fn.cache_info()
                    out.append(f"{name}: {c.currsize}/{c.maxsize} (hits {c.hits})")
            elif section == "mods":
                out += [f"Mods: {len(m.mods.enabled)}/{len(m.mods.list())}", f"Mod errors: {len(m.mods.errors)}"]
            elif section == "plugins":
                out += [f"Plugins: {len(m.mods.plugins.active)} active", f"Plugin errors: {len(m.mods.plugins.errors)}"]
            elif section == "events":
                stats = m.events.stats()
                out += [
                    f"Events {key}: {value:.3f}"
                    if isinstance(value, float)
                    else f"Events {key}: {value}"
                    for key, value in stats.items()
                ]
            elif section == "audio":
                audio = m.audio
                out += [
                    f"Audio: {audio.available}",
                    f"Channels: {len(audio.voices)}/{audio.channels}",
                    f"Buses: {len(audio.buses)}",
                    f"Music: {audio.music.source or 'None'}",
                ]
            elif section == "assets":
                assets = m.assets
                out += [
                    f"Assets: {len(assets.loaded)}/{len(assets.registry)}",
                    f"Groups: {len(assets.groups)}",
                    f"Asset cache (est.): {assets.memory_bytes() / 1048576:.2f} MiB",
                    f"Active groups: {len(assets.references)}",
                ]
            elif section == "profiler":
                profiler = getattr(g, "profiler", None)
                out.append("Profiler (avg / peak ms):")
                if profiler and profiler.frames:
                    out.extend(
                        f"{name}: {avg:.2f} / {peak:.2f}"
                        for name, (avg, peak) in profiler.summary().items()
                    )
                else:
                    out.append("No frame samples")
            elif section == "engine":
                out += [
                    f"Python: {platform.python_version()}",
                    f"Pygame: {pygame.version.ver}",
                    f"SDL: {pygame.get_sdl_version()}",
                ]
        return "\n".join(out)

    def render(self, surface):
        profiler = getattr(self.overlay.manager.graphics, "profiler", None)
        with profiler.measure("HUD render") if profiler else nullcontext():
            self._render_items(surface)

    def _render_items(self, surface):
        for name, item in self.items.items():
            item.render(surface)
            if (
                name == "debug"
                and item.visible
                and item.image
                and "graphs" in self.sections
            ):
                rect = item.image.get_rect()
                setattr(rect, item.anchor, getattr(surface.get_rect(), item.anchor))
                rect.move_ip(*item.margin)
                if item.auto_scale:
                    rect.clamp_ip(surface.get_rect())
                w = min(rect.width, 320, surface.get_width())
                h = 64
                y = (
                    rect.bottom
                    if rect.bottom + h <= surface.get_height()
                    else rect.top - h
                )
                if y < 0 or y + h > surface.get_height():
                    continue
                graph = pygame.Surface((w, h), pygame.SRCALPHA)
                graph.fill((0, 0, 0, 210))
                data = list(self.history)
                for offset, values, color in [
                    (0, [1 / x for x in data], "#55ff88"),
                    (32, [x * 1000 for x in data], "#aa55ff"),
                ]:
                    if len(values) > 1:
                        peak = max(values) or 1
                        points = [
                            (
                                i * (w - 1) / (len(values) - 1),
                                offset + 30 - v / peak * 28,
                            )
                            for i, v in enumerate(values)
                        ]
                        pygame.draw.lines(graph, color, False, points, 1)
                surface.blit(graph, (rect.left, y))
