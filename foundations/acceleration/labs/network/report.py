"""Offline network lab analysis. Without a CSV file all inputs are synthetic."""

import argparse
import csv
from collections import defaultdict
from fractions import Fraction
from math import ceil, isfinite
from statistics import median

HEADERS = {
    "nic": "mode,bytes,seconds,cpu_s",
    "xdp": "mode,status,seconds",
    "upf": "mode,seconds,sent,unique_ok,duplicates",
}
MODES = {"nic": ("off", "on"), "xdp": ("disabled", "native"), "upf": ("af_packet", "dpdk")}


def examples(kind):
    if kind == "nic":
        for i in range(5):
            for name, cost in [("off", 0.60), ("on", 0.40)]:
                yield name, 1073741824, 1.0 + (i - 2) * 0.01, cost + (i - 2) * 0.01
    elif kind == "xdp":
        for name, tail in [("disabled", 0.020), ("native", 0.012)]:
            for i in range(200):
                yield name, 200, 0.004 if i < 197 else tail
    else:
        for name, ceiling in [("af_packet", 2), ("dpdk", 3)]:
            for rate in (1, 2, 3, 4):
                for trial in range(5):
                    sent = rate * 1_000_000 * 60
                    lost = 1 if rate > ceiling and trial == 4 else 0
                    yield name, 60, sent, sent - lost, 0


def positive(value):
    x = float(value)
    if not isfinite(x) or x <= 0:
        raise ValueError("expected finite positive quantity")
    return x


def nic(groups):
    sizes = set()
    for name, rows in groups.items():
        samples = []
        for size, duration, cpu in rows:
            sizes.add(int(size))
            gib = positive(int(size)) / 2**30
            samples.append((gib / positive(duration), positive(cpu) / gib))
        if len(sizes) != 1 or len(samples) < 5:
            raise ValueError("use equal bytes and at least five trials per mode")
        speed, cost = zip(*samples)
        print(f"{name} n={len(samples)} median_GiB/s={median(speed):.3f} "
              f"median_CPU_s/GiB={median(cost):.3f}")


def xdp(groups):
    for name, rows in groups.items():
        ok = sorted(positive(sec) for status, sec in rows if int(status) == 200)
        errors = len(rows) - len(ok)
        print(f"{name} n={len(rows)} errors={errors}")
        if len(ok) < 100 or errors:
            raise ValueError("check responses and collect at least 100 successful requests per mode")
        print(f"p99_ms={ok[ceil(len(ok) * 0.99) - 1] * 1000:.2f}")


def upf(groups):
    offered = None
    durations = set()
    for name, rows in groups.items():
        trials = defaultdict(list)
        for row in rows:
            sec, sent, correct, dup = map(int, row)
            durations.add(sec)
            if sec <= 0 or sent <= 0 or not 0 <= correct <= sent or dup < 0:
                raise ValueError("invalid frame count or duration")
            trials[Fraction(sent, sec)].append(sent == correct and dup == 0)
        counts = {rate: len(checks) for rate, checks in trials.items()}
        if len(durations) != 1 or (offered is not None and offered != counts):
            raise ValueError("use the same duration, rates and trials per rate")
        offered = counts
        passed = []
        for rate, checks in sorted(trials.items()):
            if len(checks) < 5:
                raise ValueError("repeat each rate at least five times")
            if all(checks):
                passed.append(rate)
            print(f"{name} {rate}pps pass={sum(checks)}/{len(checks)}")
        best = str(max(passed)) if passed else "none"
        print(f"highest_tested_lossless_pps={best}")


def analyze(kind, rows):
    a, b = MODES[kind]
    groups = {a: [], b: []}
    for i, row in enumerate(rows, 2):
        if len(row) != len(HEADERS[kind].split(",")) or row[0] not in groups:
            raise ValueError(f"bad row {i}; allowed modes: {a}, {b}")
        groups[row[0]].append(row[1:])
    if not groups[a] or len(groups[a]) != len(groups[b]):
        raise ValueError("provide equal non-empty sample sizes for both modes")
    {"nic": nic, "xdp": xdp, "upf": upf}[kind](groups)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=HEADERS)
    parser.add_argument("csv", nargs="?", help="raw data with the header shown in example mode")
    args = parser.parse_args()
    header = HEADERS[args.kind]
    try:
        if args.csv:
            with open(args.csv, newline="", encoding="utf-8-sig") as f:
                reader = csv.reader(f)
                if next(reader, []) != header.split(","):
                    raise ValueError("expected header " + header)
                analyze(args.kind, reader)
        else:
            print("SYNTHETIC example / CSV header:", header)
            analyze(args.kind, examples(args.kind))
    except (ValueError, OSError, csv.Error, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
