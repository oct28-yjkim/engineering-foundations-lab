#!/usr/bin/env python3
"""강의 문서의 ```bash 블록을 순서대로 실행해 오류가 없는지 확인합니다.

저장소 루트에서: python3 ai-mlops/dl-systems/labs/check_lessons.py
"""
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BLOCK = re.compile(r"```bash\n(.*?)```", re.S)

failed = 0
for md in sorted((HERE.parent / "lessons").glob("*.md")):
    for i, code in enumerate(BLOCK.findall(md.read_text(encoding="utf-8")), 1):
        script = f"source {HERE / 'env.sh'}\nset -e\n{code}"
        r = subprocess.run(["bash", "-c", script], cwd=ROOT, capture_output=True, text=True)
        ok = r.returncode == 0 and "Traceback" not in r.stderr
        print(f"{'OK  ' if ok else 'FAIL'} {md.name} 블록 {i}")
        if not ok:
            failed += 1
            print(r.stdout[-500:], r.stderr[-500:], sep="\n")
print(f"실패 {failed}개")
sys.exit(1 if failed else 0)
