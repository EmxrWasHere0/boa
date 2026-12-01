"""Explicitly trusted Python plugins; not a sandbox."""

import runpy
from .eventbus import publish
from pathlib import Path


def local_file(root, relative):
    if not isinstance(relative, str) or Path(relative).is_absolute():
        raise ValueError("Expected relative file path")
    root = root.resolve()
    path = (root / relative).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f"Invalid mod file: {relative}")
    return path


class PluginContext:
    def __init__(self, manager, mod):
        self.manager, self.mod = manager, mod
        self.assets = manager.assets
        self.audio = manager.audio
        self.settings = manager.settings
        self.events = manager.events

    def listen(self, topic, callback, **kwargs):
        return self.events.on(topic, callback, owner=self, **kwargs)


class PluginManager:
    def __init__(self, manager):
        self.manager = manager
        self.trusted = set()
        self.active = {}
        self.errors = {}

    def trust(self, mod_id):
        self.trusted.add(mod_id)

    def revoke(self, mod_id):
        self.trusted.discard(mod_id)
        self.stop(mod_id)

    def hook(self, namespace, name, context):
        callback = namespace.get(name)
        if callback is not None:
            callback(context)

    def start(self, mod):
        if not mod.entrypoint or mod.id not in self.trusted or mod.id in self.active:
            return
        context = PluginContext(self.manager, mod)
        namespace = {}
        try:
            namespace = runpy.run_path(str(local_file(mod.path, mod.entrypoint)))
            self.hook(namespace, "on_load", context)
            self.hook(namespace, "on_enable", context)
            self.active[mod.id] = (namespace, context)
            self.errors.pop(mod.id, None)
            publish(self.manager, "plugin.enabled", mod_id=mod.id)
        except (Exception, SystemExit) as exc:
            self.errors[mod.id] = f"{type(exc).__name__}: {exc}"
            self.cleanup(mod.id, namespace, context)
            publish(
                self.manager, "plugin.error", mod_id=mod.id, error=self.errors[mod.id]
            )

    def cleanup(self, mod_id, namespace, context):
        for hook in ("on_disable", "on_unload"):
            try:
                self.hook(namespace, hook, context)
            except (Exception, SystemExit) as exc:
                error = f"{hook}: {type(exc).__name__}: {exc}"
                previous = self.errors.get(mod_id)
                self.errors[mod_id] = f"{previous}; {error}" if previous else error
                publish(self.manager, "plugin.error", mod_id=mod_id, error=error)
        context.events.clear_owner(context)

    def stop(self, mod_id):
        entry = self.active.pop(mod_id, None)
        if entry:
            self.cleanup(mod_id, *entry)
            publish(self.manager, "plugin.disabled", mod_id=mod_id)

    def sync(self, mods):
        mods = tuple(mods)
        wanted = {m.id for m in mods}
        for mod_id in reversed(tuple(self.active)):
            if mod_id not in wanted or mod_id not in self.trusted:
                self.stop(mod_id)
        for mod in mods:
            self.start(mod)

    def shutdown(self):
        self.trusted.clear()
        for mod_id in reversed(tuple(self.active)):
            self.stop(mod_id)
