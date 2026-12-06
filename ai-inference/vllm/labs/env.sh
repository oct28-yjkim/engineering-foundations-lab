#!/usr/bin/env bash
# vLLM LAB 환경. 저장소 루트에서: source ai-inference/vllm/labs/env.sh
# 필요: NVIDIA GPU + Docker GPU runtime, vllm/vllm-openai:v0.34.0, environment.md 2절의 gpt2-public 내려받기.
VLLM_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export VLLM_LAB
export VLLM_MODEL_DIR="${VLLM_MODEL_DIR:-$VLLM_LAB/runs/gpt2-public}"

# LAB 표준 함수(foundations/lab-standard.md)
# lab_up: serve.sh를 백그라운드로 띄우고 /health가 될 때까지 대기(prefix cache off). 이미 떠 있으면 그대로 둠.
lab_up() {
  if curl -sf --noproxy '*' http://127.0.0.1:8000/health >/dev/null; then echo "vLLM 이미 실행 중"; return 0; fi
  [ -f "$VLLM_MODEL_DIR/config.json" ] || { echo "FAIL: $VLLM_MODEL_DIR 없음 — environment.md 2절로 gpt2-public을 먼저 받기"; return 1; }
  mkdir -p "$VLLM_LAB/runs"
  nohup bash "$VLLM_LAB/scripts/serve.sh" "$VLLM_MODEL_DIR" "${1:-off}" >"$VLLM_LAB/runs/serve.log" 2>&1 &
  local i
  for i in $(seq 150); do
    curl -sf --noproxy '*' http://127.0.0.1:8000/health >/dev/null && { echo "vLLM 준비됨(prefix cache ${1:-off})"; return 0; }
    docker ps -q --filter name=vllm-lab | grep -q . || [ "$i" -lt 10 ] || { echo "FAIL: vllm-lab 컨테이너가 종료됨(runs/serve.log)"; return 1; }
    sleep 2
  done
  echo "FAIL: 300초 안에 /health가 응답하지 않음(runs/serve.log)"; return 1
}
# lab_down: vllm-lab 컨테이너 정지(--rm이라 함께 삭제). runs/의 증거·모델은 남김
lab_down() {
  docker rm -f vllm-lab >/dev/null 2>&1
  [ -z "$(docker ps -aq --filter name=vllm-lab)" ] || { echo "FAIL: vllm-lab 컨테이너가 남아 있음"; return 1; }
  echo "정리 완료: vllm-lab 컨테이너 없음(runs/는 보존)"
}
# lab_check: /health, /v1/models의 lab-model, greedy completion 1건
lab_check() {
  curl -sf --noproxy '*' http://127.0.0.1:8000/health >/dev/null || { echo "FAIL: /health 응답 없음"; return 1; }
  curl -sf --noproxy '*' http://127.0.0.1:8000/v1/models | grep -q '"lab-model"' || { echo "FAIL: /v1/models에 lab-model 없음"; return 1; }
  curl -sf --noproxy '*' http://127.0.0.1:8000/v1/completions -H 'Content-Type: application/json' \
    -d '{"model":"lab-model","prompt":"The purpose of this lab is","max_tokens":8,"temperature":0}' | grep -q '"finish_reason"' \
    || { echo "FAIL: completion 응답 이상"; return 1; }
  echo "OK: /health, lab-model, greedy completion"
}
