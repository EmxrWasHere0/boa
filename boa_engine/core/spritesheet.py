import pygame

class SpriteSheet:
    def __init__(self, source, frame_size=None, *, atlas=None):
        self.image = source if isinstance(source, pygame.Surface) else pygame.image.load(source)
        self.frames = {}
        if atlas is not None:
            self.frames = {k: pygame.Rect(v) for k,v in atlas.items()}
        else:
            w,h = frame_size
            if w <= 0 or h <= 0:
                raise ValueError('Invalid frame size')
            for y in range(0,self.image.get_height()-h+1,h):
                for x in range(0,self.image.get_width()-w+1,w):
                    self.frames[len(self.frames)] = pygame.Rect(x,y,w,h)
        if not self.frames or any(r.width<=0 or r.height<=0 or not self.image.get_rect().contains(r) for r in self.frames.values()):
            raise ValueError('Invalid or empty atlas')
        self._cache = {}

    def get_frame(self, key):
        if key not in self._cache:
            self._cache[key] = self.image.subsurface(self.frames[key]).copy()
        return self._cache[key]

    def get_frames(self, start, count):
        return [self.get_frame(i) for i in range(start,start+count)]
