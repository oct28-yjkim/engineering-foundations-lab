#!/usr/bin/env bash
# GPU 용량 계획 LAB 환경. 저장소 루트에서: source ai-mlops/gpu-capacity-planning/labs/env.sh
# Ubuntu·Amazon Linux 공용. python3만 필요(표준 라이브러리). 04의 실제 조회만 AWS CLI v2와 자격 증명이 필요합니다.
GCP_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export GCP_LAB
sizing()   { python3 "$GCP_LAB/sizing.py" "$@"; }
prices()   { python3 "$GCP_LAB/prices.py" "$@"; }
cb_probe() { python3 "$GCP_LAB/cb_probe.py" "$@"; }

# LAB 표준 함수(foundations/lab-standard.md). 서버를 띄우지 않아 up은 도구 확인, down은 강의가 만든 임시 파일 삭제입니다.
lab_up() {
  command -v python3 >/dev/null || { echo "FAIL: python3 없음 (Ubuntu: sudo apt-get install -y python3, AL2023: sudo dnf install -y python3)"; return 1; }
  echo "준비됨: python3 $(python3 -c 'import platform; print(platform.python_version())')$(command -v aws >/dev/null && echo ", $(aws --version 2>&1 | cut -d' ' -f1)")"
}
lab_down() {
  rm -f /tmp/prices-use2.txt /tmp/prices-icn.txt /tmp/config.json
  find "$GCP_LAB" -name __pycache__ -type d -prune -exec rm -rf {} +
  echo "정리 완료: 임시 요금 파일 삭제, 남은 리소스 없음(~/gpu-plan/plan.md 결정표는 학습자 작업물이라 남김)"
}
lab_check() {
  local out
  out=$(sizing infer --model llama-3.3-70b --ctx 8192 --batch 32 2>&1) || { echo "FAIL: sizing.py infer — $(echo "$out" | tail -1)"; return 1; }
  echo "$out" | grep -q '합계 *238.5 GB' || { echo "FAIL: Llama 3.3 70B 8K×32 합계가 238.5 GB가 아님"; return 1; }
  out=$(cb_probe --mock 13 --type p5.48xlarge 2>&1) || { echo "FAIL: cb_probe.py --mock — $(echo "$out" | tail -1)"; return 1; }
  echo "$out" | grep -q '최대 13대' || { echo "FAIL: cb_probe 이진 탐색 결과가 13대가 아님"; return 1; }
  echo "OK: sizing.py(238.5 GB), cb_probe.py --mock 13(최대 13대)"
}
