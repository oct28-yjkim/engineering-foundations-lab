"""Small, dependency-free helpers shared by the lab programs."""
import argparse
import datetime
import json
import math
from pathlib import Path


def bounded(kind, low, high):
    def parse(value):
        result = kind(value)
        if not math.isfinite(result) or not low <= result <= high:
            raise argparse.ArgumentTypeError(f"expected {low}..{high}")
        return result
    return parse


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def emit(value):
    print(json.dumps({"utc": utc(), **value}, ensure_ascii=False, allow_nan=False), flush=True)


def save(path, value):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def percentile(values, quantile):
    """Nearest-rank percentile; no invented value for an empty sample."""
    if not values:
        return None
    return sorted(values)[max(0, math.ceil(len(values) * quantile) - 1)]
