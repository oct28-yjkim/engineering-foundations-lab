import unittest

from windows import ORDERS, windows


class WindowTests(unittest.TestCase):
    def test_two_clocks(self):
        self.assertEqual(windows(ORDERS, "event"), {0: 1, 60: 1})
        self.assertEqual(windows(ORDERS, "processing"), {60: 2})

    def test_exact_boundary(self):
        self.assertEqual(windows([(1, 59, 60), (2, 60, 60)], "event"), {0: 1, 60: 1})

    def test_empty_and_unsorted(self):
        self.assertEqual(windows([], "event"), {})
        self.assertEqual(windows(reversed(ORDERS), "event"), {0: 1, 60: 1})

    def test_invalid(self):
        with self.assertRaises(ValueError):
            windows(ORDERS, "arrival")
        with self.assertRaises(ValueError):
            windows(ORDERS, "event", width=0)
