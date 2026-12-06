# 공통 강의 — 세 클라우드를 같은 개념 축으로

[전체 지도](../../STUDY_GUIDE.md) › [매니지드 클라우드 운영](../README.md) › 공통 강의

> 공통 강의에서 **개념·구조·동작 흐름·3사 차이**를 배우고, 각 강의 끝의 링크로 원하는 클라우드 LAB에 들어갑니다. 한 클라우드를 끝까지 한 뒤 다른 클라우드의 같은 번호 LAB을 하면 차이가 잘 보입니다.

각 강의는 OpenStack 딥다이브와 같은 순서입니다. **쉬운 말 표 → 구조 다이어그램 → 동작 흐름 → 운영 작업 → 3사 차이 → LAB 링크(비용 포함) → 제약 → 문제 해결 → 확인 문제.**

## 강의

| 강의 | 운영 축 | 핵심 질문 | LAB |
| --- | --- | --- | --- |
| [00](lessons/00-overview.md) | 계정·가드레일 | 어디에 만들고, 비용 폭주를 어떻게 알아채나 | [AWS](../aws/lessons/00-account-guardrails.md) · [GCP](../gcp/lessons/00-project-guardrails.md) · [Azure](../azure/lessons/00-subscription-guardrails.md) |
| [01](lessons/01-iam.md) | IAM | 누가 무엇을 어디에 할 수 있나 | [AWS](../aws/lessons/01-iam.md) · [GCP](../gcp/lessons/01-iam.md) · [Azure](../azure/lessons/01-iam.md) |
| [02](lessons/02-network.md) | 네트워크 | 어디서 어디로 통신하나 | [AWS](../aws/lessons/02-network.md) · [GCP](../gcp/lessons/02-network.md) · [Azure](../azure/lessons/02-network.md) |
| [03](lessons/03-kubernetes.md) | 관리형 Kubernetes | 클러스터를 어떻게 만들고 올리나 | [EKS](../aws/lessons/03-eks.md) · [GKE](../gcp/lessons/03-gke.md) · [AKS](../azure/lessons/03-aks.md) |
| [04](lessons/04-database.md) | 관리형 DB | 백업·복구·장애 조치를 어떻게 하나 | [RDS](../aws/lessons/04-rds.md) · [Cloud SQL](../gcp/lessons/04-cloud-sql.md) · [Azure PostgreSQL](../azure/lessons/04-postgresql.md) |
| [05](lessons/05-observability.md) | 모니터링·로깅 | 무엇을 보고 언제 깨우나 | [CloudWatch](../aws/lessons/05-cloudwatch.md) · [Cloud Monitoring](../gcp/lessons/05-observability.md) · [Azure Monitor](../azure/lessons/05-monitor.md) |
| [06](lessons/06-cost.md) | 비용 관리 | 돈이 어디로 새나 | [AWS](../aws/lessons/06-cost.md) · [GCP](../gcp/lessons/06-cost.md) · [Azure](../azure/lessons/06-cost.md) |
| [07](lessons/07-incident-response.md) | 장애 대응 | 깨졌을 때 무엇부터 보나 | [AWS](../aws/lessons/07-incident-drills.md) · [GCP](../gcp/lessons/07-incident-drills.md) · [Azure](../azure/lessons/07-incident-drills.md) |

## 자료

| 문서 | 내용 |
| --- | --- |
| [리소스 대응표](service-map/README.md) | 실제 사용 AWS 서비스(●● 많이 씀·● 씀) 9개 분류 + 다계정 구성과 GCP·Azure 대응(기반·제약·사용 사례·요금) |
| [3사 비교표](comparison.md) | 축별로 이름·경계·동작 차이를 한 표에 |
| [실습 비용 총정리](cost.md) | 강의별 과금 리소스·단가·무료 혜택·공식 요금 링크, 정리 체크리스트 |
| [용어 사전](glossary.md) | 쉬운 말 풀이와 강의 링크 |
| [CLI 문법 검사 스크립트](labs/check_cli.py) | 클라우드 계정 없이 강의의 aws·gcloud·az 명령 이름·옵션을 검사 |
