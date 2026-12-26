# AWS 06. 비용 — Cost Explorer·태그 활성화·고아 리소스·요금 조회

[← AWS 05](05-cloudwatch.md) · [AWS 코스](../README.md) · [공통 강의 06](../../shared/lessons/06-cost.md) · [다음: AWS 07 장애 훈련 →](07-incident-drills.md)

서버를 지운 뒤에도 NAT 게이트웨이, 탄력적 IP(EIP), 디스크, 스냅샷에는 요금이 붙을 수 있습니다. Cost Explorer API로 어떤 항목에 비용이 들었는지 확인하고 남은 자원을 찾습니다. 실습별 비용을 추적하려면 `LabId`를 비용 할당 태그로 활성화합니다.

## 1. AWS에서의 이름

| 공통 개념 | AWS |
| --- | --- |
| 비용 조회 | Cost Explorer (`aws ce`) — **API 요청당 $0.01** |
| 태그별 비용 | Cost allocation tags (활성화 후부터 반영, 최대 24시간) |
| 이상 탐지 | Cost Anomaly Detection (무료) |
| 권장 사항 | Compute Optimizer, Trusted Advisor, Cost Optimization Hub |
| 요금표 | Price List (공개 오퍼 파일 / `aws pricing` API) |

**그림 6-1. 논리 구조: 비용 데이터를 보는 도구**

```mermaid
flowchart LR
    USE["사용량<br/>LabId 태그"] -->|"집계"| CE["Cost Explorer<br/>서비스 · 사용 유형 · 태그별"]
    TAGACT["비용 할당 태그 활성화"] -.->|"켠 뒤부터 반영"| CE
    USE -->|"평소와 비교"| ANOM["Cost Anomaly Detection"]
    USE -->|"분석"| REC["Compute Optimizer · Cost Optimization Hub"]
    ORPH["고아 리소스<br/>NAT · EIP · 디스크 · 스냅샷"] -->|"계속 과금"| USE
    PRICE["Price List 오퍼 파일"] -->|"시간당 단가"| EST["예상 비용 계산"]
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class TAGACT ctrl
```

**그림 6-2. 물리 구조: 비용 API와 요금 파일의 위치**

```mermaid
flowchart TB
    subgraph PC["작업 PC"]
        CLI["aws CLI · curl · jq"]
    end
    subgraph AWS["AWS"]
        CEAPI["Cost Explorer API<br/>us-east-1 엔드포인트, 요청당 $0.01"]
        BILL[("청구 데이터<br/>몇 시간 지연")]
        subgraph REG["리전 us-east-1"]
            ORPH["남은 NAT · EIP · EBS · 스냅샷"]
        end
        PRICEF[("pricing.us-east-1.amazonaws.com<br/>공개 오퍼 CSV")]
    end
    CLI -->|"get-cost-and-usage"| CEAPI
    CEAPI -->|"조회"| BILL
    CLI -->|"describe-*"| ORPH
    CLI -->|"인증 없이 내려받기"| PRICEF
    ORPH -.->|"계량"| BILL
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class CLI,CEAPI,ORPH proc
    class BILL,PRICEF store
```

## 2. 실습 비용

| 항목 | 요금 | 공식 |
| --- | --- | --- |
| `aws ce get-cost-and-usage` 등 | 요청당 $0.01 → 이 LAB 약 $0.05 | [Cost Explorer 요금](https://aws.amazon.com/aws-cost-management/aws-cost-explorer/pricing/) |
| 비용 할당 태그·이상 탐지 | 무료 | [Cost Anomaly Detection](https://aws.amazon.com/aws-cost-management/aws-cost-anomaly-detection/) |
| 공개 요금 파일 다운로드 | 무료 | [Price List 문서](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/using-price-list-query-api.html) |

## 3. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　서비스별 사용량 → 총비용에서 큰 비중을 차지하는 항목

1. **Skydive에 요청** “이 실습에서 ‘서비스별 사용량’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 6-1. 이번 달 서비스별 비용 ($0.01)’입니다.
3. **결과 확인** **총비용에서 큰 비중을 차지하는 항목**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** LAB 6-2 결과에 NatGateway-Hours가 계속 늘어난다면 어떤 명령으로 찾아 지우나요?

실행기 계획 · 기본 제외 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
M_START=$(date -u +%Y-%m-01); TOMORROW=$(date -u -d '+1 day' +%F)
```

### LAB 6-1. 이번 달 서비스별 비용 ($0.01)

<!-- lab: paid tier=cloud -->
```bash
aws ce get-cost-and-usage --time-period "Start=$M_START,End=$TOMORROW" \
  --granularity MONTHLY --metrics UnblendedCost \
  --group-by Type=DIMENSION,Key=SERVICE \
  --query 'ResultsByTime[0].Groups[?Metrics.UnblendedCost.Amount>`0.001`].[Keys[0],Metrics.UnblendedCost.Amount]' \
  --output table
```

크레딧이 적용된 계정은 `UnblendedCost`가 0에 가깝게 보일 수 있습니다. 크레딧 전 금액을 보려면 `--filter '{"Not":{"Dimensions":{"Key":"RECORD_TYPE","Values":["Credit"]}}}'`를 붙입니다.

### LAB 6-2. "EC2-Other"를 사용 유형으로 쪼개기 ($0.01)

NAT·EBS·공인 IP는 콘솔에서 `EC2 - Other`로 뭉쳐 보입니다.

<!-- lab: paid tier=cloud -->
```bash
aws ce get-cost-and-usage --time-period "Start=$M_START,End=$TOMORROW" \
  --granularity MONTHLY --metrics UnblendedCost \
  --filter '{"Dimensions":{"Key":"SERVICE","Values":["EC2 - Other"]}}' \
  --group-by Type=DIMENSION,Key=USAGE_TYPE \
  --query 'ResultsByTime[0].Groups[].[Keys[0],Metrics.UnblendedCost.Amount]' --output table
```

`NatGateway-Hours`, `NatGateway-Bytes`, `EBS:VolumeUsage.gp3`, `PublicIPv4:InUseAddress` 같은 이름이 보입니다.

### LAB 6-3. 태그별 비용 켜기

<!-- lab: paid tier=cloud -->
```bash
aws ce list-cost-allocation-tags --status Inactive --query 'CostAllocationTags[].TagKey' --output text
aws ce update-cost-allocation-tags-status \
  --cost-allocation-tags-status "TagKey=LabId,Status=Active" "TagKey=$TAG_KEY,Status=Active"
```

태그 키가 목록에 없으면 아직 그 태그가 붙은 리소스의 청구 데이터가 없는 것입니다(최대 24시간). 활성화 **이후** 비용만 태그별로 나뉩니다. 다음 날 확인:

<!-- lab: paid tier=cloud -->
```bash
aws ce get-cost-and-usage --time-period "Start=$M_START,End=$TOMORROW" --granularity DAILY \
  --metrics UnblendedCost --group-by Type=TAG,Key=LabId \
  --query 'ResultsByTime[].[TimePeriod.Start,Groups[0].Keys[0],Groups[0].Metrics.UnblendedCost.Amount]' --output text
```

### LAB 6-4. 고아 리소스 찾기 (무료)

청구 데이터는 늦게 오므로 **리소스 목록으로** 찾는 것이 정확합니다.

<!-- lab: paid tier=cloud -->
```bash
echo "== NAT Gateway (available)";  aws ec2 describe-nat-gateways --filter Name=state,Values=available \
  --query 'NatGateways[].[NatGatewayId,SubnetId,CreateTime]' --output text
echo "== 연결 안 된 EIP";            aws ec2 describe-addresses \
  --query 'Addresses[?AssociationId==null].[AllocationId,PublicIp]' --output text
echo "== 붙지 않은 EBS";             aws ec2 describe-volumes --filters Name=status,Values=available \
  --query 'Volumes[].[VolumeId,Size,CreateTime]' --output text
echo "== 내 EBS 스냅샷";             aws ec2 describe-snapshots --owner-ids self \
  --query 'Snapshots[].[SnapshotId,VolumeSize,StartTime]' --output text
echo "== RDS 수동 스냅샷";           aws rds describe-db-snapshots --snapshot-type manual \
  --query 'DBSnapshots[].[DBSnapshotIdentifier,AllocatedStorage]' --output text
echo "== EKS 클러스터";              aws eks list-clusters --query clusters --output text
echo "== 로드 밸런서";               aws elbv2 describe-load-balancers --query 'LoadBalancers[].[LoadBalancerName,Type]' --output text
echo "== 보존 기간 없는 로그 그룹";   aws logs describe-log-groups \
  --query 'logGroups[?retentionInDays==null].[logGroupName,storedBytes]' --output text
```

다른 리전도 확인하려면 앞에 `for r in $(aws ec2 describe-regions --query 'Regions[].RegionName' --output text); do AWS_REGION=$r ...; done`로 감쌉니다.

### LAB 6-5. 이상 탐지 켜기 (무료)

<!-- lab: paid tier=cloud -->
```bash
MON=$(aws ce create-anomaly-monitor --anomaly-monitor \
  '{"MonitorName":"efl-services","MonitorType":"DIMENSIONAL","MonitorDimension":"SERVICE"}' \
  --query MonitorArn --output text)
aws ce create-anomaly-subscription --anomaly-subscription "{
  \"SubscriptionName\":\"efl-daily\",\"MonitorArnList\":[\"$MON\"],
  \"Subscribers\":[{\"Type\":\"EMAIL\",\"Address\":\"${LAB_EMAIL:-you@example.com}\"}],
  \"Frequency\":\"DAILY\",
  \"ThresholdExpression\":{\"Dimensions\":{\"Key\":\"ANOMALY_TOTAL_IMPACT_ABSOLUTE\",\"Values\":[\"5\"],\"MatchOptions\":[\"GREATER_THAN_OR_EQUAL\"]}}}"
```

### LAB 6-6. 시간당 요금을 공개 요금 파일에서 직접 조회 (무료)

<!-- lab: paid tier=cloud -->
```bash
B=https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws
curl -s "$B/AmazonEKS/current/$AWS_REGION/index.csv" | grep '"OnDemand"' \
  | grep -i 'cluster usage' | awk -F'","' '{print $10, $5}' | sort -u | head -5
curl -s "$B/AmazonRDS/current/$AWS_REGION/index.csv" | grep '"OnDemand"' | grep '"db.t4g.micro"' \
  | grep '"PostgreSQL"' | grep -m2 '"Single-AZ"\|"Multi-AZ"' | awk -F'","' '{print $10, $5}'
```

10번째 열이 USD 단가, 5번째 열이 요금 설명입니다(9번째 열이 단위). RDS 파일은 수백 MB라 1~3분 걸립니다. 서울 리전은 `AWS_REGION=ap-northeast-2`로 같은 명령을 실행해 비교합니다.

## 4. 정리

<!-- lab: paid tier=cloud -->
```bash
aws ce get-anomaly-subscriptions --query 'AnomalySubscriptions[?SubscriptionName==`efl-daily`].SubscriptionArn' --output text \
  | xargs -r -n1 aws ce delete-anomaly-subscription --subscription-arn
aws ce get-anomaly-monitors --query 'AnomalyMonitors[?MonitorName==`efl-services`].MonitorArn' --output text \
  | xargs -r -n1 aws ce delete-anomaly-monitor --monitor-arn
```

이상 탐지는 무료이므로 남겨 둬도 됩니다. 비용 할당 태그 활성화도 그대로 둡니다.

## 5. 제약·함정

| 함정 | 설명 |
| --- | --- |
| `ce` 호출 비용 | 스크립트로 반복 호출하면 쌓임. 하루 1회면 충분 |
| 크레딧 상쇄 | 무료 플랜 크레딧이 비용을 0으로 보이게 함 → `RECORD_TYPE` 필터 |
| 리전 | 고아 리소스 명령은 리전별. 실습한 리전을 모두 확인 |

## 6. 확인 문제

1. LAB 6-2 결과에 `NatGateway-Hours`가 계속 늘어난다면 어떤 명령으로 찾아 지우나요?
2. 태그를 오늘 활성화했을 때 지난주 비용을 태그별로 볼 수 있나요?
