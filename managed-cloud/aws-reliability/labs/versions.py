"""Replay notifications against two revisions of a CSV, without S3 credentials."""
import argparse
import csv
import io
from urllib.parse import unquote_plus

KEY = "daily/order totals.csv"
FILES = {
    (KEY, "v1"): "id,won\n1,3000\n2,5000\n3,10000\n",
    (KEY, "v2"): "id,won\n1,3000\n2,5000\n3,13000\n",
}
LATEST = {KEY: "v2"}


def process(event, pin, outputs):
    key = unquote_plus(event["key"])
    version = event.get("versionId") if pin else LATEST[key]
    if version in (None, "", "null"):
        raise ValueError("a non-null versionId is required")
    rows = csv.DictReader(io.StringIO(FILES[key, version]))
    total = sum(int(r["won"]) for r in rows)
    target = ("shop", key, version, "sum-1")
    if target in outputs:
        if outputs[target] != total:
            raise ValueError("conflicting result")
        return version, total, "reuse"
    outputs[target] = total
    return version, total, "write"


def replay(pin):
    outputs = {}
    for rev in ("v2", "v1", "v1"):
        event = {"key": "daily%2Forder+totals.csv", "versionId": rev}
        version, total, action = process(event, pin, outputs)
        print(f"event={rev} read={version} won={total} result={action}")
    print(f"reports={len(outputs)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pin", action="store_true")
    replay(parser.parse_args().pin)
