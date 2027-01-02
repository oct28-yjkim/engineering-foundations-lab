"""심화 강의에서 강조하는 분모, 표본 짝, 누락 사건을 검사한다."""
import contextlib
import io
import unittest
from unittest.mock import patch

import systems


class SystemsTests(unittest.TestCase):
    def test_percentiles_keep_original_pair(self):
        sample = [(2, i, 1) for i in range(98)] + [(130, 99, 3), (120, 100, 4)]
        self.assertEqual(systems.ranked(sample, 99), (120, 100, 4))
        self.assertEqual(systems.ranked(sample[:-1], 99)[0], 130)
        self.assertEqual(systems.ranked([2] * 99 + [120], 99), 2)
        with self.assertRaises(ValueError):
            systems.ranked([], 99)

    def test_benchmark_input(self):
        with patch("systems.orders.request", return_value=(1, 2, 1)) as request:
            with contextlib.redirect_stdout(io.StringIO()):
                systems.bench()
        modes = [call.args[0] for call in request.call_args_list]
        self.assertEqual(len(modes), 401)
        self.assertEqual([i for i, mode in enumerate(modes) if mode == "B"], [137, 237, 284])

    def test_quota_and_pressure_have_different_denominators(self):
        start, trial, back = systems.records("windows.csv")
        self.assertEqual(systems.uses(start), (0.5, 0.8, 0.3, 0.05))
        self.assertEqual(systems.uses(trial), (1.0, 0.4, 0.0, 0.002))
        self.assertEqual(systems.uses(back)[2], 0.28)

    def test_waits_are_paired_per_thread(self):
        events = systems.records("events.csv")
        self.assertEqual(systems.intervals(events, 42), [(70, 20), (5, 2)])
        self.assertEqual(systems.intervals(events, 77), [(3, 1)])
        for bad in (events[:-1], events[1:], list(reversed(events))):
            with self.assertRaises(ValueError):
                systems.intervals(bad, 42)
