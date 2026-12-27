"""One bookstore release, three stages. Standard library only, no network."""
import argparse
import itertools
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from bookstore import ai, git, identity, kube, portal

OPTIONS = {
    "access": ("retry", "stop", "deny"),
    "size": ("medium", "small"),
    "slots": (2, 1, 0),
    "health": ("ok", "fail", "short", "drift"),
    "policy": ("normal", "budget", "revoked"),
}
DEFAULTS = {k: values[0] for k, values in OPTIONS.items()}
STAGES = ("apply", "deploy", "serve")


def open_store(path=":memory:"):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS runs (
            id TEXT PRIMARY KEY, config TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS artifacts (
            run TEXT REFERENCES runs(id), kind TEXT, body TEXT NOT NULL,
            PRIMARY KEY(run,kind)
        );
        CREATE TABLE IF NOT EXISTS stages (
            run TEXT REFERENCES runs(id), step TEXT, result TEXT NOT NULL,
            PRIMARY KEY(run,step)
        );
        CREATE TABLE IF NOT EXISTS charges (
            run TEXT REFERENCES runs(id), team TEXT, request TEXT, attempt TEXT, cost INTEGER NOT NULL,
            PRIMARY KEY(run,team,request,attempt)
        );
    """)
    return db


def encode(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"))


def put(db, run, kind, obj):
    db.execute("INSERT INTO artifacts VALUES(?,?,?)", (run, kind, encode(obj)))


def read(db, run, kind):
    row = db.execute("SELECT body FROM artifacts WHERE run=? AND kind=?", (run, kind)).fetchone()
    return json.loads(row[0]) if row else None


def apply(db, run, cfg):
    target = "orders" if cfg["access"] == "deny" else "books"
    spec = portal.render("books", "catalog", cfg["size"])
    name = spec["deployment"]["name"]
    result = dict(name=name, namespace=target, writes=[], replicas=0)
    if target != spec["deployment"]["namespace"] or not identity.allowed(
            "delivery", target, "patch", "deployments"):
        return dict(result, status="denied")
    # Simulate a worker losing its response. Reconstruct state from stored rows on retry.
    for i in range(1 if cfg["access"] == "stop" else 3):
        state = {(name, k): read(db, run, k) for k in spec}
        changed = portal.provision(state, spec, interrupt=(i == 0))
        for kind in changed:
            put(db, run, kind, state[name, kind])
        result["writes"].append(changed)
    deployment = read(db, run, "deployment")
    if not deployment:
        return dict(result, status="partial")
    plan = dict(service=deployment, revision="v2", models=["primary", "backup"])
    put(db, run, "approval", {"digest": git.digest(encode(plan).encode())})
    put(db, run, "plan", plan)
    return dict(result, status="ready", replicas=deployment["replicas"])


def deploy(db, run, cfg):
    plan = read(db, run, "plan")
    if not plan:
        return {"status": "blocked", "reason": "apply"}
    actual = git.digest(encode(plan).encode())
    approved = (read(db, run, "approval") or {}).get("digest")
    candidate = git.digest(b"unapproved build") if cfg["health"] == "drift" else actual
    replicas = plan["service"]["replicas"]
    desired, missing = kube.capacity(replicas, 90, 60, cfg["slots"])
    targets = {"east": "v1", "west": "v1"}
    result = dict(replicas=replicas, desired=desired, missing=missing, slots=cfg["slots"],
                  candidate=candidate, approved=approved, samples=0, errors=0, versions=targets)
    if not git.promote(actual, approved, candidate):
        return dict(result, status="mismatch")
    if missing:
        return dict(result, status="capacity")
    samples, errors = {"ok": (100, 1), "fail": (100, 5), "short": (49, 0)}[cfg["health"]]
    verdict = git.gate(samples, errors)
    result.update(samples=samples, errors=errors, status=verdict)
    targets["east"] = "v2-canary"
    if verdict == "abort":
        targets["east"] = "v1"
    if verdict == "advance":
        for zone in git.preview(["east", "west"], targets, plan["revision"]):
            targets[zone] = plan["revision"]
        put(db, run, "release", dict(name=plan["service"]["name"], digest=actual,
                                     versions=targets, replicas=desired, models=plan["models"]))
    return result


def serve(db, run, cfg):
    release = read(db, run, "release")
    result = dict(calls=0, events=0, billed=0, rows=0)
    if not release or release["versions"]["west"] != "v2":
        return dict(result, status="blocked", reason="deploy")
    plan = read(db, run, "plan")
    if (not plan or git.digest(encode(plan).encode()) != release["digest"]
            or release["digest"] != (read(db, run, "approval") or {}).get("digest")
            or release["name"] != plan["service"]["name"] or release["models"] != plan["models"]):
        raise ValueError("release does not match the approved plan")
    team = plan["service"]["namespace"]
    budget = 5 if cfg["policy"] == "budget" else 6
    minute = 7 if cfg["policy"] == "revoked" else 4
    _, usable = identity.session(minute, blocked=7)
    result.update(minute=minute, budget=budget, version=release["versions"]["west"],
                  service=release["name"], digest=release["digest"])
    if not usable:
        return dict(result, status="revoked")
    prices = {"backup": 6, "external": 1}
    model = ai.route(release["models"], set(prices), prices, budget)
    if model == "hold":
        return dict(result, status="budget")
    # A billable attempt at t=4, then two deliveries of its invoice at t=8.
    event = (team, run, "backup-1", prices[model])
    events = [event, event]
    for item in events:
        db.execute("INSERT INTO charges VALUES(?,?,?,?,?) ON CONFLICT DO NOTHING", (run, *item))
    rows, billed = db.execute("SELECT COUNT(*), SUM(cost) FROM charges WHERE run=?", (run,)).fetchone()
    if ai.settle(events)[team] != billed or rows != 1:
        raise ValueError("ledger mismatch")
    put(db, run, "receipt", dict(request=run, version=release["versions"]["west"], model=model,
                                  attempt=event[2], team=team, charged=billed, received_minute=8))
    return dict(result, status="settled", calls=1, model=model, events=len(events),
                rows=rows, billed=billed, remaining=budget-billed)


def snapshot(db, run):
    row = db.execute("SELECT config FROM runs WHERE id=?", (run,)).fetchone()
    if row is None:
        raise ValueError("unknown run, start with apply")
    result = {"id": run, "config": json.loads(row[0])}
    for key, sql in [
        ("stages", "SELECT step, result FROM stages WHERE run=?"),
        ("artifacts", "SELECT kind, body FROM artifacts WHERE run=?"),
    ]:
        result[key] = {k: json.loads(v) for k, v in db.execute(sql, (run,))}
    return result


def execute(db, run, action="all", **options):
    if not run or len(run) > 80:
        raise ValueError("run ID must be 1 to 80 characters")
    for key, value in options.items():
        if key not in OPTIONS or value not in OPTIONS[key]:
            raise ValueError("invalid condition: " + key)
    if action in ("all", "apply"):
        with db:
            cfg = dict(DEFAULTS, **options)
            db.execute("INSERT INTO runs VALUES(?,?) ON CONFLICT DO NOTHING", (run, encode(cfg)))
    for step in STAGES if action == "all" else [action]:
        with db:
            db.execute("BEGIN IMMEDIATE")
            previous = snapshot(db, run)
            cfg = previous["config"]
            if any(cfg[k] != v for k, v in options.items()):
                raise ValueError("conditions changed, choose a new --run ID")
            if step == "show" or step in previous["stages"]:
                continue
            index = STAGES.index(step)
            if index and STAGES[index - 1] not in previous["stages"]:
                raise ValueError("run " + STAGES[index - 1] + " first")
            outcome = {"apply": apply, "deploy": deploy, "serve": serve}[step](db, run, cfg)
            db.execute("INSERT INTO stages VALUES(?,?,?)", (run, step, encode(outcome)))
    return snapshot(db, run)


def scenarios():
    """Render results from the same engine for static hosting, without a second JS ruleset."""
    with closing(open_store()) as db:
        for values in itertools.product(*OPTIONS.values()):
            key = "-".join(map(str, values))
            yield execute(db, key, **dict(zip(OPTIONS, values)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", choices=["all", *STAGES, "show", "examples"], default="all")
    parser.add_argument("--db", type=Path, help="SQLite lab database. Use one file for all stages.")
    parser.add_argument("--run", default="books-42")
    for k, values in OPTIONS.items():
        parser.add_argument("--" + k, type=type(values[0]), choices=values)
    args = parser.parse_args()
    if args.action == "examples":
        print(encode(list(scenarios())))
        return
    if not args.db and args.action != "all":
        parser.error("use --db with individual stages")
    if args.db:
        args.db.parent.mkdir(parents=True, exist_ok=True)
    conditions = {k: vars(args)[k] for k in OPTIONS if vars(args)[k] is not None}
    with closing(open_store(args.db or ":memory:")) as db:
        try:
            print(json.dumps(execute(db, args.run, args.action, **conditions), indent=2))
        except ValueError as exc:
            parser.error(str(exc))


if __name__ == "__main__":
    main()
