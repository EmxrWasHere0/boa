import pygame
from .popup import wrap
from .cache import load_image, load_font


class Toast:
    def __init__(
        self, title, message="", icon=None, duration=5, position="topright", type="info"
    ):
        if position not in ("topright", "topleft", "bottomright", "bottomleft"):
            raise ValueError("Invalid toast position")
        if duration <= 0:
            raise ValueError("duration must be positive")
        self.title, self.message, self.duration, self.position, self.type = (
            title,
            message,
            duration,
            position,
            type,
        )
        self.elapsed = 0
        self.icon = (
            pygame.transform.smoothscale(load_image(icon), (48, 48)) if icon else None
        )

    def render(self, surface, theme, index):
        w, h = surface.get_size()
        width = min(420, w - 24)
        height = 112
        if (index + 1) * (height + 10) > h - 12:
            return
        x = w - width - 12 if self.position.endswith("right") else 12
        y = (
            12 + index * (height + 10)
            if self.position.startswith("top")
            else h - 12 - height - index * (height + 10)
        )
        fade = min(
            1,
            self.elapsed / max(0.001, theme.animation_duration),
            (self.duration - self.elapsed) / max(0.001, theme.animation_duration),
        )
        panel = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.rect(
            panel,
            pygame.Color(theme.background),
            panel.get_rect(),
            border_radius=theme.border_radius,
        )
        accent = {"success": "#55cc88", "warning": "#ffbb55", "error": "#ff6666"}.get(
            self.type, theme.accent
        )
        pygame.draw.rect(
            panel,
            pygame.Color(accent),
            (0, 0, width, height),
            2,
            border_radius=theme.border_radius,
        )
        tx = 16
        if self.icon:
            panel.blit(self.icon, (12, 20))
            tx = 72
        font = load_font(None, 30)
        small = load_font(None, 24)
        panel.blit(font.render(str(self.title), True, accent), (tx, 12))
        for i, line in enumerate(wrap(self.message, small, width - tx - 12)[:2]):
            panel.blit(small.render(line, True, theme.text_color), (tx, 43 + i * 24))
        pygame.draw.rect(
            panel,
            pygame.Color(accent),
            (
                12,
                height - 9,
                round((width - 24) * max(0, 1 - self.elapsed / self.duration)),
                3,
            ),
        )
        panel.set_alpha(round(255 * max(0, fade)))
        surface.blit(panel, (x, y))
