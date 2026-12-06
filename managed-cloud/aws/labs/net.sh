# AWS 08~21 업무 시나리오 LAB 공통 함수. env.sh 다음에 source 합니다.
#   source managed-cloud/aws/labs/env.sh
#   source managed-cloud/aws/labs/net.sh

# wait_for "설명" 기대값 명령... : 명령 출력이 기대값이 될 때까지 10초 간격, 최대 15분 기다림
wait_for() {
  local what="$1" want="$2"; shift 2
  local i got max=90
  [ -n "${CHECK_LOG:-}" ] && max=1     # check_cli.py 문법 검사 중에는 한 번만
  for i in $(seq 1 "$max"); do
    got=$("$@" 2>/dev/null)
    [ "$got" = "$want" ] && { echo "$what: $got"; return 0; }
    echo "$what: ${got:-?} (기다리는 중 $((i*10))초)"; sleep 10
  done
  echo "$what: 시간 초과"; return 1
}

tgw_state()     { aws ec2 describe-transit-gateways --transit-gateway-ids "$1" --query 'TransitGateways[0].State' --output text; }
tgw_att_state() { aws ec2 describe-transit-gateway-vpc-attachments --transit-gateway-attachment-ids "$1" --query 'TransitGatewayVpcAttachments[0].State' --output text; }

# reach 이름 출발ENI 목적지(ENI ID 또는 IP) 포트 : Reachability Analyzer 분석 1회($0.10)
reach() {
  local name="$1" src="$2" dst="$3" port="$4" path ana st
  if [[ "$dst" == eni-* ]]; then
    path=$(aws ec2 create-network-insights-path --source "$src" --destination "$dst" --protocol tcp --destination-port "$port" \
      --tag-specifications "$(tagspec network-insights-path "$PREFIX-$name")" --query NetworkInsightsPath.NetworkInsightsPathId --output text)
  else
    path=$(aws ec2 create-network-insights-path --source "$src" --destination-ip "$dst" --protocol tcp --destination-port "$port" \
      --tag-specifications "$(tagspec network-insights-path "$PREFIX-$name")" --query NetworkInsightsPath.NetworkInsightsPathId --output text)
  fi
  ana=$(aws ec2 start-network-insights-analysis --network-insights-path-id "$path" \
    --query NetworkInsightsAnalysis.NetworkInsightsAnalysisId --output text)
  for _ in $(seq 1 "$([ -n "${CHECK_LOG:-}" ] && echo 1 || echo 30)"); do
    st=$(aws ec2 describe-network-insights-analyses --network-insights-analysis-ids "$ana" \
      --query 'NetworkInsightsAnalyses[0].Status' --output text)
    [ "$st" != "running" ] && break; sleep 5
  done
  echo "== $name: 상태=$st, 경로 있음=$(aws ec2 describe-network-insights-analyses --network-insights-analysis-ids "$ana" \
    --query 'NetworkInsightsAnalyses[0].NetworkPathFound' --output text)"
  echo "-- 지나간 구성 요소"
  aws ec2 describe-network-insights-analyses --network-insights-analysis-ids "$ana" \
    --query 'NetworkInsightsAnalyses[0].ForwardPathComponents[].[SequenceNumber,Component.Id]' --output text
  echo "-- 막힌 이유(경로가 없을 때)"
  aws ec2 describe-network-insights-analyses --network-insights-analysis-ids "$ana" \
    --query 'NetworkInsightsAnalyses[0].Explanations[].[ExplanationCode,Component.Id,SecurityGroup.Id,TransitGatewayRouteTable.Id]' --output text
}

# probe URL [횟수] [간격초] : spoke-a VPC 안의 테스트 Lambda가 URL을 여러 번 호출하고 응답별 개수를 돌려줌
probe() {
  printf '{"url":"%s","count":%s,"interval":%s}' "$1" "${2:-10}" "${3:-0}" > "$LAB_DIR/probe-req.json"
  aws lambda invoke --function-name "$PREFIX-probe" --payload "fileb://$LAB_DIR/probe-req.json" \
    "$LAB_DIR/probe-out.json" --query StatusCode --output text >/dev/null && cat "$LAB_DIR/probe-out.json"; echo
}

# 접두사 목록의 현재 버전 번호
pl_version() { aws ec2 describe-managed-prefix-lists --prefix-list-ids "$1" --query 'PrefixLists[0].Version' --output text; }

# AWS 10·11에서 쓰는 함수 (강의 10-2·10-3에 같은 코드가 설명과 함께 있음)
mk_backend() {  # mk_backend 색 → FN_<색>_ARN
  local arn
  arn=$(aws lambda create-function --function-name "$PREFIX-$1" --runtime python3.13 --handler app.handler \
    --role "$FN_ROLE_ARN" --zip-file "fileb://$LAB_DIR/backend.zip" --environment "Variables={COLOR=$1}" \
    --tags "LabId=$LAB_ID" --query FunctionArn --output text)
  lab_save "FN_${1^^}_ARN" "$arn"
}

mk_alb() {  # mk_alb 색 → ALB_<색>_ARN, ALB_<색>_DNS, TG_<색>_ARN
  local c="${1^^}" fn alb tg
  fn="FN_${c}_ARN"
  alb=$(aws elbv2 create-load-balancer --name "$PREFIX-$1" --type application --scheme internal \
    --subnets "$SUB_SHARED_A" "$SUB_SHARED_B" --security-groups "$SG_ALB" \
    --tags "Key=LabId,Value=$LAB_ID" --query 'LoadBalancers[0].LoadBalancerArn' --output text)
  tg=$(aws elbv2 create-target-group --name "$PREFIX-tg-$1" --target-type lambda \
    --tags "Key=LabId,Value=$LAB_ID" --query 'TargetGroups[0].TargetGroupArn' --output text)
  aws lambda add-permission --function-name "$PREFIX-$1" --statement-id alb-invoke --action lambda:InvokeFunction \
    --principal elasticloadbalancing.amazonaws.com --source-arn "$tg" >/dev/null
  aws elbv2 register-targets --target-group-arn "$tg" --targets "Id=${!fn}"
  aws elbv2 wait load-balancer-available --load-balancer-arns "$alb"
  aws elbv2 create-listener --load-balancer-arn "$alb" --protocol HTTP --port 80 \
    --default-actions "Type=forward,TargetGroupArn=$tg" >/dev/null
  lab_save "ALB_${c}_ARN" "$alb"; lab_save "TG_${c}_ARN" "$tg"
  lab_save "ALB_${c}_DNS" "$(aws elbv2 describe-load-balancers --load-balancer-arns "$alb" \
    --query 'LoadBalancers[0].DNSName' --output text)"
}

# athena "SQL" : Athena 쿼리를 실행하고 상태·스캔 바이트·결과를 출력 (AWS 13·15)
#   결과 위치는 ATHENA_OUT (예: s3://버킷/athena/) 에 미리 넣어 둡니다.
athena() {
  local q st i max=30
  [ -n "${CHECK_LOG:-}" ] && max=1
  q=$(aws athena start-query-execution --query-string "$1" --work-group primary \
    --result-configuration "OutputLocation=$ATHENA_OUT" --query QueryExecutionId --output text)
  for i in $(seq 1 "$max"); do
    st=$(aws athena get-query-execution --query-execution-id "$q" --query QueryExecution.Status.State --output text)
    case "$st" in SUCCEEDED|FAILED|CANCELLED) break;; esac; sleep 2
  done
  echo "[$st] 스캔: $(aws athena get-query-execution --query-execution-id "$q" \
    --query QueryExecution.Statistics.DataScannedInBytes --output text) bytes"
  [ "$st" = SUCCEEDED ] && aws athena get-query-results --query-execution-id "$q" \
    --query 'ResultSet.Rows[].Data[].VarCharValue' --output text
  [ "$st" = FAILED ] && aws athena get-query-execution --query-execution-id "$q" \
    --query QueryExecution.Status.StateChangeReason --output text
  return 0
}

# lambda_role 이름 [추가정책ARN...] : Lambda 실행 역할을 만들고(이미 있으면 재사용) ARN 출력
lambda_role() {
  local name="$1" arn p; shift
  cat > "$LAB_DIR/lambda-trust.json" <<'JSON'
{ "Version": "2012-10-17",
  "Statement": [{ "Effect": "Allow", "Principal": { "Service": "lambda.amazonaws.com" }, "Action": "sts:AssumeRole" }] }
JSON
  arn=$(aws iam get-role --role-name "$name" --query Role.Arn --output text 2>/dev/null) || \
  arn=$(aws iam create-role --role-name "$name" --assume-role-policy-document "file://$LAB_DIR/lambda-trust.json" \
    --tags "Key=LabId,Value=$LAB_ID" --query Role.Arn --output text)
  aws iam attach-role-policy --role-name "$name" --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
  for p in "$@"; do aws iam attach-role-policy --role-name "$name" --policy-arn "$p"; done
  echo "$arn"
}

# logtail 로그그룹 [최근 몇 분, 기본 10] [스트림 접두사] : 최근 로그 메시지 (AWS CLI v1·v2 공용. v2에는 aws logs tail도 있음)
logtail() {
  local args=(--log-group-name "$1" --start-time "$(( ($(date +%s) - ${2:-10} * 60) * 1000 ))")
  [ -n "${3:-}" ] && args+=(--log-stream-name-prefix "$3")
  aws logs filter-log-events "${args[@]}" --query 'events[].message' --output text | tr '\t' '\n'
}
