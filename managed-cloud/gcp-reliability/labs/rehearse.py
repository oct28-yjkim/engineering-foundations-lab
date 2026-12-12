"""Account-free GCP operations exercises. Python 3.9+, no SDK or credentials."""
import argparse
import contextlib
import http.client
import json
import math
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


def rollout(early):
    """Local HTTP on loopback. Route selection and startup are controlled events."""
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            ready = self.server.ready
            body = (self.server.version + (":42" if ready else ":starting")).encode()
            self.send_response(200 if ready else 503)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.version, server.ready = "v1", True
        thread = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        results = []
        try:
            for version, ready in [("v1", True), ("v2", False) if early else ("v1", True), ("v2", True)]:
                server.version, server.ready = version, ready
                with contextlib.closing(http.client.HTTPConnection(*server.server_address, timeout=3)) as conn:
                    conn.request("GET", "/orders/42")
                    response = conn.getresponse()
                    results.append([response.status, response.read().decode()])
        finally:
            server.shutdown()
            thread.join()
    return results


def migration():
    """Run independent unsafe and compatible schema changes in memory."""
    with contextlib.closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
            CREATE TABLE orders(id INTEGER PRIMARY KEY, item TEXT NOT NULL);
            INSERT INTO orders VALUES(42,'tea');
        """)
        def read_old():
            return db.execute("SELECT item FROM orders WHERE id=42").fetchone()[0]
        original = read_old()
        db.execute("SAVEPOINT before_rename")
        db.execute("ALTER TABLE orders RENAME COLUMN item TO product")
        try:
            read_old()
        except sqlite3.OperationalError as exc:
            if "no such column: item" not in str(exc):
                raise
            failure = str(exc)
        else:
            raise RuntimeError("old query unexpectedly worked")
        db.execute("ROLLBACK TO before_rename")
        db.execute("RELEASE before_rename")
        db.execute("ALTER TABLE orders ADD COLUMN product TEXT")
        db.execute("INSERT INTO orders VALUES(43,'coffee','coffee')")
        db.execute("UPDATE orders SET product=item WHERE product IS NULL")
        rows = db.execute("SELECT id,item,product FROM orders ORDER BY id").fetchall()
        return {"before": original, "rename_error": failure, "old_client": read_old(),
                "dual_read": [list(row) for row in rows]}


def replay(dedupe):
    """The first write is committed. The response is assumed lost."""
    with contextlib.closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE orders(request_id TEXT PRIMARY KEY, amount INTEGER)")
        for key in ["req-42", "req-42" if dedupe else "req-43"]:
            with db:
                db.execute("INSERT INTO orders VALUES (?,700) ON CONFLICT(request_id) DO NOTHING", (key,))
        count, amount = db.execute("SELECT count(*),sum(amount) FROM orders").fetchone()
        return {"writes": count, "amount": amount}


def capacity(pods, pool, additional=0, limit=50, reserve=5):
    demand = (pods + additional) * pool
    return {"client_limit": limit - reserve, "demand": demand, "headroom": limit - reserve - demand}


def plan_review(plan):
    flags = []
    for item in plan["resource_changes"]:
        actions = item["change"]["actions"]
        if "delete" in actions:
            flags.append([item["address"], " -> ".join(actions)])
    return {"deletions": flags, "review": len(flags)}


def error_window(codes, threshold=2):
    bad = [i for i, code in enumerate(codes) if code != 200]
    return {"requests": len(codes), "errors": len(bad),
            "success_pct": round((len(codes) - len(bad)) * 100 / len(codes), 2),
            "first_bad_s": bad[0] if bad else None,
            "alert_s": next((i for i in range(threshold - 1, len(codes))
                             if all(c != 200 for c in codes[i-threshold+1:i+1])), None)}


def shutdown(prestop, grace, last_arrival=4, duration=6):
    # Model: new requests accepted through preStop, then graceful finish until grace.
    if last_arrival >= prestop:
        return "refused"
    return "cut" if last_arrival + duration > grace else "finished"


def dispatch(n, args):
    if n == "08":
        return {"early": rollout(True), "gated": rollout(False)}
    if n == "09":
        return {"short_wait": shutdown(2, 12), "short_grace": shutdown(5, 8),
                "candidate": shutdown(5, args.grace)}
    if n == "10":
        # Two nodes, four initially ready pods. Eviction API vs loss of one node.
        return {"before": 4, "evictions_allowed": max(0, 4 - args.minimum),
                "lost_node_packed": 4 - 4, "lost_node_spread": 4 - 2}
    if n == "11":
        # Last new arrival at t=4, final response at t=10.
        def route(exit_time):
            if exit_time <= 4:
                return "503"
            return "502" if exit_time < 10 else "200"
        return {"exit_3s": route(3), "exit_7s": route(7), "candidate": route(args.grace)}
    if n == "12":
        return {"steady": capacity(4, args.pool), "rollout": capacity(4, args.pool, 1),
                "terminating": capacity(4, args.pool, 2), "smaller_pool": capacity(4, 7, 2)}
    if n == "13":
        return migration()
    if n == "14":
        # One sample per second. Three consecutive successes confirm recovery.
        probes = args.probes
        failed = probes.find("-")
        recovered = probes.find("+++", failed) if failed >= 0 else -1
        return {"probes": probes, "bad_samples": probes.count("-"),
                "first_failure_s": failed if failed >= 0 else None,
                "stable_start_s": recovered if recovered >= 0 else None,
                "window_s": recovered - failed if recovered >= 0 else None}
    if n == "15":
        def attempts(backoffs):
            used, calls = 0, 0
            for delay in backoffs:
                if used + delay + 200 > args.deadline:
                    break
                used, calls = used + delay + 200, calls + 1
            return {"calls": calls, "spent_ms": used}
        return {"unbounded_by_deadline_ms": 3*200 + 50 + 100,
                "bounded": attempts([0, 50, 100]), "new_key": replay(False), "same_key": replay(True)}
    if n == "16":
        target = math.ceil(4 * 90 / 60)
        return {"desired": target, "steady": capacity(4, args.pool), "scaled": capacity(target, args.pool),
                "one_extra": capacity(target, args.pool, 1), "pool_ceiling_with_surge": 45 // (target+1)}
    if n == "17":
        # Deliberately deterministic traffic split, not Cloud Run's routing algorithm.
        sample = ["v2" if i < args.percent else "v1" for i in range(100)]
        errors = [v == "v2" and i % 5 == 0 for i, v in enumerate(sample)]
        after = (["v1"] * len(sample)) if any(errors) else sample
        return {"v2_requests": sample.count("v2"), "all_error_pct": 100*sum(errors)/len(sample),
                "v2_error_pct": 100*sum(errors)/sample.count("v2"),
                "rollback_v1_requests": after.count("v1")}
    if n == "18":
        return plan_review(json.loads(Path(__file__).with_name("plan.example.json").read_text(encoding="utf-8")))
    if n == "19":
        # Synthetic grant propagation. A valid old identity overlaps the new one.
        def gaps(revoke_at):
            return [t for t in range(args.propagation + 2) if not (t < revoke_at or t >= args.propagation)]
        return {"revoke_first": gaps(0), "fixed_wait": gaps(3), "verify_first": gaps(args.propagation + 1)}
    if n == "20":
        return error_window([200, 200, 503, 200, 503, 503, 200, 200, 200, 200], args.threshold)
    if n == "21":
        bad, restored = rollout(True), rollout(False)
        return {"before_fix": error_window([r[0] for r in bad], args.threshold), "bad_replay": replay(False),
                "after_fix": error_window([r[0] for r in restored], args.threshold), "fixed_replay": replay(True),
                "correct_reads": sum(body.endswith(":42") for _, body in restored)}
    raise ValueError(n)


def parse_args(argv=None):
    lessons = ["%02d" % i for i in range(8, 22)]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lesson", choices=lessons + ["all"])
    parser.add_argument("--pool", type=int, default=10, help="connections per pod for 12 and 16")
    parser.add_argument("--grace", type=int, default=12, help="shutdown budget in seconds (09, 11)")
    parser.add_argument("--minimum", type=int, default=3, choices=range(5), help="PDB minAvailable (10)")
    parser.add_argument("--probes", default="++--+-+++", help="one +/- per second (14)")
    parser.add_argument("--deadline", type=int, default=600, help="deadline in ms (15)")
    parser.add_argument("--percent", type=int, default=10, help="v2 share, multiples of 5 (17)")
    parser.add_argument("--propagation", type=int, default=3, help="synthetic IAM delay (19)")
    parser.add_argument("--threshold", type=int, default=2, help="consecutive errors before alert (20, 21)")
    args = parser.parse_args(argv)
    if min(args.pool, args.grace, args.deadline, args.threshold) < 1:
        parser.error("pool, grace, deadline and threshold must be positive")
    if args.percent not in range(5, 101, 5) or not 0 <= args.propagation <= 60:
        parser.error("percent must be 5..100 in steps of 5, propagation must be 0..60")
    if not args.probes or set(args.probes) - set("+-"):
        parser.error("probes requires a nonempty sequence of + or -")
    return args


def main():
    args = parse_args()
    lessons = ["%02d" % i for i in range(8, 22)]
    for n in lessons if args.lesson == "all" else [args.lesson]:
        print(n, json.dumps(dispatch(n, args), ensure_ascii=False))


if __name__ == "__main__":
    main()
