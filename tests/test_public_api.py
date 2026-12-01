import unittest
import boa_engine
from boa_engine.core.version import MOD_API_VERSION
from boa_engine.core.modmgr import ModManager
from boa_engine.core.eventbus import EventBus
from boa_engine.core.assetmgr import AssetManager
from boa_engine.core.settingsmgr import SettingsManager


class PublicAPITest(unittest.TestCase):
    def test_identity(self):
        for cls in (ModManager, EventBus, AssetManager, SettingsManager):
            self.assertIs(getattr(boa_engine, cls.__name__), cls)

    def test_version(self):
        self.assertEqual(boa_engine.__version__, "1.0.0rc2")
        self.assertEqual(boa_engine.ModManager().engine_version, MOD_API_VERSION)

    def test_unknown(self):
        with self.assertRaises(AttributeError):
            getattr(boa_engine, "not_an_export")
