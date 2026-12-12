"""Inspect a NIC, or run an explicit IPv4 TSO test on a dedicated bench link."""

import argparse
import csv
import json
import os
import re
import signal
import subprocess
import sys

LOCAL = "198.18.0.1"
PEER = "198.18.0.2"
FEATURE = "tx-tcp-segmentation"
SIZE = 2**30


def run(*args, timeout=10):
    return subprocess.check_output(args, text=True, timeout=timeout)


def features(device):
    result = {}
    for line in run("ethtool", "-k", device).splitlines():
        key, _, value = line.strip().partition(": ")
        if value.startswith(("on", "off")):
            result[key] = value
    return result


def check_link(device):
    for family in ("-4", "-6"):
        defaults = json.loads(run("ip", "-j", family, "route", "show", "default"))
        if any(path.get("dev") == device
               for row in defaults for path in [row, *row.get("nexthops", [])]):
            raise ValueError("refusing a default-route device")
    route, = json.loads(run("ip", "-j", "-4", "route", "get", PEER))
    if route.get("dev") != device or route.get("prefsrc") != LOCAL or "gateway" in route:
        raise ValueError(f"expected direct {LOCAL} -> {PEER} over {device}")
    addresses, = json.loads(run("ip", "-j", "-4", "addr", "show", "dev", device))
    if [a["local"] for a in addresses["addr_info"]] != [LOCAL]:
        raise ValueError("expected one dedicated IPv4 address")


def cpu_ticks():
    with open("/proc/stat", encoding="ascii") as src:
        fields = src.readline().split()
    return sum(int(fields[i]) for i in (1, 2, 3, 6, 7))  # user, nice, system, irq, softirq


def transfer():
    start = cpu_ticks()
    raw = run("iperf3", "-4", "-B", LOCAL, "-c", PEER, "-n", str(SIZE), "-J", timeout=45)
    cost = (cpu_ticks() - start) / os.sysconf("SC_CLK_TCK")
    data = json.loads(raw)
    if "error" in data:
        raise ValueError(data["error"])
    received = data["end"]["sum_received"]
    if received["bytes"] != SIZE or received["seconds"] <= 0 or cost <= 0:
        raise ValueError("incomplete transfer or insufficient timer resolution")
    return received["bytes"], received["seconds"], cost


def set_mode(device, mode):
    run("sudo", "-n", "ethtool", "-K", device, FEATURE, mode)


def stop(_signum, _frame):
    raise KeyboardInterrupt


def experiment(device, before):
    original = before.get(FEATURE)
    if original not in ("on", "off"):
        raise ValueError(f"{FEATURE} unavailable, fixed or pending")
    check_link(device)
    print(f"Original {FEATURE}={original}. Recovery command if interrupted:", file=sys.stderr)
    print(f"sudo ethtool -K {device} {FEATURE} {original}", file=sys.stderr)
    for sig in (signal.SIGHUP, signal.SIGTERM):
        signal.signal(sig, stop)
    output = csv.writer(sys.stdout)
    output.writerow(["mode", "bytes", "seconds", "cpu_s"])
    try:
        for mode in ("off", "on", "on", "off") * 3:
            check_link(device)
            set_mode(device, mode)
            current = features(device)
            if current.get(FEATURE) != mode:
                raise ValueError("requested TSO mode was not applied")
            changed = {key for key in before.keys() | current.keys() if before.get(key) != current.get(key)}
            if changed - {FEATURE, "tcp-segmentation-offload"}:
                raise ValueError(f"other features also changed: {sorted(changed)}")
            result = transfer()
            if features(device) != current:
                raise ValueError("offload settings changed during test")
            output.writerow([mode, *result])
            sys.stdout.flush()
    finally:
        set_mode(device, original)
        if features(device) != before:
            raise ValueError("recovery mismatch: inspect ethtool -k before continuing")
        print("Verified original NIC feature settings.", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("device")
    parser.add_argument("--dedicated-test-link", action="store_true",
                        help="temporarily toggle IPv4 TSO and transfer 12 GiB over the isolated bench")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,14}", args.device):
        parser.error("expected a simple interface name")
    try:
        before = features(args.device)
        if args.dedicated_test_link:
            experiment(args.device, before)
        else:
            print(f"{FEATURE}={before.get(FEATURE, 'unsupported')} (read only)")
    except (OSError, ValueError, KeyError, subprocess.SubprocessError, KeyboardInterrupt) as exc:
        parser.error(str(exc) or "interrupted")


if __name__ == "__main__":
    main()
