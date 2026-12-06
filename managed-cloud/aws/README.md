# AWS — 매니지드 서비스 운영 LAB

[전체 지도](../../STUDY_GUIDE.md) › [매니지드 클라우드 운영](../README.md) › AWS

> 개념은 [공통 강의](../shared/README.md)에서, 손은 여기서 움직입니다. 각 강의 위쪽의 "공통 강의" 링크로 개념 강의와 오갈 수 있습니다.

AWS CLI(`aws`)와 `eksctl`, `kubectl`만으로 **계정 가드레일 → IAM → VPC → EKS → RDS → CloudWatch → 비용 → 장애 훈련**을 순서대로 실습합니다. 02에서 만든 VPC를 03(EKS)·04(RDS)가 이어서 쓰고, 07에서 03·04 리소스로 장애를 일으킨 뒤 정리 스크립트로 전부 지웁니다.

## 시작하기

| 순서 | 문서 | 내용 |
| --- | --- | --- |
| ① | [환경 준비](environment.md) | CLI·eksctl·kubectl 설치, SSO 로그인 |
| ② | [00 계정·예산·태그](lessons/00-account-guardrails.md) | **예산 알림을 먼저** 만듦 |
| 참고 | [labs/env.sh](labs/env.sh) | 모든 강의가 `source`하는 공통 변수·함수(`tagspec`, `lab_save`, `lab_resources`) |
| 참고 | [labs/cleanup.sh](labs/cleanup.sh) | 코스 전체 리소스 정리 |

## 강의

| 강의 | 서비스 | 실습 내용 | 1시간 비용(us-east-1) |
| --- | --- | --- | --- |
| [00](lessons/00-account-guardrails.md) | STS·Budgets·태그 | 신원 확인, 월 $10 예산 알림, 태그 붙은 첫 리소스 | 0원 |
| [01](lessons/01-iam.md) | IAM·STS·CloudTrail | 읽기 전용 역할 위임, 거부 원인 찾기, 장기 키 점검 | 0원 |
| [02](lessons/02-network.md) | VPC·NAT·SG·Flow Logs | 2 AZ 공인/사설 서브넷, NAT, DB용 SG | 약 $0.05 (NAT) |
| [03](lessons/03-eks.md) | EKS·eksctl | 관리형 노드 그룹, 노드 수 조정, Pod Identity, control plane 업그레이드 | 약 $0.24 |
| [04](lessons/04-rds.md) | RDS PostgreSQL | 생성, 테이블 DROP 후 PITR 복원, 스냅샷, 재시작 | 약 $0.03 (+복원본) |
| [05](lessons/05-cloudwatch.md) | CloudWatch·SNS·CloudTrail | CPU 경보→이메일, Logs Insights, 감사 기록 | 수 센트 |
| [06](lessons/06-cost.md) | Cost Explorer·요금 파일 | 서비스·사용 유형별 비용, 태그 활성화, 고아 리소스 | 약 $0.05 (API) |
| [07](lessons/07-incident-drills.md) | 종합 | 노드 강제 종료, DB 재시작, 권한 회수, 할당량, 범인 찾기 | 03·04 유지 비용 |

코스 전체를 하루에 몰아서 하면 약 **$2~3**입니다. 무료 플랜 신규 계정은 크레딧($100~200)으로 충당됩니다. 강의별 상세 요금과 근거 링크는 [실습 비용 총정리](../shared/cost.md#aws)에 있습니다.

## 다른 코스와의 연결

| 주제 | 이어지는 곳 |
| --- | --- |
| 같은 리소스를 코드로 | [Terraform](../../provisioning/terraform/README.md) (AWS provider로 02~04를 다시 만들어 보기) |
| GPU 인스턴스 선택·요금·Capacity Blocks | [GPU 용량 계획](../../ai-mlops/gpu-capacity-planning/README.md) |
| GPU 노드·추론 서빙 | [AI 추론](../../ai-inference/README.md)의 [클라우드 GPU 서빙](../../ai-inference/cloud-gpu-serving/README.md) |
| DB 내부 동작 | [PostgreSQL](../../databases/postgresql/README.md) |
| 비밀 관리 | [Vault·OpenBao](../../secrets-management/README.md) |

## 검증 범위

강의의 `aws`·`eksctl`·`kubectl` 명령은 저장소에서 **실제 AWS 계정으로 실행하지 않았습니다.** `aws` 명령은 AWS CLI 1.46(botocore 1.43)으로 서비스·하위 명령·파라미터 이름을 오프라인 파싱 검사했습니다([검사 스크립트](../shared/labs/check_cli.py)). 요금은 2026-12-06 기준 AWS 공개 요금 파일과 요금 페이지에서 확인했습니다.
