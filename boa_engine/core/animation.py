import pygame


class Animation:
    def __init__(
        self,
        image: pygame.Surface,
        rect: pygame.Rect,
        animation: str = "fade-in",
        duration: float = 1.0,
        easing: str = "ease-out",
        distance: int = 100,
    ):
        self.image = image
        self.rect = rect.copy()

        self.animation = animation
        self.duration = max(0.001, duration)
        self.easing = easing
        self.distance = distance

        self.elapsed = 0.0
        self.finished = False

    def _ease(self, t):
        t = max(0.0, min(1.0, t))

        if self.easing == "ease-in":
            return t**3

        if self.easing == "ease-out":
            return 1 - (1 - t) ** 3

        if self.easing == "ease-in-out":
            return 4 * t**3 if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2

        return t

    def update(self, dt: float):
        if self.finished:
            return

        self.elapsed = min(
            self.elapsed + max(0.0, dt),
            self.duration,
        )

        if self.elapsed >= self.duration:
            self.finished = True

    @property
    def progress(self):
        return self._ease(self.elapsed / self.duration)

    def reset(self):
        self.elapsed = 0.0
        self.finished = False

    def blit(self, surface: pygame.Surface):
        t = self.progress

        image = self.image
        rect = self.rect.copy()

        if self.animation == "fade-in":
            image = self.image.copy()
            image.set_alpha(round(255 * t))

        elif self.animation == "fade-out":
            image = self.image.copy()
            image.set_alpha(round(255 * (1 - t)))

        elif self.animation == "slide-in":
            rect.x -= round(self.distance * (1 - t))

        elif self.animation == "zoom-in":
            scale = max(0.001, t)

            width = max(1, round(self.rect.width * scale))
            height = max(1, round(self.rect.height * scale))

            image = pygame.transform.smoothscale(
                self.image,
                (width, height),
            )

            rect = image.get_rect(center=self.rect.center)

        else:
            raise ValueError(f"Unknown animation: {self.animation}")

        surface.blit(image, rect)


class Wait:
    def __init__(self, duration: float):
        self.duration = max(0.0, duration)
        self.elapsed = 0.0
        self.finished = self.duration == 0

    def update(self, dt: float):
        self.elapsed = min(
            self.elapsed + max(0.0, dt),
            self.duration,
        )
        self.finished = self.elapsed >= self.duration

    def reset(self):
        self.elapsed = 0.0
        self.finished = self.duration == 0


class AnimationSequence:
    def __init__(self, *steps):
        self.steps = list(steps)
        self.index = 0
        self.finished = len(self.steps) == 0

    @property
    def current(self):
        if self.finished:
            return None

        return self.steps[self.index]

    def update(self, dt: float):
        if self.finished:
            return

        remaining = max(0.0, dt)

        while not self.finished:
            step = self.current

            available = max(
                0.0,
                step.duration - step.elapsed,
            )

            consumed = min(remaining, available)
            step.update(consumed)
            remaining -= consumed

            if not step.finished:
                break

            self.index += 1

            if self.index >= len(self.steps):
                self.finished = True
                break

            if remaining <= 0:
                break

    def reset(self):
        self.index = 0
        self.finished = len(self.steps) == 0

        for step in self.steps:
            step.reset()

    def blit(self, surface):
        if not self.steps:
            return

        if self.finished:
            for last in reversed(self.steps):
                if isinstance(last, Animation):
                    last.blit(surface)
                    break

            return

        step = self.current

        if isinstance(step, Animation):
            step.blit(surface)

        elif isinstance(step, Wait):
            for previous in reversed(self.steps[: self.index]):
                if isinstance(previous, Animation):
                    previous.blit(surface)
                    break
