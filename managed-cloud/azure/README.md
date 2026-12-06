# Azure — 매니지드 서비스 운영 LAB

[전체 지도](../../STUDY_GUIDE.md) › [매니지드 클라우드 운영](../README.md) › Azure

> 개념은 [공통 강의](../shared/README.md)에서, 손은 여기서 움직입니다. 각 강의 위쪽의 "공통 강의" 링크로 개념 강의와 오갈 수 있습니다.

`az`와 `kubectl`만으로 **구독·리소스 그룹·예산 → Entra ID·RBAC → VNet → AKS → PostgreSQL Flexible Server → Azure Monitor → 비용 → 장애 훈련**을 순서대로 실습합니다. 모든 리소스를 **실습 전용 리소스 그룹**에 만들고, 마지막에 리소스 그룹을 지워 정리합니다.

## 시작하기

| 순서 | 문서 | 내용 |
| --- | --- | --- |
| ① | [환경 준비](environment.md) | az·kubectl 설치, 로그인, 무료 계정 조건 |
| ② | [00 구독·RG·예산](lessons/00-subscription-guardrails.md) | 공급자 등록, 실습 RG, **예산 알림 먼저** |
| 참고 | [labs/env.sh](labs/env.sh) | 모든 강의가 `source`하는 공통 변수·함수(`lab_save`, `lab_resources`) |

## 강의

| 강의 | 서비스 | 실습 내용 | 1시간 비용(미국 동부) |
| --- | --- | --- | --- |
| [00](lessons/00-subscription-guardrails.md) | 구독·공급자·RG·Budgets | 테넌트·구독 확인, 공급자 등록, 월 $10 예산 | 0원 |
| [01](lessons/01-iam.md) | Entra ID·Azure RBAC·관리 ID | RG 범위 Reader 서비스 주체, 관리 ID, Activity log | 0원 |
| [02](lessons/02-network.md) | VNet·NSG·NAT Gateway | 사설 서브넷, NSG 우선순위, NAT, VNet flow log | 약 $0.05 (NAT) |
| [03](lessons/03-aks.md) | AKS Free 티어 | Overlay·NAT 아웃바운드, 오토스케일러, Workload ID, 업그레이드, stop/start | 약 $0.15 |
| [04](lessons/04-postgresql.md) | PostgreSQL Flexible Server | 생성, 테이블 DROP 후 PITR 복원, 파라미터, stop/start | 무료 계정 0원 |
| [05](lessons/05-monitor.md) | Azure Monitor | 진단 설정→Log Analytics, KQL, Metric alert→Action group, Activity log | 0원~수 센트 |
| [06](lessons/06-cost.md) | Cost Management·Advisor | 서비스·RG·태그별 비용, 고아 리소스, Retail Prices API | 0원 |
| [07](lessons/07-incident-drills.md) | 종합 | Resource Health, 노드 정지, DB 재시작, 권한 회수, 할당량, RG 삭제 | 03·04 유지 비용 |

코스 전체를 하루에 하면 약 **$1~2**입니다(무료 계정 $200 크레딧으로 충당). 강의별 상세 요금과 근거 링크는 [실습 비용 총정리](../shared/cost.md#azure)에 있습니다.

## 다른 코스와의 연결

| 주제 | 이어지는 곳 |
| --- | --- |
| 같은 리소스를 코드로 | [Terraform](../../provisioning/terraform/README.md) (azurerm provider) |
| DB 내부 동작 | [PostgreSQL](../../databases/postgresql/README.md) |
| 비밀 관리 | [Vault·OpenBao](../../secrets-management/README.md) (Key Vault와 비교) |

## 검증 범위

강의 명령은 저장소에서 **실제 Azure 구독으로 실행하지 않았습니다.** `az` 명령은 Azure CLI 2.94.0으로 명령·옵션 이름을 오프라인 파싱 검사했습니다([검사 스크립트](../shared/labs/check_cli.py)). `az rest`의 REST 본문, `curl` 호출은 검사 대상이 아닙니다. Azure 요금 페이지는 지역별 가격을 스크립트로 불러와 이 환경에서 숫자를 읽지 못했으므로, 강의의 Azure 단가는 "약"으로 표기하고 [Retail Prices API 조회 명령](lessons/06-cost.md)으로 확인하도록 했습니다.
