"""Join two interleaved deliveries from a synthetic, shared-clock event log."""
import argparse
from collections import defaultdict


def records(slow):
    receive = 4860 if slow == "queue" else 160
    return [
        (0, "E1", "request"), (10, "E2", "request"), (50, "E2", "send"),
        (60, "E1", "send"), (80, "E1", "ack"), (95, "E2", "ack"),
        (120, "E2", "receive"), (receive, "E1", "receive"),
        (300, "E2", "finish"), (5000, "E1", "finish"),
    ]


def spans(rows):
    times = defaultdict(dict)
    for t, event, step in rows:
        if step in times[event]:
            raise ValueError("duplicate step: separate attempts before joining")
        times[event][step] = t
    for event, t in sorted(times.items()):
        if set(t) != {"request", "send", "ack", "receive", "finish"}:
            raise ValueError("incomplete log")
        if not (t["request"] <= t["send"] <= t["receive"] <= t["finish"]
                and t["send"] <= t["ack"]):
            raise ValueError("inconsistent clocks or event order")
        yield (event, t["ack"] - t["request"], t["send"] - t["request"],
               t["receive"] - t["send"], t["finish"] - t["receive"],
               t["finish"] - t["request"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slow", choices=("queue", "worker"))
    parser.add_argument("--raw", action="store_true")
    args = parser.parse_args()
    data = records(args.slow)
    if args.raw:
        for row in sorted(data):
            print(*row)
    else:
        for event, api, send, wait, work, end in spans(data):
            print(f"{event} api_ms={api} to_send_ms={send} queue_ms={wait} work_ms={work} total_ms={end}")
