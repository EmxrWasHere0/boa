from .eventbus import publish

"""Single-thread asset registry and incremental preload jobs."""
from dataclasses import dataclass, field
from pathlib import Path
from time import perf_counter
import json
import sys


class AssetLoadError(RuntimeError):
    pass


@dataclass
class Asset:
    path: Path
    kind: str
    options: dict = field(default_factory=dict)


class AssetManager:
    def __init__(self):
        self.registry = {}
        self.groups = {}
        self.loaded = {}
        self.timings = {}
        self.persistent = set()
        self.references = {}
        self._keys = {}
        self.texture_cache = None
        self.overrides = {}

    def register(
        self, name, path, *, type="image", group="global", persistent=False, **options
    ):
        asset = Asset(Path(path).resolve(), type, options)
        if name in self.registry and self.registry[name] != asset:
            raise ValueError(f"Conflicting asset: {name}")
        self.registry[name] = asset
        self.groups.setdefault(group, set()).add(name)
        if persistent or group == "global":
            self.persistent.add(name)

    def get(self, name):
        try:
            return self._get(name)
        except Exception as exc:
            publish(self, "asset.error", name=name, error=str(exc))
            asset = self.registry.get(name)
            raise AssetLoadError(
                f"Asset {name}: {getattr(asset, 'path', 'unregistered')}: {exc}"
            ) from exc

    def _get(self, name):
        if name not in self.loaded:
            a = self.registry[name]
            a = Asset(self.overrides.get(name, a.path), a.kind, a.options)
            key = (a.path, a.kind, repr(sorted(a.options.items())))
            if key in self._keys:
                self.loaded[name] = self._keys[key]
                publish(self, "asset.loaded", name=name)
                return self.loaded[name]
            start = perf_counter()
            if a.kind == "image":
                from .ui.cache import decode_image

                value = decode_image(str(a.path))
            elif a.kind == "font":
                import pygame

                if not pygame.font.get_init():
                    pygame.font.init()
                value = pygame.font.Font(str(a.path), a.options.get("size", 28))
            elif a.kind == "music":
                if not a.path.is_file():
                    raise FileNotFoundError(a.path)
                value = a.path
            elif a.kind == "sound":
                import pygame

                value = pygame.mixer.Sound(str(a.path))
            elif a.kind == "json":
                value = json.loads(a.path.read_text(encoding="utf-8"))
            elif a.kind == "text":
                value = a.path.read_text(encoding="utf-8")
            else:
                raise ValueError(f"Unknown asset type: {a.kind}")
            self._keys[key] = value
            self.loaded[name] = value
            self.timings[name] = (perf_counter() - start) * 1000
            publish(self, "asset.loaded", name=name)
        return self.loaded[name]

    def set_overrides(self, overrides):
        changed = {name for name in self.overrides.keys() | overrides.keys()
                   if self.overrides.get(name) != overrides.get(name)}
        self.overrides = dict(overrides)
        for name in changed:
            self.loaded.pop(name, None)
            self.timings.pop(name, None)
            if self.texture_cache is not None:
                self.texture_cache.invalidate(('asset', name))
            publish(self, 'asset.override_changed', name=name)
        live = {id(value) for value in self.loaded.values()}
        self._keys = {k:v for k,v in self._keys.items() if id(v) in live}

    def get_texture(self, name):
        if self.texture_cache is None:
            raise RuntimeError("No renderer attached")
        if self.registry[name].kind != "image":
            raise ValueError("Expected image asset")
        return self.texture_cache.get(("asset", name), self.get(name))

    def ready(self, group):
        return self.groups.get(group, set()) <= self.loaded.keys()

    def preload(self, group):
        return LoadingJob(self, sorted(self.groups.get(group, ())))

    def acquire(self, group):
        if group is not None:
            self.references[group] = self.references.get(group, 0) + 1

    def release(self, group):
        if group not in self.references:
            return
        self.references[group] -= 1
        if self.references[group] <= 0:
            del self.references[group]
            self.unload_group(group)

    def unload_group(self, group, *, keep_groups=()):
        keep = self.persistent.union(
            *(self.groups.get(g, set()) for g in (*keep_groups, *self.references))
        )
        for name in self.groups.get(group, set()) - keep:
            if name in self.loaded:
                self.loaded.pop(name)
                if self.texture_cache is not None:
                    self.texture_cache.invalidate(("asset", name))
                publish(self, "asset.unloaded", name=name)
        live = {id(value) for value in self.loaded.values()}
        self._keys = {k: v for k, v in self._keys.items() if id(v) in live}

    def memory_bytes(self):
        seen = set()

        def size(value):
            if id(value) in seen:
                return 0
            seen.add(id(value))
            if hasattr(value, "get_pitch"):
                return value.get_pitch() * value.get_height()
            if hasattr(value, "get_raw"):
                return len(value.get_raw())
            n = sys.getsizeof(value)
            if isinstance(value, dict):
                n += sum(size(k) + size(v) for k, v in value.items())
            elif isinstance(value, (list, tuple)):
                n += sum(size(v) for v in value)
            return n

        return sum(size(v) for v in self.loaded.values())


class LoadingJob:
    def __init__(self, manager, names):
        self.manager = manager
        self.names = names
        self.index = 0
        self.current = None
        self.error = None
        self.started = perf_counter()

    @property
    def done(self):
        return self.index == len(self.names)

    @property
    def progress(self):
        return self.index / len(self.names) if self.names else 1.0

    @property
    def elapsed(self):
        return perf_counter() - self.started

    def update(self, budget_ms=2):
        start = perf_counter()
        while not self.done and self.error is None:
            self.current = self.names[self.index]
            try:
                self.manager.get(self.current)
            except Exception as exc:
                self.error = exc
                raise
            self.index += 1
            if (perf_counter() - start) * 1000 >= budget_ms:
                break
