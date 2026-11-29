import pygame
from ..scene import SceneObject
from .cache import load_image


class Image(SceneObject):
    def __init__(
        self,
        source,
        graphics,
        *,
        anchor="center",
        margin=(0, 0),
        size=None,
        opacity=255,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.image = load_image(source)
        if size is not None:
            self.image = pygame.transform.smoothscale(self.image, size)
        self.opacity = opacity
        self.rect = graphics.place(self.image.get_size(), anchor, margin)

    @property
    def opacity(self):
        return self.image.get_alpha()

    @opacity.setter
    def opacity(self, value):
        self.image.set_alpha(max(0, min(255, int(value))))

    def render(self, surface):
        surface.blit(self.image, self.rect)
