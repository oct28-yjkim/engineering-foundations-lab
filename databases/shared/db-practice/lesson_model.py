"""Deterministic worksheet. Units are GB, synthetic requests and time ticks."""

import heapq
import sqlite3
from collections import Counter
from fractions import Fraction


def placement():
    sizes = [600, 250, 150] + [Fraction(100, 3)] * 3
    owners = [(0, 1), (0, 2), (1, 2)] * 2
    qps = [900, 30, 30, 10, 10, 20]
    gb, work, copies = Counter(), Counter(), Counter()
    for s, pair in enumerate(owners):
        for n in pair:
            gb[n] += sizes[s]
            work[n] += qps[s]
            copies[n] += 1
    assert sum(gb.values()) == 2200 and list(copies.values()) == [4, 4, 4]
    assert max(gb.values()) - min(gb.values()) == 450 and sum(work.values()) == 2000
    print(
        "GB",
        [round(float(gb[i]), 1) for i in range(3)],
        "writes",
        [work[i] for i in range(3)],
    )
    # Count the shards able to meet the declared threshold when one zone disappears.
    for zone in ("abc", "aab"):
        live = [sum(zone[i] != "a" for i in pair) for pair in owners]
        eligible = [sum(n >= w for n in live) for w in [1, 2]]
        assert eligible == ([6, 2] if zone == "abc" else [4, 0])
        print("lost a", zone, "eligible W=1,2", eligible)
    # One tenant dominates even with a uniform choice of receiving endpoints.
    for strategy in ("tenant", "event"):
        jobs = Counter(
            (0 if i < 900 else 1) if strategy == "tenant" else i % 2
            for i in range(1000)
        )
        print("shard by", strategy, sorted(jobs.values(), reverse=True))


def workers():
    costs = [8, 1, 1, 1, 8, 1, 1, 1]
    fixed = [sum(costs[i::4]) for i in range(4)]
    free = [0] * 4
    for work in costs:
        heapq.heapreplace(free, free[0] + work)
    assert (max(fixed), max(free)) == (16, 9)
    print("fixed/pull makespan", max(fixed), max(free))
    for budget in (1, 2, 4):
        # Four slots shared between ingestion and foreground search.
        queue = delay = 0
        for _ in range(10):
            queue = max(0, queue + 2 - budget)
            delay = max(0, delay + 2 - (4 - budget))
        print("background slots, index queue, search queue", budget, queue, delay)
    # Join partitions A/B. Compare transferring rows with sending a small dimension.
    assert (9000 + 1000) // 2 + 100 // 2 == 5050
    print("shuffle rows=5050 broadcast rows=100 under uniform independent placement")


def cutover():
    # Synthetic connection attempts measured relative to the fault.
    attempts = [(0, False, False), (2, True, False), (5, True, True)]
    for deployment, readable in [
        ("RDS standby", 0),
        ("RDS cluster", 2),
        ("Cloud SQL regional", 0),
        ("Azure flexible HA", 0),
    ]:
        connected = next(t for t, c, w in attempts if c)
        restored = next(t for t, c, w in attempts if c and w)
        assert (connected, restored) == (2, 5)
        print(
            deployment,
            "readable standbys",
            readable,
            "connect/order ticks",
            connected,
            restored,
        )
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE ledger(k int PRIMARY KEY, amount int)")
        for key, amount in [(9, 700), (9, 700), (9, 900)]:
            db.execute("INSERT OR IGNORE INTO ledger VALUES(?,?)", (key, amount))
            saved = db.execute(
                "SELECT amount FROM ledger WHERE k=?", (key,)
            ).fetchone()[0]
            print("request", key, amount, "matches" if saved == amount else "conflict")
        assert db.execute("SELECT count(*),sum(amount) FROM ledger").fetchone() == (
            1,
            700,
        )


def retries():
    # Count one-way, inter-server messages only. Coordinator can own a copy.
    for local in (False, True):
        sends = 2 - int(local)
        print("coordinator owns a copy", local, "request+ack", 2 * sends)
    versions = [2, 1, None]
    assert sum(v == 2 for v in versions) == 1
    assert sum(v is not None for v in versions) == 2
    print("reachable 2/3, stale reads 1/2, current copies 1")
    # Failed worker returned a partial before its retry. Deduplicate by logical task.
    attempts = [("left", 0, 9000), ("right", 0, 1000), ("left", 1, 9000)]
    partials = {}
    for shard, attempt, count in attempts:
        partials[shard] = count
    assert sum(partials.values()) == 10000 and sum(t[2] for t in attempts) == 19000
    print("retry add=19000 replace=10000")
    # Non-preemptive job per slot. ETL splits into four chunks, dashboards arrive at tick 1.
    for order in ("fifo", "fair"):
        jobs = [("etl", 0, 4)] * 4
        dashboards = [("dashboard", 1, 1)] * 2
        jobs = (
            jobs + dashboards if order == "fifo" else jobs[:1] + dashboards + jobs[1:]
        )
        end = 0
        wait = []
        for name, arrival, duration in jobs:
            start = max(end, arrival)
            if name == "dashboard":
                wait.append(start - arrival)
            end = start + duration
        assert wait == ([15, 16] if order == "fifo" else [3, 4]) and end == 18
        print(order, "dashboard waits", wait, "makespan", end)


def run():
    placement()
    workers()
    cutover()
    retries()
