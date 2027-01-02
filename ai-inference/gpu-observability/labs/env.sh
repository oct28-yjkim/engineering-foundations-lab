#!/usr/bin/env bash
# GPU 관측 LAB 환경. 어디서든: source ai-inference/gpu-observability/labs/env.sh
# 00-prepare.md의 공통 환경 변수(PY, HF_HOME, LAB_RESULTS, 모델 revision)를 같은 값으로 설정합니다.
# 필요: NVIDIA GPU + 드라이버, Docker GPU runtime(TEI·DCGM 단계), Python 3.12 venv(.venv).
GOBS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export GOBS_DIR
export PY="${PY:-$GOBS_DIR/.venv/bin/python}"
export HF_HOME="${HF_HOME:-$GOBS_DIR/.cache/huggingface}"
export HF_HUB_DISABLE_XET=1
export LAB_RESULTS="${LAB_RESULTS:-$GOBS_DIR/results}"
export EMBED_REV="${EMBED_REV:-1110a243fdf4706b3f48f1d95db1a4f5529b4d41}"
export LLM_REV="${LLM_REV:-7ae557604adf67be50417f59c2c2f167def9a775}"

# LAB 표준 함수(foundations/lab-standard.md)
# lab_up: GPU·Docker·venv 확인(서버는 각 강의에서 띄움)
lab_up() {
  command -v nvidia-smi >/dev/null && nvidia-smi -L >/dev/null 2>&1 || { echo "FAIL: NVIDIA GPU·드라이버 없음(nvidia-smi)"; return 1; }
  [ -x "$PY" ] || { echo "FAIL: $PY 없음 — 00-prepare.md의 venv 만들기부터"; return 1; }
  mkdir -p "$LAB_RESULTS"
  echo "준비됨: $(nvidia-smi --query-gpu=name,driver_version --format=csv,noheader | head -1), $("$PY" --version 2>&1)"
}
# lab_down: 강의가 띄운 gpu-lab-* 컨테이너 정리(결과·모델 cache는 남김)
lab_down() {
  local ids
  ids=$(docker ps -aq --filter name=gpu-lab- 2>/dev/null)
  [ -n "$ids" ] && docker rm -f $ids >/dev/null
  pkill -f 'vllm.entrypoints.openai.api_server.*--port 18351' 2>/dev/null
  [ -z "$(docker ps -aq --filter name=gpu-lab- 2>/dev/null)" ] || { echo "FAIL: gpu-lab-* 컨테이너가 남아 있음"; return 1; }
  echo "정리 완료: gpu-lab-* 컨테이너·vLLM 서버 없음(results/·.cache는 보존)"
}
# lab_check: GPU 질의 + 3초 CUDA 행렬곱 부하
lab_check() {
  nvidia-smi --query-gpu=name,memory.used,memory.total,utilization.gpu --format=csv,noheader >/dev/null || { echo "FAIL: nvidia-smi 질의 실패"; return 1; }
  (cd "$GOBS_DIR" && "$PY" scripts/gpu_load.py --mode compute --size 512 --seconds 3 >/dev/null) || { echo "FAIL: gpu_load.py compute 실패"; return 1; }
  echo "OK: nvidia-smi 질의, CUDA 행렬곱 3초"
}
