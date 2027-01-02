"""문제 번호, 실행 파일, 배포용 해설과 회귀 테스트의 대응을 검사합니다."""
from pathlib import Path
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import prepare_site as site  # noqa: E402


PLAN = Path("job-interview/coding-test/leetcode-top-100")
FOLDER = Path(site.ROOT) / PLAN


class LeetCodeTest(unittest.TestCase):
    def test_plan(self):
        index = (FOLDER / "README.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| (\d+) \| \[([^]]+)\]\(([^)]+.md)\)", index, re.M)
        self.assertEqual(len(rows), 100)
        self.assertEqual(len({number for number, _, _ in rows}), 100)
        self.assertEqual({file for _, _, file in rows},
                         {p.relative_to(FOLDER).as_posix() for p in FOLDER.glob("*/*.md")})
        self.assertEqual(len(list(FOLDER.glob("*/*.py"))), 100)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(FOLDER, root / PLAN)
            site.add_leetcode_previews(root)
            for order, (number, title, file) in enumerate(rows, 1):
                with self.subTest(number=number):
                    page = root / PLAN / file
                    self.assertTrue(page.stem.startswith(f"{order:03}-"))
                    body = page.read_text(encoding="utf-8")
                    program = page.with_suffix(".py").read_text(encoding="utf-8")
                    self.assertTrue(body.startswith("# " + title + " · "))
                    url = "https://leetcode.com/problems/" + page.stem[4:] + "/"
                    self.assertIn(f"[LeetCode {number}]({url})", body)
                    self.assertIn(url, program)
                    self.assertNotIn("<!-- lc:", body)
                    self.assertIn(program.split("# 제출 코드\n")[1].split("# 로컬 검증")[0].strip(), body)
                    self.assertIn(f'print("OK {number}")', body)
                    editor = root / PLAN.parent / "live" / (page.stem + ".html")
                    self.assertIn(f'src="../../../live/{editor.name}"', body)
                    html = editor.read_text(encoding="utf-8")
                    data, _ = json.JSONDecoder().raw_decode(html.split("const data=", 1)[1])
                    compile(data["start"], "starter.py", "exec")
                    self.assertIn("pass", data["start"])
                    self.assertEqual(data["solution"].strip(), program.split("# 제출 코드\n")[1].split("# 로컬 검증")[0].strip())
                    self.assertEqual(data["tests"], program.split("# 로컬 검증\n")[1].strip())
                    result = subprocess.run(
                        [sys.executable, "-I", "-B", str(page.with_suffix(".py"))],
                        text=True, capture_output=True, timeout=10, cwd=tmp)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.strip(), f"OK {number}")
