# 01 네트워크 — VPC · Transit Gateway · 라우팅 · SG · Prefix List · VPN · Route 53 Resolver · 흐름 기록 · 경로 분석

사내망에서 클라우드 서버까지 연결되지 않으면 경로가 있는지, 그 경로에서 통신이 허용되는지 차례로 확인합니다.

[← 대응표 목록](README.md) · [다음: 02 트래픽·DNS →](02-traffic-dns.md)

●● 많이 씀 · ● 씀 · 표시 없음 = 비교용 참고

**운영에서 쓰는 방식:** 계정마다 VPC가 있고, Transit Gateway를 허브로 두어 VPC끼리와 사내·파트너 사설망(VPN·방화벽 장비 경유)을 연결합니다. 사설 대역 목록은 Managed Prefix List로 한곳에서 관리해 라우팅 표와 Security Group에서 함께 참조합니다. 통신이 안 되면 VPC Flow Logs로 실제 패킷 결과를 보고, Reachability Analyzer로 설정상 경로를 분석합니다.

**그림 1-1. 논리 구조: 계정별 VPC와 Transit Gateway 허브 라우팅**

```mermaid
flowchart LR
    subgraph AccA["계정 A"]
        VA["VPC A"]
    end
    subgraph AccB["계정 B"]
        VB["VPC B"]
    end
    subgraph Shared["공유 네트워크 계정"]
        TGW["Transit Gateway<br/>(라우팅 표로 구역 분리)"]
        VS["공유 VPC<br/>(공용 서비스)"]
        PL["Managed Prefix List<br/>사설 대역 목록"]
    end
    ONP["사내·파트너 사설망"]
    VA -- attachment --> TGW
    VB -- attachment --> TGW
    VS -- attachment --> TGW
    TGW -- "Site-to-Site VPN" --> ONP
    PL -.참조.-> VA & VB & VS
```

<a id="vpc"></a>

## ●● VPC

| | AWS VPC | GCP VPC | Azure VNet |
| --- | --- | --- | --- |
| 기반 | 리전 단위 사설 네트워크. 서브넷은 AZ 하나에 속함. 라우팅 표를 서브넷에 연결 | **전역** 네트워크. 서브넷은 리전 단위이고 리전 안 모든 존에 걸침. 경로는 네트워크 단위 | 리전 단위. 서브넷은 리전 전체(존을 가리지 않음). 기본 시스템 경로 + 사용자 정의 경로(UDR) |
| 제약 | 서브넷마다 IP 5개 예약. CIDR은 생성 후 추가만 가능(/16~/28). 계정·리전당 VPC 5개 기본 한도 | 서브넷마다 IP 4개 예약. 프로젝트당 네트워크 5개 기본 한도(증설 가능) | 서브넷마다 IP 5개 예약. 2026-03-31 이후 API 버전으로 만든 서브넷은 기본으로 **사설 서브넷**(기본 아웃바운드 없음) |
| 사용 사례 | 계정별 VPC + 허브 연결. 다른 계정과 서브넷을 나누려면 RAM으로 VPC 공유 | 호스트 프로젝트 하나의 **공유 VPC**를 여러 서비스 프로젝트가 같이 씀. 리전이 달라도 피어링 없이 통신 | 허브 VNet(방화벽·게이트웨이) + 스포크 VNet(워크로드) |
| 요금 | VPC 자체 무료 | 무료 | 무료(피어링 트래픽은 GB당) |
| 공식 문서 | [VPC 개념](https://docs.aws.amazon.com/vpc/latest/userguide/how-it-works.html) | [VPC 개요](https://cloud.google.com/vpc/docs/vpc) | [VNet 개요](https://learn.microsoft.com/azure/virtual-network/virtual-networks-overview) |

<a id="transit-gateway"></a>

## ●● Transit Gateway (VPC 허브)

| | AWS Transit Gateway | GCP Network Connectivity Center | Azure Virtual WAN / 허브-스포크 피어링 |
| --- | --- | --- | --- |
| 기반 | 리전 단위 L3 라우터. VPC·VPN·Direct Connect를 **attachment**로 붙이고, attachment마다 TGW 라우팅 표 하나에 **연결(association)** 하며, 다른 표로 경로를 **전파(propagation)** 함. 표를 나눠 "스포크끼리는 못 보고 공유 VPC만 본다" 같은 구역 분리 | 전역 **허브**에 VPC를 **VPC spoke**로 붙이면 서브넷 경로가 서로 교환됨. 하이브리드 spoke(VPN·Interconnect)도 같은 허브에. spoke 그룹·내보내기 필터로 구역 분리 | Virtual WAN **가상 허브**(Microsoft 관리 VNet)에 VNet 연결·VPN·ExpressRoute를 붙임. 허브 경로 테이블로 분리. 직접 구성하면 허브 VNet에 피어링 + Azure Firewall/NVA로 스포크 간 전달 |
| 제약 | 같은 리전 안에서 동작(다른 리전은 TGW 피어링). **겹치는 CIDR은 라우팅 불가**. attachment마다 AZ별 서브넷 필요(/28 권장). 다른 계정은 RAM으로 TGW를 공유해야 attachment 가능. TGW 경로 표당 경로 1만 개 | VPC spoke끼리 겹치는 서브넷 불가(제외 범위 지정 가능). 피어링과 달리 전이(transitive) 연결 가능 | 피어링은 **비전이**: 스포크 A→허브→스포크 B는 허브에 라우터(방화벽·NVA·Virtual WAN)가 있어야 함. Virtual WAN 허브는 배포 시간 30분 안팎 |
| 사용 사례 | 멀티 계정 VPC 연결, 사내망 VPN을 한 번만 붙이고 모든 VPC가 공유, 검사용 VPC(방화벽)로 트래픽 몰기 | 여러 프로젝트·조직의 VPC 연결, 하이브리드 연결 집중 | 지점·사내망이 많은 하이브리드, 보안 허브(Azure Firewall) 경유 |
| 요금 | **attachment당 $0.05/시간 + 처리 $0.02/GB** (us-east-1) | 허브 무료, **VPC spoke당 $0.10/시간 + 허브 경유 $0.02/GiB** | 표준 허브 **$0.25/시간 + 허브 처리 $0.02/GB**, 피어링은 GB당 $0.01(양방향) |
| 공식 문서 | [TGW 동작](https://docs.aws.amazon.com/vpc/latest/tgw/how-transit-gateways-work.html) · [요금](https://aws.amazon.com/transit-gateway/pricing/) | [VPC spoke 개요](https://cloud.google.com/network-connectivity/docs/network-connectivity-center/concepts/vpc-spokes-overview) · [요금](https://cloud.google.com/network-connectivity/docs/network-connectivity-center/pricing) | [Virtual WAN 개요](https://learn.microsoft.com/azure/virtual-wan/virtual-wan-about) · [요금 개념](https://learn.microsoft.com/azure/virtual-wan/pricing-concepts) |

LAB: [AWS 09 Transit Gateway](../../aws/lessons/09-transit-gateway.md) (GCP NCC·Azure 허브 대응 명령 포함)

<a id="routing"></a>

## ●● 라우팅 표

| | AWS 라우팅 표 | GCP VPC 경로 | Azure 경로 테이블(UDR) |
| --- | --- | --- | --- |
| 기반 | 서브넷마다 표 하나. **가장 긴 접두사**가 이김. 대상: IGW·NAT·TGW·피어링·ENI·엔드포인트·Prefix List | 네트워크 전체에 적용, **네트워크 태그**로 특정 VM에만 적용 가능. 우선순위 숫자로 같은 접두사 결정 | 서브넷에 연결. 시스템 경로 < BGP < UDR 순으로 우선. 다음 홉: 가상 어플라이언스·VNet 게이트웨이·인터넷·없음 |
| 제약 | 표당 경로 50개 기본(최대 1,000). Prefix List를 대상으로 쓰면 **목록의 최대 항목 수**만큼 경로 한도를 차지 | 프로젝트당 정적 경로 한도. 피어링으로 받은 경로는 내보내기 설정 필요 | 표당 경로 400개. 0.0.0.0/0을 NVA로 보내면 PaaS 관리 트래픽까지 끊길 수 있음 |
| 사용 사례 | 사설 대역 → TGW, 인터넷 → NAT, 특정 서브넷만 방화벽 경유 | 기본 인터넷 경로 삭제 후 NAT·프록시 강제 | 스포크 0.0.0.0/0 → 허브 방화벽 |
| 공식 문서 | [라우팅 표](https://docs.aws.amazon.com/vpc/latest/userguide/VPC_Route_Tables.html) | [경로](https://cloud.google.com/vpc/docs/routes) | [트래픽 라우팅](https://learn.microsoft.com/azure/virtual-network/virtual-networks-udr-overview) |

<a id="security-group"></a>

## ●● Security Group

| | AWS Security Group | GCP 방화벽 규칙·방화벽 정책 | Azure NSG + ASG |
| --- | --- | --- | --- |
| 기반 | **ENI 단위 상태 저장 방화벽, 허용 규칙만.** 출처로 CIDR·다른 SG·Prefix List 지정 | VPC 단위 규칙, 대상은 **네트워크 태그 또는 서비스 계정**. 허용·거부와 우선순위. 계층형(조직·폴더) 정책 | 서브넷·NIC에 붙는 상태 저장 규칙, **허용·거부 + 우선순위 숫자**. ASG로 VM 묶음을 출처·대상으로 |
| 제약 | SG당 인바운드·아웃바운드 각 60개 기본, ENI당 SG 5개. 거부 규칙 없음(거부는 NACL) | 규칙 수 한도(프로젝트), 태그는 누구나 붙일 수 있어 서비스 계정 대상이 더 안전 | NSG당 규칙 1,000개. 서브넷과 NIC 둘 다 붙으면 **두 번 평가** |
| 사용 사례 | "ALB SG에서 오는 것만 허용"처럼 SG 참조로 계층 구성 | 조직 공통 거부 규칙을 계층형 정책으로 강제 | 서브넷 기본 차단 + ASG로 웹·DB 계층 |
| 요금 | 무료 | 기본 규칙·Essentials 정책 무료 | 무료 |
| 공식 문서 | [보안 그룹](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html) | [방화벽 정책](https://cloud.google.com/firewall/docs/firewall-policies-overview) | [NSG](https://learn.microsoft.com/azure/virtual-network/network-security-groups-overview) |

<a id="prefix-list"></a>

## ● Managed Prefix List (사설 대역 목록)

| | AWS Managed Prefix List | GCP 주소 그룹 | Azure IP 그룹·서비스 태그 |
| --- | --- | --- | --- |
| 기반 | CIDR 묶음에 이름을 붙이고 **SG 규칙과 라우팅 표에서 참조**. 목록을 고치면 참조하는 모든 곳에 반영. RAM으로 다른 계정과 공유 | 방화벽 정책 규칙에서 참조하는 IP 묶음(프로젝트·조직 범위) | IP 그룹은 **Azure Firewall 규칙**에서 참조. NSG는 서비스 태그(관리형)나 ASG만, 사용자 CIDR 묶음은 없음 |
| 제약 | 생성 시 정한 **최대 항목 수**가 참조하는 SG·라우팅 표의 한도를 그만큼 소모. 버전이 있어 이전 버전으로 되돌릴 수 있음 | VPC 방화벽 규칙(옛 방식)에서는 쓸 수 없고 방화벽 정책에서만 | NSG에서 쓸 수 없음 → 대역 목록이 바뀌면 NSG 규칙을 직접 수정 |
| 사용 사례 | 사내·파트너 대역을 하나로 관리, 모든 계정의 SG·라우팅이 같은 목록 참조 | 조직 공통 허용 대역 | 허브 방화벽의 출처 묶음 |
| 요금 | 무료 | 무료(Essentials) | 무료(Azure Firewall 요금 별도) |
| 공식 문서 | [Prefix List](https://docs.aws.amazon.com/vpc/latest/userguide/managed-prefix-lists.html) | [주소 그룹](https://cloud.google.com/firewall/docs/address-groups-overview) | [IP 그룹](https://learn.microsoft.com/azure/firewall/ip-groups) |

LAB: [AWS 09](../../aws/lessons/09-transit-gateway.md)에서 라우팅·SG가 같은 목록을 참조하고, [AWS 12](../../aws/lessons/12-flowlogs-reachability.md)에서 목록 변경이 장애를 만드는 과정을 봅니다.

<a id="vpn"></a>

## ● Site-to-Site VPN (사내·파트너 사설망)

| | AWS Site-to-Site VPN | GCP HA Cloud VPN | Azure VPN Gateway |
| --- | --- | --- | --- |
| 기반 | 연결 하나에 **IPsec 터널 2개**(서로 다른 엔드포인트). TGW 또는 VGW에 붙음. BGP 또는 정적 경로 | 게이트웨이 인터페이스 2개 × 상대 장비로 터널. Cloud Router가 BGP | 활성-대기 또는 활성-활성 게이트웨이, BGP 지원 |
| 제약 | 터널당 대역폭 약 1.25Gbps. 상대 대역이 겹치면 NAT 필요 | 99.99% SLA는 터널 4개 구성일 때 | 생성에 30~45분, SKU별 대역폭·터널 수 한도 |
| 사용 사례 | 파트너 사설 대역을 UTM·방화벽 장비와 연결하고 TGW로 여러 VPC가 공유 | 사내망 ↔ 공유 VPC | 사내망 ↔ 허브 VNet |
| 요금 | 연결당 $0.05/시간 + 데이터 전송, TGW 경유 시 처리 $0.02/GB 추가 | 터널당 시간 요금 + 송신 | SKU별 시간 요금 + 송신 |
| 공식 문서 | [VPN 동작](https://docs.aws.amazon.com/vpn/latest/s2svpn/how_it_works.html) | [HA VPN](https://cloud.google.com/network-connectivity/docs/vpn/concepts/topologies) | [VPN Gateway](https://learn.microsoft.com/azure/vpn-gateway/vpn-gateway-about-vpngateways) |

VPN은 상대 장비가 있어야 하므로 LAB에서 직접 연결하지 않고, [AWS 09](../../aws/lessons/09-transit-gateway.md)의 TGW 경로 표 설계(사내망 경로 전파 자리)로만 다룹니다.

<a id="route53-resolver"></a>

## ●● Route 53 Resolver · DNS Firewall · 규칙 공유

| | AWS Route 53 Resolver | GCP Cloud DNS 서버 정책·전달 영역·응답 정책 | Azure DNS Private Resolver · DNS 보안 정책 |
| --- | --- | --- | --- |
| 기반 | 모든 VPC에 기본 리졸버(VPC CIDR +2)가 있음. **아웃바운드 엔드포인트 + 전달 규칙**: `corp.example` 같은 도메인을 사내 DNS로 보냄. **인바운드 엔드포인트**: 사내에서 VPC 사설 영역 이름을 물어봄. 규칙은 **RAM으로 다른 계정과 공유**해 각 VPC에 연결. **DNS Firewall**: 도메인 목록(직접 작성·AWS 관리형 위협 목록) + 동작(ALLOW·BLOCK·ALERT) 규칙 그룹을 VPC에 우선순위로 연결. 쿼리 로깅 → CloudWatch Logs·S3·Firehose | 서버 정책(인바운드 전달), 전달 영역(아웃바운드), DNS 피어링, **응답 정책**(도메인 차단·덮어쓰기) | Private Resolver의 인바운드·아웃바운드 엔드포인트 + **전달 규칙 세트**(VNet에 연결), DNS 보안 정책(도메인 필터링) |
| 제약 | 엔드포인트마다 AZ별 ENI(최소 2개)로 시간 과금. 전달 규칙은 **가장 구체적인 도메인**이 이김, 시스템 규칙과 충돌 주의. DNS Firewall은 VPC 리졸버를 거치는 쿼리만 봄(다른 DNS 서버를 직접 쓰면 우회) → 아웃바운드 53 포트도 SG·NACL로 막기. 실패 시 열림/닫힘(fail-open) 설정 | 응답 정책은 리졸버 단위, 전달 영역은 네트워크 단위 | 규칙 세트는 같은 리전 VNet에 연결 |
| 사용 사례 | 사내·파트너 도메인을 모든 계정 VPC에서 해석(공유 계정이 규칙을 만들고 RAM 공유), 악성 도메인·데이터 유출 도메인 차단, DNS 쿼리 감사 | 동일 | 동일 |
| 요금 | 엔드포인트 ENI당 **$0.125/시간**(엔드포인트 1개 최소 $0.25/시간), 리졸버 쿼리 백만 건당 $0.40. DNS Firewall 검사 쿼리 백만 건당 $0.60, 도메인 목록 도메인당 월 $0.0005 | 쿼리·정책 기준 | 엔드포인트 시간 요금 + 규칙 세트 월 요금 |
| 공식 문서 | [Resolver](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/resolver.html) · [DNS Firewall](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/resolver-dns-firewall.html) · [요금](https://aws.amazon.com/route53/pricing/) | [서버 정책](https://cloud.google.com/dns/docs/server-policies-overview) · [응답 정책](https://cloud.google.com/dns/docs/zones/manage-response-policies) | [Private Resolver](https://learn.microsoft.com/azure/dns/dns-private-resolver-overview) |

LAB: [AWS 16 Route 53 Resolver·DNS Firewall](../../aws/lessons/16-route53-resolver.md)

<a id="flow-logs"></a>

## ● VPC Flow Logs

| | AWS VPC Flow Logs | GCP VPC Flow Logs | Azure VNet 흐름 로그 |
| --- | --- | --- | --- |
| 기반 | ENI·서브넷·VPC·**TGW** 단위로 5-tuple + `action`(ACCEPT/REJECT) 기록. 필드를 골라 사용자 형식 지정. 대상: CloudWatch Logs·S3·Firehose | 서브넷 단위로 켬, **샘플링 비율** 지정. 송수신 VM 메타데이터 포함. Cloud Logging에 저장 | Network Watcher가 VNet 단위로 기록(NSG 흐름 로그는 2025-06 신규 생성 종료, 2027-09 폐기). 스토리지 계정에 저장, Traffic Analytics로 분석 |
| 제약 | 실시간 아님(집계 간격 1분 또는 10분, 전달 지연 수 분). DNS·메타데이터·DHCP 트래픽은 기록 안 됨. 생성 후 형식 변경 불가 | 샘플링이라 모든 패킷이 남지 않음. 집계 간격 5초~15분 | 스토리지 계정이 같은 리전에 있어야 함 |
| 사용 사례 | "SG에 막혔나?"를 REJECT로 확인, TGW 흐름 로그로 계정 간 트래픽 확인 | 비정상 송신 탐지, 트래픽 비용 분석 | 거부 흐름 확인, 트래픽 지도 |
| 요금 | CloudWatch Logs 수집(vended) 첫 10TB **$0.50/GB**, S3 전달은 더 쌈 | Cloud Logging 수집 요금(프로젝트당 월 50GiB 무료) | 수집 GB당 + 스토리지 |
| 공식 문서 | [Flow Logs](https://docs.aws.amazon.com/vpc/latest/userguide/flow-logs.html) · [TGW Flow Logs](https://docs.aws.amazon.com/vpc/latest/tgw/tgw-flow-logs.html) | [VPC Flow Logs](https://cloud.google.com/vpc/docs/flow-logs) | [VNet 흐름 로그](https://learn.microsoft.com/azure/network-watcher/vnet-flow-logs-overview) |

<a id="reachability"></a>

## ● Reachability Analyzer (설정상 경로 분석)

| | AWS Reachability Analyzer | GCP Connectivity Tests | Azure Network Watcher |
| --- | --- | --- | --- |
| 기반 | 패킷을 보내지 않고 **설정(라우팅·SG·NACL·LB·TGW)을 모델링**해 출발지→목적지 경로를 계산. 막히면 막은 구성 요소를 `Explanations`로 알려 줌 | 설정 분석 + (가능하면) 실제 데이터 플레인 프로브. 경로의 각 단계와 결과(전달·삭제 원인) | **IP 흐름 확인**(NSG가 허용하나), **다음 홉**(어느 경로로 가나), **연결 문제 해결**(실제 연결 시도) |
| 제약 | 같은 리전만, IPv4만. 출발지는 ENI·인스턴스·TGW 등, 목적지는 IP도 가능. LB 대상의 헬스 상태는 보지 않음. TGW는 정방향만 분석 | 일부 리소스 유형만 실제 프로브 | 연결 문제 해결은 VM에 확장 필요 |
| 사용 사례 | 변경 전에 "이 SG를 바꾸면 경로가 살아 있나" 확인, 장애 때 막은 지점 찾기 | 방화벽·경로 변경 후 검증 | NSG 규칙 충돌, UDR 확인 |
| 요금 | **분석 1회당 $0.10** | 월 20회 무료, 이후 **회당 $0.15** | 확인 횟수당 소액 |
| 공식 문서 | [동작 방식](https://docs.aws.amazon.com/vpc/latest/reachability/how-reachability-analyzer-works.html) | [Connectivity Tests](https://cloud.google.com/network-intelligence-center/docs/connectivity-tests/concepts/overview) · [요금](https://cloud.google.com/network-intelligence-center/pricing) | [Network Watcher](https://learn.microsoft.com/azure/network-watcher/network-watcher-overview) |

LAB: [AWS 12 Flow Logs·Reachability로 장애 찾기](../../aws/lessons/12-flowlogs-reachability.md)

## 확인 문제

1. GCP에서 리전 두 곳의 워크로드를 연결할 때 AWS처럼 허브가 꼭 필요하지 않은 이유는?
2. Azure에서 스포크 A와 스포크 B가 같은 허브 VNet에 피어링돼 있어도 서로 통신하지 못하는 이유와 해결책은?
3. Prefix List를 최대 항목 50으로 만들어 SG 5곳에서 참조하면 어떤 한도에 영향을 주나요?
