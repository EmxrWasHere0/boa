"""Standalone example: no external game assets required."""
import pygame
from boa_engine import GraphicsLibrary, SceneManager, Scene, InputManager, ControllerManager

class Demo(Scene):
    def build(self):
        self.set_render_mode('dirty')
        self.add_text('hello', 'Hello, BOA!', font_size=48)
        self.add_text('hint', 'ESC to quit', font_size=24, anchor='bottomleft', margin=(20, 20))


def main():
    pygame.init()
    graphics = manager = controllers = None
    try:
        graphics = GraphicsLibrary(title='BOA Demo', virtual_size=(960, 540), window_size=(960, 540))
        controllers = ControllerManager()
        inputs = InputManager(controllers)
        manager = SceneManager(graphics)
        controllers.events = manager.events
        manager.create_group('main')
        manager.register('demo', Demo(manager, inputs, graphics), 'main')
        manager.switch('demo', 'main')
        clock = pygame.time.Clock()
        while manager.running:
            dt = clock.tick(60) / 1000
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                    manager.quit()
                    break
                graphics.handle_event(event)
                controllers.handle_event(event)
                inputs.handle_event(event)
                manager.handle_event(event)
            if not manager.running:
                break
            manager.update(dt)
            if manager.running:
                graphics.present(upload=manager.draw_frame(graphics.canvas))
    finally:
        try:
            if manager is not None:
                manager.shutdown()
        finally:
            try:
                if controllers is not None:
                    controllers.shutdown()
            finally:
                try:
                    if graphics is not None:
                        graphics.quit()
                finally:
                    pygame.quit()

if __name__ == '__main__':
    main()
