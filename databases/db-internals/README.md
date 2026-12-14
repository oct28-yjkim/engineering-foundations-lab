# CMU 15-445 — 데이터베이스 시스템 내부 구조

[전체 지도](../../STUDY_GUIDE.md) › [데이터베이스](../README.md) › DB 내부 구조

> **처음이라면 [학습 순서](learning-path.md)부터 읽으세요.** 강의 15개를 같은 틀(쉬운 말 → 구조 → 흐름 → 기능 → LAB → 제약 → 문제 해결 → 확인 문제)로 정리했습니다.

Carnegie Mellon University의 **15-445/645 Intro to Database Systems** 공개 강의를 한국어로 다시 엮은 코스입니다. DB를 "쓰는 법"이 아니라 DBMS를 **만드는 법**을 바닥(디스크 페이지)부터 위(쿼리 최적화, 트랜잭션, 복구, 분산)까지 차례로 쌓습니다. PostgreSQL·MySQL 코스에서 "왜 이렇게 동작하지?"라는 질문이 생기면 여기서 원리를 찾을 수 있습니다.

- 원 강의: [Fall 2025 YouTube 영상](https://www.youtube.com/watch?v=7NPIENPr-zk)(Andy Pavlo). 강의마다 문서 상단에 원 영상 링크가 있고, 정리는 영상 영어 자막 전체(1~24강)를 읽고 작성했습니다.
- 강의 노트: [Fall 2026 강의 노트 PDF](https://15445.courses.cs.cmu.edu/fall2026/schedule.html). 강의 번호와 노트 번호가 일부 다르므로 각 문서 상단의 노트 링크를 따라가세요.
- 교재: Silberschatz·Korth·Sudarshan, *Database System Concepts*(7판). 원 과정의 읽기 과제가 이 책 기준입니다.
- LAB: 표준 라이브러리만 쓰는 [dbi.py](labs/README.md) 한 파일과 `minidb/` 모듈. 원 과정의 교육용 C++ DBMS **BusTub**의 핵심 개념(버퍼 풀 교체, B+트리, 실행기, 동시성 제어)을 python3로 축소해 옮겼습니다. 설치·GPU·클라우드 없이 **비용 0원**.
- 선수: SQL 기초, 자료구조(해시, 트리), C·Python 중 하나를 읽을 수 있는 정도.

## 강의

| 강의 | 주제 | 원 강의 | 핵심 키워드 |
| --- | --- | --- | --- |
| [01](lessons/01-relational-sql.md) | 관계 모델과 SQL | #01, #02 | 데이터 독립성, 관계 대수, 윈도 함수, CTE |
| [02](lessons/02-storage.md) | 디스크 저장소 | #03, #05 | 페이지, 슬롯 페이지, 튜플 레이아웃, LSM |
| [03](lessons/03-buffer-pool.md) | 버퍼 풀 | #04 | 프레임, pin·dirty, mmap 반대, LRU·CLOCK·LRU-K·ARC |
| [04](lessons/04-storage-models.md) | 저장 모델과 압축 | #06 | NSM·DSM·PAX, RLE, 사전, 비트 패킹, 델타 |
| [05](lessons/05-hash-tables.md) | 해시 테이블 | #07 | 선형 탐사, 쿠쿠, 확장 해싱, 선형 해싱 |
| [06](lessons/06-indexes.md) | B+트리와 인덱스 | #08, #09 | 분할·병합, 클러스터드, 블룸 필터, 트라이, 역인덱스, 벡터 |
| [07](lessons/07-index-concurrency.md) | 인덱스 동시성 | #10 | latch, 래치 크래빙, 낙관적 크래빙, no-wait |
| [08](lessons/08-sorting-aggregation.md) | 정렬과 집계 | #11 | 외부 병합 정렬, top-N 힙, 외부 해시 집계 |
| [09](lessons/09-joins.md) | 조인 알고리즘 | #12 | 중첩 루프, 정렬-병합, Grace·하이브리드 해시 |
| [10](lessons/10-query-execution.md) | 쿼리 실행 | #13, #14 | 반복자·벡터화, zone map, 핼러윈 문제, exchange |
| [11](lessons/11-query-optimization.md) | 쿼리 최적화 | #15, #16 | 규칙 재작성, 히스토그램, 독립 가정, Selinger, Cascades |
| [12](lessons/12-concurrency-2pl.md) | 동시성 제어와 2PL | #17, #18 | ACID, 충돌 직렬성, 강한 엄격 2PL, 교착, 의도 잠금 |
| [13](lessons/13-occ-mvcc.md) | 낙관적 제어와 MVCC | #19, #20 | OCC, 팬텀, 격리 수준, 스냅샷 격리, 버전 저장 |
| [14](lessons/14-logging-recovery.md) | 로깅과 복구 | #21, #22 | steal/force, WAL, 그룹 커밋, ARIES, CLR |
| [15](lessons/15-distributed.md) | 분산 데이터베이스 | #23, #24 | shared nothing·disk, 일관 해싱, 2PC, Raft, CAP, 셔플 |

[쉬운 용어 사전](glossary.md) · [LAB 안내](labs/README.md) · [PostgreSQL·MySQL 대응표](mapping.md)

## 빠른 시작

```bash
cd engineering-foundations-lab
source databases/db-internals/labs/env.sh
dbi list          # 명령 31개
dbi flood         # 03강: 순차 범람
dbi aries         # 14강: ARIES 복구 추적
```

## 원 과정과 이 코스의 차이

| 항목 | CMU 15-445 | 이 코스 |
| --- | --- | --- |
| 프로젝트 | BusTub(C++20): P0 C++ 입문, P1 버퍼 풀, P2 B+트리 인덱스, P3 쿼리 실행, P4 동시성 제어 | python3 축소 모델로 같은 개념을 출력으로 확인. 성능·스레드 안전성은 다루지 않음 |
| 게스트 강연 | 강의 끝마다 DB 회사 발표(SingleStore, YugabyteDB, MotherDuck, Firebolt, ClickHouse 등) | 강의 내용과 연결되는 사실만 본문에 반영 |
| 시험·과제 | 채점 있음 | 강의마다 확인 문제 3개(접힌 답) |
| 최신성 | Fall 2025 영상 | 영상의 수치·기본값 중 문서로 확인이 필요한 항목은 공식 문서 기준으로 고쳐 적음(아래) |

강의 중 발언을 공식 문서로 바로잡은 항목:

| 강의 발언 | 확인한 사실 | 근거 |
| --- | --- | --- |
| PostgreSQL GEQO는 테이블 13개부터 | 기본값 12 | [PostgreSQL 문서 geqo_threshold](https://www.postgresql.org/docs/current/runtime-config-query.html#GUC-GEQO-THRESHOLD) |
| PostgreSQL 열 수 한계 2<sup>16</sup> | 1600 | [PostgreSQL Appendix K](https://www.postgresql.org/docs/current/limits.html) |
| SQLite는 파일 형식을 2035년까지 지원 | 2050년까지 | [SQLite LTS](https://www.sqlite.org/lts.html) |
| Parquet 메타데이터는 protobuf | Thrift | [Parquet 메타데이터 문서](https://parquet.apache.org/docs/file-format/metadata/) |

## 다른 코스와의 연결

- 원리를 실제 엔진에서 확인: [PostgreSQL](../postgresql/README.md), [MySQL](../mysql/README.md) — 개념별 위치는 [대응표](mapping.md)
- 열 저장·벡터화 실행을 실제로: [DuckDB](../duckdb/README.md), [ClickHouse](../clickhouse/README.md)
- 추가 전용 로그와 복제(ISR): [Kafka](../../streaming/kafka/README.md)

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [16. 사본이 네 개씩인데 왜 두 서버만 가득 찰까?](lessons/16-placement-and-failure.md)

[실습 준비와 실행](../shared/db-practice/README.md) · [비교 과제](../shared/db-practice/workbook.md) · [실측 기록](../shared/db-practice/validation.md)
