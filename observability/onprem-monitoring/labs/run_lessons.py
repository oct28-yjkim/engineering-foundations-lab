#!/usr/bin/env python3
"""강의의 ```bash 블록을 순서대로 실제 실행해 깨진 명령이 없는지 확인합니다.

사용(저장소 루트, Docker 필요, LAB이 떠 있어야 함: source .../env.sh && lab_up):
  python3 observability/onprem-monitoring/labs/run_lessons.py            # 00~10 전체(장애 훈련 포함 약 50분)
  python3 observability/onprem-monitoring/labs/run_lessons.py 02 05      # 일부만
  python3 observability/onprem-monitoring/labs/run_lessons.py --fill 03  # 유지보수: bash 블록 바로 뒤 ```text 출력 칸을 실행 결과로 채움(TODO-OUT 또는 이전 결과를 덮어씀)

강의 하나를 bash 하나로 실행하므로 앞 블록의 변수가 뒤 블록에 이어집니다.
'# 준비'(설치 명령)나 '# 터미널'(다른 창에서 할 일)이 든 블록은 건너뜁니다.
블록마다 출력을 /tmp/onprem-lab-<번호>.log 에 남기고 'Traceback', 'command not found', '오류:' 줄을 요약합니다.
"""
import pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
LESSONS = ROOT / "observability/onprem-monitoring/lessons"
BLOCK = re.compile(r"```bash\n(.*?)```", re.S)
SKIP_BLOCK = re.compile(r"# 준비|# 터미널")
BAD = re.compile(r"Traceback|command not found|No such file|^오류:|parse error")
MARK = "@@ONPREM-BLOCK@@"
OUTBLOCK = re.compile(r"(\s*)```text\n.*?\n```", re.S)


def run(md, fill):
    text = md.read_text(encoding="utf-8")
    blocks = BLOCK.findall(text)
    script = ["set +e", "cd " + str(ROOT), "source observability/onprem-monitoring/labs/env.sh"]
    for b in blocks:
        script.append(f"echo '{MARK}'")
        if not SKIP_BLOCK.search(b):
            script.append(b)
    out = subprocess.run(["bash", "-c", "\n".join(script)], capture_output=True, text=True, timeout=3600)
    log = pathlib.Path(f"/tmp/onprem-lab-{md.name[:2]}.log")
    log.write_text(out.stdout + out.stderr, encoding="utf-8")
    parts = out.stdout.split(MARK + "\n")[1:]
    bad = [l[:150] for l in (out.stdout + out.stderr).splitlines() if BAD.search(l)]
    print(f"== {md.name}: 블록 {len(blocks)}개, 의심 줄 {len(bad)}개, 로그 {log}")
    for l in bad:
        print("   ", l)
    if fill:
        pieces = BLOCK.split(text)  # [앞, 블록1, 사이1, 블록2, ...]
        for i in range(len(blocks)):
            after = pieces[2 * i + 2]
            m = OUTBLOCK.match(after)  # bash 블록 바로 뒤의 ```text 블록 = 출력 칸(다시 실행하면 덮어씀)
            if m:
                result = parts[i].rstrip() if i < len(parts) else ""
                pieces[2 * i + 2] = m.group(1) + "```text\n" + (result or "(출력 없음)") + "\n```" + after[m.end():]
        rebuilt = pieces[0]
        for i, b in enumerate(blocks):
            rebuilt += "```bash\n" + b + "```" + pieces[2 * i + 2]
        md.write_text(rebuilt, encoding="utf-8")
        print("   출력 칸을 채웠습니다")


def main(argv):
    fill = "--fill" in argv
    picks = [a for a in argv if a != "--fill"] or [p.name[:2] for p in sorted(LESSONS.glob("[01]*.md"))]
    for num in picks:
        run(next(LESSONS.glob(f"{num}-*.md")), fill)


if __name__ == "__main__":
    main(sys.argv[1:])
