"""Data-only mod manifests. No executable code is loaded."""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from packaging.version import Version
from packaging.specifiers import SpecifierSet

ID = re.compile(r"[a-z][a-z0-9_-]{0,63}\Z")


@dataclass(frozen=True)
class Manifest:
    id: str
    name: str
    version: Version
    engine: SpecifierSet
    dependencies: dict
    conflicts: tuple
    priority: int
    path: Path
    author: str = ""
    description: str = ""
    overrides: dict = field(default_factory=dict)
    entrypoint: str = ""

    @classmethod
    def load(cls, path):
        path = Path(path)
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Manifest must be an object")

        def identifier(value):
            if not isinstance(value, str) or not ID.fullmatch(value):
                raise ValueError(f"Invalid mod ID: {value!r}")
            return value

        def string(key, default=None):
            value = data.get(key, default)
            if not isinstance(value, str):
                raise ValueError(f"{key} must be a string")
            return value

        mod_id = identifier(data.get("id"))
        deps = data.get("dependencies", {})
        conflicts = data.get("conflicts", [])
        priority = data.get("priority", 0)
        if (
            not isinstance(deps, dict)
            or not isinstance(conflicts, list)
            or type(priority) is not int
        ):
            raise ValueError("Invalid dependencies, conflicts or priority")
        if any(not isinstance(v, str) for v in deps.values()):
            raise ValueError("Dependency constraints must be strings")
        name = string("name")
        if not name.strip():
            raise ValueError("Empty mod name")
        overrides = data.get("overrides", {})
        if not isinstance(overrides, dict) or any(
            not isinstance(k, str) or not k or not isinstance(v, str)
            for k, v in overrides.items()
        ):
            raise ValueError("Invalid asset overrides")
        entrypoint = string("entrypoint", "")
        from .pluginmgr import local_file

        for relative in overrides.values():
            local_file(path.parent, relative)
        if entrypoint:
            if not entrypoint.endswith(".py"):
                raise ValueError("Expected Python entrypoint")
            local_file(path.parent, entrypoint)
        return cls(
            mod_id,
            name,
            Version(string("version")),
            SpecifierSet(string("engine", "")),
            {identifier(k): SpecifierSet(v) for k, v in deps.items()},
            tuple(identifier(v) for v in conflicts),
            priority,
            path.parent,
            string("author", ""),
            string("description", ""),
            overrides,
            entrypoint,
        )
