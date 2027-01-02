import json
from pathlib import Path
import tempfile
import unittest

import shop


class BookshopTests(unittest.TestCase):
    def test_decision(self):
        self.assertEqual(shop.decision(shop.GOLD), "answer")
        self.assertEqual(shop.decision(dict(shop.GOLD, days=7)), "review")
        for days in [True, "3", None]:
            self.assertEqual(shop.decision(dict(shop.GOLD, days=days)), "invalid")
        self.assertEqual(shop.decision(dict(shop.GOLD, extra=1)), "invalid")

    def test_schema(self):
        fmt = shop.request("05")["outputConfig"]["textFormat"]
        schema = json.loads(fmt["structure"]["jsonSchema"]["schema"])
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(set(schema["required"]), set(shop.GOLD))

    def test_filter(self):
        self.assertEqual(shop.candidates(1), ["P2-v1"])
        self.assertEqual(shop.candidates(2), ["P2-v2"])
        self.assertEqual(shop.candidates(3), [])
        for version in ("2", True, -1):
            with self.assertRaises(ValueError):
                shop.rule(version)

    def test_kb_paths(self):
        for managed, key in [(False, "vectorSearchConfiguration"), (True, "managedSearchConfiguration")]:
            config = shop.request("09", managed)["retrievalConfiguration"]
            self.assertEqual(list(config), [key])
            self.assertEqual(config[key]["filter"], shop.rule(2))
            rag = shop.request("11", managed)["retrieveAndGenerateConfiguration"]
            self.assertEqual(rag["knowledgeBaseConfiguration"]["retrievalConfiguration"], config)

    def test_rank(self):
        self.assertEqual([shop.recall_at(["P3", "P2-v2"], k) for k in (1, 2)], [0, 1])
        self.assertEqual(shop.recall_at([], 2), 0)

    def test_citation(self):
        self.assertEqual(shop.check_citations(shop.citation_fixture("P2-v2", shop.EVIDENCE)), "answer")
        for x in [shop.citation_fixture("P3", shop.EVIDENCE),
                  shop.citation_fixture("P2-v2", "배송은 2일입니다."),
                  shop.citation_fixture("P2-v2", shop.EVIDENCE, "7일"),
                  {"output": {"text": "3일"}}]:
            self.assertEqual(shop.check_citations(x), "review")

    def test_guard(self):
        self.assertEqual(shop.gate("NONE"), "continue")
        self.assertTrue(all(shop.gate(v) == "hold" for v in (None, "GUARDRAIL_INTERVENED", "NEW")))
        self.assertEqual(shop.request("20")["source"], "INPUT")
        self.assertEqual(shop.request("21")["source"], "OUTPUT")
        self.assertEqual([c["text"]["qualifiers"][0] for c in shop.request("21")["content"]],
                         ["grounding_source", "query", "guard_content"])

    def test_cost(self):
        self.assertEqual(shop.charge(0), (40, 60))
        self.assertEqual(shop.charge(1), (80, 68))
        self.assertEqual(shop.charge(3), (160, 84))

    def test_tool(self):
        args = {"order_id": "B-102"}
        order = dict(args, days=3, policy_id="P2-v2", memo="private", amount=16000)
        call = dict(toolUseId="t1", name="lookup_order", input=args)
        result = shop.tool_result(call, order)
        self.assertEqual(result["toolUseId"], "t1")
        self.assertEqual(set(result["content"][0]["json"]), {"order_id", "days", "policy_id"})
        for c in [dict(call, name="refund"), dict(call, input={"order_id": "B-101"}),
                  dict(call, input=dict(args, url="other")), dict(call, toolUseId="")]:
            with self.assertRaises(ValueError):
                shop.tool_result(c, order)

    def test_browser(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "example.txt"
            text = "target=local title=종이숲 서점 · 반품 상담 연습\norder=B-102 policy=P2-v2 days=3 amount=16000"
            path.write_text(text, encoding="utf-8")
            self.assertEqual(shop.browser_order(path)["days"], 3)
            for value in [text.replace("B-102", "B-101"), text.replace("days=3", "days=7"), text+"\nextra"]:
                path.write_text(value, encoding="utf-8")
                with self.assertRaises(ValueError):
                    shop.browser_order(path)

    def test_sdk_shapes(self):
        try:
            from botocore.session import Session
            from botocore.validate import validate_parameters
        except ImportError:
            self.skipTest("optional botocore 1.45.5")
        sdk = Session()
        for n, op in shop.OPS.items():
            svc = "bedrock-agent-runtime" if op.startswith("Retrieve") else "bedrock-runtime"
            spec = sdk.get_service_model(svc).operation_model(op)
            for managed in ([True, False] if op.startswith("Retrieve") else [False]):
                with self.subTest(lesson=n, managed=managed):
                    validate_parameters(shop.request(n, managed), spec.input_shape)


if __name__ == "__main__":
    unittest.main()
