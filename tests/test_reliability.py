import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from boa_engine.core.eventbus import EventBus
from boa_engine.core.pluginmgr import PluginManager
from boa_engine.core.scenemgr import SceneManager


class ReliabilityTests(unittest.TestCase):
    def test_event_clear(self):
        bus = EventBus()
        cb = Mock()
        sub = bus.on("ping", cb)
        bus.post("ping")
        bus.schedule("ping", delay=1)
        bus.clear()
        bus.clear()
        bus.update(2)
        self.assertFalse(sub.active)
        cb.assert_not_called()
        self.assertEqual(bus.stats()["scheduled"], 0)
        self.assertEqual(bus.stats()["queued"], 0)

    def test_plugin_cleanup_errors(self):
        bus = EventBus()
        manager = PluginManager(SimpleNamespace(events=bus))
        ctx = SimpleNamespace(events=bus)
        bus.on("ping", Mock(), owner=ctx)

        def fail(ctx):
            raise RuntimeError("broken")

        unload = Mock()
        manager.active["demo"] = ({"on_disable": fail, "on_unload": unload}, ctx)
        manager.trust("demo")
        errors = Mock()
        bus.on("plugin.error", errors)
        manager.shutdown()
        manager.shutdown()
        bus.update(0)
        unload.assert_called_once_with(ctx)
        errors.assert_called_once()
        self.assertIn("on_disable", manager.errors["demo"])
        self.assertFalse(manager.active)
        self.assertFalse(manager.trusted)
        self.assertEqual(bus.stats()["listeners"], 1)

    def test_shutdown_even_when_scene_fails(self):
        mgr = SceneManager.__new__(SceneManager)
        scene = Mock()
        scene.on_exit.side_effect = RuntimeError("exit failed")
        mgr.scenes = {"main": {"demo": scene}}
        mgr.current = ("main", "demo")
        mgr.running = True
        mgr.events = EventBus()
        shutdown = Mock()
        mgr.events.on("engine.shutdown", shutdown)
        mgr._release_scene = Mock()
        mgr.mods = SimpleNamespace(plugins=Mock())
        mgr.audio = Mock()
        with self.assertRaises(RuntimeError):
            mgr.shutdown()
        mgr.shutdown()
        shutdown.assert_called_once()
        mgr._release_scene.assert_called_once_with(scene)
        mgr.mods.plugins.shutdown.assert_called_once()
        mgr.audio.shutdown.assert_called_once()
        self.assertIsNone(mgr.current)
        self.assertEqual(mgr.events.stats()["listeners"], 0)
