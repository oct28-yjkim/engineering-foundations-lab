"""면접 연습 글과 원본 풀이가 사이트에서 연결되는지 검사한다."""
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import prepare_site as site  # noqa: E402
from lab.catalog import read_routes  # noqa: E402


ROOT = Path(site.ROOT)


class InterviewTest(unittest.TestCase):
    def test_routes_have_a_first_post(self):
        routes = read_routes((ROOT / "STUDY_GUIDE.md").read_text(encoding="utf-8"))
        interview = [row for row in routes if row["cat"] == "job-interview"]
        self.assertEqual([row["title"] for row in interview],
                         ["Coding Test", "SQL Test", "System Design", "기술 면접",
                          "가상 서점 장애 진단", "실전 면접 복기"])
        for row in interview:
            self.assertTrue((ROOT / row["first"]).is_file(), row)
            self.assertEqual(Path(row["first"]).parent, Path(row["key"]) / "posts")

    def test_each_archived_program_is_listed_once_and_expandable(self):
        relative = Path("job-interview/coding-test")
        base = ROOT / relative
        original = base / "cording-test"
        programs = sorted([*original.glob("hackerrank/**/*.py"), *original.glob("leetcode/**/*.go")])
        archive = (base / "archive.md").read_text(encoding="utf-8")
        self.assertEqual(len(programs), 17)
        paths = re.findall(r"^\[원본 파일\]\((.+?)\)$", archive, re.M)
        self.assertCountEqual(paths, [p.relative_to(base).as_posix() for p in programs])
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / relative
            shutil.copytree(base, out)
            site.add_solution_previews(Path(tmp))
            preview = (out / "archive.md").read_text(encoding="utf-8")
            self.assertEqual(preview.count("<summary>원본 코드 보기</summary>"), len(programs))
            for path in programs:
                self.assertIn(path.read_text(encoding="utf-8").rstrip(), preview)
