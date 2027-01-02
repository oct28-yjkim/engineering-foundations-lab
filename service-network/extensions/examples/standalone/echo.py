"""Local-only HTTP fixture for the HCM/Lua lesson; Python 3, no dependencies."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit


class EchoHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path not in ("/inspect", "/blocked"):
            self.send_error(404)
            return
        payload = {
            "method": self.command,
            "path": self.path,
            "x-netlab-request": self.headers.get("x-netlab-request"),
        }
        body = (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 18080), EchoHandler) as server:
        print("Local echo: http://127.0.0.1:18080/inspect", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
