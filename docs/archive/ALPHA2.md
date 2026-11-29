# BOA 1.0.0a2 — Reliability Update

Based on Alpha 1. Public imports and mod API version 0.14.0 retained.

- `SceneManager.quit()` still requests loop termination. Call `SceneManager.shutdown()` in the outer finally block for final teardown, before graphics.quit() and pygame.quit(). It exits the active scene, releases scene resources, stops plugins and audio, and clears pending events/listeners. Repeated calls are no-ops. Exceptions from scene teardown still propagate; subsequent cleanup runs in finally blocks.
- `EventBus.clear()` removes listeners and queued/scheduled payloads without resetting counters.
- Plugin cleanup reports hook failures and retains earlier errors; shutdown clears session trust. Plugins remain unsandboxed.
- Graphics quit drops pending composition references; audio shutdown clears callback and event references.
- Pending events are discarded at final teardown, not delivered. engine.shutdown remains synchronous at quit request.

Verification: 13 unittest cases passed, compileall passed. New tests use mocks for scene shutdown and plugin cleanup. pygame is unavailable in the build environment; real graphics/audio and prior local UI/profiler tests must be run by the user. No measured performance or memory-leak claims. This is an incremental audit, not a complete code audit. Archive is an overlay for the existing game project.
