#!/usr/bin/env python3
"""Compare two fio read engines using one private, bounded regular file."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
from statistics import median
import subprocess
import sys
from tempfile import mkdtemp


SIZE = 64 * 1024**2
BLOCK = 4096
ENGINES = ("libaio", "io_uring")
OPTIONS = [
    "--readonly", "--output-format=json", "--eta=never", "--name=readtest",
    "--filename=sample.bin", "--allow_file_create=0", "--rw=randread",
    "--direct=1", f"--size={SIZE}", f"--bs={BLOCK}", "--iodepth=16",
    "--numjobs=1", "--randrepeat=1", "--randseed=32081",
    "--clat_percentiles=1", "--percentile_list=99",
]


def parse_job(report, engine):
    job, = report["jobs"]
    read = job["read"]
    if (job["error"] or job["job options"]["ioengine"] != engine
            or read["io_bytes"] != SIZE or read["total_ios"] != SIZE // BLOCK
            or job["write"]["io_bytes"] or job["trim"]["io_bytes"]):
        raise ValueError(f"{engine}: 엔진·읽기량·오류 코드 확인 필요")
    p99_ns, = read["clat_ns"]["percentile"].values()
    if read["iops"] <= 0 or p99_ns <= 0:
        raise ValueError(f"{engine}: 처리량 또는 지연 시간 누락")
    return {
        "engine": engine,
        "bytes": read["io_bytes"],
        "iops": read["iops"],
        "p99_clat_us": p99_ns / 1000,
        "fio_cpu_pct": job["usr_cpu"] + job["sys_cpu"],
        "depth_16_pct": job["iodepth_level"]["16"],
    }


def run_one(fio, work, label, engine):
    dest = work / f"{label}-{engine}.json"
    cmd = [fio, *OPTIONS, f"--ioengine={engine}"]
    with dest.open("xb") as out, dest.with_suffix(".stderr").open("xb") as err:
        result = subprocess.run(cmd, cwd=work, timeout=120, stdout=out, stderr=err)
    if result.returncode:
        raise RuntimeError(
            f"{engine}: fio 종료 코드 {result.returncode}. {dest.name} 및 "
            f"{dest.stem}.stderr에서 엔진 지원·직접 I/O·권한을 확인하세요."
        )
    return parse_job(json.loads(dest.read_text(encoding="utf-8")), engine)


def compare(fio, work):
    print(f"results={work}", flush=True)
    version = subprocess.check_output([fio, "--version"], cwd=work, text=True, timeout=10).strip()
    if not version.startswith("fio-3."):
        raise ValueError(f"Flexible I/O Tester 3.x 필요. 감지된 버전 {version!r}")
    if shutil.disk_usage(work).free < SIZE * 2:
        raise ValueError("사용 가능한 공간이 128 MiB 미만입니다.")
    sample = work / "sample.bin"
    digest = hashlib.sha256()
    stream = sample.open("xb")
    try:
        with stream:
            for _ in range(SIZE // (1024**2)):
                data = os.urandom(1024**2)
                stream.write(data)
                digest.update(data)
            stream.flush()
            os.fsync(stream.fileno())
        metadata = {
            "fio": version, "kernel": platform.release(), "data_sha256": digest.hexdigest(),
            "cpu_affinity": sorted(os.sched_getaffinity(0)),
            "options": OPTIONS, "engines": ENGINES,
        }
        (work / "setup.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        for engine in ENGINES:
            run_one(fio, work, "warmup", engine)
        rows = []
        for pair in range(1, 7):
            order = ENGINES if pair % 2 else ENGINES[::-1]
            for index, engine in enumerate(order, 1):
                row = run_one(fio, work, f"{pair}-{index}", engine)
                rows.append({"pair": pair, "order": index, **row})
                print(f"{pair}-{index} {engine} iops={row['iops']:.1f} "
                      f"p99_clat_us={row['p99_clat_us']:.1f}", flush=True)
        with sample.open("rb") as stream:
            check = hashlib.sha256()
            for chunk in iter(lambda: stream.read(1024**2), b""):
                check.update(chunk)
        if digest.digest() != check.digest():
            raise ValueError("측정 전후 파일 해시가 다릅니다.")
        with (work / "runs.csv").open("x", encoding="utf-8", newline="") as dest:
            writer = csv.DictWriter(dest, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        for engine in ENGINES:
            for key in ("iops", "p99_clat_us", "fio_cpu_pct", "depth_16_pct"):
                values = [r[key] for r in rows if r["engine"] == engine]
                print(f"{engine} {key} median={median(values):.2f} "
                      f"range={min(values):.2f}..{max(values):.2f}")
        print("complete pairs=6 data_sha256=unchanged")
    finally:
        sample.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workdir", type=Path, required=True,
                        help="이미 존재하는 실습용 Linux 디렉터리")
    args = parser.parse_args()
    fio = shutil.which("fio")
    if not fio or not sys.platform.startswith("linux"):
        parser.error("Linux 및 Flexible I/O Tester 3.x가 필요합니다.")
    if not args.workdir.is_dir():
        parser.error("일반 디렉터리를 지정하세요. 장치나 개별 파일은 사용할 수 없습니다.")
    if os.geteuid() == 0:
        parser.error("실습용 일반 계정으로 실행하세요.")
    try:
        work = Path(mkdtemp(prefix="efl-fio-", dir=args.workdir.resolve()))
        compare(str(Path(fio).resolve()), work)
    except (OSError, subprocess.SubprocessError, KeyError, ValueError, RuntimeError) as exc:
        print(f"INCOMPLETE: {exc} 비교 결과를 사용하지 마세요.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
