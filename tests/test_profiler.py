import unittest
from boa_engine.core.profiler import Profiler


class ProfilerTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(Profiler().summary(), {})

    def test_missing_metrics_and_window(self):
        p = Profiler(window=2)
        p.frames.extend([{"old": 9}, {"a": 4, "b": 2}, {"a": 2}])
        self.assertEqual(p.summary(), {"a": (3, 4), "b": (1, 2)})
