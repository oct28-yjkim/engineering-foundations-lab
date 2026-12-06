#!/usr/bin/env python3
"""강의 문서의 ```bash 블록을 순서대로 실행해 오류가 없는지 확인합니다.

저장소 루트에서:
    python3 ai-models/cs25/labs/check_lessons.py          # 검사
    python3 ai-models/cs25/labs/check_lessons.py --fill   # TODO-OUT 출력 칸을 실제 출력으로 채움
"""
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BLOCK = re.compile(r"```bash\n(.*?)```", re.S)
MARK = "```text\nTODO-OUT\n```"


def run(code):
    script = f"source {HERE / 'env.sh'}\nset -e\n{code}"
    return subprocess.run(["bash", "-c", script], cwd=ROOT, capture_output=True, text=True)


def fill(md):
    text = md.read_text(encoding="utf-8")
    new = text
    while MARK in new:
        pos = new.index(MARK)
        start = new.rindex("```bash\n", 0, pos) + len("```bash\n")
        code = new[start:new.index("```", start)]
        out = run(code).stdout
        new = new[:pos] + "```text\n" + out + "```" + new[pos + len(MARK):]
    if new != text:
        md.write_text(new, encoding="utf-8")
        print(f"채움 {md.name}")


failed = 0
for md in sorted((HERE.parent / "lessons").glob("*.md")):
    if "--fill" in sys.argv:
        fill(md)
    text = md.read_text(encoding="utf-8")
    if "TODO-OUT" in text:
        print(f"FAIL {md.name}: 채우지 않은 TODO-OUT")
        failed += 1
    for i, code in enumerate(BLOCK.findall(text), 1):
        r = run(code)
        ok = r.returncode == 0 and "Traceback" not in r.stderr
        print(f"{'OK  ' if ok else 'FAIL'} {md.name} 블록 {i}")
        if not ok:
            failed += 1
            print(r.stdout[-500:], r.stderr[-500:], sep="\n")
print(f"실패 {failed}개")
sys.exit(1 if failed else 0)
