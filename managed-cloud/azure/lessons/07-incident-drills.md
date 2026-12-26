# Azure 07. 장애 훈련 — 노드 VM 정지·DB 재시작·권한 회수·할당량·범인 찾기

[← Azure 06](06-cost.md) · [Azure 코스](../README.md) · [공통 강의 07](../../shared/lessons/07-incident-response.md)

03강의 AKS와 04강의 PostgreSQL을 실행한 상태에서 장애 훈련 D0~D5를 진행합니다. 각 증상이 구독 전체에 나타나는지 특정 자원에서만 나타나는지 먼저 확인합니다. 훈련 뒤에는 **실습 리소스 그룹**을 삭제하고 그룹 밖에 남은 Network Watcher 흐름 로그와 예산도 따로 정리합니다.

## 1. Azure에서 장애를 볼 곳

| 질문 | 도구 | 명령/위치 |
| --- | --- | --- |
| Azure 쪽 장애인가 | Azure status(공개) / **Service Health**(내 구독) | `azure.status.microsoft`, Resource Health API |
| 이 리소스 자체가 건강한가 | **Resource Health** | `Microsoft.ResourceHealth/availabilityStatuses` |
| 최근 누가 바꿨나 | Activity log | `az monitor activity-log list` |
| 한도 문제인가 | 사용량·할당량 | `az vm list-usage` |
| 노드 복구가 되나 | AKS 노드 자동 복구, VMSS 인스턴스 상태 | `kubectl get nodes`, `az vmss list-instances` |

**그림 7-1. 물리 구조: 장애 훈련 D0~D5가 건드리는 곳**

```mermaid
flowchart TB
    subgraph SUB["구독"]
        subgraph RG["efl...-rg (eastus)"]
            PG["PostgreSQL<br/>D2 재시작"]
            MI["관리 ID · 역할 할당<br/>D3 회수"]
        end
        subgraph MC["MC_ 리소스 그룹"]
            VMSS["VMSS 노드 2대<br/>D1 전원 끄기"]
        end
        ACTLOG[("Activity log<br/>D3 · D5")]
        QUOTA["사용량·할당량<br/>D4"]
    end
    SH["Service Health · Resource Health<br/>D0"]
    VMSS -->|"5432"| PG
    MI -.->|"거부 기록"| ACTLOG
    SH -.->|"영향 알림"| RG
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class PG,VMSS proc
    class ACTLOG store
    class MI,QUOTA,SH ctrl
```

**그림 7-2. 논리 구조: 질문 → 도구 → 증거**

```mermaid
flowchart LR
    Q1["Azure 쪽 장애인가"] -->|"확인"| SH["Service Health"]
    Q2["이 리소스가 건강한가"] -->|"확인"| RH["Resource Health"]
    Q3["누가 바꿨나"] -->|"확인"| AL["activity-log list"]
    Q4["한도 문제인가"] -->|"확인"| US["vm list-usage"]
    Q5["노드 복구 중인가"] -->|"확인"| VM["vmss list-instances"]
    AL -->|"결과"| REC["훈련 기록표"]
    VM -->|"결과"| REC
```

## 2. 실습 비용

03(약 $0.15/시간)과 04(무료 계정이면 0원)를 켜 둔 시간만큼입니다. 훈련 1시간이면 약 **$0.15**입니다.

## 3. 준비

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/azure/labs/env.sh
az aks start -g "$RG" -n "$CLUSTER" 2>/dev/null || true       # 03에서 멈춰 뒀다면
az aks get-credentials -g "$RG" -n "$CLUSTER" --overwrite-existing
kubectl get nodes; az postgres flexible-server show -g "$RG" -n "$PG" --query state -o tsv
kubectl create deployment web --image=nginx:1.29.8 --replicas=4 2>/dev/null || kubectl scale deploy/web --replicas=4
kubectl wait --for=condition=available deploy/web --timeout=180s
PG_ID=$(az postgres flexible-server show -g "$RG" -n "$PG" --query id -o tsv)
```

사건마다 [사건 기록 양식](../../../foundations/templates/incident-report.md)에 시각·증상·증거를 적습니다.

## 4. 훈련

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　장애 전후의 자원 상태 → 정상 서비스로 돌아왔음을 보여 주는 요청

1. **Skydive에 요청** “이 실습에서 ‘장애 전후의 자원 상태’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요.
3. **결과 확인** **정상 서비스로 돌아왔음을 보여 주는 요청**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** D3에서 오류 대신 빈 목록이 나온 것은 운영에서 어떤 위험이 있나요?

실행기 계획 · 기본 제외 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### D0. Service Health와 Resource Health

<!-- lab: paid tier=cloud -->
```bash
az rest --method get \
  --url "https://management.azure.com/subscriptions/$SUB_ID/providers/Microsoft.ResourceHealth/events?api-version=2024-02-01&\$filter=properties/status eq 'Active'" \
  --query 'value[].{title:properties.title, type:properties.eventType, status:properties.status}' -o table
az rest --method get \
  --url "https://management.azure.com${PG_ID}/providers/Microsoft.ResourceHealth/availabilityStatuses/current?api-version=2024-02-01" \
  --query '{state:properties.availabilityState, summary:properties.summary, reason:properties.reasonType}' -o json
```

`availabilityState`가 `Available`이면 플랫폼 쪽은 정상입니다. D2 재시작 직후 다시 실행하면 `Unavailable`/`Degraded`와 "사용자가 시작한 재시작" 같은 이유가 보입니다.

### D1. 노드 VM 전원 끄기 → NotReady → 회복

<!-- lab: paid tier=cloud -->
```bash
NODE_RG=$(az aks show -g "$RG" -n "$CLUSTER" --query nodeResourceGroup -o tsv)
VMSS=$(az vmss list -g "$NODE_RG" --query '[0].name' -o tsv)
IID=$(az vmss list-instances -g "$NODE_RG" -n "$VMSS" --query '[0].instanceId' -o tsv)
T0=$(date -u +%FT%TZ); echo "정지: $VMSS 인스턴스 $IID"
az vmss stop -g "$NODE_RG" -n "$VMSS" --instance-ids "$IID" --no-wait

kubectl get nodes -w & W=$!
sleep 420; kill $W
kubectl get pods -o wide                                   # Pod가 살아 있는 노드로 재배치
kubectl get events -A --field-selector involvedObject.kind=Node | tail -5   # NodeNotReady, (자동 복구 시) 재부팅 이벤트
az vmss get-instance-view -g "$NODE_RG" -n "$VMSS" --instance-id "$IID" --query 'statuses[].code' -o tsv
```

AKS **노드 자동 복구**는 몇 분 이상 NotReady인 노드를 재부팅 → 재이미지 순으로 고칩니다. 10~20분 안에 Ready로 돌아오지 않으면 직접 켭니다.

<!-- lab: paid tier=cloud -->
```bash
az vmss start -g "$NODE_RG" -n "$VMSS" --instance-ids "$IID"
kubectl get nodes
```

### D2. PostgreSQL 재시작과 연결 끊김 시간

<!-- lab: paid tier=cloud -->
```bash
export PGPASSWORD="$PGPASS_LAB" PGUSER=efladmin PGDATABASE=postgres PGSSLMODE=require
( for i in $(seq 1 90); do printf '%s ' "$(date +%T)"; psql -h "$PGHOST" -tAc "select 'ok'" 2>&1 | head -1; sleep 2; done ) > /tmp/d2.log &
sleep 6; az postgres flexible-server restart -g "$RG" -n "$PG"; sleep 20; kill %1 2>/dev/null
grep -v ' ok$' /tmp/d2.log | sed -n '1p;$p'
```

### D3. 권한 회수 → 거부 → Activity log

01에서 관리 ID에 준 RG Reader를 회수하고 03의 Workload ID 테스트를 다시 돌립니다.

<!-- lab: paid tier=cloud -->
```bash
RG_ID=$(az group show -n "$RG" --query id -o tsv)
az role assignment delete --assignee "$MI_PRINCIPAL" --role Reader --scope "$RG_ID"
sleep 60
kubectl delete pod wi-test --ignore-not-found
kubectl run wi-d3 --rm -i --restart=Never --image=mcr.microsoft.com/azure-cli:2.94.0 \
  --labels=azure.workload.identity/use=true \
  --overrides='{"spec":{"serviceAccountName":"net-reader"}}' -- \
  bash -c 'az login --service-principal -u "$AZURE_CLIENT_ID" -t "$AZURE_TENANT_ID" --federated-token "$(cat $AZURE_FEDERATED_TOKEN_FILE)" --allow-no-subscriptions -o none && az group list -o table'
sleep 120
az monitor activity-log list --resource-group "$RG" --offset 30m \
  --query "[?operationName.value=='Microsoft.Authorization/roleAssignments/delete'].{time:eventTimestamp, status:status.value, caller:caller}" -o table
az role assignment create --assignee-object-id "$MI_PRINCIPAL" --assignee-principal-type ServicePrincipal \
  --role Reader --scope "$RG_ID"                             # 회복
```

권한이 없으면 로그인은 되지만 구독·RG가 하나도 보이지 않습니다. **"오류 없이 빈 결과"도 권한 문제의 증상**입니다.

### D4. 할당량 초과

<!-- lab: paid tier=cloud -->
```bash
az vm list-usage --location "$LOCATION" \
  --query "[?name.value=='cores' || contains(name.value,'standardBSFamily')].{name:localName, used:currentValue, limit:limit}" -o table
az aks nodepool update -g "$RG" --cluster-name "$CLUSTER" -n nodepool1 --disable-cluster-autoscaler 2>/dev/null || true
az aks nodepool scale -g "$RG" --cluster-name "$CLUSTER" -n nodepool1 --node-count 6 2>&1 | tail -3
az aks nodepool scale -g "$RG" --cluster-name "$CLUSTER" -n nodepool1 --node-count 2
```

무료 계정(한도 4 vCPU)이면 B2s 6대(12 vCPU) 요청이 `QuotaExceeded`/`OperationNotAllowed ... exceeding approved Total Regional Cores quota`로 거부됩니다.

| 오류 문구 | 원인 | 대응 |
| --- | --- | --- |
| `exceeding approved ... Cores quota` | 리전·VM 계열 vCPU 할당량 | 할당량 증설 요청(무료 계정은 종량제 전환 필요), 작은 VM |
| `SkuNotAvailable` / `AllocationFailed` | 그 리전·존에 해당 SKU 재고·제공 없음 | 다른 크기·리전 |
| `SubnetIsFull` | 서브넷 IP 부족 | 서브넷 확장, Overlay |

### D5. "누가 내 노드를 껐나"

<!-- lab: paid tier=cloud -->
```bash
az monitor activity-log list --resource-group "$NODE_RG" --start-time "$T0" \
  --query "[?contains(operationName.value,'virtualMachineScaleSets')].{time:eventTimestamp, op:operationName.localizedValue, status:status.value, caller:caller}" -o table
```

D1에서 내가 실행한 정지(내 UPN)와 AKS 자동 복구·노드 풀 조정(AKS 관리 ID 또는 Microsoft 서비스 주체)이 `caller`로 구분됩니다.

## 5. 회복 확인 체크리스트

| 항목 | 명령 | 기대값 |
| --- | --- | --- |
| 노드 | `kubectl get nodes` | Ready 2대 |
| 워크로드 | `kubectl get deploy web` | 4/4 |
| DB | `psql -h "$PGHOST" -tAc "select count(*) from orders"` | 100 |
| 권한 | D3 테스트 재실행 | RG 목록에 efl...-rg |

## 6. 코스 전체 정리 — 리소스 그룹 삭제

<!-- lab: paid tier=cloud -->
```bash
lab_resources                                               # 마지막 확인
az network watcher flow-log delete --location "$LOCATION" -n "$PREFIX-vnet-flow" 2>/dev/null || true   # RG 밖(NetworkWatcherRG)
az group delete --name "$RG" --yes                          # AKS(MC_ 포함)·PG·VNet·NAT·LAW·관리 ID 모두, 10~20분
az group list --query "[?starts_with(name,'$PREFIX') || starts_with(name,'MC_$PREFIX')].name" -o tsv   # 비어 있으면 끝
az consumption budget list -o table                          # 예산은 구독 소속이라 남음
# az consumption budget delete --budget-name efl-monthly-10usd
rm -f "$LAB_STATE" "$LAB_VARS"
```

## 7. 확인 문제

1. D3에서 오류 대신 빈 목록이 나온 것은 운영에서 어떤 위험이 있나요?
2. RG를 지운 뒤에도 남는 리소스 두 가지와 그 이유는?
