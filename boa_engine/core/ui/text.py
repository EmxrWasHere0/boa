from ..scene import SceneObject
from .cache import load_font


class Text(SceneObject):
    def __init__(
        self,
        text,
        graphics,
        *,
        font=None,
        font_size=48,
        color=(255, 255, 255),
        anchor="center",
        margin=(0, 0),
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.graphics = graphics
        self.anchor = anchor
        self.margin = margin
        self.font = load_font(str(font) if font is not None else None, font_size)
        self.color = color
        self.text = text

    @property
    def text(self):
        return self._text

    @text.setter
    def text(self, value):
        self._text = str(value)
        self.image = self.font.render(self._text, True, self.color)
        self.rect = self.graphics.place(self.image.get_size(), self.anchor, self.margin)

    def render(self, surface):
        surface.blit(self.image, self.rect)
