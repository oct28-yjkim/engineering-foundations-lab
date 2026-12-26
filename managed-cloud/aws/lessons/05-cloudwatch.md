# AWS 05. CloudWatch·CloudTrail — 지표 경보, 로그 쿼리, 감사 기록

[← AWS 04](04-rds.md) · [AWS 코스](../README.md) · [공통 강의 05](../../shared/lessons/05-observability.md) · [다음: AWS 06 비용 →](06-cost.md)

04강에서 만든 RDS의 CPU 사용률이 높아졌습니다. CloudWatch 경보를 설정해 SNS로 이메일을 받고, 같은 시간대의 PostgreSQL 로그를 Logs Insights에서 검색합니다. 누가 설정을 바꿨는지는 CloudTrail에서 확인합니다.

## 1. AWS에서의 이름

| 공통 개념 | AWS |
| --- | --- |
| 지표 | CloudWatch Metrics (네임스페이스 `AWS/RDS`, 차원 `DBInstanceIdentifier`) |
| 경보 → 알림 | CloudWatch Alarm → SNS topic → 이메일 구독 |
| 로그 | CloudWatch Logs (로그 그룹 `/aws/rds/instance/<id>/postgresql`) |
| 로그 쿼리 | Logs Insights |
| 감사 | CloudTrail 이벤트 기록(90일, 무료) / Trail(S3 장기 보관) |
| K8s control plane 로그 | EKS control plane logging (api·audit·authenticator 등, 켜면 과금) |

**그림 5-1. 논리 구조: 지표·로그·경보·감사 기록의 경로**

```mermaid
flowchart LR
    RDS[("RDS")] -- "CPUUtilization 1분" --> CW[("CloudWatch Metrics")]
    RDS -- "postgresql 로그" --> LG[("Logs: /aws/rds/instance/.../postgresql")]
    CW --> AL["Alarm: CPU>70% 3/3"]
    AL --> SNS["SNS topic"] --> MAIL["이메일"]
    LG --> LI["Logs Insights 쿼리"]
    API["모든 AWS API 호출"] --> CT[("CloudTrail 이벤트 기록")]
```

**그림 5-2. 물리 구조: 신호가 저장되는 리전 서비스**

```mermaid
flowchart TB
    subgraph REG["리전 us-east-1"]
        RDS["RDS 인스턴스 (04)<br/>로그 내보내기 켬"]
        MET[("CloudWatch 지표<br/>AWS/RDS 네임스페이스")]
        LOGS[("로그 그룹<br/>/aws/rds/instance/.../postgresql")]
        ALARM["경보 평가<br/>1분 × 3"]
        SNS["SNS 토픽"]
        CT[("CloudTrail 이벤트 기록")]
    end
    MAIL["이메일 구독자"]
    RDS -->|"1분 지표"| MET
    RDS -->|"로그 줄"| LOGS
    ALARM -->|"읽기"| MET
    ALARM -->|"ALARM 상태"| SNS
    SNS -->|"전송"| MAIL
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class RDS,ALARM,SNS proc
    class MET,LOGS,CT store
    class MAIL ext
```

## 2. 실습 비용

| 리소스 | 요금(us-east-1) | 무료 혜택 | 공식 요금 |
| --- | --- | --- | --- |
| 표준 경보 | 경보당 월 $0.10 (시간 비례) | 항상 무료: 경보 10개 | [CloudWatch 요금](https://aws.amazon.com/cloudwatch/pricing/) |
| 로그 수집 / 저장 | $0.50/GB / 월 $0.03/GB | 항상 무료: 5GB | 같은 페이지 |
| Logs Insights | 스캔 GB당 $0.005 | — | 같은 페이지 |
| SNS 이메일 | 1,000건까지 무료 | 항상 무료 | [SNS 요금](https://aws.amazon.com/sns/pricing/) |
| CloudTrail 이벤트 기록 | 무료 | — | [CloudTrail 요금](https://aws.amazon.com/cloudtrail/pricing/) |
| EKS control plane 로그(선택) | Logs 수집 요금 (audit 로그는 양이 많음) | — | CloudWatch 요금 |

이 LAB의 추가 비용은 **0원~수 센트**입니다. 04의 RDS가 켜져 있는 시간만큼은 04 요금이 계속 나갑니다.

## 3. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　오류가 난 시각과 호출 주체 → 지표와 감사 이벤트의 시간 관계

1. **Skydive에 요청** “이 실습에서 ‘오류가 난 시각과 호출 주체’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 5-1. 지표 보기’입니다.
3. **결과 확인** **지표와 감사 이벤트의 시간 관계**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** --treat-missing-data notBreaching을 breaching으로 바꾸면 DB를 껐을 때 어떤 일이 생기나요?

실행기 계획 · 기본 제외 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
echo "$DB $PGHOST"                         # 04에서 만든 DB
EMAIL="${LAB_EMAIL:-you@example.com}"   # 본인 이메일: export LAB_EMAIL=... 또는 직접 바꿈
```

### LAB 5-1. 지표 보기

<!-- lab: paid tier=cloud -->
```bash
aws cloudwatch list-metrics --namespace AWS/RDS --dimensions "Name=DBInstanceIdentifier,Value=$DB" \
  --query 'Metrics[].MetricName' --output text | tr '\t' '\n' | sort | head -30

aws cloudwatch get-metric-statistics --namespace AWS/RDS --metric-name CPUUtilization \
  --dimensions "Name=DBInstanceIdentifier,Value=$DB" \
  --start-time "$(date -u -d '-30 min' +%FT%TZ)" --end-time "$(date -u +%FT%TZ)" \
  --period 60 --statistics Average Maximum \
  --query 'sort_by(Datapoints,&Timestamp)[].[Timestamp,Average,Maximum]' --output table
```

`CPUCreditBalance`(버스트 크레딧), `FreeStorageSpace`, `DatabaseConnections`도 같은 방법으로 봅니다.

### LAB 5-2. SNS 토픽과 경보

<!-- lab: paid tier=cloud -->
```bash
TOPIC_ARN=$(aws sns create-topic --name "$PREFIX-alerts" --tags "Key=LabId,Value=$LAB_ID" --query TopicArn --output text)
lab_save TOPIC_ARN "$TOPIC_ARN"
aws sns subscribe --topic-arn "$TOPIC_ARN" --protocol email --notification-endpoint "$EMAIL"
echo "메일함에서 'AWS Notification - Subscription Confirmation'의 Confirm subscription을 누르세요"

aws cloudwatch put-metric-alarm --alarm-name "$PREFIX-rds-cpu-high" \
  --namespace AWS/RDS --metric-name CPUUtilization \
  --dimensions "Name=DBInstanceIdentifier,Value=$DB" \
  --statistic Average --period 60 --evaluation-periods 3 --datapoints-to-alarm 3 \
  --threshold 70 --comparison-operator GreaterThanThreshold \
  --treat-missing-data notBreaching \
  --alarm-actions "$TOPIC_ARN" --ok-actions "$TOPIC_ARN" --tags "Key=LabId,Value=$LAB_ID"
```

### LAB 5-3. 경보 울리기 — 가짜로, 그리고 진짜로

<!-- lab: paid tier=cloud -->
```bash
# 1) 알림 경로만 시험: 상태를 강제로 ALARM
aws cloudwatch set-alarm-state --alarm-name "$PREFIX-rds-cpu-high" \
  --state-value ALARM --state-reason "efl lab test"
# 메일 도착 확인 후, 다음 평가 주기에 실제 지표로 OK로 돌아감

# 2) 진짜 부하: 3분 넘게 CPU를 태움
export PGPASSWORD="$PGPASS_LAB" PGUSER=efladmin PGDATABASE=postgres PGSSLMODE=require
for i in 1 2; do
  psql -h "$PGHOST" -c "select count(*) from generate_series(1,600000000);" >/dev/null &
done
sleep 240
aws cloudwatch describe-alarms --alarm-names "$PREFIX-rds-cpu-high" \
  --query 'MetricAlarms[0].[StateValue,StateReason]' --output text
wait
aws cloudwatch describe-alarm-history --alarm-name "$PREFIX-rds-cpu-high" \
  --history-item-type StateUpdate --query 'AlarmHistoryItems[].[Timestamp,HistorySummary]' --output table
```

### LAB 5-4. RDS 로그를 Logs Insights로 검색

<!-- lab: paid tier=cloud -->
```bash
LG="/aws/rds/instance/$DB/postgresql"
aws logs put-retention-policy --log-group-name "$LG" --retention-in-days 3   # 기본은 무기한!
aws logs describe-log-groups --log-group-name-prefix "/aws/rds/instance/$DB" \
  --query 'logGroups[].[logGroupName,retentionInDays,storedBytes]' --output table

psql -h "$PGHOST" -c "select * from no_such_table;" 2>/dev/null   # ERROR 로그 하나 만들기
sleep 60

QID=$(aws logs start-query --log-group-name "$LG" \
  --start-time "$(date -d '-30 min' +%s)" --end-time "$(date +%s)" \
  --query-string 'fields @timestamp, @message | filter @message like /ERROR/ | sort @timestamp desc | limit 10' \
  --query queryId --output text)
sleep 5; aws logs get-query-results --query-id "$QID" --query 'results[][?field==`@message`].value' --output text
```

### LAB 5-5. CloudTrail — 누가 RDS를 바꿨나

<!-- lab: paid tier=cloud -->
```bash
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=EventSource,AttributeValue=rds.amazonaws.com \
  --start-time "$(date -u -d '-3 hours' +%FT%TZ)" --max-results 20 \
  --query 'Events[].[EventTime,EventName,Username]' --output table
```

`CreateDBInstance`, `RestoreDBInstanceToPointInTime`, `RebootDBInstance`가 내 사용자 이름과 함께 보여야 합니다. **SQL 문(`DROP TABLE`)은 CloudTrail에 없습니다.** DB 안의 행위는 DB 로그(또는 pgaudit)에서 찾습니다.

### LAB 5-6. (선택, 03 클러스터가 있을 때) EKS control plane 감사 로그

<!-- lab: paid tier=cloud -->
```bash
aws eks update-cluster-config --name "$CLUSTER" \
  --logging '{"clusterLogging":[{"types":["audit","authenticator"],"enabled":true}]}'
sleep 300
aws logs put-retention-policy --log-group-name "/aws/eks/$CLUSTER/cluster" --retention-in-days 1
QID=$(aws logs start-query --log-group-name "/aws/eks/$CLUSTER/cluster" \
  --start-time "$(date -d '-10 min' +%s)" --end-time "$(date +%s)" \
  --query-string 'filter @logStream like /kube-apiserver-audit/ | stats count(*) by verb, user.username | sort count(*) desc | limit 10' \
  --query queryId --output text); sleep 10
aws logs get-query-results --query-id "$QID" --output text | head -20
aws eks update-cluster-config --name "$CLUSTER" \
  --logging '{"clusterLogging":[{"types":["audit","authenticator"],"enabled":false}]}'   # 끄기(과금 방지)
```

## 4. 정리

<!-- lab: paid tier=cloud -->
```bash
aws cloudwatch delete-alarms --alarm-names "$PREFIX-rds-cpu-high"
aws sns delete-topic --topic-arn "$TOPIC_ARN"
aws logs delete-log-group --log-group-name "/aws/rds/instance/$DB/postgresql" 2>/dev/null || true
aws logs delete-log-group --log-group-name "/aws/eks/$CLUSTER/cluster" 2>/dev/null || true
```

RDS 자체는 04의 정리 명령으로 지웁니다(07 훈련을 할 거면 그 뒤에).

## 5. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 구독 미확인 | SNS 이메일은 Confirm을 눌러야 발송됨 |
| 로그 보존 무기한 | 새 로그 그룹 기본값. RDS·EKS가 자동 생성한 그룹도 마찬가지 |
| `INSUFFICIENT_DATA` | 차원 이름·값 오타, 지표 발행 전 |
| CloudTrail 리전 | `lookup-events`는 현재 리전. IAM 같은 전역 서비스 이벤트는 us-east-1 |

## 6. 문제 해결

| 증상 | 확인 |
| --- | --- |
| 경보가 ALARM인데 메일이 없음 | `aws sns list-subscriptions-by-topic` 의 `SubscriptionArn`이 `PendingConfirmation`인지 |
| Logs Insights 결과 0 | 시간 범위(초 단위 epoch), 로그 그룹 이름, 로그 내보내기 활성화 여부 |
| CPU가 안 오름 | 쿼리가 끝났거나 연결 실패 → `jobs`, psql 오류 출력 |

## 7. 확인 문제

1. `--treat-missing-data notBreaching`을 `breaching`으로 바꾸면 DB를 껐을 때 어떤 일이 생기나요?
2. DB에서 누가 테이블을 지웠는지 CloudTrail로 알 수 없는 이유와 대안은?
