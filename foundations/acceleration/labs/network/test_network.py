"""All NIC state, transfers and signal handlers in these tests are simulated."""

from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from unittest import TestCase, main
from unittest.mock import patch

import report
import tso


class Reports(TestCase):
    def check_result(self, kind, rows):
        result = StringIO()
        with redirect_stdout(result):
            report.analyze(kind, rows)
        return result.getvalue()

    def test_unequal_work(self):
        rows = list(report.examples("nic"))
        rows[-1] = ("on", 100, 0.5, 0.25)
        with self.assertRaises(ValueError):
            self.check_result("nic", rows)

    def test_failure_cannot_hide_in_tail(self):
        rows = list(report.examples("xdp"))
        rows[-1] = ("native", 503, 0.01)
        with self.assertRaises(ValueError):
            self.check_result("xdp", rows)

    def test_loss_and_duplicates(self):
        rows = list(report.examples("upf"))
        self.assertIn("highest_tested_lossless_pps=3000000", self.check_result("upf", rows))
        rows[-6] = ("dpdk", 60, 180000000, 180000000, 1)
        self.assertEqual(self.check_result("upf", rows).count("highest_tested_lossless_pps=2000000"), 2)

    def test_different_rates(self):
        rows = list(report.examples("upf"))
        rows[-1] = ("dpdk", 60, 240000001, 240000001, 0)
        with self.assertRaises(ValueError):
            self.check_result("upf", rows)


class Tso(TestCase):
    def simulate(self, initial, fail=False):
        self.mode = initial
        self.log = StringIO()

        def change(_dev, mode):
            self.mode = mode

        def snapshot(_dev):
            return {tso.FEATURE: self.mode}

        with (patch.object(tso, "run", side_effect=AssertionError("unexpected system command")),
              patch.object(tso, "features", side_effect=snapshot),
              patch.object(tso, "check_link"),
              patch.object(tso, "set_mode", side_effect=change),
              patch.object(tso, "transfer", return_value=(tso.SIZE, 2, 1),
                           side_effect=TimeoutError if fail else None),
              patch.object(tso, "signal"), redirect_stdout(self.log), redirect_stderr(StringIO())):
            tso.experiment("fake0", snapshot("fake0"))

    def test_recover_after_timeout(self):
        with self.assertRaises(TimeoutError):
            self.simulate("on", fail=True)
        self.assertEqual(self.mode, "on")

    def test_recover_and_read_results(self):
        for initial in ("off", "on"):
            self.simulate(initial)
            self.assertEqual(self.mode, initial)
            rows = self.log.getvalue().strip().splitlines()
            self.assertEqual(rows[0], report.HEADERS["nic"])
            self.assertEqual(len(rows), 13)
            with redirect_stdout(StringIO()):
                report.analyze("nic", [row.split(",") for row in rows[1:]])

    def test_default_route_refused(self):
        with patch.object(tso, "run", return_value='[{"dev":"fake0"}]'):
            with self.assertRaises(ValueError):
                tso.check_link("fake0")


if __name__ == "__main__":
    main()
