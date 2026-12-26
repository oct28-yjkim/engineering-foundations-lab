# GCP 02. 네트워크 — 커스텀 VPC·보조 대역·방화벽·Cloud NAT

[← GCP 01](01-iam.md) · [GCP 코스](../README.md) · [공통 강의 02](../../shared/lessons/02-network.md) · [다음: GCP 03 GKE →](03-gke.md)

GKE를 설치하기 전에 노드와 파드, 서비스가 각각 사용할 IP 주소를 확보합니다. 커스텀 모드의 VPC에 리전 서브넷 하나를 만들고 파드와 서비스용 보조 대역을 지정합니다. 03강의 사설 노드가 외부에 연결할 수 있도록 방화벽 규칙과 Cloud NAT도 설정합니다.

## 1. GCP에서의 이름

| 공통 개념 | GCP | 특징 |
| --- | --- | --- |
| 가상 네트워크 | VPC network | **전역**. auto 모드(리전마다 자동 서브넷) / custom 모드 |
| 서브넷 | Subnet | 리전 단위, 주 대역 + **보조 대역**(GKE 파드·Service용) |
| 방화벽 | VPC firewall rule / 네트워크 방화벽 정책 | 네트워크 전체에 적용, 대상은 네트워크 태그·SA로 지정. 기본: 들어오는 것 거부, 나가는 것 허용 |
| 사설 출구 | Cloud Router + **Cloud NAT** | 소프트웨어 정의(게이트웨이 VM 없음), VM 수 기준 과금 |
| 구글 API 사설 접근 | Private Google Access (서브넷 옵션) | 외부 IP 없는 VM이 Google API 사용 |
| 흐름 기록 | VPC Flow Logs (서브넷 옵션) | Cloud Logging으로 |

**그림 2-1. 물리 구조: 전역 VPC와 us-central1 서브넷·NAT**

```mermaid
flowchart TB
    subgraph VPC["VPC efl...-vpc (전역)"]
        subgraph R1["us-central1"]
            SN["subnet efl...-sn<br/>주 10.30.0.0/20 (노드)<br/>pods 10.64.0.0/14<br/>services 10.68.0.0/20"]
            CR["Cloud Router"] --> NAT["Cloud NAT"]
        end
        FW1["fw: allow-internal 10.0.0.0/8"]
        FW2["fw: allow-iap-ssh 35.235.240.0/20:22"]
    end
    SN -- "외부 IP 없는 노드" --> NAT --> INET(("인터넷"))
```

**그림 2-2. 논리 구조: 전역 VPC 객체 사이의 연결**

```mermaid
flowchart LR
    VPC["VPC network (전역)<br/>custom 모드"] -->|"리전마다"| SN["서브넷 us-central1<br/>주 대역"]
    SN -->|"보조 대역 이름"| SEC["pods · services<br/>GKE가 사용"]
    VPC -->|"네트워크 전체 적용"| FW["방화벽 규칙<br/>대상: 태그 · SA"]
    VPC -->|"리전에 둠"| CR["Cloud Router"]
    CR -->|"설정 묶음"| NAT["Cloud NAT<br/>게이트웨이 VM 없음"]
    SN -.->|"옵션"| PGA["Private Google Access · Flow Logs"]
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class PGA ctrl
```

## 2. 실습 비용

| 리소스 | 요금(us-central1) | 무료 혜택 | 공식 요금 |
| --- | --- | --- | --- |
| VPC·서브넷·방화벽 규칙·Cloud Router | 무료 | — | [VPC 요금](https://cloud.google.com/vpc/pricing) |
| Public NAT | VM당 $0.0014/시간(32대 초과 시 게이트웨이 $0.044/시간) + 사용 외부 IP당 $0.005/시간 + 처리 $0.045/GiB | 전송료 별도 | [Cloud NAT 요금](https://cloud.google.com/nat/pricing) |
| VPC Flow Logs | 생성 로그 GiB당 과금(실습량 미미) | 로그 월 50GiB 무료와 별도 | [VPC 요금](https://cloud.google.com/vpc/pricing) |

VM 수에 비례하는 부분과 NAT에 할당된 외부 IP 요금을 구분합니다. 사용 IP가 하나이면 IP만 시간당 $0.005입니다. VPC Flow Logs와 방화벽 기록도 생성과 저장에 각각 비용이 들 수 있습니다. [상세 계산](../../shared/cost.md#gcp)을 확인합니다.

## 3. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　라우팅과 방화벽 조건 → 실제 도달 가능한 목적지

1. **Skydive에 요청** “이 실습에서 ‘라우팅과 방화벽 조건’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 2-1. 커스텀 VPC와 보조 대역이 있는 서브넷’입니다.
3. **결과 확인** **실제 도달 가능한 목적지**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** GCP VPC는 전역인데 서브넷은 리전입니다. 서울과 아이오와 서브넷의 VM은 같은 VPC 안에서 사설 IP로 통신할 수 있나요?

실행기 계획 · 기본 제외 7 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/gcp/labs/env.sh
VPC="$PREFIX-vpc"; SUBNET="$PREFIX-sn"
lab_save VPC "$VPC"; lab_save SUBNET "$SUBNET"
```

### LAB 2-1. 커스텀 VPC와 보조 대역이 있는 서브넷

<!-- lab: paid tier=cloud -->
```bash
gcloud compute networks create "$VPC" --subnet-mode=custom --bgp-routing-mode=regional
gcloud compute networks subnets create "$SUBNET" --network="$VPC" --region="$REGION" \
  --range=10.30.0.0/20 \
  --secondary-range=pods=10.64.0.0/14,services=10.68.0.0/20 \
  --enable-private-ip-google-access \
  --enable-flow-logs --logging-aggregation-interval=interval-30-sec --logging-flow-sampling=0.5

gcloud compute networks subnets describe "$SUBNET" --region="$REGION" \
  --format='yaml(ipCidrRange, secondaryIpRanges, privateIpGoogleAccess, logConfig.enable)'
gcloud compute routes list --filter="network~$VPC" --format='table(name, destRange, nextHopGateway)'
```

경로 목록에 `0.0.0.0/0 → default-internet-gateway`가 자동으로 있습니다. AWS처럼 인터넷 게이트웨이를 따로 만들 필요가 없지만, **외부 IP가 없는 VM은 이 경로가 있어도 나갈 수 없습니다** → Cloud NAT가 필요합니다.

### LAB 2-2. 방화벽 규칙

<!-- lab: paid tier=cloud -->
```bash
gcloud compute firewall-rules create "$PREFIX-allow-internal" --network="$VPC" \
  --direction=INGRESS --action=ALLOW --rules=tcp,udp,icmp --source-ranges=10.0.0.0/8
gcloud compute firewall-rules create "$PREFIX-allow-iap-ssh" --network="$VPC" \
  --direction=INGRESS --action=ALLOW --rules=tcp:22 --source-ranges=35.235.240.0/20 \
  --enable-logging
gcloud compute firewall-rules list --filter="network~$VPC" \
  --format='table(name, direction, sourceRanges.list(), allowed[].map().firewall_rule().list(), targetTags.list())'
```

`35.235.240.0/20`은 IAP TCP 전달의 출발 대역입니다. 외부 IP 없이 `gcloud compute ssh --tunnel-through-iap`로 접속할 때 씁니다. 방화벽은 **VPC 전체(모든 리전)**에 적용됩니다.

### LAB 2-3. Cloud Router와 Cloud NAT

<!-- lab: paid tier=cloud -->
```bash
gcloud compute routers create "$PREFIX-router" --network="$VPC" --region="$REGION"
gcloud compute routers nats create "$PREFIX-nat" --router="$PREFIX-router" --region="$REGION" \
  --auto-allocate-nat-external-ips --nat-all-subnet-ip-ranges \
  --enable-logging --log-filter=ERRORS_ONLY
gcloud compute routers nats describe "$PREFIX-nat" --router="$PREFIX-router" --region="$REGION" \
  --format='yaml(natIpAllocateOption, sourceSubnetworkIpRangesToNat, minPortsPerVm, logConfig)'
```

`minPortsPerVm`(기본 64)은 VM 하나가 같은 목적지로 동시에 열 수 있는 연결 수와 관련됩니다. 많은 파드가 외부 API를 부르면 포트 고갈(`OUT_OF_RESOURCES` 로그)이 납니다.

### LAB 2-4. 연결 확인: 외부 IP 없는 VM이 NAT로 나가는지 (선택, e2-micro)

<!-- lab: paid tier=cloud -->
```bash
gcloud compute instances create "$PREFIX-probe" --zone="$ZONE" --machine-type=e2-micro \
  --subnet="$SUBNET" --no-address --labels="$LABELS" \
  --image-family=debian-12 --image-project=debian-cloud
sleep 30
gcloud compute ssh "$PREFIX-probe" --zone="$ZONE" --tunnel-through-iap \
  --command='curl -s https://checkip.amazonaws.com'      # NAT의 외부 IP가 출력됨
gcloud compute routers get-status "$PREFIX-router" --region="$REGION" \
  --format='value(result.natStatus[0].autoAllocatedNatIps)'   # 같은 IP
gcloud compute instances delete "$PREFIX-probe" --zone="$ZONE" --quiet
```

e2-micro는 us-central1·us-west1·us-east1에서 월 1대분 무료(Free Tier)입니다. 다른 리전이면 시간당 약 $0.01입니다.

### LAB 2-5. Flow Logs 보기

<!-- lab: paid tier=cloud -->
```bash
sleep 120
gcloud logging read "resource.type=gce_subnetwork AND logName:\"compute.googleapis.com%2Fvpc_flows\"" \
  --freshness=15m --limit=5 \
  --format='table(timestamp, jsonPayload.connection.src_ip, jsonPayload.connection.dest_ip, jsonPayload.connection.dest_port)'
```

## 4. 정리

03강을 바로 이어서 할 때만 유지하세요. 사용 외부 IP, 네트워크 로그, 남은 VM을 확인하고 다음 순서로 정리합니다.

<!-- lab: paid tier=cloud -->
```bash
gcloud compute routers nats delete "$PREFIX-nat" --router="$PREFIX-router" --region="$REGION" --quiet
gcloud compute routers delete "$PREFIX-router" --region="$REGION" --quiet
gcloud compute firewall-rules delete "$PREFIX-allow-internal" "$PREFIX-allow-iap-ssh" --quiet
gcloud compute networks subnets delete "$SUBNET" --region="$REGION" --quiet
gcloud compute networks delete "$VPC" --quiet
```

## 5. 제약·함정

| 함정 | 설명 |
| --- | --- |
| default 네트워크 | 새 프로젝트에 auto 모드 `default` VPC와 넓은 방화벽 규칙이 있음. 운영은 지우고 커스텀 |
| 서브넷 대역 | 확장(`expand-ip-range`)만 가능, 축소 불가 |
| 보조 대역 크기 | GKE는 노드당 파드 /24를 예약 → /14면 노드 최대 1,024대 |
| 방화벽 우선순위 | 숫자가 작을수록 먼저. 기본 1000 |

## 6. 문제 해결

| 증상 | 확인 |
| --- | --- |
| 외부 IP 없는 VM이 밖으로 못 나감 | Cloud NAT의 대상 서브넷, 라우터 리전 = 서브넷 리전 |
| IAP SSH 실패 | 방화벽 35.235.240.0/20:22, `roles/iap.tunnelResourceAccessor` |
| Flow log가 비어 있음 | 서브넷 `logConfig.enable`, 샘플링 비율, 몇 분 지연 |

## 7. 확인 문제

1. GCP VPC는 전역인데 서브넷은 리전입니다. 서울과 아이오와 서브넷의 VM은 같은 VPC 안에서 사설 IP로 통신할 수 있나요?
2. Cloud NAT 시간 요금이 VM 수에 비례한다는 것은 GKE 노드가 늘어나면 무엇을 뜻하나요?
