#!/usr/bin/env python3
"""Okta 코스 LAB 서버 3종과 Okta 동작 흉내 클라이언트(표준 라이브러리 + idp.py).

  servers.py scim --port 18081    # 앱 쪽 SCIM 2.0 서버(Okta가 사용자를 넣어 주는 대상)
  servers.py api  --port 18082    # 보고서 API(리소스 서버): 액세스 토큰 검사
  servers.py hook --port 18083    # 이벤트 훅 수신기(Okta 이벤트 훅 형식)
  servers.py okta-assign alice    # Okta가 앱 할당 때 보내는 SCIM 요청 순서를 그대로 보냄
  servers.py okta-unassign alice  # 할당 해제 = PATCH active:false
  servers.py okta-push-group engineering alice carol   # 그룹 푸시

요청 형식은 Okta SCIM 2.0 가이드(https://developer.okta.com/docs/api/openapi/okta-scim/guides/scim-20/)를 따릅니다.
"""
import argparse
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idp  # noqa: E402

SCIM_TOKEN = os.environ.get("OKTA_LAB_SCIM_TOKEN", "scim-lab-token")
HOOK_SECRET = os.environ.get("OKTA_LAB_HOOK_SECRET", "hook-lab-secret")
USER_SCHEMA = "urn:ietf:params:scim:schemas:core:2.0:User"
GROUP_SCHEMA = "urn:ietf:params:scim:schemas:core:2.0:Group"
LIST_SCHEMA = "urn:ietf:params:scim:api:messages:2.0:ListResponse"
PATCH_SCHEMA = "urn:ietf:params:scim:api:messages:2.0:PatchOp"
ERROR_SCHEMA = "urn:ietf:params:scim:api:messages:2.0:Error"
LAB_PEOPLE = {
    "alice": ("Alice", "Kim", "Engineering"),
    "bob": ("Bob", "Lee", "Sales"),
    "carol": ("Carol", "Park", "Security"),
    "dave": ("Dave", "Choi", "Engineering"),
}


def log_line(path, line):
    with open(path, "a") as fh:
        fh.write(line + "\n")


class Base(BaseHTTPRequestHandler):
    server_version = "efl-okta-lab"

    def log_message(self, *args):
        pass

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b""
        return json.loads(raw) if raw else None

    def send(self, status, obj=None, headers=None, ctype="application/scim+json"):
        data = b"" if obj is None else json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(status)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        if obj is not None:
            self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


# ---------------------------------------------------------------- SCIM 서버
class Scim(Base):
    users = {}
    groups = {}
    fault = {"mode": None, "count": 0}
    lock = threading.Lock()
    logfile = None

    def record(self, status, note=""):
        q = urllib.parse.unquote(self.path)
        log_line(self.logfile, "%s %s -> %d%s" % (self.command, q, status, " " + note if note else ""))

    def error(self, status, detail, headers=None):
        self.record(status, detail)
        self.send(status, {"schemas": [ERROR_SCHEMA], "status": str(status), "detail": detail}, headers)

    def ok(self, status, obj=None, note=""):
        self.record(status, note)
        self.send(status, obj)

    def route(self):
        p = urllib.parse.urlsplit(self.path)
        if p.path.startswith("/_lab/"):
            return self.lab(p)
        if self.headers.get("Authorization") != "Bearer " + SCIM_TOKEN:
            return self.error(401, "인증 실패")
        with self.lock:
            f = self.fault
            if f["mode"] == "429" and f["count"] > 0:
                f["count"] -= 1
                reset = int(time.time()) + 2
                return self.error(429, "too many requests", {
                    "X-Rate-Limit-Limit": "10", "X-Rate-Limit-Remaining": "0", "X-Rate-Limit-Reset": str(reset)})
        parts = [x for x in p.path.split("/") if x]
        if parts[:2] != ["scim", "v2"] or len(parts) < 3:
            return self.error(404, "없는 경로")
        kind, rid = parts[2], (parts[3] if len(parts) > 3 else None)
        q = dict(urllib.parse.parse_qsl(p.query))
        store = {"Users": self.users, "Groups": self.groups}.get(kind)
        if store is None:
            return self.error(404, "없는 리소스")
        with self.lock:
            return self.dispatch(kind, store, rid, q)

    def dispatch(self, kind, store, rid, q):
        m = self.command
        if m == "GET" and rid is None:
            items = list(store.values())
            flt = q.get("filter")
            if flt:
                attr, op, val = flt.split(" ", 2)
                val = val.strip('"')
                items = [x for x in items if op == "eq" and str(x.get(attr, "")).lower() == val.lower()]
            start, count = int(q.get("startIndex", 1)), int(q.get("count", 100))
            page = items[start - 1:start - 1 + count]
            total = len(items)
            if self.fault["mode"] == "string-ints":
                return self.ok(200, {"schemas": [LIST_SCHEMA], "totalResults": str(total), "startIndex": str(start),
                                     "itemsPerPage": str(len(page)), "Resources": page}, "(정수 칸을 문자열로 보냄)")
            return self.ok(200, {"schemas": [LIST_SCHEMA], "totalResults": total, "startIndex": start,
                                 "itemsPerPage": len(page), "Resources": page}, "totalResults=%d" % total)
        if m == "GET":
            if rid not in store:
                return self.error(404, "User not found" if kind == "Users" else "Group not found")
            return self.ok(200, store[rid])
        if m == "POST" and rid is None:
            b = self.body()
            key = "userName" if kind == "Users" else "displayName"
            if any(x.get(key, "").lower() == b.get(key, "").lower() for x in store.values()):
                return self.error(409, "User already exists in the database." if kind == "Users" else "Group already exists")
            new = dict(b)
            new.pop("password", None)
            new["id"] = str(uuid.uuid4())
            new["meta"] = {"resourceType": kind[:-1], "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
            if kind == "Groups":
                new["members"] = new.get("members") or []
            store[new["id"]] = new
            return self.ok(201, new, "생성")
        if rid not in store:
            return self.error(404, "User not found" if kind == "Users" else "Group not found")
        if m == "PUT":
            b = self.body()
            b.pop("password", None)
            b["id"], b["meta"] = rid, store[rid]["meta"]
            store[rid] = b
            return self.ok(200, b, "전체 교체")
        if m == "PATCH":
            b = self.body()
            notes = []
            for op in b.get("Operations", []):
                kind_op, path, value = op.get("op", "").lower(), op.get("path"), op.get("value")
                cur = store[rid]
                if path is None and isinstance(value, dict):
                    cur.update(value)
                    notes.append("%s %s" % (kind_op, json.dumps(value, ensure_ascii=False)))
                elif path == "members" and kind_op == "add":
                    have = {x["value"] for x in cur.setdefault("members", [])}
                    cur["members"] += [v for v in value if v["value"] not in have]
                    notes.append("members +%d" % len(value))
                elif path == "members" and kind_op == "replace":
                    cur["members"] = value
                    notes.append("members = %d명" % len(value))
                elif path and path.startswith("members[value eq") and kind_op == "remove":
                    target = path.split('"')[1]
                    cur["members"] = [x for x in cur.get("members", []) if x["value"] != target]
                    notes.append("members -1")
                elif path:
                    cur[path] = value
                    notes.append("%s %s=%s" % (kind_op, path, json.dumps(value, ensure_ascii=False)))
            return self.ok(200, store[rid], "; ".join(notes))
        if m == "DELETE":
            del store[rid]
            return self.ok(204, None)
        return self.error(405, "허용하지 않는 메서드")

    def lab(self, p):
        if p.path == "/_lab/log":
            data = open(self.logfile).read() if os.path.exists(self.logfile) else ""
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(data.encode())
            return
        if p.path == "/_lab/users":
            rows = sorted(((u["userName"], u.get("active"), u.get("name", {}).get("familyName", ""),
                            [g["displayName"] for g in self.groups.values()
                             if any(m["value"] == u["id"] for m in g.get("members", []))]) for u in self.users.values()))
            return self.send(200, [{"userName": a, "active": b, "familyName": c, "groups": d} for a, b, c, d in rows], ctype="application/json")
        if p.path == "/_lab/fault":
            q = dict(urllib.parse.parse_qsl(p.query))
            self.fault.update(mode=q.get("mode") or None, count=int(q.get("count", 0)))
            return self.send(200, self.fault, ctype="application/json")
        if p.path == "/_lab/reset":
            self.users.clear()
            self.groups.clear()
            self.fault.update(mode=None, count=0)
            open(self.logfile, "w").close()
            return self.send(200, {"reset": True}, ctype="application/json")
        self.send(404, {"detail": "없는 경로"}, ctype="application/json")

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = route


# ---------------------------------------------------------------- 보고서 API(리소스 서버)
class Api(Base):
    jwks_cache = None
    refetch = True
    leeway = 0
    logfile = None

    def route(self):
        p = urllib.parse.urlsplit(self.path)
        need = {("GET", "/reports"): "reports:read", ("POST", "/reports"): "reports:write",
                ("GET", "/reports-strict"): "reports:read"}.get((self.command, p.path))
        if need is None:
            return self.send(404, {"error": "not_found"}, ctype="application/json")
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return self.deny(401, "invalid_request", "Bearer 토큰 없음")
        token = auth[7:]
        ok, why, claims = idp.verify_token(token, aud="reports-api", scope=need, leeway=self.leeway,
                                           jwks_cache=self.jwks_cache, refetch=self.refetch)
        if not ok:
            code, err = (403, "insufficient_scope") if why.startswith("scope") else (401, "invalid_token")
            return self.deny(code, err, why)
        if p.path == "/reports-strict":
            active = introspect(token)
            if not active:
                return self.deny(401, "invalid_token", "introspection active=false (폐기·세션 종료)")
        log_line(self.logfile, "%s %s -> 200 client=%s" % (self.command, p.path, claims.get("azp")))
        self.send(200, {"reports": ["2026-11 매출", "2026-11 비용"] if self.command == "GET" else "created",
                        "client": claims.get("azp")}, ctype="application/json")

    def deny(self, status, err, why):
        log_line(self.logfile, "%s %s -> %d %s (%s)" % (self.command, urllib.parse.urlsplit(self.path).path, status, err, why))
        self.send(status, {"error": err, "error_description": why},
                  {"WWW-Authenticate": 'Bearer error="%s"' % err}, ctype="application/json")

    do_GET = do_POST = route


def introspect(token):
    data = urllib.parse.urlencode({"token": token}).encode()
    req = urllib.request.Request(idp.BASE + "/protocol/openid-connect/token/introspect", data=data)
    import base64
    req.add_header("Authorization", "Basic " + base64.b64encode(b"reports-api:reports-api-secret").decode())
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=10) as r:
        return json.load(r).get("active", False)


# ---------------------------------------------------------------- 이벤트 훅 수신기
class Hook(Base):
    seen = set()
    logfile = None

    def do_GET(self):
        ch = self.headers.get("x-okta-verification-challenge")
        if not ch:
            return self.send(400, {"error": "no challenge"}, ctype="application/json")
        log_line(self.logfile, "GET 검증 요청 -> 200 verification 응답")
        self.send(200, {"verification": ch}, ctype="application/json")

    def do_POST(self):
        if self.headers.get("Authorization") != HOOK_SECRET:
            log_line(self.logfile, "POST -> 401 (Authorization 헤더 불일치)")
            return self.send(401, {"error": "unauthorized"}, ctype="application/json")
        b = self.body() or {}
        for ev in (b.get("data") or {}).get("events", []):
            eid = ev.get("uuid")
            if eid in self.seen:
                log_line(self.logfile, "이벤트 %s %s -> 중복, 무시" % (eid[:8], ev.get("eventType")))
                continue
            self.seen.add(eid)
            target = ",".join(t.get("alternateId", "") for t in ev.get("target", []))
            log_line(self.logfile, "이벤트 %s %s 대상=%s -> 처리" % (eid[:8], ev.get("eventType"), target))
        self.send(204)


def serve(handler, port, logfile):
    handler.logfile = logfile
    open(logfile, "a").close()
    ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()


# ---------------------------------------------------------------- Okta 흉내 클라이언트(SCIM)
SCIM_URL = os.environ.get("OKTA_LAB_SCIM_URL", "http://127.0.0.1:18081/scim/v2")


def scim(method, path, body=None, retries=3):
    url = SCIM_URL + path
    data = json.dumps(body).encode() if body is not None else None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Authorization", "Bearer " + SCIM_TOKEN)
        req.add_header("User-Agent", "Okta SCIM Client 1.0.0 (efl lab)")
        req.add_header("Accept", "application/scim+json")
        if data:
            req.add_header("Content-Type", "application/scim+json; charset=utf-8")
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=10) as r:
                raw = r.read()
                return r.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as e:
            raw = e.read()
            if e.code == 429 and attempt < retries:
                reset = int(e.headers.get("X-Rate-Limit-Reset", time.time() + 1))
                wait = max(0, reset - int(time.time())) + 1
                print("  429 → X-Rate-Limit-Reset까지 %d초 기다렸다 재시도 (%d/%d)" % (wait, attempt + 1, retries))
                time.sleep(wait)
                continue
            return e.code, (json.loads(raw) if raw else None)
    return 0, None


def say(method, path, status, note=""):
    print("%s %s -> %d%s" % (method, urllib.parse.unquote(path), status, "  " + note if note else ""))


def find_user(login):
    q = "/Users?" + urllib.parse.urlencode({"filter": 'userName eq "%s@example.com"' % login, "startIndex": 1, "count": 100}, quote_via=urllib.parse.quote)
    st, body = scim("GET", q)
    total = (body or {}).get("totalResults", 0)
    say("GET", q, st, "totalResults=%s" % json.dumps(total))
    if isinstance(total, str):
        print("  경고: totalResults가 문자열 → Okta는 정수만 받음(가져오기 실패 원인)")
        total = int(total)
    return (body["Resources"][0] if total else None), st


def okta_user_body(login, active=True):
    first, last, dept = LAB_PEOPLE.get(login, (login.title(), "Test", "Engineering"))
    return {"schemas": [USER_SCHEMA], "userName": "%s@example.com" % login,
            "name": {"givenName": first, "familyName": last},
            "emails": [{"primary": True, "value": "%s@example.com" % login, "type": "work"}],
            "displayName": "%s %s" % (first, last), "locale": "ko-KR", "externalId": "00u-%s" % login,
            "groups": [], "password": "placeholder-%s" % uuid.uuid4().hex[:6], "active": active}


def cmd_assign(a):
    for login in a.users:
        u, _ = find_user(login)
        if u is None:
            st, body = scim("POST", "/Users", okta_user_body(login))
            say("POST", "/Users", st, "id 발급 (앱 쪽 ID)" if st == 201 else (body or {}).get("detail", ""))
        elif not u.get("active", True):
            body = {"schemas": [PATCH_SCHEMA], "Operations": [{"op": "replace", "value": {"active": True}}]}
            st, _ = scim("PATCH", "/Users/" + u["id"], body)
            say("PATCH", "/Users/<id>", st, "active:true (있던 비활성 사용자 재활성화)")
        else:
            print("  이미 있음 → 새로 만들지 않고 연결만")
    return 0


def cmd_update(a):
    u, _ = find_user(a.user)
    if not u:
        print("FAIL: 앱에 없음")
        return 1
    st, cur = scim("GET", "/Users/" + u["id"])
    say("GET", "/Users/<id>", st)
    cur["name"]["familyName"] = a.family_name
    cur["displayName"] = "%s %s" % (cur["name"]["givenName"], a.family_name)
    st, _ = scim("PUT", "/Users/" + u["id"], cur)
    say("PUT", "/Users/<id>", st, "프로필 전체를 다시 보냄 (familyName=%s)" % a.family_name)
    return 0


def cmd_unassign(a):
    for login in a.users:
        u, _ = find_user(login)
        if not u:
            continue
        st, _ = scim("GET", "/Users/" + u["id"])
        say("GET", "/Users/<id>", st)
        body = {"schemas": [PATCH_SCHEMA], "Operations": [{"op": "replace", "value": {"active": False}}]}
        st, _ = scim("PATCH", "/Users/" + u["id"], body)
        say("PATCH", "/Users/<id>", st, "active:false (삭제가 아니라 비활성화)")
    return 0


def cmd_push_group(a):
    q = "/Groups?" + urllib.parse.urlencode({"filter": 'displayName eq "%s"' % a.group, "startIndex": 1, "count": 100}, quote_via=urllib.parse.quote)
    st, body = scim("GET", q)
    say("GET", q, st, "totalResults=%s" % (body or {}).get("totalResults"))
    if body and body.get("totalResults"):
        gid = body["Resources"][0]["id"]
    else:
        st, g = scim("POST", "/Groups", {"schemas": [GROUP_SCHEMA], "displayName": a.group, "members": []})
        say("POST", "/Groups", st, "members 빈 목록으로 생성")
        gid = g["id"]
    members = []
    for login in a.members:
        u, _ = find_user(login)
        if u:
            members.append({"value": u["id"], "display": u["userName"]})
    op = "replace" if a.full else "add"
    body = {"schemas": [PATCH_SCHEMA], "Operations": [{"op": op, "path": "members", "value": members}]}
    st, _ = scim("PATCH", "/Groups/" + gid, body)
    say("PATCH", "/Groups/<id>", st, "%s members %d명" % (op, len(members)))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, port in (("scim", 18081), ("api", 18082), ("hook", 18083)):
        s = sub.add_parser(name)
        s.add_argument("--port", type=int, default=port)
        s.add_argument("--log", default=os.path.join(os.environ.get("OKTA_LAB_RUN", "/tmp/efl-okta"), name + ".log"))
        if name == "api":
            s.add_argument("--jwks-cache", default=os.path.join(os.environ.get("OKTA_LAB_RUN", "/tmp/efl-okta"), "api-jwks.json"))
            s.add_argument("--no-refetch", action="store_true")
            s.add_argument("--leeway", type=int, default=0)
    s = sub.add_parser("okta-assign")
    s.add_argument("users", nargs="+")
    s = sub.add_parser("okta-update")
    s.add_argument("user")
    s.add_argument("--family-name", required=True)
    s = sub.add_parser("okta-unassign")
    s.add_argument("users", nargs="+")
    s = sub.add_parser("okta-push-group")
    s.add_argument("group")
    s.add_argument("members", nargs="*")
    s.add_argument("--full", action="store_true", help="전체 동기화(replace)")
    a = p.parse_args(argv)
    if a.cmd in ("scim", "api", "hook"):
        os.makedirs(os.path.dirname(a.log), exist_ok=True)
        if a.cmd == "api":
            Api.jwks_cache, Api.refetch, Api.leeway = a.jwks_cache, not a.no_refetch, a.leeway
        serve({"scim": Scim, "api": Api, "hook": Hook}[a.cmd], a.port, a.log)
        return 0
    return {"okta-assign": cmd_assign, "okta-update": cmd_update, "okta-unassign": cmd_unassign,
            "okta-push-group": cmd_push_group}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
