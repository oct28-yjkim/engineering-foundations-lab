"""Measure two identical hashing jobs sharing one logical CPU or using two."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import multiprocessing as mp
import os
from statistics import median
import time


def prepare(start):
    global start_gate
    start_gate = start


def digest(cpu):
    os.sched_setaffinity(0, {cpu})
    if os.sched_getaffinity(0) != {cpu}:
        raise RuntimeError(f"CPU {cpu} 고정 실패")
    block = b"x" * 2**20
    result = hashlib.sha256()
    start_gate.wait(timeout=30)
    start = time.monotonic_ns()
    used = time.process_time_ns()
    for _ in range(256):
        result.update(block)
    cost = time.process_time_ns() - used
    stop = time.monotonic_ns()
    return start, stop, cost, result.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=int)
    parser.add_argument("second", type=int)
    args = parser.parse_args()
    cpus = {args.first, args.second}
    if len(cpus) != 2 or not cpus <= os.sched_getaffinity(0):
        parser.error("현재 허용된 CPU 중 서로 다른 두 번호를 선택하세요")
    groups = {"shared": [], "split": []}
    answer = None
    ctx = mp.get_context("spawn")
    gate = ctx.Barrier(2)
    print("pair case cpu_a cpu_b wall_s cpu_s sha256")
    with ProcessPoolExecutor(max_workers=2, mp_context=ctx, initializer=prepare,
                             initargs=(gate,)) as pool:
        for pair in range(7):
            cases = [("shared", args.first), ("split", args.second)]
            for label, cpu in cases if pair % 2 else reversed(cases):
                a = pool.submit(digest, args.first)
                b = pool.submit(digest, cpu)
                results = [a.result(timeout=90), b.result(timeout=90)]
                if answer is None:
                    answer = results[0][3]
                if any(r[3] != answer for r in results):
                    raise RuntimeError("해시 불일치")
                elapsed = (max(r[1] for r in results) - min(r[0] for r in results)) / 1e9
                cpu_s = sum(r[2] for r in results) / 1e9
                if pair:  # pair 0 warms up the workers
                    groups[label].append((elapsed, cpu_s))
                    print(pair, label, args.first, cpu, f"{elapsed:.6f}",
                          f"{cpu_s:.6f}", answer)
    for label, trials in groups.items():
        times, costs = zip(*trials)
        print(f"{label} n={len(trials)} median_wall_s={median(times):.6f} "
              f"range={min(times):.6f}..{max(times):.6f} median_cpu_s={median(costs):.6f}")


if __name__ == "__main__":
    main()
