import unittest

import gitops_lab as lab


class Checks(unittest.TestCase):
    def test_promote(self):
        self.assertTrue(lab.promote("a", "a", "a"))
        for values in [("b", "a", "a"), ("a", "b", "a"), ("", "", "")]:
            self.assertFalse(lab.promote(*values))

    def test_scope(self):
        self.assertEqual(lab.preview(["a", "b"], {"a": 2, "c": 1}, 2), ["b"])

    def test_gate(self):
        for n, e, expected in [(0, 0, "pause"), (49, 1, "pause"), (100, 3, "advance"), (100, 4, "abort")]:
            self.assertEqual(lab.gate(n, e), expected)
        with self.assertRaises(ValueError):
            lab.gate(1, 2)
