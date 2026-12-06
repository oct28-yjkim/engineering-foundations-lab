"""강의 문서(lessons/*.md)의 ```bash 블록을 순서대로 실행해 LAB이 그대로 동작하는지 확인합니다.

사용법 (저장소 루트에서, olap_data·olap_up·olap_ch_load를 한 번 한 뒤):
  python3 databases/olap-internals/labs/run_lessons.py            # 00~13 전부
  python3 databases/olap-internals/labs/run_lessons.py 07 10      # 일부 강의만
  python3 databases/olap-internals/labs/run_lessons.py --show 05  # 출력까지 보기

- 강의마다 bash 한 세션에서 env.sh를 source한 뒤 블록을 이어서 실행합니다(블록 사이 변수 유지).
- sudo·apt·dnf·perf가 들어간 줄과 olap_down은 건너뜁니다.
- 출력에 오류 표시(Error, Exception, Traceback, Code: 숫자)가 있으면 실패로 봅니다.
"""
import argparse
import pathlib
import re
import subprocess
import sys

LABS = pathlib.Path(__file__).resolve().parent
COURSE = LABS.parent
ROOT = COURSE.parent.parent
SKIP = re.compile(r"\bsudo\b|\bapt(-get)?\b|\bdnf\b|\bperf\b|\bolap_down\b")
FAIL = re.compile(r"Error|Exception|Traceback|Code: \d+\.|command not found")
BLOCK = re.compile(r"^```bash\n(.*?)^```", re.S | re.M)


def script_for(md: pathlib.Path) -> str:
    parts = ["set +e", f"cd {ROOT}", "source databases/olap-internals/labs/env.sh"]
    for i, block in enumerate(BLOCK.findall(md.read_text()), 1):
        parts.append(f"echo '##### 블록 {i}'")
        for line in block.splitlines():
            parts.append(f"# 건너뜀: {line}" if SKIP.search(line) else line)
    return "\n".join(parts) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lessons", nargs="*", help="강의 번호(예: 03 07). 생략하면 전부")
    ap.add_argument("--show", action="store_true", help="출력 전체 보기")
    args = ap.parse_args()
    files = sorted((COURSE / "lessons").glob("[0-9][0-9]-*.md"))
    if args.lessons:
        files = [f for f in files if f.name[:2] in args.lessons]
    failed = []
    for md in files:
        r = subprocess.run(["bash", "-c", script_for(md)], capture_output=True, text=True, timeout=1800)
        out = r.stdout + r.stderr
        bad = [ln for ln in out.splitlines() if FAIL.search(ln)]
        print(f"{'실패' if bad else '통과'}  {md.name}  (출력 {len(out.splitlines())}줄)")
        for ln in bad[:5]:
            print(f"    {ln[:160]}")
        if args.show:
            print(out)
        if bad:
            failed.append(md.name)
    print(f"\n{len(files) - len(failed)}/{len(files)}개 강의 통과")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
