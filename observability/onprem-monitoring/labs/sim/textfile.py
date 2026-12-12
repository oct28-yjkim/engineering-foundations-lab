#!/usr/bin/env python3
"""node_exporter textfile collector용 지표를 15초마다 씁니다.

실제 서버에서는 cron이나 systemd timer가 백업 스크립트·smartctl 결과를 .prom 파일로 남기는 자리입니다.
쓰는 도중 읽히지 않도록 임시 파일에 쓴 뒤 rename 합니다(node_exporter 문서의 권장 방식).
"""
import os, socket, time

OUT = "/var/lib/node_exporter/textfile/sim.prom"
STATE = "/run/sim"
host = socket.gethostname()
start = time.time()


def read(name, default):
    try:
        with open(os.path.join(STATE, name)) as f:
            return f.read().strip()
    except OSError:
        return default


while True:
    now = time.time()
    # 평소에는 '매시 정각 백업 성공'으로 가정. fault backup-fail 이면 30시간 전에 멈춘 것으로 만듭니다.
    backup = float(read("backup_ts", str(now - (now % 3600))))
    lines = [
        "# HELP backup_last_success_timestamp_seconds 마지막 백업 성공 시각(유닉스 초).",
        "# TYPE backup_last_success_timestamp_seconds gauge",
        f"backup_last_success_timestamp_seconds{{job_name=\"nightly\"}} {backup:.0f}",
    ]
    if os.environ.get("SMART_DISKS"):
        bad = read("smart_bad", "")
        lines += [
            "# HELP smartmon_device_smart_healthy SMART 전체 상태(1=정상).",
            "# TYPE smartmon_device_smart_healthy gauge",
            "# HELP smartmon_reallocated_sector_ct_raw_value 재할당된 섹터 수.",
            "# TYPE smartmon_reallocated_sector_ct_raw_value gauge",
        ]
        for disk in os.environ["SMART_DISKS"].split(","):
            healthy = 0 if disk == bad else 1
            realloc = 312 if disk == bad else 0
            lines.append(f'smartmon_device_smart_healthy{{disk="{disk}"}} {healthy}')
            lines.append(f'smartmon_reallocated_sector_ct_raw_value{{disk="{disk}"}} {realloc}')
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        f.write("\n".join(lines) + "\n")
    os.rename(tmp, OUT)
    time.sleep(15)
