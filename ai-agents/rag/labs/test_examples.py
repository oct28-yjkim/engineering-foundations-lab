"""Check the Python examples against the outputs printed on each lesson page."""
from pathlib import Path
import re
import subprocess
import sys
import unittest

COURSE = Path(__file__).resolve().parents[1]
SHARED = {4, 8, 10, 23}
PAGES = sorted((COURSE / "lessons").glob("[0-9]*.md"))
EXAMPLE = re.compile(
    r"```bash\npython3 - <<'PY'\n(.*?)\nPY\n```.*?"
    r"<!-- lab: expect match=exact -->\n```text\n(.*?)\n```",
    re.S,
)


class SeriesTest(unittest.TestCase):
    def test_contents(self):
        toc = (COURSE / "README.md").read_text(encoding="utf-8")
        links = re.findall(r"^\| (\d\d) \| \[.*?\]\((.*?)\)", toc, re.M)
        self.assertEqual([int(i) for i, _ in links], list(range(1, 61)))
        self.assertEqual(len(set(p for _, p in links)), 60)
        self.assertEqual({int(p.name[:2]) for p in PAGES}, set(range(1, 61)) - SHARED)
        for i, dest in links:
            target = (COURSE / dest).resolve()
            self.assertTrue(target.is_file(), dest)
            self.assertEqual(target.parent != COURSE / "lessons", int(i) in SHARED)
            self.assertIn("RAG 60편 목차", target.read_text(encoding="utf-8"))

    def test_transcripts(self):
        for page in PAGES:
            with self.subTest(lesson=page.name):
                examples = EXAMPLE.findall(page.read_text(encoding="utf-8"))
                self.assertEqual(len(examples), 1)
                code, expected = examples[0]
                result = subprocess.run(
                    [sys.executable, "-I", "-B", "-X", "utf8", "-"],
                    input=code, text=True, encoding="utf-8", capture_output=True, timeout=15,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.rstrip("\n"), expected)
