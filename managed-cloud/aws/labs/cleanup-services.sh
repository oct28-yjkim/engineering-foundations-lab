#!/usr/bin/env bash
# AWS 14~21 서비스 LAB 정리. 저장소 루트에서:
#   bash managed-cloud/aws/labs/cleanup-services.sh        # 확인 후 삭제
#   bash managed-cloud/aws/labs/cleanup-services.sh --yes  # 묻지 않고 삭제
# 16은 09의 VPC에, 14는 02의 VPC에 리소스를 만들므로 이 스크립트를 cleanup-scenarios.sh·cleanup.sh보다 먼저 실행하세요.
# 상태 파일(~/.efl-aws-lab.vars)에 저장된 ID와 $PREFIX 이름만 지웁니다. 없는 리소스는 건너뜁니다.
set -u
. "$(dirname "$0")/env.sh"

echo "== 지울 대상 (LabId=$LAB_ID, region=$AWS_REGION)"
echo "ECS=$PREFIX/web ALB=${WEB_ALB:-없음} Glue=${GLUE_DB:-없음} Resolver=${EP_OUT:-} ${EP_IN:-} StackSet=$PREFIX-baseline"
echo "Pipeline=$PREFIX-web Queue=${Q_URL:-없음} SageMaker=$PREFIX-sk CloudFront=${DIST_ID:-없음}"
if [ "${1:-}" != "--yes" ]; then
  read -r -p "14~21 리소스를 모두 삭제할까요? (yes 입력) " ans; [ "$ans" = "yes" ] || { echo "취소"; exit 1; }
fi
run() { echo "+ $*"; "$@" >/dev/null 2>&1 || echo "  (실패 또는 이미 없음 — 계속)"; }
del_role() {  # 관리형 정책 분리 → 인라인 정책 삭제 → 역할 삭제
  local r="$1" p
  aws iam get-role --role-name "$r" >/dev/null 2>&1 || return 0
  for p in $(aws iam list-attached-role-policies --role-name "$r" --query 'AttachedPolicies[].PolicyArn' --output text); do
    run aws iam detach-role-policy --role-name "$r" --policy-arn "$p"; done
  for p in $(aws iam list-role-policies --role-name "$r" --query 'PolicyNames[]' --output text); do
    run aws iam delete-role-policy --role-name "$r" --policy-name "$p"; done
  run aws iam delete-role --role-name "$r"
}
empty_bucket() {  # 버전까지 비우고 버킷 삭제
  local b="$1"
  aws s3api head-bucket --bucket "$b" >/dev/null 2>&1 || return 0
  python3 - "$b" <<'EOF'
import json, subprocess, sys
b = sys.argv[1]
while True:
    out = subprocess.run(["aws", "s3api", "list-object-versions", "--bucket", b, "--max-items", "500", "--output", "json"],
                         capture_output=True, text=True).stdout or "{}"
    d = json.loads(out)
    objs = [{"Key": o["Key"], "VersionId": o["VersionId"]} for o in d.get("Versions", []) + d.get("DeleteMarkers", [])]
    if not objs:
        break
    subprocess.run(["aws", "s3api", "delete-objects", "--bucket", b, "--delete", json.dumps({"Objects": objs, "Quiet": True})],
                   capture_output=True)
EOF
  run aws s3 rb "s3://$b" --force
}

# 21) CloudFront·WAF·OAC (비활성화 → 배포 완료 대기 → 삭제, 15~30분)
if [ -n "${DIST_ID:-}" ] && aws cloudfront get-distribution --id "$DIST_ID" >/dev/null 2>&1; then
  aws cloudfront get-distribution-config --id "$DIST_ID" > "$LAB_DIR/dc-clean.json"
  ETAG=$(python3 -c "import json;d=json.load(open('$LAB_DIR/dc-clean.json'));c=d['DistributionConfig'];c['Enabled']=False;c['WebACLId']='';json.dump(c,open('$LAB_DIR/dc-clean-off.json','w'));print(d['ETag'])")
  run aws cloudfront update-distribution --id "$DIST_ID" --if-match "$ETAG" --distribution-config "file://$LAB_DIR/dc-clean-off.json"
  echo "  CloudFront 비활성화 전파 대기(최대 30분)"; aws cloudfront wait distribution-deployed --id "$DIST_ID" 2>/dev/null
  run aws cloudfront delete-distribution --id "$DIST_ID" \
    --if-match "$(aws cloudfront get-distribution --id "$DIST_ID" --query ETag --output text)"
fi
if [ -n "${WAF_ID:-}" ]; then
  LOCK=$(aws wafv2 get-web-acl --region us-east-1 --scope CLOUDFRONT --name "$PREFIX-cf" --id "$WAF_ID" --query LockToken --output text 2>/dev/null)
  [ -n "$LOCK" ] && run aws wafv2 delete-web-acl --region us-east-1 --scope CLOUDFRONT --name "$PREFIX-cf" --id "$WAF_ID" --lock-token "$LOCK"
fi
[ -n "${OAC_ID:-}" ] && run aws cloudfront delete-origin-access-control --id "$OAC_ID" \
  --if-match "$(aws cloudfront get-origin-access-control --id "$OAC_ID" --query ETag --output text 2>/dev/null)"
[ -n "${SITE_BUCKET:-}" ] && empty_bucket "$SITE_BUCKET"

# 20) SageMaker·Bedrock 호출 로깅
run aws sagemaker delete-endpoint --endpoint-name "$PREFIX-sk"
run aws sagemaker delete-endpoint-config --endpoint-config-name "$PREFIX-sk-serverless"
run aws sagemaker delete-model --model-name "$PREFIX-sk"
if [ -n "${BR_LOGGING_BY_LAB:-}" ]; then
  run aws bedrock delete-model-invocation-logging-configuration
  run aws logs delete-log-group --log-group-name "/efl/bedrock/$PREFIX"
fi
del_role "$PREFIX-sagemaker"; del_role "$PREFIX-bedrock-log"
[ -n "${ML_BUCKET:-}" ] && empty_bucket "$ML_BUCKET"

# 19) 이벤트·메시징 (이벤트 소스 매핑 먼저: SQS 폴링 중지)
run aws scheduler delete-schedule --name "$PREFIX-tick"
run aws events remove-targets --rule "$PREFIX-orders" --ids q
run aws events delete-rule --name "$PREFIX-orders"
[ -n "${API_ID:-}" ] && run aws apigatewayv2 delete-api --api-id "$API_ID"
[ -n "${ESM_UUID:-}" ] && run aws lambda delete-event-source-mapping --uuid "$ESM_UUID"
for fn in worker ingest; do run aws lambda delete-function --function-name "$PREFIX-$fn"; done
[ -n "${SUB_ARN:-}" ] && run aws sns unsubscribe --subscription-arn "$SUB_ARN"
[ -n "${TOPIC_ARN:-}" ] && run aws sns delete-topic --topic-arn "$TOPIC_ARN"
for q in "${Q_URL:-}" "${DLQ_URL:-}"; do [ -n "$q" ] && run aws sqs delete-queue --queue-url "$q"; done
del_role "$PREFIX-msg"; del_role "$PREFIX-scheduler"
run aws logs delete-log-group --log-group-name "/aws/lambda/$PREFIX-worker"
run aws logs delete-log-group --log-group-name "/aws/lambda/$PREFIX-ingest"

# 18) CodePipeline·CodeBuild·ECR
run aws codepipeline delete-pipeline --name "$PREFIX-web"
run aws codebuild delete-project --name "$PREFIX-web"
run aws ecr delete-repository --repository-name "$PREFIX-web" --force
run aws logs delete-log-group --log-group-name "/aws/codebuild/$PREFIX-web"
del_role "$PREFIX-codepipeline"; del_role "$PREFIX-codebuild"
[ -n "${CICD_BUCKET:-}" ] && empty_bucket "$CICD_BUCKET"

# 17) StackSet (인스턴스 삭제 → StackSet 삭제)·미리 보기 스택
if aws cloudformation describe-stack-set --stack-set-name "$PREFIX-baseline" >/dev/null 2>&1; then
  OP=$(aws cloudformation delete-stack-instances --stack-set-name "$PREFIX-baseline" --accounts "$ACCOUNT_ID" \
    --regions us-east-1 ap-northeast-2 --no-retain-stacks --query OperationId --output text 2>/dev/null)
  for _ in $(seq 1 60); do
    st=$(aws cloudformation describe-stack-set-operation --stack-set-name "$PREFIX-baseline" --operation-id "$OP" \
      --query StackSetOperation.Status --output text 2>/dev/null)
    case "$st" in SUCCEEDED|FAILED|STOPPED|"") break;; esac; sleep 10
  done
  run aws cloudformation delete-stack-set --stack-set-name "$PREFIX-baseline"
fi
run aws cloudformation delete-stack --stack-name "$PREFIX-preview"
del_role "$PREFIX-cfn-ss-exec"; del_role "$PREFIX-cfn-ss-admin"

# 16) Route 53 Resolver·DNS Firewall·쿼리 로그·사설 존
if [ -n "${RULE:-}" ]; then
  [ -n "${RAM_SHARE:-}" ] && run aws ram delete-resource-share --resource-share-arn "$RAM_SHARE"
  run aws route53resolver disassociate-resolver-rule --resolver-rule-id "$RULE" --vpc-id "${VPC_A:-none}"
  sleep 20; run aws route53resolver delete-resolver-rule --resolver-rule-id "$RULE"
fi
for ep in "${EP_OUT:-}" "${EP_IN:-}"; do [ -n "$ep" ] && run aws route53resolver delete-resolver-endpoint --resolver-endpoint-id "$ep"; done
if [ -n "${FRGA:-}" ]; then
  run aws route53resolver disassociate-firewall-rule-group --firewall-rule-group-association-id "$FRGA"
  for _ in $(seq 1 30); do
    aws route53resolver get-firewall-rule-group-association --firewall-rule-group-association-id "$FRGA" >/dev/null 2>&1 || break; sleep 10
  done
fi
if [ -n "${FRG:-}" ]; then
  for r in $(aws route53resolver list-firewall-rules --firewall-rule-group-id "$FRG" \
      --query 'FirewallRules[].FirewallDomainListId' --output text 2>/dev/null); do
    run aws route53resolver delete-firewall-rule --firewall-rule-group-id "$FRG" --firewall-domain-list-id "$r"; done
  run aws route53resolver delete-firewall-rule-group --firewall-rule-group-id "$FRG"
fi
[ -n "${DL:-}" ] && run aws route53resolver delete-firewall-domain-list --firewall-domain-list-id "$DL"
if [ -n "${QLC:-}" ]; then
  run aws route53resolver disassociate-resolver-query-log-config --resolver-query-log-config-id "$QLC" --resource-id "${VPC_A:-none}"
  sleep 10; run aws route53resolver delete-resolver-query-log-config --resolver-query-log-config-id "$QLC"
fi
run aws logs delete-log-group --log-group-name "/efl/dns/$PREFIX"
if [ -n "${CORP_ZONE:-}" ] && aws route53 get-hosted-zone --id "$CORP_ZONE" >/dev/null 2>&1; then
  [ -f "$LAB_DIR/corp-a.json" ] && sed 's/"UPSERT"/"DELETE"/' "$LAB_DIR/corp-a.json" > "$LAB_DIR/corp-a-del.json" && \
    run aws route53 change-resource-record-sets --hosted-zone-id "$CORP_ZONE" --change-batch "file://$LAB_DIR/corp-a-del.json"
  run aws route53 delete-hosted-zone --id "$CORP_ZONE"
fi
echo "  Resolver 엔드포인트 ENI 정리 대기"; sleep 60
for sg in "${SG_DNS_IN:-}" "${SG_DNS_OUT:-}"; do [ -n "$sg" ] && run aws ec2 delete-security-group --group-id "$sg"; done

# 15) Glue·Athena
run aws glue delete-job --job-name "$PREFIX-to-parquet"
run aws glue delete-crawler --name "$PREFIX-raw"
[ -n "${GLUE_DB:-}" ] && run aws glue delete-database --name "$GLUE_DB"
del_role "$PREFIX-glue"
[ -n "${LAKE_BUCKET:-}" ] && empty_bucket "$LAKE_BUCKET"

# 14) ECS 서비스·ALB·ECR 캐시·비밀·KMS
run aws application-autoscaling deregister-scalable-target --service-namespace ecs \
  --resource-id "service/$PREFIX/web" --scalable-dimension ecs:service:DesiredCount
if aws ecs describe-services --cluster "$PREFIX" --services web --query 'services[0].status' --output text 2>/dev/null | grep -q ACTIVE; then
  run aws ecs update-service --cluster "$PREFIX" --service web --desired-count 0
  run aws ecs delete-service --cluster "$PREFIX" --service web --force
  aws ecs wait services-inactive --cluster "$PREFIX" --services web 2>/dev/null
fi
run aws ecs delete-cluster --cluster "$PREFIX"
if [ -n "${WEB_ALB:-}" ]; then
  run aws elbv2 delete-load-balancer --load-balancer-arn "$WEB_ALB"
  aws elbv2 wait load-balancers-deleted --load-balancer-arns "$WEB_ALB" 2>/dev/null; sleep 10
fi
[ -n "${WEB_TG:-}" ] && run aws elbv2 delete-target-group --target-group-arn "$WEB_TG"
sleep 30   # 태스크 ENI 정리
for sg in "${SG_TASK:-}" "${SG_WEB_ALB:-}"; do [ -n "$sg" ] && run aws ec2 delete-security-group --group-id "$sg"; done
TDS=$(aws ecs list-task-definitions --family-prefix "$PREFIX-web" --query 'taskDefinitionArns[]' --output text 2>/dev/null)
for td in $TDS; do run aws ecs deregister-task-definition --task-definition "$td"; done
[ -n "$TDS" ] && run aws ecs delete-task-definitions --task-definitions $TDS
for r in $(aws ecr describe-repositories --query "repositories[?starts_with(repositoryName,'$PREFIX-pub/')].repositoryName" --output text 2>/dev/null); do
  run aws ecr delete-repository --repository-name "$r" --force; done
run aws ecr delete-pull-through-cache-rule --ecr-repository-prefix "$PREFIX-pub"
[ -n "${SECRET_ARN:-}" ] && run aws secretsmanager delete-secret --secret-id "$SECRET_ARN" --force-delete-without-recovery
run aws ssm delete-parameter --name "/$PREFIX/greeting"
run aws logs delete-log-group --log-group-name "/efl/ecs/$PREFIX-web"
del_role "$PREFIX-ecs-exec"
if [ -n "${KMS_KEY:-}" ]; then
  run aws kms delete-alias --alias-name "alias/$PREFIX-app"
  run aws kms schedule-key-deletion --key-id "$KMS_KEY" --pending-window-in-days 7
fi

echo "== 남은 LabId 태그 리소스 (태그 API는 삭제 반영이 몇 분 늦을 수 있음)"
lab_resources
echo "다음: 09~13을 했다면 cleanup-scenarios.sh, 00~07을 했다면 cleanup.sh"
