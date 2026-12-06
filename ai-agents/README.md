# AI 에이전트 — 앱·도구 연동

[전체 지도](../STUDY_GUIDE.md) › AI 에이전트

모델을 **앱과 도구에 연결하는 계약**(프로토콜·권한·실행 경계)과, 에이전트가 기대는 **업무 모델(온톨로지)**을 다루는 영역입니다. AI Engineering 3계층 중 애플리케이션 개발 계층에 해당합니다. AI 4개 카테고리 전체는 [AI 전체 지도](../ai-models/ai-overview.md)에 있습니다.

| 코스 | 기간 | 첫 문서 | 선수·환경 |
| --- | --- | --- | --- |
| [MCP](mcp/README.md) | 28주·14모듈·7강·336시간 | [학습 순서](mcp/learning-path.md) | [환경과 선수 조건](mcp/environment.md) |
| [온톨로지](ontology/README.md) | 강의 8개·약 20시간 | [학습 순서](ontology/learning-path.md) | [LAB 환경](ontology/labs/README.md) (파이썬, Fuseki는 Docker) |

통합 연구: [MCP 도구 경계·장애 연구](../capstones/mcp-tool-boundary-recovery.md)

## 다른 카테고리와의 연결

- 온톨로지의 저장소 쪽 비교(속성 그래프)는 [Neo4j](../databases/neo4j/README.md)
- 도구 실행에 쓰는 credential 경계는 [비밀 관리](../secrets-management/README.md)
- 도구 호출의 오류 관측은 [관측](../observability/README.md)
- 모델이 기본 실습에 필요하지 않으며, 모델 원리는 [AI 모델 원리](../ai-models/README.md)에서 다룹니다
