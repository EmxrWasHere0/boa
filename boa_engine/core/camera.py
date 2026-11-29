import math
import pygame

class Camera:
    def __init__(self, size):
        self.size = tuple(size)
        self.position = pygame.Vector2(self.size)/2
        self.zoom = 1.0
        self.target = None
        self.smooth = 8.0
        self._shake = self._duration = self._remaining = 0.0
        self.offset = pygame.Vector2()

    def move(self, x, y):
        self.position += (x, y)

    def set_zoom(self, zoom):
        if not math.isfinite(zoom) or zoom <= 0:
            raise ValueError('Zoom must be finite and positive')
        self.zoom = float(zoom)

    def follow(self, target, smooth=8.0):
        self.target = target
        self.smooth = max(0.0, float(smooth))

    def shake(self, intensity=5, duration=0.3):
        self._shake = max(0.0, intensity)
        self._duration = self._remaining = max(0.0, duration)

    def update(self, dt):
        if self.target is not None:
            target = self.target() if callable(self.target) else self.target
            target = getattr(target, 'rect', target)
            target = getattr(target, 'center', target)
            self.position = self.position.lerp(target, 1-math.exp(-self.smooth*dt) if self.smooth else 1)
        self._remaining = max(0.0, self._remaining-dt)
        t = self._remaining
        a = self._shake*t/self._duration if self._duration else 0
        self.offset.update(math.sin(t*93)*a, math.cos(t*117)*a)

    def world_to_screen(self, pos):
        return (pygame.Vector2(pos)-self.position)*self.zoom+pygame.Vector2(self.size)/2+self.offset

    def screen_to_world(self, pos):
        return (pygame.Vector2(pos)-pygame.Vector2(self.size)/2-self.offset)/self.zoom+self.position

    def transform_rect(self, rect):
        return pygame.Rect(tuple(round(v) for v in self.world_to_screen(rect.topleft)), (max(1,round(rect.width*self.zoom)),max(1,round(rect.height*self.zoom))))
