# 온톨로지 — 업무를 모델링하고 AI 에이전트를 세우는 딥다이브

[전체 지도](../../STUDY_GUIDE.md) › [AI 에이전트](../README.md) › 온톨로지

온톨로지는 **회사의 단어(고객·주문·배송), 단어 사이의 관계, 지켜야 할 규칙, 허용된 행동**을 기계가 읽을 수 있게 적은 것입니다. 이 코스는 특강 [Ontology-Based AI Agent Builder](https://www.youtube.com/watch?v=DWRDGv3eoug)(세종사이버대학교 컴퓨터·AI공학과, 2025-06)의 관점, 즉 "에이전트보다 업무 모델(온톨로지)을 먼저 세운다"를 출발점으로, W3C 표준(RDF·OWL·SPARQL·SHACL)으로 온톨로지를 만들고 그 위에 LLM 에이전트를 올리는 과정을 직접 실행합니다.

기준 버전: rdflib 7.6.0 · owlrl 7.6.2 · pySHACL 0.40.2 · Apache Jena Fuseki 6.3.0(Java 21) · Anthropic Python SDK 2.17.0 (2026-12 기준).

## 이 코스에서 얻는 것

- 트리플·IRI·리터럴로 사실을 적고, 숫자를 문자열로 저장하거나 빈 노드를 두 번 읽었을 때의 사고를 재현
- RDFS·OWL 추론으로 빠진 사실을 채우고, **domain·range가 검사가 아니라는 점**과 고유 이름 가정이 없어 생기는 sameAs 사고를 확인
- SPARQL로 업무 질문(지연 배송, 공급사 매출)을 풀고, Fuseki 서버를 띄워 HTTP로 적재·조회
- SHACL로 업무 규칙을 검사하고, 검증 전 추론을 켤지 끌지 판단
- Palantir식 객체·링크·**행동** 모델을 표준으로 구현: CSV 매핑 → 관문 검증 → 행동(조건 → 변경 → 검증 → 감사)
- 온톨로지에서 에이전트 도구 4개를 자동 생성하고, 모델 없는 데모와 실제 Claude로 실행, 비용 계산
- TDB2 저장·백업, 변경 리뷰·영향 분석, sameAs 폭증·깊은 경로식 장애 훈련

## 강의 구성

모든 강의는 [OpenStack 코스](../../provisioning/openstack/learning-path.md)와 같은 틀입니다: **쉬운 말 표 → 구조 그림 → 동작 흐름 → 기능 한눈에 → LAB(복사해 실행) → 제약사항 → 문제 해결 → 확인 문제**.

| 강의 | 주제 | 대표 LAB |
| --- | --- | --- |
| [00](lessons/00-overview-first-graph.md) | 전체 구조와 첫 그래프 | 4층 구조, 첫 SPARQL, 추론 맛보기, 에이전트 흐름 미리 보기 |
| [01](lessons/01-rdf-turtle.md) | RDF·Turtle | 줄임 문법 풀기, 문자열 숫자 비교 사고, 언어 태그, 빈 노드 중복 |
| [02](lessons/02-rdfs-owl-reasoning.md) | RDFS·OWL 추론 | 계층·역관계·전이, domain 오용 사고, Functional → sameAs 사고 |
| [03](lessons/03-sparql-fuseki.md) | SPARQL·Fuseki | 지연 배송 질의, 경로식, CONSTRUCT, UPDATE, Fuseki HTTP·named graph |
| [04](lessons/04-shacl-validation.md) | SHACL 검증 | 위반 모음, OWL vs SHACL, 검증 전 추론 모드 비교, 규칙 추가 |
| [05](lessons/05-business-ontology.md) | 비즈니스 온톨로지 | CSV 매핑·관문 검증, 행동 실행·거절 4종, 새 행동 정의, 감사 기록 |
| [06](lessons/06-ontology-agent.md) | 온톨로지 기반 에이전트 | 도구 자동 생성, 읽기 전용 방어선, 승인 흐름, 실제 Claude 실행·비용 |
| [07](lessons/07-operations.md) | 운영·장애 훈련 | TDB2·백업, 정렬 diff 리뷰, 영향 분석, sameAs 폭증, 경로식 폭발 |

## 시작하기

1. [LAB 환경 준비](labs/README.md): Ubuntu 또는 Amazon Linux에 파이썬 가상환경과 라이브러리 설치 (5분, 무료)
2. [학습 순서](learning-path.md)대로 00강부터 진행
3. 막히는 용어는 [쉬운 용어 사전](glossary.md)

## 다른 코스와의 연결

| 코스 | 연결되는 주제 |
| --- | --- |
| [Neo4j](../../databases/neo4j/README.md) | 같은 "그래프"라도 속성 그래프(저장·탐색 성능)와 RDF 온톨로지(의미·추론·검증)의 차이. 경로 수 폭발은 07강과 같은 원리 |
| [MCP](../mcp/README.md) | 06강의 도구 4개를 MCP 서버로 노출하면 여러 에이전트 앱이 같은 온톨로지 도구를 공유 |
| [Qdrant](../../search/qdrant/README.md) | 벡터 검색과 온톨로지 그래프를 함께 쓰는 GraphRAG 구성 |
| [PostgreSQL](../../databases/postgresql/README.md) | 05강 매핑 계층의 원본(운영 DB). 고유 이름·닫힌 세계를 가정하는 SQL과 비교 |
| [비밀 관리](../../secrets-management/README.md) | 에이전트 도구 실행에 쓰는 credential 경계 |
| [LiteLLM](../../ai-inference/litellm/README.md) | 06강 에이전트의 Claude 호출을 AI 게이트웨이 뒤로 옮겨 팀 예산·fallback·사용 기록 적용 |

## 공식 자료

- W3C: [RDF 1.1 Primer](https://www.w3.org/TR/rdf11-primer/) · [Turtle](https://www.w3.org/TR/turtle/) · [OWL 2 Primer](https://www.w3.org/TR/owl2-primer/) · [OWL 2 프로필](https://www.w3.org/TR/owl2-profiles/) · [SPARQL 1.1 Query](https://www.w3.org/TR/sparql11-query/) · [SHACL](https://www.w3.org/TR/shacl/) · [PROV-O](https://www.w3.org/TR/prov-o/) · [What's New in RDF 1.2](https://www.w3.org/TR/rdf12-new/)
- 도구: [rdflib](https://rdflib.readthedocs.io/) · [owlrl](https://owl-rl.readthedocs.io/) · [pySHACL](https://github.com/RDFLib/pySHACL) · [Apache Jena Fuseki](https://jena.apache.org/documentation/fuseki2/) · [Jena 다운로드(Java 21 요구)](https://jena.apache.org/download/)
- 업무 온톨로지: [Palantir Ontology 핵심 개념](https://palantir.com/docs/foundry/ontology/core-concepts/) · [Palantir Action types](https://www.palantir.com/docs/foundry/action-types/overview/)
- 에이전트: [Claude tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) · [Claude 요금](https://platform.claude.com/docs/en/about-claude/pricing) · [GraphRAG 논문](https://arxiv.org/abs/2404.16130)
- 고전: [Gruber 1993, 온톨로지 정의](https://doi.org/10.1006/knac.1993.1008)
