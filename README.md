# BOA Engine

BOA is a Python game engine built on pygame-ce and SDL2. It provides scenes, dirty rendering, GPU texture caching, input, audio, assets, events, settings, HUD, camera and mod/plugin APIs.

## Release candidate (1.0.0rc1)

Install locally from this source tree:

```sh
python -m pip install .
python -m pip install '.[metrics]' # optional system HUD metrics
python examples/minimal_game.py
```

Use `from boa_engine import Scene, SceneManager, GraphicsLibrary`. Internal modules are under `boa_engine.core`; old top-level `boa` and `core` imports are no longer provided. Distribution: `boa-engine`. No upload has been performed.

Python >=3.10 is the proposed minimum; validate on supported Python versions before release. pygame-ce and pygame should not coexist in the same environment. The standalone demo uses the pygame fallback font; controller artwork and game-specific assets are not included. The legacy `main.py` is a project integration harness and requires missing KaliMera scenes/assets; use the standalone demo instead.

See [API guide](docs/API.md), [release checklist](docs/RELEASE_CHECKLIST.md), and [changelog](CHANGELOG.md). Plugins execute Python code without sandboxing: only trust reviewed plugins. Mod API compatibility remains 0.14.0.

Licensed under GPL-3.0-only; see LICENSE. Verify third-party rights before publishing.
