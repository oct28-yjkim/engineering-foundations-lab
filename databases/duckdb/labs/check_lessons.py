#!/usr/bin/env python3
"""DuckDB 강의의 ```sql 블록을 실제 DuckDB CLI로 순서대로 실행해 오류가 없는지 확인합니다.

사용법: python3 check_lessons.py [강의 파일...]   (기본: lessons/*.md 전체)
- 강의마다 새 임시 폴더에서 setup.sql로 데이터를 만든 뒤 그 강의의 sql 블록을 차례로 실행합니다.
- 블록 바로 위에 <!-- check: skip --> 가 있으면 건너뛰고(다른 터미널·네트워크가 필요한 블록),
  <!-- check: error --> 가 있으면 오류가 나야 통과입니다(일부러 실패시키는 LAB).
필요: duckdb CLI가 PATH에 있어야 합니다.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BLOCK = re.compile(r"(?:<!--\s*check:\s*(\w+)\s*-->\s*\n)?```sql\n(.*?)```", re.S)


def run(sql, cwd):
    return subprocess.run(["duckdb", "-no-agent", "-bail", "shop.duckdb"], input=sql,
                          capture_output=True, text=True, cwd=cwd)


def check(path):
    work = tempfile.mkdtemp(prefix="duckdb-lab-")
    try:
        with open(os.path.join(HERE, "setup.sql"), encoding="utf-8") as fh:
            r = run(fh.read(), work)
        if r.returncode:
            return [f"setup.sql 실패: {r.stderr.strip()}"]
        failures = []
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        for n, m in enumerate(BLOCK.finditer(text), 1):
            mode, sql = m.group(1), m.group(2)
            if mode == "skip":
                continue
            r = run(sql, work)
            failed = r.returncode != 0 or "Error" in r.stderr
            if mode == "error" and not failed:
                failures.append(f"블록 {n}: 오류가 나야 하는데 성공함")
            elif mode != "error" and failed:
                failures.append(f"블록 {n}: {r.stderr.strip()[:300]}")
        return failures
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(paths):
    paths = paths or sorted(glob.glob(os.path.join(HERE, "..", "lessons", "*.md")))
    bad = 0
    for p in paths:
        failures = check(p)
        print(("FAIL " if failures else "PASS ") + os.path.basename(p))
        for f in failures:
            print("   ", f)
        bad += bool(failures)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    if not shutil.which("duckdb"):
        sys.exit("duckdb CLI를 찾지 못했습니다. labs/README.md의 설치 단계를 먼저 진행하세요.")
    main(sys.argv[1:])
