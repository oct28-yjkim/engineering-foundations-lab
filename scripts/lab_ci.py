#!/usr/bin/env python3
"""CI 보조: 실행할 코스 고르기(plan)와 결과 합치기(merge). .github/workflows/labs.yml이 호출합니다.

  python3 scripts/lab_ci.py plan --event pull_request --changed changed.txt   # → matrix JSON
  python3 scripts/lab_ci.py plan --event schedule
  python3 scripts/lab_ci.py plan --event workflow_dispatch --courses "databases/duckdb ai-models/cme295"
  python3 scripts/lab_ci.py merge results/ lab-status.json                    # → 요약 Markdown 출력
"""
import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lab.common import courses, load_lab  # noqa: E402

RUNNER_FILES = ("scripts/lab_run.py", "scripts/lab/common.py")


def mode_for(lab, event):
    ci = lab.get("ci", "none")
    if event == "pull_request" and ci == "smoke":
        return "smoke"
    return "smoke" if ci == "smoke" else "full"


def plan(event, changed, picked):
    all_courses = courses()
    labs = {c: load_lab(c) or {} for c in all_courses}
    auto = [c for c in all_courses if labs[c].get("ci") in ("smoke", "full")]
    if picked:
        targets = [c for c in picked if c in labs]
    elif event == "pull_request":
        files = [l.strip() for l in changed if l.strip()]
        if any(f in RUNNER_FILES for f in files):
            targets = auto
        else:
            touched = {"/".join(f.split("/")[:2]) for f in files}
            targets = [c for c in auto if c in touched]
    elif event in ("schedule", "workflow_dispatch"):
        targets = auto
    else:
        targets = []
    include = [{"course": c, "mode": mode_for(labs[c], event), "slug": c.replace("/", "__")} for c in targets]
    return {"include": include}


def merge(src, out):
    reports = []
    for f in sorted(pathlib.Path(src).rglob("result.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        reports += data if isinstance(data, list) else [data]
    pathlib.Path(out).write_text(json.dumps(reports, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = ["| 코스 | 모드 | 결과 |", "| --- | --- | --- |"]
    for r in sorted(reports, key=lambda r: r.get("course", "")):
        lines.append(f"| `{r.get('course')}` | {r.get('mode', '')} | {'통과' if r.get('result') == 'pass' else '실패'} |")
    print("\n".join(lines))
    failed = [r["course"] for r in reports if r.get("result") != "pass"]
    pathlib.Path(out).with_suffix(".failed").write_text("\n".join(failed) + ("\n" if failed else ""), encoding="utf-8")
    passed = [r["course"] for r in reports if r.get("result") == "pass"]
    pathlib.Path(out).with_suffix(".passed").write_text("\n".join(passed) + ("\n" if passed else ""), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--event", required=True)
    p.add_argument("--changed", help="바뀐 파일 목록 파일")
    p.add_argument("--courses", default="")
    m = sub.add_parser("merge")
    m.add_argument("src")
    m.add_argument("out")
    a = ap.parse_args()
    if a.cmd == "plan":
        changed = pathlib.Path(a.changed).read_text(encoding="utf-8").splitlines() if a.changed else []
        print(json.dumps(plan(a.event, changed, a.courses.split()), ensure_ascii=False))
    else:
        merge(a.src, a.out)


if __name__ == "__main__":
    main()
