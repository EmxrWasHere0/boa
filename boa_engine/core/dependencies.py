"""Deterministic dependency-first ordering, low priority first."""

from packaging.version import Version


class DependencyError(ValueError):
    pass


def resolve(mods, requested, engine_version):
    engine = Version(engine_version)
    selected, visiting = set(), set()

    def visit(key):
        if key in visiting:
            raise DependencyError(f"Cyclic dependency: {key}")
        if key in selected:
            return
        if key not in mods:
            raise DependencyError(f"Missing mod: {key}")
        mod = mods[key]
        if not mod.engine.contains(engine, prereleases=True):
            raise DependencyError(
                f"{key}: requires mod API '{mod.engine}', current mod API is {engine}"
            )
        visiting.add(key)
        for dep, constraint in sorted(mod.dependencies.items()):
            if dep not in mods:
                raise DependencyError(f"{key}: missing dependency {dep}")
            if not constraint.contains(mods[dep].version, prereleases=True):
                raise DependencyError(f"{key}: incompatible dependency {dep}")
            visit(dep)
        visiting.remove(key)
        selected.add(key)

    for key in sorted(requested):
        visit(key)
    for key in sorted(selected):
        conflicts = selected.intersection(mods[key].conflicts)
        if conflicts:
            raise DependencyError(f"{key}: conflicts with {sorted(conflicts)}")
    order = []
    while selected:
        ready = [k for k in selected if set(mods[k].dependencies).issubset(order)]
        if not ready:
            raise DependencyError("Cyclic dependency")
        key = min(ready, key=lambda k: (mods[k].priority, k))
        order.append(key)
        selected.remove(key)
    return tuple(order)
