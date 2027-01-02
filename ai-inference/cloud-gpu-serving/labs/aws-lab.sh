#!/usr/bin/env bash
# AWS GPU LAB 공용 도우미. 저장소 루트에서:  source <코스>/labs/aws-lab.sh
#
#   tut_get              튜토리얼 원본(awslabs/accelerated-compute-tutorials)을 고정 커밋으로 받기
#   quota_check          G·VT / P 인스턴스 vCPU 한도 확인 (Service Quotas)
#   offered <type>       리전에서 인스턴스 타입을 파는 AZ 목록
#   lab_start <이름> <시간당USD>   요금 미터 시작
#   lab_cost <이름>      시작 후 경과 시간 × 시간당 요금
#   gpu_left             아직 켜져 있는 GPU·가속기 인스턴스 (정리 확인용)
#   cluster_left         남아 있는 EKS 클러스터
#
# 요금 기준: AWS Price List, us-east-2 온디맨드, 2026-12-01 적용분. 실제 청구는 EBS·EFS·NAT·
# 데이터 전송이 더해지므로 미터 값보다 조금 큽니다.

: "${AWS_REGION:=us-east-2}"
export AWS_REGION
REPO_ROOT=$(git rev-parse --show-toplevel 2>/dev/null || pwd)
LAB_WS="$REPO_ROOT/lab-workspaces/aws-gpu"
TUT_REPO=https://github.com/awslabs/accelerated-compute-tutorials.git
TUT_REF=f7ac3b2b75e17d2a3ae20e4821c879d4af3809ac   # 2026-12-02 main
TUT_DIR="$LAB_WS/accelerated-compute-tutorials"
TUT_LABS="$TUT_DIR/docs/en/ai-infra/orchestration"
mkdir -p "$LAB_WS/meter"

tut_get() {
  if [ -d "$TUT_DIR/.git" ]; then
    echo "이미 있음: $TUT_DIR ($(git -C "$TUT_DIR" rev-parse --short HEAD))"
    return 0
  fi
  git init -q "$TUT_DIR"
  git -C "$TUT_DIR" fetch -q --depth 1 "$TUT_REPO" "$TUT_REF"
  git -C "$TUT_DIR" checkout -q FETCH_HEAD
  echo "받음: $TUT_DIR @ ${TUT_REF:0:7}"
  ls "$TUT_LABS"
}

quota_check() {
  # L-DB2E81BA = Running On-Demand G and VT instances, L-417A185B = Running On-Demand P instances
  for code in L-DB2E81BA L-417A185B; do
    aws service-quotas get-service-quota --region "$AWS_REGION" \
      --service-code ec2 --quota-code "$code" \
      --query '[Quota.QuotaName, Quota.Value]' --output text
  done
}

offered() {
  aws ec2 describe-instance-type-offerings --region "$AWS_REGION" \
    --location-type availability-zone --filters "Name=instance-type,Values=$1" \
    --query 'InstanceTypeOfferings[*].Location' --output text
}

lab_start() {
  local name=$1 rate=$2
  [ -n "$name" ] && [ -n "$rate" ] || { echo "사용법: lab_start <이름> <시간당USD>"; return 1; }
  printf '%s %s\n' "$(date +%s)" "$rate" > "$LAB_WS/meter/$name"
  echo "미터 시작: $name, \$$rate/h ($(date '+%H:%M'))"
}

lab_cost() {
  local f="$LAB_WS/meter/$1"
  [ -f "$f" ] || { echo "미터 없음: $1"; return 1; }
  read -r t0 rate < "$f"
  awk -v t0="$t0" -v now="$(date +%s)" -v r="$rate" -v n="$1" 'BEGIN {
    h = (now - t0) / 3600
    printf "%s: %.2f시간 경과 × $%s/h = 약 $%.2f\n", n, h, r, h * r }'
}

gpu_left() {
  aws ec2 describe-instances --region "$AWS_REGION" \
    --filters "Name=instance-state-name,Values=pending,running,stopping" \
              "Name=instance-type,Values=g4dn.*,g5.*,g6.*,g6e.*,p4d.*,p5.*,p5en.*,p6-*,trn1.*,trn2.*,inf2.*" \
    --query 'Reservations[].Instances[].[InstanceId,InstanceType,State.Name,LaunchTime]' --output table
}

cluster_left() {
  aws eks list-clusters --region "$AWS_REGION" --query clusters --output text
}
