"""Check persisted hand-offs, replay and the scenarios shown on the static site."""
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import flow


class BookstoreFlow(unittest.TestCase):
    def setUp(self):
        self.db = flow.open_store()
        self.addCleanup(self.db.close)

    def test_each_command_can_run_in_a_fresh_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "books.sqlite"

            def cli(action, *args):
                return json.loads(subprocess.check_output([
                    sys.executable, "-B", flow.__file__, action, "--db", str(path),
                    "--run", "my-release", *args]))

            started = cli("apply", "--size", "small", "--slots", "1")
            self.assertEqual(started["stages"]["apply"]["writes"], [["component"], ["deployment"], []])
            self.assertNotIn("release", started["artifacts"])
            approved = started["artifacts"]["approval"]["digest"]
            deployed = cli("deploy")
            self.assertEqual(deployed["artifacts"]["release"]["digest"], approved)
            self.assertEqual(deployed["artifacts"]["release"]["replicas"], 2)
            self.assertNotIn("receipt", deployed["artifacts"])
            result = cli("serve")
            self.assertEqual(result["stages"]["serve"]["digest"], approved)
            self.assertEqual(result["artifacts"]["receipt"]["request"], "my-release")
            for action in ("serve", "all", "show"):
                self.assertEqual(cli(action), result)
            with closing(flow.open_store(path)) as db:
                self.assertEqual(tuple(db.execute("SELECT COUNT(*), SUM(cost) FROM charges").fetchone()), (1, 6))

    def test_no_reordering_or_reuse_of_a_key_with_changed_conditions(self):
        with self.assertRaisesRegex(ValueError, "start with apply"):
            flow.execute(self.db, "new", "deploy")
        before = flow.execute(self.db, "new", "apply")
        with self.assertRaisesRegex(ValueError, "deploy first"):
            flow.execute(self.db, "new", "serve")
        with self.assertRaisesRegex(ValueError, "conditions changed"):
            flow.execute(self.db, "new", "apply", size="small")
        self.assertEqual(flow.execute(self.db, "new", "show"), before)

    def test_one_slot_changes_which_service_can_serve(self):
        big = flow.execute(self.db, "big", slots=1)
        small = flow.execute(self.db, "small", size="small", slots=1)
        self.assertNotEqual(big["artifacts"]["approval"], small["artifacts"]["approval"])
        self.assertEqual(big["stages"]["deploy"]["missing"], 1)
        self.assertEqual(small["stages"]["deploy"]["missing"], 0)
        self.assertEqual([x["stages"]["serve"]["billed"] for x in (big, small)], [0, 6])

    def test_missing_or_modified_approval_cannot_advance(self):
        for run in ("changed", "absent"):
            flow.execute(self.db, run, "apply")
            with self.db:
                self.db.execute("DELETE FROM artifacts WHERE run=? AND kind='approval'", (run,))
                if run == "changed":
                    flow.put(self.db, run, "approval", {"digest": "different"})
            state = flow.execute(self.db, run, "deploy")
            self.assertEqual(state["stages"]["deploy"]["status"], "mismatch")
            self.assertNotIn("release", state["artifacts"])

    def test_changed_model_list_cannot_reach_ledger(self):
        flow.execute(self.db, "m", "apply")
        release = flow.execute(self.db, "m", "deploy")["artifacts"]["release"]
        release["models"].append("external")
        with self.db:
            self.db.execute("UPDATE artifacts SET body=? WHERE kind='release'", (flow.encode(release),))
        with self.assertRaisesRegex(ValueError, "approved plan"):
            flow.execute(self.db, "m", "serve")
        self.assertNotIn("serve", flow.snapshot(self.db, "m")["stages"])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM charges").fetchone()[0], 0)

    def test_all_site_cases(self):
        keys = set()
        for run in flow.scenarios():
            with self.subTest(case=run["id"]):
                c, stages, files = run["config"], run["stages"], run["artifacts"]
                self.assertNotIn(run["id"], keys)
                keys.add(run["id"])
                a, d, s = (stages[name] for name in flow.STAGES)
                self.assertEqual(a["status"], {"retry": "ready", "stop": "partial", "deny": "denied"}[c["access"]])
                if c["access"] != "retry":
                    self.assertEqual(set(files), {"component"} if c["access"] == "stop" else set())
                    expected = "blocked"
                elif c["health"] == "drift":
                    expected = "mismatch"
                elif c["slots"] < (2 if c["size"] == "medium" else 1):
                    expected = "capacity"
                else:
                    expected = {"ok": "advance", "short": "pause", "fail": "abort"}[c["health"]]
                self.assertEqual(d["status"], expected)
                ready = expected == "advance"
                self.assertEqual("release" in files, ready)
                if expected != "blocked":
                    self.assertEqual(d["versions"]["west"], "v2" if ready else "v1")
                    east = {"advance": "v2", "pause": "v2-canary"}.get(expected, "v1")
                    self.assertEqual(d["versions"]["east"], east)
                status = {"normal": "settled", "revoked": "revoked", "budget": "budget"}[c["policy"]]
                self.assertEqual(s["status"], status if ready else "blocked")
                paid = ready and c["policy"] == "normal"
                self.assertEqual("receipt" in files, paid)
                self.assertEqual((s["calls"], s["events"], s["rows"], s["billed"]),
                                 (1, 2, 1, 6) if paid else (0, 0, 0, 0))
                if paid:
                    self.assertEqual(files["receipt"]["model"], "backup")
        self.assertEqual(len(keys), 216)


if __name__ == "__main__":
    unittest.main()
