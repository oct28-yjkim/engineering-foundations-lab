#!/usr/bin/env bash
# 클라우드 GPU 서빙 LAB 환경(로컬 경로). 저장소 루트에서: source ai-inference/cloud-gpu-serving/labs/env.sh
# Ubuntu·Amazon Linux 공용. 로컬 경로(00 계산, 02의 5-1 포화점)는 python3 + Docker만 필요합니다.
# EKS 경로는 labs/eks/run.sh, labs/dynamo/run.sh, 요금·정리 확인은 labs/aws-lab.sh를 따로 source 합니다.
CGS_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export CGS_LAB
export CGS_K6_IMAGE="${CGS_K6_IMAGE:-grafana/k6:2.4.0}"
fake_vllm() { python3 "$CGS_LAB/local/fake_vllm.py" "$@"; }

# LAB 표준 함수(foundations/lab-standard.md). 로컬 경로만 다룹니다. EKS 리소스 정리는 각 run.sh의 down·cleanup.
lab_up() {
  command -v python3 >/dev/null || { echo "FAIL: python3 없음"; return 1; }
  docker info >/dev/null 2>&1 || { echo "FAIL: Docker 데몬에 연결할 수 없음"; return 1; }
  docker image inspect "$CGS_K6_IMAGE" >/dev/null 2>&1 || docker pull -q "$CGS_K6_IMAGE" >/dev/null || { echo "FAIL: $CGS_K6_IMAGE 받기 실패"; return 1; }
  echo "준비됨: python3 $(python3 -c 'import platform; print(platform.python_version())'), $CGS_K6_IMAGE"
}
lab_down() {
  pkill -f "$CGS_LAB/local/fake_vllm.py" 2>/dev/null; pkill -f 'fake_vllm.py --port' 2>/dev/null
  pkill -f 'watch_metrics.sh http://127.0.0.1' 2>/dev/null
  rm -f "$CGS_LAB/local/watch.log"
  sleep 1
  if pgrep -f 'fake_vllm.py --port' >/dev/null; then echo "FAIL: fake_vllm.py 프로세스가 남아 있음"; return 1; fi
  echo "정리 완료: 가짜 vLLM·지표 감시 프로세스와 watch.log 없음(EKS 리소스는 run.sh의 down·cleanup으로)"
}
# 가짜 vLLM을 임시 포트에 띄워 /v1/models, /v1/completions, /metrics(vllm:*)를 확인하고 끕니다.
lab_check() {
  local port=18000 pid out rc=0 i
  fake_vllm --port "$port" --slots 2 --prefill-ms 10 --tpot-ms 1 >/dev/null 2>&1 & pid=$!
  for i in $(seq 50); do curl -sf --noproxy '*' "127.0.0.1:$port/v1/models" >/dev/null && break; sleep 0.2; done
  out=$(curl -sf --noproxy '*' "127.0.0.1:$port/v1/models") || { echo "FAIL: /v1/models 응답 없음"; rc=1; }
  [ "$rc" = 0 ] && { curl -sf --noproxy '*' "127.0.0.1:$port/v1/completions" -H 'Content-Type: application/json' \
      -d '{"model":"fake-llm","prompt":"hi","max_tokens":4}' >/dev/null || { echo "FAIL: /v1/completions 실패"; rc=1; }; }
  [ "$rc" = 0 ] && { curl -sf --noproxy '*' "127.0.0.1:$port/metrics" | grep -q '^vllm:e2e_request_latency_seconds_count' || { echo "FAIL: /metrics에 vllm:* 지표 없음"; rc=1; }; }
  kill "$pid" 2>/dev/null; wait "$pid" 2>/dev/null
  [ "$rc" = 0 ] && echo "OK: 가짜 vLLM /v1/models·/v1/completions·/metrics"
  return "$rc"
}
