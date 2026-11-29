# BOA 1.0.0a3

HUD: current-row text cache, backing surface reuse when dimensions match, revision-based dirty frame invalidation, compact layout and automatic font/column fitting. System metrics sampled every second by default; main example refreshes HUD every 0.5 s. If content cannot fit even at minimum font and maximum columns, it is clipped to the available bounds. No F5 toggle or scrolling in this build. Debug caches released on hide. Profiler summary uses one pass over samples. Central version label; mod API stays 0.14.0. Adaptive FPS unchanged.

Baseline: HUD off CPU 5.03%, RSS 121.09 MiB; on CPU 11.93%, RSS 126.76 MiB. Compare with same PID, scene, FPS and refresh interval after warmup. Different default refresh intervals affect comparisons. No measured improvement claimed. pygame unavailable in build environment; actual HUD rendering and stress tests remain pending. 15 non-graphical unit tests and compileall passed.
