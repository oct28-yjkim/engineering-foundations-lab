"""모형의 계산과 각 강의에서 인용한 출력이 일치하는지 확인한다."""
import io
from contextlib import redirect_stdout
from pathlib import Path
import re
import unittest

import demo


class TestCephExamples(unittest.TestCase):
    def test_three_copies_on_one_host(self):
        self.assertEqual(demo.remaining("aaa", {"a"}), 0)
        self.assertEqual(demo.remaining("abc", {"a"}), 2)
        self.assertEqual(demo.remaining("abc", {"a", "b", "c"}), 0)

    def test_failure_domain(self):
        candidates = [("a", 0), ("a", 1), ("b", 2), ("c", 3)]
        self.assertEqual(demo.distinct_hosts(candidates, set(), 2), {"a": 0, "b": 2})
        self.assertEqual(demo.distinct_hosts(candidates, {"c"}, 3), {"a": 0, "b": 2})

    def test_object_boundaries(self):
        self.assertEqual(list(demo.segments(6, 6, 8)), [(0, 6, 2), (1, 0, 4)])
        self.assertEqual(list(demo.segments(8, 0, 8)), [])
        with self.assertRaises(ValueError):
            list(demo.segments(-1, 2, 8))
        for offset in range(20):
            for length in range(35):
                actual = []
                for index, start, n in demo.segments(offset, length, 8):
                    self.assertLessEqual(start + n, 8)
                    actual.extend(index * 8 + start + k for k in range(n))
                self.assertEqual(actual, list(range(offset, offset + length)))

    def test_tail(self):
        latency = [50, 20] + [2] * 18
        self.assertEqual(demo.nearest_rank(latency, 0.95), 20)
        self.assertEqual(demo.nearest_rank(latency, 1), 50)
        with self.assertRaises(ValueError):
            demo.nearest_rank([], 0.95)

    def test_published_outputs(self):
        lessons = Path(__file__).resolve().parents[1] / "lessons"
        self.assertEqual(len(demo.LESSONS), 12)
        fence = chr(96) * 3
        for index, fn in enumerate(demo.LESSONS):
            with self.subTest(lesson=index):
                page, = lessons.glob(f"{index:02d}-*.md")
                text = page.read_text(encoding="utf-8")
                command = f"python3 distributed-storage/ceph/labs/demo.py {index:02d}"
                self.assertIn(command, text)
                after = text.split(command, 1)[1]
                match = re.search(r"<!-- lab: expect(?: match=exact)? -->\s*" +
                                  fence + r"text\n(.*?)\n" + fence, after, re.S)
                self.assertIsNotNone(match)
                out = io.StringIO()
                with redirect_stdout(out):
                    fn()
                self.assertEqual(out.getvalue().strip(), match.group(1).strip())


if __name__ == "__main__":
    unittest.main()
