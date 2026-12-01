<p align="center">
  <img src="https://raw.githubusercontent.com/EmxrWasHere0/boa/refs/heads/master/branding/boa_original.png"
       alt="BOA Engine" width="360">
</p>

<h3 align="center">Build your next 2D game with Python.</h3>

<p align="center">
  <img alt="Release candidate" src="https://img.shields.io/badge/version-1.0.0-403d96">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white">
  <a href="https://pypi.org/project/boa-engine/"><img alt="PyPI" src="https://img.shields.io/pypi/v/boa-engine?color=403d96"></a>
  <a href="LICENSE"><img alt="GPLv3" src="https://img.shields.io/badge/license-GPLv3-blue"></a>
  <img alt="Platforms" src="https://img.shields.io/badge/target-Linux%20%7C%20Windows%20%7C%20macOS-555555">
</p>

<p align="center">
  <a href="#features">Features</a> · <a href="#installation">Installation</a> · <a href="#quick-start">Quick Start</a> · <a href="#documentation">Documentation</a> · <a href="#roadmap">Roadmap</a>
</p>

---

## What is BOA Engine?

BOA Engine is an open-source, code-first 2D game engine built with Python, pygame-ce and SDL2. It provides reusable systems for rendering, scene management, input, audio, user interfaces and extensibility, so developers can focus on building their games rather than rebuilding common infrastructure.

## Features

| System             | Capabilities                                                                                    |
| ------------------ | ----------------------------------------------------------------------------------------------- |
| Rendering          | SDL2 renderer, GPU texture caching, dirty rendering, virtual resolution, adaptive FPS and VSync |
| Scenes             | Scene groups, lifecycle management, layers and transitions                                      |
| Camera & animation | Camera movement, zoom, shake, animations and sprite sheets                                      |
| Input              | Keyboard, mouse and controller input, controller hotplug and input mappings                     |
| Audio              | Sound effects, music, audio buses and playback controls                                         |
| Assets             | Asset groups, lazy loading, preloading and resource lifecycle management                        |
| UI                 | Text, images, buttons, containers, focus, popups, toasts and loading screens                    |
| Events & settings  | Event bus, scheduled events and persistent settings                                             |
| Modding            | Mod manifests, dependency resolution, asset overrides and Python plugins                        |
| Debugging          | Performance profiler, debug HUD and optional system metrics                                     |

## Installation

**Requirements:** Python 3.10 or newer. Use a virtual environment to avoid conflicts with other packages.

### From PyPI

Install the stable build:

```bash
python -m pip install boa-engine
```

For optional system metrics:

```bash
python -m pip install "boa-engine[metrics]"
```

### From source

From the root of the cloned repository:

```bash
python -m venv .venv
```

Activate the environment (`source .venv/bin/activate` on Linux/macOS or `.venv\Scripts\Activate.ps1` in Windows PowerShell), then run:

```bash
python -m pip install .
```

> pygame-ce and pygame share the `pygame` import namespace. Do not install both in the same environment.

## Quick Start

Create a scene using the public API:

```python
from boa_engine import Scene


class Demo(Scene):
    def build(self):
        self.set_render_mode("dirty")
        self.add_text("hello", "Hello, BOA!", font_size=48)
        self.add_text(
            "hint", "ESC to quit", font_size=24,
            anchor="bottomleft", margin=(20, 20),
        )
```

This is a scene definition, not a complete game loop. For the full runnable example, including window creation, input, rendering and cleanup, run the following from the repository root:

```bash
python examples/minimal_game.py
```

Press **Esc** to exit. The example does not require external game assets.

Check your installed version:

```bash
python -c "import boa_engine; print(boa_engine.__version__)"
```

The distribution name is `boa-engine`; the Python import name is `boa_engine`. The legacy top-level `boa` and `core` imports are no longer provided.

## Engine Versioning & Mod API

BOA uses two separate version numbers for different purposes:

- **Engine Version:** The version of the `boa-engine` Python package. It represents the overall engine release (e.g. `1.0.0rc2`).
- **Mod API Version:** The version of the API exposed to mods. It determines compatibility between mods and the engine (e.g. `0.14.0`).

These versions are independent. Updating the engine package does not necessarily mean the Mod API version has changed.

### Mod Manifest Compatibility

Mods must declare the Mod API version they require in their `manifest.json` file using the `engine` field.

Example:

```json
{
  "name": "example-mod",
  "version": "1.0.0",
  "engine": ">=0.14.0,<1"
}
```

The `engine` field refers to the **Mod API Version**, not the `boa-engine` package version.

BOA checks this requirement when loading a mod. If the installed engine's Mod API version does not satisfy the declared requirement, the mod will be rejected with a compatibility error.

### Checking Versions

You can inspect the installed versions from Python:

```python
from boa_engine.core.version import ENGINE_VERSION, MOD_API_VERSION

print("Engine:", ENGINE_VERSION)
print("Mod API:", MOD_API_VERSION)
```

Always check the Mod API version when determining mod compatibility.

## Documentation

- [Public API reference](https://github.com/EmxrWasHere0/boa/blob/master/docs/API.md)
- [Runnable examples](https://github.com/EmxrWasHere0/boa/blob/master/examples/)
- [Changelog](https://github.com/EmxrWasHere0/boa/blob/master/CHANGELOG.md)
- [Release checklist](https://github.com/EmxrWasHere0/boa/blob/master/docs/RELEASE_CHECKLIST.md)

## Development

Install the project in editable mode and run the test suite:

```bash
python -m pip install -e ".[metrics]"
python -m unittest discover -s tests -v
```

See [CONTRIBUTING.md](https://github.com/EmxrWasHere0/boa/blob/master/CONTRIBUTING.md) for contribution guidelines.

## Roadmap

- [x] Core 2D runtime and scene management
- [x] Input, audio, assets and UI systems
- [x] Mod and plugin infrastructure
- [x] Public Python API and package structure
- [x] Release candidate validation and PyPI publication
- [x] BOA Engine 1.0 stable release
- [ ] BOA Studio — visual scene editor, inspector and asset browser
- [ ] Integrated play mode and game export tools

BOA Studio is planned, not part of the current runtime. Code-first development will remain available.

## Security

Third-party plugins can execute arbitrary Python code and are not sandboxed. Only enable plugins from sources you trust. See [SECURITY.md](https://github.com/EmxrWasHere0/boa/blob/master/SECURITY.md) for vulnerability reporting.

## License

BOA Engine is licensed under the [GNU General Public License v3.0](https://github.com/EmxrWasHere0/boa/blob/master/LICENSE) (`GPL-3.0-only`). Third-party components remain subject to their respective licenses; see [THIRD_PARTY_NOTICES.md](https://github.com/EmxrWasHere0/boa/blob/master/THIRD_PARTY_NOTICES.md).

---

<p align="center"><strong>BOA Engine</strong> · Built for Python game development.</p>
