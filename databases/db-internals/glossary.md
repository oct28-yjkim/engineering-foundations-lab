# 쉬운 용어 사전 — DB 내부 구조

[코스 개요](README.md) · [학습 순서](learning-path.md)

강의 순서대로 묶었습니다. 각 강의 문서의 "쉬운 말로 먼저" 표보다 조금 더 짧게, 다시 찾아보기 좋게 정리했습니다.

## 01 관계 모델과 SQL

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| DBMS | Database Management System | 데이터베이스를 저장·조회·보호하는 소프트웨어 | [01](lessons/01-relational-sql.md) |
| 데이터 모델 / 스키마 | data model / schema | 표현 규칙 / 그 규칙으로 만든 구체적 설계도 | [01](lessons/01-relational-sql.md) |
| 관계·튜플·속성 | relation · tuple · attribute | 테이블·행·컬럼 | [01](lessons/01-relational-sql.md) |
| 기본 키·외래 키 | primary key · foreign key | 튜플을 유일하게 가리키는 키 / 다른 관계의 키를 가리키는 속성 | [01](lessons/01-relational-sql.md) |
| 데이터 독립성 | data independence | 저장 방식이 바뀌어도 쿼리는 그대로 | [01](lessons/01-relational-sql.md) |
| 관계 대수 | relational algebra | σ 선택, π 투영, ∪, ∩, −, × 곱, ⋈ 조인 | [01](lessons/01-relational-sql.md) |
| bag 의미론 | bag semantics | SQL은 중복 허용, 관계 대수는 집합 | [01](lessons/01-relational-sql.md) |
| CTE·윈도 함수 | common table expression · window function | WITH로 이름 붙인 서브쿼리 / 행을 접지 않는 집계 | [01](lessons/01-relational-sql.md) |

## 02 디스크 저장소

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 페이지 | page | 고정 크기 블록(4~16KB) | [02](lessons/02-storage.md) |
| 힙 파일·페이지 디렉터리 | heap file · page directory | 순서 없는 페이지 모음 / page_id → 위치 지도 | [02](lessons/02-storage.md) |
| 슬롯 페이지 | slotted page | 앞쪽 슬롯 배열이 뒤쪽 튜플 위치를 가리키는 페이지 | [02](lessons/02-storage.md) |
| record ID | — | (페이지, 슬롯). PostgreSQL ctid | [02](lessons/02-storage.md) |
| NULL 비트맵 | null bitmap | 튜플 헤더에서 컬럼별 NULL 여부를 비트로 | [02](lessons/02-storage.md) |
| 찢어진 쓰기 | torn write | 페이지 일부만 디스크에 기록된 상태 | [02](lessons/02-storage.md) |
| 오버플로·TOAST | overflow page · The Oversized-Attribute Storage Technique | 큰 값을 별도 페이지에 | [02](lessons/02-storage.md) |
| LSM 트리 | log-structured merge tree | MemTable → 정렬된 SSTable → 병합 | [02](lessons/02-storage.md) |
| 톰스톤 | tombstone | 삭제 표시 레코드 | [02](lessons/02-storage.md) |
| 쓰기 증폭 | write amplification | 논리 쓰기 대비 실제 디스크 쓰기 배수 | [02](lessons/02-storage.md) |

## 03 버퍼 풀

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 프레임 | frame | 버퍼 풀에서 페이지 하나가 들어가는 칸 | [03](lessons/03-buffer-pool.md) |
| 페이지 테이블 | page table | page_id → 프레임(메모리 전용) | [03](lessons/03-buffer-pool.md) |
| pin·dirty | — | 사용 중 표시 / 수정됨 표시 | [03](lessons/03-buffer-pool.md) |
| lock·latch | — | 트랜잭션의 논리 보호 / 스레드의 자료구조 보호 | [03](lessons/03-buffer-pool.md) |
| LRU·CLOCK | Least Recently Used · CLOCK | 가장 오래 안 쓴 것 / 참조 비트로 근사 | [03](lessons/03-buffer-pool.md) |
| LRU-K | LRU with K-th reference | K번째 이전 접근 거리로 판단 | [03](lessons/03-buffer-pool.md) |
| ARC | Adaptive Replacement Cache | 최근·빈도 목록과 유령 목록으로 자동 조정 | [03](lessons/03-buffer-pool.md) |
| 순차 범람 | sequential flooding | 큰 스캔이 핫 페이지를 밀어내는 현상 | [03](lessons/03-buffer-pool.md) |
| O_DIRECT | — | OS 페이지 캐시를 우회하는 I/O | [03](lessons/03-buffer-pool.md) |

## 04 저장 모델과 압축

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| OLTP·OLAP·HTAP | Transaction · Analytical · Hybrid Processing | 짧은 트랜잭션 / 대량 분석 / 둘 다 | [04](lessons/04-storage-models.md) |
| NSM·DSM·PAX | N-ary · Decomposition Storage Model · Partition Attributes Across | 행 저장 / 컬럼 저장 / 행 그룹 안 컬럼 저장 | [04](lessons/04-storage-models.md) |
| 늦은 실체화 | late materialization | 끝까지 컬럼·압축 상태로 처리하고 마지막에 튜플 조립 | [04](lessons/04-storage-models.md) |
| RLE | Run-Length Encoding | (값, 개수) | [04](lessons/04-storage-models.md) |
| 비트 패킹 | bit packing | 필요한 비트 수만 사용 | [04](lessons/04-storage-models.md) |
| 델타 | delta encoding | 이전 값과의 차이 | [04](lessons/04-storage-models.md) |
| 사전 인코딩 | dictionary encoding | 값 → 정수 코드 | [04](lessons/04-storage-models.md) |
| 비트맵 인코딩 | bitmap encoding | 값마다 비트 벡터 | [04](lessons/04-storage-models.md) |

## 05 해시 테이블

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 부하율 | load factor | 채워진 칸 / 전체 칸 | [05](lessons/05-hash-tables.md) |
| 선형 탐사 | linear probing | 충돌 시 다음 칸 | [05](lessons/05-hash-tables.md) |
| 묘비 | tombstone | 삭제 표시 칸 | [05](lessons/05-hash-tables.md) |
| 로빈 후드 | Robin Hood hashing | 더 멀리 온 키가 자리 차지 | [05](lessons/05-hash-tables.md) |
| 쿠쿠 해싱 | cuckoo hashing | 해시 함수 2개, 쫓아내기 | [05](lessons/05-hash-tables.md) |
| 확장 해싱 | extendible hashing | 디렉터리(전역 깊이) + 버킷(지역 깊이) | [05](lessons/05-hash-tables.md) |
| 선형 해싱 | linear hashing | split 포인터 순서대로 분할 | [05](lessons/05-hash-tables.md) |

## 06 B+트리와 인덱스

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| B+트리 | B+ tree | 리프에만 값, 리프끼리 연결된 자가 균형 트리 | [06](lessons/06-indexes.md) |
| 팬아웃 | fan-out | 노드당 자식 수 | [06](lessons/06-indexes.md) |
| 분할·병합 | split · merge | 넘치면 둘로 / 절반 미만이면 합침 | [06](lessons/06-indexes.md) |
| 클러스터드 인덱스 | clustered index | 테이블이 인덱스 순서로 저장 | [06](lessons/06-indexes.md) |
| 커버링 인덱스 | covering index | 인덱스만으로 쿼리 응답 | [06](lessons/06-indexes.md) |
| skip scan | — | 복합 키 첫 컬럼 없이 뒤 컬럼으로 조회 | [06](lessons/06-indexes.md) |
| 블룸 필터 | Bloom filter | "확실히 없음" 또는 "아마 있음" | [06](lessons/06-indexes.md) |
| 트라이·ART | trie · Adaptive Radix Tree | 키 앞부분을 공유하는 트리 / 적응형 기수 트리 | [06](lessons/06-indexes.md) |
| 역인덱스 | inverted index | 단어 → 문서 목록 | [06](lessons/06-indexes.md) |
| HNSW·IVF | Hierarchical Navigable Small World · Inverted File Index | 벡터 근사 검색 인덱스 | [06](lessons/06-indexes.md) |

## 07 인덱스 동시성

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 물리적 정확성 | physical correctness | 포인터가 올바름 | [07](lessons/07-index-concurrency.md) |
| 스핀락·mutex | spinlock · mutex | 반복 시도 / 커널 대기열 | [07](lessons/07-index-concurrency.md) |
| 읽기-쓰기 latch | reader-writer latch | 읽기끼리 공유, 쓰기 단독 | [07](lessons/07-index-concurrency.md) |
| 래치 크래빙 | latch crabbing | 자식이 안전하면 조상 latch 해제 | [07](lessons/07-index-concurrency.md) |
| 안전한 노드 | safe node | 삽입·삭제해도 분할·병합 안 되는 노드 | [07](lessons/07-index-concurrency.md) |
| 낙관적 크래빙 | optimistic latch crabbing | 리프 직전까지 읽기 latch, 실패 시 재시작 | [07](lessons/07-index-concurrency.md) |
| no-wait | — | latch를 못 잡으면 자기 작업 포기 후 재시도 | [07](lessons/07-index-concurrency.md) |

## 08 정렬과 집계

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| run·패스 | run · pass | 정렬된 묶음 / 전체를 한 번 읽고 쓰기 | [08](lessons/08-sorting-aggregation.md) |
| 외부 병합 정렬 | external merge sort | 패스 0 정렬 후 (B−1)-way 병합 | [08](lessons/08-sorting-aggregation.md) |
| 이중 버퍼링 | double buffering | 처리와 다음 읽기를 겹침 | [08](lessons/08-sorting-aggregation.md) |
| top-N 힙 | top-N heap sort | 크기 N 힙으로 한 번 스캔 | [08](lessons/08-sorting-aggregation.md) |
| 외부 해시 집계 | external hash aggregation | h1 분할 → 파티션별 h2 해시 테이블 | [08](lessons/08-sorting-aggregation.md) |

## 09 조인 알고리즘

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| outer·inner | — | 바깥·안쪽 입력 | [09](lessons/09-joins.md) |
| 블록 중첩 루프 | block nested loop join | 바깥 블록마다 안쪽을 한 번 스캔 | [09](lessons/09-joins.md) |
| 인덱스 중첩 루프 | index nested loop join | 바깥 행마다 안쪽 인덱스 탐색 | [09](lessons/09-joins.md) |
| 정렬-병합 조인 | sort-merge join | 정렬 후 두 커서 병합 | [09](lessons/09-joins.md) |
| 해시 조인 | hash join | build + probe | [09](lessons/09-joins.md) |
| Grace·하이브리드 해시 | Grace hash join · hybrid hash join | 양쪽 분할 후 파티션별 조인 / 일부 파티션은 메모리에서 바로 | [09](lessons/09-joins.md) |
| 블룸 조인 | Bloom join | build 쪽 블룸 필터로 probe 사전 필터링 | [09](lessons/09-joins.md) |

## 10 쿼리 실행

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 파이프라인·브레이커 | pipeline · pipeline breaker | 멈춤 없이 흐르는 연산자 연쇄 / 입력을 다 받아야 하는 연산자 | [10](lessons/10-query-execution.md) |
| 반복자 | Volcano | next()가 튜플 하나 | [10](lessons/10-query-execution.md) |
| 물질화 | materialization | 결과 전체를 한 번에 | [10](lessons/10-query-execution.md) |
| 벡터화 | vectorization | next()가 배치 | [10](lessons/10-query-execution.md) |
| pull·push | — | 위에서 당김 / 아래에서 밀어냄 | [10](lessons/10-query-execution.md) |
| zone map | — | 블록별 최솟값·최댓값 등 | [10](lessons/10-query-execution.md) |
| 핼러윈 문제 | Halloween problem | 갱신한 행을 스캔에서 다시 만나 중복 갱신 | [10](lessons/10-query-execution.md) |
| exchange | — | Gather, Distribute, Repartition | [10](lessons/10-query-execution.md) |

## 11 쿼리 최적화

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 바인더 | binder | 이름 → 카탈로그 ID | [11](lessons/11-query-optimization.md) |
| 논리·물리 계획 | logical plan · physical plan | 무엇 / 어떻게 | [11](lessons/11-query-optimization.md) |
| 카디널리티·선택도 | cardinality · selectivity | 출력 행 수 / 통과 비율 | [11](lessons/11-query-optimization.md) |
| 등폭·등깊이 히스토그램 | equi-width · equi-depth histogram | 버킷 폭이 같음 / 인원이 같음 | [11](lessons/11-query-optimization.md) |
| 독립·균등·포함 가정 | independence · uniformity · inclusion assumptions | 추정을 위한 세 가정 | [11](lessons/11-query-optimization.md) |
| Selinger | — | 상향식 동적 계획법(System R) | [11](lessons/11-query-optimization.md) |
| Cascades | — | 하향식 탐색 + 메모 테이블 | [11](lessons/11-query-optimization.md) |
| GEQO | Genetic Query Optimizer | PostgreSQL 유전 알고리즘 조인 탐색 | [11](lessons/11-query-optimization.md) |

## 12 동시성 제어와 2PL

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| ACID | Atomicity · Consistency · Isolation · Durability | 원자성, 일관성, 격리성, 지속성 | [12](lessons/12-concurrency-2pl.md) |
| 직렬 가능 | serializable | 어떤 직렬 실행과 결과가 같음 | [12](lessons/12-concurrency-2pl.md) |
| 충돌 | conflict | 다른 트랜잭션, 같은 객체, 하나 이상 쓰기 | [12](lessons/12-concurrency-2pl.md) |
| 선행 그래프 | precedence graph | 충돌 순서 간선. 순환 없으면 충돌 직렬 가능 | [12](lessons/12-concurrency-2pl.md) |
| 2PL·강한 엄격 2PL | two-phase locking · strong strict 2PL | 늘리기 → 줄이기 / 모든 잠금을 끝에 해제 | [12](lessons/12-concurrency-2pl.md) |
| 대기 그래프 | waits-for graph | 교착 탐지용 | [12](lessons/12-concurrency-2pl.md) |
| wait-die·wound-wait | — | 타임스탬프 기반 교착 예방 | [12](lessons/12-concurrency-2pl.md) |
| 의도 잠금 | intention lock | IS, IX, SIX | [12](lessons/12-concurrency-2pl.md) |

## 13 낙관적 제어와 MVCC

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| OCC | Optimistic Concurrency Control | 읽기 → 검증 → 쓰기 | [13](lessons/13-occ-mvcc.md) |
| 팬텀 | phantom | 조건 조회 사이에 새 행 등장 | [13](lessons/13-occ-mvcc.md) |
| gap·키 범위 잠금 | gap lock · key-range lock | 인덱스 키 사이 구간 잠금 | [13](lessons/13-occ-mvcc.md) |
| 격리 수준 | isolation level | SERIALIZABLE, REPEATABLE READ, READ COMMITTED, READ UNCOMMITTED | [13](lessons/13-occ-mvcc.md) |
| 스냅샷 격리 | snapshot isolation | 시작 시점 스냅숏 + first-committer-wins | [13](lessons/13-occ-mvcc.md) |
| 쓰기 치우침 | write skew | SI가 허용하는 비직렬 결과 | [13](lessons/13-occ-mvcc.md) |
| 추가 전용·시간 여행·델타 | append-only · time-travel · delta storage | MVCC 버전 저장 방식 | [13](lessons/13-occ-mvcc.md) |
| GC·VACUUM | garbage collection | 볼 수 없는 버전 회수 | [13](lessons/13-occ-mvcc.md) |

## 14 로깅과 복구

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| undo·redo | — | 취소 / 재적용 | [14](lessons/14-logging-recovery.md) |
| steal·force | — | 미커밋 페이지 기록 허용 / 커밋 전 페이지 기록 강제 | [14](lessons/14-logging-recovery.md) |
| WAL | Write-Ahead Log | 페이지보다 로그 먼저 | [14](lessons/14-logging-recovery.md) |
| 그림자 페이징 | shadow paging | 사본 수정 후 루트 포인터 교체 | [14](lessons/14-logging-recovery.md) |
| 그룹 커밋 | group commit | 여러 커밋을 fsync 한 번에 | [14](lessons/14-logging-recovery.md) |
| 물리·논리·물리논리 로그 | physical · logical · physiological logging | 바이트 / SQL / 페이지+슬롯 단위 | [14](lessons/14-logging-recovery.md) |
| fuzzy 체크포인트 | fuzzy checkpoint | 멈추지 않고 ATT·DPT를 기록 | [14](lessons/14-logging-recovery.md) |
| LSN 종류 | log sequence number types | pageLSN, flushedLSN, recLSN, lastLSN | [14](lessons/14-logging-recovery.md) |
| ARIES | Algorithms for Recovery and Isolation Exploiting Semantics | 분석 → 재실행 → 취소 | [14](lessons/14-logging-recovery.md) |
| CLR | Compensation Log Record | 취소를 기록한 보상 로그 | [14](lessons/14-logging-recovery.md) |

## 15 분산 데이터베이스

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| shared nothing·disk | — | 노드별 저장 / 공유 저장소 + 무상태 노드 | [15](lessons/15-distributed.md) |
| 수평 분할(샤딩) | horizontal partitioning (sharding) | 행 단위로 노드에 분배 | [15](lessons/15-distributed.md) |
| 일관 해싱·랑데부 해싱 | consistent hashing · rendezvous hashing | 원 위 다음 노드 / 점수 최댓값 노드 | [15](lessons/15-distributed.md) |
| primary-replica·multi-primary | — | 한 곳에서만 쓰기 / 어디서나 쓰기 | [15](lessons/15-distributed.md) |
| 동기·비동기 복제 | synchronous · asynchronous replication | ACK 기다림 / 안 기다림 | [15](lessons/15-distributed.md) |
| 2PC | two-phase commit | 준비 투표 → 커밋, 전원 동의 | [15](lessons/15-distributed.md) |
| Paxos·Raft | — | 과반 동의 합의 | [15](lessons/15-distributed.md) |
| CAP·PACELC | Consistency · Availability · Partition tolerance (Else Latency/Consistency) | 분할 시 C와 A / 평소 지연과 일관성 | [15](lessons/15-distributed.md) |
| 브로드캐스트·셔플 조인 | broadcast join · shuffle join | 작은 쪽 복사 / 양쪽 재분배 | [15](lessons/15-distributed.md) |
