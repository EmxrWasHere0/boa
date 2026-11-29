import pygame
from .cache import load_font


def wrap(text, font, width):
    lines = []
    for paragraph in str(text).split("\n"):
        line = ""
        for word in paragraph.split():
            candidate = (line + " " + word).strip()
            if line and font.size(candidate)[0] > width:
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
    return lines


class Popup:
    def __init__(self, title, message, buttons=None, pause_scene=True):
        self.title, self.message = title, message
        self.buttons = list(buttons if buttons is not None else [("OK", None)])
        if not self.buttons or any(
            cb is not None and not callable(cb) for _, cb in self.buttons
        ):
            raise ValueError("Popup requires buttons with callable or None callbacks")
        self.pause_scene = pause_scene
        self.selected = 0
        self.elapsed = 0

    def layout(self, size):
        w, h = size
        width = min(700, w - 32)
        font = load_font(None, 30)
        lines = wrap(self.message, font, width - 48)
        height = min(
            h - 24, 130 + len(lines) * font.get_linesize() + len(self.buttons) * 52
        )
        rect = pygame.Rect(0, 0, width, height)
        rect.center = (w // 2, h // 2)
        buttons = [
            pygame.Rect(
                rect.x + 24,
                rect.bottom - 20 - (len(self.buttons) - i) * 52,
                width - 48,
                44,
            )
            for i in range(len(self.buttons))
        ]
        return rect, buttons, font, lines

    def render(self, surface, theme):
        rect, buttons, font, lines = self.layout(surface.get_size())
        progress = min(1, self.elapsed / max(0.001, theme.animation_duration))
        dim = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        dim.fill((0, 0, 0, round(150 * progress)))
        surface.blit(dim, (0, 0))
        panel = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(
            panel,
            pygame.Color(theme.background),
            panel.get_rect(),
            border_radius=theme.border_radius,
        )
        title = load_font(None, 42).render(str(self.title), True, theme.text_color)
        panel.blit(title, (24, 20))
        y = 70
        for line in lines:
            if y + font.get_linesize() > buttons[0].top - rect.top - 8:
                break
            panel.blit(font.render(line, True, theme.text_color), (24, y))
            y += font.get_linesize()
        for i, (label, _) in enumerate(self.buttons):
            r = buttons[i].move(-rect.x, -rect.y)
            pygame.draw.rect(
                panel,
                pygame.Color(theme.accent if i == self.selected else "#41414c"),
                r,
                border_radius=8,
            )
            text = font.render(str(label), True, theme.text_color)
            panel.blit(text, text.get_rect(center=r.center))
        panel.set_alpha(round(255 * progress))
        surface.blit(panel, rect)
