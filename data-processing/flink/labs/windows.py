"""Aggregate a bounded order list by the selected clock, in seconds after noon."""
import argparse
from collections import Counter

# Order ID, time the order was placed, time the worker processed it
ORDERS = [(42, 55, 65), (43, 65, 66)]


def windows(records, clock, width=60):
    if clock not in ("event", "processing") or width <= 0:
        raise ValueError("invalid clock or width")
    index = 1 if clock == "event" else 2
    return Counter((row[index] // width) * width for row in records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("clock", choices=["event", "processing"])
    args = parser.parse_args()
    counts = windows(ORDERS, args.clock)
    print(f"{args.clock} [0,60)={counts[0]} [60,120)={counts[60]} total={sum(counts.values())}")
