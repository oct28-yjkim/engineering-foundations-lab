# Azure 00. 구독 확인·리소스 공급자·리소스 그룹·예산 알림

[Azure 코스](../README.md) · [공통 강의 00](../../shared/lessons/00-overview.md) · [다음: Azure 01 IAM →](01-iam.md)

**한 줄 요약:** 어느 **테넌트·구독**에서 명령을 치는지 확인하고, 실습에 쓸 **리소스 공급자를 등록**하고, 실습 전용 **리소스 그룹**과 **월 $10 예산 알림**을 만듭니다. 코스 끝에는 리소스 그룹 하나를 지우는 것으로 정리합니다.

## 1. Azure에서의 이름

| 공통 개념 | Azure |
| --- | --- |
| 신원 디렉터리 | Microsoft Entra ID **tenant** |
| 결제·한도 경계 | **Subscription** |
| 조직 계층 | Management group |
| 수명 주기 묶음 | **Resource group** (RG를 지우면 안의 리소스 전부 삭제) |
| 기능 켜기 | **Resource provider 등록** (`Microsoft.ContainerService` 등) — 미등록이면 생성 실패 |
| 예산 | Cost Management budgets |
| 이름표 | Tag (RG의 태그는 안의 리소스에 자동 상속되지 않음) |

**그림 0-1. 논리 구조: 테넌트·구독·리소스 그룹**

```mermaid
flowchart TB
    T["Entra ID tenant"] --> MG["Management group (선택)"] --> S["Subscription"]
    S --> BUD["Budget $10/월"]
    S --> RG["Resource group efl...-rg<br/>(tags: labid=...)"]
    RG --> R1["VNet · AKS · PostgreSQL · Log Analytics ..."]
    S --> MC["MC_efl...-rg_..._eastus<br/>(AKS가 만드는 노드 리소스 그룹)"]
```

**그림 0-2. 물리 구조: az가 닿는 엔드포인트**

```mermaid
flowchart TB
    subgraph PC["작업 PC"]
        AZ["az CLI"]
        PROF[("~/.azure<br/>로그인 토큰 · 기본 구독")]
    end
    subgraph AZURE["Azure"]
        ENTRA["Entra ID<br/>login.microsoftonline.com"]
        ARM["Azure Resource Manager<br/>management.azure.com (전역)"]
        subgraph REG["리전 eastus"]
            RG["리소스 그룹 efl...-rg 안 리소스"]
        end
    end
    AZ -->|"읽기"| PROF
    AZ -->|"az login 토큰"| ENTRA
    AZ -->|"모든 관리 요청"| ARM
    ARM -->|"리소스 공급자에 전달"| RG
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class AZ,RG proc
    class PROF store
    class ENTRA,ARM ctrl
```

## 2. 실습 비용

| 리소스 | 요금 | 무료 혜택 | 공식 |
| --- | --- | --- | --- |
| 리소스 그룹·공급자 등록·예산 | 무료 | — | [Cost Management 예산](https://learn.microsoft.com/azure/cost-management-billing/costs/tutorial-acm-create-budgets) |
| 스토리지 계정(빈 계정, 몇 분) | 사실상 0원 | 12개월 무료 서비스 | [Blob 요금](https://azure.microsoft.com/pricing/details/storage/blobs/) |
| 무료 계정 | **$200 크레딧 30일** + 12개월 무료 서비스(PostgreSQL B1ms 750시간 등) + 상시 무료 | — | [Azure 무료 서비스](https://azure.microsoft.com/pricing/free-services/) |

## 3. 준비

[Azure 환경 준비](../environment.md)에서 `az` 설치와 `az login`을 마칩니다.

<!-- lab: skip reason="러너는 저장소 루트에서 env.sh를 미리 불러옴" -->
```bash
cd ~/engineering-foundations-lab
source managed-cloud/azure/labs/env.sh
```

## 4. LAB

### LAB 0-1. 나는 누구이고 어느 구독인가

<!-- lab: paid tier=cloud -->
```bash
az account show --query '{tenant:tenantId, subscription:name, id:id, user:user.name}' -o table
az account list --query '[].{name:name, id:id, default:isDefault, state:state}' -o table
az ad signed-in-user show --query '{upn:userPrincipalName, id:id}' -o table
az account management-group list -o table 2>/dev/null || echo "(관리 그룹 조회 권한 없음)"
```

구독이 여러 개면 `az account set --subscription <id>`로 실습 구독을 고르고 `source`를 다시 합니다.

### LAB 0-2. 리소스 공급자 등록

<!-- lab: paid tier=cloud -->
```bash
for p in Microsoft.Network Microsoft.Compute Microsoft.ContainerService Microsoft.DBforPostgreSQL \
         Microsoft.OperationalInsights Microsoft.Insights Microsoft.ManagedIdentity \
         Microsoft.Storage Microsoft.CostManagement Microsoft.Consumption Microsoft.ResourceHealth; do
  az provider register --namespace "$p"
done
az provider list --query "[?starts_with(namespace,'Microsoft.')&&registrationState=='Registered'].namespace" -o tsv | sort | head -40
```

등록은 몇 분 걸립니다. 등록 전에 리소스를 만들면 `MissingSubscriptionRegistration` 오류가 납니다.

### LAB 0-3. 실습 리소스 그룹

<!-- lab: paid tier=cloud -->
```bash
az group create --name "$RG" --location "$LOCATION" --tags $TAGS
az group show --name "$RG" --query '{name:name, location:location, tags:tags}'
```

### LAB 0-4. 월 $10 예산 알림 (실제 50%, 예측 100%)

`az consumption budget create`는 알림 설정을 지원하지 않아 Cost Management REST API를 `az rest`로 호출합니다.

<!-- lab: paid tier=cloud -->
```bash
EMAIL="${LAB_EMAIL:-you@example.com}"   # 본인 이메일: export LAB_EMAIL=... 또는 직접 바꿈
START=$(date -u +%Y-%m-01)
cat > /tmp/budget.json <<EOF
{"properties":{
  "category":"Cost","amount":10,"timeGrain":"Monthly",
  "timePeriod":{"startDate":"${START}T00:00:00Z","endDate":"2030-12-31T00:00:00Z"},
  "notifications":{
    "actual50":{"enabled":true,"operator":"GreaterThan","threshold":50,"thresholdType":"Actual","contactEmails":["$EMAIL"]},
    "forecast100":{"enabled":true,"operator":"GreaterThan","threshold":100,"thresholdType":"Forecasted","contactEmails":["$EMAIL"]}
  }}}
EOF
az rest --method put \
  --url "https://management.azure.com/subscriptions/$SUB_ID/providers/Microsoft.Consumption/budgets/efl-monthly-10usd?api-version=2023-11-01" \
  --body @/tmp/budget.json
az consumption budget list --query '[].{name:name, amount:amount, current:currentSpend.amount}' -o table
```

무료 계정·종량제 구독에서 동작합니다. 일부 구독 유형(예: 학생·스폰서십)은 Cost Management 예산을 지원하지 않습니다.

### LAB 0-5. 태그 붙은 첫 리소스

<!-- lab: paid tier=cloud -->
```bash
SA_NAME="${PREFIX}first"                                  # 스토리지 계정: 소문자·숫자 3~24자, 전 세계 유일
az storage account create --name "$SA_NAME" --resource-group "$RG" --location "$LOCATION" \
  --sku Standard_LRS --kind StorageV2 --min-tls-version TLS1_2 --tags $TAGS
lab_resources
```

## 5. 정리

<!-- lab: paid tier=cloud -->
```bash
az storage account delete --name "$SA_NAME" --resource-group "$RG" --yes
# RG와 예산은 코스 끝까지 유지. 코스 끝(07)에서:
# az group delete --name "$RG" --yes
```

## 6. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 태그 상속 없음 | RG 태그는 안의 리소스에 자동으로 안 붙음 → 리소스마다 `--tags`, 또는 Azure Policy "Inherit a tag" |
| 이름 규칙 | 리소스 종류마다 길이·문자 제한이 다름 (스토리지 계정은 하이픈 불가) |
| 무료 계정 한도 | 무료 계정은 리전별 vCPU가 작음(보통 4) → AKS 노드 수에 영향 |
| 지역 제한 | 무료 구독은 일부 리전에서 특정 SKU 생성이 막힐 수 있음 → `LOCATION`을 바꿔 재시도 |

## 7. 문제 해결

| 증상 | 조치 |
| --- | --- |
| `MissingSubscriptionRegistration` | LAB 0-2의 공급자 등록, `az provider show -n <ns> --query registrationState` |
| `SubscriptionNotFound` / 다른 구독에 생성 | `az account set`, `source` 다시 |
| 예산 생성 `RBACAccessDenied` | 구독 `Cost Management Contributor` 이상 |

## 8. 확인 문제

1. Azure에서 실습 리소스를 한 번에 정리하는 단위는 무엇이고, AKS를 쓸 때 그 단위 밖에 생기는 리소스는?
2. 리소스 공급자를 등록하지 않으면 어떤 오류가 나나요?
