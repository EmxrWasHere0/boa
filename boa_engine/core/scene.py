from dataclasses import dataclass

@dataclass
class RenderLayer:
    z_index: int = 0
    visible: bool = True

class SceneObject:
    def __init__(self, *, z_index=0, visible=True, enabled=True):
        self.z_index = z_index
        self.visible = visible
        self.enabled = enabled

    def handle_event(self, event):
        return False

    def update(self, dt):
        pass

    def render(self, surface):
        pass


class Scene:
    def __init__(self, manager, input_manager, graphics=None):
        self.manager = manager
        self.input = input_manager
        self.objects = {}
        self.layers = {"default": RenderLayer()}
        self._object_layers = {}
        self.graphics = graphics
        from .camera import Camera
        g = graphics or getattr(manager, "graphics", None)
        self.camera = Camera(getattr(g, "virtual_size", (1280, 720)))
        self._background = None
        self.render_mode = "continuous"
        self.asset_group = None
        self.loading_mode = "lazy"
        self._assets_built = False
        self._render_revision = 0
        self._layer_revisions = {}
        self._layer_cache = {}
        self._base_cache = None
        self._camera_layers = set()
        self.layer_stats = {"redrawn": 0, "cached": 0}
        self._gpu_layers = {}
        from .ui.focus import FocusManager

        self.focus = FocusManager(self)

    def set_asset_group(self, group):
        self.asset_group = group

    def set_loading_mode(self, mode):
        if mode not in ("lazy", "preload", "persistent"):
            raise ValueError("Unknown loading mode")
        self.loading_mode = mode

    def build(self):
        """Create UI after assets are ready; called before on_enter, again after release."""
        pass

    def release_assets(self):
        """Release build-owned objects; subclasses clear extra references here."""
        self.focus.select(None)
        self.objects.clear()
        self._object_layers.clear()
        self._gpu_layers.clear()
        self.clear_render_cache()
        self._background = None
        self._assets_built = False
        self.invalidate()

    def invalidate(self, layer=None):
        if layer is None:
            self._render_revision += 1
        else:
            if layer not in self.layers:
                raise KeyError(layer)
            self._layer_revisions[layer] = self._layer_revisions.get(layer, 0) + 1

    def bind_camera_layer(self, layer):
        if layer not in self.layers:
            raise KeyError(layer)
        self._camera_layers.add(layer)
        self.invalidate(layer)

    def camera_signature(self):
        return (tuple(self.camera.position), self.camera.zoom, tuple(self.camera.offset))

    def clear_render_cache(self):
        self._layer_cache.clear()
        self._base_cache = None
        self._composition = []

    def set_gpu_sprite(self, name, key, image, rect, *, layer="default"):
        """Persistent sprite, above CPU objects in its layer."""
        import pygame
        if layer not in self.layers:
            raise KeyError(layer)
        self._gpu_layers[name] = (layer, key, image, pygame.Rect(rect))

    def remove_gpu_sprite(self, name):
        self._gpu_layers.pop(name, None)

    def _gpu_signature(self):
        return tuple((n, l, k, id(im), tuple(r)) for n, (l,k,im,r) in self._gpu_layers.items())

    def set_render_mode(self, mode):
        if mode not in ("continuous", "dirty"):
            raise ValueError("Expected continuous or dirty")
        self.render_mode = mode
        self.invalidate()

    def render_signature(self):
        # Track built-in UI state; custom drawing requires invalidate().
        def state(obj):
            rect = getattr(obj, "rect", None)
            image = getattr(obj, "image", None)
            return (
                id(obj),
                obj.visible,
                obj.z_index,
                tuple(rect) if rect is not None else None,
                id(image),
                image.get_alpha() if image is not None else None,
                getattr(obj, "focused", None),
                tuple((k, state(v)) for k, v in getattr(obj, "objects", {}).items()),
            )

        return (
            self._render_revision,
            tuple(self._layer_revisions.items()),
            self.camera_signature(),
            self._gpu_signature(),
            tuple((k, v.z_index, v.visible) for k, v in self.layers.items()),
            tuple(self._object_layers.items()),
            id(self._background),
            self.focus.mode,
            self.focus.controller,
            tuple((k, state(v)) for k, v in self.objects.items()),
        )

    def add_button(self, name, *, layer="default", **kwargs):
        from .ui.button import Button

        return self.add(name, Button(self._get_graphics(), **kwargs), layer=layer)

    def add_container(self, name, *, layer="default", **kwargs):
        from .ui.container import Container

        return self.add(name, Container(self._get_graphics(), **kwargs), layer=layer)

    def add_animation(self, name, animation, *, layer="default", **kwargs):
        from .ui.animated import Animated

        return self.add(name, Animated(animation, **kwargs), layer=layer)

    def set_guide_bar(self, controller=(), **kwargs):
        from .ui.guidebar import GuideBar

        self.remove("__guide_bar__")
        return self.add("__guide_bar__", GuideBar(self, controller, **kwargs))

    def clear_guide_bar(self):
        return self.remove("__guide_bar__")

    def _get_graphics(self):
        graphics = (
            self.graphics
            if self.graphics is not None
            else getattr(self.manager, "graphics", None)
        )
        if graphics is None:
            raise RuntimeError(
                "Pass graphics to Scene or SceneManager before adding UI objects"
            )
        return graphics

    def add_image(self, name, source, *, layer="default", **kwargs):
        from .ui.image import Image

        return self.add(name, Image(source, self._get_graphics(), **kwargs), layer=layer)

    def add_text(self, name, text, *, layer="default", **kwargs):
        from .ui.text import Text

        return self.add(name, Text(text, self._get_graphics(), **kwargs), layer=layer)

    def set_background(self, source, **kwargs):
        from .ui.background import Background

        self._background = Background(source, **kwargs)
        return self._background

    def clear_background(self):
        self._background = None

    def create_layer(self, name, z_index=0, *, visible=True):
        if name in self.layers:
            raise ValueError(f"Layer already exists: {name}")
        self.layers[name] = RenderLayer(z_index, visible)
        self.invalidate()
        return self.layers[name]

    def set_object_layer(self, name, layer):
        if name not in self.objects or layer not in self.layers:
            raise KeyError((name, layer))
        old = self._object_layers.get(name, "default")
        self._object_layers[name] = layer
        self.invalidate(old)
        self.invalidate(layer)

    def add(self, name, obj, *, layer="default"):
        if layer not in self.layers:
            raise KeyError(layer)
        if name in self.objects:
            raise ValueError(f"Object already exists: {name}")
        self.objects[name] = obj
        self._object_layers[name] = layer
        return obj

    def get(self, name, default=None):
        return self.objects.get(name, default)

    def remove(self, name):
        self._object_layers.pop(name, None)
        return self.objects.pop(name, None)

    def clear(self):
        self.objects.clear()
        self._object_layers.clear()
        self._gpu_layers.clear()
        self.clear_render_cache()

    def switch(self, name, group=None, **kwargs):
        if group is None:
            if self.manager.current is None:
                return False
            group = self.manager.current[0]
        return self.manager.switch(name, group, **kwargs)

    def popup(self, *args, **kwargs):
        return self.manager.overlay.popup(*args, **kwargs)

    def toast(self, *args, **kwargs):
        return self.manager.overlay.toast(*args, **kwargs)

    def quit(self):
        self.manager.quit()

    def _ordered_objects(self, reverse=False):
        ordered = sorted((item for item in self.objects.items() if self.layers[self._object_layers.get(item[0], "default")].visible), key=lambda item: (self.layers[self._object_layers.get(item[0], "default")].z_index, item[1].z_index))
        return ordered[::-1] if reverse else ordered

    def _dispatch_event(self, event):
        if (
            self.focus.buttons() or self.get("__guide_bar__") is not None
        ) and self.focus.handle_event(event):
            return
        for name, obj in self._ordered_objects(reverse=True):
            if self.manager.active_scene is not self or not self.manager.running:
                return
            if self.objects.get(name) is obj and obj.enabled and obj.visible:
                if obj.handle_event(event):
                    return
        if self.manager.active_scene is self and self.manager.running:
            self.handle_event(event)

    def _dispatch_update(self, dt):
        self.camera.update(dt)
        if self.focus.buttons() or self.get("__guide_bar__") is not None:
            self.focus.refresh()
        for name, obj in list(self.objects.items()):
            if self.manager.active_scene is not self or not self.manager.running:
                return
            if self.objects.get(name) is obj and obj.enabled:
                obj.update(dt)
                if hasattr(obj, "animation"):
                    self.invalidate(self._object_layers.get(name, "default"))
        if self.manager.active_scene is self and self.manager.running:
            self.update(dt)

    def _dispatch_render(self, surface):
        import pygame
        dirty = self.render_mode == "dirty"
        if not self._gpu_layers and (not dirty or len(self.layers) == 1):
            return self._legacy_dispatch_render(surface)
        size = surface.get_size()
        camera = self.camera_signature()
        # Custom scene rendering remains the base pass. Its camera dependency
        # is conservative unless explicit camera layers have been bound.
        base_key = (size, self._render_revision, id(self._background),
                    camera if not self._camera_layers else None)
        if not dirty or self._base_cache is None or self._base_cache[0] != base_key:
            base = pygame.Surface(size, pygame.SRCALPHA)
            if self._background is not None and self._background.visible:
                self._background.render(base)
            self.render(base)
            self._base_cache = (base_key, base) if dirty else None
        else:
            base = self._base_cache[1]
        surface.blit(base, (0, 0))
        self._composition = [("base", base, base.get_rect())]
        redrawn = cached = 0
        # Reuse the existing built-in object signature logic.
        states = dict(self.render_signature()[-1])
        for layer, config in sorted(self.layers.items(), key=lambda item: item[1].z_index):
            if not config.visible:
                continue
            objects = [(n,o) for n,o in self._ordered_objects() if self._object_layers.get(n,"default") == layer]
            if not objects and not any(l == layer for l,k,im,r in self._gpu_layers.values()):
                continue
            key = (size, self._render_revision, self._layer_revisions.get(layer,0),
                   self.focus.mode, self.focus.controller,
                   camera if layer in self._camera_layers else None,
                   tuple((n,states[n]) for n,o in objects))
            entry = self._layer_cache.get(layer)
            if not dirty or entry is None or entry[0] != key:
                image = pygame.Surface(size, pygame.SRCALPHA)
                for n,obj in objects:
                    if self.manager.active_scene is not self:
                        return
                    if self.objects.get(n) is obj and obj.visible:
                        obj.render(image)
                if dirty:
                    self._layer_cache[layer] = (key,image)
                redrawn += 1
            else:
                image = entry[1]
                cached += 1
            surface.blit(image,(0,0))
            self._composition.append((("layer",layer),image,image.get_rect()))
            for l,k,im,r in self._gpu_layers.values():
                if l == layer:
                    surface.blit(im if im.get_size() == r.size else pygame.transform.scale(im,r.size),r)
                    self._composition.append((("sprite",k),im,r))
        self.layer_stats = {"redrawn":redrawn,"cached":cached}

    def _legacy_dispatch_render(self, surface):
        if self._background is not None and self._background.visible:
            self._background.render(surface)
        self.render(surface)
        for name, obj in self._ordered_objects():
            if self.manager.active_scene is not self:
                return
            if self.objects.get(name) is obj and obj.visible:
                obj.render(surface)

    def listen(self, name, callback, *, priority=0, once=False):
        return self.manager.events.on(
            name, callback, priority=priority, once=once, owner=self
        )

    def on_enter(self):
        pass

    def on_exit(self):
        pass

    def handle_event(self, event):
        pass

    def update(self, dt):
        pass

    def render(self, surface):
        pass
