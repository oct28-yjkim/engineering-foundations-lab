import asyncio
import sqlite3
import unittest
from contextlib import closing

import backlog
import cache_lab
import fairness
import outbox
import trace_order
import versions


class CacheTest(unittest.TestCase):
    def test_equal_rate_different_loads(self):
        self.assertEqual(asyncio.run(cache_lab.compare(100)),
                         [(9900, 100, n) for n in (100, 1, 4)])

    def test_fewer_calls_than_apps(self):
        self.assertEqual(asyncio.run(cache_lab.compare(2)), [(9998, 2, n) for n in (2, 1, 2)])


class QueueTest(unittest.TestCase):
    def test_drain(self):
        for capacity, seconds in [(120, 300), (200, 60), (131, 194)]:
            rows = backlog.simulate(capacity)
            self.assertGreater(rows[seconds - 1].depth, 0)
            self.assertEqual(rows[seconds].depth, 0)
            self.assertEqual(rows[seconds].oldest_s, 0)
            for t, sample in rows.items():
                self.assertEqual(sample.completed + sample.depth, 100 * (60 + t))
                self.assertEqual(sample.oldest_s, (sample.depth + 99) // 100)

    def test_insufficient_capacity(self):
        self.assertEqual(backlog.simulate(100)[300], (6000, 60, 30000))
        self.assertEqual(backlog.simulate(90)[300], (9000, 90, 27000))


class VersionTest(unittest.TestCase):
    old = {"key": "daily%2Forder+totals.csv", "versionId": "v1"}

    def test_key_reads_latest(self):
        self.assertEqual(versions.process(self.old, False, {}), ("v2", 21000, "write"))

    def test_replay_does_not_overwrite(self):
        reports = {}
        versions.process(dict(self.old, versionId="v2"), True, reports)
        self.assertEqual(versions.process(self.old, True, reports), ("v1", 18000, "write"))
        self.assertEqual(versions.process(self.old, True, reports)[2], "reuse")
        self.assertEqual(sorted(reports.values()), [18000, 21000])

    def test_no_silent_fallback(self):
        for rev in (None, "", "null"):
            with self.assertRaises(ValueError):
                versions.process(dict(self.old, versionId=rev), True, {})


class CommitTest(unittest.TestCase):
    def test_gap_and_resume(self):
        self.assertEqual(outbox.run("gap"), (1, 0, [], []))
        self.assertEqual(outbox.run("resume"), (1, 1, ["E1"], ["create"]))

    def test_replay_preserves_cancel(self):
        self.assertEqual(outbox.run("unprotected")[3], ["create", "create"])
        self.assertEqual(outbox.run("replay"), (1, 1, ["E1", "E1", "E2"], ["create", "cancel"]))

    def test_event_failure_rolls_back_order(self):
        with closing(sqlite3.connect(":memory:")) as db:
            outbox.setup(db)
            db.execute("INSERT INTO outbox(event_id) VALUES('E1')")
            db.commit()
            with self.assertRaises(sqlite3.IntegrityError):
                outbox.save(db, True)
            self.assertEqual(db.execute("SELECT * FROM orders").fetchall(), [])

    def test_consumer_failure_rolls_back_seen_marker(self):
        with closing(sqlite3.connect(":memory:")) as db:
            outbox.setup(db)
            db.execute("CREATE TRIGGER stop BEFORE INSERT ON shipping_actions "
                       "BEGIN SELECT RAISE(ABORT,'stop'); END")
            event = ("E1", 42, "create")
            with self.assertRaises(sqlite3.IntegrityError):
                outbox.consume(db, event)
            self.assertEqual(db.execute("SELECT * FROM seen").fetchall(), [])
            db.execute("DROP TRIGGER stop")
            outbox.consume(db, event)
            self.assertEqual(db.execute("SELECT * FROM shipping_actions").fetchall(), [(42, "create")])


class TraceTest(unittest.TestCase):
    def test_same_total(self):
        for case, waits in (("queue", (4800, 140)), ("worker", (100, 4840))):
            first, second = trace_order.spans(reversed(trace_order.records(case)))
            self.assertEqual(first, ("E1", 80, 60, *waits, 5000))
            self.assertEqual(second, ("E2", 85, 40, 70, 180, 290))

    def test_missing_duplicate_and_inconsistent(self):
        rows = trace_order.records("queue")
        for broken in (rows[:-1], rows + rows[:1], rows[:-1] + [(1, "E1", "finish")]):
            with self.assertRaises(ValueError):
                list(trace_order.spans(broken))


class FairnessTest(unittest.TestCase):
    def test_distribution(self):
        for rotate, expected in ((False, (8540, 9940)), (True, (9540, 1890))):
            waits = fairness.compare(900, rotate)
            self.assertEqual(sorted(waits["A"] + waits["B"]), list(range(0, 10000, 10)))
            self.assertEqual(tuple(map(fairness.p95, waits.values())), expected)

    def test_balanced(self):
        self.assertEqual(fairness.p95(fairness.compare(100, True)["B"]), 1890)
