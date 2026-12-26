# Azure 02. 네트워크 — VNet·서브넷·NSG·NAT Gateway

[← Azure 01](01-iam.md) · [Azure 코스](../README.md) · [공통 강의 02](../../shared/lessons/02-network.md) · [다음: Azure 03 AKS →](03-aks.md)

AKS 노드가 외부에서 필요한 파일을 받으려면 사설 서브넷에도 인터넷으로 나갈 경로가 필요합니다. 가상 네트워크(VNet)를 만들고, **NSG**로 허용할 통신을 정한 뒤 **NAT Gateway**로 외부에 연결합니다. 이 서브넷은 03강에서 사용합니다.

## 1. Azure에서의 이름

| 공통 개념 | Azure | 특징 |
| --- | --- | --- |
| 가상 네트워크 | VNet | 리전 단위 |
| 서브넷 | Subnet | 리전 단위(존 구분 없음), 일부 서비스는 **위임(delegation)** 필요 |
| 방화벽 | NSG (Network Security Group) | 서브넷 또는 NIC에 연결, 우선순위 100~4096, 기본 규칙 포함 |
| 사설 출구 | NAT Gateway + Standard 공인 IP | 서브넷에 연결, 시간당 + GB당 |
| 기본 아웃바운드 | (옛 방식) 암묵적 공인 IP | 새 API 버전은 `defaultOutboundAccess=false`가 기본 |
| 관리형 서비스 사설 접근 | Private Endpoint / Service Endpoint | |
| 흐름 기록 | VNet flow logs (Network Watcher) → Storage | NSG flow logs는 신규 생성 중단 |

**그림 2-1. 물리 구조: eastus VNet 서브넷과 NAT Gateway**

```mermaid
flowchart TB
    subgraph VNET["VNet efl...-vnet 10.40.0.0/16 (eastus)"]
        AKS["snet-aks 10.40.0.0/20<br/>NSG: nsg-aks"]
        DB["snet-db 10.40.16.0/24<br/>(예비)"]
    end
    NAT["NAT Gateway + 공인 IP"]
    AKS --> NAT --> INET(("인터넷"))
    NW["Network Watcher (리전별 자동)"] -. "VNet flow log" .-> ST[("스토리지 계정")]
```

**그림 2-2. 논리 구조: VNet 객체 사이의 연결**

```mermaid
flowchart LR
    VNET["VNet 10.40.0.0/16"] -->|"나눔"| SN["서브넷 snet-aks · snet-db"]
    NSG["NSG nsg-aks"] -->|"서브넷에 연결"| SN
    NATG["NAT Gateway"] -->|"서브넷에 연결"| SN
    PIP["공인 IP"] -->|"NAT에 연결"| NATG
    NW["Network Watcher (리전)"] -->|"가짐"| FL["VNet flow log"]
    FL -->|"저장"| ST["스토리지 계정"]
    FL -->|"대상"| VNET
```

## 2. 실습 비용

| 리소스 | 요금(미국 동부) | 무료 혜택 | 공식 요금 |
| --- | --- | --- | --- |
| VNet·서브넷·NSG | 무료 | — | [VNet 요금](https://azure.microsoft.com/pricing/details/virtual-network/) |
| NAT Gateway | **약 $0.045/시간 + 처리 $0.045/GB** | 없음 | [NAT Gateway 요금](https://azure.microsoft.com/pricing/details/azure-nat-gateway/) |
| Standard 공인 IP (고정) | 약 $0.005/시간 | — | [공인 IP 요금](https://azure.microsoft.com/pricing/details/ip-addresses/) |
| VNet flow logs | 수집 GB당 과금 + 스토리지 (실습량 미미) | — | [Network Watcher 요금](https://azure.microsoft.com/pricing/details/network-watcher/) |

이 LAB을 1시간 하고 NAT를 지우면 약 $0.05입니다. NAT를 켜 둔 채 한 달이면 약 $36입니다. Azure 단가는 [Retail Prices API](../../shared/cost.md#azure)로 직접 확인할 수 있습니다(06 강의).

## 3. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　경로와 네트워크 보안 규칙 → 통신이 차단되는 위치

1. **Skydive에 요청** “이 실습에서 ‘경로와 네트워크 보안 규칙’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 2-1. VNet과 서브넷’입니다.
3. **결과 확인** **통신이 차단되는 위치**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** --default-outbound false 서브넷에 NAT를 붙이지 않고 AKS를 만들면 어떤 일이 생기나요?

실행기 계획 · 기본 제외 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/azure/labs/env.sh
VNET="$PREFIX-vnet"; lab_save VNET "$VNET"
```

### LAB 2-1. VNet과 서브넷

<!-- lab: paid tier=cloud -->
```bash
az network vnet create -g "$RG" -n "$VNET" --location "$LOCATION" \
  --address-prefixes 10.40.0.0/16 --tags $TAGS
az network vnet subnet create -g "$RG" --vnet-name "$VNET" -n snet-aks \
  --address-prefixes 10.40.0.0/20 --default-outbound false
az network vnet subnet create -g "$RG" --vnet-name "$VNET" -n snet-db \
  --address-prefixes 10.40.16.0/24 --default-outbound false
az network vnet subnet list -g "$RG" --vnet-name "$VNET" \
  --query '[].{name:name, prefix:addressPrefix, defaultOutbound:defaultOutboundAccess}' -o table
```

`--default-outbound false`는 **사설 서브넷**입니다. 이 서브넷의 VM은 NAT Gateway·공인 IP·방화벽 없이 인터넷으로 나가지 못합니다.

### LAB 2-2. NSG와 규칙

<!-- lab: paid tier=cloud -->
```bash
az network nsg create -g "$RG" -n nsg-aks --location "$LOCATION" --tags $TAGS
az network nsg rule create -g "$RG" --nsg-name nsg-aks -n allow-https-in --priority 200 \
  --direction Inbound --access Allow --protocol Tcp \
  --source-address-prefixes Internet --destination-port-ranges 443
az network nsg rule create -g "$RG" --nsg-name nsg-aks -n deny-ssh-in --priority 300 \
  --direction Inbound --access Deny --protocol Tcp \
  --source-address-prefixes '*' --destination-port-ranges 22
az network vnet subnet update -g "$RG" --vnet-name "$VNET" -n snet-aks --network-security-group nsg-aks

az network nsg rule list -g "$RG" --nsg-name nsg-aks --include-default \
  --query 'sort_by([], &priority)[].{p:priority, name:name, dir:direction, access:access, src:sourceAddressPrefix, port:destinationPortRange}' -o table
```

기본 규칙 `AllowVnetInBound`(65000), `AllowAzureLoadBalancerInBound`(65001), `DenyAllInBound`(65500)이 맨 아래에 있습니다. 숫자가 **작을수록 먼저** 평가됩니다.

### LAB 2-3. NAT Gateway (여기서부터 과금)

<!-- lab: paid tier=cloud -->
```bash
az network public-ip create -g "$RG" -n "$PREFIX-nat-pip" --location "$LOCATION" \
  --sku Standard --allocation-method Static --tags $TAGS
az network nat gateway create -g "$RG" -n "$PREFIX-nat" --location "$LOCATION" \
  --public-ip-addresses "$PREFIX-nat-pip" --idle-timeout 4 --tags $TAGS
az network vnet subnet update -g "$RG" --vnet-name "$VNET" -n snet-aks --nat-gateway "$PREFIX-nat"

NAT_IP=$(az network public-ip show -g "$RG" -n "$PREFIX-nat-pip" --query ipAddress -o tsv); lab_save NAT_IP "$NAT_IP"
az network vnet subnet show -g "$RG" --vnet-name "$VNET" -n snet-aks \
  --query '{nsg:networkSecurityGroup.id, nat:natGateway.id}' -o json
echo "AKS 노드가 밖으로 나갈 때 보이는 IP: $NAT_IP"
```

### LAB 2-4. VNet flow log (선택)

<!-- lab: paid tier=cloud -->
```bash
FLOW_SA="${PREFIX}flow"; lab_save FLOW_SA "$FLOW_SA"
az storage account create -n "$FLOW_SA" -g "$RG" --location "$LOCATION" --sku Standard_LRS --kind StorageV2 --tags $TAGS
az network watcher configure --locations "$LOCATION" --enabled true -g NetworkWatcherRG
az network watcher flow-log create --location "$LOCATION" -n "$PREFIX-vnet-flow" \
  --vnet "$(az network vnet show -g "$RG" -n "$VNET" --query id -o tsv)" \
  --storage-account "$(az storage account show -n "$FLOW_SA" -g "$RG" --query id -o tsv)" \
  --retention 1
az network watcher flow-log list --location "$LOCATION" -o table
```

03에서 노드가 생긴 뒤 10분쯤 지나면 스토리지 계정의 `insights-logs-flowlogflowevent` 컨테이너에 JSON이 쌓입니다.

## 4. 정리

03을 바로 이어서 하면 지우지 않습니다. 오늘 그만한다면 NAT와 공인 IP만 지웁니다(VNet·NSG는 무료).

<!-- lab: paid tier=cloud -->
```bash
az network vnet subnet update -g "$RG" --vnet-name "$VNET" -n snet-aks --remove natGateway
az network nat gateway delete -g "$RG" -n "$PREFIX-nat"
az network public-ip delete -g "$RG" -n "$PREFIX-nat-pip"
# flow log는 NetworkWatcherRG에 있어 RG 삭제로 안 지워짐:
az network watcher flow-log delete --location "$LOCATION" -n "$PREFIX-vnet-flow" 2>/dev/null || true
```

## 5. 제약·함정

| 함정 | 설명 |
| --- | --- |
| Network Watcher 위치 | flow log 리소스는 `NetworkWatcherRG`에 생김 → 실습 RG 삭제로 정리 안 됨 |
| NAT Gateway 존 | 존 하나에 고정 가능, 존 중복 아님 → 존 장애 대비는 존별 NAT |
| 서브넷 위임 | PostgreSQL 사설 접근·App Service 통합 등은 서브넷을 위임해야 하고, 위임된 서브넷엔 다른 리소스 불가 |
| 예약 IP | 서브넷마다 5개 |

## 6. 문제 해결

| 증상 | 확인 |
| --- | --- |
| 사설 서브넷 VM이 외부로 못 나감 | 서브넷의 `natGateway`, NSG 아웃바운드 규칙 |
| NSG 규칙이 안 먹음 | 우선순위, NIC NSG와 서브넷 NSG 둘 다 통과해야 함 |
| `InUseSubnetCannotBeDeleted` | 서브넷에 NIC(AKS 노드·Private Endpoint)가 남음 |

## 7. 확인 문제

1. `--default-outbound false` 서브넷에 NAT를 붙이지 않고 AKS를 만들면 어떤 일이 생기나요?
2. NSG 우선순위 300의 Deny와 200의 Allow가 같은 트래픽에 걸리면 결과는?
