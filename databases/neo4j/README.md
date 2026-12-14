# Neo4j — 관계를 저장하는 그래프 DB 딥다이브

[전체 지도](../../STUDY_GUIDE.md) › [데이터베이스](../README.md) › Neo4j

Neo4j는 데이터를 **노드(점)와 관계(선)** 로 저장하는 그래프 DB입니다. 관계가 저장소 안의 직접 연결이라서 추천, 사기 탐지, 권한 상속, 네트워크 영향 분석처럼 **여러 단계 연결을 따라가는 질문**에 강합니다. 이 코스는 **Neo4j 2026.10.2 Community Edition**(2026-11 기준 최신)과 Cypher 5(기본)·Cypher 25 기준입니다.

## 이 코스에서 얻는 것

- 노드·관계·속성 모델과 Cypher 패턴(`(a)-[:R]->(b)`)으로 질문하는 법, `MERGE`·`OPTIONAL MATCH`의 함정
- 고정 크기 레코드와 관계 체인(**index-free adjacency**): 탐색 비용이 전체 크기가 아니라 관계 수에 비례하는 이유
- 인덱스·제약으로 시작점을 찾고 `PROFILE`의 db hits로 병목을 읽는 법
- 최단 경로와 **경로 수 폭발**, 추천 쿼리 다듬기
- 잠금·교착·트랜잭션 메모리·대량 적재·백업과 supernode 장애 훈련

## 강의 구성

모든 강의는 [OpenStack 코스](../../provisioning/openstack/learning-path.md)·[DuckDB 코스](../duckdb/learning-path.md)와 같은 틀입니다: **쉬운 말 표 → 구조 그림 → 동작 흐름 → 기능 한눈에 → LAB(복사해 실행) → 제약사항 → 문제 해결 → 확인 문제**.

| 강의 | 주제 | 대표 LAB |
| --- | --- | --- |
| [00](lessons/00-overview-first-graph.md) | 전체 구조와 첫 그래프 | 노드·관계 만들기, 방향·타입 규칙, DETACH DELETE |
| [01](lessons/01-cypher.md) | Cypher 패턴 | 친구가 산 상품 추천, OPTIONAL MATCH, MERGE 중복 사고 |
| [02](lessons/02-storage.md) | 저장 구조 | count store, 관계 따라가기 비용, dense node |
| [03](lessons/03-indexes-plans.md) | 인덱스·제약·실행 계획 | 2,000 → 3 db hits, text 인덱스, 인덱스를 못 쓰는 경우, Eager |
| [04](lessons/04-paths.md) | 경로·추천 | SHORTEST, 경로 수 155 → 48만 폭발, 반복 패턴 조건 |
| [05](lessons/05-operations.md) | 트랜잭션·메모리·운영 | 터미널 두 개 교착, 트랜잭션 메모리 한도, LOAD CSV, dump/load, supernode |

## 시작하기

1. [LAB 환경 준비](labs/README.md): Ubuntu 또는 Amazon Linux에 Docker로 Neo4j 실행, 실습 그래프 생성 (15분)
2. [학습 순서](learning-path.md)대로 00강부터 진행
3. 막히는 용어는 [쉬운 용어 사전](glossary.md)

## 다른 코스와의 연결

| 코스 | 연결되는 주제 |
| --- | --- |
| [PostgreSQL](../postgresql/README.md) | 같은 질문을 조인으로 풀 때와 비교, 잠금 대기·교착의 공통점 |
| [DuckDB](../duckdb/README.md) | 대량 집계는 열 지향 DB, 연결 탐색은 그래프 DB. 낙관적(바로 실패) vs 비관적(대기) 동시성 |
| [Qdrant](../../search/qdrant/README.md) | 벡터 유사도 검색과 그래프 관계를 함께 쓰는 GraphRAG |
| [OpenSearch](../../search/opensearch/README.md) | 전문 검색은 검색 엔진, 관계 탐색은 그래프 |
| [온톨로지](../../ai-agents/ontology/README.md) | 같은 그래프라도 RDF·OWL은 의미 정의·추론·SHACL 검증에, 속성 그래프는 저장·탐색 성능에 초점. 온톨로지 위에 AI 에이전트를 세우는 과정 |

## 공식 자료

- [Neo4j 문서](https://neo4j.com/docs/) · [Cypher 매뉴얼](https://neo4j.com/docs/cypher-manual/current/) · [Operations Manual](https://neo4j.com/docs/operations-manual/current/) · [2026.10 릴리스 노트](https://neo4j.com/release-notes/database/neo4j-2026-10-0/) · [소스 코드](https://github.com/neo4j/neo4j)

## 벤치마크 재현 LAB

[벤치마크 재현 LAB](labs/benchmark.md): LDBC SNB 모양 소셜 그래프로 IS1·IC2·IC9·IC13 지연 분위수를 재고, 인덱스를 지웠을 때 계획과 DB hits가 어떻게 바뀌는지 `PROFILE`로 봅니다. 공식 벤치마크 소개와 결과 읽는 법은 [DB 벤치마크 지도](../benchmarks/README.md)에 있습니다.

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [06. 사과 두 개를 찾았는데 추천 결과에는 왜 하나만 남을까?](lessons/06-routing-and-indexes.md)

[실습 준비와 실행](../shared/db-practice/README.md) · [비교 과제](../shared/db-practice/workbook.md) · [실측 기록](../shared/db-practice/validation.md)
