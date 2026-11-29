from ..scene import SceneObject


class Animated(SceneObject):
    def __init__(self, animation, *, on_finish=None, loop=False, **kwargs):
        super().__init__(**kwargs)
        self.animation = animation
        self.on_finish = on_finish
        self.loop = loop
        self.notified = False

    @property
    def finished(self):
        return self.animation.finished

    def reset(self):
        self.animation.reset()
        self.notified = False

    def update(self, dt):
        self.animation.update(dt)
        if self.finished and not self.notified:
            self.notified = True
            if self.loop:
                self.reset()
            if self.on_finish:
                self.on_finish()

    def render(self, surface):
        self.animation.blit(surface)
