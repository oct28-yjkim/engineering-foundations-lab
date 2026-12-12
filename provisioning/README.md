# 프로비저닝 — 서버 설정을 파일로 남기기

[전체 지도](../STUDY_GUIDE.md) › 프로비저닝

개발 서버와 똑같은 설정으로 테스트 서버를 만들었습니다. 분명 같은 순서로 눌렀는데 한쪽에서만 앱이 동작합니다. 설정을 파일로 남겼다면 두 파일을 비교해 무엇이 다른지 찾을 수 있었을 겁니다.

[Terraform 첫 실습](terraform/lessons/01-language-values.md)에서는 설정을 적고, 실제로 바꾸기 전에 변경 계획부터 읽습니다. 환경이 여러 개로 늘어 같은 파일을 반복해서 고치게 되면 [Terragrunt](terragrunt/learning-path.md)를 살펴보세요. 가상 서버를 제공하는 쪽의 동작은 [OpenStack](openstack/learning-path.md)에서 다룹니다.

| 경로 | 학습 범위 |
| --- | --- |
| [OpenStack](openstack/README.md) | 28주·14모듈·7강: VM·인증·Nova/Placement·Neutron/OVN·Cinder·Kolla·복구 |
| [Terraform](terraform/README.md) | 7강 딥다이브: HCL·값, 그래프·provider, state·plan, 모듈·lifecycle, 테스트·drift, 배포·복구, 내부 구조 |
| [Terragrunt](terragrunt/README.md) | 7강 딥다이브: unit·include, dependency·큐, cache·backend, stack·필터, hook·run_cmd, 부분 실패, 내부 구조 |
| [실제 CLI 환경](shared/environment.md) | Terraform 1.16.5·Terragrunt 1.1.6, built-in provider만 쓰는 로컬 실습 |
| [Terraform 진단](terraform/operations.md) / [Terragrunt 진단](terragrunt/operations.md) | plan/state·lock·실행 로그·unit별 실패와 회복 검증 |
| [선택 원리 부록](shared/labs/README.md) | graph·plan-policy·state-CAS·변경 영향 범위; 실제 CLI의 대체물 아님 |
| [실전 프로젝트 8주](../capstones/reproducible-infrastructure.md) | 변경 승인·부분 적용·state 소유권·복구·재현성 |

IaC 경로는 Terraform부터 시작하고 Terragrunt가 그 위에 추가하는 실행·설정 경계를 학습합니다. 두 과정은 각각 주 12시간 가정의 약 336시간이며, 순차 56주에 공통 기초와 선택 캡스톤이 자동 포함되지는 않습니다. 이전 제품 트랙의 전체 학습 기간에도 자동 가산하지 않습니다.

**CPU 모형 / 실제 로컬 CLI / 승인된 cloud / 설계만 수행**을 구분합니다. 로컬 state가 정확한 것과 실제 IAM, S3/GCS/Azure backend 잠금, provider API 재시도, 과금 자원 복구가 올바른 것은 별개입니다. Terraform/Terragrunt의 기본 로컬 경로는 cloud 계정·credential·GPU·외부 provider가 필요 없습니다. OpenStack의 실제 LAB은 [별도 클라우드·전용 Linux 환경과 인증](openstack/environment.md)을 준비하며 제공되는 Compose는 없습니다.

Databricks workspace·Kafka·DB·LLM serving 인프라는 선택 확장입니다. 기존 [Spark/Databricks](../data-processing/README.md), [Kafka](../streaming/kafka/README.md), [LLM 논문](../ai-models/llm-paper-lab/README.md)의 서비스 정답·권한 검증을 인프라 `apply` 성공으로 대체하지 않습니다.

OpenStack은 독립 선택 과정이며 첫 4주가 28주에 포함됩니다. [정상 VM·HTTP·볼륨부터](openstack/labs/first-cloud.md) 시작하고, [운영](openstack/operations.md)·[소스](openstack/source-reading.md)로 확장합니다. OS12에서 Terraform과 연결하되 기존 built-in provider 로컬 실습이 OpenStack API 검증을 대신하지 않습니다. 실제 실행 범위는 [검증 기록](openstack/labs/validation.md)에 구분합니다.

## 다른 카테고리와의 연결

| 카테고리 | 연결되는 주제 |
| --- | --- |
| [매니지드 클라우드 운영](../managed-cloud/README.md) | AWS·GCP·Azure 관리형 서비스를 CLI로 운영해 본 뒤 같은 리소스를 Terraform으로 선언 |
| [비밀 관리](../secrets-management/README.md) | provider credential과 state의 비밀 |
| [서비스 네트워킹](../service-network/README.md) | Kubernetes 진입·서비스 메시 |
| [MLOps](../ai-mlops/README.md) | Kubeflow 실행 환경 |
| [실전 프로젝트](../capstones/README.md) | 재현 가능한 인프라 연구 |

[전체 카테고리 지도](../STUDY_GUIDE.md#카테고리-지도)
