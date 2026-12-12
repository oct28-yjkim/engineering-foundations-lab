"""Build a private CRC32C probe, run it on one CPU, and keep its raw evidence."""
import argparse
import csv
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
PATHS = ("table", "sse42")


def summarize(raw):
    rows = list(csv.DictReader(raw.splitlines()))
    if len(rows) != 12 or {r["crc32c"] for r in rows} != {"f38c05f0"}:
        raise ValueError("체크섬 불일치 또는 불완전한 측정")
    for i, r in enumerate(rows):
        pair, order = divmod(i, 2)
        if (r["path"] != PATHS[(pair % 2) ^ order]
                or (int(r["pair"]), int(r["order"])) != (pair + 1, order + 1)
                or int(r["bytes"]) != 16 * 1024**2
                or min(int(r["wall_ns"]), int(r["cpu_ns"])) <= 0):
            raise ValueError("실행 순서·바이트 수·측정 시간 확인 필요")
    print(f"pairs=6 bytes={rows[0]['bytes']} crc32c={rows[0]['crc32c']} verified")
    summary = {}
    for name in PATHS:
        group = [r for r in rows if r["path"] == name]
        wall = [int(r["wall_ns"]) / 1e6 for r in group]
        rate = [int(r["bytes"]) / 2**20 * 1e9 / int(r["wall_ns"]) for r in group]
        cost = [int(r["cpu_ns"]) / 1e9 * 2**30 / int(r["bytes"]) for r in group]
        summary[name] = median(wall), median(rate), median(cost)
        print(f"{name} wall_ms={median(wall):.3f} range={min(wall):.3f}..{max(wall):.3f} "
              f"MiB/s={median(rate):.2f} cpu_s/GiB={median(cost):.4f}")
    a, b = summary.values()
    print(f"wall_reduction_pct={100*(1-b[0]/a[0]):.2f} "
          f"throughput_ratio={b[1]/a[1]:.2f} cpu_cost_reduction_pct={100*(1-b[2]/a[2]):.2f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--save", type=Path, help="새 결과 디렉터리. 기존 경로를 덮어쓰지 않습니다.")
    mode.add_argument("--software-only", action="store_true", help="CPU 가속을 생략하고 정답만 검증")
    mode.add_argument("--replay", type=Path, help="기존 runs.csv 파일 검산")
    args = parser.parse_args()
    if args.replay:
        print("replay: 저장된 원자료 분석")
        summarize(args.replay.read_text(encoding="utf-8"))
        return
    if args.save and args.save.exists():
        parser.error("저장할 새 디렉터리를 지정하세요.")
    if platform.system() != "Linux":
        parser.error("Linux에서 실행하세요.")
    cpu = min(os.sched_getaffinity(0))
    flags = ["-O2", "-std=c17", "-Wall", "-Wextra", "-Werror"]
    with tempfile.TemporaryDirectory(prefix="crc32c-") as work:
        exe = Path(work) / "crc32c"
        subprocess.run(["cc", *flags, HERE / "crc32c.c", "-o", exe], check=True)
        os.sched_setaffinity(0, {cpu})
        if os.sched_getaffinity(0) != {cpu}:
            raise RuntimeError("CPU 고정 실패")
        cmd = [exe] + (["--software-only"] if args.software_only else [])
        raw = subprocess.check_output(cmd, text=True, timeout=60)
    print(f"cpu={cpu} known_answers=ok")
    if raw.startswith("SKIP "):
        print(raw.strip())
        return
    summarize(raw)
    if args.save:
        meta = {
            "cpu": cpu, "kernel": platform.release(), "machine": platform.machine(),
            "cc": subprocess.check_output(["cc", "--version"], text=True).splitlines()[0],
            "flags": flags, "seed": 42, "warmup_per_path": 1,
        }
        args.save.mkdir(mode=0o700, exist_ok=False)
        (args.save / "runs.csv").write_text(raw, encoding="utf-8")
        (args.save / "setup.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        print(f"results={args.save}")


if __name__ == "__main__":
    main()
