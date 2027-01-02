"""stdio MCP 서버에 JSON-RPC 메시지를 한 줄씩 보내고 주고받은 내용을 그대로 보여 주는 도구.

SDK 없이 바이트가 어떻게 오가는지 보려는 학습용입니다. 표준 입력으로 스크립트를 받습니다.

  METHOD [JSON]          요청. id는 1부터 자동, params._meta에 2026-07-28 봉투를 자동으로 넣음
  bare METHOD [JSON]     _meta 봉투 없이 요청
  notify METHOD [JSON]   알림(id 없음, 응답을 기다리지 않음)
  nowait METHOD [JSON]   요청을 보내고 기다리지 않음(뒤에서 wait로 받음)
  wait [ID|-] [초]       해당 id의 응답이 올 때까지 기다림(기본: 마지막 nowait, 10초)
  sleep 초               잠깐 쉼
  raw JSON               한 줄을 그대로 보냄(id가 있으면 응답을 기다림)
  bytes 텍스트           텍스트를 줄바꿈 없이 그대로 씀(\\n 사용 가능). 프레이밍 실습용
  # ...                  주석

JSON 안의 {{state}}는 직전 응답의 requestState로, {{last}}는 마지막 nowait 요청의 id로 바뀝니다.

  python mcpwire.py [--raw|--json] [--time] [--with=--noisy] [--caps JSON] [-- 서버 명령...]
기본 서버: 같은 폴더의 course_server.py --stdio (현재 파이썬으로 실행)
"""

import argparse
import json
import os
import select
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROTOCOL = "2026-07-28"
WAIT_SECONDS = 10


def compact(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def shorten(obj):
    """긴 문자열(requestState 등)을 앞부분과 길이만 남깁니다."""
    if isinstance(obj, dict):
        return {k: shorten(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [shorten(v) for v in obj]
    if isinstance(obj, str) and len(obj) > 60:
        return f"{obj[:12]}…({len(obj)}자)"
    return obj


def text_of(items) -> str:
    out = []
    for c in items:
        t = c.get("text", "")
        try:
            t = compact(json.loads(t))
        except ValueError:
            lines = [x.strip() for x in t.splitlines()
                     if x.strip() and not x.strip().startswith("For further information")]
            t = " / ".join(lines)
            if len(t) > 160:
                t = t[:160] + "…"
        out.append(t)
    return " ".join(out)


def brief(resp: dict) -> str:
    """응답 한 줄 요약. 학습에 필요한 칸만 남깁니다."""
    if "method" in resp and "id" not in resp:
        return f"notify {resp['method']} {compact(resp.get('params', {}))}"
    rid = resp.get("id")
    if "error" in resp:
        e = resp["error"]
        data = f" data={compact(e['data'])}" if "data" in e else ""
        return f"#{rid} rpc-error {e.get('code')} {e.get('message')}{data}"
    r = resp.get("result", {})
    kind = r.get("resultType", "complete(필드 없음)")
    if kind == "input_required":
        st = r.get("requestState")
        st_txt = f" requestState={st[:12]}…({len(st)}자)" if st else ""
        return f"#{rid} input_required inputRequests={compact(r.get('inputRequests'))}{st_txt}"
    cache = f" ttlMs={r['ttlMs']} cacheScope={r['cacheScope']}" if "ttlMs" in r else ""
    if "isError" in r:
        if r["isError"]:
            return f"#{rid} tool-error {text_of(r.get('content', []))}"
        if "structuredContent" in r:
            return f"#{rid} ok {compact(r['structuredContent'])}"
        return f"#{rid} ok {text_of(r.get('content', []))}"
    if "tools" in r:
        return f"#{rid} ok tools={[t['name'] for t in r['tools']]}{cache}"
    if "contents" in r:
        return f"#{rid} ok {text_of(r['contents'])}{cache}"
    if "messages" in r:
        return f"#{rid} ok messages={len(r['messages'])} role={r['messages'][0]['role']}{cache}"
    if "supportedVersions" in r:
        return (f"#{rid} ok supportedVersions={r['supportedVersions']} "
                f"capabilities={sorted(r.get('capabilities', {}))}{cache}")
    if "protocolVersion" in r:
        return f"#{rid} ok protocolVersion={r['protocolVersion']} (handshake)"
    r = {k: v for k, v in r.items() if k != "_meta"}
    return f"#{rid} ok {compact(r)}"


class Wire:
    def __init__(self, cmd, raw: bool, caps: dict, as_json: bool = False, timing: bool = False):
        env = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "LC_ALL", "TMPDIR", "HOME")}
        env.update(PYTHONUNBUFFERED="1", PYTHONDONTWRITEBYTECODE="1", OTEL_SDK_DISABLED="true")
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  env=env, bufsize=0)
        self.raw, self.caps, self.as_json, self.timing = raw, caps, as_json, timing
        self.sent_at: dict = {}
        self.next_id, self.last_nowait, self.state = 1, None, None
        self.buf = b""
        self.pending: dict = {}

    def write(self, data: bytes) -> None:
        try:
            self.p.stdin.write(data)
            self.p.stdin.flush()
        except BrokenPipeError:
            print("-> (쓰기 실패: 서버가 이미 종료됨)")

    def send(self, msg: dict) -> None:
        line = compact(msg)
        if "id" in msg:
            self.sent_at[msg["id"]] = time.monotonic()
        if self.as_json:
            pass
        elif self.raw:
            print("->", line)
        elif "id" in msg:
            params = shorten({k: v for k, v in msg.get("params", {}).items() if k != "_meta"})
            print(f"-> #{msg['id']} {msg['method']} {compact(params) if params else ''}".rstrip())
        else:
            print(f"-> notify {msg['method']} {compact(msg.get('params', {}))}")
        self.write(line.encode() + b"\n")

    def read_line(self, timeout: float):
        end = time.time() + timeout
        while b"\n" not in self.buf:
            left = end - time.time()
            if left <= 0:
                return None
            r, _, _ = select.select([self.p.stdout], [], [], left)
            if not r:
                continue
            chunk = os.read(self.p.stdout.fileno(), 65536)
            if not chunk:
                return b""
            self.buf += chunk
        line, self.buf = self.buf.split(b"\n", 1)
        return line + b"\n"

    def wait(self, rid, seconds: float = WAIT_SECONDS) -> None:
        if rid in self.pending:
            self.show(self.pending.pop(rid))
            return
        end = time.time() + seconds
        while True:
            line = self.read_line(max(0.0, end - time.time()))
            if line is None:
                print(f"<- (#{rid} {seconds:g}초 동안 응답 없음)")
                return
            if line == b"":
                self.p.wait(5)
                print(f"<- EOF (서버 종료, exit {self.p.returncode})")
                return
            text = line.decode("utf-8", "replace").rstrip("\n")
            try:
                resp = json.loads(text)
            except ValueError:
                print(f"<- (JSON 아님) {text}")
                continue
            if resp.get("id") is not None and resp.get("id") != rid and "method" not in resp:
                self.pending[resp["id"]] = resp
                continue
            self.show(resp)
            if resp.get("id") == rid and "method" not in resp:
                return

    def show(self, resp: dict) -> None:
        st = resp.get("result", {}).get("requestState") if isinstance(resp.get("result"), dict) else None
        if st:
            self.state = st
        if self.as_json:
            print(compact(resp))
            return
        took = ""
        if self.timing and resp.get("id") in self.sent_at and "method" not in resp:
            took = f" ({(time.monotonic() - self.sent_at.pop(resp['id'])) * 1000:.0f}ms)"
        print("<-", (compact(resp) if self.raw else brief(resp)) + took)

    def request(self, method: str, params: dict, envelope: bool = True, wait: bool = True) -> None:
        params = dict(params)
        if envelope:
            meta = dict(params.get("_meta", {}))
            meta.setdefault("io.modelcontextprotocol/protocolVersion", PROTOCOL)
            meta.setdefault("io.modelcontextprotocol/clientCapabilities", self.caps)
            params["_meta"] = meta
        msg = {"jsonrpc": "2.0", "id": self.next_id, "method": method, "params": params}
        self.next_id += 1
        self.send(msg)
        if wait:
            self.wait(msg["id"])
        else:
            self.last_nowait = msg["id"]

    def close(self) -> None:
        try:
            self.p.stdin.close()
        except BrokenPipeError:
            pass
        try:
            self.p.wait(10)
        except subprocess.TimeoutExpired:
            self.p.kill()
            self.p.wait()
        err = self.p.stderr.read().decode("utf-8", "replace").strip()
        if self.as_json:
            return
        print(f"exit {self.p.returncode}" + (f" (stderr {len(err.splitlines())}줄)" if err else ""))


def parse_json(text: str, wire: Wire):
    text = text.strip()
    if not text:
        return {}
    if "{{state}}" in text:
        text = text.replace("{{state}}", wire.state or "")
    if "{{last}}" in text:
        text = text.replace("{{last}}", json.dumps(wire.last_nowait))
    return json.loads(text)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", action="store_true", help="주고받은 JSON 줄을 그대로 출력")
    ap.add_argument("--json", action="store_true", help="응답 JSON만 한 줄씩 출력(jq로 넘길 때)")
    ap.add_argument("--time", action="store_true", help="요청마다 왕복 시간(ms) 표시")
    ap.add_argument("--caps", default='{"elicitation":{"form":{}}}', help="clientCapabilities JSON")
    ap.add_argument("--with", dest="extra", action="append", default=[], metavar="FLAG",
                    help="기본 서버에 붙일 옵션(예: --with=--noisy, --with=--public-cache)")
    ap.add_argument("server", nargs=argparse.REMAINDER, help="-- 뒤에 서버 명령")
    a = ap.parse_args(argv)
    cmd = [c for c in a.server if c != "--"] or [sys.executable, "-B", str(HERE / "course_server.py"), "--stdio",
                                                 *a.extra]
    wire = Wire(cmd, a.raw, json.loads(a.caps), a.json, a.time)
    for line in sys.stdin:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        word, _, rest = line.partition(" ")
        if word == "sleep":
            time.sleep(float(rest))
        elif word == "wait":
            args = rest.split()
            rid = int(args[0]) if args and args[0] != "-" else wire.last_nowait
            wire.wait(rid, float(args[1]) if len(args) > 1 else WAIT_SECONDS)
        elif word == "raw":
            msg = parse_json(rest, wire)
            wire.send(msg)
            if "id" in msg:
                wire.wait(msg["id"])
        elif word == "bytes":
            data = rest.encode().decode("unicode_escape").encode("latin-1") if "\\" in rest else rest.encode()
            if not wire.as_json:
                print(f"-> bytes {rest}")
            wire.write(data)
        elif word == "notify":
            method, _, params = rest.partition(" ")
            wire.send({"jsonrpc": "2.0", "method": method, "params": parse_json(params, wire)})
        elif word in ("nowait", "bare"):
            method, _, params = rest.partition(" ")
            wire.request(method, parse_json(params, wire), envelope=word != "bare", wait=word != "nowait")
        else:
            wire.request(word, parse_json(rest, wire))
    wire.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
