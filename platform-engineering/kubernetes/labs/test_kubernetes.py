import unittest

import kubernetes_lab as lab


class Checks(unittest.TestCase):
    def test_fit(self):
        self.assertEqual(lab.placement({"node": (600, 768, "x")}, 600, 768, "x"), {"node": "fit"})
        self.assertEqual(lab.placement({"a": (900, 0, "y")}, 800, 9, "x")["a"], "memory+zone")

    def test_rounding(self):
        self.assertEqual(lab.capacity(3, 70, 60, 0), (4, 1))
        self.assertEqual(lab.capacity(4, 900, 60, 2), (10, 4))

    def test_drain_checks_both(self):
        self.assertEqual(lab.drain(3, 3, 4), (0, 2))
        self.assertEqual(lab.drain(4, 3, 1), (1, 1))
        self.assertEqual(lab.drain(4, 3, 2), (2, 0))
