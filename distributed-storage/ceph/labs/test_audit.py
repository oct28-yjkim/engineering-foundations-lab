"""실습 데이터가 바뀌어도 시간 초과와 관측 공백을 성공으로 세지 않도록 한다."""
import io
from contextlib import redirect_stdout
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import audit


class TestObservation(unittest.TestCase):
    def setUp(self):
        self.data = audit.read_records(Path(__file__).with_name("requests.csv"))
        self.good = self.data[0]

    def test_scenarios(self):
        expected = {"planned": (5, [], 0), "delay": (4, ["D1"], 0),
                    "double": (4, ["F2"], 0), "gap": (4, [], 1)}
        self.assertEqual(set(expected), {r["scenario"] for r in self.data})
        for name, want in expected.items():
            group = [r for r in self.data if r["scenario"] == name]
            passed, failed, gaps = audit.audit(group, 5, 800)
            self.assertEqual((passed, [x[1] for x in failed], gaps), want)

    def test_late_wrong_duplicate_unknown(self):
        for field, value in [("elapsed_ms", "801"), ("old_read", "wrong"),
                             ("write", "timeout"), ("new_read", "wrong"),
                             ("records", "2"), ("records", "?"), ("records", "0")]:
            with self.subTest(field=field, value=value):
                self.assertEqual(audit.audit([{**self.good, field: value}], 1, 800)[0], 0)
        self.assertEqual(audit.audit([{**self.good, "elapsed_ms": "800"}], 1, 800)[0], 1)

    def test_observation_gap(self):
        self.assertEqual(audit.audit([], 3, 800), (0, [], 3))
        self.assertEqual(audit.audit([self.good], 2, 800), (1, [], 1))

    def test_invalid_input(self):
        for overrides in [dict(tick="1"), dict(request_id="other"),
                          dict(request_id="other", tick="2"),
                          dict(request_id="other", tick="1", elapsed_ms="-1")]:
            with self.assertRaises(ValueError):
                audit.audit([self.good, {**self.good, **overrides}], 2, 800)

    def test_external_csv(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp, "demo.csv")
            path.write_text(",".join(audit.COLUMNS) + "\n" + ",".join(self.good.values()) + "\n",
                            encoding="utf-8")
            for count, limit, rc in [(1, 800, 0), (1, 119, 1), (2, 800, 1)]:
                args = ["audit.py", "--input", str(path), "--expected", str(count),
                        "--deadline-ms", str(limit)]
                with patch.object(sys, "argv", args), redirect_stdout(io.StringIO()):
                    self.assertEqual(audit.main(), rc)

    def test_lesson_output(self):
        lesson = Path(__file__).resolve().parents[1] / "lessons" / "11-recovery.md"
        out = io.StringIO()
        with patch.object(sys, "argv", ["audit.py"]), redirect_stdout(out):
            self.assertEqual(audit.main(), 0)
        self.assertIn(out.getvalue().strip(), lesson.read_text(encoding="utf-8"))
