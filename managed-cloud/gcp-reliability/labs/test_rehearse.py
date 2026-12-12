import unittest

import rehearse as lab


def run(n, *options):
    return lab.dispatch(n, lab.parse_args([n, *options]))


class Changes(unittest.TestCase):
    def test_http_gate(self):
        r = run("08")
        self.assertEqual(r["early"][1], [503, "v2:starting"])
        self.assertEqual(r["gated"], [[200, "v1:42"], [200, "v1:42"], [200, "v2:42"]])

    def test_cutoff(self):
        self.assertEqual(run("09", "--grace", "9")["candidate"], "cut")
        self.assertEqual(run("09", "--grace", "10")["candidate"], "finished")
        self.assertEqual(run("09")["short_wait"], "refused")

    def test_budget_does_not_protect_node_loss(self):
        r = run("10", "--minimum", "4")
        self.assertEqual((r["evictions_allowed"], r["lost_node_spread"]), (0, 2))

    def test_drain(self):
        self.assertEqual([run("11", "--grace", str(i))["candidate"] for i in [3, 7, 12]],
                         ["503", "502", "200"])

    def test_surge(self):
        r = run("12")
        self.assertEqual([r[k]["headroom"] for k in ["steady", "rollout", "terminating"]], [5, -5, -15])
        self.assertEqual(run("12", "--pool", "7")["terminating"]["headroom"], 3)

    def test_compatibility(self):
        r = run("13")
        self.assertIn("no such column", r["rename_error"])
        self.assertEqual(r["dual_read"], [[42, "tea", "tea"], [43, "coffee", "coffee"]])

    def test_recovery(self):
        self.assertEqual(run("14")["window_s"], 4)
        for value in ("+++", "+--++", "---"):
            self.assertIsNone(run("14", "--probes="+value)["window_s"])

    def test_duplicate_request(self):
        self.assertEqual(run("15")["bounded"], {"calls": 2, "spent_ms": 450})
        self.assertEqual(run("15")["new_key"]["amount"], 1400)
        self.assertEqual(run("15")["same_key"]["amount"], 700)

    def test_scaling(self):
        self.assertEqual(run("16")["desired"], 6)
        self.assertEqual(run("16", "--pool", "6")["one_extra"]["headroom"], 3)

    def test_canary(self):
        self.assertEqual(run("17")["all_error_pct"], 2)
        self.assertEqual(run("17", "--percent", "50")["all_error_pct"], 10)

    def test_plan(self):
        self.assertEqual([x[1] for x in run("18")["deletions"]], ["delete -> create", "create -> delete"])
        self.assertEqual(lab.plan_review({"resource_changes":[]})["review"], 0)

    def test_iam(self):
        r = run("19", "--propagation", "5")
        self.assertEqual(r["fixed_wait"], [3, 4])
        self.assertEqual(r["verify_first"], [])

    def test_alert(self):
        self.assertEqual(run("20")["alert_s"], 5)
        self.assertIsNone(run("20", "--threshold", "3")["alert_s"])

    def test_recovery_drill(self):
        r = run("21")
        self.assertIsNone(r["before_fix"]["alert_s"])
        self.assertEqual(r["before_fix"]["errors"], 1)
        self.assertEqual(r["after_fix"]["errors"], 0)
        self.assertEqual(r["correct_reads"], 3)
        self.assertEqual(r["fixed_replay"], {"writes": 1, "amount": 700})
