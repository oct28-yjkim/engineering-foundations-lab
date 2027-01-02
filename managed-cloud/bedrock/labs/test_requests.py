"""Keep each teaching request, its published copy and the SDK model in sync."""
import json
import re
from pathlib import Path
import unittest

from inspect_request import examples


def check_fields(test, shape, value):
    """Botocore's basic type validation omits enums and string patterns."""
    if getattr(shape, "is_document_type", False):
        return
    if shape.type_name == "structure":
        for name, member in value.items():
            check_fields(test, shape.members[name], member)
    elif shape.type_name == "list":
        for item in value:
            check_fields(test, shape.member, item)
    elif shape.type_name == "string":
        if shape.enum:
            test.assertIn(value, shape.enum)
        pattern = shape.metadata.get("pattern")
        if pattern:
            try:
                match = re.fullmatch(pattern, value)
            except re.error:
                return  # Some AWS model patterns use syntax outside Python re.
            test.assertIsNotNone(match, (shape.name, value))


class ExamplesTest(unittest.TestCase):
    def test_examples_in_lessons(self):
        root = Path(__file__).resolve().parents[1]
        records = examples()
        self.assertTrue(records)
        for key, rows in records.items():
            with self.subTest(lesson=key):
                path, = (root / "lessons").glob(key + "-*.md")
                source = path.read_text(encoding="utf-8")
                self.assertIn(f"inspect_request.py {key}\n", source)
                self.assertIn(f"lessons/{path.name}", (root / "reference.md").read_text(encoding="utf-8"))
                for row in rows:
                    self.assertIn(json.dumps(row["input"], ensure_ascii=False, indent=2), source)

    def test_request_types(self):
        try:
            from botocore.session import Session
            from botocore.validate import validate_parameters
        except ImportError:
            self.skipTest("optional Botocore 1.45.5")
        sdk = Session()
        for key, rows in examples().items():
            for row in rows:
                with self.subTest(lesson=key, op=row["operation"]):
                    if row["service"] == "example":
                        self.assertTrue(row["operation"].startswith("example/"))
                        continue
                    service = sdk.get_service_model(row["service"])
                    schema = service.operation_model(row["operation"]).input_shape
                    validate_parameters(row["input"], schema)
                    check_fields(self, schema, row["input"])
