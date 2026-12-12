# 02 트래픽 진입·DNS·엣지 — ELB(ALB·NLB) · 가중치 DNS 전환 · CloudFront · Route 53 공개 영역

HTTP 경로에 따라 요청을 나눌지, TCP 연결을 그대로 전달할지에 따라 필요한 로드 밸런서가 달라집니다. 새 서비스로 접속 경로를 바꾸는 방법도 비교합니다.

[← 01 네트워크](01-network.md) · [대응표 목록](README.md) · [다음: 03 컴퓨트·컨테이너 →](03-compute-serverless.md)

●● 많이 씀 · ● 씀 · 표시 없음 = 비교용 참고

**운영에서 쓰는 방식:** 내부 서비스 앞에 internal ALB(HTTP 라우팅)와 internal NLB(TCP, 고정 IP)를 둡니다. NLB는 K8s 노드의 NodePort를 인스턴스 대상으로 받거나, ALB를 대상(`alb` 타입 대상 그룹)으로 받습니다. 경로를 바꿀 때(예: NLB→ALB 체인에서 ALB 직결로, 옛 클러스터에서 새 클러스터로)는 Route 53 가중치 레코드로 0→10→50→100%처럼 단계적으로 옮기고, 문제가 생기면 가중치를 되돌립니다.

**그림 2-1. 논리 구조: 가중치 DNS로 옛 경로와 새 경로에 트래픽 나누기**

```mermaid
flowchart LR
    C["클라이언트(다른 VPC·사내망)"]
    DNS["Route 53 사설 영역<br/>app.internal 가중치 90/10"]
    subgraph Old["옛 경로"]
        NLB["internal NLB<br/>고정 IP, TCP"] --> ALB1["internal ALB<br/>HTTP 라우팅"] --> T1["대상(파드·인스턴스)"]
    end
    subgraph New["새 경로"]
        ALB2["internal ALB"] --> T2["대상"]
    end
    C --> DNS
    DNS -- "90" --> NLB
    DNS -- "10" --> ALB2
```

<a id="alb"></a>

## ●● internal ALB (L7)

| | AWS ALB | GCP 내부 애플리케이션 로드 밸런서 | Azure Application Gateway(사설) |
| --- | --- | --- | --- |
| 기반 | L7 프록시. 리스너 → 규칙(호스트·경로·헤더) → 대상 그룹(인스턴스·IP·Lambda). AZ마다 노드가 생기고 **IP가 바뀜**(DNS 이름으로 접근) | Envoy 기반 관리형 프록시. **프록시 전용 서브넷**이 필요. 전달 규칙에 **고정 내부 IP** | 리전 L7 게이트웨이. 전용 서브넷, 사설 프런트엔드 IP 고정. WAF 통합 |
| 제약 | 고정 IP 없음, TCP/UDP 불가. 규칙 100개(기본), 대상 그룹당 대상 1,000개 | 프록시 전용 서브넷 크기가 확장 한도를 정함(/23 권장). 리전 단위(교차 리전은 별도 유형) | v2는 전용 서브넷(/24 권장), 생성·변경이 느림(수 분). 2026년 기준 사설 전용 배포 지원 |
| 사용 사례 | 마이크로서비스 경로 라우팅, AWS Load Balancer Controller로 Ingress | GKE Gateway API의 내부 게이트웨이 | AKS의 Application Gateway for Containers, 내부 웹 앱 |
| 요금 | **$0.0225/시간 + LCU $0.008/시간** (us-east-1) | 전달 규칙 시간 요금 + 처리 GB | 고정 시간 요금 + 용량 단위 |
| 공식 문서 | [ALB](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/introduction.html) · [요금](https://aws.amazon.com/elasticloadbalancing/pricing/) | [내부 ALB](https://cloud.google.com/load-balancing/docs/l7-internal) | [Application Gateway](https://learn.microsoft.com/azure/application-gateway/overview) |

<a id="nlb"></a>

## ●● internal NLB (L4)

| | AWS NLB | GCP 내부 패스스루 NLB | Azure Load Balancer(내부) |
| --- | --- | --- | --- |
| 기반 | L4. AZ마다 **고정 사설 IP**. 대상 유형: `instance`(노드 포트로 전달), `ip`(파드 IP 직접), `alb`. 클라이언트 IP 보존(instance 대상 기본) | 프록시 없이 패킷을 백엔드 VM에 그대로 전달(Andromeda). 고정 내부 IP, 클라이언트 IP 그대로 | 해시 기반 L4 분산, 프런트엔드 사설 IP 고정. HA 포트 규칙으로 NVA 앞단 |
| 제약 | 생성할 때 SG를 안 붙이면 나중에 붙일 수 없음. 같은 서브넷 내 클라이언트가 자기 자신으로 돌아오는 헤어핀 문제(IP 보존 시) | 백엔드는 같은 리전의 VM·인스턴스 그룹·NEG | Standard SKU는 기본 차단(NSG로 허용 필요). Basic SKU는 2025-09 폐기 |
| 사용 사례 | NodePort 앞 TCP 진입점, 사내망에 **고정 IP를 방화벽에 등록**해야 할 때, PrivateLink 서비스 앞단 | GKE 내부 LoadBalancer Service | AKS 내부 LoadBalancer Service |
| 요금 | **$0.0225/시간 + NLCU $0.006/시간** | 전달 규칙 시간 요금 + 처리 GB | Standard: 규칙 수·처리 GB 기준 |
| 공식 문서 | [NLB 대상 그룹](https://docs.aws.amazon.com/elasticloadbalancing/latest/network/load-balancer-target-groups.html) | [내부 패스스루 NLB](https://cloud.google.com/load-balancing/docs/internal) | [Azure Load Balancer](https://learn.microsoft.com/azure/load-balancer/load-balancer-overview) |

### NodePort 대상과 IP 대상

| 방식 | 경로 | 장점 | 단점 |
| --- | --- | --- | --- |
| instance 대상 + NodePort | NLB → 노드:30000번대 포트 → kube-proxy → 파드 | 노드 수만큼만 등록, 단순 | 한 번 더 홉, 다른 노드로 튈 수 있음(`externalTrafficPolicy: Local`로 줄임), 노드 그룹 교체 때 대상 갱신 필요 |
| ip 대상 | NLB → 파드 IP | 홉 감소, 파드 단위 헬스 체크 | AWS Load Balancer Controller 필요, 파드 수만큼 대상 |

<a id="nlb-alb"></a>

## ●● NLB → ALB 연결

| | AWS (`alb` 타입 대상 그룹) | GCP | Azure |
| --- | --- | --- | --- |
| 왜 쓰나 | ALB는 IP가 바뀌므로, **고정 IP·TCP 진입점·PrivateLink**가 필요한데 L7 라우팅도 필요할 때 NLB를 앞에 둠 | 내부 ALB가 고정 IP를 가지므로 **필요 없음** | Application Gateway 사설 IP가 고정이므로 **필요 없음** |
| 기반 | NLB TCP 리스너 → `alb` 대상 그룹(TCP) → ALB 리스너. NLB가 ALB의 노드 IP 변화를 자동으로 따라감 | — | — |
| 제약 | 같은 계정·같은 VPC. 대상 그룹 프로토콜은 TCP만, **포트는 ALB 리스너 포트와 같아야** 함. 대상 그룹당 ALB 1개, ALB 하나는 NLB 2개까지. 헬스 체크는 HTTP/HTTPS. 대상 그룹 속성 변경 불가. 등록된 ALB는 삭제 불가(먼저 해제). NLB↔ALB 구간은 IPv4 | — | — |
| 사용 사례 | 사내 방화벽에 고정 IP로 등록 + 경로 라우팅, 다른 VPC에 PrivateLink로 노출 | — | — |
| 요금 | NLB + ALB 둘 다 시간 요금 | — | — |
| 공식 문서 | [ALB를 NLB 대상으로](https://docs.aws.amazon.com/elasticloadbalancing/latest/network/application-load-balancer-target.html) | [내부 ALB IP 주소](https://cloud.google.com/load-balancing/docs/l7-internal) | [App Gateway 프런트엔드](https://learn.microsoft.com/azure/application-gateway/configuration-frontend-ip) |

LAB: [AWS 10 internal ALB·NLB 체인](../../aws/lessons/10-nlb-alb.md)

<a id="weighted-dns"></a>

## ● 가중치 DNS로 단계적 전환

| | AWS Route 53 가중치 레코드 | GCP Cloud DNS 가중치 라운드 로빈 | Azure |
| --- | --- | --- | --- |
| 기반 | 같은 이름·유형 레코드 여러 개에 `SetIdentifier`와 `Weight`(0~255). 응답 확률 = 가중치/합계. **사설 호스팅 영역도 지원**. 별칭(alias) 레코드면 `EvaluateTargetHealth`로 비정상 ALB·NLB 제외 | 레코드 세트에 WRR 라우팅 정책(가중치 0~1000). **사설 영역 지원**, 사설 영역에서는 내부 LB 헬스 체크와 연동 | **사설 DNS는 정적 응답만**(가중치 없음). Traffic Manager 가중치는 공개 DNS·외부 엔드포인트용 |
| 제약 | 리졸버가 TTL 동안 캐시하므로 전환이 **TTL만큼 늦게** 반영되고, 클라이언트 수가 적으면 비율이 들쭉날쭉. Route 53 헬스 체커는 인터넷에서 오므로 **사설 IP를 직접 검사할 수 없음**(별칭의 대상 헬스나 CloudWatch 경보 기반 헬스 체크 사용). 커넥션을 오래 유지하는 클라이언트는 DNS를 다시 안 봄 | WRR과 지리 정책을 섞을 수 없음. 헬스 체크는 A/AAAA만 | 내부 단계 전환은 L7에서: Application Gateway 재작성, 서비스 메시·Ingress 카나리 가중치 |
| 사용 사례 | NLB 체인 → ALB 직결 교체, 클러스터 이관, 리전 이관을 되돌릴 수 있게 | 내부 서비스 이관, 리전 간 장애 조치 | 공개 서비스는 Traffic Manager·Front Door 가중치, 내부는 메시 |
| 요금 | 호스팅 영역 **월 $0.50**(생성 12시간 안에 지우면 무과금), 표준 쿼리 백만 건당 $0.40, 별칭 → AWS 리소스 쿼리 무료 | 관리 영역 월 요금 + 쿼리 요금 | Traffic Manager: 백만 쿼리당 + 엔드포인트 헬스 체크 월 요금 |
| 공식 문서 | [가중치 라우팅](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/routing-policy-weighted.html) · [요금](https://aws.amazon.com/route53/pricing/) | [라우팅 정책](https://cloud.google.com/dns/docs/routing-policies-overview) | [Azure DNS FAQ](https://learn.microsoft.com/azure/dns/dns-faq) · [Traffic Manager 가중치](https://learn.microsoft.com/azure/traffic-manager/traffic-manager-configure-weighted-routing-method) |

### 전환 절차 (공통)

1. 새 경로를 만들고 가중치 **0**으로 레코드를 미리 추가 → 이름 해석에 변화 없음.
2. TTL을 짧게(예: 60초 → 5~30초) 낮추고 **기존 TTL만큼 기다림**.
3. 10% → 지표(오류율·지연) 확인 → 50% → 100%. 단계마다 최소 TTL × 몇 배 관찰.
4. 문제가 생기면 새 경로 가중치를 0으로 되돌림(롤백도 TTL만큼 걸림).
5. 옛 경로 가중치 0으로 며칠 둔 뒤, 접속이 0인지 LB 지표로 확인하고 삭제.

LAB: [AWS 11 가중치 DNS 단계 전환](../../aws/lessons/11-weighted-dns-cutover.md) (Cloud DNS WRR·Traffic Manager 대응 명령 포함)

<a id="cdn"></a>

## ●● CloudFront

| | AWS CloudFront | GCP Cloud CDN | Azure Front Door |
| --- | --- | --- | --- |
| 기반 | 배포(distribution) → 오리진(S3·ALB·임의 HTTP) + **캐시 동작**(경로 패턴별 캐시·오리진 요청 정책). 엣지 로케이션 수백 곳. S3 오리진은 OAC로 버킷을 비공개 유지. CloudFront Functions·Lambda@Edge, 사설 오리진(VPC 오리진) | 전역 외부 ALB의 백엔드에서 Cloud CDN을 켬, 캐시 모드, 서명 URL | 전역 L7 진입점 + CDN + WAF, 오리진 그룹·우선순위·가중치 |
| 제약 | 설정 변경 전파 수 분. 무효화(invalidation) 경로 월 1,000개 무료 후 과금. ACM 인증서는 **us-east-1**에 있어야 함. 캐시 키 설계를 잘못하면 적중률 저하 | 외부 ALB 필수 | 티어(Standard·Premium)별 WAF·Private Link 차이 |
| 사용 사례 | 정적 자산·SPA, API 앞단 TLS·WAF·DDoS, 로그는 S3로 | 동일 | 동일 |
| 요금 | 송신 GB당(북미 첫 10TB $0.085), 요청 1만 건당. 정액 요금제(무료·Pro 등)도 선택 가능 | 캐시 송신·채우기 GB당 | 기본 월 요금 + 송신·요청 |
| 공식 문서 | [CloudFront](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/Introduction.html) · [요금](https://aws.amazon.com/cloudfront/pricing/) | [Cloud CDN](https://cloud.google.com/cdn/docs/overview) | [Front Door](https://learn.microsoft.com/azure/frontdoor/front-door-overview) |

<a id="public-dns"></a>

## ● Route 53 공개 영역

| | AWS Route 53 | GCP Cloud DNS | Azure DNS |
| --- | --- | --- | --- |
| 기반 | 호스팅 영역 + 레코드. 라우팅 정책: 단순·가중치·지연 시간·장애 조치·지리·다중 값. **별칭 레코드**로 ALB·CloudFront·S3 웹사이트를 영역 꼭대기(apex)에도 연결. 헬스 체크 | 관리 영역, 라우팅 정책(WRR·지리·장애 조치), DNSSEC | 영역 + 레코드, 별칭 레코드(Azure 리소스), 트래픽 라우팅은 Traffic Manager |
| 제약 | 헬스 체커는 인터넷에서 오므로 공개 엔드포인트만 직접 검사. 레코드 변경 전파 60초 이내 | — | 영역 자체는 정적 응답(가중치는 Traffic Manager) |
| 사용 사례 | 서비스 도메인, 가중치로 블루/그린, 장애 조치로 DR 리전 | 동일 | 동일 |
| 요금 | 영역 월 $0.50, 쿼리 백만 건당 $0.40, 헬스 체크 월 $0.50~ | 영역 월 요금 + 쿼리 | 영역 월 요금 + 쿼리 |
| 공식 문서 | [라우팅 정책](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/routing-policy.html) | [Cloud DNS](https://cloud.google.com/dns/docs/overview) | [Azure DNS](https://learn.microsoft.com/azure/dns/dns-overview) |

사설 영역 가중치 전환은 [02 트래픽·DNS](02-traffic-dns.md#weighted-dns)와 [AWS 11 LAB](../../aws/lessons/11-weighted-dns-cutover.md)에 있습니다.

<a id="global-accelerator"></a>

## Global Accelerator

| | AWS Global Accelerator | GCP 전역 외부 ALB·프록시 NLB | Azure Front Door·교차 리전 LB |
| --- | --- | --- | --- |
| 기반 | 고정 **애니캐스트 IP 2개** → AWS 백본으로 가장 가까운 리전의 ALB·NLB·EC2로. 엔드포인트 가중치·트래픽 다이얼 | 전역 LB 자체가 애니캐스트 IP | 교차 리전 LB(전역 계층, L4) |
| 제약 | 시간 요금 + 프리미엄 데이터 전송 | — | — |
| 사용 사례 | 고정 IP를 고객 방화벽에 등록, 게임·TCP/UDP, 리전 장애 조치 | 동일 | 동일 |
| 공식 문서 | [Global Accelerator](https://docs.aws.amazon.com/global-accelerator/latest/dg/what-is-global-accelerator.html) | [LB 개요](https://cloud.google.com/load-balancing/docs/load-balancing-overview) | [교차 리전 LB](https://learn.microsoft.com/azure/load-balancer/cross-region-overview) |

## 확인 문제

1. CloudFront 뒤 S3 버킷을 공개하지 않고 제공하려면 무엇을 쓰나요?
2. GCP나 Azure로 옮길 때 NLB→ALB 구성을 그대로 재현하지 않아도 되는 이유는?
3. 가중치를 10%로 바꿨는데 5분 동안 새 경로로 요청이 하나도 안 갑니다. 의심할 것 두 가지는?
4. instance 대상 NodePort 방식에서 노드 그룹을 교체할 때 대상 그룹에 생기는 일은?
