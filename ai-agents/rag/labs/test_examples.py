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
OUTPUT = re.compile(r"<!-- lab: expect match=exact -->\n```text\n(.*?)\n```", re.S)
FOLDED = re.compile(
    r'<details class="lab-result" markdown="1">\n'
    r'<summary>[^<\n]+</summary>\n\n(.*?)\n\n</details>', re.S,
)


def result_cells(number, outputs):
    """The two longer exercises report counts instead of repeating the log."""
    lines = "\n".join(outputs).splitlines()
    if number == 4:
        # Four versions of the same four answers.
        fields = (("근거", "evidence"), ("인용", "supported"), ("정답", "correct"))
        return [
            " · ".join(
                f"{name} {sum(field + '=1' in row for row in lines[start:start+4])}/4"
                for name, field in fields
            )
            for start in range(0, len(lines), 4)
        ]
    if number == 8:
        return [f'{s.count("evidence=1")}/{len(s.splitlines())}개 조각' for s in outputs]
    return lines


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

    def test_result_tables(self):
        toc = (COURSE / "README.md").read_text(encoding="utf-8")
        for num, dest in re.findall(r"^\| (\d\d) \| \[.*?\]\((.*?)\)", toc, re.M):
            with self.subTest(lesson=num):
                text = (COURSE / dest).read_text(encoding="utf-8")
                body, footer = text.split('## 실습 설명과 실행 결과\n')
                self.assertIn('[실습 결과 바로 보기](#rag-results)', body)
                self.assertIn('<a id="rag-results"></a>', body)
                self.assertNotIn('\n## ', footer)
                outputs = OUTPUT.findall(body)
                self.assertEqual([OUTPUT.findall(block) for block in FOLDED.findall(body)],
                                 [[out] for out in outputs])
                [results] = FOLDED.findall(footer)
                self.assertIn('[실습 코드로 돌아가기]', results)
                self.assertNotIn('목차]', results)
                expected = result_cells(int(num), outputs)
                self.assertTrue(expected)
                rows = re.findall(r'^\| [^|]+ \| (`.*?`) \| [^|]+ \|$', results, re.M)
                actual = [line for cell in rows for line in re.findall(r'`([^`]+)`', cell)]
                self.assertEqual(actual, expected)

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
