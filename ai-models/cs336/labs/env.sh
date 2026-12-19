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

# 1회 설치: python3 가상환경 + PyTorch(CPU 휠, 약 200MB) + numpy + regex. 버전은 lab.yaml의 versions와 같게 고정.
cs336_setup() {
  command -v python3 >/dev/null || { echo "python3 필요 (Ubuntu: sudo apt-get install -y python3 python3-venv, AL2023: sudo dnf install -y python3)"; return 1; }
  local torch_v="${VERSION_TORCH:-2.15.0}" numpy_v="${VERSION_NUMPY:-2.5.5}" regex_v="${VERSION_REGEX:-2026.12.2}"
  [ -x "$CS336_VENV/bin/python" ] || python3 -m venv "$CS336_VENV" || return 1
  if "$CS336_VENV/bin/python" -c "import torch, numpy, regex, sys; sys.exit(0 if (torch.__version__.split('+')[0], numpy.__version__, regex.__version__) == ('$torch_v', '$numpy_v', '$regex_v') else 1)" 2>/dev/null; then
    "$CS336_VENV/bin/python" -c "import torch; print('torch', torch.__version__, '| CUDA', torch.cuda.is_available(), '(이미 설치됨)')"
    return 0
  fi
  "$CS336_VENV/bin/pip" install -q --upgrade pip
  "$CS336_VENV/bin/pip" install -q "torch==$torch_v" --index-url https://download.pytorch.org/whl/cpu \
    || "$CS336_VENV/bin/pip" install -q "torch==$torch_v"   # CPU 휠 서버가 막혀 있으면 PyPI 기본 휠(CUDA 포함, 더 큼)
  "$CS336_VENV/bin/pip" install -q "numpy==$numpy_v" "regex==$regex_v" || return 1
  "$CS336_VENV/bin/python" -c "import torch, numpy, regex; print('torch', torch.__version__, '| CUDA', torch.cuda.is_available())"
}

# 과제 리포의 공개 테스트 데이터를 고정 커밋으로 받기(합계 약 7MB, 무료)
cs336_fetch() { bash "$CS336_LAB/fetch_data.sh"; }

py() { "$CS336_VENV/bin/python" "$@"; }                # 가상환경 python
cs336() { "$CS336_VENV/bin/python" "$CS336_LAB/cs336.py" "$@"; }   # 계산기·소형 실험 모음

# 공통 LAB 함수(foundations/lab-standard.md)
# lab_up: 가상환경·데이터 준비(두 번 불러도 이미 있으면 건너뜀)
lab_up() { cs336_setup && cs336_fetch && echo "준비 완료: $CS336_WORK"; }
# lab_down: 데이터·체크포인트·결과 파일 삭제. 가상환경(설치한 도구)은 남김. 가상환경까지 지우려면 CS336_PURGE=1
lab_down() {
  if [ "${CS336_PURGE:-0}" = 1 ]; then
    rm -rf "$CS336_WORK"
  else
    find "$CS336_WORK" -mindepth 1 -maxdepth 1 ! -path "$CS336_VENV" -exec rm -rf {} + 2>/dev/null
  fi
  rm -f /tmp/bench.py
  if [ -e "$CS336_WORK" ]; then echo "남은 것: $(ls -A "$CS336_WORK" | tr '\n' ' ')(가상환경은 CS336_PURGE=1 lab_down 으로 삭제)"; else echo "남은 리소스 없음($CS336_WORK 삭제)"; fi
}
# lab_check: 공식 BPE 정답 일치 + 작은 모델 순전파
lab_check() {
  [ -x "$CS336_VENV/bin/python" ] || { echo "FAIL: 가상환경 없음(lab_up 먼저)"; return 1; }
  local out
  out=$(py "$CS336_LAB/a1/bpe.py" check-reference 2>&1) || { echo "FAIL: BPE 공식 정답 비교 실패"; echo "$out" | tail -3; return 1; }
  grep -q "일치" <<<"$out" || { echo "FAIL: BPE 병합이 공식 정답과 다름"; return 1; }
  out=$(cs336 napkin 2>&1) || { echo "FAIL: cs336 napkin 실행 실패"; return 1; }
  echo "OK: BPE 공식 정답 일치, 계산기 정상"
}
