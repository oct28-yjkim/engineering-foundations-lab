# 02. 네트워크 — VPC·서브넷·방화벽·NAT

[← 01 IAM](01-iam.md) · [학습 순서](../README.md) · [다음: 03 관리형 Kubernetes →](03-kubernetes.md)

[용어 사전](../glossary.md#네트워크) · [3사 비교표](../comparison.md#네트워크)

앱 서버가 인터넷에는 접속하지만 같은 사설망의 DB에 연결하지 못할 수 있습니다. 서버와 DB가 각각 어느 서브넷에 있는지 찾고, **라우팅 표**에 목적지까지 가는 경로가 있는지, **방화벽**이 그 통신을 허용하는지 차례로 확인합니다.

이 강의를 마치면:

- 세 클라우드의 VPC 범위 차이(AWS·Azure는 리전, **GCP는 전역**)를 설명합니다.
- 공인 서브넷과 사설 서브넷, NAT의 역할과 비용을 구분합니다.
- Kubernetes 파드 IP가 VPC 대역을 얼마나 먹는지 미리 계산합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| VPC / VNet | 우리 회사 전용 사내망 | 다른 고객의 네트워크와 분리된 가상 네트워크입니다. IP 주소 범위는 10.20.0.0/16처럼 CIDR로 표시합니다. |
| 서브넷 | 층별 구역 | 가상 네트워크 안에서 나눠 쓰는 IP 주소 범위입니다. AWS에서는 가용 영역별로, GCP와 Azure에서는 리전별로 만듭니다. |
| 라우팅 표 | 엘리베이터 안내판 | 목적지 IP에 따라 패킷을 보낼 경로를 정합니다. 더 구체적인 경로가 없으면 0.0.0.0/0에 지정한 기본 경로를 사용합니다. |
| 인터넷 게이트웨이 | 정문 | 공인 IP를 가진 리소스가 인터넷과 직접 통신하는 출구 (AWS IGW, GCP·Azure는 기본 제공) |
| NAT 게이트웨이 | 공용 택배 발송실 | 사설 IP 리소스가 **나가는** 연결만 할 수 있게 주소를 바꿔 줌. 시간당 + GB당 과금 |
| 보안 그룹 / 방화벽 규칙 / NSG | 문 앞 경비 | 포트·출발지 기준 허용 규칙. 상태 저장(응답은 자동 허용) |
| Private endpoint | 사내 전용 직통 전화 | 관리형 서비스(DB·스토리지)를 공인 인터넷 없이 VPC 안 IP로 접근 |
| Flow log | 출입 기록부 | 어떤 IP:포트가 허용/거부됐는지 남기는 로그 |
| Peering | 옆 건물과 연결 통로 | 두 VPC를 사설 IP로 연결. 전이(A-B-C)되지 않음 |

## 2. 구조

**그림 2-1. 물리 구조: VPC 안 서브넷 배치와 출구**

```mermaid
flowchart TB
    INET(("인터넷"))
    subgraph VPC["VPC 10.20.0.0/16"]
        subgraph PUB["공인 서브넷 10.20.0.0/24"]
            LB["로드 밸런서"]
            NAT["NAT 게이트웨이"]
        end
        subgraph PRIV["사설 서브넷 10.20.16.0/20"]
            NODE["K8s 노드 / VM<br/>(사설 IP만)"]
        end
        subgraph DATA["DB 서브넷 10.20.32.0/24"]
            DB[("관리형 DB<br/>private endpoint")]
        end
        RT1["공인 라우팅: 0.0.0.0/0 → IGW"]
        RT2["사설 라우팅: 0.0.0.0/0 → NAT"]
    end
    INET <--> LB
    LB --> NODE
    NODE --> DB
    NODE -- "외부로 나갈 때" --> NAT --> INET
    PUB -.-> RT1
    PRIV -.-> RT2
```

**그림 2-2. 논리 구조: 네트워크 객체 사이의 연결**

```mermaid
flowchart LR
    VPC["VPC / VNet<br/>CIDR 10.20.0.0/16"] -->|"1:N 나눔"| SUB["서브넷"]
    RT["라우팅 표"] -->|"연결"| SUB
    RT -->|"0.0.0.0/0 대상"| GW["인터넷 게이트웨이 · NAT"]
    SG["보안 그룹 · 방화벽 규칙 · NSG"] -->|"적용"| NIC["네트워크 인터페이스<br/>VM · 노드 · 엔드포인트"]
    SUB -->|"IP 할당"| NIC
    PE["Private endpoint"] -->|"관리형 서비스를 VPC IP로"| NIC
    FL["Flow log"] -.->|"허용·거부 기록"| NIC
    PEER["Peering"] -->|"두 VPC 연결, 전이 안 됨"| VPC
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class FL ctrl
```

| 계층 | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 가상 네트워크 범위 | 리전 | **전역** (서브넷만 리전) | 리전 |
| 서브넷 범위 | **AZ 하나** | 리전 (존 전체) | 리전 |
| 공인 출구 | IGW를 만들어 라우팅 | 기본 인터넷 게이트웨이 경로 | 기본 아웃바운드가 있었으나 **2026-03-31 이후 출시된 API 버전으로 만든 새 VNet은 사설 서브넷이 기본**(포털은 이미 기본) → NAT Gateway를 명시 |
| 방화벽 | Security Group(리소스에 붙음) + NACL(서브넷, 상태 비저장) | VPC 방화벽 규칙(네트워크 전체, 태그·SA로 대상 지정) | NSG(서브넷 또는 NIC에 붙음) |
| NAT | NAT Gateway (AZ별) | Cloud NAT (Cloud Router에 붙음) | NAT Gateway (서브넷에 연결) |
| 관리형 서비스 사설 접근 | VPC endpoint (Interface/Gateway) | Private Service Connect, Private Google Access | Private Endpoint, Service Endpoint |

## 3. 동작 흐름 — 사설 노드가 외부 이미지를 받을 때

**그림 2-3. 동작 흐름: 사설 노드가 외부 이미지를 받을 때**

```mermaid
sequenceDiagram
    autonumber
    participant N as 노드 10.20.16.5
    participant SG as 보안 규칙 (egress)
    participant RT as 라우팅 표
    participant NAT as NAT 게이트웨이 (공인 IP 203.0.113.9)
    participant R as 외부 레지스트리
    N->>SG: 443 아웃바운드 허용?
    SG-->>N: 허용 (기본 egress 전체 허용)
    N->>RT: 목적지 0.0.0.0/0
    RT-->>N: NAT로
    N->>NAT: 10.20.16.5:51000 → R:443
    NAT->>R: 203.0.113.9:62000 → R:443 (주소 변환, GB당 과금)
    R-->>NAT: 응답
    NAT-->>N: 연결 상태표 보고 원래 주소로 되돌림
```

NAT가 없거나 라우팅이 빠지면 노드가 **부팅은 되는데 이미지를 못 받아서** 파드가 `ImagePullBackOff`가 됩니다. 03 강의 문제 해결 표와 이어집니다.

## 4. IP 대역 계산 — Kubernetes가 IP를 얼마나 먹나

| 방식 | 파드 IP 출처 | /20 서브넷(4,096개)에 들어가는 노드 수(노드당 최대 파드 기준) |
| --- | --- | --- |
| AWS VPC CNI (기본) | **VPC 서브넷 IP를 파드가 직접 사용** | 노드·파드가 같은 대역 → 약 4,000 파드. prefix delegation으로 노드당 /28 단위 할당 |
| GKE VPC-native (기본) | 서브넷의 **보조 대역**(파드용) | 노드당 /24(기본 110 파드) → 파드용 /14면 노드 1,024대 |
| AKS Azure CNI Overlay (권장) | VNet 밖의 **오버레이 대역** | 노드 IP만 VNet에서 사용 → 대역 걱정 적음 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　서브넷과 경로 표 → 목적지까지의 왕복 경로

1. **Skydive에 요청** “이 실습에서 ‘서브넷과 경로 표’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문의 세 환경에서 같은 역할을 하는 항목을 한 줄씩 짝지어 보세요. 계정에 접속할 필요는 없습니다.
3. **결과 확인** ‘목적지까지의 왕복 경로’에 해당하는 근거를 각 환경의 설명에서 찾아 표로 정리하세요. 실측이 필요한 칸은 비워 두세요.

**마무리 질문** AWS에서 사설 서브넷의 노드가 S3에서 대용량을 받을 때 NAT 비용을 줄이는 방법은?

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

| 클라우드 | LAB | 비용 |
| --- | --- | --- |
| AWS | [AWS 02 — VPC·서브넷·SG·NAT·Flow Logs](../../aws/lessons/02-network.md) | VPC 무료, NAT Gateway $0.045/시간 + $0.045/GB (켜 둔 시간만큼) |
| GCP | [GCP 02 — 커스텀 VPC·방화벽·Cloud NAT](../../gcp/lessons/02-network.md) | VPC·방화벽 무료, Cloud NAT VM당 $0.0014/시간 + $0.045/GiB |
| Azure | [Azure 02 — VNet·NSG·NAT Gateway](../../azure/lessons/02-network.md) | VNet·NSG 무료, NAT Gateway·공인 IP 시간당 과금 |

이 LAB에서 만든 네트워크는 03(Kubernetes)과 04(DB)에서 다시 씁니다. 03·04를 바로 이어서 할 계획이 없으면 NAT만 지우고 VPC는 남겨 둬도 비용이 들지 않습니다.

## 6. 제약사항

| 제약 | 내용 |
| --- | --- |
| CIDR 변경 어려움 | 대역은 처음 정하면 바꾸기 어려움. AWS는 보조 CIDR 추가, GCP는 서브넷 확장만 가능, 축소 불가 |
| 겹치는 대역 | 피어링·VPN 상대와 대역이 겹치면 연결 불가. 사내망 대역을 먼저 확인 |
| NAT 비용 | 트래픽이 많으면 GB당 요금이 시간당 요금보다 큼. 같은 리전 스토리지는 VPC endpoint/Private Google Access로 우회 |
| 예약 IP | AWS는 서브넷마다 5개, Azure도 5개, GCP는 4개 IP를 예약 |

## 7. 문제 해결

| 증상 | 의심 순서 |
| --- | --- |
| 외부로 못 나감 | 라우팅 표의 0.0.0.0/0 → NAT 있나 → NAT 상태 → egress 규칙 |
| 같은 VPC 안에서 연결 거부 | 대상의 보안 규칙 ingress → NACL(AWS) → OS 방화벽 |
| 타임아웃(거부 아님) | 보안 규칙이 조용히 버림. Flow log에서 REJECT 찾기 |
| 파드 IP 할당 실패 | 서브넷 남은 IP (`AvailableIpAddressCount`, GKE 보조 대역) |

## 8. 확인 문제

1. GCP VPC가 전역이라는 것은 운영에서 어떤 장점과 위험이 있나요? (힌트: 방화벽 규칙 하나가 모든 리전에 적용)
2. AWS에서 사설 서브넷의 노드가 S3에서 대용량을 받을 때 NAT 비용을 줄이는 방법은?
3. 타임아웃과 "Connection refused"는 각각 어느 계층의 문제일 가능성이 큰가요?

## 참고 자료

- [Amazon VPC 작동 방식](https://docs.aws.amazon.com/vpc/latest/userguide/how-it-works.html) · [NAT Gateway 요금](https://aws.amazon.com/vpc/pricing/)
- [GCP VPC 개요](https://cloud.google.com/vpc/docs/vpc) · [Cloud NAT 요금](https://cloud.google.com/nat/pricing)
- [Azure VNet 개요](https://learn.microsoft.com/azure/virtual-network/virtual-networks-overview) · [기본 아웃바운드 액세스 종료](https://learn.microsoft.com/azure/virtual-network/ip-services/default-outbound-access) · [NAT Gateway 요금](https://azure.microsoft.com/pricing/details/azure-nat-gateway/)
- 프록시·서비스 메시 계층: [서비스 네트워킹](../../../service-network/README.md) · 사설 클라우드 비교: [OpenStack Neutron](../../../provisioning/openstack/lessons/05-neutron.md)
