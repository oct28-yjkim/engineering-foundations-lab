"""Exercise failure paths separately from the examples in the lessons."""
import json
import runpy
import unittest

import shop


class EnclaveCourse(unittest.TestCase):
    def setUp(self):
        self.call = dict(name="lookup_order", toolUseId="turn7", input={"order_id": "B-102"})

    def test_visibility(self):
        self.assertEqual(shop.boundary(), [])
        self.assertEqual(shop.boundary(True, True), ["input", "output"])

    def test_capacity(self):
        self.assertTrue(shop.fits(2))
        for options in (dict(count=3), dict(count=2, pool_mib=1024),
                        dict(count=1, cpu=1), dict(count=0), dict(count=True),
                        dict(count=5, pool_cpu=20, pool_mib=20480)):
            self.assertFalse(shop.fits(**options))

    def test_lifecycle(self):
        self.assertEqual(shop.phase(["run"]), "invalid")
        self.assertEqual(shop.phase("build run terminate run".split()), "running")

    def test_partial(self):
        for parts in [[b'{"order_id":', b'"B-102"}\n'], [b'{"order_id":"B-102"}\n']]:
            self.assertEqual(shop.exchange(parts), "B-102")

    def test_bad_request(self):
        for payload in [b'{}', b'0\n', b'x'*129+b'\n', b'{"order_id":false}\n',
                        b'{"order_id":"B-102","memo":"x"}\n']:
            with self.assertRaises(ValueError):
                shop.exchange([payload])

    def test_kms_fields(self):
        self.assertEqual(shop.response_kind({"Plaintext": "", "CiphertextForRecipient": "demo"}), "wrapped")
        self.assertEqual(shop.response_kind({"Plaintext": "unsafe", "CiphertextForRecipient": "demo"}), "plaintext")
        self.assertEqual(shop.response_kind({}), "empty")

    def test_unknown_image(self):
        for value in ("B", None, "zero"):
            self.assertFalse(shop.permitted("shop", value))
        self.assertFalse(shop.permitted("other", "A"))

    def test_eks(self):
        rows = json.loads((shop.LAB / "nodes.json").read_text())
        self.assertEqual([shop.inspect_node(n) for n in rows], ["pending", "pending", "candidate"])
        self.assertEqual(shop.inspect_node(rows[2], 2), "pending")

    def test_authorization(self):
        self.assertFalse(shop.authorize("B-102", "B-102", "lookup_order", "B-101"))
        self.assertFalse(shop.authorize(None, None, "lookup_order", None))

    def test_scope(self):
        self.assertEqual(shop.choose_runtime("pod", False), "confidential-sandbox")
        self.assertEqual(shop.choose_runtime("function", False), "enclave")
        with self.assertRaises(ValueError):
            shop.choose_runtime("other", True)

    def test_safe_fields(self):
        result = shop.project(dict(shop.ORDER, secret="never return this"))
        self.assertEqual(result, {"order_id": "B-102", "policy_id": "P2-v2", "days": 3})
        for changes in [dict(days=True), dict(days=3.0), dict(days="3"), dict(days=7),
                        dict(policy_id="P2-v1"), dict(order_id="B-101")]:
            with self.assertRaises(ValueError):
                shop.project(dict(shop.ORDER, **changes))

    def test_tool_rejection(self):
        for change in (dict(name="refund"), dict(toolUseId=""), dict(input={"order_id":"B-102","memo":"x"})):
            with self.assertRaises(ValueError):
                shop.tool_message(dict(self.call, **change), shop.ORDER, "B-102")

    def test_bedrock_37(self):
        previous = runpy.run_path(str(shop.LAB.parents[1] / "bedrock" / "labs" / "shop.py"))
        observed = shop.tool_message(self.call, shop.ORDER, "B-102")
        self.assertEqual(observed["content"][0]["toolResult"],
                         previous["tool_result"](self.call, shop.ORDER))
        self.assertNotIn("lab-only", json.dumps(observed))
        self.assertNotIn("16000", json.dumps(observed))

    def test_release(self):
        for image, approved, assignment, outcome in [
                ("A", ("A","B"), "B-102", "send-minimal"), ("A", ("B",), "B-102", "stop-image"),
                ("B", ("B",), "B-102", "send-minimal"), ("B", ("B",), "B-101", "stop-order")]:
            self.assertEqual(shop.decide(image, approved, self.call, shop.ORDER, assignment), outcome)
