# Azure 01. IAM — Entra ID와 Azure RBAC, 범위와 관리 ID

[← Azure 00](00-subscription-guardrails.md) · [Azure 코스](../README.md) · [공통 강의 01](../../shared/lessons/01-iam.md) · [다음: Azure 02 네트워크 →](02-network.md)

사용자 계정을 관리할 수 있어도 가상 머신을 만들 권한은 없을 수 있습니다. **Entra ID 역할**은 사용자와 앱을, **Azure RBAC**는 구독 안의 자원을 관리할 권한을 정합니다. 리소스 그룹에 Reader 역할을 부여한 프로그램으로 조회와 생성을 시도하고 03강 AKS에서 쓸 관리 ID를 만듭니다.

## 1. Azure에서의 이름

| 공통 개념 | Azure |
| --- | --- |
| 사람 신원 | Entra ID 사용자·그룹 |
| 프로그램 신원 | **Managed identity**(시스템 할당 / 사용자 할당, 비밀 없음) / Service principal(앱 등록, 비밀·인증서·페더레이션) |
| 권한 묶음 | Role definition: `Reader`, `Contributor`, `Owner`, 서비스별 역할, 커스텀 |
| 연결 | **Role assignment** = principal + role + **scope** |
| 범위 | Management group → Subscription → Resource group → Resource (아래로 상속) |
| 거부 | Deny assignment(관리형 앱·Blueprint), Azure Policy(`RequestDisallowedByPolicy`) |
| 감사 | Activity log (90일) |

**그림 1-1. 논리 구조: Entra ID 주체와 RBAC 역할 할당**

```mermaid
flowchart LR
    subgraph ENTRA["Entra ID (디렉터리)"]
        U["사용자"]
        SP["서비스 주체 efl...-reader"]
        MI["관리 ID efl...-mi"]
    end
    subgraph RBAC["Azure RBAC"]
        RA1["Reader @ /subscriptions/../resourceGroups/efl...-rg"]
    end
    SP --> RA1 --> RG["리소스 그룹 efl...-rg"]
    RG --> OK["Microsoft.Network/virtualNetworks/read 허용"]
    RG --> NO["…/virtualNetworks/write 거부 (AuthorizationFailed)"]
```

**그림 1-2. 물리 구조: 토큰 발급과 권한 평가 위치**

```mermaid
flowchart TB
    subgraph PC["작업 PC"]
        AZ["az login --service-principal"]
        SECRET[("SP 비밀 · 인증서<br/>환경 변수")]
    end
    subgraph AZURE["Azure"]
        ENTRA["Entra ID 토큰 엔드포인트"]
        ARM["Resource Manager<br/>RBAC 평가"]
        RA[("역할 할당<br/>범위: RG")]
        ACT[("Activity log<br/>AuthorizationFailed")]
    end
    AZ -->|"읽기"| SECRET
    AZ -->|"토큰 요청"| ENTRA
    AZ -->|"토큰으로 호출"| ARM
    ARM -->|"할당 조회"| RA
    ARM -.->|"기록"| ACT
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class AZ,ENTRA,ARM proc
    class SECRET,RA,ACT store
```

## 2. 실습 비용

| 리소스 | 요금 | 공식 |
| --- | --- | --- |
| Entra ID Free, 역할 할당, 관리 ID | 무료 | [Azure RBAC](https://learn.microsoft.com/azure/role-based-access-control/overview) |
| Activity log 조회 | 무료 (90일) | [Activity log](https://learn.microsoft.com/azure/azure-monitor/platform/activity-log) |

## 3. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　역할을 할당한 범위 → 허용된 작업과 상속된 권한

1. **Skydive에 요청** “이 실습에서 ‘역할을 할당한 범위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 1-1. 역할 정의와 내 할당 보기’입니다.
3. **결과 확인** **허용된 작업과 상속된 권한**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 구독 Contributor인 사람이 동료에게 RG Reader를 줄 수 있나요? 왜 그런가요?

실행기 계획 · 기본 제외 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/azure/labs/env.sh
RG_ID=$(az group show -n "$RG" --query id -o tsv)
```

### LAB 1-1. 역할 정의와 내 할당 보기

<!-- lab: paid tier=cloud -->
```bash
az role definition list --name Reader --query '[0].permissions[0].{actions:actions, notActions:notActions}'
az role definition list --name Contributor --query '[0].permissions[0].notActions'   # 권한 관리·할당은 제외
ME_ID=$(az ad signed-in-user show --query id -o tsv)
az role assignment list --assignee "$ME_ID" --all --query '[].{role:roleDefinitionName, scope:scope}' -o table
```

`Contributor`는 리소스를 다 만들 수 있지만 `Microsoft.Authorization/*/Write`가 빠져 있어 **다른 사람에게 권한을 줄 수는 없습니다.** 권한을 주려면 `Owner`나 `User Access Administrator`가 필요합니다.

### LAB 1-2. RG 범위 Reader 서비스 주체로 로그인

<!-- lab: paid tier=cloud -->
```bash
SP_JSON=$(az ad sp create-for-rbac --name "$PREFIX-reader" --role Reader --scopes "$RG_ID" -o json)
SP_APPID=$(echo "$SP_JSON" | jq -r .appId); lab_save SP_APPID "$SP_APPID"
SP_TENANT=$(echo "$SP_JSON" | jq -r .tenant)
SP_SECRET=$(echo "$SP_JSON" | jq -r .password)
sleep 30

as_sp() {   # as_sp <az 명령...> : 별도 설정 폴더에서 서비스 주체로 실행 (내 로그인은 그대로)
  AZURE_CONFIG_DIR=/tmp/efl-az-sp az "$@"
}
as_sp login --service-principal -u "$SP_APPID" -p "$SP_SECRET" --tenant "$SP_TENANT" --allow-no-subscriptions -o none
as_sp group list -o table                                    # efl...-rg 하나만 보임 (범위 밖은 안 보임)
as_sp network vnet list -g "$RG" -o table                    # 성공 (빈 목록)
as_sp network vnet create -g "$RG" -n denied-vnet --address-prefixes 10.99.0.0/16 2>&1 | tail -2   # 거부
```

예상 오류: `(AuthorizationFailed) The client '...' with object id '...' does not have authorization to perform action 'Microsoft.Network/virtualNetworks/write' over scope '/subscriptions/.../resourceGroups/efl...-rg/providers/Microsoft.Network/virtualNetworks/denied-vnet'`. **어떤 action이 어느 scope에서** 빠졌는지가 그대로 나옵니다.

테넌트 설정으로 일반 사용자의 앱 등록이 막혀 있으면 `create-for-rbac`가 실패합니다. 그때는 1-3의 관리 ID만 진행합니다.

### LAB 1-3. 관리 ID 만들고 범위 지정해 권한 주기

<!-- lab: paid tier=cloud -->
```bash
az identity create --name "$PREFIX-mi" --resource-group "$RG" --location "$LOCATION" --tags $TAGS
MI_PRINCIPAL=$(az identity show -n "$PREFIX-mi" -g "$RG" --query principalId -o tsv)
MI_CLIENT=$(az identity show -n "$PREFIX-mi" -g "$RG" --query clientId -o tsv)
lab_save MI_CLIENT "$MI_CLIENT"; lab_save MI_PRINCIPAL "$MI_PRINCIPAL"

az role assignment create --assignee-object-id "$MI_PRINCIPAL" --assignee-principal-type ServicePrincipal \
  --role Reader --scope "$RG_ID"
az role assignment list --scope "$RG_ID" --query '[].{who:principalName, type:principalType, role:roleDefinitionName}' -o table
```

관리 ID는 **Azure 리소스(VM·AKS 파드·Functions) 안에서만** 토큰을 받을 수 있어, 내 PC에서 직접 그 ID가 될 수는 없습니다. 03 AKS에서 Workload ID로 파드에 연결합니다. `--assignee-principal-type`을 주면 Entra ID 복제 지연으로 인한 할당 실패를 피합니다.

### LAB 1-4. Activity log에서 권한 변경 찾기

<!-- lab: paid tier=cloud -->
```bash
sleep 120
az monitor activity-log list --resource-group "$RG" --offset 1h \
  --query "[?contains(operationName.value,'Microsoft.Authorization/roleAssignments')].{time:eventTimestamp, op:operationName.localizedValue, status:status.value, caller:caller}" -o table
az monitor activity-log list --resource-group "$RG" --offset 1h --status Failed \
  --query "[].{time:eventTimestamp, op:operationName.value, caller:caller}" -o table
```

역할 할당 생성은 항상 남습니다. 거부된 쓰기 시도도 `Failed` 상태로 보일 수 있지만, 요청이 리소스 공급자에 도달하기 전에 거부되면 남지 않을 수 있습니다.

## 4. 정리

<!-- lab: paid tier=cloud -->
```bash
az ad sp delete --id "$SP_APPID"                      # 앱 등록·서비스 주체·역할 할당 함께 정리
az ad app delete --id "$SP_APPID" 2>/dev/null || true
rm -rf /tmp/efl-az-sp; unset SP_SECRET
# 관리 ID는 03에서 사용. 코스 끝에 RG와 함께 삭제됨
```

## 5. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 두 권한 체계 | Entra 전역 관리자도 기본으로는 구독 리소스 권한이 없음 (`Elevate access`로 별도 부여) |
| 비밀 만료 | `create-for-rbac` 비밀은 기본 1년. 운영은 관리 ID나 페더레이션(OIDC) |
| 상속 | 구독 범위 할당은 모든 RG로 내려감. 실습은 RG 범위 |
| 반영 지연 | 할당 후 수 분까지 토큰 캐시 때문에 거부될 수 있음 |

## 6. 문제 해결

| 증상 | 조치 |
| --- | --- |
| `Insufficient privileges to complete the operation` (Graph) | 앱 등록 권한 없음 → 관리 ID로 대체 또는 테넌트 관리자 |
| `AuthorizationFailed` | `az role assignment list --assignee <id> --all` 로 범위 확인 |
| `RequestDisallowedByPolicy` | `az policy assignment list --scope <rg-id>` |
| 할당 생성 `PrincipalNotFound` | 방금 만든 ID → `--assignee-principal-type` 지정 또는 잠시 후 재시도 |

## 7. 확인 문제

1. 구독 `Contributor`인 사람이 동료에게 RG `Reader`를 줄 수 있나요? 왜 그런가요?
2. 관리 ID와 서비스 주체 비밀의 차이를 "누가 비밀을 관리하나"로 설명하세요.
