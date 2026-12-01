import unittest
from boa_engine.core.modmgr import ModManager
from boa_engine.core.dependencies import DependencyError


class ModsTest(unittest.TestCase):
    def setUp(self):
        self.m = ModManager("examples/mods")
        self.m.discover()

    def test_discovery(self):
        self.assertEqual(len(self.m.list()), 8)
        self.assertIn("broken", self.m.errors)

    def test_order(self):
        self.m.enable("theme")
        self.assertEqual(self.m.enable("extra"), ("base", "extra", "theme"))

    def test_failures_atomic(self):
        self.m.enable("theme")
        for key in ("missing", "cycle_a", "conflict", "incompatible"):
            with self.assertRaises(DependencyError):
                self.m.enable(key)
            self.assertEqual(self.m.enabled, ("base", "theme"))

    def test_disable(self):
        self.m.enable("theme")
        with self.assertRaises(DependencyError):
            self.m.disable("base")
        self.assertEqual(self.m.disable("theme"), ())

    def test_reset(self):
        self.m.enable("extra")
        self.m.discover()
        self.assertEqual(self.m.enabled, ())
