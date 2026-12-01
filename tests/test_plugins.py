import unittest, tempfile, json
from pathlib import Path
from types import SimpleNamespace
from boa_engine.core.modmgr import ModManager
from boa_engine.core.assetmgr import AssetManager
from boa_engine.core.pluginmgr import PluginManager
from boa_engine.core.eventbus import EventBus


class PluginTests(unittest.TestCase):
    def test_override_and_trust(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "mods" / "demo"
            folder.mkdir(parents=True)
            original = root / "original.txt"
            original.write_text("original")
            (folder / "new.txt").write_text("modded")
            (folder / "plugin.py").write_text(
                'def on_enable(ctx):\n    ctx.listen("ping", lambda e: ctx.manager.log.append(1))\n'
            )
            (folder / "manifest.json").write_text(
                json.dumps(
                    dict(
                        id="demo",
                        name="Demo",
                        version="1",
                        overrides={"text": "new.txt"},
                        entrypoint="plugin.py",
                    )
                )
            )
            assets = AssetManager()
            assets.register("text", original, type="text")
            host = SimpleNamespace(
                assets=assets, audio=None, settings=None, events=EventBus(), log=[]
            )
            mods = ModManager(root / "mods")
            mods.assets = assets
            mods.plugins = PluginManager(host)
            mods.discover()
            self.assertEqual(assets.get("text"), "original")
            mods.enable("demo")
            self.assertEqual(assets.get("text"), "modded")
            host.events.emit("ping")
            self.assertEqual(host.log, [])
            mods.trust_plugin("demo")
            host.events.emit("ping")
            self.assertEqual(host.log, [1])
            mods.disable("demo")
            host.events.emit("ping")
            self.assertEqual(host.log, [1])
            self.assertEqual(assets.get("text"), "original")
