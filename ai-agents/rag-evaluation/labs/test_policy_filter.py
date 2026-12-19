import unittest

from policy_filter import POLICIES, build_filter, decide, select


class FilterTests(unittest.TestCase):
    def test_ambiguous(self):
        hits = select(POLICIES, build_filter("sale"))
        self.assertEqual(len(hits), 2)
        self.assertEqual(decide(hits), "review")

    def test_revision_and_kind(self):
        for kind, version, expected in [("sale", 1, "7d"), ("sale", 2, "3d"), ("general", 2, "7d")]:
            self.assertEqual(decide(select(reversed(POLICIES), build_filter(kind, version))), expected)

    def test_missing_or_duplicated(self):
        self.assertEqual(decide(select(POLICIES, build_filter("sale", 3))), "review")
        self.assertEqual(decide(select(POLICIES * 2, build_filter("sale", 2))), "review")

    def test_type_and_omitted_field(self):
        self.assertEqual(select([{"kind": "sale"}, {"kind": "sale", "version": "2"}],
                                build_filter("sale", 2)), [])
        with self.assertRaises(ValueError):
            build_filter("sale", True)
