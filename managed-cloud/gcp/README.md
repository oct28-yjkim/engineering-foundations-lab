# GCP — 매니지드 서비스 운영 LAB

<!-- reading:start -->

<a id="read"></a>

## 실습용 프로젝트를 분리하면 어떤 흔적이 남을까?

**What does a separate practice project tell us?**

**해설 / Reading**　입문 / Intro

실습 프로젝트에 서버를 만들고 다른 프로젝트에서 네트워크를 공유받았습니다. 서버 목록만 보면 연결 전체가 어디에 속하는지 알 수 없습니다.

A practice project owns the VM while another project supplies the shared network. A VM list shows only part of the setup.

변경한 자원과 빌려 쓴 자원을 나눠 적으면 장애 범위와 정리할 항목이 달라집니다.

List resources you changed separately from dependencies you used. That clarifies both incident scope and cleanup.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

장애 전후 대상과 복구 시각을 기록하고 실습 자원 정리 근거를 확인한다.

Match affected resources, recovery times and cleanup records.

[과제 자료 / Exercise material](lessons/07-incident-drills.md) · [원리 더 읽기 / Further reading](lessons/00-project-guardrails.md) · [관련 글 / Related · Azure](../azure/README.md#read)

<!-- reading:end -->

---

[전체 지도](../../STUDY_GUIDE.md) › [매니지드 클라우드 운영](../README.md) › GCP

**계정 없이 시작하려면** [운영 심화 08~21강](../gcp-reliability/README.md)을 여세요. Python으로 [배포 중 503](../gcp-reliability/lessons/08-rollout.md), [DB 연결 고갈](../gcp-reliability/lessons/12-connection-pool.md), [중복 주문](../gcp-reliability/lessons/15-retry.md)을 연습합니다. 기존 00~07강의 유료 자원을 유지할 필요가 없습니다.

> 개념은 [공통 강의](../shared/README.md)에서, 손은 여기서 움직입니다. 각 강의 위쪽의 "공통 강의" 링크로 개념 강의와 오갈 수 있습니다.

`gcloud`와 `kubectl`만으로 **실습 프로젝트·예산 → IAM → VPC → GKE → Cloud SQL → Monitoring·Logging → 비용 → 장애 훈련**을 순서대로 실습합니다. 모든 리소스를 **실습 전용 프로젝트** 안에 만들고, 마지막에 프로젝트를 지워 한 번에 정리합니다.

## 시작하기

| 순서 | 문서 | 내용 |
| --- | --- | --- |
| ① | [환경 준비](environment.md) | gcloud·kubectl·인증 플러그인 설치, 로그인 |
| ② | [00 프로젝트·결제·예산](lessons/00-project-guardrails.md) | 실습 프로젝트 생성, **예산 알림 먼저** |
| 참고 | [labs/env.sh](labs/env.sh) | 모든 강의가 `source`하는 공통 변수·함수(`lab_save`, `lab_resources`, `token`) |

## 강의

| 강의 | 서비스 | 실습 내용 | 1시간 비용(us-central1) |
| --- | --- | --- | --- |
| [00](lessons/00-project-guardrails.md) | Projects·Billing·Budgets | 실습 프로젝트, 결제 연결, API 활성화, 월 $10 예산 | 0원 |
| [01](lessons/01-iam.md) | IAM·Policy Troubleshooter | 읽기 전용 SA impersonation, 거부 원인·감사 로그 | 0원 |
| [02](lessons/02-network.md) | VPC·방화벽·Cloud NAT | 커스텀 VPC, GKE용 보조 대역, IAP SSH, NAT 확인 | 사용 IP당 $0.005/시간 및 VM·처리량·로그 요금 |
| [03](lessons/03-gke.md) | GKE Standard | 사설 노드 존 클러스터, 크기 조정, Workload Identity, 업그레이드 | 약 $0.08 (관리 수수료는 크레딧) |
| [04](lessons/04-cloud-sql.md) | Cloud SQL PostgreSQL | 생성, 테이블 DROP 후 PITR 클론, 백업·플래그·재시작 | 약 $0.013 (+클론) |
| [05](lessons/05-observability.md) | Monitoring·Logging | CPU 알림 정책, 로그 기반 지표, 감사 로그 | 0원~수 센트 |
| [06](lessons/06-cost.md) | Asset·Recommender·Catalog API | 고아 리소스, 유휴 추천, 단가 조회, BigQuery 내보내기 | 0원 |
| [07](lessons/07-incident-drills.md) | 종합 | 노드 VM 삭제, DB 재시작, 권한 회수, 할당량, 범인 찾기, 프로젝트 삭제 | 03·04 유지 비용 |

03강의 노드 두 대와 04강의 DB 원본을 함께 2시간 유지하면 고정분은 약 **$0.192**입니다. 복구용 클론, 데이터 처리, 로그와 추가 노드는 별도입니다. [비용 계산 예시](../shared/cost.md#gcp)에서 관리비 크레딧 적용 조건과 정리 항목을 확인하세요.

## 다른 코스와의 연결

| 주제 | 이어지는 곳 |
| --- | --- |
| 같은 리소스를 코드로 | [Terraform](../../provisioning/terraform/README.md) (google provider) |
| DB 내부 동작 | [PostgreSQL](../../databases/postgresql/README.md) |
| 관리형 Kubeflow·GPU | [MLOps](../../ai-mlops/README.md), [AI 추론](../../ai-inference/README.md) |

## LAB 실행과 정리

> **실습 전용 프로젝트를 확인하세요.** 공통 러너의 실행 모드는 강의가 끝나면 기본적으로 `lab_down`을 호출합니다. 이 과정의 정리 함수는 프로젝트 전체를 삭제합니다. 목록만 볼 때는 `--list`를 사용하세요. 로컬 심화 과정의 러너에는 이 함수가 연결되지 않습니다.

강의의 명령 블록에는 모두 비용 표시(`<!-- lab: paid tier=cloud -->`)가 붙어 있어, 공통 러너는 `--include-paid`를 줄 때만 실제 계정에서 실행합니다. 강의끼리 리소스를 이어 쓰므로(예: 02의 네트워크를 03~07이 사용) 강의 단위로 돌릴 때는 `--no-down`으로 정리를 미루고, 코스를 마칠 때 `lab_down`을 한 번 실행합니다.

```bash
python3 scripts/lab_run.py managed-cloud/gcp --list                     # 블록별 실행 계획만(요금 없음)
python3 scripts/lab_run.py managed-cloud/gcp 00 --include-paid --no-down # 00강을 실제 계정에서 실행(요금 발생)
source managed-cloud/gcp/labs/env.sh && lab_down                        # 코스 끝: 실습 프로젝트 삭제
```

`lab_up`은 `gcloud` 로그인과 리전을 확인하고, `lab_check`는 계정 호출 한 묶음이 되는지 봅니다. 계정 없이 명령 문법만 보려면 `python3 managed-cloud/shared/labs/check_cli.py managed-cloud/gcp/lessons`를 실행합니다(가짜 자격 증명으로 CLI가 인자를 해석하는지만 검사). 검증 상태는 페이지 위 배지와 [lab.yaml](labs/lab.yaml)에 있습니다. REST(`curl`) 호출과 `bq`는 문법 검사 대상이 아닙니다. 요금은 2026-12-06 기준 Google Cloud 공식 요금 페이지에서 확인했습니다.
