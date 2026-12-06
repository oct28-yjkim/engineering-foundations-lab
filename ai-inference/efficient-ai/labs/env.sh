#!/usr/bin/env bash
# 효율적 AI(MIT 6.5940) LAB 환경. 저장소 루트에서: source ai-inference/efficient-ai/labs/env.sh
# Ubuntu·Amazon Linux 공용. python3 + PyTorch(CPU)만 필요, GPU·API 키 없음.
EFF_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export EFF_LAB
export EFF_THREADS="${EFF_THREADS:-4}"
eff() { python3 "$EFF_LAB/eff.py" "$@"; }
command -v python3 >/dev/null || echo "python3가 필요합니다 (Ubuntu: sudo apt-get install -y python3 python3-pip, AL2023: sudo dnf install -y python3 python3-pip)"
python3 -c "import torch" 2>/dev/null || echo "PyTorch가 없습니다: python3 -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu"

# LAB 표준 함수(foundations/lab-standard.md). 서버가 없어 up은 의존성 확인, down은 작업 폴더 삭제입니다.
lab_up() {
  command -v python3 >/dev/null || { echo "FAIL: python3 없음"; return 1; }
  python3 -c "import torch" 2>/dev/null || { echo "FAIL: PyTorch 없음 (python3 -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu)"; return 1; }
  echo "준비됨: python3 $(python3 -c 'import platform; print(platform.python_version())'), torch $(python3 -c 'import torch; print(torch.__version__)'), 스레드 $EFF_THREADS"
}
lab_down() {
  rm -rf "${EFF_WORK:-$EFF_LAB/../../../lab-workspaces/efficient-ai}"
  find "$EFF_LAB" -name __pycache__ -type d -prune -exec rm -rf {} +
  echo "정리 완료: lab-workspaces/efficient-ai 삭제, 남은 리소스 없음"
}
# 빠른 확인(약 1분): 임시 폴더에 30스텝짜리 모델을 만들어 학습·프로파일·양자화·프루닝 경로와 계산 명령을 한 번씩 돌립니다.
# 강의의 1,200스텝 체크포인트(lab-workspaces/efficient-ai/tiny.pt)는 건드리지 않습니다.
lab_check() {
  local w rc=0 c
  w=$(mktemp -d)
  for c in "train --steps 30" "profile --batch 1" "quant --method tensor --bits 8" "prune --sparsity 0.5" \
           "kv-size" "zero" "tinyml" "vit --res 224" "outlier"; do
    # shellcheck disable=SC2086
    EFF_WORK="$w" python3 "$EFF_LAB/eff.py" $c >"$w/out.txt" 2>&1 || { echo "FAIL: eff $c — $(tail -1 "$w/out.txt")"; rc=1; break; }
  done
  rm -rf "$w"
  [ "$rc" = 0 ] && echo "OK: eff train(30스텝)·profile·quant·prune·kv-size·zero·tinyml·vit·outlier"
  return "$rc"
}
