"""BOA Engine public API (1.0.0). Imports are resolved lazily."""
from importlib import import_module
from .core.version import __version__, __license__, __license_id__

_EXPORTS = {
    'GraphicsLibrary': 'graphics', 'SceneManager': 'scenemgr',
    'Scene': 'scene', 'SceneObject': 'scene', 'RenderLayer': 'scene',
    'AssetManager': 'assetmgr', 'AssetLoadError': 'assetmgr',
    'AudioManager': 'audiomgr', 'Camera': 'camera', 'EventBus': 'eventbus',
    'Event': 'eventbus', 'SettingsManager': 'settingsmgr',
    'InputManager': 'inputmgr', 'ControllerManager': 'controllermgr',
    'SpriteSheet': 'spritesheet', 'Animation': 'animation',
    'AnimationSequence': 'animation', 'Wait': 'animation',
    'ModManager': 'modmgr', 'PluginContext': 'pluginmgr',
    'Profiler': 'profiler', 'TextureCache': 'texturecache',
    'Transition': 'transitions', 'DependencyError': 'dependencies',
}
__all__ = ['__version__', '__license__', '__license_id__', *_EXPORTS]


def __getattr__(name):
    if name not in _EXPORTS:
        raise AttributeError(f'module {__name__!r} has no attribute {name!r}')
    value = getattr(import_module(f'.core.{_EXPORTS[name]}', __name__), name)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()) | set(__all__))
