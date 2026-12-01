# Public API reference

Import the following names from `boa_engine`. API signatures are based on the public interfaces exposed by BOA Engine; see implementation for detailed semantics.

## Quick start

Run `python examples/minimal_game.py` after installing. Use `SceneManager.shutdown()` for cleanup; `quit()` stops the loop.

## Exported classes

### `GraphicsLibrary`
Source: `boa_engine/core/graphics.py`.

- `__init__(self, title='BOA Engine', virtual_size=(1280, 720), window_size=(1280, 720), vsync=True, accelerated=True, fullscreen=False)`
- `get_desktop_resolution()`
- `get_window_size(self)`
- `set_window_size(self, width, height)`
- `set_fullscreen(self, enabled=True)`
- `is_aspect_ratio(self, size, ratio=(16, 9), tolerance=0.01)`
- `should_suggest_fullscreen(self, ratio=(16, 9))`
- `check_aspect_ratio(self, ratio=(16, 9))`
- `update_viewport(self)`
- `clear(self, color=(0, 0, 0))`
- `set_adaptive_fps(self, idle=30, active=60, maximum=120)`
- `disable_adaptive_fps(self)`
- `frame_limit(self, manager, fixed, dt=0.0, changed=False)`
- `draw_texture(self, key, surface, rect)`
- `present(self, *, upload=True)`
- `screen_to_virtual(self, pos)`
- `virtual_to_screen(self, pos)`
- `place(self, size, anchor='center', margin=(0, 0))`
- `handle_event(self, event)`
- `quit(self)`

### `SceneManager`
Source: `boa_engine/core/scenemgr.py`.

- `__init__(self, graphics=None, *, settings=None)`
- `set_loading_renderer(self, renderer)`
- `create_group(self, name)`
- `remove_group(self, name)`
- `active_scene(self)`
- `register(self, name, scene, group)`
- `pop(self, name, group)`
- `replace(self, name, new_scene, group)`
- `switch(self, name, group, *, transition=None, duration=0.5)`
- `handle_event(self, event)`
- `update(self, dt)`
- `render(self, surface)`
- `draw_frame(self, surface, color=(20, 20, 30))`
- `quit(self)`
- `shutdown(self)`

### `Scene`
Source: `boa_engine/core/scene.py`.

- `__init__(self, manager, input_manager, graphics=None)`
- `set_asset_group(self, group)`
- `set_loading_mode(self, mode)`
- `build(self)`
- `release_assets(self)`
- `invalidate(self, layer=None)`
- `bind_camera_layer(self, layer)`
- `camera_signature(self)`
- `clear_render_cache(self)`
- `set_gpu_sprite(self, name, key, image, rect, *, layer='default')`
- `remove_gpu_sprite(self, name)`
- `set_render_mode(self, mode)`
- `render_signature(self)`
- `add_button(self, name, *, layer='default', **kwargs)`
- `add_container(self, name, *, layer='default', **kwargs)`
- `add_animation(self, name, animation, *, layer='default', **kwargs)`
- `set_guide_bar(self, controller=(), **kwargs)`
- `clear_guide_bar(self)`
- `add_image(self, name, source, *, layer='default', **kwargs)`
- `add_text(self, name, text, *, layer='default', **kwargs)`
- `set_background(self, source, **kwargs)`
- `clear_background(self)`
- `create_layer(self, name, z_index=0, *, visible=True)`
- `set_object_layer(self, name, layer)`
- `add(self, name, obj, *, layer='default')`
- `get(self, name, default=None)`
- `remove(self, name)`
- `clear(self)`
- `switch(self, name, group=None, **kwargs)`
- `popup(self, *args, **kwargs)`
- `toast(self, *args, **kwargs)`
- `quit(self)`
- `listen(self, name, callback, *, priority=0, once=False)`
- `on_enter(self)`
- `on_exit(self)`
- `handle_event(self, event)`
- `update(self, dt)`
- `render(self, surface)`

### `SceneObject`
Source: `boa_engine/core/scene.py`.

- `__init__(self, *, z_index=0, visible=True, enabled=True)`
- `handle_event(self, event)`
- `update(self, dt)`
- `render(self, surface)`

### `RenderLayer`
Source: `boa_engine/core/scene.py`.


### `AssetManager`
Source: `boa_engine/core/assetmgr.py`.

- `__init__(self)`
- `register(self, name, path, *, type='image', group='global', persistent=False, **options)`
- `get(self, name)`
- `set_overrides(self, overrides)`
- `get_texture(self, name)`
- `ready(self, group)`
- `preload(self, group)`
- `acquire(self, group)`
- `release(self, group)`
- `unload_group(self, group, *, keep_groups=())`
- `memory_bytes(self)`

### `AssetLoadError`
Source: `boa_engine/core/assetmgr.py`.


### `AudioManager`
Source: `boa_engine/core/audiomgr.py`.

- `__init__(self, assets=None, *, channels=32, mixer=None)`
- `available(self)`
- `require(self)`
- `create_bus(self, name, *, volume=1.0)`
- `gain(self, bus)`
- `set_volume(self, bus, value)`
- `on(self, event, callback)`
- `off(self, event, callback)`
- `mute(self, bus='master', muted=True)`
- `unmute(self, bus='master')`
- `pause_bus(self, bus='master')`
- `resume_bus(self, bus='master')`
- `stop_bus(self, bus='master')`
- `music_path(self, source)`
- `play(self, source, *, bus='sfx', volume=1.0, loop=False, priority=0, fade=0, pan=0)`
- `update(self, dt=0)`
- `shutdown(self)`

### `Camera`
Source: `boa_engine/core/camera.py`.

- `__init__(self, size)`
- `move(self, x, y)`
- `set_zoom(self, zoom)`
- `follow(self, target, smooth=8.0)`
- `shake(self, intensity=5, duration=0.3)`
- `update(self, dt)`
- `world_to_screen(self, pos)`
- `screen_to_world(self, pos)`
- `transform_rect(self, rect)`

### `EventBus`
Source: `boa_engine/core/eventbus.py`.

- `__init__(self)`
- `on(self, name, callback, *, priority=0, owner=None, once=False)`
- `once(self, name, callback, **kwargs)`
- `off(self, name, callback=None)`
- `clear_owner(self, owner)`
- `clear(self)`
- `emit(self, topic, **data)`
- `post(self, topic, **data)`
- `schedule(self, topic, *, delay, **data)`
- `update(self, dt, *, limit=1024)`
- `stats(self)`

### `Event`
Source: `boa_engine/core/eventbus.py`.


### `SettingsManager`
Source: `boa_engine/core/settingsmgr.py`.

- `__init__(self, path=None, *, app_name=None, version=1, autosave=False)`
- `register(self, key, default, *, min_value=None, max_value=None, choices=None, validator=None, on_change=None)`
- `get(self, key)`
- `set(self, key, value)`
- `apply(self, key=None)`
- `reset(self, key=None)`
- `add_migration(self, from_version, callback)`
- `load(self, *, apply=True)`
- `save(self)`

### `InputManager`
Source: `boa_engine/core/inputmgr.py`.

- `__init__(self, controller_manager)`
- `bind_action(self, settings, action, *, keyboard=None, gamepad=None)`
- `just_action_pressed(self, action, event, instance_id=None)`
- `is_pressed(self, key)`
- `just_pressed(self, key, event)`
- `is_mouse_pressed(self, button)`
- `is_button_pressed(self, gamepad, button)`
- `get_axis(self, gamepad, axis)`
- `add_controller(self, device_index)`
- `remove_controller(self, instance_id)`
- `just_controller_pressed(self, button: str, event: pygame.event.Event, instance_id: int | None=None)`
- `is_controller_pressed(self, button: str, instance_id: int)`
- `get_controller_axis(self, axis: str, instance_id: int)`
- `handle_event(self, event)`

### `ControllerManager`
Source: `boa_engine/core/controllermgr.py`.

- `__init__(self, assets_path='assets/controllers')`
- `detect_controller(self, name: str)`
- `add_controller(self, device_index: int)`
- `remove_controller(self, instance_id)`
- `handle_event(self, event)`
- `get_controller(self, instance_id)`
- `get_controller_type(self, instance_id)`
- `get_button_image(self, instance_id: int, button: str, size=(48, 48))`
- `get_all_controllers(self)`
- `shutdown(self)`

### `SpriteSheet`
Source: `boa_engine/core/spritesheet.py`.

- `__init__(self, source, frame_size=None, *, atlas=None)`
- `get_frame(self, key)`
- `get_frames(self, start, count)`

### `Animation`
Source: `boa_engine/core/animation.py`.

- `__init__(self, image: pygame.Surface, rect: pygame.Rect, animation: str='fade-in', duration: float=1.0, easing: str='ease-out', distance: int=100)`
- `update(self, dt: float)`
- `progress(self)`
- `reset(self)`
- `blit(self, surface: pygame.Surface)`

### `AnimationSequence`
Source: `boa_engine/core/animation.py`.

- `__init__(self, *steps)`
- `current(self)`
- `update(self, dt: float)`
- `reset(self)`
- `blit(self, surface)`

### `Wait`
Source: `boa_engine/core/animation.py`.

- `__init__(self, duration: float)`
- `update(self, dt: float)`
- `reset(self)`

### `ModManager`
Source: `boa_engine/core/modmgr.py`.

- `__init__(self, root='mods', engine_version=MOD_API_VERSION)`
- `discover(self)`
- `list(self)`
- `get(self, mod_id)`
- `set_enabled(self, ids)`
- `enable(self, mod_id)`
- `disable(self, mod_id)`
- `trust_plugin(self, mod_id)`
- `revoke_plugin(self, mod_id)`
- `attach_settings(self, settings, profile='default')`
- `restore_profile(self)`
- `save_profile(self)`

### `PluginContext`
Source: `boa_engine/core/pluginmgr.py`.

- `__init__(self, manager, mod)`
- `listen(self, topic, callback, **kwargs)`

### `Profiler`
Source: `boa_engine/core/profiler.py`.

- `__init__(self, window=120, enabled=True)`
- `begin(self)`
- `measure(self, name)`
- `end(self)`
- `summary(self)`

### `TextureCache`
Source: `boa_engine/core/texturecache.py`.

- `__init__(self, renderer, budget=64 * 1024 ** 2)`
- `get(self, key, surface)`
- `invalidate(self, key)`
- `clear(self)`
- `stats(self)`

### `Transition`
Source: `boa_engine/core/transitions.py`.

- `__init__(self, effect, duration, outgoing)`
- `progress(self)`
- `draw(self, surface, incoming)`

### `DependencyError`
Source: `boa_engine/core/dependencies.py`.

