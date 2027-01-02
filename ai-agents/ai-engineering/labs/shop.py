"""Run a single bookshop experiment. No network, secrets or model required."""
import argparse
import json
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from booking import ORDER, initialize, loop, reserve, resume, state
from policy import NOTES, chunks, grade, rank, select_context, validate


def run(case):
    if case == "syntax":
        for raw in ('{"order":42,}', '{"order":42,"sale":true}',
                    '{"order":42,"sale":true,"qty":true}'):
            print(raw, validate(raw))
    elif case == "business":
        for qty in [0, 3, 2]:
            obj = {"order": 42, "sale": True, "qty": qty}
            print(f"qty={qty} result={validate(json.dumps(obj))}")
    elif case in ("recent", "priority", "tight"):
        budget = 6 if case == "tight" else 8
        notes = select_context(budget, case != "recent")
        used = sum(NOTES[n][1] for n in notes)
        print(f"used={used}/{budget} notes={','.join(notes)}")
        print(f"policy={'known' if 'sale' in notes else 'ask'} stock={'live' if 'live' in notes else 'check'}")
    elif case in ("fixed", "clause"):
        for index, part in enumerate(chunks(4 if case == "fixed" else None), 1):
            complete = {"행사", "3일"}.issubset(part.split())
            print(f"{index} {part} | evidence={int(complete)}")
    elif case in ("rank", "narrow"):
        k = 2 if case == "rank" else 1
        print("before", *rank(k))
        print("after", *rank(k, True))
    elif case in ("ranking", "citations"):
        if case == "ranking":
            rows = [(rank(1), 7, "P1"), (rank(2), 3, "P2"), (rank(2, True), 3, "P2")]
        else:
            rows = [(["P1", "P3"], 3, "P3"), (["P2", "P3"], 3, "P2")]
        for ids, days, cited in rows:
            hit, rr, support, ok = grade(ids, days, cited)
            print(f"{','.join(ids)} days={days} cite={cited} hit={hit} RR={rr:.2f} support={support} correct={ok}")
    elif case in ("lookup", "stop"):
        if case == "lookup":
            for city in ("seoul", "busan"):
                result, calls = loop(ORDER._replace(city=city), ["lookup", "finish"])
                print(f"{city} result={result} calls={calls}")
        else:
            for plan in (["finish"], ["lookup"] * 3, ["reserve"]):
                result, calls = loop(ORDER, plan)
                print(f"{plan[0]} result={result} calls={calls}")
    elif case in ("approval", "change"):
        with closing(sqlite3.connect(":memory:")) as db:
            initialize(db)
            print(reserve(db, ORDER, None), state(db))
            proposal = ORDER if case == "approval" else ORDER._replace(qty=6)
            print(reserve(db, proposal, ORDER), state(db))
    elif case in ("new-key", "reopen"):
        with tempfile.TemporaryDirectory() as tmp:
            before, result, after = resume(Path(tmp) / "shop.db", case == "reopen")
            print("reply-lost", before)
            print(result, after)


CASES = ["syntax", "business", "recent", "priority", "tight", "fixed", "clause",
         "rank", "narrow", "ranking", "citations", "lookup", "stop",
         "approval", "change", "new-key", "reopen"]

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES + ["all"])
    case = parser.parse_args().case
    for selected in CASES if case == "all" else [case]:
        run(selected)
