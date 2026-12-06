#!/usr/bin/env python3
"""강의 문서의 ```bash 블록을 순서대로 실행해 오류가 없는지 확인합니다.

저장소 루트에서: python3 ai-inference/efficient-ai/labs/check_lessons.py [강의 번호 ...]
체크포인트(lab-workspaces/efficient-ai/tiny.pt)가 이미 있으면 `eff train` 줄은 건너뜁니다(학습 약 4분 절약).
"""
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BLOCK = re.compile(r"```bash\n(.*?)```", re.S)
only = sys.argv[1:]
CKPT = ROOT / "lab-workspaces" / "efficient-ai" / "tiny.pt"

failed = 0
for md in sorted((HERE.parent / "lessons").glob("*.md")):
    if only and md.name[:2] not in only:
        continue
    for i, code in enumerate(BLOCK.findall(md.read_text(encoding="utf-8")), 1):
        if CKPT.exists():
            code = "\n".join(l for l in code.splitlines() if not l.strip().startswith("eff train"))
        script = f"source {HERE / 'env.sh'}\nset -e\n{code}"
        r = subprocess.run(["bash", "-c", script], cwd=ROOT, capture_output=True, text=True)
        ok = r.returncode == 0 and "Traceback" not in r.stderr
        print(f"{'OK  ' if ok else 'FAIL'} {md.name} 블록 {i}", flush=True)
        if not ok:
            failed += 1
            print(r.stdout[-800:], r.stderr[-800:], sep="\n")
print(f"실패 {failed}개")
sys.exit(1 if failed else 0)
