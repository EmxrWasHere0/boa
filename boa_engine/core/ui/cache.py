from functools import lru_cache
from pathlib import Path
import pygame


def decode_image(path):
    source = pygame.image.load(path)
    result = pygame.Surface(source.get_size(), pygame.SRCALPHA, 32)
    result.blit(source, (0, 0))
    return result


@lru_cache(maxsize=128)
def _image(path):
    return decode_image(path)


def load_image(source):
    if isinstance(source, pygame.Surface):
        result = pygame.Surface(source.get_size(), pygame.SRCALPHA, 32)
        result.blit(source, (0, 0))
        return result
    return _image(str(Path(source).resolve())).copy()


DEFAULT_FONT = "assets/fonts/Inter.ttf"


@lru_cache(maxsize=64)
def load_font_file(path=None, size=28):
    if not pygame.font.get_init():
        pygame.font.init()
    for candidate in dict.fromkeys((path or DEFAULT_FONT, DEFAULT_FONT, None)):
        try:
            return pygame.font.Font(candidate, size)
        except (OSError, pygame.error) as exc:
            if candidate is None:
                raise
            print(
                f"[WARNING] Font {candidate}: {exc}; trying fallback",
                file=__import__("sys").stderr,
            )


@lru_cache(maxsize=64)
def load_system_font(name, size=28, bold=False, italic=False):
    if not pygame.font.get_init():
        pygame.font.init()
    path = pygame.font.match_font(name, bold=bold, italic=italic) if name else None
    if path is None:
        print(
            f"[WARNING] System font {name} not found; trying fallback",
            file=__import__("sys").stderr,
        )
    return load_font_file(path, size)


def load_font(font=None, size=28, *, system=False):
    return load_system_font(font, size) if system else load_font_file(font, size)


def clear_cache():
    _image.cache_clear()
    load_font_file.cache_clear()
    load_system_font.cache_clear()
