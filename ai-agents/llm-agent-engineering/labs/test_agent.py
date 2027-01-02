"""Run with python3 -B -m unittest discover -s ai-agents/llm-agent-engineering/labs."""

from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer
import io
import json
import threading
import unittest
from unittest.mock import patch

from agent import Action, context, execute, run, scripted
from challenge import propose
from lab import evaluate
from local_model import decode, local_policy, request_call
from review import gate, handoff, second_opinion
from workshop import ISSUES, Refused, Workshop

SHIPPING = ISSUES["shipping"]


def reply(name, args, n=1):
    call = {"type": "function", "id": f"c{n}",
            "function": {"name": name, "arguments": json.dumps(args)}}
    return {"choices": [{"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}]}


class LoopTests(unittest.TestCase):
    def test_policy_declines_ambiguous_direction(self):
        with self.assertRaisesRegex(Refused, "needs-human"):
            propose(SHIPPING.source("=="), {"actual": True, "expected": False})

    def test_each_rule(self):
        for issue, op in [("shipping", ">="), ("returns", "<="), ("coupon", ">"), ("stock", ">=")]:
            with self.subTest(issue=issue), Workshop(ISSUES[issue], approved=True) as w:
                self.assertEqual(w.run_tests(review=True)["passed"], 2)
                events, status = run(w, scripted(w.issue, [op]))
                self.assertEqual((len(events), status, w.edits), (5, "verified", 1))
                self.assertEqual(events[-1].result["review"]["passed"], 3)

    def test_regression_and_repair(self):
        with Workshop(SHIPPING, approved=True) as w:
            events, status = run(w, scripted(SHIPPING, ["==", ">="]))
            self.assertEqual(events[4].result["review"]["failures"][0]["x"], 30001)
            self.assertEqual((len(events), status, w.edits), (8, "verified", 2))
            self.assertIn("+    return x >= 30000", w.diff())
            self.assertNotIn("==", w.diff())

    def test_no_success_without_evidence(self):
        with Workshop(SHIPPING, approved=True) as w:
            events, status = run(w, scripted(SHIPPING, [">="]), 4)
            self.assertEqual((len(events), status, w.verified), (4, "step-limit", False))

    def test_review_packet(self):
        with Workshop(SHIPPING, approved=True) as w:
            run(w, scripted(SHIPPING, ["=="]), 5)
            packet = handoff(w)
            self.assertEqual(set(packet), {"rule", "diff", "tests"})
            self.assertEqual(gate(w.verified, "accept"), "hold")
        self.assertEqual(gate(True, "return"), "hold")
        self.assertEqual(gate(True, "accept"), "ready")

    def test_context_pairs(self):
        with Workshop(SHIPPING, approved=True) as w:
            events, _ = run(w, scripted(SHIPPING, [">="]), 4)
            data = context(SHIPPING, events, keep=1)
            self.assertEqual([x["role"] for x in data], ["system", "user", "assistant", "tool",
                                                        "assistant", "tool"])
            self.assertIn("30000", data[3]["content"])
            self.assertIn("patch", data[-2]["tool_calls"][0]["function"]["name"])

    def test_fixed_evaluation(self):
        out = io.StringIO()
        with redirect_stdout(out):
            evaluate()
        self.assertEqual(out.getvalue().splitlines(), [
            "equal boundary=2/3 resolved=0/3 rejected=0 steps=15",
            "inclusive boundary=2/3 resolved=1/3 rejected=1 steps=13",
            "per-rule boundary=3/3 resolved=3/3 rejected=0 steps=15",
        ])


class GuardTests(unittest.TestCase):
    def test_approval(self):
        with Workshop(SHIPPING) as w:
            _, status = run(w, scripted(SHIPPING, [">="]))
            self.assertEqual((status, w.edits, w.diff()), ("approval", 0, ""))

    def test_wrong_path(self):
        with Workshop(SHIPPING) as w:
            for path in ("../secrets", "/tmp/x", r"C:\private.txt", ".env", "tests.py"):
                with self.assertRaisesRegex(Refused, "path"):
                    w.read_file(path)
            with self.assertRaisesRegex(Refused, "scope"):
                w.patch("can_fill.py", ">", ">=")

    def test_scope_and_fresh_read(self):
        with Workshop(SHIPPING, approved=True) as w:
            with self.assertRaisesRegex(Refused, "missing-evidence"):
                w.patch(SHIPPING.path, ">", "==")
            w.run_tests()
            w.read_file(SHIPPING.path)
            w.patch(SHIPPING.path, ">", "==")
            with self.assertRaisesRegex(Refused, "missing-evidence"):
                w.patch(SHIPPING.path, "==", ">=")
            w.read_file(SHIPPING.path)
            w.patch(SHIPPING.path, "==", ">=")
            w.read_file(SHIPPING.path)
            with self.assertRaisesRegex(Refused, "edit-limit"):
                w.patch(SHIPPING.path, ">=", "<")

    def test_modified_source_is_never_run(self):
        with Workshop(SHIPPING, approved=True) as w:
            (w.root / SHIPPING.path).write_text("unexpected contents", encoding="utf-8")
            with self.assertRaisesRegex(Refused, "unexpected-source"):
                w.run_tests()

    def test_bad_calls(self):
        with Workshop(SHIPPING) as w:
            for action in (Action("run_tests", {"review": True}), Action("shell", {}),
                           Action("read_file", {}), Action("search", {"query": 7}),
                           Action("patch", {"path": SHIPPING.path, "old": ">", "new": "or True"}),
                           Action("search", {"query": " "}), Action("search", {"query": "x"*81})):
                with self.assertRaises(Refused):
                    execute(w, action)
            self.assertEqual(w.edits, 0)

    def test_cleanup_on_failure(self):
        with self.assertRaises(Refused):
            with Workshop(SHIPPING) as w:
                root = w.root
                w.read_file("missing")
        self.assertFalse(root.exists())


class ModelTests(unittest.TestCase):
    def test_malformed(self):
        sample = reply("run_tests", {})
        sample["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"] = "broken"
        for payload in (sample, {}, {"choices": []}, {"choices": [{"message": {"tool_calls": []}}]},
                        reply("verdict", {"decision": "accept"}), reply("patch", {"old": ">"})):
            with self.assertRaises(Refused):
                decode(payload)

    def test_ambiguous_and_truncated(self):
        sample = reply("run_tests", {})
        sample["choices"][0]["message"]["tool_calls"] *= 2
        with self.assertRaisesRegex(Refused, "invalid-call"):
            decode(sample)
        sample["choices"][0]["finish_reason"] = "length"
        with self.assertRaisesRegex(Refused, "truncated"):
            decode(sample)

    def test_http_errors(self):
        with patch("local_model.HTTPConnection") as client:
            response = client.return_value.getresponse.return_value
            for code, data, expected in [(302, b"", "http-302"), (200, b"{", "invalid-json"),
                                         (200, b" " * 65537, "response-size")]:
                response.status, response.read.return_value = code, data
                with self.assertRaisesRegex(Refused, expected):
                    request_call("demo", 8000, [], [])

    def test_read_only_reviewer(self):
        with patch("review.request_call", return_value=reply("patch", {})):
            with self.assertRaisesRegex(Refused, "tool"):
                second_opinion({}, "reviewer", 8000)

    def test_loopback_protocol(self):
        requests = []
        answers = [("run_tests", {}), ("search", {"query": "free_shipping"}),
                   ("read_file", {"path": SHIPPING.path}),
                   ("patch", {"path": SHIPPING.path, "old": ">", "new": ">="}),
                   ("run_tests", {}), ("verdict", {"decision": "accept"})]

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                requests.append((self.path, body))
                i = len(requests)
                raw = json.dumps(reply(*answers[i - 1], n=i)).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        with HTTPServer(("127.0.0.1", 0), Handler) as server, Workshop(SHIPPING, approved=True) as w:
            t = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
            t.start()
            try:
                port = server.server_port
                events, status = run(w, local_policy(SHIPPING, "writer", port))
                self.assertEqual((len(events), status), (5, "verified"))
                self.assertEqual(second_opinion(handoff(w), "reader", port), "accept")
            finally:
                server.shutdown()
                t.join()
        self.assertEqual(len(requests), 6)
        for path, body in requests:
            self.assertEqual(path, "/v1/chat/completions")
            for a, b in zip(body["messages"][2::2], body["messages"][3::2], strict=True):
                self.assertEqual(a["tool_calls"][0]["id"], b["tool_call_id"])
        self.assertEqual(len(requests[-1][1]["tools"]), 1)
        self.assertEqual(requests[-1][1]["tools"][0]["function"]["name"], "verdict")


if __name__ == "__main__":
    unittest.main()
