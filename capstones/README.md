# 실전 프로젝트

[전체 학습 지도](../STUDY_GUIDE.md) · [장애 진단](../operations/README.md) · [보고서 양식](../foundations/templates/README.md)

주문은 한 건인데 창고에서 배송 요청을 두 번 받았습니다. 주문을 저장한 곳과 전달한 곳, 집계한 곳에는 각각 몇 건이 남아 있을까요? [데이터 파이프라인 프로젝트](data-pipeline-pg-kafka-ch.md)에서는 같은 주문 번호가 어디에서 다시 나타나는지 끝까지 따라갑니다.

## 가상 서점의 세 프로젝트를 이어서 해 보기

[① 서비스 신청](developer-platform.md) → [② 동쪽 시험과 서쪽 배포](multi-cluster-gitops.md) → [③ AI 호출과 정산](enterprise-ai-gateway.md)

**[배포 화면에서 시작](multi-cluster-gitops.md)**해 **자리 부족**을 누르세요. 중형 서비스는 빈자리 한 개로 배포할 수 없어 AI 호출이 0건입니다. 크기만 소형으로 바꾸면 서쪽이 v2가 되고 6점이 청구됩니다. 세 번째 카드를 누르면 같은 조건으로 원장까지 따라갈 수 있습니다.

## 프로젝트 목록

관련 과정의 기본 예제를 마쳤다면 아래에서 한 가지를 골라 약 8주 동안 확장할 수 있습니다. 서점 실습은 세 단계의 기본 동작을 먼저 살펴보고 원하는 부분을 골라 구현하세요.

| 프로젝트 | 먼저 익힐 도구 | 마지막에 답할 질문 |
| --- | --- | --- |
| [데이터 파이프라인](data-pipeline-pg-kafka-ch.md) | [PostgreSQL](../databases/postgresql/README.md) · [Kafka](../streaming/kafka/README.md) · [ClickHouse](../databases/clickhouse/README.md) | 다시 전송한 주문까지 포함해 원본과 집계가 일치할까요? |
| [앱 보안·관측](secure-observable-app.md) | [Supabase](../platforms/supabase/README.md) · [Sentry](../observability/sentry/README.md) | 다른 고객의 정보가 오류 기록에 노출될까요? |
| [Lakehouse 권한·재처리](governed-lakehouse.md) | [Spark](../data-processing/spark/README.md) · [Databricks](../data-processing/databricks/README.md) | 권한 변경 후 다시 처리한 데이터도 같은 접근 규칙을 따를까요? |
| [인프라 재현·복구](reproducible-infrastructure.md) | [Terraform](../provisioning/terraform/README.md) · [Terragrunt](../provisioning/terragrunt/README.md) | 도중에 멈춘 배포를 다시 실행하면 계획한 상태로 돌아올까요? |
| [검색 품질·복구](search-quality-recovery.md) | [OpenSearch](../search/opensearch/README.md) | 복구 후에도 최신 문서가 올바른 순서로 보일까요? |
| [MySQL 트랜잭션 복구](mysql-transaction-recovery.md) | [MySQL](../databases/mysql/README.md) | 결제 응답이 끊긴 뒤 재시도하면 돈이 두 번 빠질까요? |
| [비밀 관리·권한 회수](secrets-identity-recovery.md) | [OpenBao](../secrets-management/openbao/README.md) 또는 [Vault](../secrets-management/vault/README.md) | 권한을 회수한 뒤 기존 자격 증명으로 다시 접근할 수 있을까요? |
| [MCP 도구 권한·복구](mcp-tool-boundary-recovery.md) | [MCP](../ai-agents/mcp/README.md) | 도구 호출을 취소하고 재시도하면 같은 작업이 두 번 실행될까요? |
| [NATS 전달·복구](nats-delivery-recovery.md) | [NATS](../streaming/nats/README.md) | 같은 메시지가 두 번 도착해도 주문은 한 번만 처리될까요? |
| [개발자 플랫폼](developer-platform.md) | [개발자 셀프서비스](../platform-engineering/self-service/README.md) · [워크로드 신원과 접근 회수](../identity/workload-identity/README.md) | 서비스 신청을 세 번 처리해도 배포 대상이 하나일까요? |
| [멀티 클러스터 배포](multi-cluster-gitops.md) | [GitOps와 지속적 배포](../platform-engineering/gitops/README.md) · [Kubernetes 운영 심화](../platform-engineering/kubernetes/README.md) | 동쪽 후보가 실패할 때 서쪽 버전을 지킬 수 있을까요? |
| [공용 AI 게이트웨이](enterprise-ai-gateway.md) | [공용 AI 플랫폼 운영](../ai-inference/ai-platform/README.md) · [워크로드 신원과 접근 회수](../identity/workload-identity/README.md) | 권한을 회수한 뒤 새 호출과 이전 청구를 어떻게 나눌까요? |

서비스 네트워킹을 공부한다면 [Envoy·Cilium Gateway API·Istio 비교 프로젝트](../service-network/project/capstone.md)를 확인하세요. 28주 과정의 마지막 2주에 진행합니다.

## 결과를 어떻게 확인하나요?

처음에는 정답을 손으로 확인할 수 있는 작은 입력을 사용하세요. 예를 들어 주문 세 건을 보낸 뒤 한 건을 다시 보내면, 처리 기록은 네 건이어도 최종 주문은 세 건이어야 합니다. 주문 번호를 대조하면 어느 단계에서 중복됐는지 알 수 있습니다.

[실험 방법](../foundations/experiment-method.md)에 따라 조건을 한 번에 하나씩 바꾸고, 장애 전후에 같은 결과가 나왔는지 [보고서 양식](../foundations/templates/README.md)에 기록합니다.
