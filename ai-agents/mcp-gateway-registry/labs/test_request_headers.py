"""HTTP 헤더 전달과 사용자 식별을 분리하는 로컬 실습. 실제 IdP나 Gateway는 필요 없다."""

import json
import secrets
import threading
import unittest
from contextlib import ExitStack, contextmanager
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer


TRACE = "x-inventory-trace"
IDENTITY = ("x-employee-id", "x-department-code", "x-tenant-id")
DIRECTORY = {
    "actor-a": ("LAB-101", "sales", "north"),
    "actor-b": ("LAB-202", "support", "south"),
}
# 두 종류의 임시 표는 서로 다른 대상의 토큰을 흉내 낸다. 실제 토큰 교환은 하지 않는다.
CLIENT = {user: "Bearer " + secrets.token_hex(16) for user in DIRECTORY}
BACKEND = {user: "Bearer " + secrets.token_hex(16) for user in DIRECTORY}
SESSION = {token: user for user, token in CLIENT.items()}
SUBJECT = {token: user for user, token in BACKEND.items()}


def forward(headers):
    """실습에 필요한 필드만 모사한다. 제품의 전체 필터가 아니다."""
    return {k: v for k, v in headers.items() if k in (TRACE, "x-user", *IDENTITY)}


def inject(headers, token):
    result = {k: v for k, v in headers.items() if k != "x-user"}
    result["authorization"] = "Bearer " + token
    return result


def post(port, path, headers, body):
    conn = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("POST", path, body, headers)
        response = conn.getresponse()
        return response.status, json.loads(response.read())
    finally:
        conn.close()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        headers = {k.lower(): v for k, v in self.headers.items()}
        status, data = self.server.handle_post(self.path, headers, body)
        payload = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


@contextmanager
def listen(handle_post):
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.handle_post = handle_post
        thread = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            thread.join()


class HeaderTest(unittest.TestCase):
    def setUp(self):
        self.observed = []
        self.calls = []
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.backend_port = self.stack.enter_context(listen(self.backend))
        self.entry = self.stack.enter_context(listen(self.gateway))

    def backend(self, path, headers, body):
        if path != "/mcp":
            return 404, {}
        actor = SUBJECT.get(headers.get("authorization"))
        if actor is None:
            return 401, {}
        # 실습용 관측값과 업무에 넘길 값을 분리한다. 원문 인증 헤더는 기록하지 않는다.
        self.observed.append({
            "raw": tuple(headers.get(k) for k in IDENTITY),
            "trace": headers.get(TRACE),
            "unexpected": sorted(set(headers) & {"cookie", "x-authorization", "x-user"}),
        })
        # 백엔드 입구에서 신뢰할 수 있는 식별값 세 개만 새로 만든다.
        trusted = dict(zip(IDENTITY, DIRECTORY[actor]))
        if TRACE in headers:
            trusted[TRACE] = headers[TRACE]
        request = json.loads(body)
        if request["method"] != "tools/call" or request["params"] != {
            "name": "lookup_inventory", "arguments": {"sku": "widget-a"}
        }:
            return 400, {}
        self.calls.append(trusted)
        return 200, {"jsonrpc": "2.0", "id": request["id"],
                     "result": {"content": [{"type": "text", "text": "7"}]}}

    def gateway(self, path, headers, body):
        if path != "/seoul/mcp":
            return 404, {}
        user = SESSION.get(headers.get("x-authorization"))
        if user is None:
            return 401, {}
        outgoing = inject(forward(headers), BACKEND[user].split()[1])
        outgoing["content-type"] = "application/json"
        return post(self.backend_port, "/mcp", outgoing, body)

    def call(self, user, trace=None, **extra):
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if user:
            headers["X-Authorization"] = CLIENT[user]
        if trace is not None:
            headers["X-Inventory-Trace"] = trace
        headers.update(extra)
        body = json.dumps({"jsonrpc": "2.0", "id": len(self.calls) + 1, "method": "tools/call",
                           "params": {"name": "lookup_inventory", "arguments": {"sku": "widget-a"}}})
        return post(self.entry, "/seoul/mcp", headers, body.encode())

    def test_trace_changes_and_missing_stays_missing(self):
        for trace in ("Lab-A01", "Lab-B02", None):
            status, reply = self.call("actor-a", trace)
            self.assertEqual(status, 200)
            self.assertEqual(reply["result"]["content"][0]["text"], "7")
            self.assertEqual(self.observed[-1]["trace"], trace)
            self.assertEqual(self.calls[-1].get(TRACE), trace)

    def test_identity_is_derived_even_when_client_disagrees(self):
        given = ("LAB-000", "demo", "sample")
        for user in ("actor-a", "actor-b"):
            status, _ = self.call(user, "Lab-C03", **dict(zip(IDENTITY, given)))
            self.assertEqual(status, 200)
            self.assertEqual(self.observed[-1]["raw"], given)
            self.assertEqual(tuple(self.calls[-1][k] for k in IDENTITY), DIRECTORY[user])
            self.assertEqual(self.calls[-1][TRACE], "Lab-C03")

    def test_ingress_credentials_are_not_relayed(self):
        status, _ = self.call("actor-a", Cookie="demo=fixture", **{"X-User": "demo"})
        self.assertEqual(status, 200)
        self.assertEqual(self.observed[0]["unexpected"], [])
        self.assertEqual(self.observed[0]["raw"], (None, None, None))
        self.assertEqual(self.calls[0]["x-employee-id"], "LAB-101")

    def test_no_session_no_call(self):
        status, _ = self.call(None, "Lab-D04", **{"X-Employee-ID": "LAB-101"})
        self.assertEqual(status, 401)
        self.assertEqual(self.observed, [])
        self.assertEqual(self.calls, [])

    def test_backend_rejects_client_credential(self):
        status, _ = post(self.backend_port, "/mcp", {"Authorization": CLIENT["actor-a"]}, b"{}")
        self.assertEqual(status, 401)
        self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
