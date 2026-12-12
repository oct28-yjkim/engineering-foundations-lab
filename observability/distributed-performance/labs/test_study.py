"""로컬 주문 실습에서 시간의 절댓값은 단언하지 않는다."""
import contextlib
import io
import unittest
from unittest.mock import patch

import orders
import study


class DistributedTests(unittest.TestCase):
    def test_connection_and_context(self):
        with orders.workers() as runtime:
            ms, last, rows = orders.request(runtime, "pool")
            self.assertGreater(ms, 0)
            self.assertIn(last, rows)
            headers = [row[0]["header"].split("-") for row in rows.values()]
            self.assertEqual(headers[0][1], headers[1][1])
            self.assertEqual(len(headers[0][1]), 32)
            self.assertNotEqual(headers[0][2], headers[1][2])

    def test_mixed_trace_rejected(self):
        with orders.workers() as runtime, patch("orders.fetch") as call:
            call.side_effect = lambda port, case, h: (
                {"value": 3 if port == runtime[1]["stock"] else 18000,
                 "header": "changed"}, 0)
            with self.assertRaisesRegex(ValueError, "traceparent"):
                orders.request(runtime, "base")

    def test_tail_rank(self):
        x = [20]*990 + [500]*10
        self.assertEqual(study.rank(x), 20)
        self.assertEqual(study.rank(x[1:]), 500)
        with self.assertRaises(ValueError):
            study.rank([])

    def test_switch_path(self):
        self.assertEqual([study.path(*orders.CASES[k]) for k in
                          ("base", "stock", "pool", "both", "sql")], [120,120,60,50,120])

    def test_queue_conservation(self):
        for cap in [0, 10, 100]:
            q = old_rejected = 0
            for incoming, (remaining, rejected) in zip(
                    (18, 18, 18, 2, 2, 2), study.burst(cap)):
                processed = min(q + incoming, 10)
                self.assertEqual(q + incoming, processed + remaining + rejected - old_rejected)
                self.assertLessEqual(remaining, cap)
                q, old_rejected = remaining, rejected

    def test_attempt_budget(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            study.retry()
        self.assertIn("max_leaf_calls=243", out.getvalue())
        self.assertIn("attempts=2 spent_ms=150 left_ms=30", out.getvalue())
