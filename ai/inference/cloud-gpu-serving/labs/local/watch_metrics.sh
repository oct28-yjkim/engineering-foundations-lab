#!/usr/bin/env bash
# 5초마다 대기열·실행 중 요청 수와 누적 평균 지연을 한 줄씩 출력합니다.
#   bash watch_metrics.sh http://127.0.0.1:8000
URL=${1:-http://127.0.0.1:8000}
printf '%-8s %8s %8s %10s %12s\n' time running waiting done avg_e2e_s
while true; do
  m=$(curl --noproxy '*' -fsS "$URL/metrics") || { sleep 5; continue; }
  awk -v t="$(date +%H:%M:%S)" '
    /^vllm:num_requests_running/ {r=$2}
    /^vllm:num_requests_waiting/ {w=$2}
    /^vllm:e2e_request_latency_seconds_sum/ {s=$2}
    /^vllm:e2e_request_latency_seconds_count/ {c=$2}
    END {printf "%-8s %8d %8d %10d %12.2f\n", t, r, w, c, (c>0 ? s/c : 0)}' <<<"$m"
  sleep 5
done
