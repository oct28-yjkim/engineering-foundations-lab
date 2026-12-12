# AI 에이전트 — 앱·도구 연동

[전체 지도](../STUDY_GUIDE.md) › AI 에이전트

“파란색 신발이 지금 몇 켤레 남았나요?” 마지막 한 켤레가 방금 팔렸다면 모델이 어제 읽은 상품 설명만으로는 답하기 어렵습니다. 지금 재고를 확인할 수 있는 도구가 필요합니다.

[MCP 첫 호출](mcp/lessons/00-overview-first-call.md)에서는 어떤 도구가 있는지 목록을 받고 재고를 조회합니다. 모델을 따로 준비할 필요가 없습니다. 고객과 주문, 상품이 서로 어떻게 연결되는지 컴퓨터가 이해할 수 있게 표현하는 일은 [온톨로지](ontology/learning-path.md)에서 다룹니다. [AI 전체 지도](../ai-models/ai-overview.md)

| 코스 | 기간 | 첫 문서 | 선수·환경 |
| --- | --- | --- | --- |
| [MCP](mcp/README.md) | 28주·14모듈·7강·336시간 | [학습 순서](mcp/learning-path.md) | [환경과 선수 조건](mcp/environment.md) |
| [MCP Gateway & Registry](mcp-gateway-registry/README.md) | 1강·약 15분 | [창고별 재고 조회 도구 구별하기](mcp-gateway-registry/lessons/00-virtual-tools.md) | MCP 첫 호출, Python 3.9 이상 |
| [온톨로지](ontology/README.md) | 강의 8개·약 20시간 | [학습 순서](ontology/learning-path.md) | [LAB 환경](ontology/labs/README.md) (파이썬, Fuseki는 Docker) |
| [RAG 평가](rag-evaluation/README.md) | 1강·약 15분 | [반품 규정과 답변 비교](rag-evaluation/lessons/00-retrieval-and-answer.md) | Python 3.9 이상, 모델 호출 없음 |

[MCP 도구 권한·복구 실전 프로젝트](../capstones/mcp-tool-boundary-recovery.md)

## 다른 카테고리와의 연결

- 온톨로지의 저장소 쪽 비교(속성 그래프)는 [Neo4j](../databases/neo4j/README.md)
- 도구 실행에 쓰는 credential 경계는 [비밀 관리](../secrets-management/README.md)
- 도구 호출의 오류 관측은 [관측](../observability/README.md)
- 모델이 기본 실습에 필요하지 않으며, 모델 원리는 [AI 모델 원리](../ai-models/README.md)에서 다룹니다
