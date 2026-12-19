#!/usr/bin/env python3
"""Envoy LAB용 작은 backend.

python3 backend.py --name v1 --port 18081

경로
  /version        200, {"version", "request_id", "host"}
  /headers        200, 받은 요청 header 전체
  /delay/<ms>     <ms> 만큼 기다린 뒤 200
  /fail           항상 503
  /health         200 (sick 상태면 503)
  /admin/sick     이후 모든 요청 503 (outlier 실습용)
  /admin/heal     정상 상태로 복귀
그 밖의 경로는 404. 요청마다 한 줄씩 표준 출력에 기록합니다.
"""
import argparse
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

STATE = {"sick": False}
LOCK = threading.Lock()


def make_handler(name):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *args):  # 기본 로그 대신 한 줄 기록
            pass

        def send_json(self, code, body):
            data = (json.dumps(body, ensure_ascii=False) + "\n").encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Backend", name)
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            rid = self.headers.get("X-Request-Id", "-")
            path = self.path.split("?", 1)[0]
            print(f"{time.strftime('%H:%M:%S')} {name} {path} rid={rid}", flush=True)
            base = {"version": name, "request_id": rid, "host": self.headers.get("Host")}
            if path == "/admin/sick":
                STATE["sick"] = True
                return self.send_json(200, {"version": name, "sick": True})
            if path == "/admin/heal":
                STATE["sick"] = False
                return self.send_json(200, {"version": name, "sick": False})
            if STATE["sick"]:
                return self.send_json(503, dict(base, error="sick"))
            if path in ("/version", "/health", "/"):
                return self.send_json(200, base)
            if path == "/headers":
                return self.send_json(200, dict(base, headers=dict(self.headers)))
            if path.startswith("/delay/"):
                ms = int(path.rsplit("/", 1)[1])
                time.sleep(ms / 1000)
                return self.send_json(200, dict(base, delayed_ms=ms))
            if path == "/fail":
                return self.send_json(503, dict(base, error="fail"))
            return self.send_json(404, dict(base, error="not found"))

    return Handler


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name", default="v1")
    p.add_argument("--port", type=int, default=18081)
    p.add_argument("--host", default="127.0.0.1")
    a = p.parse_args()
    srv = ThreadingHTTPServer((a.host, a.port), make_handler(a.name))
    print(f"{a.name} listening on {a.host}:{a.port}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main()
