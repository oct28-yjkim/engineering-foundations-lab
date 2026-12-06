#!/usr/bin/env python3
"""강의 LAB의 ```bash 블록을 순서대로 실행해 깨진 명령이 없는지 확인합니다.

사용(저장소 루트, 서버 기동 후):
  python3 databases/clickhouse/labs/run_lessons.py            # 00~07 전체
  python3 databases/clickhouse/labs/run_lessons.py 04 07      # 일부만

설치(apt/dnf)와 docker compose 줄은 건너뜁니다. 강의마다 출력 전체를 /tmp/ch-lab-<번호>.log에 남기고,
'Code: NNN' 오류가 나온 줄을 요약합니다. 강의가 일부러 내는 오류도 함께 보이므로 강의 본문과 대조합니다.
"""
import pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
LESSONS = ROOT / "databases/clickhouse/lessons"
SKIP = re.compile(r"^\s*(sudo (apt|dnf)|docker compose .*(up|down)\b|# docker compose)")

def blocks(text):
    return re.findall(r"```bash\n(.*?)```", text, re.S)

def main(argv):
    picks = argv or [p.name[:2] for p in sorted(LESSONS.glob("0*.md"))]
    for num in picks:
        md = next(LESSONS.glob(f"{num}-*.md"))
        script = ["set +e", "source databases/clickhouse/labs/env.sh"]
        for b in blocks(md.read_text(encoding="utf-8")):
            script += [l for l in b.splitlines() if not SKIP.match(l)]
        out = subprocess.run(["bash", "-c", "\n".join(script)], cwd=ROOT,
                             capture_output=True, text=True, timeout=900)
        log = pathlib.Path(f"/tmp/ch-lab-{num}.log")
        log.write_text(out.stdout + out.stderr, encoding="utf-8")
        errs = [l[:140] for l in (out.stdout + out.stderr).splitlines() if re.search(r"Code: \d+", l)]
        print(f"== {md.name}: 오류 줄 {len(errs)}개, 로그 {log}")
        for e in errs:
            print("   ", e)

if __name__ == "__main__":
    main(sys.argv[1:])
