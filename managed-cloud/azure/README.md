# Azure — 매니지드 서비스 운영 LAB

<!-- reading:start -->

<a id="read"></a>

## 구독과 리소스 그룹은 어떤 정리 단위가 될까?

**What belongs in the cleanup list?**

**해설 / Reading**　입문 / Intro

하나의 구독 안에 공용 네트워크와 하루짜리 실험이 함께 있습니다. 사용 목적과 자원 그룹의 경계가 일치하는지부터 확인합니다.

A subscription holds both a shared network and a one-day experiment. Check whether resource groups follow that boundary.

다른 그룹에 저장된 기록은 실험 태그로만 발견할 수도 있습니다. 그룹과 태그 두 목록의 차이가 확인할 대상입니다.

Logs in another group may surface only through a tag. Investigate the difference between the two lists.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

태그와 그룹 기준으로 비용을 대조하고 정리 대상에서 빠진 자원을 찾는다.

Compare cost by tag and group and find unaccounted resources.

[과제 자료 / Exercise material](lessons/06-cost.md) · [원리 더 읽기 / Further reading](lessons/00-subscription-guardrails.md) · [관련 글 / Related · AWS 운영 심화 / AWS reliability](../aws-reliability/README.md#read)

<!-- reading:end -->

---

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

## LAB 실행과 정리

강의의 명령 블록에는 모두 비용 표시(`<!-- lab: paid tier=cloud -->`)가 붙어 있어, 공통 러너는 `--include-paid`를 줄 때만 실제 계정에서 실행합니다. 강의끼리 리소스를 이어 쓰므로(예: 02의 네트워크를 03~07이 사용) 강의 단위로 돌릴 때는 `--no-down`으로 정리를 미루고, 코스를 마칠 때 `lab_down`을 한 번 실행합니다.

```bash
python3 scripts/lab_run.py managed-cloud/azure --list                     # 블록별 실행 계획만(요금 없음)
python3 scripts/lab_run.py managed-cloud/azure 00 --include-paid --no-down # 00강을 실제 계정에서 실행(요금 발생)
source managed-cloud/azure/labs/env.sh && lab_down                        # 코스 끝: NSG 흐름 로그와 실습 리소스 그룹 삭제
```

`lab_up`은 `az` 로그인과 리전을 확인하고, `lab_check`는 계정 호출 한 묶음이 되는지 봅니다. 계정 없이 명령 문법만 보려면 `python3 managed-cloud/shared/labs/check_cli.py managed-cloud/azure/lessons`를 실행합니다(가짜 자격 증명으로 CLI가 인자를 해석하는지만 검사). 검증 상태는 페이지 위 배지와 [lab.yaml](labs/lab.yaml)에 있습니다. `az rest`의 REST 본문과 `curl` 호출은 문법 검사 대상이 아닙니다. 강의의 Azure 단가는 "약"으로 표기했으니 [Retail Prices API 조회 명령](lessons/06-cost.md)으로 지역별 값을 확인합니다.
