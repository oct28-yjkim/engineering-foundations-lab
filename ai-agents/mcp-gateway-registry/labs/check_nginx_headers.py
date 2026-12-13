"""선택 실습. Linux Nginx와 1.40.0의 검토한 헤더 처리 코드만 로컬 시험에 연결한다."""

import argparse
import hashlib
import shutil
import socket
import subprocess
import tempfile
import time
import unittest
from contextlib import contextmanager
from pathlib import Path

import test_request_headers as lab


# ce85c150bd00e7db0ba3e1bbf9fe16bc432f6f06의 auth_server/server.py에서
# 아래 구간과 함수 래퍼를 조합한 코드의 SHA-256. 다른 버전은 실행하지 않는다.
REVIEWED = "893303e38d1b0d0ec74bd4db02abe29323a5c7c05410367058a48bfb336fd7a1"


def load_filters(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    parts = ["\n".join(lines[a - 1:b]) for a, b in (
        (874, 880), (8329, 8342), (8552, 8661), (8771, 8790)
    )]
    # OBO가 이미 성공한 뒤의 제거·주입 구간만 함수로 감싼다.
    parts += ["def inject(forward_headers, obo_token):",
              "\n".join(line[12:] for line in lines[10462:10468]),
              "    return forward_headers"]
    code = "\n".join(parts)
    if hashlib.sha256(code.encode()).hexdigest() != REVIEWED:
        raise SystemExit("Header code mismatch. Use the original auth_server/server.py at tag 1.40.0.")
    namespace = {"__builtins__": {"str": str, "dict": dict, "bool": bool, "frozenset": frozenset}}
    exec(code, namespace)
    return namespace["_forward_headers"], namespace["inject"]


@contextmanager
def proxy(binary, upstream):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with tempfile.TemporaryDirectory() as base:
        conf = Path(base) / "nginx.conf"
        conf.write_text(f"""
daemon off;
pid nginx.pid;
error_log stderr warn;
events {{}}
http {{
    access_log off;
    client_body_temp_path client;
    proxy_temp_path proxy;
    fastcgi_temp_path fastcgi;
    scgi_temp_path scgi;
    uwsgi_temp_path uwsgi;
    server {{
        listen 127.0.0.1:{port};
        location /seoul/ {{
            proxy_pass http://127.0.0.1:{upstream};
            proxy_http_version 1.1;
            proxy_set_header Host $host;
            proxy_set_header X-Authorization $http_x_authorization;
            proxy_set_header X-User "fixture-validated";
            proxy_set_header X-Registered-Server-Path "/seoul";
            proxy_set_header X-Registered-Route-Mode "direct";
            proxy_pass_request_headers on;
            proxy_set_header Connection "";
            proxy_set_header Accept $http_accept;
        }}
    }}
}}
""", encoding="utf-8")
        proc = subprocess.Popen([binary, "-p", base + "/", "-e", "stderr", "-c", str(conf)])
        try:
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError("Nginx failed to start")
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                        break
                except OSError:
                    time.sleep(0.02)
            else:
                raise TimeoutError("Nginx did not become ready")
            yield port
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("server_py", type=Path)
    args = parser.parse_args()
    nginx = shutil.which("nginx")
    if not nginx:
        parser.error("nginx is required in PATH")
    forward, lab.inject = load_filters(args.server_py)

    def filter_request(headers):
        if headers.get("x-registered-route-mode") != "direct" or headers.get("x-user") != "fixture-validated":
            raise AssertionError("Nginx did not apply the lab markers")
        outgoing = forward(headers, relay_authorization=False)
        if set(outgoing) & {"cookie", "authorization", "x-authorization", "x-registered-route-mode"}:
            raise AssertionError("Unexpected downstream headers")
        return outgoing

    lab.forward = filter_request

    class NginxHeaderTest(lab.HeaderTest):
        def setUp(self):
            super().setUp()
            self.entry = self.stack.enter_context(proxy(nginx, self.entry))

        def tearDown(self):
            print(self._testMethodName, "observed", self.observed, "effective", self.calls)

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(NginxHeaderTest)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)


if __name__ == "__main__":
    main()
