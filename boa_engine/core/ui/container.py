import pygame
from ..scene import SceneObject
from .button import Button
from .image import Image
from .text import Text


class Container(SceneObject):
    def __init__(
        self,
        graphics,
        *,
        anchor="center",
        margin=(0, 0),
        direction="vertical",
        spacing=20,
        padding=0,
        **kwargs,
    ):
        super().__init__(**kwargs)
        if direction not in ("vertical", "horizontal"):
            raise ValueError(direction)
        self.graphics, self.anchor, self.margin = graphics, anchor, margin
        self.direction, self.spacing, self.padding = direction, spacing, padding
        self.objects = {}
        self.rect = graphics.place((0, 0), anchor, margin)

    def add(self, name, obj):
        if name in self.objects:
            raise ValueError(name)
        self.objects[name] = obj
        self.layout()
        return obj

    def get(self, name, default=None):
        return self.objects.get(name, default)

    def remove(self, name):
        obj = self.objects.pop(name, None)
        self.layout()
        return obj

    def clear(self):
        self.objects.clear()
        self.layout()

    def add_button(self, name, **kw):
        return self.add(name, Button(self.graphics, **kw))

    def add_image(self, name, source, **kw):
        return self.add(name, Image(source, self.graphics, **kw))

    def add_text(self, name, text, **kw):
        return self.add(name, Text(text, self.graphics, **kw))

    def layout(self):
        items = [o for o in self.objects.values() if o.visible]
        vertical = self.direction == "vertical"
        sizes = [o.rect.size for o in items]
        main = (
            sum(s[1 if vertical else 0] for s in sizes)
            + max(0, len(items) - 1) * self.spacing
        )
        cross = max((s[0 if vertical else 1] for s in sizes), default=0)
        w, h = (cross, main) if vertical else (main, cross)
        self.rect = self.graphics.place(
            (w + 2 * self.padding, h + 2 * self.padding), self.anchor, self.margin
        )
        cursor = (self.rect.top if vertical else self.rect.left) + self.padding
        for o in items:
            if vertical:
                o.rect.midtop = (self.rect.centerx, cursor)
                cursor += o.rect.height + self.spacing
            else:
                o.rect.midleft = (cursor, self.rect.centery)
                cursor += o.rect.width + self.spacing

    def update(self, dt):
        for o in list(self.objects.values()):
            if o.enabled:
                o.update(dt)
        self.layout()

    def render(self, surface):
        self.layout()
        for o in sorted(self.objects.values(), key=lambda o: o.z_index):
            if o.visible:
                o.render(surface)

    def handle_event(self, event):
        for o in sorted(self.objects.values(), key=lambda o: o.z_index, reverse=True):
            if o.visible and o.enabled and o.handle_event(event):
                return True
        return False
