# ClickHouse 용어 사전 — 쉬운 말로

[전체 지도](../../STUDY_GUIDE.md) › [데이터베이스](../README.md) › [ClickHouse](README.md) › 용어 사전

강의를 읽다 막히는 용어를 찾습니다. "쉬운 말" 칸은 처음 감을 잡기 위한 비유이고, 자세한 설명은 오른쪽 강의로 이동합니다.

## 전체 구조

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| OLAP | Online Analytical Processing | 많은 행을 훑어 합계·평균을 내는 분석 작업 | [00](lessons/00-overview-first-query.md) |
| 열 지향 저장 | column-oriented storage | 표를 열 단위로 잘라 따로 보관. 쓴 열만 읽음 | [00](lessons/00-overview-first-query.md), [01](lessons/01-columns-and-types.md) |
| HTTP 인터페이스 (8123) | HTTP interface | `curl`로 SQL을 보내는 웹 창구 | [00](lessons/00-overview-first-query.md) |
| Native 인터페이스 (9000) | native protocol | `clickhouse-client`·드라이버용 빠른 전용 창구 | [00](lessons/00-overview-first-query.md) |
| system 테이블 | system tables | 서버 상태를 SQL로 보는 계기판(`system.parts` 등) | [00](lessons/00-overview-first-query.md), [07](lessons/07-operations.md) |
| 오류 코드 | error code | `Code: 241` 같은 번호와 이름. 검색할 때는 이름(`MEMORY_LIMIT_EXCEEDED`) | [00](lessons/00-overview-first-query.md) |

## 저장 형식

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 자료형 | data type | 열에 담을 값의 종류와 크기. 작을수록 읽기·압축이 빠름 | [01](lessons/01-columns-and-types.md) |
| LowCardinality | — | 반복되는 문자열을 번호표로 바꿔 저장 | [01](lessons/01-columns-and-types.md) |
| Nullable | — | "값 없음" 표시용 열을 하나 더 붙인 타입. 비용이 있음 | [01](lessons/01-columns-and-types.md) |
| Decimal | — | 돈처럼 소수점까지 정확해야 하는 숫자 | [01](lessons/01-columns-and-types.md) |
| 코덱 | CODEC | 압축 방식. 기본 LZ4, 더 작게 ZSTD, 숫자 열엔 Delta·DoubleDelta·T64 | [01](lessons/01-columns-and-types.md) |
| Wide / Compact part | — | 열마다 파일을 따로 두는 part / 작은 part라 한 파일에 몰아 둔 part | [01](lessons/01-columns-and-types.md) |

## MergeTree

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 테이블 엔진 | table engine | 데이터를 저장·합치는 방식. 기본은 MergeTree | [00](lessons/00-overview-first-query.md), [05](lessons/05-engines-and-mv.md) |
| part | — | INSERT 한 번(또는 merge 결과)으로 생긴 정렬된 데이터 묶음 | [02](lessons/02-mergetree-parts-index.md) |
| partition | — | `PARTITION BY` 값별 서랍. 서로 다른 파티션의 part는 합치지 않음 | [02](lessons/02-mergetree-parts-index.md) |
| granule | — | 읽기 최소 단위. 기본 8,192행 | [02](lessons/02-mergetree-parts-index.md) |
| mark | — | granule이 파일 어디서 시작하는지 적은 책갈피 | [02](lessons/02-mergetree-parts-index.md) |
| 정렬 키 / primary index | sorting key / primary index | part 안 정렬 순서, 그리고 granule마다 첫 값만 적은 듬성듬성한 목차. 중복을 막지 않음 | [02](lessons/02-mergetree-parts-index.md) |
| skip index | — | granule 묶음마다 붙인 요약(minmax·bloom filter)으로 건너뛰기 | [02](lessons/02-mergetree-parts-index.md) |
| 조건 캐시 | query condition cache | 같은 WHERE의 "해당 없음" granule을 기억해 다음 실행 때 건너뜀(26.8 기본 켜짐) | [02](lessons/02-mergetree-parts-index.md) |

## 쿼리 실행

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| AST | Abstract Syntax Tree | SQL 문장을 나무 모양으로 쪼갠 것 | [03](lessons/03-query-execution.md) |
| Analyzer | — | 이름·타입을 확정하고 쿼리를 정리하는 단계 | [03](lessons/03-query-execution.md) |
| 쿼리 계획 | Plan | 읽기 → 거르기 → 집계 → 정렬의 단계 목록 | [03](lessons/03-query-execution.md) |
| Pipeline / Processor | — | 작업자들이 연결된 공장 라인. 블록이 흘러감 | [03](lessons/03-query-execution.md) |
| 블록 | block | 한 번에 처리하는 행 묶음 | [00](lessons/00-overview-first-query.md), [03](lessons/03-query-execution.md) |
| max_threads | — | 쿼리 하나가 쓸 스레드 수 | [03](lessons/03-query-execution.md) |
| query_id / query_log | — | 쿼리 이름표 / 끝난 쿼리의 영수증(읽은 행·시간·메모리) | [03](lessons/03-query-execution.md), [07](lessons/07-operations.md) |
| 외부 집계 | external aggregation | GROUP BY 중간 결과를 디스크로 넘겨 메모리를 아낌 | [03](lessons/03-query-execution.md) |

## 쓰기와 변경

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| merge | — | 작은 part를 큰 part로 다시 포장하는 백그라운드 작업 | [04](lessons/04-insert-merge-mutation.md) |
| level | — | part가 merge를 거친 횟수 | [02](lessons/02-mergetree-parts-index.md), [04](lessons/04-insert-merge-mutation.md) |
| async insert | — | 서버가 작은 INSERT를 잠깐 모았다가 한 part로 씀(26.8 기본 켜짐) | [04](lessons/04-insert-merge-mutation.md) |
| mutation | — | `ALTER UPDATE/DELETE`. part를 다시 쓰는 비동기 작업 | [04](lessons/04-insert-merge-mutation.md), [07](lessons/07-operations.md) |
| 경량 DELETE | lightweight DELETE | 행에 "지움" 표시만 하고 나중에 merge 때 정리 | [04](lessons/04-insert-merge-mutation.md) |
| 중복 INSERT 제거 | insert deduplication | 같은 블록이나 같은 token의 재시도를 한 번만 반영 | [04](lessons/04-insert-merge-mutation.md) |

## 엔진 계열과 사전 계산

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| ReplacingMergeTree | — | merge 때 같은 키의 최신 버전만 남기는 엔진. merge 전엔 중복이 보임 | [05](lessons/05-engines-and-mv.md) |
| FINAL | — | 조회할 때 merge 결과처럼 정리해서 보여 주는 키워드 | [05](lessons/05-engines-and-mv.md) |
| AggregatingMergeTree | — | 집계 "중간 상태"를 저장하고 merge 때 합치는 엔진 | [05](lessons/05-engines-and-mv.md) |
| -State / -Merge | — | 중간 상태 만들기 / 중간 상태 합쳐 최종값 만들기 | [05](lessons/05-engines-and-mv.md) |
| Materialized View | — | INSERT 블록이 올 때마다 변환해 다른 테이블에 넣는 트리거 | [05](lessons/05-engines-and-mv.md) |
| Refreshable MV | — | 주기마다 전체를 다시 계산해 교체하는 뷰 | [05](lessons/05-engines-and-mv.md) |
| Projection | — | 같은 테이블 안에 다른 정렬 순서로 둔 숨은 사본 | [05](lessons/05-engines-and-mv.md) |
| backfill | — | MV를 만들기 전 데이터를 대상 테이블에 직접 채워 넣기 | [05](lessons/05-engines-and-mv.md) |

## JOIN과 집계

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| hash JOIN | — | 오른쪽 테이블을 메모리 해시표로 만들고 왼쪽을 흘려 맞춤 | [06](lessons/06-joins-and-aggregation.md) |
| grace_hash / full_sorting_merge | — | 메모리가 모자랄 때 나눠서 / 정렬해서 맞추는 JOIN | [06](lessons/06-joins-and-aggregation.md) |
| multiplicity | — | 키 하나에 붙는 행 수. 중복 키 JOIN은 행 수를 곱함 | [06](lessons/06-joins-and-aggregation.md) |
| SEMI / ANTI / ANY JOIN | — | 짝이 있는 것만 / 없는 것만 / 키마다 한 행만 | [06](lessons/06-joins-and-aggregation.md) |
| Dictionary | — | 메모리에 올린 조회용 표. `dictGet`으로 JOIN 없이 값 붙이기 | [06](lessons/06-joins-and-aggregation.md) |
| uniq / uniqExact | — | 근사 고유 수(작고 빠름) / 정확 고유 수(메모리 많이) | [06](lessons/06-joins-and-aggregation.md) |
| -If 조합자 | -If combinator | 조건에 맞는 행만 집계(`countIf`, `sumIf`) | [06](lessons/06-joins-and-aggregation.md) |

## 운영

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 기준선 | baseline | 정상일 때의 숫자. 장애 때 비교 대상 | [07](lessons/07-operations.md) |
| TOO_MANY_PARTS (252) | — | 파티션 part가 너무 많아 INSERT를 거부 | [07](lessons/07-operations.md) |
| TTL | time to live | 시간이 지난 행을 merge 때 지우는 유통기한 규칙 | [07](lessons/07-operations.md) |
| BACKUP / RESTORE | — | 테이블을 백업 장소에 복사 / 되살림 | [07](lessons/07-operations.md) |
| UNDROP | — | DROP한 테이블을 기본 8분 안에 되살림 | [07](lessons/07-operations.md) |
| Keeper / ReplicatedMergeTree | — | 여러 노드 복제의 조정자 / 복제 테이블 엔진 | [심화 07](advanced/07-distributed-and-recovery.md) |
