from collections import deque
from contextlib import contextmanager
from time import perf_counter_ns, thread_time_ns


class Profiler:
    def __init__(self, window=120, enabled=True):
        self.enabled = enabled
        self.frames = deque(maxlen=window)
        self.current = {}
        self.start = None

    def begin(self):
        self.current = {}
        self.start = (perf_counter_ns(), thread_time_ns()) if self.enabled else None

    @contextmanager
    def measure(self, name):
        if self.start is None:
            yield
            return
        start = perf_counter_ns()
        try:
            yield
        finally:
            self.current[name] = (
                self.current.get(name, 0) + (perf_counter_ns() - start) / 1e6
            )

    def end(self):
        if self.start is None:
            return
        wall, cpu = self.start
        self.current["Frame wall"] = (perf_counter_ns() - wall) / 1e6
        self.current["Main CPU"] = (thread_time_ns() - cpu) / 1e6
        self.frames.append(self.current.copy())
        self.start = None

    def summary(self):
        totals, peaks = {}, {}
        for frame in self.frames:
            for key, value in frame.items():
                totals[key] = totals.get(key, 0) + value
                peaks[key] = max(peaks.get(key, 0), value)
        return {key: (total / len(self.frames), peaks[key]) for key, total in totals.items()}
