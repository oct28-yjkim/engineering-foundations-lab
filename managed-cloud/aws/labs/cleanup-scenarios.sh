#!/usr/bin/env bash
# AWS 08~13 업무 시나리오 LAB 정리. 저장소 루트에서:
#   bash managed-cloud/aws/labs/cleanup-scenarios.sh        # 확인 후 삭제
#   bash managed-cloud/aws/labs/cleanup-scenarios.sh --yes  # 묻지 않고 삭제
# 상태 파일(~/.efl-aws-lab.vars)에 저장된 ID와 LabId 태그가 붙은 리소스만 지웁니다.
# VPC Lambda의 네트워크 인터페이스가 정리되는 데 최대 40분 걸릴 수 있어, VPC 삭제는 기다리며 재시도합니다.
set -u
. "$(dirname "$0")/env.sh"

echo "== 지울 대상 (LabId=$LAB_ID, region=$AWS_REGION)"
echo "TGW=${TGW_ID:-없음} VPC=${VPC_SHARED:-} ${VPC_A:-} ${VPC_B:-} NLB=${NLB_ARN:-없음} ZONE=${ZONE_ID:-없음} TRAIL=${TRAIL_BUCKET:-없음}"
if [ "${1:-}" != "--yes" ]; then
  read -r -p "08~13 리소스를 모두 삭제할까요? (yes 입력) " ans; [ "$ans" = "yes" ] || { echo "취소"; exit 1; }
fi
run() { echo "+ $*"; "$@" >/dev/null 2>&1 || echo "  (실패 또는 이미 없음 — 계속)"; }

# 1) 13: GuardDuty(이 LAB이 만든 경우만)·추적·버킷
[ -n "${GD_CREATED_BY_LAB:-}" ] && run aws guardduty delete-detector --detector-id "$GD_CREATED_BY_LAB"
run aws cloudtrail stop-logging --name "$PREFIX-trail"
run aws cloudtrail delete-trail --name "$PREFIX-trail"
[ -n "${TRAIL_BUCKET:-}" ] && run aws s3 rb "s3://$TRAIL_BUCKET" --force

# 2) 11: 사설 호스팅 영역(레코드 먼저)
if [ -n "${ZONE_ID:-}" ] && aws route53 get-hosted-zone --id "$ZONE_ID" >/dev/null 2>&1; then
  [ -f "$LAB_DIR/weights.json" ] && sed 's/"UPSERT"/"DELETE"/g' "$LAB_DIR/weights.json" > "$LAB_DIR/weights-del.json" && \
    run aws route53 change-resource-record-sets --hosted-zone-id "$ZONE_ID" --change-batch "file://$LAB_DIR/weights-del.json"
  run aws route53 delete-hosted-zone --id "$ZONE_ID"
fi

# 3) 12: Flow Logs·로그 그룹·전달 역할
if [ -n "${FLOW_LG:-}" ]; then
  for f in $(aws ec2 describe-flow-logs --filter "Name=log-group-name,Values=$FLOW_LG" --query 'FlowLogs[].FlowLogId' --output text); do
    run aws ec2 delete-flow-logs --flow-log-ids "$f"; done
  run aws logs delete-log-group --log-group-name "$FLOW_LG"
fi
run aws iam delete-role-policy --role-name "$PREFIX-flowlogs" --policy-name deliver
run aws iam delete-role --role-name "$PREFIX-flowlogs"

# 4) 10·11: 부하 분산기 → 대상 그룹
LBS=""
for v in NLB_ARN ALB_BLUE_ARN ALB_GREEN_ARN; do
  [ -n "${!v:-}" ] && { run aws elbv2 delete-load-balancer --load-balancer-arn "${!v}"; LBS="$LBS ${!v}"; }
done
[ -n "$LBS" ] && aws elbv2 wait load-balancers-deleted --load-balancer-arns $LBS 2>/dev/null
sleep 10
for v in TG_NLB TG_BLUE_ARN TG_GREEN_ARN; do [ -n "${!v:-}" ] && run aws elbv2 delete-target-group --target-group-arn "${!v}"; done

# 5) Lambda·실행 역할
for fn in probe blue green; do run aws lambda delete-function --function-name "$PREFIX-$fn"; done
for p in service-role/AWSLambdaBasicExecutionRole service-role/AWSLambdaVPCAccessExecutionRole; do
  run aws iam detach-role-policy --role-name "$PREFIX-lambda" --policy-arn "arn:aws:iam::aws:policy/$p"; done
run aws iam delete-role --role-name "$PREFIX-lambda"

# 6) Reachability Analyzer 분석·경로
for p in $(aws ec2 describe-network-insights-paths --filters "Name=tag:LabId,Values=$LAB_ID" \
    --query 'NetworkInsightsPaths[].NetworkInsightsPathId' --output text); do
  for a in $(aws ec2 describe-network-insights-analyses --network-insights-path-id "$p" \
      --query 'NetworkInsightsAnalyses[].NetworkInsightsAnalysisId' --output text); do
    run aws ec2 delete-network-insights-analysis --network-insights-analysis-id "$a"; done
  run aws ec2 delete-network-insights-path --network-insights-path-id "$p"
done

# 7) 테스트 ENI
for v in ENI_SHARED ENI_A ENI_B; do [ -n "${!v:-}" ] && run aws ec2 delete-network-interface --network-interface-id "${!v}"; done

# 8) TGW: attachment → 라우팅 표 → TGW
if [ -n "${TGW_ID:-}" ]; then
  [ -n "${RT_SHARED:-}" ] && [ -n "${PL_SPOKES:-}" ] && \
    run aws ec2 delete-route --route-table-id "$RT_SHARED" --destination-prefix-list-id "$PL_SPOKES"
  for v in ATT_SHARED ATT_A ATT_B; do [ -n "${!v:-}" ] && run aws ec2 delete-transit-gateway-vpc-attachment --transit-gateway-attachment-id "${!v}"; done
  for v in ATT_SHARED ATT_A ATT_B; do
    [ -z "${!v:-}" ] && continue
    for _ in $(seq 1 60); do
      st=$(aws ec2 describe-transit-gateway-vpc-attachments --transit-gateway-attachment-ids "${!v}" \
        --query 'TransitGatewayVpcAttachments[0].State' --output text 2>/dev/null)
      case "$st" in deleted|None|"") break;; esac; echo "  ${!v}: $st"; sleep 10
    done
  done
  for v in RT_SPOKES RT_HUB; do [ -n "${!v:-}" ] && run aws ec2 delete-transit-gateway-route-table --transit-gateway-route-table-id "${!v}"; done
  run aws ec2 delete-transit-gateway --transit-gateway-id "$TGW_ID"
fi

# 9) VPC 3개: Lambda ENI가 사라질 때까지 기다린 뒤 SG·서브넷·VPC
for v in VPC_SHARED VPC_A VPC_B; do
  vpc="${!v:-}"; [ -z "$vpc" ] && continue
  aws ec2 describe-vpcs --vpc-ids "$vpc" >/dev/null 2>&1 || continue
  for i in $(seq 1 80); do
    n=$(aws ec2 describe-network-interfaces --filters "Name=vpc-id,Values=$vpc" --query 'length(NetworkInterfaces)' --output text)
    [ "$n" = "0" ] && break
    echo "  $vpc: 남은 네트워크 인터페이스 $n개 (Lambda·ELB 정리 대기 $((i*30))초)"; sleep 30
  done
  for sg in $(aws ec2 describe-security-groups --filters "Name=vpc-id,Values=$vpc" \
      --query 'SecurityGroups[?GroupName!=`default`].GroupId' --output text); do
    run aws ec2 delete-security-group --group-id "$sg"; done
  for sn in $(aws ec2 describe-subnets --filters "Name=vpc-id,Values=$vpc" --query 'Subnets[].SubnetId' --output text); do
    run aws ec2 delete-subnet --subnet-id "$sn"; done
  run aws ec2 delete-vpc --vpc-id "$vpc"
done

# 10) 사설 대역 목록 (참조하던 SG·경로가 사라진 뒤)
for v in PL_INTERNAL PL_SPOKES; do [ -n "${!v:-}" ] && run aws ec2 delete-managed-prefix-list --prefix-list-id "${!v}"; done

# 11) 08: 역할·권한 경계·SCP·OU
[ -n "${CLUSTER:-}" ] && [ -n "${DEPLOYER_ARN:-}" ] && \
  run aws eks delete-access-entry --cluster-name "$CLUSTER" --principal-arn "$DEPLOYER_ARN"
run aws iam detach-role-policy --role-name "$PREFIX-deployer" --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
run aws iam delete-role --role-name "$PREFIX-deployer"
[ -n "${BOUNDARY_ARN:-}" ] && run aws iam delete-policy --policy-arn "$BOUNDARY_ARN"
if [ -n "${SCP_ID:-}" ]; then
  [ -n "${OU_ID:-}" ] && run aws organizations detach-policy --policy-id "$SCP_ID" --target-id "$OU_ID"
  run aws organizations delete-policy --policy-id "$SCP_ID"
fi
[ -n "${OU_ID:-}" ] && run aws organizations delete-organizational-unit --organizational-unit-id "$OU_ID"

echo "== 남은 LabId 리소스 (비어 있어야 정상, 태그 색인은 몇 분 늦을 수 있음)"
lab_resources
echo "00~07 리소스는 managed-cloud/aws/labs/cleanup.sh 로 정리합니다."
