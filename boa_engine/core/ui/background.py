import math
import pygame
from ..scene import SceneObject
from .cache import load_image


class Background(SceneObject):
    def __init__(self, source, *, mode="cover", color=(0, 0, 0)):
        super().__init__()
        if mode not in ("cover", "contain", "stretch", "tile"):
            raise ValueError(f"Unknown background mode: {mode}")
        self.mode = mode
        self.color = color
        self.source = None
        if isinstance(source, (tuple, list, pygame.Color)):
            self.color = source
        else:
            self.source = load_image(source)
        self._size = None
        self._canvas = None

    def render(self, surface):
        size = surface.get_size()
        if self._size != size:
            canvas = pygame.Surface(size, pygame.SRCALPHA, 32)
            canvas.fill(self.color)
            if self.source is not None:
                w, h = size
                iw, ih = self.source.get_size()
                if self.mode == "tile":
                    for y in range(0, h, ih):
                        for x in range(0, w, iw):
                            canvas.blit(self.source, (x, y))
                else:
                    if self.mode == "stretch":
                        target = size
                    else:
                        scale = (max if self.mode == "cover" else min)(w / iw, h / ih)
                        rounding = math.ceil if self.mode == "cover" else math.floor
                        target = (
                            max(1, rounding(iw * scale)),
                            max(1, rounding(ih * scale)),
                        )
                    image = pygame.transform.smoothscale(self.source, target)
                    canvas.blit(image, image.get_rect(center=(w // 2, h // 2)))
            self._canvas = canvas
            self._size = size
        surface.blit(self._canvas, (0, 0))
