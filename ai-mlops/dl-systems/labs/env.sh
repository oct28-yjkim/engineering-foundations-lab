#!/usr/bin/env bash
# CMU 10-414 DL 시스템 LAB 환경. 저장소 루트에서: source ai-mlops/dl-systems/labs/env.sh
# Ubuntu·Amazon Linux 공용. python3 + numpy만 필요(GPU·인터넷 다운로드 없음).
DLS_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export DLS_LAB
dls() { python3 "$DLS_LAB/dls.py" "$@"; }
command -v python3 >/dev/null || echo "python3가 필요합니다 (Ubuntu: sudo apt-get install -y python3, AL2023: sudo dnf install -y python3)"
python3 -c "import numpy" 2>/dev/null || echo "numpy가 필요합니다: python3 -m pip install --user numpy (Ubuntu 24.04는 sudo apt-get install -y python3-numpy)"
