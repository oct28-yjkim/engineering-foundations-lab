"""Synthetic AI request ledger. No API keys, actual prices or network access."""
import argparse
from collections import defaultdict


def route(allowed, available, prices, budget):
    for model in allowed:
        if model in available and model in prices and 0 <= prices[model] <= budget:
            return model
    return "hold"


def settle(events):
    # One logical request can have several billable provider attempts.
    seen, totals = {}, defaultdict(int)
    for team, request, attempt, cost in events:
        key = team, request, attempt
        if cost < 0:
            raise ValueError("negative cost")
        if key in seen and seen[key] != cost:
            raise ValueError("conflicting charge")
        if key not in seen:
            totals[team] += cost
            seen[key] = cost
    return dict(totals)


def join(trace, required):
    by_request = defaultdict(set)
    for request, team, span in trace:
        by_request[team, request].add(span)
    return {key: sorted(required - actual) for key, actual in by_request.items()}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("case", choices=["fallback", "bill", "trace"])
    p.add_argument("value", type=int, choices=range(11))
    a = p.parse_args()
    if a.case == "fallback":
        model = route(["primary", "backup"], {"backup", "external"}, {"backup": 6, "external": 1}, a.value)
        print(f"choice={model}")
    elif a.case == "bill":
        events = [("books", "42", "a", 2), ("books", "42", "b", 6), ("help", "42", "a", 3)]
        events.extend([events[1]] * a.value)
        bills = settle(events)
        print(f"events={len(events)} books={bills['books']} help={bills['help']}")
    else:
        trace = [("42", "books", "gateway"), ("42", "books", "model"), ("42", "help", "tool")]
        if a.value:
            trace.append(("42", "books", "tool"))
        missing = join(trace, {"gateway", "model", "tool"})
        print("books_missing=" + (",".join(missing["books", "42"]) or "-"))


if __name__ == "__main__":
    main()
