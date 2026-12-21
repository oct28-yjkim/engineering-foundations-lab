"""LAB 표준 도구 단위 테스트: python3 -B -m unittest discover -s scripts/lab -p 'test_*.py'"""
import pathlib
import shutil
import sys
import tempfile
import textwrap
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import lab_run  # noqa: E402
from lab import common  # noqa: E402
from lab.common import MarkerError, parse_blocks, parse_marker  # noqa: E402

LESSON = textwrap.dedent('''\
    # 테스트 강의

    <!-- lab: expect-fail -->
    ```bash
    false
    ```

    ```bash
    X=41
    echo "값 $((X + 1))"; printf '끝'
    ```

    <!-- lab: expect -->
    ```text
    값 42
    ```

    <!-- lab: skip reason="다른 터미널" -->
    ```bash
    sleep 999
    ```

    <!-- lab: paid tier=api -->
    ```bash
    echo 비싼 호출
    ```

    1. 목록 안 블록
       ```bash
       echo "시각 2026-12-06 07:00:01 id 0123456789abcdef0123"
       ```

       <!-- lab: expect match=exact -->
       ```text
       자리표시
       ```
    ''')


class MarkerTest(unittest.TestCase):
    def test_tokens(self):
        self.assertEqual(parse_marker('skip reason="두 단어"'), {"skip": True, "reason": "두 단어"})
        self.assertEqual(parse_marker("expect match=regex"), {"expect": True, "match": "regex"})

    def test_unknown(self):
        for bad in ("skipp", "foo=1", "expect match=fuzzy", "paid tier=free"):
            with self.assertRaises(MarkerError):
                parse_marker(bad)

    def test_blocks_and_attach(self):
        blocks = parse_blocks(LESSON)
        self.assertEqual([b.lang for b in blocks], ["bash", "bash", "text", "bash", "bash", "bash", "text"])
        self.assertTrue(blocks[0].markers["expect-fail"])
        self.assertTrue(blocks[2].is_expect)
        self.assertEqual(blocks[5].indent, "   ")
        self.assertEqual(blocks[5].code.split("\n")[0][:4], "echo")

    def test_legacy(self):
        text = "<!-- check: error -->\n```sql\nx\n```\n\n```bash\nagent\n```\n<!-- run: skip (Claude API 비용 발생) -->\n"
        b = parse_blocks(text)
        self.assertTrue(b[0].markers["expect-fail"] and b[0].legacy)
        self.assertTrue(b[1].markers["paid"])


class CompareTest(unittest.TestCase):
    def test_contains_in_order_and_ellipsis(self):
        ok, _ = lab_run.compare("a  b\n...\nc", "zz a b zz\nmid\nc", "contains", [])
        self.assertTrue(ok)
        ok, why = lab_run.compare("c\na", "a\nc", "contains", [])
        self.assertFalse(ok)
        self.assertIn("a", why)

    def test_masks(self):
        ok, _ = lab_run.compare("at <TIME> id <HEX>", "at 2027-01-01T00:00:00Z id deadbeefdeadbeef00", "exact", [])
        self.assertTrue(ok)

    def test_regex_and_lines(self):
        self.assertTrue(lab_run.compare(r"^rows: \d+$", "rows: 12", "regex", [])[0])
        self.assertTrue(lab_run.compare("b\na", "a\nb", "lines", [])[0])

    def test_env_masks(self):
        tmp = pathlib.Path("/tmp/lab-xyz")
        text = f"{lab_run.ROOT}/a {tmp}/b {pathlib.Path.home()}/c"
        out = lab_run.apply_env_masks(text, tmp)
        self.assertEqual(out, "<REPO>/a <TMP>/b <HOME>/c")
        import getpass
        import socket
        who = f"{getpass.getuser()}@{socket.gethostname()}"
        self.assertEqual(lab_run.apply_env_masks(f"lock by {who}"), "lock by <USER>@<HOST>")

    def test_mask_edges(self):
        # 콜론 16진 serial은 시각이 아니고, 이름-숫자 뒤 ms=는 시간 값이 아님
        self.assertEqual(lab_run.normalize("serial 1a:22:33:44:55", []), ["serial 1a:22:33:44:55"])
        self.assertEqual(lab_run.normalize("retry-test-1 ms=38", []), ["retry-test-1 ms=38"])
        self.assertEqual(lab_run.normalize("took 12 ms at 07:00:01", []), ["took <DUR> at <TIME>"])

    def test_builtin_masks_option(self):
        self.assertEqual(lab_run.builtin_masks({"builtin_masks": False}), [])
        only = lab_run.builtin_masks({"builtin_masks": ["HEX"]})
        self.assertEqual(lab_run.normalize("12 ms deadbeefdeadbeef00", [], only), ["12 ms <HEX>"])

    def test_background_process_does_not_block(self):
        import time
        log = pathlib.Path(tempfile.mkdtemp()) / "x.log"
        t = time.time()
        out, timed_out = lab_run.run_script(["(sleep 30) &", "echo hi"], 20, log)
        self.assertLess(time.time() - t, 10)
        self.assertFalse(timed_out)
        self.assertIn("hi", out)
        t = time.time()
        out, timed_out = lab_run.run_script(["echo a", "sleep 60"], 1, log)
        self.assertTrue(timed_out)
        self.assertLess(time.time() - t, 10)
        self.assertIn("a", out)

    def test_course_lock_serializes(self):
        import threading
        import time
        order = []

        def worker(tag):
            with lab_run.course_lock("test/lock-course"):
                order.append(tag + "-in")
                time.sleep(0.3)
                order.append(tag + "-out")
        a = threading.Thread(target=worker, args=("a",))
        a.start()
        time.sleep(0.05)
        b = threading.Thread(target=worker, args=("b",))
        b.start()
        a.join()
        b.join()
        self.assertEqual(order, ["a-in", "a-out", "b-in", "b-out"])

    def test_split_marker_mid_line(self):
        out = "@@LAB:BEGIN:1@@\nhello\x1b[0m@@LAB:END:1:3@@\n@@LAB:BEGIN:2@@\npartial"
        parts = lab_run.split_output(out)
        self.assertEqual(parts["1"], ("hello\x1b[0m", 3))
        self.assertEqual(parts["2"], ("partial", None))


class EndToEndTest(unittest.TestCase):
    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp())
        course = self.root / "cat" / "course"
        (course / "lessons").mkdir(parents=True)
        (course / "labs").mkdir()
        (course / "lessons" / "01-test.md").write_text(LESSON, encoding="utf-8")
        (course / "labs" / "lab.yaml").write_text(textwrap.dedent('''\
            schema: 1
            title: 테스트
            lifecycle: draft
            runtime: none
            platforms: [any]
            cost: {tier: free}
            ci: full
            status: {level: design}
            entry: {up: "echo up", check: "true", down: "echo down"}
            '''), encoding="utf-8")
        self.saved = (common.ROOT, lab_run.ROOT)
        common.ROOT = lab_run.ROOT = self.root

    def tearDown(self):
        common.ROOT, lab_run.ROOT = self.saved
        shutil.rmtree(self.root)

    def run_cli(self, *args):
        with self.assertRaises(SystemExit) as cm:
            lab_run.main(["cat/course", *args, "--logdir", str(self.root / "logs"),
                          "--json", str(self.root / "r.json")])
        return cm.exception.code

    def test_full_then_fill(self):
        # 목록 안 블록의 예상 출력이 '자리표시'라서 처음엔 불일치
        self.assertEqual(self.run_cli(), 1)
        self.assertEqual(self.run_cli("--fill"), 1)
        md = (self.root / "cat/course/lessons/01-test.md").read_text(encoding="utf-8")
        self.assertIn("   시각 2026-12-06 07:00:01 id 0123456789abcdef0123", md)
        self.assertIn("값 42\n끝", md)
        self.assertEqual(self.run_cli(), 0)
        import json
        rep = json.loads((self.root / "r.json").read_text(encoding="utf-8"))
        statuses = [b["status"] for b in rep["lessons"][0]["blocks"]]
        self.assertEqual(statuses, ["ok", "ok", "skip", "skip", "ok"])
        self.assertEqual(rep["entry"]["down"]["status"], "ok")

    def test_smoke(self):
        self.assertEqual(self.run_cli("--mode", "smoke"), 0)

    def test_up_failure_skips_rest(self):
        lab = self.root / "cat/course/labs/lab.yaml"
        lab.write_text(lab.read_text(encoding="utf-8").replace('up: "echo up"', 'up: "false"'), encoding="utf-8")
        import json
        self.assertEqual(self.run_cli("--mode", "smoke"), 1)
        rep = json.loads((self.root / "r.json").read_text(encoding="utf-8"))
        self.assertEqual(rep["entry"]["up"]["status"], "fail")
        self.assertEqual(rep["entry"]["check"]["status"], "skip")
        self.assertEqual(rep["entry"]["down"]["status"], "ok")
        self.assertEqual(self.run_cli(), 1)
        rep = json.loads((self.root / "r.json").read_text(encoding="utf-8"))
        self.assertEqual(rep["lessons"], [])
        self.assertNotIn("check", rep["entry"])


if __name__ == "__main__":
    unittest.main()
