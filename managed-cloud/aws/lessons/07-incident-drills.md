# AWS 07. 장애 훈련 — 노드 강제 종료·DB 재시작·권한 회수·할당량·범인 찾기

[← AWS 06](06-cost.md) · [AWS 코스](../README.md) · [공통 강의 07](../../shared/lessons/07-incident-response.md) · [다음: AWS 08 멀티 계정 IAM →](08-multi-account-iam.md)

03강의 EKS와 04강의 RDS에서 장애 다섯 가지(D1~D5)를 재현합니다. 장애마다 처음 보인 증상과 원인을 구분해 기록하고, 같은 요청을 다시 보내 정상으로 돌아왔는지 확인합니다. 마지막에는 [정리 스크립트](../labs/cleanup.sh)로 실습 자원을 삭제합니다.

## 1. AWS에서 장애를 볼 곳

| 질문 | 도구 | 명령/위치 |
| --- | --- | --- |
| AWS 쪽 장애인가 | AWS Health Dashboard | 콘솔 `health.aws.amazon.com` (계정 이벤트 API는 Business 지원 이상) |
| 최근 누가 바꿨나 | CloudTrail | `aws cloudtrail lookup-events` |
| 한도 문제인가 | Service Quotas | `aws service-quotas get-service-quota` |
| 노드 교체가 되고 있나 | Auto Scaling 활동 | `aws autoscaling describe-scaling-activities` |
| DB에 무슨 일이 | RDS events | `aws rds describe-events` |

**그림 7-1. 물리 구조: 장애 훈련 D1~D5가 건드리는 곳**

```mermaid
flowchart TB
    subgraph REG["리전 us-east-1"]
        subgraph VPC["VPC (02)"]
            subgraph AZA["AZ a"]
                N1["EKS 노드 1<br/>D1 강제 종료"]
                DB["RDS 인스턴스<br/>D2 재시작"]
            end
            subgraph AZB["AZ b"]
                N2["EKS 노드 2"]
            end
        end
        ASG["Auto Scaling Group<br/>노드 교체"]
        CT[("CloudTrail<br/>D3 · D5 원인 조사")]
        QUOTA["Service Quotas<br/>D4 한도"]
    end
    IAMR["IAM 역할<br/>D3 권한 회수"]
    ASG -.->|"새 노드 생성"| N1
    N1 -->|"5432"| DB
    N2 -->|"5432"| DB
    IAMR -.->|"거부 기록"| CT
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class N1,N2,DB,ASG proc
    class CT store
    class QUOTA,IAMR ctrl
```

**그림 7-2. 논리 구조: 질문 → 도구 → 증거**

```mermaid
flowchart LR
    Q1["AWS 쪽 장애인가"] -->|"확인"| HEALTH["Health Dashboard"]
    Q2["누가 바꿨나"] -->|"확인"| TRAIL["CloudTrail lookup-events"]
    Q3["한도 문제인가"] -->|"확인"| SQ["Service Quotas"]
    Q4["노드 교체 중인가"] -->|"확인"| ACT["Auto Scaling 활동"]
    Q5["DB에 무슨 일이"] -->|"확인"| EV["RDS events"]
    TRAIL -->|"결과"| REC["훈련 기록표<br/>관찰 · 원인 · 회복"]
    ACT -->|"결과"| REC
    EV -->|"결과"| REC
```

## 2. 실습 비용

03(EKS 약 $0.24/시간)과 04(RDS 약 $0.02/시간)를 켜 둔 시간만큼입니다. 훈련 전체 40분이면 약 **$0.20**입니다. 추가 리소스는 만들지 않습니다.

## 3. 준비

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
aws eks update-kubeconfig --name "$CLUSTER" --region "$AWS_REGION"
kubectl get nodes; aws rds describe-db-instances --db-instance-identifier "$DB" --query 'DBInstances[0].DBInstanceStatus'
kubectl create deployment web --image=nginx:1.29.8 --replicas=4 2>/dev/null || kubectl scale deploy/web --replicas=4
kubectl wait --for=condition=available deploy/web --timeout=180s
```

사건마다 [사건 기록 양식](../../../foundations/templates/incident-report.md)에 시각·증상·증거를 적습니다.

## 4. 훈련

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　장애가 시작된 지점 → 정상 요청이 돌아온 시점

1. **Skydive에 요청** “이 실습에서 ‘장애가 시작된 지점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요.
3. **결과 확인** **정상 요청이 돌아온 시점**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** D1에서 Deployment replicas가 1이었다면 서비스 중단 시간은 무엇으로 결정되나요?

실행기 계획 · 기본 제외 7 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### D1. 노드 VM 강제 종료

<!-- lab: paid tier=cloud -->
```bash
NODE=$(kubectl get nodes -o jsonpath='{.items[0].metadata.name}')
IID=$(kubectl get node "$NODE" -o jsonpath='{.spec.providerID}' | awk -F/ '{print $NF}')
echo "종료할 노드 $NODE = $IID"; T0=$(date -u +%FT%TZ)
aws ec2 terminate-instances --instance-ids "$IID" >/dev/null

kubectl get nodes -w &  W=$!                 # NotReady → 사라짐 → 새 노드 Ready
sleep 240; kill $W
kubectl get pods -o wide                     # web Pod 4개 모두 Running, 남은 노드/새 노드에 분포
ASG=$(aws eks describe-nodegroup --cluster-name "$CLUSTER" --nodegroup-name ng1 \
  --query 'nodegroup.resources.autoScalingGroups[0].name' --output text)
aws autoscaling describe-scaling-activities --auto-scaling-group-name "$ASG" --max-items 3 \
  --query 'Activities[].[StartTime,StatusCode,Description]' --output table
```

기록할 것: 노드가 NotReady가 되기까지, 새 노드가 Ready가 되기까지 걸린 시간. ASG 활동에 "Terminating ... instance was taken out of service" → "Launching a new EC2 instance"가 보입니다.

### D2. DB 재시작과 연결 끊김 시간

<!-- lab: paid tier=cloud -->
```bash
export PGPASSWORD="$PGPASS_LAB" PGUSER=efladmin PGDATABASE=postgres PGSSLMODE=require
( for i in $(seq 1 120); do
    printf '%s ' "$(date +%T)"; psql -h "$PGHOST" -tAc "select 'ok'" 2>&1 | head -1; sleep 2
  done ) > /tmp/d2.log &
sleep 6; aws rds reboot-db-instance --db-instance-identifier "$DB" >/dev/null
aws rds wait db-instance-available --db-instance-identifier "$DB"; sleep 10; kill %1 2>/dev/null
grep -v ' ok$' /tmp/d2.log | head -3; grep -v ' ok$' /tmp/d2.log | tail -1   # 끊김 시작·끝
aws rds describe-events --source-type db-instance --source-identifier "$DB" --duration 30 \
  --query 'Events[].[Date,Message]' --output text
```

단일 AZ 재시작은 보통 1~3분 끊깁니다. 앱은 **재연결 로직**이 있어야 이 시간을 견딥니다.

### D3. 권한 회수 → 거부 → 감사 로그로 원인 찾기

03 LAB 3-4의 Pod Identity 역할에서 S3 정책을 떼어 냅니다.

<!-- lab: paid tier=cloud -->
```bash
kubectl get sa s3-reader >/dev/null 2>&1 || echo "03 LAB 3-4를 먼저 실행하세요"
aws iam detach-role-policy --role-name "$POD_ROLE" --policy-arn arn:aws:iam::aws:policy/AmazonS3ReadOnlyAccess
sleep 15
kubectl run s3test --rm -i --restart=Never --image=amazon/aws-cli:2.43.3 \
  --overrides='{"spec":{"serviceAccountName":"s3-reader"}}' -- s3 ls 2>&1 | tail -1   # AccessDenied

sleep 120
aws cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=DetachRolePolicy \
  --region us-east-1 --max-results 3 --query 'Events[].[EventTime,Username]' --output table
aws iam attach-role-policy --role-name "$POD_ROLE" --policy-arn arn:aws:iam::aws:policy/AmazonS3ReadOnlyAccess   # 회복
```

IAM은 전역 서비스라 이벤트가 **us-east-1** CloudTrail에 남습니다.

### D4. 할당량 확인과 한도 오류 구분

<!-- lab: paid tier=cloud -->
```bash
# EC2 온디맨드 Standard 계열(t·m·c·r) 동시 vCPU 한도
aws service-quotas get-service-quota --service-code ec2 --quota-code L-1216C47A \
  --query 'Quota.[QuotaName,Value]' --output text
aws service-quotas get-service-quota --service-code eks --quota-code L-1194D53C \
  --query 'Quota.[QuotaName,Value]' --output text 2>/dev/null || true   # 리전당 클러스터 수
# 노드 그룹 최대치를 넘는 요청: 할당량이 아니라 설정 오류
aws eks update-nodegroup-config --cluster-name "$CLUSTER" --nodegroup-name ng1 \
  --scaling-config minSize=1,maxSize=3,desiredSize=5 2>&1 | tail -1
```

| 오류 문구 | 원인 | 대응 |
| --- | --- | --- |
| `VcpuLimitExceeded` | 계정 vCPU 할당량 | `request-service-quota-increase` 또는 작은 인스턴스 |
| `InsufficientInstanceCapacity` | 그 AZ에 재고 없음 | 다른 AZ·인스턴스 종류 |
| `InvalidParameterException ... desiredSize` | 노드 그룹 설정 범위 | maxSize 조정 |

### D5. "누가 내 노드를 지웠나"

<!-- lab: paid tier=cloud -->
```bash
aws cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=TerminateInstances \
  --start-time "$T0" --query 'Events[].[EventTime,Username,Resources[0].ResourceName]' --output table
```

D1에서 내가 지운 기록과 ASG(`AutoScaling` 서비스 역할)가 교체 과정에서 호출한 기록이 함께 보입니다. **사람이 지운 것과 자동화가 지운 것**을 `Username`으로 구분합니다.

## 5. 회복 확인 체크리스트

| 항목 | 명령 | 기대값 |
| --- | --- | --- |
| 노드 | `kubectl get nodes` | Ready 2대 |
| 워크로드 | `kubectl get deploy web` | 4/4 |
| DB | `psql -h "$PGHOST" -tAc "select count(*) from orders"` | 100 |
| 권한 | D3의 `s3 ls` 재실행 | 버킷 목록 (또는 빈 결과, 오류 없음) |

## 6. 코스 전체 정리

<!-- lab: paid tier=cloud -->
```bash
bash managed-cloud/aws/labs/cleanup.sh          # 목록을 보여 주고 확인 후 삭제
```

스크립트가 EKS → RDS → 스냅샷 → NAT → EIP → Flow Log·버킷 → VPC → IAM 역할 → SNS·경보·로그 그룹 순서로 지우고, 마지막에 `LabId` 태그로 남은 리소스를 다시 보여 줍니다. 예산(00)은 남깁니다.

## 7. 확인 문제

1. D1에서 Deployment replicas가 1이었다면 서비스 중단 시간은 무엇으로 결정되나요?
2. D3에서 CloudTrail을 us-east-1에서 찾아야 했던 이유는?
3. `InsufficientInstanceCapacity`를 받았을 때 할당량 증설을 요청하면 해결되나요?
