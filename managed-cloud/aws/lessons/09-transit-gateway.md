# AWS 09. Transit Gateway — 허브로 VPC 3개 연결하고 구역 나누기

[← AWS 08](08-multi-account-iam.md) · [AWS 코스](../README.md) · [대응표: 네트워크](../../shared/service-map/01-network.md#transit-gateway) · [다음: AWS 10 NLB→ALB →](10-nlb-alb.md)

두 팀이 공용 서비스에는 접속하되 서로의 사설망에는 접근할 수 없어야 합니다. 공유 VPC 1개와 팀별 VPC 2개를 Transit Gateway에 연결하고 라우팅 표를 둘로 나눕니다. 접근이 허용된 경로와 차단된 경로를 모두 확인합니다. 이 네트워크는 10~12강에서 다시 씁니다.

## 1. 쉬운 말 표

| 용어 | 쉬운 말 |
| --- | --- |
| Transit Gateway(TGW) | 같은 리전에서 여러 VPC나 VPN을 연결해 네트워크 사이의 트래픽을 전달하는 라우터입니다. |
| attachment | VPC나 VPN 하나와 Transit Gateway를 잇는 연결입니다. |
| TGW 라우팅 표 | 목적지 주소에 따라 트래픽을 어느 연결로 보낼지 정합니다. 들어오는 연결마다 참조할 표를 지정합니다. |
| 전파(propagation) | attachment가 자기 CIDR을 어떤 표에 자동으로 적어 넣는 것 |
| 블랙홀 | 표에 길이 없거나 막힌 경로. 패킷이 버려짐 |
| Managed Prefix List | CIDR 묶음에 이름을 붙인 것. 여러 SG·라우팅 표가 같은 목록을 참조 |
| Reachability Analyzer | 패킷을 보내지 않고 설정만 보고 길이 있는지 계산 |

## 2. 구조

**그림 9-1. 물리 구조: VPC 3개와 Transit Gateway 연결**

```mermaid
flowchart TB
    subgraph SH["shared VPC 10.30.0.0/16"]
        ESH["ENI (테스트 목적지)"]
    end
    subgraph A["spoke-a VPC 10.31.0.0/16"]
        EA["ENI (테스트 출발지)"]
    end
    subgraph B["spoke-b VPC 10.32.0.0/16"]
        EB["ENI"]
    end
    subgraph TGW["Transit Gateway"]
        RTS["rt-spokes<br/>연결: spoke-a, spoke-b<br/>전파: shared → 10.30/16만"]
        RTH["rt-shared<br/>연결: shared<br/>전파: spoke-a, spoke-b"]
    end
    A -- "10.30/16, 10.32/16 → TGW" --> RTS
    B -- "10.30/16, 10.31/16 → TGW" --> RTS
    SH -- "PL spokes → TGW" --> RTH
    RTS -- "10.30/16" --> SH
    RTH -- "10.31/16" --> A
    RTH -- "10.32/16" --> B
```

**그림 9-2. 논리 구조: 연결·연결 지정·전파의 관계**

```mermaid
flowchart LR
    VPCX["VPC"] -->|"1:1"| ATT["TGW 연결 (attachment)<br/>AZ별 서브넷 ENI"]
    ATT -->|"연결 지정 (association): 1개만"| RT["TGW 라우팅 표"]
    ATT -->|"전파 (propagation): 여러 표 가능"| RT2["다른 TGW 라우팅 표"]
    RT -->|"목적지 CIDR → 연결"| ROUTE["경로"]
    VRT["VPC 라우팅 표"] -->|"목적지 → tgw-id"| ATT
    PLIST["prefix list<br/>PL spokes"] -->|"참조"| VRT
```

스포크 VPC 라우팅 표에는 다른 스포크로 가는 경로도 TGW로 적어 두지만, **rt-spokes 표에 10.32/16이 없으므로** TGW에서 버려집니다. 구역 분리를 VPC가 아니라 TGW 한곳에서 하기 때문에, 나중에 스포크끼리 열어야 하면 TGW 전파 하나만 추가하면 됩니다.

## 3. 동작 흐름: spoke-a → shared 패킷 하나

**그림 9-3. 동작 흐름: spoke-a → shared 패킷 하나**

```mermaid
sequenceDiagram
    autonumber
    participant EA as spoke-a ENI 10.31.0.x
    participant RA as spoke-a VPC 라우팅 표
    participant T as TGW (rt-spokes)
    participant RH as shared 서브넷의 TGW ENI
    participant ESH as shared ENI 10.30.0.y
    EA->>EA: 출발 SG 아웃바운드 허용?
    EA->>RA: 목적지 10.30.0.y
    RA->>T: 10.30.0.0/16 → tgw-xxx
    T->>T: spoke-a attachment가 연결된 표 = rt-spokes<br/>10.30.0.0/16 → shared attachment (전파)
    T->>RH: shared VPC의 TGW 서브넷으로 전달
    RH->>ESH: 목적지 SG 인바운드: PL internal에 10.31/16 있음 → 허용
    ESH-->>EA: 응답은 rt-shared 표(10.31/16 → spoke-a)로 돌아감
```

## 4. 실습 비용

| 리소스 | 요금(us-east-1) | 공식 요금 |
| --- | --- | --- |
| TGW attachment 3개 | **attachment당 $0.05/시간** → $0.15/시간 | [TGW 요금](https://aws.amazon.com/transit-gateway/pricing/) |
| TGW 처리 데이터 | $0.02/GB (실습량은 0에 가까움) | 같은 페이지 |
| Reachability Analyzer | **분석 1회 $0.10** (이 LAB 2회) | [VPC 요금](https://aws.amazon.com/vpc/pricing/) |
| VPC·서브넷·ENI·SG·Prefix List | 무료 | — |

이 LAB만 1시간 하면 약 **$0.35**입니다. 10~12를 이어서 하면 TGW를 지우지 마세요. **하루 켜 두면 $3.6**이므로 끝나면 바로 정리합니다. NAT·IGW는 만들지 않습니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　연결별 경로 전파와 연결 대상 → 왕복 경로가 성립하는 네트워크

1. **Skydive에 요청** “이 실습에서 ‘연결별 경로 전파와 연결 대상’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 9-1. VPC 3개 (각 2 AZ 서브넷)’입니다.
3. **결과 확인** **왕복 경로가 성립하는 네트워크**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** spoke-a와 spoke-b를 서로 통신하게 하려면 TGW에서 최소 무엇을 바꾸나요? VPC 라우팅 표는 바꿔야 하나요?

실행기 계획 · 기본 제외 12 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
source managed-cloud/aws/labs/net.sh
AZ_A=$(aws ec2 describe-availability-zones --query 'AvailabilityZones[0].ZoneName' --output text)
AZ_B=$(aws ec2 describe-availability-zones --query 'AvailabilityZones[1].ZoneName' --output text)
```

### LAB 9-1. VPC 3개 (각 2 AZ 서브넷)

<!-- lab: paid tier=cloud -->
```bash
mk_vpc() {  # mk_vpc 이름 두번째옥텟 → VPC_<이름>, SUB_<이름>_A/B, RT_<이름>(기본 라우팅 표) 저장
  local n="$1" o="$2" v
  v=$(aws ec2 create-vpc --cidr-block "10.$o.0.0/16" --tag-specifications "$(tagspec vpc "$PREFIX-$n")" \
      --query Vpc.VpcId --output text)
  aws ec2 modify-vpc-attribute --vpc-id "$v" --enable-dns-hostnames
  lab_save "VPC_${n^^}" "$v"
  lab_save "SUB_${n^^}_A" "$(aws ec2 create-subnet --vpc-id "$v" --cidr-block "10.$o.0.0/24" --availability-zone "$AZ_A" \
      --tag-specifications "$(tagspec subnet "$PREFIX-$n-a")" --query Subnet.SubnetId --output text)"
  lab_save "SUB_${n^^}_B" "$(aws ec2 create-subnet --vpc-id "$v" --cidr-block "10.$o.1.0/24" --availability-zone "$AZ_B" \
      --tag-specifications "$(tagspec subnet "$PREFIX-$n-b")" --query Subnet.SubnetId --output text)"
  lab_save "RT_${n^^}" "$(aws ec2 describe-route-tables --filters "Name=vpc-id,Values=$v" "Name=association.main,Values=true" \
      --query 'RouteTables[0].RouteTableId' --output text)"
}
mk_vpc shared 30
mk_vpc a 31
mk_vpc b 32
echo "shared=$VPC_SHARED a=$VPC_A b=$VPC_B"
```

### LAB 9-2. 사설 대역 목록 두 개

<!-- lab: paid tier=cloud -->
```bash
PL_INTERNAL=$(aws ec2 create-managed-prefix-list --prefix-list-name "$PREFIX-internal" --address-family IPv4 --max-entries 10 \
  --entries Cidr=10.30.0.0/16,Description=shared Cidr=10.31.0.0/16,Description=spoke-a Cidr=10.32.0.0/16,Description=spoke-b \
  --tag-specifications "$(tagspec prefix-list "$PREFIX-internal")" --query PrefixList.PrefixListId --output text)
PL_SPOKES=$(aws ec2 create-managed-prefix-list --prefix-list-name "$PREFIX-spokes" --address-family IPv4 --max-entries 10 \
  --entries Cidr=10.31.0.0/16,Description=spoke-a Cidr=10.32.0.0/16,Description=spoke-b \
  --tag-specifications "$(tagspec prefix-list "$PREFIX-spokes")" --query PrefixList.PrefixListId --output text)
lab_save PL_INTERNAL "$PL_INTERNAL"; lab_save PL_SPOKES "$PL_SPOKES"
aws ec2 get-managed-prefix-list-entries --prefix-list-id "$PL_INTERNAL" --output table
```

`PL_INTERNAL`은 SG 출처로, `PL_SPOKES`는 shared VPC 라우팅 목적지로 씁니다. 라우팅에서 자기 VPC CIDR이 든 목록을 목적지로 쓰면 로컬 경로와 겹치므로 목록을 나눴습니다. `--max-entries 10`은 이 목록을 참조하는 SG·라우팅 표의 **규칙 한도를 10개씩** 차지합니다.

### LAB 9-3. Transit Gateway와 attachment

<!-- lab: paid tier=cloud -->
```bash
TGW_ID=$(aws ec2 create-transit-gateway --description "efl lab hub" \
  --options DefaultRouteTableAssociation=disable,DefaultRouteTablePropagation=disable,AutoAcceptSharedAttachments=disable,DnsSupport=enable \
  --tag-specifications "$(tagspec transit-gateway "$PREFIX-tgw")" --query TransitGateway.TransitGatewayId --output text)
lab_save TGW_ID "$TGW_ID"
wait_for "TGW" available tgw_state "$TGW_ID"          # 3~5분

mk_att() {  # mk_att 이름 → ATT_<이름>
  local n="${1^^}" vpc sa sb id
  vpc="VPC_$n"; sa="SUB_${n}_A"; sb="SUB_${n}_B"
  id=$(aws ec2 create-transit-gateway-vpc-attachment --transit-gateway-id "$TGW_ID" --vpc-id "${!vpc}" \
       --subnet-ids "${!sa}" "${!sb}" --tag-specifications "$(tagspec transit-gateway-attachment "$PREFIX-att-$1")" \
       --query TransitGatewayVpcAttachment.TransitGatewayAttachmentId --output text)
  lab_save "ATT_$n" "$id"
}
mk_att shared; mk_att a; mk_att b
for a in "$ATT_SHARED" "$ATT_A" "$ATT_B"; do wait_for "$a" available tgw_att_state "$a"; done
```

기본 연결·전파를 껐기 때문에 attachment는 붙었지만 **아직 어떤 표도 보지 않습니다**(모든 트래픽 버려짐).

### LAB 9-4. TGW 라우팅 표 두 개로 구역 나누기

<!-- lab: paid tier=cloud -->
```bash
RT_SPOKES=$(aws ec2 create-transit-gateway-route-table --transit-gateway-id "$TGW_ID" \
  --tag-specifications "$(tagspec transit-gateway-route-table "$PREFIX-rt-spokes")" \
  --query TransitGatewayRouteTable.TransitGatewayRouteTableId --output text)
RT_HUB=$(aws ec2 create-transit-gateway-route-table --transit-gateway-id "$TGW_ID" \
  --tag-specifications "$(tagspec transit-gateway-route-table "$PREFIX-rt-shared")" \
  --query TransitGatewayRouteTable.TransitGatewayRouteTableId --output text)
lab_save RT_SPOKES "$RT_SPOKES"; lab_save RT_HUB "$RT_HUB"
sleep 30   # 표가 available이 될 때까지

# 연결: 각 attachment가 어느 표를 보나
aws ec2 associate-transit-gateway-route-table --transit-gateway-route-table-id "$RT_SPOKES" --transit-gateway-attachment-id "$ATT_A"
aws ec2 associate-transit-gateway-route-table --transit-gateway-route-table-id "$RT_SPOKES" --transit-gateway-attachment-id "$ATT_B"
aws ec2 associate-transit-gateway-route-table --transit-gateway-route-table-id "$RT_HUB"    --transit-gateway-attachment-id "$ATT_SHARED"
# 전파: 각 표에 누구의 CIDR이 적히나
aws ec2 enable-transit-gateway-route-table-propagation --transit-gateway-route-table-id "$RT_SPOKES" --transit-gateway-attachment-id "$ATT_SHARED"
aws ec2 enable-transit-gateway-route-table-propagation --transit-gateway-route-table-id "$RT_HUB"    --transit-gateway-attachment-id "$ATT_A"
aws ec2 enable-transit-gateway-route-table-propagation --transit-gateway-route-table-id "$RT_HUB"    --transit-gateway-attachment-id "$ATT_B"
sleep 20

for t in "$RT_SPOKES" "$RT_HUB"; do
  echo "== $t"
  aws ec2 search-transit-gateway-routes --transit-gateway-route-table-id "$t" \
    --filters Name=state,Values=active,blackhole --query 'Routes[].[DestinationCidrBlock,Type,State]' --output text
done
```

rt-spokes에는 `10.30.0.0/16 propagated active` 하나만, rt-shared에는 10.31·10.32 두 개가 보여야 합니다.

**사내망 VPN 자리:** 운영에서는 Site-to-Site VPN attachment를 하나 더 만들어 rt-shared와 rt-spokes 양쪽에 전파하면 모든 VPC가 사내망을 봅니다. VPN은 상대 장비가 필요해 이 LAB에서는 만들지 않습니다.

### LAB 9-5. VPC 라우팅 표

<!-- lab: paid tier=cloud -->
```bash
# 스포크: 공유 VPC와 다른 스포크 대역 모두 TGW로 (다른 스포크는 TGW에서 버려짐)
aws ec2 create-route --route-table-id "$RT_A" --destination-cidr-block 10.30.0.0/16 --transit-gateway-id "$TGW_ID"
aws ec2 create-route --route-table-id "$RT_A" --destination-cidr-block 10.32.0.0/16 --transit-gateway-id "$TGW_ID"
aws ec2 create-route --route-table-id "$RT_B" --destination-cidr-block 10.30.0.0/16 --transit-gateway-id "$TGW_ID"
aws ec2 create-route --route-table-id "$RT_B" --destination-cidr-block 10.31.0.0/16 --transit-gateway-id "$TGW_ID"
# 공유: 스포크 목록 전체를 Prefix List 하나로
aws ec2 create-route --route-table-id "$RT_SHARED" --destination-prefix-list-id "$PL_SPOKES" --transit-gateway-id "$TGW_ID"

aws ec2 describe-route-tables --route-table-ids "$RT_SHARED" \
  --query 'RouteTables[0].Routes[].[DestinationCidrBlock,DestinationPrefixListId,TransitGatewayId,GatewayId]' --output text
```

### LAB 9-6. 테스트용 ENI와 SG (인스턴스 없이)

Reachability Analyzer는 ENI만 있으면 분석할 수 있으므로 EC2를 띄우지 않습니다.

<!-- lab: paid tier=cloud -->
```bash
mk_probe_sg() {  # mk_probe_sg 이름 → SG_<이름>: 사설 대역 목록에서 오는 TCP 80 허용
  local n="${1^^}" vpc sg
  vpc="VPC_$n"
  sg=$(aws ec2 create-security-group --group-name "$PREFIX-probe-$1" --description "efl probe $1" --vpc-id "${!vpc}" \
       --tag-specifications "$(tagspec security-group "$PREFIX-probe-$1")" --query GroupId --output text)
  aws ec2 authorize-security-group-ingress --group-id "$sg" \
    --ip-permissions "IpProtocol=tcp,FromPort=80,ToPort=80,PrefixListIds=[{PrefixListId=$PL_INTERNAL,Description=internal}]"
  lab_save "SG_$n" "$sg"
}
mk_probe_sg shared; mk_probe_sg a; mk_probe_sg b

mk_eni() {  # mk_eni 이름 → ENI_<이름>
  local n="${1^^}" sub sg
  sub="SUB_${n}_A"; sg="SG_$n"
  lab_save "ENI_$n" "$(aws ec2 create-network-interface --subnet-id "${!sub}" --groups "${!sg}" --description "efl probe $1" \
    --tag-specifications "$(tagspec network-interface "$PREFIX-eni-$1")" --query NetworkInterface.NetworkInterfaceId --output text)"
}
mk_eni shared; mk_eni a; mk_eni b
```

### LAB 9-7. Reachability Analyzer로 구역 확인 (분석 2회, $0.20)

<!-- lab: paid tier=cloud -->
```bash
reach a-to-shared "$ENI_A" "$ENI_SHARED" 80     # 경로 있음=True, 구성 요소에 tgw-attach·tgw-rtb가 보임
reach a-to-b      "$ENI_A" "$ENI_B" 80          # 경로 있음=False, 막힌 이유에 rt-spokes 라우팅 표
```

두 번째 분석의 설명에서 **막은 곳이 TGW 라우팅 표**(`$RT_SPOKES`)인 것을 확인합니다. SG는 10.31/16을 허용하므로 원인이 아닙니다.

스포크끼리 열어야 한다면(예: 공통 모니터링 스포크) 전파 하나만 추가합니다. 확인 후 다시 끕니다.

<!-- lab: paid tier=cloud -->
```bash
aws ec2 enable-transit-gateway-route-table-propagation --transit-gateway-route-table-id "$RT_SPOKES" --transit-gateway-attachment-id "$ATT_B"
sleep 20
aws ec2 search-transit-gateway-routes --transit-gateway-route-table-id "$RT_SPOKES" \
  --filters Name=state,Values=active --query 'Routes[].DestinationCidrBlock' --output text   # 10.30 + 10.32 (+10.31 없음: 자기 자신은 연결된 표에 전파 안 함)
aws ec2 disable-transit-gateway-route-table-propagation --transit-gateway-route-table-id "$RT_SPOKES" --transit-gateway-attachment-id "$ATT_B"
```

### 멀티 계정이라면

| 단계 | 추가로 하는 일 |
| --- | --- |
| TGW 공유 | 네트워크 계정에서 `aws ram create-resource-share --name tgw --resource-arns <TGW ARN> --principals <OU ARN>` |
| attachment | 워크로드 계정에서 `create-transit-gateway-vpc-attachment`(공유받은 TGW ID) → 네트워크 계정에서 수락(`accept-transit-gateway-vpc-attachment`) |
| Prefix List 공유 | 같은 RAM 공유에 Prefix List ARN을 추가 → 모든 계정 SG가 같은 목록 참조 |
| 라우팅 표 | 연결·전파는 **TGW 소유 계정(네트워크 계정)** 에서만 관리 |

## 6. GCP·Azure에서 같은 일

| 하는 일 | GCP | Azure |
| --- | --- | --- |
| 허브 | NCC 허브(무료) + VPC spoke($0.10/시간) | Virtual WAN 허브($0.25/시간) 또는 허브 VNet + 피어링 |
| 구역 분리 | spoke 그룹·내보내기 범위 | 허브 경로 테이블 / 피어링은 비전이라 기본 분리 |
| 경로 확인 | Connectivity Tests(월 20회 무료) | Network Watcher 다음 홉·연결 문제 해결 |

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# GCP: VPC 3개를 NCC 허브에 spoke로 연결 (VPC·서브넷은 GCP 02처럼 미리 생성)
GCP_PROJECT=$(gcloud config get-value project)
gcloud network-connectivity hubs create efl-hub --description "efl lab hub"
for n in shared spoke-a spoke-b; do
  gcloud network-connectivity spokes linked-vpc-network create "$n" --hub efl-hub --global \
    --vpc-network "projects/$GCP_PROJECT/global/networks/$n"
done
gcloud network-connectivity hubs list-spokes efl-hub
gcloud network-management connectivity-tests create a-to-shared \
  --source-ip-address 10.31.0.10 --source-network "projects/$GCP_PROJECT/global/networks/spoke-a" \
  --destination-ip-address 10.30.0.10 --destination-network "projects/$GCP_PROJECT/global/networks/shared" \
  --protocol TCP --destination-port 80
```

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# Azure: 허브-스포크 피어링 (스포크끼리는 피어링이 비전이라 기본으로 통신 불가)
az network vnet peering create -g efl-lab -n a-to-hub --vnet-name spoke-a --remote-vnet hub --allow-vnet-access
az network vnet peering create -g efl-lab -n hub-to-a --vnet-name hub --remote-vnet spoke-a --allow-vnet-access
# Virtual WAN을 쓰면 허브가 스포크 간 전달까지 담당 (허브 배포 약 30분, $0.25/시간). vwan·vhub 명령은 확장 필요
az extension add --name virtual-wan --upgrade
az network vwan create -g efl-lab -n efl-vwan --type Standard
az network vhub create -g efl-lab -n efl-vhub --vwan efl-vwan --address-prefix 10.40.0.0/23 -l koreacentral
az network vhub connection create -g efl-lab --vhub-name efl-vhub -n spoke-a --remote-vnet spoke-a
```

## 7. 정리

10~12를 이어서 하면 지우지 않습니다. 그만한다면 **attachment가 시간 요금의 전부**이므로 전체 정리 스크립트를 실행합니다.

<!-- lab: paid tier=cloud -->
```bash
bash managed-cloud/aws/labs/cleanup-scenarios.sh      # 08~13 리소스를 의존 순서대로 삭제
```

GCP는 `gcloud network-connectivity spokes delete ... --global` 후 `hubs delete efl-hub`, Azure는 `az network vhub delete`·`az network vwan delete` 또는 리소스 그룹 삭제.

## 8. 제약·함정

| 함정 | 설명 |
| --- | --- |
| CIDR 겹침 | TGW는 겹치는 대역을 구분 못 함. 계정 만들 때 대역 계획이 먼저 |
| attachment 서브넷 | AZ마다 하나. 그 AZ에 attachment가 없으면 그 AZ의 리소스는 TGW로 못 나감(어플라이언스 모드 외) |
| 기본 표 자동 연결 | 기본값을 켜 두면 새 attachment가 모든 VPC와 통신 → 운영에서는 끄고 명시적으로 |
| 자기 CIDR 전파 | 연결된 표에는 자기 경로가 전파되지 않음(정상) |
| Prefix List 최대 항목 | 참조하는 SG·라우팅 표의 규칙 한도를 최대 항목 수만큼 소모 |
| Reachability Analyzer | TCP는 정방향만 분석. 돌아오는 경로는 반대 방향 분석을 따로 |

## 9. 문제 해결

| 증상 | 확인 |
| --- | --- |
| attachment가 `pendingAcceptance` | 다른 계정 attachment → TGW 소유 계정에서 수락 |
| VPC 경로가 `blackhole` | attachment 삭제됨 또는 TGW ID 오타 |
| 한쪽 방향만 됨 | 반대쪽 VPC 라우팅 표·반대쪽 TGW 표 전파(비대칭) |
| 전파했는데 경로 없음 | `get-transit-gateway-route-table-propagations`로 상태 확인, attachment가 `available`인지 |

## 10. 확인 문제

1. spoke-a와 spoke-b를 서로 통신하게 하려면 TGW에서 최소 무엇을 바꾸나요? VPC 라우팅 표는 바꿔야 하나요?
2. `PL_INTERNAL`에서 10.31/16을 빼면 어떤 리소스들의 동작이 바뀌나요? ([AWS 12](12-flowlogs-reachability.md)에서 확인)
3. GCP에서 같은 구성을 할 때 NCC 대신 공유 VPC 하나로 설계하면 무엇이 달라지나요?
