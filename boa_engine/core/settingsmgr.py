from .eventbus import publish

"""Independent, versioned JSON settings registry."""
import copy
import json
import math
import os
import sys
import tempfile
from pathlib import Path


def config_path(app_name):
    if not app_name or app_name in (".", "..") or any(c in app_name for c in "/\\"):
        raise ValueError("Invalid application name")
    if sys.platform == "win32":
        root = Path(os.environ.get("APPDATA", Path.home() / "AppData/Roaming"))
    elif sys.platform == "darwin":
        root = Path.home() / "Library/Application Support"
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return root / app_name / "settings.json"


class SettingsManager:
    def __init__(self, path=None, *, app_name=None, version=1, autosave=False):
        self.path = (
            Path(path)
            if path is not None
            else (config_path(app_name) if app_name else None)
        )
        self.version = version
        self.autosave = autosave
        self.schema = {}
        self._values = {}
        self._unknown = {}
        self.migrations = {}
        self.dirty = False

    def register(
        self,
        key,
        default,
        *,
        min_value=None,
        max_value=None,
        choices=None,
        validator=None,
        on_change=None,
    ):
        if key in self.schema:
            raise ValueError(f"Duplicate setting: {key}")
        spec = (
            copy.deepcopy(default),
            min_value,
            max_value,
            choices,
            validator,
            on_change,
        )
        self.schema[key] = spec
        try:
            self._values[key] = self._validate(key, self._unknown.get(key, default))
        except (ValueError, TypeError):
            try:
                self._values[key] = self._validate(key, default)
            except Exception:
                del self.schema[key]
                raise
        self._unknown.pop(key, None)
        return self.get(key)

    def _validate(self, key, value):
        default, lo, hi, choices, validator, _ = self.schema[key]
        if type(default) is float and type(value) is int:
            value = float(value)
        if type(value) is not type(default):
            raise TypeError(f"{key}: expected {type(default).__name__}")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError(f"{key}: non-finite value")
        if (lo is not None and value < lo) or (hi is not None and value > hi):
            raise ValueError(f"{key}: outside range")
        if choices is not None and value not in choices:
            raise ValueError(f"{key}: invalid choice")
        if validator is not None and not validator(value):
            raise ValueError(f"{key}: validation failed")
        json.dumps(value, allow_nan=False)
        return copy.deepcopy(value)

    def get(self, key):
        return copy.deepcopy(self._values[key])

    def set(self, key, value):
        value = self._validate(key, value)
        old = self._values[key]
        if old == value:
            return False
        self._values[key] = value
        try:
            self.apply(key)
        except Exception:
            self._values[key] = old
            raise
        self.dirty = True
        publish(
            self,
            "settings.changed",
            key=key,
            old=copy.deepcopy(old),
            value=self.get(key),
        )
        if self.autosave and self.path is not None:
            self.save()
        return True

    def apply(self, key=None):
        for name in [key] if key is not None else self.schema:
            callback = self.schema[name][-1]
            if callback is not None:
                callback(self.get(name))

    def reset(self, key=None):
        for name in [key] if key is not None else self.schema:
            self.set(name, self.schema[name][0])

    def add_migration(self, from_version, callback):
        self.migrations[from_version] = callback

    def load(self, *, apply=True):
        if self.path is None or not self.path.exists():
            if apply:
                self.apply()
            return False
        data = json.loads(self.path.read_text(encoding="utf-8"))
        version, values = data["version"], data["settings"]
        if (
            type(version) is not int
            or not isinstance(values, dict)
            or version > self.version
        ):
            raise ValueError("Unsupported settings file")
        migrated = version != self.version
        while version < self.version:
            if version not in self.migrations:
                raise ValueError(f"Missing migration from {version}")
            values = self.migrations[version](copy.deepcopy(values))
            if not isinstance(values, dict):
                raise ValueError("Invalid migration result")
            version += 1
        candidate = {
            k: self._validate(k, values.get(k, spec[0]))
            for k, spec in self.schema.items()
        }
        self._values = candidate
        self._unknown = {k: v for k, v in values.items() if k not in self.schema}
        self.dirty = migrated
        if apply:
            self.apply()
        return True

    def save(self):
        if self.path is None:
            raise ValueError("No settings path configured")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(
            {"version": self.version, "settings": {**self._unknown, **self._values}},
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=self.path.parent, delete=False
            ) as f:
                tmp = Path(f.name)
                f.write(payload + "\n")
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)
            self.dirty = False
            publish(self, "settings.saved", path=self.path)
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
