"""Compare simple FIFO and round-robin scheduling. This is not the SQS algorithm."""
import argparse
from collections import deque
from math import ceil


def compare(a_count, rotate):
    # All requests arrive together. A enters first, followed by 100 B orders.
    groups = {"A": deque(range(a_count)), "B": deque(range(100))}
    active = deque(k for k, orders in groups.items() if orders)
    wait = {"A": [], "B": []}
    while active:
        shop = active[0]
        groups[shop].popleft()
        tick = len(wait["A"]) + len(wait["B"])
        wait[shop].append(tick * 10)
        if not groups[shop]:
            active.popleft()
        elif rotate:
            active.rotate(-1)
    return wait


def p95(samples):
    return sorted(samples)[ceil(len(samples) * 0.95) - 1]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--a", type=int, default=900)
    args = parser.parse_args()
    if not 1 <= args.a <= 100000:
        parser.error("a must be 1..100000")
    for rotate in (False, True):
        waits = compare(args.a, rotate)
        count = sum(map(len, waits.values()))
        policy = "rotate" if rotate else "fifo"
        print(f"{policy} orders={count} elapsed_ms={count*10} A_p95_ms={p95(waits['A'])} B_p95_ms={p95(waits['B'])}")
