"""공식 Python SDK(2.3.0) Client가 프로토콜 위에서 대신 해 주는 일을 하나씩 보여 주는 실습.

  python sdk_demo.py discover        # auto 모드: server/discover 탐색 후 2026-07-28 사용
  python sdk_demo.py legacy          # legacy 모드: initialize 핸드셰이크(2025-11-25)
  python sdk_demo.py cache           # ttlMs 힌트를 따른 클라이언트 캐시(서버 읽기 횟수로 확인)
  python sdk_demo.py mrtr accept     # input_required → 콜백 → 자동 재시도 (accept|decline|cancel)
  python sdk_demo.py timeout         # 요청 타임아웃 뒤 서버 쪽 작업이 어떻게 됐는지 원장으로 확인
  python sdk_demo.py errors          # 오류가 나타나는 세 층: 예외(MCPError) / isError 결과 / 정상
  python sdk_demo.py noisy           # stdout을 오염시키는 서버에 SDK Client가 붙으면

모든 서버는 같은 폴더의 course_server.py를 stdio 자식 프로세스로 띄웁니다. 외부 네트워크·모델 호출 없음.
"""

import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def params(*extra: str):
    from mcp import StdioServerParameters
    env = {"OTEL_SDK_DISABLED": "true", "PYTHONDONTWRITEBYTECODE": "1"}
    return StdioServerParameters(command=sys.executable, args=["-B", str(HERE / "course_server.py"), "--stdio", *extra],
                                 env=env)


def out(label: str, value) -> None:
    if not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    print(f"{label}: {value}")


async def events(client) -> list[str]:
    r = await client.read_resource("inventory://lab/ledger", cache_mode="bypass") if _has_cache_mode() else \
        await client.read_resource("inventory://lab/ledger")
    return json.loads(r.contents[0].text)["events"]


def _has_cache_mode() -> bool:
    import inspect
    from mcp import Client
    return "cache_mode" in inspect.signature(Client.read_resource).parameters


async def demo_discover() -> None:
    from mcp import Client
    async with Client(params()) as c:
        out("mode", "auto")
        out("protocol_version", c.protocol_version)
        out("server_info", c.server_info.name)
        tools = await c.list_tools()
        out("tools", [t.name for t in tools.tools])


async def demo_legacy() -> None:
    from mcp import Client
    async with Client(params(), mode="legacy") as c:
        out("mode", "legacy")
        out("protocol_version", c.protocol_version)
        r = await c.call_tool("lookup_inventory", {"sku": "widget-a"})
        out("call", r.structured_content)


async def demo_cache() -> None:
    from mcp import Client
    for label, cache in (("캐시 켬(기본)", "default"), ("캐시 끔(cache=None)", None)):
        kw = {} if cache == "default" else {"cache": None}
        async with Client(params(), **kw) as c:
            for i in range(3):
                r = await c.read_resource("inventory://lab/catalog")
            ev = await events(c)
            out(label, f"read_resource 3번 → 서버가 실제로 읽은 횟수 {ev.count('catalog read')}번 "
                       f"(ttlMs={r.ttl_ms}, cacheScope={r.cache_scope})")


async def demo_mrtr(action: str) -> None:
    from mcp import Client
    from mcp.types import ElicitResult
    rounds = []

    async def on_elicit(ctx, p):
        rounds.append(p.message)
        out("콜백 호출", f"message={p.message!r} → {action}")
        if action == "accept":
            return ElicitResult(action="accept", content={"method": "standard"})
        return ElicitResult(action=action)

    async with Client(params(), elicitation_callback=on_elicit) as c:
        r = await c.call_tool("reserve_item", {"sku": "widget-a", "quantity": 1, "idempotency_key": "mrtr-1"})
        rid = r.structured_content["reservation_id"]
        r = await c.call_tool("confirm_shipping", {"reservation_id": rid})
        out("최종 결과", json.loads(r.content[0].text))
        out("콜백 횟수", len(rounds))
        out("원장 events", await events(c))


async def demo_timeout() -> None:
    from mcp import Client
    from mcp.shared.exceptions import MCPError
    async with Client(params()) as c:
        t = time.monotonic()
        try:
            await c.call_tool("slow_report", {"seconds": 3}, read_timeout_seconds=1)
            out("결과", "완료")
        except MCPError as e:
            out("타임아웃", f"{type(e).__name__} code={e.error.code} ({time.monotonic() - t:.0f}초 만에)")
        await asyncio.sleep(3)
        out("3초 뒤 원장 events", await events(c))
        r = await c.call_tool("slow_report", {"seconds": 1})
        out("같은 연결로 다음 호출", r.structured_content)


async def demo_errors() -> None:
    from mcp import Client
    from mcp.shared.exceptions import MCPError
    async with Client(params()) as c:
        cases = [
            ("정상", "tools/call", ("lookup_inventory", {"sku": "widget-a"})),
            ("enum 밖 값", "tools/call", ("lookup_inventory", {"sku": "widget-z"})),
            ("없는 도구", "tools/call", ("no_such_tool", {})),
            ("업무 규칙 위반(재고 부족)", "tools/call", ("reserve_item", {"sku": "widget-b", "quantity": 1,
                                                                        "idempotency_key": "err-1"})),
            ("없는 리소스", "resources/read", ("inventory://lab/missing",)),
        ]
        for label, method, args in cases:
            try:
                if method == "tools/call":
                    r = await c.call_tool(*args)
                    layer = "isError=true 결과" if r.is_error else "정상 결과"
                    text = (r.content[0].text.splitlines()[0][:70] if r.is_error
                            else json.dumps(r.structured_content, ensure_ascii=False))
                else:
                    await c.read_resource(*args)
                    layer, text = "정상 결과", ""
            except MCPError as e:
                layer, text = f"MCPError 예외 code={e.error.code}", e.error.message[:70]
            out(label, f"{layer} | {text}")


async def demo_noisy() -> None:
    import logging
    from mcp import Client
    seen: list[logging.LogRecord] = []

    class Keep(logging.Handler):
        def emit(self, record):
            seen.append(record)

    logging.basicConfig(handlers=[Keep()], level=logging.WARNING, force=True)
    try:
        async with Client(params("--noisy"), read_timeout_seconds=5) as c:
            r = await c.call_tool("lookup_inventory", {"sku": "widget-a"})
            out("결과", r.structured_content)
    except Exception as e:  # noqa: BLE001 - 학습용으로 어떤 예외가 나는지 보여 줌
        out("실패", f"{type(e).__name__}: {str(e).splitlines()[0][:100] if str(e) else ''}")
    for rec in seen:
        detail = str(rec.exc_info[1]).splitlines()[1].strip()[:60] if rec.exc_info else ""
        out(f"SDK 로그({rec.levelname})", f"{rec.getMessage()[:60]} | {detail}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("demo", choices=["discover", "legacy", "cache", "mrtr", "timeout", "errors", "noisy"])
    ap.add_argument("arg", nargs="?", default="accept", choices=["accept", "decline", "cancel"])
    a = ap.parse_args(argv)
    os.environ["OTEL_SDK_DISABLED"] = "true"
    fn = {"discover": demo_discover, "legacy": demo_legacy, "cache": demo_cache, "timeout": demo_timeout,
          "errors": demo_errors, "noisy": demo_noisy}.get(a.demo)
    asyncio.run(fn() if fn else demo_mrtr(a.arg))
    return 0


if __name__ == "__main__":
    sys.exit(main())
