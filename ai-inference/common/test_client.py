import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from client import completion, sse_events, summarize


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if body["model"] == "missing":
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b'{"error":"missing model"}')
            return
        self.send_response(200)
        self.end_headers()
        if body["stream"]:
            for item in [{"choices": [{"text": ""}]}, {"choices": [{"text": "hello"}]},
                         {"choices": [], "usage": {"completion_tokens": 1}}]:
                self.wfile.write(("data: " + json.dumps(item) + "\n\n").encode())
                self.wfile.flush()
            if body["model"] != "truncated":
                self.wfile.write(b"data: [DONE]\n\n")
        else:
            self.wfile.write(b'{"choices":[{"text":"hello"}],"usage":{"completion_tokens":1}}')


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = "http://127.0.0.1:" + str(cls.server.server_port)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def test_http_and_stream_contract(self):
        for stream in (False, True):
            r = completion(self.url, "lab-model", "hello", stream=stream)
            self.assertTrue(r["ok"])
            self.assertEqual(r["text"], "hello")
            self.assertEqual(r["usage"]["completion_tokens"], 1)
            self.assertEqual(r["first_text_ms"] is not None, stream)

    def test_error_and_truncated_stream_are_failures(self):
        self.assertEqual(completion(self.url, "missing", "hi")["status"], 404)
        self.assertFalse(completion(self.url, "truncated", "hi", stream=True)["ok"])

    def test_sse_comments_and_multiline(self):
        self.assertEqual(list(sse_events([b": keepalive\n", b"data: a\n", b"data: b\n", b"\n"])), ["a\nb"])

    def test_missing_usage_not_fabricated(self):
        r = {"ok": True, "e2e_ms": 10, "first_text_ms": 3, "usage": None}
        self.assertIsNone(summarize([r], 1)["output_tokens_per_s"])


if __name__ == "__main__":
    unittest.main()
