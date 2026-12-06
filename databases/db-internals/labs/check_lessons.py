#!/usr/bin/env python3
"""강의 문서의 ```bash 블록을 순서대로 실행해 오류가 없는지 확인합니다.

저장소 루트에서:
  python3 databases/db-internals/labs/check_lessons.py          # 검사만
  python3 databases/db-internals/labs/check_lessons.py --fill   # bash 바로 뒤 ```text 블록을 실제 출력으로 갱신
"""
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PAIR = re.compile(r"```bash\n(.*?)```(\n\n?```text\n.*?```)?", re.S)
fill = "--fill" in sys.argv


def run(code):
    script = f"source {HERE / 'env.sh'}\nset -e\n{code}"
    return subprocess.run(["bash", "-c", script], cwd=ROOT, capture_output=True, text=True)


failed = 0
for md in sorted((HERE.parent / "lessons").glob("*.md")):
    text = md.read_text(encoding="utf-8")
    out, pos, n = [], 0, 0
    for m in PAIR.finditer(text):
        n += 1
        r = run(m.group(1))
        ok = r.returncode == 0 and "Traceback" not in r.stderr
        print(f"{'OK  ' if ok else 'FAIL'} {md.name} 블록 {n}")
        if not ok:
            failed += 1
            print(r.stdout[-500:], r.stderr[-500:], sep="\n")
        if fill and m.group(2):
            out.append(text[pos:m.start()])
            out.append(f"```bash\n{m.group(1)}```\n\n```text\n{r.stdout.rstrip()}\n```")
            pos = m.end()
        elif fill and ok and not m.group(2):
            pass
    if fill:
        out.append(text[pos:])
        new = "".join(out)
        if new != text:
            md.write_text(new, encoding="utf-8")
            print(f"  -> {md.name} 출력 갱신")
print(f"실패 {failed}개")
sys.exit(1 if failed else 0)
