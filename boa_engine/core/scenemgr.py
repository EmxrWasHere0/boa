from contextlib import nullcontext


class SceneManager:
    def __init__(self, graphics=None, *, settings=None):
        from .settingsmgr import SettingsManager

        self.settings = settings if settings is not None else SettingsManager()
        from .eventbus import EventBus

        self.events = EventBus()
        from .modmgr import ModManager

        self.mods = ModManager()
        self.settings.events = self.events
        self.graphics = graphics
        if graphics is not None:
            graphics.events = self.events
        self.scenes = {}
        self.current = None
        self.running = True
        self._scene_cache = None
        self._scene_key = None
        self._frame_key = None
        self._activation = 0
        self.transition = None
        self._pending_transition = None
        self._last_scene_frame = None
        from .overlaymgr import OverlayManager

        self.overlay = OverlayManager(self)
        from .assetmgr import AssetManager
        from .ui.loading import render_loading

        self.assets = AssetManager()
        self.assets.texture_cache = getattr(graphics, "textures", None)
        from .audiomgr import AudioManager

        self.audio = AudioManager(self.assets)
        self.audio.events = self.assets.events = self.events
        from .pluginmgr import PluginManager
        self.mods.assets = self.assets
        self.mods.events = self.events
        self.mods.plugins = PluginManager(self)
        self.loading_renderer = render_loading
        self.loading_job = None
        self._loading_target = None
        self._loading_drawn = False
        self.loading_budget_ms = 2.0
        self.loading_error = None
        self.on_loading_error = None

    def set_loading_renderer(self, renderer):
        self.loading_renderer = renderer

    # Scene groups
    def create_group(self, name):
        if name in self.scenes:
            print(f"> Group already exists: {name}")
            return False

        self.scenes[name] = {}
        print(f"> Group created: {name}")
        return True

    def remove_group(self, name):
        if self.loading_job is not None or self.transition is not None:
            return False
        if name not in self.scenes:
            print(f"> Group doesn't exist: {name}")
            return False

        if self.current and self.current[0] == name:
            self.active_scene.on_exit()
            self._release_scene(self.active_scene)
            self.current = None

        del self.scenes[name]
        print(f"> Group removed: {name}")
        return True

    # Scene properties
    @property
    def active_scene(self):
        if self.current is None:
            return None

        group, name = self.current
        return self.scenes.get(group, {}).get(name)

    # Scene actions
    def register(self, name, scene, group):
        if group not in self.scenes:
            print(f"> Group doesn't exist: {group}")
            return False

        if name in self.scenes[group]:
            print(f"> Scene already exists: {name}")
            return False

        self.scenes[group][name] = scene
        print(f"> Scene registered: {group}/{name}")
        return True

    def pop(self, name, group):
        if self.loading_job is not None or self.transition is not None:
            return False
        if group not in self.scenes:
            return False

        if name not in self.scenes[group]:
            return False

        if self.current == (group, name):
            self.active_scene.on_exit()
            self._release_scene(self.active_scene)
            self.current = None

        del self.scenes[group][name]
        print(f"> Scene removed: {group}/{name}")
        return True

    def replace(self, name, new_scene, group):
        if group not in self.scenes:
            return False

        if name not in self.scenes[group]:
            return False

        is_active = self.current == (group, name)

        if self.loading_job is not None or self.transition is not None:
            return False
        if is_active:
            self.active_scene.on_exit()
            self._release_scene(self.active_scene)
            self.current = None
        self.scenes[group][name] = new_scene
        if is_active:
            return self.switch(name, group)

        print(f"> Scene replaced: {group}/{name}")
        return True

    # Scene arrangements
    def switch(self, name, group, *, transition=None, duration=0.5):
        if group not in self.scenes:
            print(f"> Group doesn't exist: {group}")
            return False

        if name not in self.scenes[group]:
            print(f"> Scene doesn't exist: {group}/{name}")
            return False

        if self.loading_job is not None or self.transition is not None:
            return False
        if self.current == (group, name):
            return True
        if self.transition is not None:
            return False
        self._pending_transition = None
        if transition is not None and self.active_scene is not None:
            from .transitions import Transition
            if self._last_scene_frame is not None:
                self._pending_transition = Transition(transition, duration, self._last_scene_frame.copy())
        target = self.scenes[group][name]
        asset_group = getattr(target, "asset_group", None)
        mode = getattr(target, "loading_mode", "lazy")
        if asset_group and mode == "persistent":
            self.assets.persistent.update(self.assets.groups.get(asset_group, ()))
        if asset_group and mode != "lazy" and not self.assets.ready(asset_group):
            self.loading_job = self.assets.preload(asset_group)
            self._loading_target = (group, name)
            self._loading_drawn = False
            return True
        return self._activate_scene(name, group)

    def _release_scene(self, scene):
        if hasattr(scene, "clear_render_cache"):
            scene.clear_render_cache()
        self.events.clear_owner(scene)
        self.events.post("scene.exit", scene=scene, location=self.current)
        group = getattr(scene, "asset_group", None)
        if group is not None:
            if scene.loading_mode != "persistent":
                scene.release_assets()
            self.assets.release(group)
        self._scene_cache = self._scene_key = self._frame_key = None
        self._last_scene_frame = None

    def _activate_scene(self, name, group):
        target = self.scenes[group][name]
        asset_group = getattr(target, "asset_group", None)
        self.assets.acquire(asset_group)
        try:
            if not getattr(target, "_assets_built", True):
                target.build()
                target._assets_built = True
        except Exception as exc:
            if asset_group is not None:
                target.release_assets()
            self.assets.release(asset_group)
            return self._fail_loading(exc)
        previous = self.current
        if self.active_scene:
            old = self.active_scene
            old.on_exit()
            self._release_scene(old)

        self._activation += 1
        self.current = (group, name)
        self.transition, self._pending_transition = self._pending_transition, None
        self._last_scene_frame = None
        self.active_scene.on_enter()
        self.events.post("scene.enter", scene=target, location=self.current)
        self.events.post("scene.changed", previous=previous, current=self.current)

        print(f"> Switched to {group}/{name}")
        return True

    def _fail_loading(self, exc):
        self._pending_transition = None
        target = self._loading_target
        self.loading_job = self._loading_target = None
        self.loading_error = exc
        if target:
            self.assets.unload_group(self.scenes[target[0]][target[1]].asset_group)
        if self.on_loading_error:
            self.on_loading_error(exc)
        else:
            print(f"Asset loading failed: {exc}")
        if self.active_scene is None:
            self.quit()
        return False

    # Scene lifecycle
    def handle_event(self, event):
        if self.loading_job is not None:
            return
        if self.overlay.handle_event(event):
            return
        if self.transition is not None:
            return
        scene = self.active_scene

        if scene:
            getattr(scene, "_dispatch_event", scene.handle_event)(event)

    def _measure(self, name):
        profiler = getattr(self.graphics, "profiler", None)
        return profiler.measure(name) if profiler is not None else nullcontext()

    def update(self, dt):
        with self._measure("Event dispatch"):
            self.events.update(dt)
        with self._measure("Audio update"):
            self.audio.update(dt)
        if self.loading_job is not None:
            if not self._loading_drawn:
                return
            with self._measure("Asset preload"):
                try:
                    self.loading_job.update(self.loading_budget_ms)
                except Exception as exc:
                    self._fail_loading(exc)
                    return
            if self.loading_job.done:
                group, name = self._loading_target
                self.loading_job = self._loading_target = None
                self._activate_scene(name, group)
            return
        if self.transition is not None:
            self.transition.elapsed += dt
            if self.transition.progress >= 1:
                self.transition = None
                self._frame_key = None
        paused = self.overlay.paused
        with self._measure("Overlay update"):
            self.overlay.update(dt)
        if paused:
            return
        scene = self.active_scene

        if scene:
            with self._measure("Scene only update"):
                getattr(scene, "_dispatch_update", scene.update)(dt)

    def render(self, surface):
        scene = self.active_scene

        if scene:
            with self._measure("Scene only render"):
                getattr(scene, "_dispatch_render", scene.render)(surface)

        with self._measure("Overlay render"):
            self.overlay.render(surface)

    def draw_frame(self, surface, color=(20, 20, 30)):
        """Return True when canvas changed and needs a texture upload."""
        if self.graphics is not None:
            self.graphics._composition = None
        if self.loading_job is not None:
            self.loading_renderer(surface, self.loading_job)
            self._loading_drawn = True
            self._frame_key = None
            return True
        scene = self.active_scene
        if self.transition is not None and scene is not None:
            import pygame
            incoming = self._last_scene_frame
            if incoming is None or incoming.get_size() != surface.get_size():
                incoming = self._last_scene_frame = pygame.Surface(surface.get_size(), depth=32)
            incoming.fill(color)
            scene._dispatch_render(incoming)
            with self._measure("Scene transition"):
                self.transition.draw(surface, incoming)
            self.overlay.render(surface)
            self._frame_key = None
            return True
        if scene is None or getattr(scene, "render_mode", "continuous") != "dirty":
            self._scene_key = self._frame_key = None
            self._scene_cache = None
            with self._measure("Canvas clear"):
                surface.fill(color)
            if scene is not None:
                with self._measure("Scene only render"):
                    scene._dispatch_render(surface)
                if self.active_scene is scene:
                    import pygame
                    if self._last_scene_frame is None or self._last_scene_frame.get_size() != surface.get_size():
                        self._last_scene_frame = pygame.Surface(surface.get_size(), depth=32)
                    self._last_scene_frame.blit(surface, (0, 0))
            with self._measure("Overlay render"):
                self._render_overlay(surface, scene)
            self._prepare_composition(scene, surface, color)
            return True
        key = (
            scene,
            self._activation,
            surface.get_size(),
            tuple(color),
            scene.render_signature(),
        )
        if key != self._scene_key:
            import pygame

            if (
                self._scene_cache is None
                or self._scene_cache.get_size() != surface.get_size()
            ):
                self._scene_cache = pygame.Surface(surface.get_size(), depth=32)
            with self._measure("Scene only render"):
                self._scene_cache.fill(color)
                scene._dispatch_render(self._scene_cache)
            self._last_scene_frame = self._scene_cache
            self._scene_key = key
            self._frame_key = None
        overlay = self.overlay
        # Animated overlays and custom HUD callbacks must keep rendering.
        dynamic = bool(overlay.active_popup or overlay.toasts)
        hud = []
        for name, item in overlay.hud.items.items():
            if item.visible:
                dynamic |= item.callback is not None
                hud.append((name, item.image, getattr(item, "revision", 0), item.anchor, tuple(item.margin)))
        frame_key = (key, tuple(hud))
        if not dynamic and frame_key == self._frame_key:
            self._prepare_composition(scene, surface, color, reuse=True)
            return False
        with self._measure("Scene cache blit"):
            surface.blit(self._scene_cache, (0, 0))
        with self._measure("Overlay render"):
            self._render_overlay(surface, scene)
        self._frame_key = None if dynamic else frame_key
        self._prepare_composition(scene, surface, color)
        return True

    def _render_overlay(self, surface, scene):
        if self.graphics is not None and scene is not None and getattr(scene, "_gpu_layers", None):
            import pygame
            self._gpu_overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            self.overlay.render(self._gpu_overlay)
            surface.blit(self._gpu_overlay, (0, 0))
        else:
            self.overlay.render(surface)

    def _prepare_composition(self, scene, surface, color, reuse=False):
        if self.graphics is None or scene is None or self.active_scene is not scene or not getattr(scene, "_gpu_layers", None):
            return
        self.graphics._composition = (color, [( ("scene", self._activation, key), im, rect) for key,im,rect in scene._composition] + [( ("overlay", self._activation), self._gpu_overlay, self._gpu_overlay.get_rect())])

    def quit(self):
        if self.running:
            print("> Quitting...")
            self.running = False
            self.events.emit("engine.shutdown")

    def shutdown(self):
        """Final teardown, separate from the quit request; safe to repeat."""
        if getattr(self, "_shutdown", False):
            return
        self._shutdown = True
        self.quit()
        scene = self.active_scene
        try:
            if scene is not None:
                try:
                    scene.on_exit()
                finally:
                    self._release_scene(scene)
        finally:
            self.current = None
            self.loading_job = self._loading_target = None
            self.transition = self._pending_transition = None
            self._scene_cache = self._scene_key = self._frame_key = None
            self._last_scene_frame = self._gpu_overlay = None
            try:
                self.mods.plugins.shutdown()
            finally:
                try:
                    self.audio.shutdown()
                finally:
                    self.events.clear()
