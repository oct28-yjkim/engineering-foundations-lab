#!/usr/bin/env python3
"""강의의 ```bash 블록을 순서대로 실제 실행해 깨진 명령이 없는지 확인합니다.

사용(저장소 루트, Docker 필요):
  python3 ai-inference/litellm/labs/run_lessons.py            # 00~08 전체 (약 15분)
  python3 ai-inference/litellm/labs/run_lessons.py 03 08      # 일부만
  python3 ai-inference/litellm/labs/run_lessons.py --fill 04  # 유지보수: 강의의 출력 칸(TODO-OUT)을 실행 결과로 채움

강의 하나를 bash 하나로 실행하므로 앞 블록의 변수($K 등)가 뒤 블록에 이어집니다.
`export ANTHROPIC_API_KEY=` 가 든 블록(유료 LAB)과 다른 터미널에서 할 일(# 터미널)은 건너뜁니다.
블록마다 출력을 /tmp/ll-lab-<번호>.log 에 남기고 'HTTP 5xx', 'Traceback', 'command not found' 줄을 요약합니다.
"""
import pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
LESSONS = ROOT / "ai-inference/litellm/lessons"
BLOCK = re.compile(r"```bash\n(.*?)```", re.S)
SKIP_BLOCK = re.compile(r"export ANTHROPIC_API_KEY=|# 터미널|VLLM_API_BASE=http://host")
BAD = re.compile(r"HTTP 5\d\d|Traceback|command not found|No such file")
MARK = "@@LL-BLOCK@@"


def run(md, fill):
    text = md.read_text(encoding="utf-8")
    blocks = BLOCK.findall(text)
    script = ["set +e", "cd " + str(ROOT), "source ai-inference/litellm/labs/env.sh"]
    for b in blocks:
        script.append(f"echo '{MARK}'")
        if not SKIP_BLOCK.search(b):
            script.append(b)
    out = subprocess.run(["bash", "-c", "\n".join(script)], capture_output=True, text=True, timeout=1800)
    log = pathlib.Path(f"/tmp/ll-lab-{md.name[:2]}.log")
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
            if after.lstrip().startswith("```text\nTODO-OUT\n```"):
                result = parts[i].rstrip() if i < len(parts) else ""
                pieces[2 * i + 2] = after.replace("TODO-OUT", result or "(출력 없음)", 1)
        rebuilt = pieces[0]
        for i, b in enumerate(blocks):
            rebuilt += "```bash\n" + b + "```" + pieces[2 * i + 2]
        md.write_text(rebuilt, encoding="utf-8")
        print("   출력 칸을 채웠습니다")


def main(argv):
    fill = "--fill" in argv
    picks = [a for a in argv if a != "--fill"] or [p.name[:2] for p in sorted(LESSONS.glob("0*.md"))]
    for num in picks:
        run(next(LESSONS.glob(f"{num}-*.md")), fill)


if __name__ == "__main__":
    main(sys.argv[1:])
