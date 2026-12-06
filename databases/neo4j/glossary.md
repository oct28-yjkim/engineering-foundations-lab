# Neo4j 쉬운 용어 사전

[코스 개요](README.md) · [학습 순서](learning-path.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 노드 | Node | 하나의 개체(사람, 상품). 레이블과 속성을 가짐 | [00](lessons/00-overview-first-graph.md) |
| 관계 | Relationship | 방향과 타입 하나를 가진 노드 간 연결 | [00](lessons/00-overview-first-graph.md) |
| 레이블 | Label | 노드 분류 이름 (`:User`). 여러 개 가능 | [00](lessons/00-overview-first-graph.md) |
| 속성 | Property | 노드·관계에 붙는 키-값 | [00](lessons/00-overview-first-graph.md) |
| Cypher | — | 화살표 모양으로 패턴을 그리는 쿼리 언어 | [00](lessons/00-overview-first-graph.md) |
| Bolt | — | 드라이버·cypher-shell이 쓰는 프로토콜 (7687) | [00](lessons/00-overview-first-graph.md) |
| 패턴 매칭 | pattern matching | 그린 모양과 일치하는 부분 그래프 찾기 | [01](lessons/01-cypher.md) |
| `MERGE` | — | 패턴 전체가 있으면 찾고 없으면 전부 만들기 | [01](lessons/01-cypher.md) |
| `OPTIONAL MATCH` | — | 없으면 null로 채우는 매칭 (LEFT JOIN) | [01](lessons/01-cypher.md) |
| 가변 길이 / 반복 패턴 | variable-length / quantified path pattern | `*1..3`, `{1,3}`처럼 같은 걸음을 여러 번 | [01](lessons/01-cypher.md) |
| 레코드 | Record | 고정 크기 저장 칸. 노드 15B, 관계 34B, 속성 41B (aligned) | [02](lessons/02-storage.md) |
| Index-free adjacency | — | 이웃을 인덱스 없이 포인터로 바로 따라가는 구조 | [02](lessons/02-storage.md) |
| Dense node | — | 관계가 50개(기본) 이상인 노드. 관계를 타입·방향별로 묶어 관리 | [02](lessons/02-storage.md) |
| Count store | — | 레이블·타입별 개수를 미리 저장한 곳 | [02](lessons/02-storage.md) |
| DB Hit | — | 저장소 접근 1회. 쿼리 비용 단위 | [03](lessons/03-indexes-plans.md) |
| Range / Text 인덱스 | range / text index | 비교·범위용 / 문자열 포함 검색용 인덱스 | [03](lessons/03-indexes-plans.md) |
| Uniqueness constraint | — | 같은 값 노드의 중복 생성 금지 (+ 인덱스 자동 생성) | [03](lessons/03-indexes-plans.md) |
| Eager | — | 읽기·쓰기 충돌을 막으려 중간 결과를 전부 모으는 연산자 | [03](lessons/03-indexes-plans.md) |
| `SHORTEST` | — | 홉 수가 가장 적은 경로 찾기 (GQL 문법) | [04](lessons/04-paths.md) |
| 경로 수 폭발 | path explosion | 단계마다 경로 수가 곱으로 늘어나는 현상 | [04](lessons/04-paths.md) |
| GDS | Graph Data Science | Graph Data Science 플러그인 (PageRank, Dijkstra 등) | [04](lessons/04-paths.md) |
| 교착 | Deadlock | 서로의 잠금을 기다리는 상태. Neo4j가 감지해 한쪽 실패 | [05](lessons/05-operations.md) |
| 페이지 캐시 / 힙 | page cache / heap | store 파일 캐시 / 쿼리 실행 메모리 | [05](lessons/05-operations.md) |
| `IN TRANSACTIONS` | — | 큰 작업을 여러 트랜잭션으로 나눠 커밋 | [05](lessons/05-operations.md) |
| dump / load | — | 오프라인 백업 / 복원 (`neo4j-admin`) | [05](lessons/05-operations.md) |
| Supernode | — | 관계가 아주 많아 탐색을 느리게 만드는 노드 | [05](lessons/05-operations.md) |
