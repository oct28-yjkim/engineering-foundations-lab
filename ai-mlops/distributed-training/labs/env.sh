#!/usr/bin/env bash
# 분산 학습 인프라 LAB 환경. 저장소 루트에서: source ai-mlops/distributed-training/labs/env.sh
# Ubuntu·Amazon Linux 공용. 로컬 경로(01·02 강의)는 Docker + Compose v2만 필요합니다(GPU·AWS 계정 없음).
DT_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export DT_LAB
_dt_dc() { docker compose -f "$DT_LAB/slurm/compose.yaml" "$@"; }
# node1 컨테이너 안(/shared/jobs)에서 실행.  n1 sinfo   |   n1 <<'SH' ... SH (여러 줄 스크립트)
# 스크립트는 먼저 다 읽어서 bash -c로 넘깁니다. bash -s로 넘기면 srun이 표준 입력을 가져가 뒤 줄이 사라집니다.
n1() {
  if [ $# -gt 0 ]; then _dt_dc exec -T -w /shared/jobs node1 "$@"; return; fi
  local script; script=$(cat)
  _dt_dc exec -T -w /shared/jobs node1 bash -c "$script" </dev/null
}

# LAB 표준 함수(foundations/lab-standard.md)
# 실패 진단: 노드1의 slurmd 로그(slurmstepd 오류 포함)에서 오류·cgroup 줄
_dt_diag() {
  _dt_dc exec -T node1 sh -c 'grep -iE "error|fatal|cgroup" /var/log/slurm/slurmd.log | tail -25' 2>&1
}
lab_up() {
  _dt_dc up -d --build >/dev/null 2>&1 || { echo "FAIL: docker compose up 실패 (_dt_dc logs로 확인)"; return 1; }
  local i
  for i in $(seq 60); do
    [ "$(n1 sinfo -h -t idle -o %D 2>/dev/null)" = 3 ] && { echo "Slurm 3노드 idle: $(n1 sinfo -V)"; return 0; }
    sleep 2
  done
  echo "FAIL: 120초 안에 3노드가 idle이 되지 않음 — 노드 로그 끝부분:"
  _dt_dc logs --tail 8 2>&1 | grep -iE "error|fatal|cgroup" | tail -12
  return 1
}
lab_down() {
  _dt_dc down -v --remove-orphans >/dev/null 2>&1
  local left
  left=$(docker ps -aq --filter label=com.docker.compose.project=slurm-lab | wc -l)
  [ "$left" = 0 ] || { echo "FAIL: slurm-lab 컨테이너 ${left}개 남음"; return 1; }
  echo "정리 완료: slurm-lab 컨테이너·볼륨·네트워크 없음"
}
lab_check() {
  local out
  # 강의 끝(02의 down -v) 뒤처럼 클러스터가 없으면 먼저 띄움
  [ "$(n1 sinfo -h -t idle -o %D 2>/dev/null)" = 3 ] || lab_up >/dev/null || { echo "FAIL: 클러스터를 띄우지 못함"; return 1; }
  out=$(n1 srun -N3 --ntasks-per-node=1 hostname 2>&1 | sort | tr '\n' ' ')
  [ "$out" = "node1 node2 node3 " ] || { echo "FAIL: srun -N3 hostname = '$out'"; _dt_diag; return 1; }
  n1 bash -c 'munge -n | unmunge' 2>/dev/null | grep -q 'Success (0)' || { echo "FAIL: munge 인증 실패"; return 1; }
  out=$(n1 srun -N2 --ntasks-per-node=1 bash -c 'MASTER_ADDR=node1 MASTER_PORT=29599 python3 ring_allreduce.py --sizes 64K --iters 1' 2>&1)
  echo "$out" | grep -q ' OK$' || { echo "FAIL: ring all-reduce 검사 실패 — $(echo "$out" | tail -1)"; return 1; }
  echo "OK: srun 3노드, munge, ring all-reduce 2 rank"
}
