import tempfile, unittest
from pathlib import Path
from boa_engine.core.modmgr import ModManager
from boa_engine.core.settingsmgr import SettingsManager


class ProfileTest(unittest.TestCase):
    def test_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            m = ModManager("examples/mods")
            m.discover()
            m.attach_settings(SettingsManager(path, autosave=True))
            m.enable("theme")
            m.discover()
            self.assertEqual(m.enabled, ())
            m.restore_profile()
            self.assertEqual(m.enabled, ("base", "theme"))
            n = ModManager("examples/mods")
            n.discover()
            settings = SettingsManager(path)
            n.attach_settings(settings)
            settings.load()
            n.restore_profile()
            self.assertEqual(n.enabled, ("base", "theme"))
