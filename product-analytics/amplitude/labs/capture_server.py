"""로컬 수집 기록 서버 — 실제 Browser SDK가 보내는 HTTP V2 요청을 그대로 기록합니다.

Amplitude 서버를 흉내 내지 않습니다. 중복 제거·사용자 병합·차트 계산은 하지 않고,
요청 본문을 requests.jsonl에 적은 뒤 응답 모드(mode 파일)대로 상태 코드만 돌려줍니다.
표준 라이브러리만 씁니다. 127.0.0.1에만 바인딩합니다.

사용: python3 capture_server.py --port 18091 --work <작업 폴더> --static <labs/sdk 폴더>
응답 모드(<작업 폴더>/mode 파일 한 줄):
  ok         200 + events_ingested (기본)
  500        항상 500
  500-once   다음 요청 하나만 500, 그다음부터 200
  429        항상 429 (HTTP V2 형식의 throttled 필드 포함)
  429-once   다음 요청 하나만 429
  413        이벤트가 2개 이상인 요청은 413, 1개짜리는 200
  400        항상 400 (missing_event_type_field 형식)
  drop       응답 없이 연결을 끊음
"""

from __future__ import annotations

import argparse
import http.server
import json
import pathlib
import threading
import time

LOCK = threading.Lock()
STATIC = {"/harness.html": ("harness.html", "text/html; charset=utf-8"),
          "/harness.mjs": ("harness.mjs", "text/javascript; charset=utf-8")}
MAX_BODY = 2 * 1024 * 1024


def make_handler(work: pathlib.Path, static: pathlib.Path):
    sdk_file = work / "sdk" / "package" / "lib" / "scripts" / "amplitude-min.umd.js"

    class Handler(http.server.BaseHTTPRequestHandler):
        server_version = "efl-capture/1"

        def log_message(self, *args):  # 터미널을 조용히
            pass

        def send_bytes(self, status: int, body: bytes, ctype: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path == "/_health":
                return self.send_bytes(200, b"ok\n", "text/plain")
            if path == "/sdk.js" and sdk_file.exists():
                return self.send_bytes(200, sdk_file.read_bytes(), "text/javascript; charset=utf-8")
            if path in STATIC:
                name, ctype = STATIC[path]
                return self.send_bytes(200, (static / name).read_bytes(), ctype)
            self.send_bytes(404, b"not found\n", "text/plain")

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(min(length, MAX_BODY))
            path = self.path.split("?", 1)[0]
            if path == "/_result":
                (work / "result.json").write_bytes(body)
                return self.send_bytes(204, b"", "text/plain")
            if path not in ("/2/httpapi", "/batch"):
                return self.send_bytes(404, b"not found\n", "text/plain")
            try:
                data = json.loads(body.decode("utf-8"))
            except ValueError:
                data = {}
            events = data.get("events") if isinstance(data, dict) else None
            events = events if isinstance(events, list) else []
            with LOCK:
                mode_file = work / "mode"
                mode = mode_file.read_text().strip() if mode_file.exists() else "ok"
                if mode.endswith("-once"):
                    mode_file.write_text("ok\n")
                    mode = mode[:-5]
                seq_file = work / "seq"
                seq = int(seq_file.read_text()) + 1 if seq_file.exists() else 1
                seq_file.write_text(str(seq))
                if mode == "drop":
                    status = 0
                elif mode == "413":
                    status = 413 if len(events) > 1 else 200
                else:
                    status = {"ok": 200, "500": 500, "429": 429, "400": 400}.get(mode, 200)
                record = {"seq": seq, "path": path, "status": status, "received_ms": int(time.time() * 1000),
                          "bytes": len(body), "options": data.get("options") if isinstance(data, dict) else None,
                          "events": [{k: v for k, v in e.items() if k != "user_agent"} for e in events
                                     if isinstance(e, dict)]}
                with (work / "requests.jsonl").open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            if status == 0:
                self.close_connection = True
                self.connection.close()
                return
            if status == 200:
                reply = {"code": 200, "events_ingested": len(events), "payload_size_bytes": len(body),
                         "server_upload_time": int(time.time() * 1000)}
            elif status == 429:
                reply = {"code": 429, "error": "Too many requests for some devices and users",
                         "eps_threshold": 30, "throttled_devices": {}, "throttled_users": {},
                         "throttled_events": [], "exceeded_daily_quota_devices": {}, "exceeded_daily_quota_users": {}}
            elif status == 413:
                reply = {"code": 413, "error": "Payload too large"}
            elif status == 400:
                reply = {"code": 400, "error": "Request missing required field", "missing_field": "event_type"}
            else:
                reply = {"code": status, "error": "lab server error"}
            self.send_bytes(status, json.dumps(reply).encode(), "application/json")

    return Handler


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=18091)
    ap.add_argument("--work", required=True)
    ap.add_argument("--static", required=True)
    args = ap.parse_args()
    work = pathlib.Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", args.port),
                                             make_handler(work, pathlib.Path(args.static)))
    server.serve_forever()


if __name__ == "__main__":
    main()
