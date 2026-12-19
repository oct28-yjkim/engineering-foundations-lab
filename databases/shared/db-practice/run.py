"""Run one lesson or all lessons from the repository root."""

import argparse
import importlib
import sys
import time

from common import Lab

COURSES = ("model", "du", "pg", "my", "ch", "ne", "os", "qd", "su")


def main():
    if not __debug__:
        sys.exit("Run without -O so every assertion is enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("course", choices=(*COURSES, "all"))
    args = parser.parse_args()
    for name in COURSES if args.course == "all" else [args.course]:
        t = time.monotonic()
        print("BEGIN", name, flush=True)
        lesson = importlib.import_module("lesson_" + name)
        if name in ("model", "du"):
            lesson.run()
        else:
            with Lab() as lab:
                lesson.run(lab)
        print("PASS", name, round(time.monotonic() - t, 2), "s", flush=True)


if __name__ == "__main__":
    main()
