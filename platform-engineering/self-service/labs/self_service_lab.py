"""Generate a catalog record and preview an idempotent provisioning request."""
import argparse
import json
import re
from statistics import median


def render(team, name, size):
    if team not in {"books", "orders"} or not re.fullmatch("[a-z][a-z0-9-]{0,30}[a-z0-9]", name):
        raise ValueError("invalid team or service")
    sizes = {"small": 1, "medium": 3}
    if size not in sizes:
        raise ValueError("size outside catalog")
    key = f"{team}-{name}"
    return {
        "component": {"apiVersion": "backstage.io/v1alpha1", "kind": "Component",
                      "metadata": {"name": key}, "spec": {"type": "service", "lifecycle": "experimental",
                                                            "owner": f"group:default/{team}"}},
        "deployment": {"namespace": team, "name": key, "replicas": sizes[size]},
    }


def provision(state, spec, interrupt=False):
    """A simulated loss of the response after the first successful write."""
    actions = []
    key = spec["deployment"]["name"]
    for resource in ["component", "deployment"]:
        if state.get((key, resource)) != spec[resource]:
            state[key, resource] = spec[resource]
            actions.append(resource)
            if interrupt:
                break
    return actions


def onboarding(durations):
    completed = [d for d in durations if d is not None]
    return len(completed), median(completed) if completed else None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("case", choices=["template", "retry", "latency"])
    p.add_argument("option", nargs="?", default="small")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if a.case == "template":
        try:
            s = render("books", "catalog", a.option)
        except ValueError as err:
            print(f"rejected={err}")
            return
        if a.json:
            print(json.dumps(s, indent=2))
        else:
            print("name=books-catalog replicas=" + str(s["deployment"]["replicas"]))
    elif a.case == "retry":
        state = {}
        spec = render("books", "catalog", "small")
        steps = [provision(state, spec, n == 0) for n in range(3)]
        print("writes=" + ",".join(str(len(x)) for x in steps) + f" resources={len(state)}")
    else:
        data = [8, 10, 12, None, None] if a.option == "after" else [20, 25, 30, 35, 40]
        done, mid = onboarding(data)
        print(f"completed={done}/{len(data)} median_min={mid}")


if __name__ == "__main__":
    main()
