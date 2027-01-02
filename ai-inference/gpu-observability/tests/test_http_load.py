import argparse
import contextlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import http_load
from common import percentile


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.responses = 0
        self.fail_after_warmup = False
        self.bad_shape = False
        self.incomplete = False
        test = self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                test.responses += 1
                if test.fail_after_warmup and test.responses > 1:
                    self.send_response(429)
                    self.end_headers()
                    self.wfile.write(b'{"error":"bounded overload fixture"}')
                elif body.get("stream"):
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.end_headers()
                    events = [{"choices": [{"delta": {"role": "assistant", "content": ""}}]},
                              {"choices": [{"delta": {"content": "Blue"}}]},
                              {"choices": [], "usage": {"completion_tokens": 1, "prompt_tokens": 4}}]
                    for event in events:
                        self.wfile.write(("data: " + json.dumps(event) + "\n\n").encode())
                    if not test.incomplete:
                        self.wfile.write(b"data: [DONE]\n\n")
                else:
                    self.send_response(200)
                    self.end_headers()
                    vector = [1.0, 0.0] if not test.bad_shape else [1.0]
                    self.wfile.write(json.dumps([vector for _ in body["inputs"]]).encode())
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.temp = tempfile.TemporaryDirectory()
        self.args = argparse.Namespace(url=f"http://127.0.0.1:{self.server.server_port}",
            kind="tei", batch=2, dimension=2, repeat=1, model="lab-model", max_tokens=16,
            stream=False, seconds=1, concurrency=2, timeout=2, stop_latency=2,
            max_requests=8, output=str(Path(self.temp.name) / "report.json"))

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.temp.cleanup()

    def test_real_http_cap_and_warmup_exclusion(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(http_load.run(self.args), 0)
        report = json.loads(Path(self.args.output).read_text())
        self.assertEqual(report["attempted"], 8)
        self.assertEqual(report["successful"], 8)
        self.assertEqual(self.responses, 9)
        self.assertAlmostEqual(report["success_texts_per_second"], 16 / report["elapsed_seconds"])

    def test_error_does_not_count_as_success_and_stops_load(self):
        self.fail_after_warmup = True
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(http_load.run(self.args), 1)
        report = json.loads(Path(self.args.output).read_text())
        self.assertEqual(report["successful"], 0)
        self.assertLessEqual(report["attempted"], self.args.concurrency)
        self.assertTrue(all(r["status"] == 429 for r in report["requests"]))

    def test_http_200_with_wrong_embedding_shape_fails(self):
        self.bad_shape = True
        self.assertEqual(http_load.run(self.args), 1)
        self.assertEqual(json.loads(Path(self.args.output).read_text())["phase"], "warmup_failed")

    def test_stream_content_and_usage_are_separate_from_empty_role_chunk(self):
        self.args.kind, self.args.stream = "vllm", True
        row = http_load.request(self.args, json.dumps(http_load.payload(self.args)).encode())
        self.assertTrue(row["ok"])
        self.assertEqual(row["content_chunks"], 1)
        self.assertEqual(row["completion_tokens"], 1)
        self.assertIsNone(row["content_chunk_gap_p95_seconds"])
        self.assertGreaterEqual(row["e2e_seconds"], row["first_content_seconds"])

    def test_stream_without_done_is_failure(self):
        self.args.kind, self.args.stream, self.incomplete = "vllm", True, True
        row = http_load.request(self.args, json.dumps(http_load.payload(self.args)).encode())
        self.assertFalse(row["ok"])


class ContractTests(unittest.TestCase):
    def test_percentiles_small_samples_and_empty(self):
        self.assertIsNone(percentile([], .95))
        self.assertEqual(percentile([4, 1, 3, 2], .95), 4)
        self.assertEqual(percentile([4, 1, 3, 2], .5), 2)

    def test_unsupported_endpoint_and_bad_values_rejected(self):
        for url in ["https://127.0.0.1", "http://example.com", "http://user:pass@localhost", "http://localhost/x"]:
            with self.assertRaises(ValueError):
                http_load.endpoint(url)
        with self.assertRaises(ValueError):
            http_load.validate_response("tei", [[float("nan"), 0]], 1, 2)


if __name__ == "__main__":
    unittest.main()
