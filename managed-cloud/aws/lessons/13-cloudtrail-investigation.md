# AWS 13. CloudTrail 조사 — 누가 언제 무엇을 바꿨나, S3·Athena·GuardDuty

[← AWS 12](12-flowlogs-reachability.md) · [AWS 코스](../README.md) · [대응표: CloudTrail·GuardDuty](../../shared/service-map/06-security-governance.md#cloudtrail)

12강에서 사설 대역 목록을 바꾼 사람과 시각을 CloudTrail에서 찾습니다. 최근 90일의 관리 이벤트는 무료로 조회할 수 있습니다. 더 오래 보관하려면 추적(trail)을 설정해 S3에 기록을 남기고 Athena에서 SQL로 검색합니다.

## 1. 쉬운 말 표

| 용어 | 쉬운 말 |
| --- | --- |
| 관리 이벤트 | `ModifyManagedPrefixList`처럼 자원을 생성하거나 변경·삭제할 때 호출한 API의 기록입니다. |
| 데이터 이벤트 | 리소스 **안의** 동작(S3 객체 읽기, Lambda 호출). 기본 꺼짐, 유료 |
| 이벤트 기록 | 콘솔·`lookup-events`로 보는 최근 90일 관리 이벤트. 무료, 리전별 |
| 추적(trail) | 이벤트를 S3(·CloudWatch Logs)에 계속 쌓는 설정. 장기 보관·조직 전체 수집 |
| `userIdentity` | 누가: IAM 사용자·역할 세션·서비스 |
| Athena | S3에 저장한 파일을 SQL로 검색하는 서비스입니다. 검색할 때 읽은 데이터양에 따라 비용이 듭니다. |
| 파티션 프로젝션 | 날짜 경로를 계산으로 찾게 해서 스캔량을 줄이는 Athena 설정 |
| GuardDuty | CloudTrail, Flow Logs, DNS 로그 등을 분석해 의심스러운 활동을 알립니다. |

## 2. 구조

**그림 13-1. 논리 구조: CloudTrail 기록이 흘러가는 곳**

```mermaid
flowchart LR
    API["모든 API 호출"] --> CT["CloudTrail"]
    CT --> EH["이벤트 기록<br/>90일, 무료"]
    CT --> TR["추적 → S3 버킷<br/>AWSLogs/계정/CloudTrail/리전/연/월/일/"]
    TR --> LC["수명 주기: 30일 후 삭제"]
    TR --> ATH["Athena 테이블<br/>(파티션 프로젝션)"]
    CT -.분석.-> GD["GuardDuty"]
    GD --> EB["EventBridge → SNS 알림"]
```

**그림 13-2. 물리 구조: 계정·리전별 저장 위치**

```mermaid
flowchart TB
    CALLER["API 호출자<br/>CLI · 콘솔 · 서비스"]
    subgraph ACC["내 계정"]
        subgraph REG["리전 us-east-1"]
            EH[("이벤트 기록<br/>리전별 90일")]
            BUCKET[("S3 버킷<br/>AWSLogs/계정/CloudTrail/리전/...")]
            ATH["Athena 작업 그룹<br/>결과는 S3로"]
            GD["GuardDuty 탐지기<br/>리전마다 켬"]
        end
        TRAIL["추적 (다중 리전)"]
    end
    CALLER -->|"모든 리전의 API"| TRAIL
    TRAIL -->|"약 5분 안에 파일 전달"| BUCKET
    TRAIL -->|"자동"| EH
    ATH -->|"SQL로 스캔"| BUCKET
    GD -.->|"독립 분석"| EH
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class TRAIL,ATH,GD proc
    class EH,BUCKET store
    class CALLER ext
```

## 3. 조사 흐름

**그림 13-3. 동작 흐름: 누가 prefix list를 바꿨나 조사**

```mermaid
sequenceDiagram
    autonumber
    participant Op as 조사자
    participant EH as 이벤트 기록
    participant S3 as 추적 버킷
    participant A as Athena
    Op->>EH: lookup-events EventName=ModifyManagedPrefixList
    EH-->>Op: 시각, userIdentity.arn, sourceIPAddress, requestParameters
    Op->>Op: 역할 세션이면 세션 이름·AssumeRole 원래 주체 추적
    Op->>A: 같은 주체의 전후 1시간 호출 전부 (S3의 장기 기록)
    A-->>Op: 변경 목록, AccessDenied 시도
    Op->>Op: 의도된 변경인지, 다른 변경은 없는지 판단
```

## 4. 실습 비용

| 리소스 | 요금(us-east-1) | 공식 요금 |
| --- | --- | --- |
| 이벤트 기록 조회 | 무료 | [CloudTrail 요금](https://aws.amazon.com/cloudtrail/pricing/) |
| 추적(관리 이벤트 첫 사본) | **무료**(같은 이벤트의 두 번째 사본부터 10만 건당 $2.00) | 같은 페이지 |
| S3 저장 | GB-월 $0.023 (실습량 수 MB) | [S3 요금](https://aws.amazon.com/s3/pricing/) |
| Athena | 스캔 **TB당 $5**, 쿼리당 최소 10MB → 실습 쿼리 10번에 1센트 미만 | [Athena 요금](https://aws.amazon.com/athena/pricing/) |
| GuardDuty | **30일 무료 평가판**, 이후 분석량 기준 | [GuardDuty 요금](https://aws.amazon.com/guardduty/pricing/) |

이미 조직 추적이 있는 계정이면 이 LAB의 추적은 **두 번째 사본**이 되어 유료입니다. 그럴 때는 13-2를 건너뛰고 조직 추적 버킷에 13-3 테이블을 만드세요.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　의심 시각과 API 작업명 → 변경을 요청한 주체와 대상

1. **Skydive에 요청** “이 실습에서 ‘의심 시각과 API 작업명’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 13-1. 이벤트 기록에서 범인 찾기 (무료)’입니다.
3. **결과 확인** **변경을 요청한 주체와 대상**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 역할 세션이 한 변경의 "원래 사람"을 찾으려면 어떤 이벤트를 어떤 값으로 이어 붙여야 하나요?

실행기 계획 · 기본 제외 12 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
source managed-cloud/aws/labs/net.sh
```

### LAB 13-1. 이벤트 기록에서 범인 찾기 (무료)

<!-- lab: paid tier=cloud -->
```bash
aws cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=ModifyManagedPrefixList \
  --max-results 5 --query 'Events[].[EventTime,Username,EventName]' --output table

# 이벤트 원문: 누가(arn), 어디서(IP·도구), 무엇을(요청 파라미터)
aws cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=ModifyManagedPrefixList \
  --max-results 1 --query 'Events[0].CloudTrailEvent' --output text \
  | python3 -c 'import json,sys; e=json.load(sys.stdin); print(json.dumps({k:e.get(k) for k in
    ("eventTime","userIdentity","sourceIPAddress","userAgent","requestParameters","errorCode")}, indent=2, ensure_ascii=False))'
```

`userIdentity.type`이 `AssumedRole`이면 `arn`의 마지막 부분이 **세션 이름**입니다. 그 세션을 만든 원래 사람은 같은 세션 이름의 `AssumeRole` 이벤트에서 찾습니다.

<!-- lab: paid tier=cloud -->
```bash
aws cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=AssumeRole --max-results 20 \
  --query 'Events[].CloudTrailEvent' --output text | tr '\t' '\n' \
  | python3 -c 'import json,sys
for line in sys.stdin:
    line=line.strip()
    if not line: continue
    e=json.loads(line); p=e.get("requestParameters") or {}
    print(e["eventTime"], (e.get("userIdentity") or {}).get("arn"), "->", p.get("roleArn"), p.get("roleSessionName"))'
```

같은 리소스에 대한 다른 변경도 확인합니다(리소스 이름으로 검색).

<!-- lab: paid tier=cloud -->
```bash
aws cloudtrail lookup-events --lookup-attributes AttributeKey=ResourceName,AttributeValue="$PL_INTERNAL" \
  --max-results 20 --query 'Events[].[EventTime,EventName,Username]' --output table
# 최근 쓰기 호출 중 권한 거부된 것
aws cloudtrail lookup-events --lookup-attributes AttributeKey=ReadOnly,AttributeValue=false --max-results 50 \
  --query "Events[?contains(CloudTrailEvent, 'AccessDenied')].[EventTime,EventName,Username]" --output table
```

### LAB 13-2. 추적 → S3 (장기 보관, 수명 주기)

<!-- lab: paid tier=cloud -->
```bash
TRAIL_BUCKET="$PREFIX-trail-$ACCOUNT_ID"; lab_save TRAIL_BUCKET "$TRAIL_BUCKET"
if [ "$AWS_REGION" = "us-east-1" ]; then aws s3api create-bucket --bucket "$TRAIL_BUCKET"
else aws s3api create-bucket --bucket "$TRAIL_BUCKET" --create-bucket-configuration "LocationConstraint=$AWS_REGION"; fi
aws s3api put-public-access-block --bucket "$TRAIL_BUCKET" \
  --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3api put-bucket-tagging --bucket "$TRAIL_BUCKET" --tagging "TagSet=[{Key=LabId,Value=$LAB_ID}]"

TRAIL_ARN="arn:aws:cloudtrail:$AWS_REGION:$ACCOUNT_ID:trail/$PREFIX-trail"
cat > "$LAB_DIR/trail-bucket-policy.json" <<EOF
{ "Version": "2012-10-17",
  "Statement": [
    { "Sid": "AclCheck", "Effect": "Allow", "Principal": { "Service": "cloudtrail.amazonaws.com" },
      "Action": "s3:GetBucketAcl", "Resource": "arn:aws:s3:::$TRAIL_BUCKET",
      "Condition": { "StringEquals": { "aws:SourceArn": "$TRAIL_ARN" } } },
    { "Sid": "Write", "Effect": "Allow", "Principal": { "Service": "cloudtrail.amazonaws.com" },
      "Action": "s3:PutObject", "Resource": "arn:aws:s3:::$TRAIL_BUCKET/AWSLogs/$ACCOUNT_ID/*",
      "Condition": { "StringEquals": { "s3:x-amz-acl": "bucket-owner-full-control", "aws:SourceArn": "$TRAIL_ARN" } } } ] }
EOF
aws s3api put-bucket-policy --bucket "$TRAIL_BUCKET" --policy "file://$LAB_DIR/trail-bucket-policy.json"

# 로그 버킷 수명 주기: 감사 로그 30일, Athena 결과 7일 후 삭제
cat > "$LAB_DIR/lifecycle.json" <<'EOF'
{ "Rules": [
  { "ID": "expire-trail", "Status": "Enabled", "Filter": { "Prefix": "AWSLogs/" }, "Expiration": { "Days": 30 } },
  { "ID": "expire-athena", "Status": "Enabled", "Filter": { "Prefix": "athena/" }, "Expiration": { "Days": 7 } } ] }
EOF
aws s3api put-bucket-lifecycle-configuration --bucket "$TRAIL_BUCKET" --lifecycle-configuration "file://$LAB_DIR/lifecycle.json"

aws cloudtrail create-trail --name "$PREFIX-trail" --s3-bucket-name "$TRAIL_BUCKET" --is-multi-region-trail \
  --enable-log-file-validation --tags-list "Key=LabId,Value=$LAB_ID"
aws cloudtrail start-logging --name "$PREFIX-trail"
aws cloudtrail get-trail-status --name "$PREFIX-trail" --query '[IsLogging,LatestDeliveryTime,LatestDeliveryError]' --output text
```

추적은 **만든 뒤의 이벤트**만 쌓습니다. 조사 연습용 이벤트를 만들기 위해 12의 장애를 한 번 더 일으키고 바로 되돌립니다.

<!-- lab: paid tier=cloud -->
```bash
V=$(pl_version "$PL_INTERNAL")
aws ec2 modify-managed-prefix-list --prefix-list-id "$PL_INTERNAL" --current-version "$V" --remove-entries Cidr=10.31.0.0/16
sleep 20
aws ec2 restore-managed-prefix-list-version --prefix-list-id "$PL_INTERNAL" --previous-version "$V" --current-version "$((V+1))"
sleep 600     # S3 전달까지 5~15분
aws s3 ls "s3://$TRAIL_BUCKET/AWSLogs/$ACCOUNT_ID/CloudTrail/$AWS_REGION/" --recursive | tail -3
```

### LAB 13-3. Athena 테이블 (파티션 프로젝션)

<!-- lab: paid tier=cloud -->
```bash
# athena 함수는 net.sh에 있습니다. 결과 위치만 이 추적 버킷으로 지정합니다.
export ATHENA_OUT="s3://$TRAIL_BUCKET/athena/"

athena "CREATE DATABASE IF NOT EXISTS efl_audit"
athena "CREATE EXTERNAL TABLE IF NOT EXISTS efl_audit.cloudtrail (
  eventversion STRING,
  useridentity STRUCT<type:STRING, principalid:STRING, arn:STRING, accountid:STRING,
                      accesskeyid:STRING, username:STRING,
                      sessioncontext:STRUCT<sessionissuer:STRUCT<type:STRING, arn:STRING, username:STRING>>>,
  eventtime STRING, eventsource STRING, eventname STRING, awsregion STRING,
  sourceipaddress STRING, useragent STRING, errorcode STRING, errormessage STRING,
  requestparameters STRING, responseelements STRING, requestid STRING, eventid STRING,
  readonly STRING, eventtype STRING, recipientaccountid STRING)
PARTITIONED BY (region STRING, dt STRING)
ROW FORMAT SERDE 'org.apache.hive.hcatalog.data.JsonSerDe'
STORED AS INPUTFORMAT 'com.amazon.emr.cloudtrail.CloudTrailInputFormat'
OUTPUTFORMAT 'org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat'
LOCATION 's3://$TRAIL_BUCKET/AWSLogs/$ACCOUNT_ID/CloudTrail/'
TBLPROPERTIES (
  'projection.enabled'='true',
  'projection.region.type'='enum', 'projection.region.values'='us-east-1,ap-northeast-2',
  'projection.dt.type'='date', 'projection.dt.format'='yyyy/MM/dd',
  'projection.dt.range'='2026/01/01,NOW', 'projection.dt.interval'='1', 'projection.dt.interval.unit'='DAYS',
  'storage.location.template'='s3://$TRAIL_BUCKET/AWSLogs/$ACCOUNT_ID/CloudTrail/\${region}/\${dt}')"
```

### LAB 13-4. 조사 쿼리

조건에 **`region`과 `dt`를 꼭 넣어야** 그날 폴더만 읽습니다. 빼면 전체를 스캔합니다.

<!-- lab: paid tier=cloud -->
```bash
TODAY=$(date -u +%Y/%m/%d)

# 1) 네트워크 설정을 바꾼 호출 (누가·언제·무엇을)
athena "SELECT eventtime, useridentity.arn, eventname, sourceipaddress, substr(requestparameters,1,120)
FROM efl_audit.cloudtrail
WHERE region='$AWS_REGION' AND dt='$TODAY'
  AND eventname IN ('ModifyManagedPrefixList','RestoreManagedPrefixListVersion','RevokeSecurityGroupIngress',
                    'AuthorizeSecurityGroupIngress','DeleteRoute','CreateRoute','DisableTransitGatewayRouteTablePropagation')
ORDER BY eventtime"

# 2) 같은 주체가 앞뒤로 한 일 전부
athena "SELECT eventtime, eventname, errorcode
FROM efl_audit.cloudtrail
WHERE region='$AWS_REGION' AND dt='$TODAY' AND readonly='false'
  AND useridentity.arn = (SELECT max(useridentity.arn) FROM efl_audit.cloudtrail
                          WHERE region='$AWS_REGION' AND dt='$TODAY' AND eventname='ModifyManagedPrefixList')
ORDER BY eventtime"

# 3) 권한 거부가 많은 주체 (권한 오류·탐색 시도)
athena "SELECT useridentity.arn, eventname, count(*) AS n
FROM efl_audit.cloudtrail
WHERE region='$AWS_REGION' AND dt='$TODAY' AND errorcode IN ('AccessDenied','Client.UnauthorizedOperation','AccessDeniedException')
GROUP BY 1,2 ORDER BY n DESC LIMIT 10"

# 4) 역할 위임 사슬: 누가 어떤 역할을 어떤 세션 이름으로 맡았나 (08의 deployer 포함)
athena "SELECT eventtime, useridentity.arn, json_extract_scalar(requestparameters,'$.roleArn') AS role,
       json_extract_scalar(requestparameters,'$.roleSessionName') AS session
FROM efl_audit.cloudtrail
WHERE region='$AWS_REGION' AND dt='$TODAY' AND eventname='AssumeRole' ORDER BY eventtime DESC LIMIT 10"
```

### LAB 13-5. GuardDuty 샘플 탐지 결과

<!-- lab: paid tier=cloud -->
```bash
DETECTOR=$(aws guardduty list-detectors --query 'DetectorIds[0]' --output text)
if [ "$DETECTOR" = "None" ] || [ -z "$DETECTOR" ]; then
  DETECTOR=$(aws guardduty create-detector --enable --tags "LabId=$LAB_ID" --query DetectorId --output text)
  lab_save GD_CREATED_BY_LAB "$DETECTOR"        # 정리 때 이 LAB이 만든 것만 지움
fi
lab_save DETECTOR "$DETECTOR"

aws guardduty create-sample-findings --detector-id "$DETECTOR" \
  --finding-types Recon:EC2/PortProbeUnprotectedPort UnauthorizedAccess:IAMUser/InstanceCredentialExfiltration.OutsideAWS
sleep 10
IDS=$(aws guardduty list-findings --detector-id "$DETECTOR" \
  --finding-criteria '{"Criterion":{"service.additionalInfo.sample":{"Eq":["true"]}}}' --query 'FindingIds' --output text)
aws guardduty get-findings --detector-id "$DETECTOR" --finding-ids $IDS \
  --query 'Findings[].[Severity,Type,Title]' --output table
```

운영에서는 탐지 결과를 EventBridge 규칙(`source = aws.guardduty`, 심각도 7 이상)으로 SNS·채팅에 보내고, 조직의 위임 관리자 계정에서 모든 계정을 한 번에 켭니다.

## 6. GCP·Azure에서 같은 일

| 하는 일 | GCP | Azure |
| --- | --- | --- |
| 최근 변경 조회 | 관리 활동 로그(항상 켜짐, 400일 무료) | 활동 로그(90일) |
| 장기 보관 | 로그 라우터 싱크 → Cloud Storage·BigQuery | 진단 설정 → 스토리지·Log Analytics |
| SQL 조사 | BigQuery(싱크 대상) | Log Analytics KQL |
| 위협 탐지 | Security Command Center | Defender for Cloud |

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# GCP: 방화벽 규칙을 바꾼 사람, 감사 로그를 버킷으로 장기 보관
gcloud logging read 'logName:"cloudaudit.googleapis.com%2Factivity" AND protoPayload.methodName:"compute.firewalls"' \
  --freshness 1d --limit 10 \
  --format 'table(timestamp,protoPayload.authenticationInfo.principalEmail,protoPayload.methodName,protoPayload.resourceName)'
gcloud logging sinks create efl-audit-to-gcs "storage.googleapis.com/efl-audit-$(gcloud config get-value project)" \
  --log-filter 'logName:"cloudaudit.googleapis.com"'
```

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# Azure: NSG를 바꾼 사람, 활동 로그를 스토리지로 내보내기
az monitor activity-log list --offset 1d \
  --query "[?contains(operationName.value,'networkSecurityGroups')].{time:eventTimestamp,who:caller,op:operationName.value,status:status.value}" -o table
az monitor diagnostic-settings subscription create --name efl-activity --location koreacentral \
  --storage-account "/subscriptions/$(az account show --query id -o tsv)/resourceGroups/efl-lab/providers/Microsoft.Storage/storageAccounts/eflaudit" \
  --logs '[{"category":"Administrative","enabled":true},{"category":"Security","enabled":true}]'
```

## 7. 정리

<!-- lab: paid tier=cloud -->
```bash
aws cloudtrail stop-logging --name "$PREFIX-trail"
aws cloudtrail delete-trail --name "$PREFIX-trail"
athena "DROP TABLE IF EXISTS efl_audit.cloudtrail"; athena "DROP DATABASE IF EXISTS efl_audit"
aws s3 rb "s3://$TRAIL_BUCKET" --force
[ -n "${GD_CREATED_BY_LAB:-}" ] && aws guardduty delete-detector --detector-id "$GD_CREATED_BY_LAB"
```

09~12의 네트워크·LB·Lambda까지 전부 지우려면 `bash managed-cloud/aws/labs/cleanup-scenarios.sh`.

## 8. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 이벤트 기록은 리전별 | 다른 리전·전역 서비스(IAM은 us-east-1) 이벤트는 그 리전에서 조회 |
| `lookup-events` 속도 | 초당 2회 제한, 속성 하나로만 필터 |
| 전달 지연 | 평균 5분, 길면 15분. 방금 한 일이 안 보이면 기다리기 |
| 두 번째 사본 유료 | 조직 추적이 있는데 계정 추적을 또 만들면 관리 이벤트 비용 발생 |
| Athena 전체 스캔 | 파티션 조건을 빼면 모든 날짜를 읽음 → 비용·시간 |
| 데이터 이벤트 | S3 객체 접근은 기본으로 기록 안 됨. 필요한 버킷만 선택해 켜기 |
| GuardDuty 리전 | 리전마다 켜야 하고, 탐지만 하고 차단하지 않음 |

## 9. 문제 해결

| 증상 | 확인 |
| --- | --- |
| `LatestDeliveryError`에 AccessDenied | 버킷 정책의 `aws:SourceArn`·경로(`AWSLogs/계정/`) |
| Athena 결과 0건 | `dt` 형식(yyyy/MM/dd), `region` 값, S3 경로에 파일이 있는지 |
| Athena `HIVE_CURSOR_ERROR` | 다른 파일(다이제스트 등)이 같은 경로에 있음 → LOCATION을 `CloudTrail/` 아래로 |
| 샘플 탐지 결과가 안 보임 | 탐지기 리전, `service.additionalInfo.sample` 조건 |

## 10. 확인 문제

1. 역할 세션이 한 변경의 "원래 사람"을 찾으려면 어떤 이벤트를 어떤 값으로 이어 붙여야 하나요?
2. Athena 쿼리에서 `dt` 조건을 빼면 비용이 어떻게 달라지나요?
3. 감사 로그 버킷에 수명 주기 "30일 후 삭제"를 걸 때 확인해야 할 규정상 조건은?
