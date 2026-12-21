import unittest

from evaluate import CASES, score


class RubricTest(unittest.TestCase):
    def test_four_cases(self):
        self.assertEqual({k: score(*v) for k, v in CASES.items()}, {
            "missing": (False, False, False), "ignored": (True, False, False),
            "lucky": (False, False, True), "grounded": (True, True, True),
        })

    def test_citation_must_be_retrieved(self):
        self.assertEqual(score(["P1"], 3, "P2"), (False, False, True))

    def test_correct_number_wrong_citation(self):
        self.assertEqual(score(["P2", "P3"], 3, "P3"), (True, False, True))

    def test_reordering(self):
        self.assertEqual(score(["P2", "P1"], 3, "P2"), (True, True, True))
