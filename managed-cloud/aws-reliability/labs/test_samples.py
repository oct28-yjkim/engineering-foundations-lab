import unittest

import contract
import queue_check
import saga
import stock


class StockTests(unittest.TestCase):
    def test_lost_update(self):
        self.assertEqual(stock.trial(False), (2, 0, 2))

    def test_guard(self):
        self.assertEqual(stock.trial(True), (1, 0, 1))
        self.assertEqual(stock.trial(True, units=0), (0, 0, 0))

    def test_stale_even_when_another_copy_exists(self):
        self.assertEqual(stock.trial(True, units=2), (1, 1, 1))


class SagaTests(unittest.TestCase):
    def test_double_decline(self):
        self.assertEqual(saga.run(False), ([1, 0, 1, 1], [1, 0], "released"))

    def test_double_payment(self):
        self.assertEqual(saga.run(True), ([1, 0, 0, 0], [1, 0], "paid"))

    def test_wrong_order_and_late_decline(self):
        db = saga.start()
        self.addCleanup(db.close)
        saga.hold(db, 42)
        self.assertFalse(saga.settle(db, 43, False))
        self.assertTrue(saga.settle(db, 42, True))
        self.assertFalse(saga.settle(db, 42, False))
        self.assertEqual(saga.stock(db), 0)

    def test_compensation_rolls_back_together(self):
        db = saga.start()
        self.addCleanup(db.close)
        saga.hold(db, 42)
        db.execute("""CREATE TRIGGER outage BEFORE UPDATE ON inventory
                      BEGIN SELECT RAISE(ABORT, 'outage'); END""")
        with self.assertRaises(saga.sqlite3.IntegrityError):
            saga.settle(db, 42, False)
        self.assertEqual(db.execute("SELECT state FROM orders").fetchone(), ("held",))
        self.assertEqual(saga.stock(db), 0)


class ContractTests(unittest.TestCase):
    def test_compatible_shape_changed_shipping(self):
        record = {"order": 42, "qty": 2, "cancelledQty": 1}
        self.assertTrue(contract.valid(record))
        self.assertEqual(contract.ship(record, False), 2)
        self.assertEqual(contract.ship(record, True), 1)

    def test_all_or_none(self):
        self.assertEqual(contract.ship({"order": 42, "qty": 2}, True), 2)
        self.assertEqual(contract.ship({"order": 42, "qty": 2, "cancelledQty": 2}, True), 0)

    def test_bad_inputs(self):
        self.assertFalse(contract.valid({"order": 42, "qty": True}))
        for qty in (-1, 3, False, "1"):
            with self.assertRaises(ValueError):
                contract.ship({"order": 42, "qty": 2, "cancelledQty": qty}, True)


class TemplateTests(unittest.TestCase):
    def test_thresholds(self):
        for n, allowed, recommended in [(9, False, False), (10, True, False),
                                         (30, True, False), (60, True, False), (61, True, True)]:
            self.assertEqual(queue_check.check(queue_check.example(n)), (n, 61, allowed, recommended))

    def test_change_window(self):
        template = queue_check.example(60)
        template["Resources"]["Batch"]["Properties"]["MaximumBatchingWindowInSeconds"] = 0
        self.assertEqual(queue_check.check(template), (60, 60, True, True))

    def test_reject_ambiguous_queue(self):
        template = queue_check.example(61)
        template["Resources"]["Other"] = template["Resources"]["Inbox"]
        with self.assertRaises(ValueError):
            queue_check.check(template)
