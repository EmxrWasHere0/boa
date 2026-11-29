# BOA Preview 2
C opens the camera/atlas demo from the transition test. WASD moves, Q/E zooms, Space shakes, Esc returns. F3 shows GPU cache counters.
Camera is opt-in: transform world rectangles with scene.camera.transform_rect(rect); UI stays in virtual coordinates. Camera motion in dirty scenes requires invalidate().
SpriteSheet(source, (w,h)) or SpriteSheet(source, atlas={"idle": (x,y,w,h)}). Frames are cached surfaces; treat as immutable.
GraphicsLibrary.draw_texture(key, surface, rect) queues a GPU overlay for one present call, above the CPU canvas (including HUD). Use only for explicit overlays; not integrated into scene layers or transitions. Requeue every frame. Cache uses 64 MiB estimated LRU budget; invalidate(key) after in-place surface changes. AssetManager.get_texture(name) uses asset keys and invalidates on unload. Do not retain texture references after unload if you need memory released.
Existing CPU canvas rendering remains unchanged. No automatic GPU migration, camera input remapping, or layer caching yet. Runtime not verified here (pygame unavailable).
