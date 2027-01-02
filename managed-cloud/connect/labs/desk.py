"""서점 상담의 네 가지 판단을 연습한다. AWS나 네트워크를 사용하지 않는다."""

import argparse
from datetime import datetime


def incoming(key, *, opened=True, full=False):
    queue = {"1": "returns", "2": "shipping"}.get(key)
    if not queue:
        return "ask-again"
    if not opened:
        return f"{queue} / closed"
    if full:
        return f"{queue} / at-capacity"
    return f"{queue} / queued"


def route(channel, *, allowed=("VOICE", "CHAT"), available=True, free=1):
    """반품 대기열 하나와 상담원 한 명. 자동 배정의 일부 조건만 살핀다."""
    if channel not in allowed:
        return "wait-channel"
    if not available:
        return "wait-status"
    if free <= 0:
        return "wait-capacity"
    return "offer"


def lookup(order_id, *, authorized, timeout=False):
    """권한 확인 결과와 조회 지연을 고정한 읽기 전용 예제."""
    if not authorized:
        return "verify"
    if timeout:
        return "handoff"
    policy = {"B-102": ("P2-v2", 3)}.get(order_id)
    if policy is None:
        return "handoff"
    code, days = policy
    return f"{code} / {days} days"


def seconds(start, stop):
    span = datetime.fromisoformat(stop) - datetime.fromisoformat(start)
    if span.total_seconds() < 0:
        raise ValueError("시각 순서를 확인하세요.")
    return int(span.total_seconds())


def timing(record):
    """이관 없는 단일 문의의 시각을 비교한다. 없는 구간은 0과 구별한다."""
    queue = record.get("Queue") or {}
    joined = queue.get("EnqueueTimestamp")
    left = queue.get("DequeueTimestamp")
    connected = (record.get("Agent") or {}).get("ConnectedToAgentTimestamp")
    start = record["InitiationTimestamp"]
    return (
        seconds(start, joined) if joined else None,
        seconds(joined, left) if joined and left else None,
        seconds(start, connected) if connected else None,
    )


def example(lesson):
    if lesson == "01":
        for key, options in [("1", {}), ("2", {}), ("1", {"opened": False}),
                             ("1", {"full": True}), ("9", {})]:
            print(key, incoming(key, **options))
    elif lesson == "02":
        for channel in ("VOICE", "CHAT"):
            print("voice-only", channel, route(channel, allowed=("VOICE",)))
        print("away CHAT", route("CHAT", available=False))
        print("busy CHAT", route("CHAT", free=0))
        print("ready CHAT", route("CHAT"))
    elif lesson == "03":
        print("verified", lookup("B-102", authorized=True))
        print("unverified", lookup("B-102", authorized=False))
        print("timeout", lookup("B-102", authorized=True, timeout=True))
        print("unknown", lookup("B-999", authorized=True))
    elif lesson == "04":
        start = "2026-12-01T10:00:00+00:00"
        joined = "2026-12-01T10:00:30+00:00"
        for name, end, answered in [("A", "10:00:50", True), ("B", "10:00:42", False)]:
            left = f"2026-12-01T{end}+00:00"
            record = {
                "InitiationTimestamp": start,
                "Queue": {"EnqueueTimestamp": joined, "DequeueTimestamp": left},
            }
            if answered:
                record["Agent"] = {"ConnectedToAgentTimestamp": left}
            else:
                record["DisconnectTimestamp"] = left
            before, wait, total = timing(record)
            print(f"{name} before={before}s queue={wait}s to_agent={str(total)+'s' if total is not None else '-'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lesson", choices=("01", "02", "03", "04"))
    example(parser.parse_args().lesson)
