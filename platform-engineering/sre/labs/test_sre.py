import unittest

import sre_lab as lab


class Checks(unittest.TestCase):
    def test_threshold(self):
        self.assertEqual(lab.page(lab.burn(144, 10000), 20), "wait")
        self.assertEqual(lab.page(15, 15), "page")
        self.assertEqual(lab.page(30, lab.burn(0, 0)), "unknown")

    def test_largest(self):
        self.assertEqual(lab.reserve([60, 100, 40], 105), -5)

    def test_streak(self):
        self.assertEqual(lab.recovery(10, 8, [(11, True), (12, False)]), (None, 2))
        self.assertEqual(lab.recovery(10, 8, [(13, True), (14, True)], 2), (4, 2))
