#!/usr/bin/env bash
# llm-d LAB 환경(로컬 CPU simulator 경로). 저장소 루트에서: source ai-inference/llm-d/labs/env.sh
# Ubuntu·Amazon Linux 공용. Docker, kind v0.33.0, kubectl 1.37.0, Helm 3.19.0 필요(environment.md 1절). GPU 불필요.
LLMD_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export LLMD_LAB
export KUBECONFIG="$LLMD_LAB/runs/kubeconfig"
export LAB_KUBE_CONTEXT="${LAB_KUBE_CONTEXT:-kind-llmd-lab}"
k() { kubectl --context "$LAB_KUBE_CONTEXT" "$@"; }
h() { helm --kube-context "$LAB_KUBE_CONTEXT" "$@"; }

# LAB 표준 함수(foundations/lab-standard.md)
# lab_up: kind 클러스터(없을 때만) → simulator·EPP 설치 → port-forward(8001, 9091)를 백그라운드로 유지
lab_up() {
  mkdir -p "$LLMD_LAB/runs"
  if ! kind get clusters 2>/dev/null | grep -qx llmd-lab; then
    bash "$LLMD_LAB/scripts/00-cluster.sh" >/dev/null || { echo "FAIL: kind 클러스터 생성 실패"; return 1; }
  fi
  bash "$LLMD_LAB/scripts/01-install.sh" >"$LLMD_LAB/runs/install.log" 2>&1 || { echo "FAIL: 설치 실패(runs/install.log)"; return 1; }
  lab_forward
}

# 이 실습이 시작한 kubectl만 종료합니다. 재사용된 PID나 별도 터미널은 건드리지 않습니다.
_stop_forward() {
  local file="$LLMD_LAB/runs/port-forward.pid" pid
  [ -f "$file" ] || return 0
  read -r pid < "$file"
  if [[ "$pid" =~ ^[1-9][0-9]*$ ]] &&
     [[ $(ps -p "$pid" -o args=) == *"kubectl --context $LAB_KUBE_CONTEXT -n llmd-lab port-forward --address 127.0.0.1 service/llmd-lab-epp "* ]]; then
    kill "$pid" || return 1
    for _ in {1..50}; do kill -0 "$pid" 2>/dev/null || break; sleep 0.1; done
  fi
  rm -f "$file"
}

lab_forward() {
  local log="$LLMD_LAB/runs/port-forward.log" pid
  _stop_forward || return 1
  k -n llmd-lab rollout status deploy/llmd-lab-epp --timeout=180s || return 1
  nohup bash "$LLMD_LAB/scripts/03-port-forward.sh" >"$log" 2>&1 &
  pid=$!
  echo "$pid" > "$LLMD_LAB/runs/port-forward.pid"
  for _ in {1..60}; do
    kill -0 "$pid" 2>/dev/null || break
    if grep -q 'Forwarding from 127.0.0.1:8001' "$log" &&
       curl -fs --max-time 3 --noproxy '*' -o /dev/null http://127.0.0.1:8001/v1/models; then
      echo "llm-d 준비됨: http://127.0.0.1:8001"
      return 0
    fi
    sleep 2
  done
  echo "FAIL: port-forward 준비 실패(runs/port-forward.log)"
  return 1
}

# 연결 거부나 타임아웃은 HTTP 5xx와 구분합니다.
lab_expect() {
  local name=$1 want=$2 i code
  for i in {1..30}; do
    code=$(curl --noproxy '*' -sS --max-time 4 -o /dev/null -w '%{http_code}' \
      -H 'Content-Type: application/json' -d '{"model":"lab-model","prompt":"routing lab","max_tokens":4}' \
      http://127.0.0.1:8001/v1/completions) || return 1
    echo "$name $i HTTP $code"
    [[ $code == $want ]] && return 0
    sleep 1
  done
  return 1
}

# lab_down: port-forward 종료 + kind 클러스터 삭제(CRD 포함 전부)
lab_down() {
  _stop_forward || return 1
  kind delete cluster --name llmd-lab >/dev/null 2>&1
  if kind get clusters 2>/dev/null | grep -qx llmd-lab; then echo "FAIL: kind 클러스터 llmd-lab이 남아 있음"; return 1; fi
  echo "정리 완료: kind 클러스터 llmd-lab·port-forward 없음 (runs/ 증거 파일은 남김)"
}
# lab_check: InferencePool·simulator Pod 2개·EPP 경유 요청 1건
lab_check() {
  k -n llmd-lab get inferencepool llmd-lab >/dev/null 2>&1 || { echo "FAIL: InferencePool llmd-lab 없음"; return 1; }
  local ready check_dir
  check_dir=$(mktemp -d "$LLMD_LAB/runs/check-XXXXXX") || return 1
  ready=$(k -n llmd-lab get deployment llmd-sim -o jsonpath='{.status.readyReplicas}' 2>/dev/null)
  [ "${ready:-0}" -eq 2 ] || { echo "FAIL: llmd-sim Ready replica ${ready:-0}/2"; return 1; }
  python3 "$LLMD_LAB/../common/client.py" --url http://127.0.0.1:8001 --prompt 'lab check' \
    --out "$check_dir/lab-check.json" >/dev/null 2>&1 || { echo "FAIL: EPP 경유 요청 실패"; return 1; }
  echo "OK: InferencePool, llmd-sim Ready ${ready}, EPP 경유 요청"
}
