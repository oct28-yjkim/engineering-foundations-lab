import unittest

import self_service_lab as lab


class Checks(unittest.TestCase):
    def test_names(self):
        a = lab.render("books", "api", "small")
        b = lab.render("orders", "api", "small")
        self.assertNotEqual(a["deployment"]["name"], b["deployment"]["name"])
        for name in ["API", "a/", "broken-"]:
            with self.assertRaises(ValueError):
                lab.render("books", name, "small")

    def test_convergence(self):
        state = {}
        s = lab.render("orders", "api", "small")
        self.assertEqual(lab.provision(state, s, True), ["component"])
        self.assertEqual(lab.provision(state, s), ["deployment"])
        self.assertEqual(lab.provision(state, s), [])
        self.assertEqual(lab.provision(state, lab.render("orders", "api", "medium")), ["deployment"])

    def test_missing(self):
        self.assertEqual(lab.onboarding([None, None]), (0, None))
        self.assertEqual(lab.onboarding([0, None, 10]), (2, 5))
