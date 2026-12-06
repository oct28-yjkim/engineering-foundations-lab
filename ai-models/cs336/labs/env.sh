#!/usr/bin/env bash
# CS336 LAB 환경. 저장소 루트에서: source ai-models/cs336/labs/env.sh
# Ubuntu 22.04/24.04, Amazon Linux 2023 공용. CPU만으로 동작합니다(GPU 선택).
CS336_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CS336_REPO="$(cd "$CS336_LAB/../../.." && pwd)"
export CS336_LAB CS336_REPO
export CS336_WORK="${CS336_WORK:-$CS336_REPO/lab-workspaces/cs336}"   # gitignore된 작업 폴더
export CS336_VENV="${CS336_VENV:-$CS336_WORK/venv}"
export CS336_DATA="$CS336_WORK/data"
mkdir -p "$CS336_WORK" "$CS336_DATA"

# 1회 설치: python3 가상환경 + PyTorch(CPU 휠, 약 200MB) + numpy + regex
cs336_setup() {
  command -v python3 >/dev/null || { echo "python3 필요 (Ubuntu: sudo apt-get install -y python3 python3-venv, AL2023: sudo dnf install -y python3)"; return 1; }
  [ -x "$CS336_VENV/bin/python" ] || python3 -m venv "$CS336_VENV" || return 1
  "$CS336_VENV/bin/pip" install -q --upgrade pip
  "$CS336_VENV/bin/pip" install -q torch --index-url https://download.pytorch.org/whl/cpu \
    || "$CS336_VENV/bin/pip" install -q torch   # CPU 휠 서버가 막혀 있으면 PyPI 기본 휠(CUDA 포함, 더 큼)
  "$CS336_VENV/bin/pip" install -q numpy regex
  "$CS336_VENV/bin/python" -c "import torch, numpy, regex; print('torch', torch.__version__, '| CUDA', torch.cuda.is_available())"
}

# 과제 리포의 공개 테스트 데이터를 고정 커밋으로 받기(합계 약 7MB, 무료)
cs336_fetch() { bash "$CS336_LAB/fetch_data.sh"; }

py() { "$CS336_VENV/bin/python" "$@"; }                # 가상환경 python
cs336() { "$CS336_VENV/bin/python" "$CS336_LAB/cs336.py" "$@"; }   # 계산기·소형 실험 모음
