#!/usr/bin/env python3
"""자산 대장(CMDB) 흉내: /data/inventory.json 을 읽어 Prometheus HTTP SD 형식으로 내놓습니다.

GET /inventory          사람이 보는 원본 목록
GET /sd/node            node_exporter 대상 [{"targets": ["web-01:9100"], "labels": {...}}]
GET /sd/app             앱 /metrics 대상 (app_port 가 있는 서버만)
요청마다 파일을 다시 읽으므로 inventory.json 을 고치면 다음 SD 갱신 때 반영됩니다.
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FILE = "/data/inventory.json"
LABELS = ("dc", "rack", "role", "env", "switch", "switch_port", "bmc")


def sd(port_key):
    with open(FILE) as f:
        hosts = json.load(f)["servers"]
    groups = []
    for h in hosts:
        if h.get("status", "active") != "active" or port_key not in h:
            continue
        labels = {f"__meta_cmdb_{k}": str(h[k]) for k in LABELS if k in h}
        labels["__meta_cmdb_hostname"] = h["hostname"]
        groups.append({"targets": [f'{h["hostname"]}:{h[port_key]}'], "labels": labels})
    return groups


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        try:
            if self.path == "/inventory":
                body = json.load(open(FILE))
            elif self.path == "/sd/node":
                body = sd("node_port")
            elif self.path == "/sd/app":
                body = sd("app_port")
            else:
                self.send_response(404)
                self.end_headers()
                return
            data, code = json.dumps(body, ensure_ascii=False, indent=1).encode(), 200
        except (OSError, ValueError) as e:  # 파일이 깨지면 500: Prometheus는 마지막 성공 목록을 유지합니다
            data, code = json.dumps({"error": str(e)}).encode(), 500
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), H).serve_forever()
