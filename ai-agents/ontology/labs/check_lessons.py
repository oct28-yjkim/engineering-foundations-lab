#!/usr/bin/env python3
"""강의의 ```bash 블록을 순서대로 실행해 깨진 명령이 없는지 확인합니다.

사용(저장소 루트, ont_setup 후):
  python3 ai-agents/ontology/labs/check_lessons.py          # 00~07 전체
  python3 ai-agents/ontology/labs/check_lessons.py 02 05    # 일부만

건너뛰는 것: 패키지 설치(apt/dnf/systemctl/usermod/newgrp), ont_setup, Fuseki(fz_*, fzq, fzu, $FUSEKI_URL),
그리고 바로 뒤에 <!-- run: skip --> 주석이 붙은 블록(실제 Claude API 호출).
강의마다 전체 출력을 /tmp/ont-lab-<번호>.log에 남기고, Traceback·command not found 줄을 요약합니다.
'위반 있음'·'거절'·'파싱 오류'는 강의가 일부러 내는 결과라서 개수만 셉니다.
"""
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
LESSONS = ROOT / "ai-agents/ontology/lessons"
SKIP_LINE = re.compile(r"^\s*(sudo |ont_setup|newgrp|fz_|fzq |fzu |curl .*FUSEKI_URL|wc -l .*backup|cut .*backup)")
BLOCK = re.compile(r"```bash\n(.*?)```\n*(<!-- run: skip)?", re.S)


def main(argv):
    picks = argv or [p.name[:2] for p in sorted(LESSONS.glob("0*.md"))]
    bad = 0
    for num in picks:
        md = next(LESSONS.glob(f"{num}-*.md"))
        script = ["set +e", "export ONT_STATE=/tmp/ont-lab", "source ai-agents/ontology/labs/env.sh"]
        for body, skip in BLOCK.findall(md.read_text(encoding="utf-8")):
            if skip:
                continue
            script += [l for l in body.splitlines() if not SKIP_LINE.match(l)]
        out = subprocess.run(["bash", "-c", "\n".join(script)], cwd=ROOT, capture_output=True,
                             text=True, timeout=900, stdin=subprocess.DEVNULL)
        text = out.stdout + out.stderr
        log = pathlib.Path(f"/tmp/ont-lab-{num}.log")
        log.write_text(text, encoding="utf-8")
        errs = [l[:160] for l in text.splitlines() if re.search(r"Traceback|command not found|No such file", l)]
        expected = sum(text.count(k) for k in ("위반 있음", "거절", "파싱 오류", "질의 실패"))
        print(f"== {md.name}: 예상된 거절·위반 {expected}건, 문제 줄 {len(errs)}개, 로그 {log}")
        for e in errs:
            print("   ", e)
        bad += len(errs)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
