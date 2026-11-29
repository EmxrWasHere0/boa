"""Non-blocking, CPU Surface-based scene transitions."""
from math import isfinite

BUILTINS = ('fade', 'crossfade', 'slide-left', 'slide-right', 'slide-up', 'slide-down', 'zoom-in', 'zoom-out')

class Transition:
    def __init__(self, effect, duration, outgoing):
        if not callable(effect) and effect not in BUILTINS:
            raise ValueError('Unknown transition')
        if not isfinite(duration) or duration <= 0:
            raise ValueError('Transition duration must be positive and finite')
        self.effect, self.duration, self.outgoing = effect, duration, outgoing
        self.elapsed = 0.0

    @property
    def progress(self):
        return min(1.0, self.elapsed / self.duration)

    def draw(self, surface, incoming):
        import pygame
        p = self.progress
        old = self.outgoing
        w, h = surface.get_size()
        if old.get_size() != (w, h):
            old = pygame.transform.scale(old, (w, h))
        if callable(self.effect):
            self.effect(surface, old, incoming, p)
        elif self.effect == 'crossfade':
            surface.blit(old, (0, 0))
            incoming.set_alpha(round(255*p))
            try:
                surface.blit(incoming, (0, 0))
            finally:
                incoming.set_alpha(None)
        elif self.effect == 'fade':
            surface.fill((0, 0, 0))
            image = old if p < .5 else incoming
            alpha = image.get_alpha()
            image.set_alpha(round(255*abs(2*p-1)))
            try:
                surface.blit(image, (0, 0))
            finally:
                image.set_alpha(alpha)
        elif self.effect.startswith('slide'):
            dx, dy = {'slide-left':(-w,0), 'slide-right':(w,0), 'slide-up':(0,-h), 'slide-down':(0,h)}[self.effect]
            x, y = round(dx*p), round(dy*p)
            surface.blit(old, (x,y))
            surface.blit(incoming, (x-dx,y-dy))
        else:
            surface.blit(old, (0,0))
            scale = p if self.effect == 'zoom-in' else 2-p
            size = max(1,round(w*scale)), max(1,round(h*scale))
            image = pygame.transform.scale(incoming,size)
            if self.effect == 'zoom-out':
                image.set_alpha(round(255*p))
            surface.blit(image, image.get_rect(center=(w//2,h//2)))
