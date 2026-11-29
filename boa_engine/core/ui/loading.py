"""Default loading renderer; replace with any callable(surface, job)."""

import pygame
from .cache import load_font


def render_loading(surface, job):
    surface.fill((20, 20, 30))
    w, h = surface.get_size()
    font = load_font(size=28)
    label = font.render(f"Loading assets... {job.progress:.0%}", True, (255, 255, 255))
    surface.blit(label, label.get_rect(center=(w // 2, h // 2 - 40)))
    bar = pygame.Rect(w // 4, h // 2, w // 2, 12)
    pygame.draw.rect(surface, (65, 65, 75), bar)
    pygame.draw.rect(
        surface,
        (170, 85, 255),
        (bar.x, bar.y, int(bar.width * job.progress), bar.height),
    )
    detail = font.render(
        f"{job.index}/{len(job.names)}  {job.current or ''}", True, (190, 190, 200)
    )
    surface.blit(detail, detail.get_rect(center=(w // 2, h // 2 + 45)))
