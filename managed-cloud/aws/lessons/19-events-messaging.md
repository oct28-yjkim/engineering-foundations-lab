# AWS 19. 이벤트·메시징 — API Gateway → Lambda → SNS → SQS → Lambda, DLQ·재처리, EventBridge·Scheduler

[← AWS 18](18-codepipeline.md) · [AWS 코스](../README.md) · [대응표: 메시징·이벤트](../../shared/service-map/05-messaging-events.md#eventbridge) · [다음: AWS 20 Bedrock·SageMaker →](20-bedrock-sagemaker.md)

주문을 접수한 뒤 처리에 실패했다면 그 주문은 어디에 남을까요? Lambda가 SNS에 주문을 보내면 구독 조건에 맞는 메시지가 SQS에 쌓입니다. 처리를 거듭 실패한 주문은 별도 대기열(DLQ)에서 찾고, 원인을 고친 뒤 원래 대기열로 되돌립니다.

## 1. 쉬운 말 표

| 용어 | 쉬운 말 |
| --- | --- |
| SNS | 메시지 한 건을 받아 구독 조건에 맞는 대상마다 사본을 보내는 서비스입니다. |
| 필터 정책 | 구독자가 "이런 속성의 메시지만 받겠다"고 거는 조건 |
| SQS | 처리할 메시지를 보관하는 대기열입니다. 처리 프로그램이 메시지를 읽고 작업을 마치면 삭제합니다. |
| 가시성 제한 시간 | 누가 꺼내 간 메시지를 다른 소비자에게 숨기는 시간. 그 안에 안 지우면 다시 보임 |
| DLQ | 수신 횟수 제한(`maxReceiveCount`)을 넘긴 메시지를 따로 모아 두는 대기열입니다. |
| redrive | DLQ의 메시지를 원래 큐로 되돌려 다시 처리 |
| 이벤트 소스 매핑 | Lambda가 SQS를 대신 폴링해 배치로 함수를 호출하는 연결 |
| EventBridge 규칙 | 이벤트 버스에 들어온 JSON을 패턴으로 골라 대상(SQS·Lambda 등)으로 보냄 |
| EventBridge Scheduler | cron·rate·한 번만 일정으로 대상 호출. 일정 수백만 개까지 |

## 2. 구조

**그림 19-1. 논리 구조: 이벤트가 큐와 DLQ로 흐르는 경로**

```mermaid
flowchart LR
    C["curl"] --> API["HTTP API<br/>(API Gateway v2)"] --> IN["ingest Lambda"]
    IN -- "Publish<br/>속성 type" --> SNS["SNS 토픽 orders"]
    SNS -- "필터 type=order" --> Q["SQS orders<br/>maxReceiveCount 2"]
    SNS -. "type=audit은 걸러짐" .-> X["(전달 안 됨)"]
    EB["EventBridge 규칙<br/>source=efl.orders"] --> Q
    SCH["Scheduler<br/>rate(1 minute)"] --> Q
    Q -- "이벤트 소스 매핑<br/>배치 5" --> W["worker Lambda<br/>'fail' 포함 시 실패"]
    Q -- "2번 실패" --> DLQ["SQS orders-dlq"]
    DLQ -- "start-message-move-task" --> Q
```

**그림 19-2. 물리 구조: 리전 관리형 서비스 배치**

```mermaid
flowchart TB
    CURL["작업 PC curl"]
    subgraph REG["리전 us-east-1 (모두 AWS 관리, VPC 밖)"]
        APIGW["API Gateway 리전 엔드포인트<br/>execute-api"]
        LIN["ingest Lambda 실행 환경"]
        SNS["SNS 토픽"]
        SQS[("SQS 큐 · DLQ<br/>여러 AZ에 중복 저장")]
        POLLER["이벤트 소스 매핑 폴러<br/>Lambda 서비스가 운영"]
        LW["worker Lambda 실행 환경"]
        EBUS["EventBridge 버스 · Scheduler"]
    end
    CURL -->|"HTTPS"| APIGW
    APIGW -->|"동기 호출"| LIN
    LIN -->|"Publish"| SNS
    SNS -->|"구독 전달"| SQS
    EBUS -->|"대상 전달"| SQS
    POLLER -->|"long poll"| SQS
    POLLER -->|"배치 5 호출"| LW
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class APIGW,LIN,SNS,POLLER,LW,EBUS proc
    class SQS store
    class CURL ext
```

## 3. 동작 흐름

**그림 19-3. 동작 흐름: 메시지 하나가 실패해 DLQ로 갔다 돌아오기**

```mermaid
sequenceDiagram
    autonumber
    participant Q as SQS orders
    participant M as 이벤트 소스 매핑
    participant W as worker Lambda
    participant D as DLQ
    M->>Q: ReceiveMessage (롱 폴링)
    Q-->>M: 메시지 2개 (receiveCount=1, 30초 숨김)
    M->>W: 배치 호출
    W-->>M: batchItemFailures = [실패한 messageId]
    M->>Q: 성공한 것만 DeleteMessage
    Note over Q: 30초 뒤 실패 메시지가 다시 보임 (receiveCount=2)
    M->>W: 다시 호출 → 또 실패
    Q->>D: receiveCount가 2를 넘으면 DLQ로 이동
    Note over D: 원인 수정 후 start-message-move-task로 원래 큐로
```

## 4. 실습 비용

| 리소스 | 요금(us-east-1) | 공식 요금 |
| --- | --- | --- |
| API Gateway HTTP API | 100만 건당 **$1.00** (REST API는 $3.50) | [API Gateway 요금](https://aws.amazon.com/api-gateway/pricing/) |
| Lambda | 월 100만 요청·40만 GB-초 무료 | [Lambda 요금](https://aws.amazon.com/lambda/pricing/) |
| SNS | 게시 100만 건 무료, 이후 100만 건당 $0.50. SQS로 전달은 무료 | [SNS 요금](https://aws.amazon.com/sns/pricing/) |
| SQS | 월 100만 요청 무료. 이벤트 소스 매핑의 빈 폴링도 요청으로 셈 | [SQS 요금](https://aws.amazon.com/sqs/pricing/) |
| EventBridge | 사용자 정의 이벤트 100만 건당 $1.00 | [EventBridge 요금](https://aws.amazon.com/eventbridge/pricing/) |
| EventBridge Scheduler | 월 1,400만 호출 무료 | 같은 페이지 |

전부 무료 한도 안이라 **0원**에 가깝습니다. 실습 후 이벤트 소스 매핑을 지우지 않으면 SQS 롱 폴링 요청이 계속 쌓여 무료 한도(월 100만)를 넘길 수 있습니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　이벤트 전달 방식 → 실패한 메시지의 보관과 재처리 위치

1. **Skydive에 요청** “이 실습에서 ‘이벤트 전달 방식’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 19-1. SQS(DLQ 포함) · SNS · 필터 구독’입니다.
3. **결과 확인** **실패한 메시지의 보관과 재처리 위치**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 워커가 메시지를 처리한 직후 응답 전에 타임아웃이 나면 무슨 일이 생기나요? 멱등성은 어떻게 구현할까요?

실행기 계획 · 기본 제외 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
source managed-cloud/aws/labs/net.sh
```

### LAB 19-1. SQS(DLQ 포함) · SNS · 필터 구독

<!-- lab: paid tier=cloud -->
```bash
DLQ_URL=$(aws sqs create-queue --queue-name "$PREFIX-orders-dlq" --attributes MessageRetentionPeriod=1209600 \
  --tags "LabId=$LAB_ID" --query QueueUrl --output text)
lab_save DLQ_URL "$DLQ_URL"
lab_save DLQ_ARN "$(aws sqs get-queue-attributes --queue-url "$DLQ_URL" --attribute-names QueueArn --query Attributes.QueueArn --output text)"
Q_URL=$(aws sqs create-queue --queue-name "$PREFIX-orders" --tags "LabId=$LAB_ID" --query QueueUrl --output text)
lab_save Q_URL "$Q_URL"
lab_save Q_ARN "$(aws sqs get-queue-attributes --queue-url "$Q_URL" --attribute-names QueueArn --query Attributes.QueueArn --output text)"
lab_save TOPIC_ARN "$(aws sns create-topic --name "$PREFIX-orders" --tags "Key=LabId,Value=$LAB_ID" --query TopicArn --output text)"

# 큐 속성: 가시성 30초, 2번 실패하면 DLQ, 큐 정책(SNS·EventBridge 규칙만 보낼 수 있게)
python3 - > "$LAB_DIR/q-attrs.json" <<'EOF'
import json, os
e = os.environ
rule_arn = f"arn:aws:events:{e['AWS_REGION']}:{e['ACCOUNT_ID']}:rule/{e['PREFIX']}-orders"
policy = {"Version": "2012-10-17", "Statement": [
  {"Sid": "FromSns", "Effect": "Allow", "Principal": {"Service": "sns.amazonaws.com"}, "Action": "sqs:SendMessage",
   "Resource": e["Q_ARN"], "Condition": {"ArnEquals": {"aws:SourceArn": e["TOPIC_ARN"]}}},
  {"Sid": "FromRule", "Effect": "Allow", "Principal": {"Service": "events.amazonaws.com"}, "Action": "sqs:SendMessage",
   "Resource": e["Q_ARN"], "Condition": {"ArnEquals": {"aws:SourceArn": rule_arn}}}]}
print(json.dumps({"VisibilityTimeout": "30", "ReceiveMessageWaitTimeSeconds": "20",
  "RedrivePolicy": json.dumps({"deadLetterTargetArn": e["DLQ_ARN"], "maxReceiveCount": "2"}),
  "Policy": json.dumps(policy)}))
EOF
aws sqs set-queue-attributes --queue-url "$Q_URL" --attributes "file://$LAB_DIR/q-attrs.json"

SUB=$(aws sns subscribe --topic-arn "$TOPIC_ARN" --protocol sqs --notification-endpoint "$Q_ARN" \
  --attributes '{"RawMessageDelivery":"true","FilterPolicy":"{\"type\":[\"order\"]}"}' \
  --return-subscription-arn --query SubscriptionArn --output text)
lab_save SUB_ARN "$SUB"
```

`RawMessageDelivery=true`면 SQS에 SNS 봉투 없이 원문만 들어갑니다. 끄면 `{"Type":"Notification","Message":"..."}` 안에 한 번 더 감싸져서 워커가 두 번 파싱해야 합니다.

### LAB 19-2. 워커 Lambda + 이벤트 소스 매핑

<!-- lab: paid tier=cloud -->
```bash
cat > "$LAB_DIR/worker.py" <<'EOF'
import os
def handler(event, context):
    failures = []
    for r in event["Records"]:
        body = r["body"]
        if os.environ.get("FAIL_MODE", "on") == "on" and "fail" in body:
            print("FAIL", r["messageId"], r["attributes"]["ApproximateReceiveCount"], body)
            failures.append({"itemIdentifier": r["messageId"]})
        else:
            print("OK", r["messageId"], body[:200])
    return {"batchItemFailures": failures}
EOF
cat > "$LAB_DIR/ingest.py" <<'EOF'
import json, os, boto3
sns = boto3.client("sns")
def handler(event, context):
    kind = (event.get("queryStringParameters") or {}).get("type", "order")
    sns.publish(TopicArn=os.environ["TOPIC"], Message=event.get("body") or "{}",
                MessageAttributes={"type": {"DataType": "String", "StringValue": kind}})
    return {"statusCode": 202, "body": json.dumps({"accepted": True, "type": kind})}
EOF
python3 - "$LAB_DIR" <<'EOF'
import sys, zipfile
d = sys.argv[1]
for n in ("worker", "ingest"):
    with zipfile.ZipFile(f"{d}/{n}.zip", "w") as z: z.write(f"{d}/{n}.py", "app.py")
EOF

lab_save MSG_ROLE_ARN "$(lambda_role "$PREFIX-msg" arn:aws:iam::aws:policy/service-role/AWSLambdaSQSQueueExecutionRole)"
cat > "$LAB_DIR/msg-publish.json" <<EOF
{ "Version": "2012-10-17", "Statement": [{ "Effect": "Allow", "Action": "sns:Publish", "Resource": "$TOPIC_ARN" }] }
EOF
aws iam put-role-policy --role-name "$PREFIX-msg" --policy-name publish --policy-document "file://$LAB_DIR/msg-publish.json"
sleep 10

aws lambda create-function --function-name "$PREFIX-worker" --runtime python3.13 --handler app.handler \
  --role "$MSG_ROLE_ARN" --zip-file "fileb://$LAB_DIR/worker.zip" --timeout 10 \
  --environment "Variables={FAIL_MODE=on}" --tags "LabId=$LAB_ID" --query FunctionArn --output text
aws lambda wait function-active-v2 --function-name "$PREFIX-worker"
lab_save ESM_UUID "$(aws lambda create-event-source-mapping --function-name "$PREFIX-worker" --event-source-arn "$Q_ARN" \
  --batch-size 5 --maximum-batching-window-in-seconds 1 --function-response-types ReportBatchItemFailures \
  --query UUID --output text)"
```

이벤트 소스 매핑을 만들 때 함수 제한 시간(10초)은 큐 가시성 제한 시간(30초) 이하여야 합니다. 이 실습은 30초 간격의 재시도를 관찰합니다. [AWS가 권장하는 가시성 제한 시간](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html)은 함수 제한의 6배에 최대 배치 대기를 더한 **61초**입니다. [AWS 32강](../../aws-reliability/lessons/32-cdk.md)에서 두 기준을 배포 전에 검사합니다. 61초로 바꿨다면 아래 90초 대기 후에도 실패 메시지 큐가 비어 있을 수 있으므로 수신 횟수와 실제 이동 시점을 확인하세요.

### LAB 19-3. HTTP API(빠른 생성) → ingest Lambda

<!-- lab: paid tier=cloud -->
```bash
aws lambda create-function --function-name "$PREFIX-ingest" --runtime python3.13 --handler app.handler \
  --role "$MSG_ROLE_ARN" --zip-file "fileb://$LAB_DIR/ingest.zip" --timeout 10 \
  --environment "Variables={TOPIC=$TOPIC_ARN}" --tags "LabId=$LAB_ID" --query FunctionArn --output text
aws lambda wait function-active-v2 --function-name "$PREFIX-ingest"
INGEST_ARN=$(aws lambda get-function --function-name "$PREFIX-ingest" --query Configuration.FunctionArn --output text)

API_ID=$(aws apigatewayv2 create-api --name "$PREFIX-orders" --protocol-type HTTP --target "$INGEST_ARN" \
  --tags "LabId=$LAB_ID" --query ApiId --output text)
lab_save API_ID "$API_ID"
aws lambda add-permission --function-name "$PREFIX-ingest" --statement-id apigw --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com --source-arn "arn:aws:execute-api:$AWS_REGION:$ACCOUNT_ID:$API_ID/*" >/dev/null
lab_save API_URL "$(aws apigatewayv2 get-api --api-id "$API_ID" --query ApiEndpoint --output text)"
aws apigatewayv2 update-stage --api-id "$API_ID" --stage-name '$default' \
  --default-route-settings ThrottlingBurstLimit=20,ThrottlingRateLimit=10 >/dev/null
echo "$API_URL"
```

빠른 생성(`--target`)은 `$default` 경로·`$default` 스테이지·자동 배포를 한 번에 만듭니다. 기본 스테이지 제한을 걸어 실수로 공개된 엔드포인트가 비용 폭탄이 되지 않게 합니다. 인증이 필요하면 JWT 권한 부여자(Cognito·OIDC)나 IAM 권한 부여를 붙입니다.

### LAB 19-4. 정상·필터·실패 메시지 보내기

<!-- lab: paid tier=cloud -->
```bash
curl -s -X POST "$API_URL/orders" -d '{"id":1,"item":"book"}'; echo
curl -s -X POST "$API_URL/orders?type=audit" -d '{"id":2,"item":"audit-only"}'; echo     # 필터에 걸려 큐에 안 들어감
curl -s -X POST "$API_URL/orders" -d '{"id":3,"item":"fail-me"}'; echo
sleep 90      # 실패 메시지가 30초 간격으로 2번 재시도된 뒤 DLQ로
logtail "/aws/lambda/$PREFIX-worker" 5 | grep -E 'OK|FAIL'
for u in "$Q_URL" "$DLQ_URL"; do
  echo "$u: $(aws sqs get-queue-attributes --queue-url "$u" --attribute-names ApproximateNumberOfMessages \
    --query Attributes.ApproximateNumberOfMessages --output text)"
done
```

기대 결과: 워커 로그에 `OK … book` 1번, `FAIL … fail-me` 2번(수신 횟수 1, 2). `audit-only`는 어디에도 없음. DLQ에 1개.

### LAB 19-5. 원인 수정 후 DLQ redrive

<!-- lab: paid tier=cloud -->
```bash
aws lambda update-function-configuration --function-name "$PREFIX-worker" --environment "Variables={FAIL_MODE=off}" \
  --query LastUpdateStatus --output text
aws lambda wait function-updated-v2 --function-name "$PREFIX-worker"
TASK=$(aws sqs start-message-move-task --source-arn "$DLQ_ARN" --max-number-of-messages-per-second 10 \
  --query TaskHandle --output text)
sleep 20
aws sqs list-message-move-tasks --source-arn "$DLQ_ARN" \
  --query 'Results[0].[Status,ApproximateNumberOfMessagesMoved,ApproximateNumberOfMessagesToMove]' --output text
logtail "/aws/lambda/$PREFIX-worker" 2 | grep fail-me      # 이번엔 OK
```

목적지를 생략하면 메시지가 **처음 온 큐**로 돌아갑니다. 재처리 전에 원인을 고치지 않으면 다시 DLQ로 가니, 운영에서는 DLQ 메시지 수 > 0 알람(CloudWatch `ApproximateNumberOfMessagesVisible`)을 꼭 겁니다.

### LAB 19-6. EventBridge 규칙과 Scheduler

<!-- lab: paid tier=cloud -->
```bash
# 1) 규칙: default 버스에서 source=efl.orders 이벤트를 큐로
cat > "$LAB_DIR/pattern.json" <<'EOF'
{ "source": ["efl.orders"], "detail-type": ["OrderCreated"], "detail": { "amount": [{ "numeric": [">=", 100] }] } }
EOF
aws events put-rule --name "$PREFIX-orders" --event-pattern "file://$LAB_DIR/pattern.json" --tags "Key=LabId,Value=$LAB_ID" \
  --query RuleArn --output text
aws events put-targets --rule "$PREFIX-orders" --targets "Id=q,Arn=$Q_ARN"
cat > "$LAB_DIR/events.json" <<'EOF'
[ { "Source": "efl.orders", "DetailType": "OrderCreated", "Detail": "{\"id\":10,\"amount\":250}" },
  { "Source": "efl.orders", "DetailType": "OrderCreated", "Detail": "{\"id\":11,\"amount\":5}" } ]
EOF
aws events put-events --entries "file://$LAB_DIR/events.json" --query 'FailedEntryCount' --output text

# 2) Scheduler: 1분마다 큐에 메시지 (역할로 권한 부여)
cat > "$LAB_DIR/sch-trust.json" <<EOF
{ "Version": "2012-10-17", "Statement": [{ "Effect": "Allow", "Principal": { "Service": "scheduler.amazonaws.com" },
  "Action": "sts:AssumeRole", "Condition": { "StringEquals": { "aws:SourceAccount": "$ACCOUNT_ID" } } }] }
EOF
lab_save SCH_ROLE_ARN "$(aws iam create-role --role-name "$PREFIX-scheduler" --assume-role-policy-document "file://$LAB_DIR/sch-trust.json" \
  --tags "Key=LabId,Value=$LAB_ID" --query Role.Arn --output text)"
cat > "$LAB_DIR/sch-policy.json" <<EOF
{ "Version": "2012-10-17", "Statement": [{ "Effect": "Allow", "Action": "sqs:SendMessage", "Resource": "$Q_ARN" }] }
EOF
aws iam put-role-policy --role-name "$PREFIX-scheduler" --policy-name send --policy-document "file://$LAB_DIR/sch-policy.json"
sleep 10
aws scheduler create-schedule --name "$PREFIX-tick" --schedule-expression "rate(1 minute)" \
  --flexible-time-window Mode=OFF --target "{\"Arn\":\"$Q_ARN\",\"RoleArn\":\"$SCH_ROLE_ARN\",\"Input\":\"{\\\"type\\\":\\\"tick\\\"}\"}" \
  --query ScheduleArn --output text
sleep 150
logtail "/aws/lambda/$PREFIX-worker" 4 | grep -E '"id": ?10|tick' | head
logtail "/aws/lambda/$PREFIX-worker" 4 | grep -c '"id": ?11' || true      # 0: amount < 100이라 규칙에 안 맞음
aws scheduler delete-schedule --name "$PREFIX-tick"
```

규칙 대상 SQS는 **큐 정책**(19-1의 `FromRule`)으로, Scheduler 대상은 **역할**로 권한을 줍니다. 같은 일을 하는데 방식이 다르니 문제 해결 때 헷갈리지 마세요.

## 6. GCP·Azure에서 같은 일

| 할 일 | GCP | Azure |
| --- | --- | --- |
| fan-out + 필터 | **Pub/Sub** 토픽·구독 필터 | **Service Bus** 토픽·구독 규칙(SQL 필터), Event Grid |
| 큐 + DLQ | Pub/Sub 구독 dead-letter 토픽 + 최대 전달 시도 | Service Bus 큐 기본 DLQ(`$DeadLetterQueue`), `MaxDeliveryCount` |
| 재처리 | DLQ 구독에서 다시 게시, Pub/Sub seek | Service Bus Explorer로 DLQ 재전송 |
| 이벤트 라우팅 | **Eventarc** | **Event Grid** |
| 일정 | **Cloud Scheduler** | Logic Apps 반복 트리거, Functions 타이머 |
| HTTP 진입 | API Gateway, Cloud Run 직접 | **API Management**, Functions HTTP |

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# GCP: 토픽 → 필터 구독(+DLQ) → Cloud Scheduler
gcloud pubsub topics create orders
gcloud pubsub topics create orders-dlq
gcloud pubsub subscriptions create orders-worker --topic orders --message-filter 'attributes.type = "order"' \
  --dead-letter-topic orders-dlq --max-delivery-attempts 5 --ack-deadline 30
gcloud scheduler jobs create pubsub tick --location asia-northeast3 --schedule "* * * * *" \
  --topic orders --message-body '{"type":"tick"}' --attributes type=order
```

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# Azure: Service Bus 토픽·구독(SQL 필터) — 구독마다 DLQ 자동 포함
az servicebus namespace create -g efl-lab -n efl-sb --sku Standard -l koreacentral
az servicebus topic create -g efl-lab --namespace-name efl-sb -n orders
az servicebus topic subscription create -g efl-lab --namespace-name efl-sb --topic-name orders -n worker --max-delivery-count 2
az servicebus topic subscription rule create -g efl-lab --namespace-name efl-sb --topic-name orders \
  --subscription-name worker -n only-orders --filter-sql-expression "type = 'order'"
```

Pub/Sub의 DLQ는 별도 토픽이고, Pub/Sub 서비스 계정에 게시·구독 권한을 줘야 동작합니다. Service Bus는 큐·구독마다 DLQ가 내장돼 따로 만들 필요가 없습니다(대신 Standard 이상 등급).

## 7. 정리

`bash managed-cloud/aws/labs/cleanup-services.sh`. 수동 순서: Scheduler 일정 → 규칙 대상·규칙 → API → 이벤트 소스 매핑(**먼저 지워야 폴링 요청이 멈춤**) → Lambda 2개 → 구독·토픽 → 큐 2개 → 역할.

## 8. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 적어도 한 번 전달 | SQS 표준·SNS·EventBridge 모두 중복 가능 → 워커는 멱등하게(주문 ID로 중복 확인) |
| 부분 실패 | `ReportBatchItemFailures` 없이 예외를 던지면 **배치 전체**가 재시도 |
| 순서 | 표준 큐는 순서 보장 없음. 필요하면 FIFO 큐·FIFO 토픽(초당 처리량 제한) |
| 메시지 크기 | SQS·SNS 256KB(확장 클라이언트로 S3 우회), EventBridge 256KB |
| SNS → SQS 암호화 큐 | KMS 고객 관리 키로 암호화한 큐는 키 정책에 `sns.amazonaws.com` 허용 필요(AWS 관리 키로는 불가) |
| API Gateway 제한 | HTTP API 통합 타임아웃 30초, 페이로드 10MB |
| Scheduler 시간대 | cron 일정은 `--schedule-expression-timezone Asia/Seoul`로 지정 가능(기본 UTC) |

## 9. 문제 해결

| 증상 | 확인 |
| --- | --- |
| SNS 게시는 되는데 큐가 비어 있음 | 큐 정책의 `aws:SourceArn`, 필터 정책(속성 이름·값 대소문자), 구독 확인 상태 |
| 규칙이 매칭 안 됨 | `aws events test-event-pattern`, `source`·`detail-type` 철자, 숫자 비교는 `numeric` |
| Lambda가 큐를 안 읽음 | 이벤트 소스 매핑 `State`, 역할의 `sqs:ReceiveMessage`·`DeleteMessage` |
| 같은 메시지가 계속 처리됨 | 가시성 < 함수 실행 시간, 예외로 배치 전체 실패 |
| API 403/500 | Lambda `add-permission`의 source-arn, 함수 오류 로그 |

**로컬에서 이어서 실습하기** · [24 대기열 적체](../../aws-reliability/lessons/24-backlog.md) · [26 아웃박스](../../aws-reliability/lessons/26-outbox.md) · [27 비동기 추적](../../aws-reliability/lessons/27-async-traces.md) · [28 가게별 대기 시간](../../aws-reliability/lessons/28-fair-queues.md)

## 10. 확인 문제

1. 워커가 메시지를 처리한 직후 응답 전에 타임아웃이 나면 무슨 일이 생기나요? 멱등성은 어떻게 구현할까요?
2. SNS → SQS 대신 EventBridge → SQS를 쓰면 무엇을 얻고 무엇을 잃나요? (필터 표현력, 처리량, 지연, 비용)
3. DLQ의 보존 기간이 원래 큐보다 길어야 하는 이유는?
