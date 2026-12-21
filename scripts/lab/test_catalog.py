"""목록에서 학습 경로와 환경을 분리하고 강의별 예외를 유지한다."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lab.catalog import lab_row, read_routes, resolve_lab


class CatalogTests(unittest.TestCase):
    def test_extended_course_and_course_number(self):
        guide = ("| [강좌](ai/test/gpt2/README.md)<br>CS 101 | "
                 "[첫 질문](ai/test/gpt2/learning-path.md) | [준비](prep.md) |")
        route, = read_routes(guide)
        self.assertEqual(route["code"], "CS 101")
        self.assertEqual(route["prep"], "준비")
        self.assertEqual(resolve_lab(route["key"], {"ai/test"}), ("ai/test", "상위 과정 실습"))

    def test_shared_lab(self):
        self.assertEqual(resolve_lab("secrets/vault", {"secrets/shared"}), ("secrets/shared", "공동 실습"))
        self.assertEqual(resolve_lab("demo/test", set()), ("", "별도 안내"))

    def test_evidence_and_lesson_exceptions(self):
        lab = dict(title="예제", lifecycle="beta", runtime="python", platforms=["any"],
                   cost={"tier": "free"}, ci="manual", status={"level": "record-analysis"},
                   lessons={"00": {"status": {"level": "normal-verified"}, "cost": {"tier": "api"}}})
        row = lab_row("demo/test", lab)
        self.assertFalse(row["measured"])
        self.assertTrue(row["paid"])
        self.assertIn("정상 기능 실측", row["extras"][0])
        lab["status"]["level"] = "recovery-verified"
        self.assertTrue(lab_row("demo/test", lab)["measured"])
