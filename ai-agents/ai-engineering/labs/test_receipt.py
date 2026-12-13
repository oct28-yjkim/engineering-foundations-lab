import unittest

from receipt import audit, example, extract


class ReceiptTests(unittest.TestCase):
    def test_position_comes_from_columns(self):
        doc = example("24,000")
        doc["Blocks"].reverse()
        self.assertEqual(extract(doc), (12000, 2, 24000))
        self.assertEqual(audit(doc), "expected=24000 seen=24000 result=match")

    def test_dropped_digit(self):
        self.assertEqual(audit(example("2,400")), "expected=24000 seen=2400 result=review")

    def test_bad_number(self):
        for token in ("24,00", "24O00", "-1", ""):
            self.assertEqual(audit(example(token)), "review=structure")

    def test_incomplete_or_duplicate(self):
        doc = example("24000")
        doc["Blocks"].pop()
        self.assertEqual(audit(doc), "review=structure")
        doc = example("24000")
        doc["Blocks"].append(doc["Blocks"][0])
        self.assertEqual(audit(doc), "review=structure")
