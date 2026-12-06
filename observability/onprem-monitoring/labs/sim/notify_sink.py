#!/usr/bin/env python3
"""Alertmanager webhook 수신기. 실제로는 Slack·PagerDuty·메일 자리입니다.

POST /<채널>   Alertmanager가 보낸 알림 묶음을 받아 한 줄 요약을 표준 출력(docker logs)에 남김
GET  /log      받은 알림 요약 목록(최근 200개)
"""
import json, time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LOG = deque(maxlen=200)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        chan = self.path.strip("/") or "default"
        batch = len(body.get("alerts", []))   # Alertmanager가 한 번에 묶어 보낸 알림 수(group_by 결과)
        for a in body.get("alerts", []):
            lab = a.get("labels", {})
            line = (f'{time.strftime("%H:%M:%S")} [{chan}] {a.get("status","?").upper():8} {lab.get("alertname")} '
                    f'severity={lab.get("severity","-")} instance={lab.get("instance", lab.get("device","-"))} '
                    f'receiver={body.get("receiver")} 묶음={batch}건')
            LOG.append(line)
            print(line, flush=True)
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        data = ("\n".join(LOG) + "\n").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 9099), H).serve_forever()
