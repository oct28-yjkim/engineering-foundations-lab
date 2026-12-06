#!/usr/bin/env bash
# CME295 LAB 환경. 저장소 루트에서: source ai-models/cme295/labs/env.sh
# Ubuntu·Amazon Linux 공용. python3 표준 라이브러리만 사용(설치 없음).
CME_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export CME_LAB
cme() { python3 "$CME_LAB/cme.py" "$@"; }
command -v python3 >/dev/null || echo "python3가 필요합니다 (Ubuntu: sudo apt-get install -y python3, AL2023: sudo dnf install -y python3)"
