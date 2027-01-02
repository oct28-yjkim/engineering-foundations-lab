"""One tick adds orders at its start and completes work at its end."""
import argparse
from collections import deque
from typing import NamedTuple


class Sample(NamedTuple):
    depth: int
    oldest_s: int
    completed: int


def simulate(capacity=120, rate=100, pause=60, horizon=300):
    """FIFO reference. Store (arrival second, remaining count) rather than all orders."""
    batches = deque()
    depth = completed = 0
    timeline = {}
    for second in range(-pause, horizon):
        if rate:
            batches.append((second, rate))
            depth += rate
        budget = capacity if second >= 0 else 0
        while batches and budget:
            start, count = batches.popleft()
            done = min(count, budget)
            depth -= done
            completed += done
            budget -= done
            if count > done:
                batches.appendleft((start, count - done))
        now = second + 1
        if now >= 0:
            age = now - batches[0][0] if batches else 0
            timeline[now] = Sample(depth, age, completed)
    return timeline


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capacity", type=int, default=120)
    args = parser.parse_args()
    if args.capacity < 0:
        parser.error("capacity must be nonnegative")
    samples = simulate(args.capacity)
    for t in (0, 60, 150, 300):
        row = samples[t]
        print(f"t={t} depth={row.depth} oldest_s={row.oldest_s} done={row.completed}")
    drain = next((t for t, row in samples.items() if row.depth == 0), None)
    if drain is None:
        drain = "never" if args.capacity <= 100 else "over-300"
    print(f"drain_s={drain}")
