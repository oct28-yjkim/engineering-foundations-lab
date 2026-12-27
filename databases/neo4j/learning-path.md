# Neo4j — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 친구의 친구 수와 경로 수는 왜 다를까?

**Why are there more paths than people?**

**해설 / Reading**　입문 / Intro

민지가 두 친구를 통해 같은 사람을 소개받았습니다. 두 단계짜리 경로는 두 개지만 새로 만난 사람은 한 명입니다.

Minji reaches the same person through two friends. There are two paths of length two and one distinct destination.

추천 인원이라면 도착점의 중복을 제거합니다. 소개 경로를 분석한다면 두 경로가 모두 증거입니다. 먼저 무엇을 한 건으로 셀지 정하세요.

Count unique endpoints for recommendations. Keep both paths when studying referrals. Define what one result represents before counting.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

순환 관계를 넣고 경로 수와 중복 제거한 도착점 수를 비교한다.

Add a cycle and compare path counts with distinct destinations.

[과제 자료 / Exercise material](lessons/04-paths.md) · [원리 더 읽기 / Further reading](lessons/00-overview-first-graph.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

먼저 그래프 모델과 Cypher로 **무엇을 물을 수 있는지** 익히고(00~01), 그 질문이 **왜 빠른지** 저장 구조와 실행 계획으로 확인한 뒤(02~03), 그래프 DB의 대표 문제인 경로 탐색(04)과 운영(05)으로 넘어갑니다.

모든 강의는 같은 틀입니다.

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 함께 표로 정리 |
| 2 | 구조 | 서버 안의 구성 요소와 파일 (다이어그램) |
| 3 | 동작 흐름 | 쿼리 하나가 실제로 처리되는 순서 (시퀀스 다이어그램) |
| 4 | 기능 한눈에 | 주요 기능과 대표 명령 |
| 5 | LAB | 복사해서 실행하는 Cypher·bash, 예상 결과 |
| 6 | 제약사항 | 무엇이 안 되고, 그때 무슨 일이 생기고, 어떻게 대비하나 |
| 7 | 문제 해결 | 증상별로 먼저 볼 것 |
| - | 확인 문제 | 접어 둔 답과 함께 |

## 2. 준비

| 단계 | 문서 | 내용 |
| --- | --- | --- |
| 1 | [LAB 환경 준비](labs/README.md) | Ubuntu·Amazon Linux에 Docker 설치, Neo4j 2026.10.2 Community 컨테이너 실행, 실습 그래프 생성 (약 15분) |

Cypher 블록은 `docker exec -it neo4j-lab cypher-shell -u neo4j -p neo4jlab-password` 프롬프트에, bash 블록은 호스트 터미널에서 실행합니다. 환경은 저장소 루트에서 `source databases/neo4j/labs/env.sh && lab_up`으로 띄우고, 강의 전체 검증은 `python3 scripts/lab_run.py databases/neo4j`로 합니다.

## 3. 강의

| 강의 | 계층 | 핵심 질문 | 대표 LAB | 예상 시간 |
| --- | --- | --- | --- | --- |
| [00](lessons/00-overview-first-graph.md) | 전체 구조 | 그래프 DB는 무엇을 어떻게 저장하나? | 첫 그래프, 방향·타입 규칙 | 2시간 |
| [01](lessons/01-cypher.md) | 쿼리 | 화살표 패턴으로 어떤 질문까지 할 수 있나? | 추천 쿼리, OPTIONAL MATCH, MERGE 함정 | 5시간 |
| [02](lessons/02-storage.md) | 저장 | 왜 관계 탐색 비용이 전체 크기와 무관한가? | count store, Expand db hits, dense node | 3시간 |
| [03](lessons/03-indexes-plans.md) | 인덱스·계획 | 시작점은 어떻게 찾고, 계획은 어떻게 읽나? | 유니크 제약, text 인덱스, Eager | 4시간 |
| [04](lessons/04-paths.md) | 경로 | 최단 경로는 왜 빠르고 "모든 경로"는 왜 위험한가? | SHORTEST, 경로 수 폭발 측정 | 4시간 |
| [05](lessons/05-operations.md) | 운영 | 동시 쓰기·대량 작업·장애를 어떻게 다루나? | 교착, 메모리 한도, LOAD CSV, dump/load, supernode | 6시간 |

00 → 01 → 02 → 03은 순서대로 합니다. 04와 05는 03 다음 어느 쪽부터 해도 됩니다. 전체 약 24시간(주 6시간이면 4주)입니다.

## 4. 완료 기준

| 강의 | 완료 증거 |
| --- | --- |
| 00 | 버전 `2026.10.2 community`, 노드·관계 개수, 방향 없는 CREATE 오류 |
| 01 | 추천 결과, OPTIONAL MATCH의 `newbie | 0`, MERGE 중복(2개) 재현과 수정 |
| 02 | `NodeCountFromCountStore` db hits 1, dense node의 `getDegree` db hits 1 |
| 03 | 인덱스 전후 db hits(약 2,000 → 3), 함수 조건의 `NodeByLabelScan`, `Eager` 상자 |
| 04 | 최단 경로 4홉, 홉별 경로 수·사람 수 표 |
| 05 | 교착 오류 메시지, `IN TRANSACTIONS`로 성공한 30만 건, dump 후 복원한 상품 200개 |

## 5. 마치고 다음으로

- 같은 질문을 조인으로 풀어 보고 실행 계획 비교: [PostgreSQL](../postgresql/learning-path.md)
- 벡터 검색과 결합(GraphRAG): [Qdrant](../../search/qdrant/learning-path.md)
- 가중치 최단 경로·PageRank·커뮤니티 탐지: Neo4j Graph Data Science 문서

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [06. 사과 두 개를 찾았는데 추천 결과에는 왜 하나만 남을까?](lessons/06-routing-and-indexes.md)

[실습 준비와 실행](../shared/db-practice/README.md) · [비교 과제](../shared/db-practice/workbook.md) · [실측 기록](../shared/db-practice/validation.md)
