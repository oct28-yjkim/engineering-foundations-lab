"""Small, deterministic capacity checks. CPU in millicores, memory in MiB."""
import argparse
from math import ceil


def placement(nodes, cpu, memory, zone):
    """nodes: name -> (unreserved CPU, unreserved memory, zone)."""
    result = {}
    for name, (free, ram, location) in nodes.items():
        failures = []
        if free < cpu:
            failures.append("cpu")
        if ram < memory:
            failures.append("memory")
        if location != zone:
            failures.append("zone")
        result[name] = "+".join(failures) or "fit"
    return result


def capacity(current, average, target, slots, ceiling=10):
    desired = min(ceiling, max(1, ceil(current * average / target)))
    missing = max(0, desired - current - slots)
    return desired, missing


def drain(healthy, minimum, spare, on_node=2):
    # Serial eviction. Each replacement must be Ready before the next step.
    moved = 0
    while moved < on_node and healthy > minimum and spare > 0:
        moved += 1
        spare -= 1
    return moved, on_node - moved


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["fit", "scale", "drain"])
    parser.add_argument("value", type=int)
    args = parser.parse_args()
    v = args.value
    if v < 0 or (args.mode == "fit" and v == 0):
        parser.error("use a nonnegative value and a positive CPU request")
    if args.mode == "fit":
        nodes = {"a": (600, 1024, "east"), "b": (1200, 512, "west")}
        report = placement(nodes, v, 768, "east")
        print(" ".join(f"{k}={s}" for k, s in report.items()))
    elif args.mode == "scale":
        desired, missing = capacity(4, 90, 60, v)
        print(f"desired={desired} unscheduled={missing}")
    else:
        moved, left = drain(4, 3, v)
        print(f"moved={moved} remaining={left}")


if __name__ == "__main__":
    main()
