#!/usr/bin/env bash
# AWS 매니지드 클라우드 LAB 전체 정리. 저장소 루트에서:
#   bash managed-cloud/aws/labs/cleanup.sh        # 확인 후 삭제
#   bash managed-cloud/aws/labs/cleanup.sh --yes  # 묻지 않고 삭제
# 이 LAB이 만든 리소스(LabId 태그 / 상태 파일의 ID)만 지웁니다. 예산(efl-monthly-10usd)은 남깁니다.
set -u
. "$(dirname "$0")/env.sh"

echo "== 지울 대상 (LabId=$LAB_ID, region=$AWS_REGION)"
lab_resources
echo "EKS: ${CLUSTER:-없음}  RDS: ${DB:-없음}  VPC: ${VPC_ID:-없음}  NAT: ${NAT_ID:-없음}"
if [ "${1:-}" != "--yes" ]; then
  read -r -p "모두 삭제할까요? (yes 입력) " ans; [ "$ans" = "yes" ] || { echo "취소"; exit 1; }
fi

run() { echo "+ $*"; "$@" || echo "  (실패 또는 이미 없음 — 계속)"; }

# 1) EKS (LoadBalancer Service 먼저 지워 ELB·ENI가 남지 않게)
if [ -n "${CLUSTER:-}" ] && aws eks describe-cluster --name "$CLUSTER" >/dev/null 2>&1; then
  aws eks update-kubeconfig --name "$CLUSTER" >/dev/null 2>&1 && \
    kubectl delete svc --all-namespaces --field-selector spec.type=LoadBalancer --ignore-not-found
  run eksctl delete cluster --name "$CLUSTER" --region "$AWS_REGION" --wait
fi
if [ -n "${POD_ROLE:-}" ]; then
  run aws iam detach-role-policy --role-name "$POD_ROLE" --policy-arn arn:aws:iam::aws:policy/AmazonS3ReadOnlyAccess
  run aws iam delete-role --role-name "$POD_ROLE"
fi
for r in "$PREFIX-readonly"; do
  aws iam get-role --role-name "$r" >/dev/null 2>&1 && {
    run aws iam detach-role-policy --role-name "$r" --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
    run aws iam delete-role --role-name "$r"; }
done

# 2) RDS (복원본 → 원본 → 수동 스냅샷 → 서브넷 그룹)
if [ -n "${DB:-}" ]; then
  for d in "$DB-restored" "$DB"; do
    aws rds describe-db-instances --db-instance-identifier "$d" >/dev/null 2>&1 && \
      run aws rds delete-db-instance --db-instance-identifier "$d" --skip-final-snapshot --delete-automated-backups
  done
  for d in "$DB-restored" "$DB"; do aws rds wait db-instance-deleted --db-instance-identifier "$d" 2>/dev/null; done
  for s in $(aws rds describe-db-snapshots --snapshot-type manual \
      --query "DBSnapshots[?starts_with(DBSnapshotIdentifier,'$DB')].DBSnapshotIdentifier" --output text); do
    run aws rds delete-db-snapshot --db-snapshot-identifier "$s"
  done
  run aws rds delete-db-subnet-group --db-subnet-group-name "$PREFIX-dbsubnet"
fi

# 3) 관측
run aws cloudwatch delete-alarms --alarm-names "$PREFIX-rds-cpu-high"
[ -n "${TOPIC_ARN:-}" ] && run aws sns delete-topic --topic-arn "$TOPIC_ARN"
for lg in "/aws/rds/instance/${DB:-x}/postgresql" "/aws/eks/${CLUSTER:-x}/cluster"; do
  aws logs describe-log-groups --log-group-name-prefix "$lg" --query 'logGroups[0]' --output text | grep -q . && \
    run aws logs delete-log-group --log-group-name "$lg"
done

# 4) 네트워크 (의존 순서: Flow Log → NAT → EIP → 라우팅 → SG → 서브넷 → IGW → VPC)
if [ -n "${VPC_ID:-}" ] && aws ec2 describe-vpcs --vpc-ids "$VPC_ID" >/dev/null 2>&1; then
  for f in $(aws ec2 describe-flow-logs --filter "Name=resource-id,Values=$VPC_ID" --query 'FlowLogs[].FlowLogId' --output text); do
    run aws ec2 delete-flow-logs --flow-log-ids "$f"; done
  for n in $(aws ec2 describe-nat-gateways --filter "Name=vpc-id,Values=$VPC_ID" "Name=state,Values=available,pending" \
      --query 'NatGateways[].NatGatewayId' --output text); do
    run aws ec2 delete-nat-gateway --nat-gateway-id "$n"
    aws ec2 wait nat-gateway-deleted --nat-gateway-ids "$n"
  done
  [ -n "${EIP_ALLOC:-}" ] && run aws ec2 release-address --allocation-id "$EIP_ALLOC"
  for rt in $(aws ec2 describe-route-tables --filters "Name=vpc-id,Values=$VPC_ID" \
      --query 'RouteTables[?!(Associations[?Main])].RouteTableId' --output text); do
    for a in $(aws ec2 describe-route-tables --route-table-ids "$rt" --query 'RouteTables[0].Associations[].RouteTableAssociationId' --output text); do
      run aws ec2 disassociate-route-table --association-id "$a"; done
    run aws ec2 delete-route-table --route-table-id "$rt"
  done
  for sg in $(aws ec2 describe-security-groups --filters "Name=vpc-id,Values=$VPC_ID" \
      --query 'SecurityGroups[?GroupName!=`default`].GroupId' --output text); do
    run aws ec2 delete-security-group --group-id "$sg"; done
  for sn in $(aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VPC_ID" --query 'Subnets[].SubnetId' --output text); do
    run aws ec2 delete-subnet --subnet-id "$sn"; done
  for igw in $(aws ec2 describe-internet-gateways --filters "Name=attachment.vpc-id,Values=$VPC_ID" \
      --query 'InternetGateways[].InternetGatewayId' --output text); do
    run aws ec2 detach-internet-gateway --internet-gateway-id "$igw" --vpc-id "$VPC_ID"
    run aws ec2 delete-internet-gateway --internet-gateway-id "$igw"
  done
  run aws ec2 delete-vpc --vpc-id "$VPC_ID"
fi
[ -n "${FLOW_BUCKET:-}" ] && run aws s3 rb "s3://$FLOW_BUCKET" --force

echo "== 30초 후 남은 LabId 리소스 (비어 있어야 정상, 태그 색인은 몇 분 늦을 수 있음)"
sleep 30; lab_resources
echo "상태 파일을 지우려면: rm -f $LAB_STATE $LAB_VARS"
