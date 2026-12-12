# 통합 연구 (캡스톤)

[전체 지도](../STUDY_GUIDE.md) › 통합 연구

주문은 한 건인데 창고에서 배송 요청을 두 번 받았습니다. 주문을 저장한 곳과 전달한 곳, 집계한 곳에는 각각 몇 건이 남아 있을까요? [데이터 흐름 연구](data-pipeline-pg-kafka-ch.md)에서는 같은 주문 번호가 어디에서 다시 나타나는지 끝까지 따라갑니다.

아래 아홉 가지 중 익숙한 도구가 있는 주제를 하나만 골라 보세요. 기본 예제를 마친 뒤 약 8주에 걸쳐 실험을 직접 설계하고 구현하는 선택 과정입니다. 먼저 작은 입력의 정답과 복구 방법을 확인하고, 그다음 여러 도구를 연결합니다.

| 연구 | 선수 코스 | 최종 확인 |
| --- | --- | --- |
| [데이터 흐름 PG → Kafka → CH](data-pipeline-pg-kafka-ch.md) | [PostgreSQL](../databases/postgresql/README.md) · [Kafka](../streaming/kafka/README.md) · [ClickHouse](../databases/clickhouse/README.md) | 원본/sink ID·재처리·복구 |
| [보안·관측 앱](secure-observable-app.md) | [Supabase](../platforms/supabase/README.md) · [Sentry](../observability/sentry/README.md) | tenant 격리·privacy·전체 상태 복원 |
| [Lakehouse](governed-lakehouse.md) | [Spark](../data-processing/spark/README.md) · [Databricks](../data-processing/databricks/README.md) | version·권한·재처리·비용 |
| [재현 가능한 인프라](reproducible-infrastructure.md) | [Terraform](../provisioning/terraform/README.md) · [Terragrunt](../provisioning/terragrunt/README.md) | state 소유권·부분 적용·회복 |
| [검색 품질·복구](search-quality-recovery.md) | [OpenSearch](../search/opensearch/README.md) | relevance·freshness·복원 |
| [MySQL 트랜잭션·복구](mysql-transaction-recovery.md) | [MySQL](../databases/mysql/README.md) | 업무 불변식·복제 지연·복구 |
| [비밀·신원·복구](secrets-identity-recovery.md) | [OpenBao](../secrets-management/openbao/README.md) 또는 [Vault](../secrets-management/vault/README.md) | 회수·키 수명·audit·복원 |
| [MCP 도구 경계·장애](mcp-tool-boundary-recovery.md) | [MCP](../ai-agents/mcp/README.md) | principal 격리·취소·멱등성 |
| [NATS 전달·업무 복구](nats-delivery-recovery.md) | [NATS](../streaming/nats/README.md) | 업무 원장·ACK·quorum |

서비스 네트워킹의 [비교 프로젝트](../service-network/project/capstone.md)는 Envoy·Cilium Gateway API·Istio 28주 과정 안의 마지막 2주라 해당 과정 폴더에 둡니다.

공통 [실험 방법](../foundations/experiment-method.md)과 [보고서 양식](../foundations/templates/README.md)을 사용합니다.
