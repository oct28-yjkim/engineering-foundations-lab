import subprocess
import sys
import unittest

import gitops_lab as lab


class Checks(unittest.TestCase):
    def test_promote(self):
        self.assertTrue(lab.promote("a", "a", "a"))
        for values in [("b", "a", "a"), ("a", "b", "a"), ("", "", "")]:
            self.assertFalse(lab.promote(*values))

    def test_canary_cli(self):
        cmd = [sys.executable, "-B", lab.__file__]
        for n, e, verdict in [(49, 0, "pause"), (50, 1, "advance"), (100, 3, "advance"),
                              (100, 4, "abort"), (0, 0, "pause"), (100, 0, "advance")]:
            out = subprocess.check_output(cmd + ["canary", str(n), "--errors", str(e)], text=True)
            self.assertEqual(out.strip(), f"candidate={n} errors={e} decision={verdict}")
        for mode, value, errors in [("canary", "2", "3"), ("canary", "0", "-1"), ("sync", "1", "1")]:
            result = subprocess.run(cmd + [mode, value, "--errors", errors], capture_output=True)
            self.assertEqual(result.returncode, 2)

    def test_scope(self):
        self.assertEqual(lab.preview(["a", "b"], {"a": 2, "c": 1}, 2), ["b"])

    def test_gate(self):
        for n, e, expected in [(0, 0, "pause"), (49, 1, "pause"), (100, 3, "advance"), (100, 4, "abort")]:
            self.assertEqual(lab.gate(n, e), expected)
        with self.assertRaises(ValueError):
            lab.gate(1, 2)
