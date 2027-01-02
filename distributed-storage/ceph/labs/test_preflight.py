"""12강에서 준비가 덜 된 대상을 다음 검사로 넘기지 않는지 확인한다."""
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
import io
import runpy
import unittest

import preflight as lab


class TestProcessPlan(unittest.TestCase):
    def test_quorum(self):
        for n in (1, 2, 3, 4, 5):
            for left in range(n):
                ok = lab.decide(lab.Plan("MON", members=n, left=left)).startswith("다음")
                self.assertEqual(ok, left * 2 > n)

    def test_active_needs_handoff(self):
        for name in ("MGR", "MDS", "Keepalived"):
            self.assertTrue(lab.decide(lab.Plan(name, active=True)).startswith("인계"))
            self.assertTrue(lab.decide(lab.Plan(name, spare=False)).startswith("보류"))

    def test_no_second_change(self):
        for role in lab.CASES:
            for gate in ("response_ok", "single_target", "stop_check"):
                self.assertTrue(lab.decide(replace(role, **{gate: False})).startswith("보류"))
        self.assertTrue(lab.decide(lab.Plan("other")).startswith("보류"))

    def test_one_straggler(self):
        for role in ("RGW", "HAProxy"):
            self.assertTrue(lab.decide(lab.Plan(role, in_flight=1)).startswith("대기"))
            self.assertTrue(lab.decide(lab.Plan(role, drained=False)).startswith("대기"))
            self.assertTrue(lab.decide(lab.Plan(role)).startswith("다음"))

    def test_lesson_examples(self):
        folder = Path(__file__).resolve().parent
        page = (folder.parent / "lessons" / "12-daemons.md").read_text(encoding="utf8")
        out = io.StringIO()
        with redirect_stdout(out):
            runpy.run_path(str(folder / "preflight.py"), run_name="__main__")
        self.assertIn(out.getvalue().strip(), page)
        self.assertTrue(lab.decide(lab.Plan("OSD", left=1)).startswith("보류"))
        self.assertTrue(lab.decide(lab.Plan("OSD", left=2)).startswith("다음"))
