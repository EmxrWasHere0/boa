import pygame
from ..scene import SceneObject
from .cache import load_image, load_font


class Button(SceneObject):
    def __init__(
        self,
        graphics,
        *,
        idle=None,
        chosen=None,
        text=None,
        size=None,
        anchor="center",
        margin=(0, 0),
        on_click=None,
        font=None,
        font_size=36,
        color=(255, 255, 255),
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.on_click = on_click
        self.focused = False
        if idle is not None:
            self.idle = load_image(idle)
            self.chosen = load_image(chosen) if chosen is not None else self.idle.copy()
            if size:
                self.idle = pygame.transform.smoothscale(self.idle, size)
                self.chosen = pygame.transform.smoothscale(self.chosen, size)
        else:
            label = load_font(str(font) if font else None, font_size).render(
                str(text or ""), True, color
            )
            size = size or (label.get_width() + 48, label.get_height() + 24)
            self.idle, self.chosen = [
                pygame.Surface(size, pygame.SRCALPHA, 32) for _ in range(2)
            ]
            for image, bg in [(self.idle, (45, 45, 55)), (self.chosen, (115, 65, 175))]:
                pygame.draw.rect(image, bg, image.get_rect(), border_radius=12)
                image.blit(label, label.get_rect(center=image.get_rect().center))
        self.rect = graphics.place(self.idle.get_size(), anchor, margin)

    def activate(self):
        if self.enabled and self.visible and self.on_click:
            self.on_click()

    def render(self, surface):
        image = self.chosen if self.focused else self.idle
        surface.blit(image, image.get_rect(center=self.rect.center))
