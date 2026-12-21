"""Amplitude LAB 도구 — 기록된 SDK 요청 읽기, 트래킹 플랜 검사, 독립 정답(oracle) 계산.

표준 라이브러리만 씁니다. 네트워크를 쓰지 않습니다.

  python3 amp.py reqs                       # 기록 서버가 받은 요청 한 줄씩
  python3 amp.py events [--fields a,b]      # 요청 안의 이벤트 표
  python3 amp.py steps                      # 하네스가 남긴 SDK 단계·콜백 결과
  python3 amp.py ledger                     # 앱 호출 → SDK → 전송 → 수락 단계별 건수(품질 원장)
  python3 amp.py validate PLAN [--input F]  # 트래킹 플랜 위반 찾기
  python3 amp.py oracle [--input F] [--all-requests] [--dedup] [--naive] [--funnel "A>B>C"] [--window 초]
                        [--order this|any] [--retention 시작,복귀] [--tz +09:00]

--input을 주지 않으면 기록 서버의 requests.jsonl(상태 200 요청만, --all-requests면 전부)을 읽습니다.
파일은 JSONL(한 줄에 이벤트 하나), http_lab.py --plan 출력(JSON의 events 배열) 둘 다 됩니다.
이벤트의 time은 epoch 밀리초, 또는 "at": "2026-11-02T00:01:00Z" 문자열을 씁니다.

사용자 식별 규칙(기본): Amplitude 문서의 Amplitude ID 배정 규칙을 단순화했습니다.
  user_id가 있으면 user_id 기준, 없으면 그 device에서 마지막으로 본 user_id(로그인 전 익명
  이벤트는 처음 로그인한 user_id에 병합). 한 번도 로그인하지 않은 device는 device 자체가 사용자.
  --naive는 병합 없이 user_id 또는 device_id를 그대로 사용자로 셉니다.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
from collections import OrderedDict, defaultdict
from datetime import datetime, timedelta, timezone

WORK = pathlib.Path(os.environ.get("AMP_WORK", "/tmp/efl-amplitude"))


def die(msg: str) -> None:
    print(f"FAIL: {msg}", file=sys.stderr)
    raise SystemExit(1)


def load_requests() -> list[dict]:
    path = WORK / "requests.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def to_ms(event: dict) -> int:
    if isinstance(event.get("time"), int):
        return event["time"]
    if isinstance(event.get("at"), str):
        return int(datetime.fromisoformat(event["at"].replace("Z", "+00:00")).timestamp() * 1000)
    die(f"time 또는 at 필드가 없는 이벤트: {event}")
    return 0


def load_events(path: str | None, all_requests: bool = False) -> list[dict]:
    if path is None:
        rows = [e for r in load_requests() if all_requests or r["status"] == 200 for e in r["events"]]
    else:
        text = pathlib.Path(path).read_text(encoding="utf-8").strip()
        if text.startswith("{") and "\n{" not in text:
            data = json.loads(text)
            rows = data["events"] if isinstance(data, dict) else data
        else:
            rows = [json.loads(line) for line in text.splitlines() if line.strip() and not line.startswith("#")]
    for row in rows:
        row["_t"] = to_ms(row)
    return sorted(rows, key=lambda r: r["_t"])


def short(value, n: int = 8) -> str:
    if value is None:
        return "-"
    text = str(value)
    return text if len(text) <= n else text[:n]


def label_sessions(rows: list[dict]) -> dict:
    names: dict = OrderedDict()
    for row in rows:
        sid = row.get("session_id")
        if sid not in (None, -1) and sid not in names:
            names[sid] = f"s{len(names) + 1}"
    return names


# ---------- reqs / events / steps ----------

def cmd_reqs(_args) -> None:
    reqs = load_requests()
    if not reqs:
        print("요청 0개")
        return
    for r in reqs:
        types = ", ".join(e.get("event_type", "?") for e in r["events"])
        path = "" if r.get("path", "/2/httpapi") == "/2/httpapi" else f" path={r['path']}"
        print(f"#{r['seq']} status={r['status']}{path} events={len(r['events'])} : {types}")
    print(f"요청 {len(reqs)}개, 이벤트 {sum(len(r['events']) for r in reqs)}개"
          f"(상태 200 요청의 이벤트 {sum(len(r['events']) for r in reqs if r['status'] == 200)}개)")


def cmd_events(args) -> None:
    reqs = load_requests()
    rows = [dict(e, _seq=r["seq"], _status=r["status"]) for r in reqs for e in r["events"]]
    sessions = label_sessions(rows)
    inserts: dict = OrderedDict()
    for row in rows:
        inserts.setdefault(row.get("insert_id"), f"i{len(inserts) + 1}")
    fields = args.fields.split(",") if args.fields else ["event_type", "user_id", "device_id", "session", "insert"]
    print(" | ".join(["req", "status"] + fields))
    for row in rows:
        cells = [f"#{row['_seq']}", str(row["_status"])]
        for f in fields:
            if f == "session":
                cells.append(sessions.get(row.get("session_id"), "-"))
            elif f == "insert":
                cells.append(inserts.get(row.get("insert_id"), "-"))
            elif f == "props":
                cells.append(json.dumps(row.get("event_properties", {}), ensure_ascii=False, sort_keys=True))
            elif f == "user_props":
                cells.append(json.dumps(row.get("user_properties", {}), ensure_ascii=False, sort_keys=True))
            else:
                v = row.get(f)
                cells.append("-" if v is None else str(v))
        print(" | ".join(cells))


def cmd_steps(_args) -> None:
    path = WORK / "result.json"
    if not path.exists():
        die("result.json 없음 — amp_sdk를 먼저 실행하세요")
    steps = json.loads(path.read_text(encoding="utf-8"))
    sessions = label_sessions(steps)
    for s in steps:
        msg = (s.get("message") or "").split("\n")[0].rstrip(" {:")
        code = f" -> {s['code']} {msg}" if s.get("code") is not None else ""
        print(f"{s['n']:>2}. {s['step']:<28} user={short(s['user_id'], 12)} device={short(s['device_id'], 12)}"
              f" session={sessions.get(s['session_id'], '-')}{code}")


def cmd_ledger(_args) -> None:
    path = WORK / "result.json"
    if not path.exists():
        die("result.json 없음 — amp_sdk를 먼저 실행하세요")
    steps = [s for s in json.loads(path.read_text(encoding="utf-8"))
             if s["step"].startswith(("track:", "replay"))]
    reqs = load_requests()
    codes: dict = defaultdict(int)
    for s in steps:
        codes["미확정" if s.get("code") is None else s["code"]] += 1
    attempted = {e.get("insert_id") for r in reqs for e in r["events"]}
    accepted = {e.get("insert_id") for r in reqs if r["status"] == 200 for e in r["events"]}
    rows = [
        ("1. 앱이 부른 track", len(steps)),
        ("2. SDK가 건너뜀(code 0, opt-out)", codes.get(0, 0)),
        ("3. 전송한 이벤트(고유 insert_id)", len(attempted)),
        ("   HTTP 요청 수(재시도 포함)", len(reqs)),
        ("4. 수락된 이벤트(상태 200 요청)", len(accepted)),
        ("5. 거부·버림(code 400·500)", codes.get(400, 0) + codes.get(500, 0)),
        ("6. 결과 미확정(아직 큐)", codes.get("미확정", 0)),
    ]
    for name, value in rows:
        print(f"{name}: {value}")


# ---------- validate ----------

TYPES = {"string": str, "number": (int, float), "integer": int, "boolean": bool}


def cmd_validate(args) -> None:
    plan = json.loads(pathlib.Path(args.plan).read_text(encoding="utf-8"))
    rows = load_events(args.input)
    problems = 0
    for i, row in enumerate(rows, 1):
        name = row.get("event_type")
        spec = plan["events"].get(name)
        if spec is None:
            if not plan.get("allow_unplanned", False):
                print(f"{i}. {name}: 플랜에 없는 이벤트")
                problems += 1
            continue
        props = row.get("event_properties", {}) or {}
        for key, typ in spec.get("required", {}).items():
            if key not in props:
                print(f"{i}. {name}: 필수 속성 {key} 없음")
                problems += 1
            elif not isinstance(props[key], TYPES[typ]) or (typ in ("number", "integer") and isinstance(props[key], bool)):
                print(f"{i}. {name}: {key} 타입 {type(props[key]).__name__} (플랜 {typ})")
                problems += 1
        allowed = set(spec.get("required", {})) | set(spec.get("optional", {}))
        for key in props:
            if key not in allowed and not plan.get("allow_unplanned_properties", False):
                print(f"{i}. {name}: 플랜에 없는 속성 {key}")
                problems += 1
    print(f"검사 이벤트 {len(rows)}개, 위반 {problems}개")
    if args.strict and problems:
        raise SystemExit(1)


# ---------- oracle ----------

def resolve_users(rows: list[dict], naive: bool) -> list[str]:
    if naive:
        return [row.get("user_id") or f"device:{row.get('device_id')}" for row in rows]
    last_user: dict = {}
    anon_rows: dict = defaultdict(list)
    out: list = [None] * len(rows)
    for i, row in enumerate(rows):
        uid, dev = row.get("user_id"), row.get("device_id")
        if uid:
            out[i] = uid
            if dev and dev not in last_user:
                for j in anon_rows.pop(dev, []):  # 로그인 전 익명 이벤트 병합
                    out[j] = uid
            if dev:
                last_user[dev] = uid
        elif dev in last_user:
            out[i] = last_user[dev]  # 로그아웃 뒤에도 마지막 사용자에게 귀속
        else:
            out[i] = f"device:{dev}"
            anon_rows[dev].append(i)
    return out


def funnel(rows, users, steps, window_ms, order):
    by_user: dict = defaultdict(list)
    for row, user in zip(rows, users):
        if row.get("event_type") in steps:
            by_user[user].append((row["_t"], row["event_type"]))
    depth: dict = {}
    for user, evs in by_user.items():
        best = 0
        for t0, name in evs:
            if order == "this":
                if name != steps[0]:
                    continue
                k, t = 1, t0
                for step in steps[1:]:
                    nxt = [tt for tt, nn in evs if nn == step and t <= tt <= t0 + window_ms]
                    if not nxt:
                        break
                    t, k = min(nxt), k + 1
            else:
                seen = {nn for tt, nn in evs if t0 <= tt <= t0 + window_ms}
                k = 0
                for step in steps:
                    if step not in seen:
                        break
                    k += 1
            best = max(best, k)
        depth[user] = best
    return [sorted(u for u, d in depth.items() if d >= i + 1) for i in range(len(steps))]


def cmd_oracle(args) -> None:
    rows = [r for r in load_events(args.input, args.all_requests)
            if r.get("event_type") not in ("$identify", "$groupidentify")]
    removed = 0
    if args.dedup:
        seen, kept = set(), []
        for row in rows:
            key = (row.get("insert_id"), row.get("device_id"))
            if row.get("insert_id") and key in seen:
                removed += 1
                continue
            seen.add(key)
            kept.append(row)
        rows = kept
    users = resolve_users(rows, args.naive)
    print(f"이벤트 {len(rows)}개" + (f" (insert_id 중복 {removed}개 제거)" if args.dedup else ""))
    print(f"사용자 {len(set(users))}명: {', '.join(sorted(set(users)))}")
    totals: dict = OrderedDict()
    uniq: dict = defaultdict(set)
    for row, user in zip(rows, users):
        name = row.get("event_type")
        totals[name] = totals.get(name, 0) + 1
        uniq[name].add(user)
    print("총수(totals): " + ", ".join(f"{k}={v}" for k, v in totals.items()))
    print("고유 사용자(uniques): " + ", ".join(f"{k}={len(uniq[k])}" for k in totals))
    if args.funnel:
        steps = [s.strip() for s in args.funnel.split(">")]
        stages = funnel(rows, users, steps, args.window * 1000, args.order)
        counts = " -> ".join(str(len(s)) for s in stages)
        first = len(stages[0]) or 1
        print(f"퍼널({args.order} order, 전환 창 {args.window}초): {counts}, 전체 전환 {len(stages[-1])}/{len(stages[0])}"
              f" = {100 * len(stages[-1]) / first:.1f}%")
        for step, members in zip(steps, stages):
            print(f"  {step}: {members}")
    if args.retention:
        start, ret = [s.strip() for s in args.retention.split(",")]
        sign = 1 if args.tz[0] == "+" else -1
        hh, mm = args.tz[1:].split(":")
        tz = timezone(sign * timedelta(hours=int(hh), minutes=int(mm)))
        day = lambda row: datetime.fromtimestamp(row["_t"] / 1000, tz).date()
        starts = [(day(r), u) for r, u in zip(rows, users) if r.get("event_type") == start]
        if not starts:
            die(f"시작 이벤트 {start} 없음")
        day0 = min(d for d, _ in starts)
        cohort = sorted({u for d, u in starts if d == day0})
        returns = defaultdict(set)
        for r, u in zip(rows, users):
            if r.get("event_type") == ret and u in cohort:
                returns[(day(r) - day0).days].add(u)
        last = max(returns) if returns else 0
        print(f"리텐션(시작 {start}, 복귀 {ret}, 기준일 {day0}, 시간대 UTC{args.tz}): 코호트 {cohort}")
        for d in range(1, (args.days or last) + 1):
            on = sorted(returns.get(d, set()))
            after = sorted(set().union(*[returns.get(x, set()) for x in range(d, last + 1)]) if last >= d else set())
            print(f"  Day {d}: Return On {len(on)}/{len(cohort)} {on} | Return On or After {len(after)}/{len(cohort)} {after}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("reqs").set_defaults(fn=cmd_reqs)
    p = sub.add_parser("events")
    p.add_argument("--fields")
    p.set_defaults(fn=cmd_events)
    sub.add_parser("steps").set_defaults(fn=cmd_steps)
    sub.add_parser("ledger").set_defaults(fn=cmd_ledger)
    p = sub.add_parser("validate")
    p.add_argument("plan")
    p.add_argument("--input")
    p.add_argument("--strict", action="store_true")
    p.set_defaults(fn=cmd_validate)
    p = sub.add_parser("oracle")
    p.add_argument("--input")
    p.add_argument("--dedup", action="store_true")
    p.add_argument("--all-requests", action="store_true", help="상태 200이 아닌 요청의 이벤트도 포함(재시도·응답 유실 가정)")
    p.add_argument("--naive", action="store_true")
    p.add_argument("--funnel")
    p.add_argument("--window", type=int, default=86400)
    p.add_argument("--order", choices=("this", "any"), default="this")
    p.add_argument("--retention")
    p.add_argument("--days", type=int, default=0)
    p.add_argument("--tz", default="+00:00")
    p.set_defaults(fn=cmd_oracle)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
