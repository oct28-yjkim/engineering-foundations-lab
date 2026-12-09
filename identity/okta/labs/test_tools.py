"""LAB 도구 단위 테스트(표준 라이브러리만, Keycloak 없이 실행)."""
import io
import json
import os
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stdout
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idp  # noqa: E402
import servers  # noqa: E402


class TotpTest(unittest.TestCase):
    def test_rfc6238_vector(self):
        # RFC 6238 부록 B: SHA-1, 비밀값 "12345678901234567890", T=59 → 94287082 (8자리) → 끝 6자리
        self.assertEqual(idp.totp("12345678901234567890", at=59, digits=8), "94287082")
        self.assertEqual(idp.totp("12345678901234567890", at=1111111109, digits=8), "07081804")

    def test_six_digits(self):
        self.assertRegex(idp.totp("efl-okta-lab-totp-secret"), r"^\d{6}$")


class JwtTest(unittest.TestCase):
    def make(self, claims):
        h = idp.b64url(json.dumps({"alg": "RS256", "kid": "k1"}).encode())
        p = idp.b64url(json.dumps(claims).encode())
        return h + "." + p + ".c2ln"

    def test_decode_and_tamper(self):
        tok = self.make({"sub": "alice", "groups": ["engineering"]})
        _, claims, parts = idp.decode_jwt(tok)
        self.assertEqual(claims["sub"], "alice")
        out = io.StringIO()
        with redirect_stdout(out):
            idp.main(["tamper", tok, "sub=admin", 'groups=["admins"]'])
        forged = out.getvalue().strip()
        _, c2, p2 = idp.decode_jwt(forged)
        self.assertEqual(c2, {"sub": "admin", "groups": ["admins"]})
        self.assertEqual(p2[2], parts[2])  # 서명 조각은 그대로

    def test_rejects_non_jwt_and_alg(self):
        ok, why, _ = idp.verify_token("abc")
        self.assertFalse(ok)
        h = idp.b64url(json.dumps({"alg": "none"}).encode())
        ok, why, _ = idp.verify_token(h + "." + idp.b64url(b"{}") + ".")
        self.assertFalse(ok)
        self.assertIn("alg", why)

    def test_short_masks_values(self):
        s = idp.short("http://127.0.0.1:18090/callback?state=abc&code=xyz&iss=http://i")
        self.assertEqual(s, "/callback?state=<STATE>&code=<CODE>&iss=http://i")


class ScimServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        servers.Scim.logfile = os.path.join(cls.tmp, "scim.log")
        open(servers.Scim.logfile, "w").close()
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), servers.Scim)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        servers.SCIM_URL = "http://127.0.0.1:%d/scim/v2" % cls.httpd.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def setUp(self):
        servers.Scim.users.clear()
        servers.Scim.groups.clear()
        servers.Scim.fault.update(mode=None, count=0)

    def run_cmd(self, *argv):
        out = io.StringIO()
        with redirect_stdout(out):
            servers.main(list(argv))
        return out.getvalue()

    def test_assign_sequence_and_idempotent(self):
        out = self.run_cmd("okta-assign", "alice")
        self.assertIn('filter=userName eq "alice@example.com"', out)
        self.assertIn("POST /Users -> 201", out)
        out = self.run_cmd("okta-assign", "alice")
        self.assertIn("이미 있음", out)
        self.assertEqual(len(servers.Scim.users), 1)
        u = next(iter(servers.Scim.users.values()))
        self.assertNotIn("password", u)

    def test_conflict_409(self):
        self.run_cmd("okta-assign", "alice")
        st, body = servers.scim("POST", "/Users", {"userName": "ALICE@example.com"})
        self.assertEqual(st, 409)

    def test_unassign_and_reactivate(self):
        self.run_cmd("okta-assign", "carol")
        self.run_cmd("okta-unassign", "carol")
        self.assertFalse(next(iter(servers.Scim.users.values()))["active"])
        out = self.run_cmd("okta-assign", "carol")
        self.assertIn("active:true", out)
        self.assertTrue(next(iter(servers.Scim.users.values()))["active"])

    def test_group_push_and_update(self):
        self.run_cmd("okta-assign", "alice", "carol")
        self.run_cmd("okta-push-group", "engineering", "alice", "carol")
        g = next(iter(servers.Scim.groups.values()))
        self.assertEqual(len(g["members"]), 2)
        self.run_cmd("okta-update", "alice", "--family-name", "Kang")
        names = sorted(u["name"]["familyName"] for u in servers.Scim.users.values())
        self.assertEqual(names, ["Kang", "Park"])

    def test_list_integers_and_auth(self):
        st, body = servers.scim("GET", "/Users?startIndex=1&count=2")
        self.assertEqual(st, 200)
        self.assertIsInstance(body["totalResults"], int)
        servers.Scim.fault.update(mode="string-ints", count=0)
        st, body = servers.scim("GET", "/Users?startIndex=1&count=2")
        self.assertIsInstance(body["totalResults"], str)

    def test_429_retry(self):
        servers.Scim.fault.update(mode="429", count=1)
        out = self.run_cmd("okta-assign", "bob")
        self.assertIn("429", out)
        self.assertIn("POST /Users -> 201", out)


if __name__ == "__main__":
    unittest.main()
