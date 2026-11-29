import unittest
import pygame
from boa_engine.core.scene import Scene
from boa_engine.core.scenemgr import SceneManager
from boa_engine.core.animation import Animation, AnimationSequence, Wait


class Graphics:
    def place(self, size, anchor="center", margin=(0, 0)):
        r = pygame.Rect((0, 0), size)
        setattr(r, anchor, getattr(pygame.Rect(0, 0, 800, 600), anchor))
        r.move_ip(*margin)
        return r

    def screen_to_virtual(self, pos):
        return pos


class Input:
    controller_manager = None

    def __init__(self):
        self.controller_manager = self

    def get_all_controllers(self):
        return {}


class Tests(unittest.TestCase):
    def setUp(self):
        self.manager = SceneManager(Graphics())
        self.scene = Scene(self.manager, Input())
        self.manager.create_group("main")
        self.manager.register("test", self.scene, "main")
        self.manager.switch("test", "main")

    def test_layout_and_click(self):
        c = self.scene.add_container("menu", spacing=10)
        calls = []
        a = c.add_button("a", text="A", on_click=lambda: calls.append(1))
        b = c.add_button("b", text="B")
        self.assertEqual(b.rect.top - a.rect.bottom, 10)
        self.manager.handle_event(
            pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=a.rect.center)
        )
        self.assertEqual(calls, [1])
        self.manager.handle_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN, mod=0)
        )
        self.assertIs(self.scene.focus.selected, b)

    def test_animation(self):
        image = pygame.Surface((10, 10), pygame.SRCALPHA)
        calls = []
        a = self.scene.add_animation(
            "a",
            AnimationSequence(
                Animation(image, image.get_rect(), duration=0.1), Wait(0.1)
            ),
            on_finish=lambda: calls.append(1),
        )
        self.manager.update(1)
        self.manager.update(1)
        self.assertTrue(a.finished)
        self.assertEqual(calls, [1])
