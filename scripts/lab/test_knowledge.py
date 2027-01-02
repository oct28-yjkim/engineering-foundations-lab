"""원본 검사는 LAB 작업에서도 실행한다. RDF 왕복 검사는 Pages 빌드가 실행한다."""
from graphlib import CycleError
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from knowledge import source
from lab.catalog import inventory
from prepare_site import navigation, SKIP_TOP


class KnowledgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = inventory(navigation()[0])
        cls.data = source.paths(cls.catalog, "a" * 40)
        cls.concepts = {x["id"]: x for x in cls.data["concepts"]}

    def test_alias_scope_and_limits(self):
        lookup = self.data["lookup"]
        self.assertIn("aws.sqs.visibility-timeout", lookup[source.normalize(" VISIBILITY   TIMEOUT ")])
        self.assertEqual(lookup["가시성 제한 시간"], lookup["visibility timeout"])
        self.assertTrue({"nlp.token", "nats.subject-token", "openstack.keystone-token",
                         "secret-store.token"} <= set(lookup["토큰"]))
        tgw = self.concepts["aws.transit-gateway"]
        self.assertIn("lab.yaml#L", tgw["limitSource"])
        self.assertFalse(any(step.get("check") for step in tgw["steps"]))

    def test_evidence_is_bound_to_a_step(self):
        steps = self.concepts["distributed.idempotency"]["steps"]
        actual = [s["check"] for s in steps if "check" in s]
        self.assertGreaterEqual(len(actual), 2)
        self.assertTrue(any("700원" in proof["result"] for proof in actual))
        for proof in actual:
            self.assertIn("/blob/" + "a" * 40 + "/", proof["source"])
            self.assertIn("/validation.md#L", proof["source"])
        self.assertTrue(all("check" not in s for s in steps if s["role"] == "practices"))

    def test_duplicate_yaml_key(self):
        with self.assertRaisesRegex(ValueError, "키 중복"):
            yaml.load("id: first\nid: second", Loader=source.StrictLoader)

    def test_invalid_prerequisites(self):
        for cause, parent in ((CycleError, "aws.sqs.visibility-timeout"), (ValueError, "unknown")):
            concepts, mappings, _ = source.read_concepts()
            next(c for c in concepts if c["id"] == "aws.sqs")["requires"] = [parent]
            with self.subTest(parent=parent), patch.object(source, "load", side_effect=[concepts, mappings]):
                with self.assertRaises(cause):
                    source.read_concepts()

    def test_invalid_sources_fail_closed(self):
        for field, value in (("doc", "../outside.md"), ("match", "없는 구절 XYZ"),
                             ("role", "unknown"), ("privateNote", "example")):
            concepts, mappings, _ = source.read_concepts()
            mappings["distributed.idempotency"][0][field] = value
            with self.subTest(field=field), patch.object(source, "load", side_effect=[concepts, mappings]):
                with self.assertRaises(ValueError):
                    source.paths(self.catalog, "main")

    def test_candidates_do_not_create_concepts(self):
        self.assertTrue({"knowledge", "dist"} <= SKIP_TOP)
        terms = source.candidates(self.catalog)
        self.assertIn("visibility timeout", terms["managed-cloud/aws/lessons/19-events-messaging.md"])
        self.assertEqual(len(terms), len(self.catalog["lessons"]))
        self.assertGreater(sum(bool(v) for v in terms.values()), len(self.concepts))
