# BOA 1.0.0 Alpha 1

Based on the tested 0.14 RC1. Additive public API facade (`boa`), lazy exports, centralized version metadata. Existing `core` imports retain class identity. Mod compatibility remains explicitly at 0.14.0 during alpha; release version is 1.0.0a1 (PEP 440).

## Audit findings / remaining work
- pygame is not installed in the build environment: graphics, audio, camera, UI and SDL lifecycle require local regression tests.
- Existing archive omits game scenes (splash/menu and earlier event tests) imported by main.py; overlay onto existing project, not standalone.
- Existing archive has only seven mod tests; preserve local UI/profiler tests.
- Plugin trust is session-only and plugins are not sandboxed. Arbitrary plugin side effects cannot be rolled back.
- Mod compatibility constraints for existing examples exclude 1.0; keep the 0.14 mod API version until migration policy is decided.
- UI package prints on import; cleanup deferred to avoid changing existing behavior in this first alpha.
- Packaging, public API stability review, resource lifecycle and performance audit remain open.

## Tests
`python -m unittest discover -s tests -v` from project root. Public API identity tests cover non-graphics exports; other exports require pygame runtime validation.
