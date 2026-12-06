#!/usr/bin/env bash
# 효율적 AI(MIT 6.5940) LAB 환경. 저장소 루트에서: source ai-inference/efficient-ai/labs/env.sh
# Ubuntu·Amazon Linux 공용. python3 + PyTorch(CPU)만 필요, GPU·API 키 없음.
EFF_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export EFF_LAB
export EFF_THREADS="${EFF_THREADS:-4}"
eff() { python3 "$EFF_LAB/eff.py" "$@"; }
command -v python3 >/dev/null || echo "python3가 필요합니다 (Ubuntu: sudo apt-get install -y python3 python3-pip, AL2023: sudo dnf install -y python3 python3-pip)"
python3 -c "import torch" 2>/dev/null || echo "PyTorch가 없습니다: python3 -m pip install torch --index-url https://download.pytorch.org/whl/cpu"
