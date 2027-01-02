"""A small hand-written policy for lesson 10. Try writing propose() yourself."""
from agent import Action, run
from lab import trace
from workshop import ISSUES, Refused, Workshop


def propose(source, failure):
    # Hypothesis: direction and threshold are correct; equality is wrong.
    current = source.split()[-2]
    direction = current.rstrip("=")
    if direction not in (">", "<") or failure["actual"] == failure["expected"]:
        raise Refused("needs-human")
    return direction + ("=" if failure["expected"] else "")


def make_policy(symbol):
    def choose(events):
        if not events or events[-1].action.name == "patch":
            return Action("run_tests", {})
        last = events[-1]
        if last.action.name == "run_tests":
            if not last.result["failures"] or len(events) > 1:
                raise Refused("needs-human")
            return Action("search", {"query": symbol})
        if last.action.name == "search":
            if len(last.result) != 1:
                raise Refused("ambiguous")
            return Action("read_file", {"path": last.result[0]})
        source = last.result
        new = propose(source, events[0].result["failures"][0])
        return Action("patch", {"path": last.action.args["path"],
                                "old": source.split()[-2], "new": new})
    return choose


if __name__ == "__main__":
    for key, issue in ISSUES.items():
        with Workshop(issue, approved=True) as repo:
            events, status = run(repo, make_policy(issue.symbol), limit=5)
            if key == "stock":
                trace(events, status)
                print(repo.diff().rstrip())
            print(f"{key} {status}")
            if status != "verified":
                raise SystemExit(1)
