from dataclasses import dataclass


@dataclass(frozen=True)
class OverlayTheme:
    accent: str = "#aa55ff"
    background: str = "#292933"
    text_color: str = "#ffffff"
    border_radius: int = 12
    animation_duration: float = 0.25
