import pygame
from ..scene import SceneObject
from .cache import load_font


class GuideBar(SceneObject):
    def __init__(
        self,
        scene,
        controller=(),
        *,
        mouse=None,
        keyboard=None,
        height=76,
        font_size=28,
        background=(255, 255, 255),
        color=(20, 20, 20),
        z_index=1000,
        **kwargs,
    ):
        super().__init__(z_index=z_index, **kwargs)
        self.scene = scene
        self.hints = {
            "controller": controller,
            "mouse": (
                mouse
                if mouse is not None
                else [("Mouse", "Navigate"), ("LMB", "Select"), ("ESC", "Back")]
            ),
            "keyboard": (
                keyboard
                if keyboard is not None
                else [("Arrows", "Navigate"), ("Enter", "Select"), ("ESC", "Back")]
            ),
        }
        self.height = height
        self.font = load_font(None, font_size)
        self.background = background
        self.color = color
        self.cache = {}
        self._label_cache = {}

    def render(self, surface):
        focus = self.scene.focus
        mode = focus.mode
        cid = focus.controller
        w, h = surface.get_size()
        rect = pygame.Rect(0, h - self.height, w, self.height)
        pygame.draw.rect(surface, self.background, rect)
        items = []
        for key, desc in self.hints[mode]:
            icon = None
            if mode == "controller" and cid is not None:
                cachekey = (cid, key)
                if cachekey not in self.cache:
                    self.cache[cachekey] = (
                        self.scene.input.controller_manager.get_button_image(
                            cid, key, size=(36, 36)
                        )
                    )
                icon = self.cache[cachekey]
            text = desc if icon else f"{key}  {desc}"
            label_key = (text, tuple(pygame.Color(self.color)), id(self.font))
            if label_key not in self._label_cache:
                if len(self._label_cache) >= 128:
                    self._label_cache.clear()
                self._label_cache[label_key] = self.font.render(text, True, self.color)
            label = self._label_cache[label_key]
            items.append((icon, label))
        total = (
            sum(t.get_width() + (i.get_width() + 10 if i else 0) for i, t in items)
            + max(0, len(items) - 1) * 40
        )
        x = (w - total) // 2
        for i, t in items:
            if i:
                surface.blit(i, i.get_rect(midleft=(x, rect.centery)))
                x += i.get_width() + 10
            surface.blit(t, t.get_rect(midleft=(x, rect.centery)))
            x += t.get_width() + 40
