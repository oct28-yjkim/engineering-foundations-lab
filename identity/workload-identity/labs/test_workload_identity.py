import unittest

import workload_identity_lab as lab


class Checks(unittest.TestCase):
    def test_identity(self):
        claims = dict(iss=lab.ISSUER, aud=lab.AUDIENCE, sub=lab.SUBJECT)
        self.assertTrue(lab.trusted(claims))
        for field in claims:
            self.assertFalse(lab.trusted({**claims, field: "other"}))
            self.assertFalse(lab.trusted({k: v for k, v in claims.items() if k != field}))

    def test_scope(self):
        self.assertTrue(lab.allowed("reader", "books", "get", "deployments"))
        self.assertFalse(lab.allowed("reader", "books", "patch", "deployments"))
        self.assertFalse(lab.allowed("delivery", "books", "get", "secrets"))

    def test_boundary(self):
        self.assertEqual(lab.session(5), (False, True))
        self.assertEqual(lab.session(15), (False, False))
        self.assertEqual(lab.session(7, blocked=7), (False, False))
