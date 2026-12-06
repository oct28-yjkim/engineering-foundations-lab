# OpenSearch 용어 사전 — 쉬운 말로

[전체 지도](../../STUDY_GUIDE.md) › [검색](../README.md) › [OpenSearch](README.md) › 용어 사전

강의를 읽다 막히는 용어를 여기서 찾습니다. 첫 칸은 [용어 표준](../../foundations/terminology.md)과 AWS 한국어 문서([샤드 수 선택](https://docs.aws.amazon.com/ko_kr/opensearch-service/latest/developerguide/bp-sharding.html), [운영 모범 사례](https://docs.aws.amazon.com/ko_kr/opensearch-service/latest/developerguide/bp.html)) 표기를 따릅니다. 정확한 동작은 오른쪽 강의의 LAB으로 확인합니다.

## 전체 구조

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 클러스터 | cluster | 같은 `cluster.name`을 가진 노드 묶음 | [00](lessons/00-overview-first-search.md) |
| 노드 | node | OpenSearch 프로세스(JVM) 하나 | [00](lessons/00-overview-first-search.md) |
| 클러스터 관리자 | cluster manager | 인덱스·매핑·샤드 배치를 결정하는 노드. AWS 문서의 "전용 프라이머리 노드" | [04](lessons/04-shards-replicas.md) |
| 조정 노드 | coordinating node | 요청을 받아 샤드에 나눠 보내고 결과를 합치는 노드 | [04](lessons/04-shards-replicas.md) |
| 클러스터 상태 | cluster state | 인덱스·매핑·샤드 위치·차단 정보. 모든 노드가 사본을 가짐 | [04](lessons/04-shards-replicas.md) |
| 인덱스 | index | 같은 매핑을 가진 문서 묶음 | [00](lessons/00-overview-first-search.md) |
| 문서 | document | JSON 객체 하나. `_id`로 구분, 원문은 `_source` | [00](lessons/00-overview-first-search.md) |
| 대량 요청 | bulk | 여러 쓰기를 한 HTTP 요청(NDJSON)으로 보내는 `_bulk` API | [02](lessons/02-write-refresh-durability.md) |

## 분석과 매핑

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 매핑 | mapping | 필드마다 타입·분석기를 정한 스키마 | [01](lessons/01-analysis-mapping.md) |
| 동적 매핑 | dynamic mapping | 처음 본 필드의 타입을 추측해 추가하는 기능. `strict`면 거절 | [01](lessons/01-analysis-mapping.md) |
| 다중 필드 | multi-field | 같은 값을 text와 keyword처럼 두 벌로 저장 | [01](lessons/01-analysis-mapping.md) |
| 분석기 | analyzer | 문자 필터 + 토크나이저 + 토큰 필터의 묶음 | [01](lessons/01-analysis-mapping.md) |
| 문자 필터 | char filter | 자르기 전에 문자열을 고침(`html_strip`) | [01](lessons/01-analysis-mapping.md) |
| 토크나이저 | tokenizer | 문자열을 토큰으로 자름 | [01](lessons/01-analysis-mapping.md) |
| 토큰 필터 | token filter | 토큰을 소문자화·어간 추출·동의어 처리 | [01](lessons/01-analysis-mapping.md) |
| 텀 | term | 역인덱스에 저장된 분석 결과 단어 | [01](lessons/01-analysis-mapping.md) |
| 역인덱스 | inverted index | 텀 → 그 텀이 든 문서 목록 | [00](lessons/00-overview-first-search.md) |
| doc values | doc values | 문서 → 값 방향 열 저장. 정렬·집계용 | [01](lessons/01-analysis-mapping.md) |
| nested | nested | 배열 속 객체를 숨은 문서로 따로 저장하는 타입 | [01](lessons/01-analysis-mapping.md) |
| `flat_object` | flat object | 하위 키를 필드로 만들지 않고 한 필드에 담는 타입 | [07](lessons/07-incident-drills.md) |
| 매핑 폭발 | mapping explosion | 임의 키가 필드로 계속 늘어 한도(기본 1000)를 넘는 것 | [07](lessons/07-incident-drills.md) |

## 쓰기와 저장

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 세그먼트 | segment | 한 번 쓰면 바뀌지 않는 Lucene 파일 묶음 | [00](lessons/00-overview-first-search.md) |
| 새로 고침 | refresh | 메모리의 새 문서를 세그먼트로 열어 검색에 보이게 함(기본 1초) | [02](lessons/02-write-refresh-durability.md) |
| 트랜스로그 | translog | 응답 전에 쓰기 작업을 적는 디스크 로그. 재시작 때 재생 | [02](lessons/02-write-refresh-durability.md) |
| 플러시 | flush | Lucene 커밋 후 트랜스로그를 새로 시작 | [02](lessons/02-write-refresh-durability.md) |
| 병합 | merge | 작은 세그먼트를 합치고 삭제 문서 공간을 회수 | [02](lessons/02-write-refresh-durability.md) |
| 소프트 삭제 | soft deletes | 옛 버전을 기록 보존 기간 동안 남겨 복제본 복구에 쓰는 방식 | [02](lessons/02-write-refresh-durability.md) |
| 낙관적 동시성 제어 | optimistic concurrency control | `if_seq_no`·`if_primary_term`이 다르면 409로 거절 | [02](lessons/02-write-refresh-durability.md) |

## 검색과 점수

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 쿼리 컨텍스트 | query context | 일치 여부 + 점수 계산 | [03](lessons/03-query-scoring.md) |
| 필터 컨텍스트 | filter context | 일치 여부만, 점수 없음, 캐시 가능 | [03](lessons/03-query-scoring.md) |
| BM25 | BM25 | Lucene 기본 채점 공식. idf × tf | [03](lessons/03-query-scoring.md) |
| 집계 | aggregation | 결과를 버킷으로 나누고 지표를 계산 | [03](lessons/03-query-scoring.md) |
| 결과 창 | result window | `from + size` 최대값(기본 10000) | [03](lessons/03-query-scoring.md) |
| PIT | point in time | 검색 시점의 세그먼트를 붙잡아 페이지 사이 변경을 막음 | [03](lessons/03-query-scoring.md) |
| `search_after` | search after | 앞 페이지 마지막 정렬 값 다음부터 가져오는 페이지 방식 | [03](lessons/03-query-scoring.md) |
| DFS 검색 | dfs_query_then_fetch | 전체 샤드의 텀 통계를 먼저 모아 같은 idf로 채점 | [04](lessons/04-shards-replicas.md) |

## 샤드와 배치

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 샤드 | shard | 인덱스를 나눈 조각. 샤드 하나가 Lucene 인덱스 하나 | [00](lessons/00-overview-first-search.md) |
| 기본 샤드 | primary shard | 쓰기를 먼저 받는 샤드. 개수 고정 | [04](lessons/04-shards-replicas.md) |
| 복제본 샤드 | replica shard | 기본 샤드의 사본. 개수 변경 가능 | [04](lessons/04-shards-replicas.md) |
| 라우팅 | routing | 문서가 갈 샤드를 정하는 값(기본 `_id`) | [04](lessons/04-shards-replicas.md) |
| 할당 | allocation | 샤드를 노드에 배치하는 결정 | [04](lessons/04-shards-replicas.md) |
| 할당 필터 | allocation filter | `index.routing.allocation.require/include/exclude`로 둘 노드를 제한 | [07](lessons/07-incident-drills.md) |
| 디스크 워터마크 | disk watermark | 85% 배치 중단, 90% 이동, 95% 쓰기 차단 | [05](lessons/05-operations-snapshot.md) |

## 운영

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 서킷 브레이커 | circuit breaker | 힙을 넘길 요청을 미리 거절하는 장치 | [05](lessons/05-operations-snapshot.md) |
| 스레드 풀 | thread pool | 작업 종류별 스레드 수와 대기열. 넘치면 429 | [05](lessons/05-operations-snapshot.md) |
| 스냅샷 | snapshot | 세그먼트 파일을 리포지토리로 증분 복사한 사본 | [05](lessons/05-operations-snapshot.md) |
| 리포지토리 | repository | 스냅샷을 두는 곳(fs, Amazon S3 등) | [05](lessons/05-operations-snapshot.md) |
| Query Insights | Query Insights | 지연·CPU·메모리 기준 상위 쿼리를 모으는 플러그인 | [05](lessons/05-operations-snapshot.md) |
| ISM | Index State Management | 롤오버·삭제 등 인덱스 수명 주기 자동화 | [05](lessons/05-operations-snapshot.md) |
| flood stage | flood stage | 디스크 95%. 인덱스에 `read_only_allow_delete`, 새 인덱스 생성 차단 | [07](lessons/07-incident-drills.md) |

## 벡터 검색

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 임베딩 | embedding | 의미를 숫자 배열(벡터)로 바꾼 것 | [06](lessons/06-vector-hybrid.md) |
| `knn_vector` | knn_vector | 차원이 고정된 벡터 필드 타입 | [06](lessons/06-vector-hybrid.md) |
| 근사 최근접 이웃 | approximate nearest neighbor (ANN) | 전수 비교 대신 인덱스 구조로 빠르게 찾는 방식 | [06](lessons/06-vector-hybrid.md) |
| HNSW | Hierarchical Navigable Small World | 층이 있는 그래프로 가까운 벡터를 찾는 알고리즘 | [06](lessons/06-vector-hybrid.md) |
| 재현율 | recall | 정확 검색 상위 k개 중 근사 검색이 찾은 비율 | [06](lessons/06-vector-hybrid.md) |
| 효율적 필터 | efficient filter | 필터를 k-NN 탐색 중에 적용하는 방식 | [06](lessons/06-vector-hybrid.md) |
| 하이브리드 검색 | hybrid search | 키워드와 벡터 결과를 정규화·결합해 한 순위로 | [06](lessons/06-vector-hybrid.md) |
| RRF | Reciprocal Rank Fusion | 순위의 역수를 더해 결과를 섞는 방식 | [06](lessons/06-vector-hybrid.md) |
| 검색 파이프라인 | search pipeline | 검색 요청·결과를 가공하는 처리기 묶음 | [06](lessons/06-vector-hybrid.md) |
