# GCP 07. 장애 훈련 — 노드 VM 삭제·DB 재시작·권한 회수·할당량·범인 찾기

[← GCP 06](06-cost.md) · [GCP 코스](../README.md) · [공통 강의 07](../../shared/lessons/07-incident-response.md)

> [운영 심화 08~21강](../../gcp-reliability/README.md)은 별도 로컬 실습입니다. 07강에서 프로젝트를 정리한 뒤 시작하세요. [배포 기록지](../../gcp-reliability/runbook.md)에 작업 전후의 주문 수와 오류, 복구 시각을 남깁니다.

03강의 GKE와 04강의 Cloud SQL에서 장애 다섯 가지(D1~D5)를 재현합니다. 문제가 생긴 시점부터 같은 요청이 다시 성공할 때까지 어떤 기록이 달라졌는지 살펴봅니다. 마지막으로 대상 ID를 확인하고 **이번 실습 전용 프로젝트**를 삭제해 자원을 정리합니다.

## 1. GCP에서 장애를 볼 곳

| 질문 | 도구 | 명령/위치 |
| --- | --- | --- |
| Google 쪽 장애인가 | Service Health(공개) / **Personalized Service Health**(내 프로젝트) | `status.cloud.google.com`, Service Health API |
| 최근 누가 바꿨나 | Admin Activity 감사 로그 | `gcloud logging read` |
| 한도 문제인가 | Cloud Quotas | `gcloud compute regions describe`, `gcloud compute project-info describe` |
| 노드 교체가 되나 | MIG 작업, GKE 노드 자동 복구 | `gcloud compute operations list` |
| DB에 무슨 일이 | Cloud SQL operations | `gcloud sql operations list` |

**그림 7-1. 물리 구조: 장애 훈련 D1~D5가 건드리는 곳**

```mermaid
flowchart TB
    subgraph PROJ["프로젝트"]
        subgraph REG["리전 us-central1"]
            subgraph ZA["존 us-central1-a"]
                N1["GKE 노드 1<br/>D1 직접 삭제"]
                N2["GKE 노드 2"]
            end
            SQL["Cloud SQL<br/>D2 재시작"]
            MIG["MIG<br/>노드 재생성"]
        end
        AUD[("Admin Activity 감사 로그<br/>D3 · D5")]
        QUOTA["Cloud Quotas<br/>D4"]
    end
    PSH["Personalized Service Health<br/>D0"]
    MIG -.->|"재생성"| N1
    N1 -->|"5432"| SQL
    N2 -->|"5432"| SQL
    PSH -.->|"영향 알림"| REG
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class N1,N2,SQL,MIG proc
    class AUD store
    class QUOTA,PSH ctrl
```

**그림 7-2. 논리 구조: 질문 → 도구 → 증거**

```mermaid
flowchart LR
    Q1["Google 쪽 장애인가"] -->|"확인"| PSH["Personalized Service Health"]
    Q2["누가 바꿨나"] -->|"확인"| AUD["gcloud logging read"]
    Q3["한도 문제인가"] -->|"확인"| QU["regions describe"]
    Q4["노드 교체 중인가"] -->|"확인"| OPS["compute operations list"]
    Q5["DB에 무슨 일이"] -->|"확인"| SQLOPS["sql operations list"]
    AUD -->|"결과"| REC["훈련 기록표"]
    OPS -->|"결과"| REC
    SQLOPS -->|"결과"| REC
```

## 2. 실습 비용

03(약 $0.083/시간)과 04(약 $0.013/시간)를 켜 둔 시간만큼입니다. 훈련 40분의 고정분은 약 **$0.064**입니다. [관리비 크레딧과 추가 요금](../../shared/cost.md#gcp)을 확인하세요.

## 3. 준비

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/gcp/labs/env.sh
gcloud container clusters get-credentials "$CLUSTER" --zone="$ZONE"
kubectl get nodes; gcloud sql instances describe "$SQL" --format='value(state)'
kubectl create deployment web --image=nginx:1.29.8 --replicas=4 2>/dev/null || kubectl scale deploy/web --replicas=4
kubectl wait --for=condition=available deploy/web --timeout=180s
gcloud services enable servicehealth.googleapis.com
```

사건마다 [사건 기록 양식](../../../foundations/templates/incident-report.md)에 시각·증상·증거를 적습니다.

## 4. 훈련

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　고장 발생 지점 → 복구 후 정상 요청의 근거

1. **Skydive에 요청** “이 실습에서 ‘고장 발생 지점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요.
3. **결과 확인** **복구 후 정상 요청의 근거**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** D1에서 노드 이름이 그대로였던 이유는? AWS의 D1과 무엇이 다른가요?

실행기 계획 · 기본 제외 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### D0. Personalized Service Health 확인

<!-- lab: paid tier=cloud -->
```bash
curl -s -H "Authorization: Bearer $(token)" \
  "https://servicehealth.googleapis.com/v1/projects/$PROJECT/locations/global/events?filter=state%3DACTIVE" \
  | jq '.events // [] | map({title, category, state, startTime})'
```

비어 있으면 현재 내 프로젝트에 영향을 주는 Google 쪽 사건이 없다는 뜻입니다. 장애 대응 첫 5분에 이것부터 봅니다.

### D1. 노드 VM 직접 삭제

<!-- lab: paid tier=cloud -->
```bash
NODE=$(kubectl get nodes -o jsonpath='{.items[0].metadata.name}'); T0=$(date -u +%FT%TZ)
gcloud compute instances delete "$NODE" --zone="$ZONE" --quiet &
kubectl get nodes -w & W=$!
sleep 300; kill $W 2>/dev/null; wait
kubectl get nodes; kubectl get pods -o wide
gcloud compute operations list --filter="targetLink~$NODE" --format='table(operationType, status, user, insertTime)'
```

MIG가 같은 이름의 VM을 다시 만듭니다(`operationType: insert`, `user`가 Google 서비스 계정). 노드 이름이 같으므로 Kubernetes에는 **같은 노드가 잠깐 NotReady였다가 돌아온 것**처럼 보입니다.

### D2. Cloud SQL 재시작과 연결 끊김 시간

04강의 실습 DB에서만 진행합니다. 새 연결마다 시각과 쿼리 결과를 기록합니다. 연결 제한 시간과 쿼리 실행 시간이 더해지므로 실패 횟수에 2초를 곱하는 대신 출력 시각을 비교하세요. 마지막 세 표본이 연속 성공인지, 원본에 주문 100건이 남았는지도 확인합니다. [재시작과 복구 판정](../../gcp-reliability/lessons/14-recovery.md)

<!-- lab: paid tier=cloud -->
```bash
export PGPASSWORD="$PGPASS_LAB" PGUSER=postgres PGDATABASE=postgres PGSSLMODE=require
probe_log=$(mktemp)
( export PGCONNECT_TIMEOUT=3; for i in $(seq 1 90); do printf '%s ' "$(date +%T)"; psql -h "$PGHOST" -tAc "select 'ok'" 2>&1 | head -1; sleep 2; done ) > "$probe_log" &
probe_pid=$!
sleep 6; gcloud sql instances restart "$SQL" --quiet; sleep 20
kill "$probe_pid" 2>/dev/null || true
wait "$probe_pid" 2>/dev/null || true
cat "$probe_log"
rm -f "$probe_log"
gcloud sql operations list --instance="$SQL" --limit=3 --format='table(operationType, status, startTime, endTime)'
```

### D3. 권한 회수 → 거부 → 감사 로그

03 LAB 3-4의 Workload Identity 바인딩을 지웁니다.

<!-- lab: paid tier=cloud -->
```bash
WI_MEMBER="principal://iam.googleapis.com/projects/$PROJECT_NUMBER/locations/global/workloadIdentityPools/$PROJECT.svc.id.goog/subject/ns/default/sa/net-reader"
kubectl get sa net-reader >/dev/null 2>&1 || kubectl create serviceaccount net-reader
gcloud projects remove-iam-policy-binding "$PROJECT" --role=roles/compute.viewer --member="$WI_MEMBER" --condition=None
sleep 60
kubectl run wi-d3 --rm -i --restart=Never --image=google/cloud-sdk:594.0.1-slim \
  --overrides='{"spec":{"serviceAccountName":"net-reader"}}' -- gcloud compute networks list --project="$PROJECT" 2>&1 | tail -2
gcloud logging read "logName=\"projects/$PROJECT/logs/cloudaudit.googleapis.com%2Factivity\" AND protoPayload.methodName=\"SetIamPolicy\"" \
  --freshness=15m --limit=3 --format='table(timestamp, protoPayload.authenticationInfo.principalEmail)'
gcloud projects add-iam-policy-binding "$PROJECT" --role=roles/compute.viewer --member="$WI_MEMBER" --condition=None   # 회복
```

### D4. 할당량 확인

`describe` 명령은 `--filter`를 받지 않으므로 표로 펼친 뒤 `grep`으로 고릅니다.

<!-- lab: paid tier=cloud -->
```bash
gcloud compute regions describe "$REGION" --flatten=quotas \
  --format='table(quotas.metric, quotas.limit, quotas.usage)' | grep -E '^(METRIC|CPUS|E2_CPUS|IN_USE_ADDRESSES|SSD_TOTAL_GB) '
gcloud compute project-info describe --flatten=quotas \
  --format='table(quotas.metric, quotas.limit, quotas.usage)' | grep -E '^(METRIC|CPUS_ALL_REGIONS|NETWORKS|FIREWALLS) '
```

D4는 조회만 합니다. 각 행의 limit에서 usage를 빼고, 추가 노드가 요구하는 리전별 CPU와 디스크 여유를 대조하세요. 예를 들어 두 노드를 유지하면서 한 대를 더 만들 때는 부팅 디스크 30GiB가 더 필요합니다. 할당량이 남아도 해당 존에 실제 재고가 부족할 수 있습니다. [16강](../../gcp-reliability/lessons/16-autoscaling.md)에서 노드를 늘리지 않고도 확장 시 DB 한도를 계산할 수 있습니다.

| 오류 문구 | 원인 | 대응 |
| --- | --- | --- |
| `Quota 'CPUS' exceeded` | 리전 vCPU 할당량 | 할당량 증설 요청, 다른 리전 |
| `ZONE_RESOURCE_POOL_EXHAUSTED` | 그 존에 재고 없음 | 다른 존·머신 종류 |
| `IP_SPACE_EXHAUSTED` | 서브넷·보조 대역 부족 | 대역 확장 |

### D5. "누가 내 노드를 지웠나"

<!-- lab: paid tier=cloud -->
```bash
gcloud logging read "logName=\"projects/$PROJECT/logs/cloudaudit.googleapis.com%2Factivity\" AND protoPayload.methodName=\"v1.compute.instances.delete\"" \
  --freshness=2h --limit=5 \
  --format='table(timestamp, protoPayload.resourceName.basename(), protoPayload.authenticationInfo.principalEmail)'
```

D1의 삭제 시각, 대상 VM과 실행 주체를 비교합니다. 03강의 축소가 조회 범위 안에 있다면 서비스 에이전트의 기록과 대조합니다. D4에서는 삭제 기록이 생기지 않습니다.

## 5. 회복 확인 체크리스트

| 항목 | 명령 | 기대값 |
| --- | --- | --- |
| 노드 | `kubectl get nodes` | Ready 2대 |
| 워크로드 | `kubectl get deploy web` | 4/4 |
| DB | `psql -h "$PGHOST" -tAc "select count(*) from orders"` | 100 |
| 권한 | D3 테스트 재실행 | 네트워크 목록 |

## 6. 코스 전체 정리 — 프로젝트 삭제

<!-- lab: paid tier=cloud -->
```bash
lab_resources                                    # 무엇이 지워질지 마지막 확인
gcloud projects delete "$PROJECT" --quiet        # 과금 즉시 중단, 30일 후 완전 삭제
gcloud projects describe "$PROJECT" --format='value(lifecycleState)'   # DELETE_REQUESTED
gcloud billing budgets list --billing-account="$BILLING_ACCOUNT" --format='value(name,displayName)'
# 예산은 결제 계정 소속이라 남음. 지우려면: gcloud billing budgets delete <name>
rm -f "$LAB_STATE" "$LAB_VARS"
```

30일 안에 `gcloud projects undelete "$PROJECT"`로 되살릴 수 있지만 안의 리소스(VM 디스크 등)는 복구되지 않을 수 있습니다.

## 7. 확인 문제

1. D1에서 노드 이름이 그대로였던 이유는? AWS의 D1과 무엇이 다른가요?
2. D5에서 사람의 삭제와 GKE 자동화의 삭제를 무엇으로 구분하나요?
