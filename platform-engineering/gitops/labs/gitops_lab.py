"""Offline release preflight. No cluster credentials, no deployment."""
import argparse
from hashlib import sha256


def digest(content):
    return "sha256:" + sha256(content).hexdigest()


def promote(tested, approved, candidate):
    return bool(tested) and tested == approved == candidate


def preview(targets, observed, desired):
    return [name for name in targets if observed.get(name) != desired]


def gate(samples, errors, *, threshold=0.03, minimum=50):
    if not 0 <= errors <= samples:
        raise ValueError("invalid counts")
    if samples < minimum:
        return "pause"
    return "abort" if errors / samples > threshold else "advance"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["image", "sync", "canary"])
    parser.add_argument("value", type=int)
    parser.add_argument("--errors", type=int, help="canary 실패 건수 / failed candidate requests")
    args = parser.parse_args()
    if args.errors is not None and (args.mode != "canary" or not 0 <= args.errors <= args.value):
        parser.error("canary 실패 건수 범위 / use 0 <= --errors <= candidate count with canary")
    v = args.value
    if v < 0:
        parser.error("nonnegative value required")
    if args.mode == "image":
        approved = digest(b"bookstore:build-1")
        candidate = digest(f"bookstore:build-{v}".encode())
        print("tag=v2 decision=" + ("allow" if promote(approved, approved, candidate) else "hold"))
    elif args.mode == "sync":
        observed = {"east": "v2", "west": "v1", "test": "v1"}
        targets = ["east", "west"][:v]
        changes = preview(targets, observed, "v2")
        print(f"targets={len(targets)} change={','.join(changes) or '-'} test={observed['test']}")
    else:
        errors = v // 20 if args.errors is None else args.errors
        print(f"candidate={v} errors={errors} decision={gate(v, errors)}")


if __name__ == "__main__":
    main()
