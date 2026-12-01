from pathlib import Path
from .manifest import Manifest
from .version import MOD_API_VERSION
from .eventbus import publish
from .dependencies import resolve, DependencyError


class ModManager:
    def __init__(self, root="mods", engine_version=MOD_API_VERSION):
        self.root = Path(root)
        self.engine_version = engine_version
        self._mods = {}
        self.errors = {}
        self.requested = set()
        self.enabled = ()
        self.assets = None
        self.plugins = None
        self.events = None
        self.settings = None
        self.profile = None

    def discover(self):
        mods, errors, duplicates = {}, {}, set()
        if self.root.exists():
            for folder in sorted(self.root.iterdir()):
                if not folder.is_dir() or folder.is_symlink():
                    continue
                try:
                    path = folder / "manifest.json"
                    if path.is_symlink():
                        raise ValueError("Symlink manifests are not supported")
                    mod = Manifest.load(path)
                    if mod.id in mods or mod.id in duplicates:
                        duplicates.add(mod.id)
                        mods.pop(mod.id, None)
                        raise ValueError(f"Duplicate mod ID: {mod.id}")
                    mods[mod.id] = mod
                except (OSError, ValueError, TypeError, RecursionError) as exc:
                    errors[folder.name] = str(exc)
        self._apply(set(), ())
        if self.plugins is not None:
            self.plugins.trusted.clear()
        self._mods, self.errors = mods, errors
        # Rescan explicitly resets activation; no code or assets are loaded.
        self.requested = set()
        self.enabled = ()
        publish(self, "mods.discovered", count=len(mods), errors=dict(errors))
        return self.list()

    def list(self):
        return tuple(self._mods[k] for k in sorted(self._mods))

    def get(self, mod_id):
        return self._mods[mod_id]

    def set_enabled(self, ids):
        requested = set(ids)
        order = resolve(self._mods, requested, self.engine_version)
        result = self._apply(requested, order)
        self.save_profile()
        return result

    def enable(self, mod_id):
        return self.set_enabled(self.requested | {mod_id})

    def disable(self, mod_id):
        requested = self.requested - {mod_id}
        order = resolve(self._mods, requested, self.engine_version)
        if mod_id in order:
            raise DependencyError(f"{mod_id} is required by another enabled mod")
        result = self._apply(requested, order)
        self.save_profile()
        return result

    def _apply(self, requested, order):
        from .pluginmgr import local_file

        mods = [self._mods[key] for key in order]
        overrides = {}
        for mod in mods:
            for name, relative in mod.overrides.items():
                overrides[name] = local_file(mod.path, relative)
        if self.assets is not None:
            self.assets.set_overrides(overrides)
        previous = self.enabled
        self.requested, self.enabled = requested, order
        if self.plugins is not None:
            self.plugins.sync(mods)
        if previous != order:
            publish(self, "mods.changed", previous=previous, enabled=order)
        return order

    def trust_plugin(self, mod_id):
        self.get(mod_id)
        if self.plugins is None:
            raise RuntimeError("No plugin manager attached")
        self.plugins.trust(mod_id)
        self.plugins.sync(self.get(key) for key in self.enabled)
        publish(self, "plugin.trusted", mod_id=mod_id)

    def revoke_plugin(self, mod_id):
        if self.plugins is None:
            raise RuntimeError("No plugin manager attached")
        self.plugins.revoke(mod_id)
        publish(self, "plugin.revoked", mod_id=mod_id)

    def attach_settings(self, settings, profile="default"):
        """Opt-in persistence of requested mods, never executable trust."""
        self.settings, self.profile = settings, profile
        key = f"mods.{profile}.requested"
        if key not in settings.schema:
            settings.register(
                key, [], validator=lambda v: all(isinstance(x, str) for x in v)
            )

    def restore_profile(self):
        if self.settings is None:
            return self.enabled
        ids = self.settings.get(f"mods.{self.profile}.requested")
        return self._apply(set(ids), resolve(self._mods, set(ids), self.engine_version))

    def save_profile(self):
        if self.settings is not None:
            self.settings.set(f"mods.{self.profile}.requested", sorted(self.requested))
