"""실행 시간에는 고정 임계값을 두지 않고 정답과 실험 조건을 검사한다."""
import unittest
from unittest.mock import patch

import orders


class OrderTests(unittest.TestCase):
    def test_local_request(self):
        values = orders.request("normal")
        self.assertEqual(len(values), 3)
        self.assertTrue(all(value >= 0 for value in values))

    def test_different_work_same_total(self):
        with patch("orders.time.sleep") as pause:
            for mode in ("normal", "A", "B", "normal"):
                self.assertEqual(orders.serve(mode), b"3 18000")
            pause.assert_called_once_with(orders.DELAY)

    def test_wrong_answer_is_rejected(self):
        with patch.object(orders, "PRICES", (3000, 5000, 9000)):
            with self.assertRaises(ValueError):
                orders.request("normal")
