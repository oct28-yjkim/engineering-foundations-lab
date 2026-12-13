import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from booking import ORDER, initialize, loop, reserve, resume, state
from policy import RULES, NOTES, chunks, grade, rank, select_context, validate


class ReturnsTests(unittest.TestCase):
    def test_shape(self):
        self.assertEqual(validate("{"), "syntax")
        for raw in ["{}", "[]", '{"order":42,"qty":1,"sale":true,"extra":3}']:
            self.assertEqual(validate(raw), "fields")

    def test_types(self):
        for qty in (True, 1.0, "1", None):
            self.assertEqual(validate(json.dumps(dict(order=42, sale=True, qty=qty))), "type")

    def test_ledger(self):
        for order, sale, qty, result in [(42, True, 2, "ok"), (43, False, 1, "ok"),
                                         (42, True, 0, "quantity"), (42, True, 3, "quantity"),
                                         (42, False, 1, "product"), (44, True, 1, "unknown-order")]:
            self.assertEqual(validate(json.dumps(dict(order=order, sale=sale, qty=qty))), result)

    def test_context(self):
        self.assertEqual(select_context(8, False), ["ask", "live", "chat"])
        self.assertEqual(select_context(8, True), ["ask", "sale", "live"])
        self.assertEqual(select_context(6, True), ["ask", "sale"])

    def test_context_budget(self):
        for size in range(18):
            chosen = select_context(size, True)
            self.assertNotIn("old", chosen)
            self.assertLessEqual(sum(NOTES[k][1] for k in chosen), size)

    def test_chunks_keep_the_same_words(self):
        self.assertEqual(" ".join(chunks(4)), " ".join(chunks()))
        self.assertFalse(any("행사" in x and "3일" in x for x in chunks(4)))
        self.assertEqual([x for x in chunks() if "행사" in x], [RULES["P2"].text])
        with self.assertRaises(ValueError):
            chunks(0)

    def test_rerank(self):
        self.assertEqual(rank(2), ["P1", "P2"])
        self.assertEqual(rank(2, True), ["P2", "P1"])
        self.assertEqual(rank(1, True), ["P1"])
        with self.assertRaises(ValueError):
            rank(0)

    def test_rank_and_citation_are_independent(self):
        self.assertEqual(grade(["P1", "P2"], 3, "P2"), (1, .5, 1, 1))
        self.assertEqual(grade(["P2", "P1"], 7, "P1"), (1, 1, 0, 0))
        self.assertEqual(grade(["P3"], 3, "P3"), (0, 0, 0, 1))
        self.assertEqual(grade(["P1"], 3, "P2"), (0, 0, 0, 1))


class LoopTests(unittest.TestCase):
    def test_locations(self):
        for city, result in [("seoul", "enough"), ("busan", "short"), ("other", "unknown")]:
            self.assertEqual(loop(ORDER._replace(city=city), ["lookup", "finish"]), (result, 1))

    def test_stop(self):
        self.assertEqual(loop(ORDER, ["lookup"] * 3), ("limit", 2))
        self.assertEqual(loop(ORDER, ["finish"]), ("no-evidence", 0))
        self.assertEqual(loop(ORDER, ["reserve"]), ("blocked", 0))
        self.assertEqual(loop(ORDER, []), ("incomplete", 0))


class BookingTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        initialize(self.db)

    def test_no_approval(self):
        self.assertEqual(reserve(self.db, ORDER, None), "pending")
        self.assertEqual(state(self.db), "bookings=0 stock=7")

    def test_changes_invalidate_approval(self):
        for change in (dict(city="busan"), dict(qty=6), dict(sku="other"), dict(key="R43")):
            self.assertEqual(reserve(self.db, ORDER._replace(**change), ORDER), "changed")
        self.assertEqual(state(self.db), "bookings=0 stock=7")

    def test_invalid_amount(self):
        for qty in (0, -2, True):
            invalid = ORDER._replace(qty=qty)
            self.assertEqual(reserve(self.db, invalid, invalid), "invalid")

    def test_recheck_stock(self):
        self.assertEqual(reserve(self.db, ORDER, ORDER), "created-1")
        other = ORDER._replace(key="R43")
        self.assertEqual(reserve(self.db, other, other), "unavailable")
        self.assertEqual(state(self.db), "bookings=1 stock=2")

    def test_key_collision(self):
        reserve(self.db, ORDER, ORDER)
        changed = ORDER._replace(qty=1)
        self.assertEqual(reserve(self.db, changed, changed), "conflict")
        self.assertEqual(state(self.db), "bookings=1 stock=2")

    def test_sql_failure_rolls_back_stock(self):
        self.db.execute("CREATE TRIGGER stop BEFORE INSERT ON booking "
                        "BEGIN SELECT RAISE(ABORT, 'stop'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            reserve(self.db, ORDER, ORDER)
        self.assertEqual(state(self.db), "bookings=0 stock=7")

    def test_reopen_and_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = "bookings=1 stock=5"
            self.assertEqual(resume(Path(tmp) / "retry.db", True), (before, "reused-1", before))
            self.assertEqual(resume(Path(tmp) / "new.db", False), (before, "created-2", "bookings=2 stock=3"))
