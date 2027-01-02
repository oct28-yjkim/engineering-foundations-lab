"""Keep the practice and result prompts visible in Markdown as well as on Pages."""
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab.common import ROOT, courses, lesson_files, load_lab  # noqa: E402


class SkydiveGuideTest(unittest.TestCase):
    def test_practice_guides(self):
        for course in courses():
            spec = load_lab(course)
            if spec.get("lifecycle") == "retired":
                continue
            folder = ROOT / course
            files = set(lesson_files(folder, spec, [])) | set((folder / "labs").glob("*.md"))
            for page in sorted(files):
                text = page.read_text(encoding="utf-8")
                parts = [text]
                if page.name == "basics.md":
                    parts = re.split(r'<a id="local-[\w-]+"></a>', text)[1:]
                for index, part in enumerate(parts, 1):
                    with self.subTest(page=page, section=index):
                        guides = re.findall(r'<details class="skydive" markdown="1">(.*?)</details>', part, re.S)
                        self.assertEqual(len(guides), 1)
                        guide = guides[0]
                        self.assertRegex(guide, r"\*\*(실습|읽기) 목표\*\*\s+\S")
                        self.assertEqual(re.findall(r"^(\d+)\. \*\*", guide, re.M), ["1", "2", "3"])
                        self.assertIn("**Skydive에 요청**", guide)
                        self.assertIn("**결과 확인**", guide)
                        self.assertIn("preparation.md#skydive", guide)
                        self.assertNotIn("```", guide)
                        self.assertNotIn("<!-- lab:", guide)
