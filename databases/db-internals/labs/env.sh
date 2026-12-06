#!/usr/bin/env bash
# DB 내부 구조 LAB 환경. 저장소 루트에서: source databases/db-internals/labs/env.sh
# Ubuntu·Amazon Linux 공용. python3 표준 라이브러리만 사용(설치 없음).
DBI_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export DBI_LAB
dbi() { python3 "$DBI_LAB/dbi.py" "$@"; }
command -v python3 >/dev/null || echo "python3가 필요합니다 (Ubuntu: sudo apt-get install -y python3, AL2023: sudo dnf install -y python3)"
