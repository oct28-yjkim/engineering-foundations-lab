"""Run from the repository root. All changes live in a temporary directory."""
import argparse
import json
import sys

from agent import Action, TOOLS, context, execute, run, scripted
from local_model import decode, local_policy
from review import gate, handoff, second_opinion
from workshop import ISSUES, OPS, Refused, Workshop


def score(report):
    return f"{report['passed']}/{report['total']}"


def trace(events, status):
    for n, event in enumerate(events, 1):
        a, result = event.action, event.result
        if a.name == "run_tests":
            info = f"boundary={score(result)}"
            if "review" in result:
                suite = result["review"]
                info += f" suite={score(suite)}"
                if suite["failures"]:
                    info += f" missed={suite['failures'][0]['x']}"
        elif a.name == "patch":
            info = f"{a.args['old']} to {a.args['new']}"
        elif a.name == "read_file":
            info = result.splitlines()[-1].strip()
        else:
            info = ",".join(result) or "no matches"
        print(n, a.name, info)
    print(f"status={status} steps={len(events)}")


def attempt(repo, action):
    try:
        execute(repo, action)
    except Refused as exc:
        print(f"{action.name} refused={exc} edits={repo.edits}")
    else:
        print(f"{action.name} allowed edits={repo.edits}")


def evaluate():
    # Fixed policies, not samples of a model. Stock is the reader's exercise.
    for label, proposals in [("equal", ["=="] * 3), ("inclusive", [">="] * 3),
                             ("per-rule", [">=", "<=", ">"])]:
        boundary = solved = steps = rejected = 0
        for key, op in zip(("shipping", "returns", "coupon"), proposals, strict=True):
            with Workshop(ISSUES[key], approved=True) as repo:
                events, status = run(repo, scripted(repo.issue, [op]), limit=5)
                tested = events and events[-1].action.name == "run_tests" and repo.edits
                if tested:
                    boundary += int(not events[-1].result["failures"])
                rejected += int(status == "comparison")
                solved += int(status == "verified")
                steps += len(events)
        print(f"{label} boundary={boundary}/3 resolved={solved}/3 rejected={rejected} steps={steps}")


def example(args, repo):
    cmd, issue = args.command, repo.issue
    if cmd == "reproduce":
        report = repo.run_tests(review=True)
        print(issue.rule)
        print(f"before={score(report)}", *report["failures"])
    elif cmd == "contract":
        print("tools:", *(t["function"]["name"] for t in TOOLS))
        attempt(repo, Action("search", {"query": issue.symbol}))
        attempt(repo, Action("read_file", {"path": issue.path, "extra": True}))
        attempt(repo, Action("shell", {"command": "echo demo"}))
    elif cmd == "find":
        print(f"matches={repo.search(args.query)}")
        print(repo.read_file(issue.path).rstrip())
    elif cmd == "memory":
        events, _ = run(repo, scripted(issue, args.edit), limit=4)
        messages = context(issue, events, keep=args.keep)
        kept = [m["tool_calls"][0]["function"]["name"] for m in messages if m["role"] == "assistant"]
        print(f"events={len(events)} messages={len(messages)} kept={','.join(kept)}")
    elif cmd == "guard":
        repo.run_tests()
        repo.read_file(issue.path)
        attempt(repo, Action("read_file", {"path": "../private.txt"}))
        attempt(repo, Action("patch", {"path": issue.path, "old": issue.initial, "new": args.edit[0]}))
        if repo.edits:
            print(repo.diff().rstrip())
    elif cmd == "wire":
        call = {"id": "c1", "type": "function",
                "function": {"name": "search", "arguments": json.dumps({"query": issue.symbol})}}
        for calls in [[call], [], [call, call]]:
            try:
                a = decode({"choices": [{"message": {"tool_calls": calls}}]})
                print(f"calls={len(calls)} id={a.call_id} hits={execute(repo, a)}")
            except Refused as exc:
                print(f"calls={len(calls)} refused={exc}")
    elif cmd == "team":
        run(repo, scripted(issue, args.edit), limit=5)
        packet = handoff(repo)
        print(f"handoff={','.join(packet)} suite={score(packet['tests'])}")
        print("reviewer=" + args.vote, "gate=" + gate(repo.verified, args.vote))
    elif cmd == "evaluate":
        evaluate()
    else:
        choose = (local_policy(issue, args.model, args.port) if cmd == "local"
                  else scripted(issue, args.edit))
        events, status = run(repo, choose, args.limit)
        trace(events, status)
        if args.diff and repo.edits:
            print(repo.diff().rstrip())
        if cmd == "local":
            if status != "verified":
                return 1
            if args.reviewer:
                packet = handoff(repo)
                decision = second_opinion(packet, args.reviewer, args.port)
                outcome = gate(repo.verified, decision)
                print("reviewer=" + decision, "gate=" + outcome)
                return int(outcome != "ready")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("reproduce", "contract", "find", "memory", "guard",
                                       "wire", "team", "evaluate", "demo", "local"))
    p.add_argument("--issue", choices=ISSUES, default="shipping")
    p.add_argument("--query", default="free_shipping")
    p.add_argument("--edit", choices=OPS, nargs="+", default=[">="])
    p.add_argument("--limit", type=int, choices=range(1, 9), default=8)
    p.add_argument("--keep", type=int, choices=range(1, 9), default=2)
    p.add_argument("--vote", choices=("accept", "return"), default="accept")
    p.add_argument("--diff", action="store_true")
    p.add_argument("--approve-demo", action="store_true", help="Allow a temporary comparison edit")
    p.add_argument("--model", help="Local model name served by vLLM")
    p.add_argument("--reviewer", help="Optional second local model on the same server")
    p.add_argument("--port", type=int, default=8000)
    args = p.parse_args()
    if args.command == "local" and not args.model:
        p.error("local requires --model")
    if not 1 <= args.port <= 65535:
        p.error("invalid port")
    approved = args.command not in ("guard", "local") or args.approve_demo
    with Workshop(ISSUES[args.issue], approved=approved) as repo:
        try:
            return example(args, repo)
        except Refused as exc:
            print("refused:", exc)
            return 1


if __name__ == "__main__":
    sys.exit(main())
