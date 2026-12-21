"""Render a single offline teaching example. This command never dispatches requests."""
import argparse
import json
from pathlib import Path


def examples():
    return json.loads(Path(__file__).with_name("requests.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    records = examples()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lesson", choices=records)
    print(json.dumps(records[parser.parse_args().lesson], ensure_ascii=False, indent=2))
