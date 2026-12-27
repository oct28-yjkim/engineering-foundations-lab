import unittest

import ai_platform_lab as lab


class Checks(unittest.TestCase):
    def test_never_expand_scope(self):
        self.assertEqual(lab.route(["a"], {"b"}, {"b": 1}, 10), "hold")
        self.assertEqual(lab.route(["b"], {"b"}, {"b": 1}, 1), "b")

    def test_duplicate(self):
        record = ("a", "x", "1", 4)
        self.assertEqual(lab.settle([record, record, ("b", "x", "1", 2)]), {"a": 4, "b": 2})
        with self.assertRaises(ValueError):
            lab.settle([record, ("a", "x", "1", 3)])

    def test_trace(self):
        trace = [("r", "x", "a"), ("r", "y", "b")]
        self.assertEqual(lab.join(trace, {"a", "b"})["x", "r"], ["b"])
