"""Renderer-local bounded cache; textures are immutable until invalidated."""
from collections import OrderedDict
from pygame._sdl2.video import Texture

class TextureCache:
    def __init__(self, renderer, budget=64*1024**2):
        self.renderer = renderer
        self.budget = budget
        self.entries = OrderedDict()
        self.bytes = self.hits = self.misses = self.uploads = 0

    def get(self, key, surface):
        entry = self.entries.get(key)
        if entry is not None and entry[0] is surface:
            self.hits += 1
            self.entries.move_to_end(key)
            return entry[1]
        self.misses += 1
        self.invalidate(key)
        texture = Texture.from_surface(self.renderer, surface)
        self.uploads += 1
        size = surface.get_width()*surface.get_height()*4
        if size <= self.budget:
            while self.entries and self.bytes + size > self.budget:
                self.invalidate(next(iter(self.entries)))
            self.entries[key] = (surface, texture, size)
            self.bytes += size
        return texture

    def invalidate(self, key):
        entry = self.entries.pop(key, None)
        if entry:
            self.bytes -= entry[2]

    def clear(self):
        self.entries.clear()
        self.bytes = 0

    def stats(self):
        return dict(textures=len(self.entries), bytes=self.bytes, hits=self.hits, misses=self.misses, uploads=self.uploads)
