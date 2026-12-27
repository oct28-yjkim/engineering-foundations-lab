"""Offline integration checks that reuse the individual course implementations."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for course in ("platform-engineering/self-service", "platform-engineering/kubernetes",
               "platform-engineering/gitops", "identity/workload-identity", "ai-inference/ai-platform"):
    sys.path.insert(0, str(ROOT / course / "labs"))

import ai_platform_lab as ai
import gitops_lab as git
import kubernetes_lab as kube
import self_service_lab as portal
import workload_identity_lab as identity


def onboard(namespace):
    spec = portal.render("books", "catalog", "medium")
    state, writes = {}, []
    if namespace == spec["deployment"]["namespace"] and identity.allowed(
            "delivery", namespace, "patch", "deployments"):
        for attempt in range(3):
            writes.append(len(portal.provision(state, spec, interrupt=attempt == 0)))
    replicas = state.get(("books-catalog", "deployment"), {}).get("replicas")
    return writes, len(state), replicas


def rollout(slots, errors, samples=100):
    observed = {"east": "v2", "west": "v1"}
    _, missing = kube.capacity(4, 90, 60, slots)
    decision = "capacity" if missing else git.gate(samples, errors)
    if decision == "advance":
        for name in git.preview(["east", "west"], observed, "v2"):
            observed[name] = "v2"
    return decision, observed["west"]


def gateway(budget):
    routes, invoices = [], []
    for minute in (4, 7):
        _, usable = identity.session(minute, blocked=7)
        route = ai.route(["primary", "backup"], {"backup"}, {"backup": 6}, budget) if usable else "denied"
        routes.append((minute, route))
        if route == "backup":
            invoices.append(("books", str(minute), "backup-1", 6))
            budget -= 6
    events = invoices * 2  # Redelivery of completed attempts after revocation.
    return routes, len(invoices), len(events), ai.settle(events).get("books", 0)


def check():
    cases = [
        (onboard("orders"), ([], 0, None)),
        (onboard("books"), ([1, 1, 0], 2, 3)),
        (rollout(1, 1), ("capacity", "v1")),
        (rollout(2, 5), ("abort", "v1")),
        (rollout(2, 1), ("advance", "v2")),
        (rollout(2, 0, 49), ("pause", "v1")),
        (gateway(6), ([(4, "backup"), (7, "denied")], 1, 2, 6)),
        (gateway(5), ([(4, "hold"), (7, "denied")], 0, 0, 0)),
    ]
    for actual, expected in cases:
        if actual != expected:
            raise AssertionError(f"{actual} != {expected}")
    print(f"checks={len(cases)} passed")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("case", choices=["portal", "fleet", "gateway", "check"])
    case = p.parse_args().case
    if case == "portal":
        for ns in ["orders", "books"]:
            writes, resources, replicas = onboard(ns)
            line = f"namespace={ns} writes={writes} resources={resources}"
            print(line if replicas is None else line + f" replicas={replicas}")
    elif case == "fleet":
        for slots, errors in [(1, 1), (2, 5), (2, 1)]:
            decision, version = rollout(slots, errors)
            print(f"slots={slots} errors={errors} decision={decision} west={version}")
    elif case == "gateway":
        routes, accepted, events, billed = gateway(6)
        for minute, model in routes:
            print(f"minute={minute} route={model}")
        print(f"accepted={accepted} events={events} billed={billed}")
    else:
        check()


if __name__ == "__main__":
    main()
