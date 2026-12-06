# 매니지드 클라우드 용어 사전 — 쉬운 말로

[매니지드 클라우드 운영](../README.md) › [공통 강의](README.md) › 용어 사전

강의를 읽다 막히는 용어를 찾습니다. "쉬운 말"은 처음 감을 잡기 위한 비유입니다. 클라우드별 이름은 [3사 비교표](comparison.md)에 있습니다.

## 계정·조직

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 책임 공유 모델 | shared responsibility model | 관리인은 건물, 입주자는 집 안 | [00](lessons/00-overview.md) |
| 계정 / 프로젝트 / 구독 | Account / Project / Subscription | 비용과 리소스를 담는 금고 | [00](lessons/00-overview.md) |
| 리소스 그룹 | resource group | Azure에서 같이 만들고 같이 지우는 묶음 | [00](lessons/00-overview.md) |
| 리전 / 가용 영역 | region / availability zone | 도시 / 도시 안의 독립된 건물 | [00](lessons/00-overview.md) |
| 컨트롤 플레인 / 데이터 플레인 | control plane / data plane | 관리 사무소 / 실제 집 | [00](lessons/00-overview.md) |
| 태그 / 라벨 | tag / label | 리소스에 붙이는 이름표 (비용 집계·정리 대상 찾기) | [00](lessons/00-overview.md) |
| API 활성화 / 공급자 등록 | enable API / register resource provider | GCP·Azure에서 서비스 기능 스위치 켜기 | [GCP 00](../gcp/lessons/00-project-guardrails.md) · [Azure 00](../azure/lessons/00-subscription-guardrails.md) |

## IAM

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 주체 | principal | 권한을 받는 주체(사람·그룹·프로그램) | [01](lessons/01-iam.md) |
| 역할 / 정책 | role / policy | 권한(열쇠) 꾸러미 | [01](lessons/01-iam.md) |
| 바인딩 / 역할 할당 | IAM binding / role assignment | 꾸러미를 누구에게, 어느 범위에서 줬나의 기록 | [01](lessons/01-iam.md) |
| 범위 | scope | 권한이 유효한 범위(조직·프로젝트·RG·리소스) | [01](lessons/01-iam.md) |
| 서비스 계정 / 관리 ID | service account / managed identity | 프로그램용 신원. 비밀번호 대신 짧은 토큰 | [01](lessons/01-iam.md) |
| 역할 맡기 / 가장 | AssumeRole / impersonation | 다른 신원의 임시 출입증 받기 | [AWS 01](../aws/lessons/01-iam.md) · [GCP 01](../gcp/lessons/01-iam.md) |
| 워크로드 아이덴티티 페더레이션 | workload identity federation | K8s·CI의 토큰을 클라우드 토큰으로 교환 | [03](lessons/03-kubernetes.md) |
| SCP / Organization Policy / Azure Policy | Service Control Policy / Organization Policy / Azure Policy | 조직 전체에 거는 금지 규칙 | [01](lessons/01-iam.md) |
| Entra ID 역할 vs Azure RBAC | Entra ID roles vs Azure role-based access control | 디렉터리 관리 권한 vs 리소스 관리 권한 | [Azure 01](../azure/lessons/01-iam.md) |

## 네트워크

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| VPC / VNet | Virtual Private Cloud / Virtual Network | 우리 회사 전용 사설망 | [02](lessons/02-network.md) |
| CIDR | Classless Inter-Domain Routing | IP 대역 표기(10.20.0.0/16 = 65,536개) | [02](lessons/02-network.md) |
| 서브넷 | subnet | 사설망을 나눈 구역 | [02](lessons/02-network.md) |
| 라우팅 표 | route table | "이 목적지는 이 출구로" 안내판 | [02](lessons/02-network.md) |
| 인터넷 게이트웨이 | internet gateway | 공인 IP 리소스의 정문 | [02](lessons/02-network.md) |
| NAT 게이트웨이 | NAT gateway | 사설 IP 리소스가 밖으로만 나가게 주소를 바꿔 주는 곳 | [02](lessons/02-network.md) |
| 보안 그룹 / 방화벽 규칙 / NSG | security group / firewall rule / Network Security Group | 포트·출발지 기준 출입 허용 규칙 | [02](lessons/02-network.md) |
| 보조 대역 | secondary IP range | GKE 파드·Service용으로 서브넷에 덧붙인 대역 | [GCP 02](../gcp/lessons/02-network.md) |
| 프라이빗 엔드포인트 | private endpoint | 관리형 서비스를 사설 IP로 부르는 직통선 | [02](lessons/02-network.md) |
| 흐름 로그 | flow log | 허용·거부된 연결 기록 | [02](lessons/02-network.md) |

## 관리형 Kubernetes

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 노드 풀 / 노드 그룹 | node pool / node group | 같은 사양 워커 VM 묶음(ASG·MIG·VMSS) | [03](lessons/03-kubernetes.md) |
| Autopilot / Auto Mode / Automatic | GKE Autopilot / EKS Auto Mode / AKS Automatic | 노드 관리까지 클라우드에 맡기는 모드 | [03](lessons/03-kubernetes.md) |
| 애드온 | add-on | CNI·DNS·CSI 등 클라우드가 버전 관리하는 구성 요소 | [03](lessons/03-kubernetes.md) |
| 릴리스 채널 / 자동 업그레이드 채널 | release channel / auto-upgrade channel | 새 버전을 얼마나 빨리 받을지 | [03](lessons/03-kubernetes.md) |
| 유지보수 창 | maintenance window | 자동 작업이 일어나도 되는 시간대 | [03](lessons/03-kubernetes.md) |
| 서지 업그레이드 | surge upgrade | 새 노드를 먼저 띄우고 옛 노드를 비우는 방식 | [03](lessons/03-kubernetes.md) |
| PDB | PodDisruptionBudget | 동시에 몇 개까지 파드를 내려도 되는지 규칙 | [03](lessons/03-kubernetes.md) |
| 버전 차이 정책 | version skew policy | kubelet은 API 서버보다 최대 3 minor 뒤처질 수 있음 | [03](lessons/03-kubernetes.md) |
| 연장 지원 | extended support | 표준 지원이 끝난 버전을 비싸게 더 쓰는 기간 | [03](lessons/03-kubernetes.md) |
| 노드 리소스 그룹 | `MC_*` | AKS 노드 VM·디스크가 사는 별도 RG | [Azure 03](../azure/lessons/03-aks.md) |

## 관리형 DB

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 자동 백업 | automated backup | 매일 사진 + 사이 구간 녹화(WAL) | [04](lessons/04-database.md) |
| 수동 스냅샷 | manual snapshot | 직접 찍은 기념사진(인스턴스를 지워도 남음) | [04](lessons/04-database.md) |
| 특정 시점 복구(PITR) | Point-In-Time Recovery | 보존 기간 안의 특정 초로 되감은 **새 인스턴스** | [04](lessons/04-database.md) |
| 고가용성(HA) | High Availability | 다른 존의 대기 서버로 자동 교대 | [04](lessons/04-database.md) |
| 읽기 복제본 | read replica | 비동기 사본(자동 교대 아님) | [04](lessons/04-database.md) |
| 장애 조치 | failover | 대기 서버로 교대, 연결은 잠깐 끊김 | [04](lessons/04-database.md) |
| 파라미터 그룹 / 플래그 | parameter group / database flags | DB 설정 파일을 API로 바꾸는 방법 | [04](lessons/04-database.md) |
| 버스트 가능 / 공유 코어 | burstable / shared-core | 평소엔 적게, 잠깐 많이 쓰는 저가형 크기 | [04](lessons/04-database.md) |

## 모니터링·로깅

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 지표 | metric | 시간별 숫자 기록 | [05](lessons/05-observability.md) |
| 로그 | log | 사건 문장 기록 | [05](lessons/05-observability.md) |
| 감사 로그 | audit log | 누가 어떤 API를 불렀나(CloudTrail·Audit Logs·Activity log) | [05](lessons/05-observability.md) |
| 경보 / 알림 정책 | alarm / alerting policy | 조건을 넘으면 상태를 바꾸고 알림 | [05](lessons/05-observability.md) |
| 알림 경로 | notification channel | SNS 토픽·알림 채널·Action group | [05](lessons/05-observability.md) |
| 진단 설정 | diagnostic settings | Azure 리소스 로그를 저장소로 보내는 스위치 | [Azure 05](../azure/lessons/05-monitor.md) |
| 로그 기반 지표 | log-based metric | 로그 줄 수를 숫자 지표로 바꾼 것 | [GCP 05](../gcp/lessons/05-observability.md) |
| KQL | Kusto Query Language | Azure 로그 검색 언어 | [Azure 05](../azure/lessons/05-monitor.md) |

## 비용

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 온디맨드 | on-demand | 미터기 요금 | [06](lessons/06-cost.md) |
| 약정 할인 | commitment discount | 1~3년 정기권 | [06](lessons/06-cost.md) |
| 스팟 / 선점형 | Spot / Preemptible | 회수될 수 있는 빈 좌석 할인 | [06](lessons/06-cost.md) |
| 비용 할당 태그 | cost allocation tag | 청구서에서 태그별로 나눠 보기 (AWS는 활성화 필요) | [AWS 06](../aws/lessons/06-cost.md) |
| 예산 | budget | 금액 임계값 알림 (멈추지 않음) | [00](lessons/00-overview.md) |
| 이상 탐지 | anomaly detection | 평소와 다른 지출 자동 감지 | [06](lessons/06-cost.md) |
| 고아 리소스 | orphaned resource | 주인이 사라졌는데 남아 과금되는 디스크·IP·스냅샷 | [06](lessons/06-cost.md) |
| 할당 해제 | deallocate | Azure VM의 컴퓨트 과금을 멈추는 진짜 "끄기" | [Azure 06](../azure/lessons/06-cost.md) |

## 장애 대응

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 맞춤 상태 | Personal/Resource Health | 내 리소스가 클라우드 장애 영향을 받는지 | [07](lessons/07-incident-response.md) |
| 할당량 | quota | 리전별 생성 상한 | [07](lessons/07-incident-response.md) |
| 용량 부족 | insufficient capacity | 할당량은 남았지만 그 존에 재고 없음 | [07](lessons/07-incident-response.md) |
| RTO / RPO | Recovery Time Objective / Recovery Point Objective | 복구까지 시간 / 잃어도 되는 데이터 양 | [07](lessons/07-incident-response.md) |
| 노드 자동 복구 | node auto-repair | 고장 난 노드를 클라우드가 재부팅·교체 | [07](lessons/07-incident-response.md) |
| 런북 | runbook | 증상별 비상 매뉴얼 | [07](lessons/07-incident-response.md) |
