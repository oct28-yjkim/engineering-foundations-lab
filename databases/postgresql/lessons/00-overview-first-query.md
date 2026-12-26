# 00. PostgreSQL 한눈에 보기와 첫 쿼리

[학습 순서](../learning-path.md) · [다음: 01 저장소와 WAL →](01-storage-wal.md)

쇼핑몰에 주문이 10만 건 있습니다. 그중 한국으로 배송하는 주문만 골라서 결제, 배송, 취소, 대기 상태별로 몇 건씩인지 물었습니다. PostgreSQL이 돌려준 답은 딱 네 줄입니다.

그 네 줄만 보면 얼마나 많은 일을 했을지 짐작하기 어렵습니다. 한국 주문이 있는 곳을 미리 알고 찾아갔을 수도 있고, 주문을 처음부터 끝까지 하나씩 확인했을 수도 있죠. **결과가 같아도 읽어야 할 양은 크게 달라집니다.**

그래서 같은 질문을 한 번 더 하되 이번에는 `EXPLAIN ANALYZE`를 붙여 봅니다. 쿼리를 실행하면서 중간에 몇 행을 읽고 걸러 냈는지 보여 달라는 뜻입니다. 첫 실습에서는 답으로 받은 네 줄만 가지고도 이 기록이 맞는지 검산할 수 있습니다.

그런데 이 계산은 명령을 입력한 터미널에서 할까요, 서버에서 할까요? 실습을 시작하면 먼저 서버에 접속할 때마다 내 요청을 맡는 프로세스가 어떻게 생기는지 살펴보겠습니다.

[용어 사전](../glossary.md) · [공식 문서: 아키텍처 개요](https://www.postgresql.org/docs/18/tutorial-arch.html) · [쿼리 처리 경로](https://www.postgresql.org/docs/18/overview.html)

이 강의를 마치면:

- 컨테이너 안에서 PostgreSQL 프로세스를 직접 보고 각자 무엇을 하는지 말할 수 있습니다.
- SQL 한 줄이 파싱 → 계획 → 실행을 거쳐 결과가 되는 경로를 설명합니다.
- `EXPLAIN ANALYZE`로 쿼리가 실제로 무엇을 했는지 읽기 시작합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| postmaster | 건물 안내 데스크 | 최초 프로세스(PID 1). 접속을 받으면 backend를 새로 만들어 넘김 |
| backend | 손님 전담 직원 | 접속 하나를 맡는 전용 프로세스. SQL 파싱부터 실행까지 함 |
| shared buffers | 공용 작업대 | 모든 backend가 같이 쓰는 8KB 페이지 캐시 (기본 128MB) |
| WAL | 영수증 철 | 데이터를 바꾸기 전에 "무엇을 바꿨나"를 순서대로 적는 로그 |
| checkpointer | 정기 정리 담당 | 작업대(메모리)에서 바뀐 페이지를 데이터 파일로 내려씀 |
| autovacuum | 청소 담당 | 더 이상 아무도 안 보는 옛 행 버전을 치움 ([05강](05-vacuum-hot.md)) |
| planner | 길 찾기 앱 | 같은 결과를 내는 여러 방법 중 비용이 가장 낮아 보이는 방법을 고름 |
| `EXPLAIN ANALYZE` | 블랙박스 영상 | 선택한 계획대로 쿼리를 실제로 실행하고 각 단계에서 처리한 행 수와 걸린 시간을 보여 줍니다. |

## 2. 구조

**그림 0-1. 물리 구조: postmaster·backend·공유 메모리·백그라운드 프로세스**

```mermaid
flowchart TB
    APP["psql / 애플리케이션"] -- "TCP 5432 접속" --> PM["postmaster<br/>(PID 1)"]
    PM -- "fork" --> B1["backend #1"]
    PM -- "fork" --> B2["backend #2"]
    subgraph SHM["공유 메모리"]
        SB[("shared buffers<br/>8KB 페이지 캐시")]
        WB[("WAL buffers")]
        LK[("잠금 테이블")]
    end
    B1 --> SB
    B2 --> SB
    B1 --> WB
    B1 --- LK
    B2 --- LK
    subgraph BG["백그라운드 프로세스"]
        WW["walwriter"]
        CP["checkpointer"]
        BW["background writer"]
        AV["autovacuum launcher<br/>→ worker"]
        IO["io worker ×3<br/>(PG18 비동기 I/O)"]
    end
    WB --> WW --> WAL[("pg_wal/<br/>WAL 파일")]
    SB --> CP --> DATA[("base/<br/>데이터 파일")]
    SB --> BW --> DATA
    IO --> DATA
    AV --> SB
```

**그림 0-2. 논리 구조: 클러스터 안 데이터베이스·스키마·객체**

```mermaid
flowchart LR
    CL["클러스터<br/>PGDATA 하나 · 포트 5432"] --> DB1["데이터베이스 lab"]
    CL --> DB2["데이터베이스 postgres"]
    CL --> RO["롤 lab<br/>클러스터 전체에서 공용"]
    DB1 --> S1["스키마 public"]
    DB1 --> S2["스키마 commerce<br/>예제 주문 데이터"]
    DB1 --> S3["스키마 dd<br/>강의 실험용"]
    DB1 --> SC["시스템 카탈로그<br/>pg_catalog · information_schema"]
    S3 --> T["테이블 dd.acct"]
    S3 --> I["인덱스 · 뷰 · 시퀀스"]
    RO -. "GRANT로 권한" .-> S3
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class CL,DB1,DB2 ctrl
    class T,I store
    class SC ext
```

| 프로세스 | 하는 일 | 멈추면 |
| --- | --- | --- |
| postmaster | 접속 받기, backend·백그라운드 프로세스 띄우기, 죽은 자식 감지 | 서버 전체 중단 |
| backend | SQL 파싱·계획·실행, 결과 전송 | 그 접속만 끊김. 단 비정상 종료 시 postmaster가 모든 backend를 재시작하고 복구 실행 |
| walwriter | WAL 버퍼를 주기적으로 디스크에 씀 | commit 시 backend가 직접 씀 (느려짐) |
| checkpointer | 주기적으로 바뀐 페이지를 모두 내려쓰고 "여기까지 반영됨" 표시 | WAL이 계속 쌓이고, 장애 후 복구 시간이 길어짐 |
| background writer | 빈 버퍼를 미리 만들어 둠 | backend가 직접 페이지를 내려써야 해서 느려짐 |
| autovacuum | 죽은 행 정리, 통계 갱신, XID 동결 | 테이블이 부풀고 계획이 나빠짐 |
| io worker | PG18 `io_method=worker`의 비동기 읽기 담당 | `io_method=sync`로 바꾸면 사라짐 |

## 3. 동작 흐름: SQL 한 줄이 결과가 되기까지

**그림 0-3a. 동작 흐름: 접속부터 SELECT 실행 계획까지**

```mermaid
sequenceDiagram
    autonumber
    participant C as psql
    participant PM as postmaster
    participant B as backend
    C->>PM: 접속 (사용자·DB·비밀번호)
    PM->>B: fork, 인증 확인 후 접속 넘김
    C->>B: SELECT status, count(*) ... GROUP BY status
    B->>B: parse (문법 검사) → analyze (테이블·컬럼 확인)
    B->>B: rewrite (뷰·규칙 펼치기)
    B->>B: plan (통계로 비용 계산, 가장 싼 계획 선택)
```

계획을 실행하려면 페이지가 필요합니다. 메모리에 있는지에 따라 읽는 경로가 달라집니다.

**그림 0-3b. 동작 흐름: 캐시 여부에 따른 읽기와 결과 반환**

```mermaid
sequenceDiagram
    autonumber
    participant C as psql
    participant B as backend
    participant SB as shared buffers
    participant D as 데이터 파일
    B->>SB: 필요한 페이지 요청
    alt 이미 메모리에 있음 (shared hit)
        SB-->>B: 페이지
    else 없음 (read)
        SB->>D: 8KB 페이지 읽기
        D-->>SB: 페이지
        SB-->>B: 페이지
    end
    B->>B: execute (Seq Scan → HashAggregate → Sort)
    B-->>C: 결과 행 4개
```

`EXPLAIN (ANALYZE, BUFFERS)`의 `shared hit`은 4~5단계에서 메모리에서 바로 찾은 페이지 수, `read`는 디스크(OS 캐시 포함)에서 가져온 페이지 수입니다.

## 4. 기능 한눈에

| 기능 | 대표 명령 |
| --- | --- |
| 버전·설정 보기 | `SELECT version();`, `SHOW shared_buffers;`, `SELECT name, setting FROM pg_settings WHERE name LIKE '%wal%';` |
| 누가 접속했나 | `SELECT pid, backend_type, state, query FROM pg_stat_activity;` |
| 실행 계획 | `EXPLAIN`, `EXPLAIN (ANALYZE, BUFFERS)` |
| 테이블·인덱스 크기 | `SELECT pg_size_pretty(pg_total_relation_size('commerce.orders'));` |
| 설정 바꾸기 | `ALTER SYSTEM SET work_mem = '16MB'; SELECT pg_reload_conf();` (일부는 재시작 필요) |
| psql 메타 명령 | `\dt commerce.*`, `\d commerce.orders`, `\di`, `\x`, `\timing on` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 필터는 주문을 고르고 집계는 그 주문들을 묶습니다. 실행 계획에서 각 작업이 처리한 행 수를 따로 확인할 수 있습니다.

1. **Skydive에 요청** “결과는 네 줄인데 DB는 몇 행을 읽었을까요? 우선 비교할 두 조건만 화면에서 짚고 내 예측을 기다려 줘.”
2. **직접 실습** 아래 준비 절차를 마치고 첫 결과를 확인하세요. LAB 0-3의 첫 조회와 EXPLAIN 결과만 대조합니다. 상태별 건수 4개를 합하고 Seq Scan의 actual rows, Rows Removed by Filter를 찾아보세요. 재시작과 볼륨 정리는 제외하세요.
3. **결과 확인** 4,811 + 4,825 + 4,937 + 5,017 = 19,590건입니다. 제외한 80,410건을 더하면 100,000건입니다. 집계 후에는 네 상태만 남습니다. Skydive에 판단의 근거가 된 줄을 짚어 달라고 하세요.

**마무리 질문** 결과가 네 줄이라는 사실만으로 네 행만 읽었다고 말할 수 없는 이유를 설명해 보세요.

실행기 계획 · 출력 대조 4 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

준비물: Docker Engine(또는 Docker Desktop + WSL2), 이 저장소. 모든 명령은 **저장소 루트**에서 실행합니다.

```bash
source databases/postgresql/labs/env.sh   # 저장소 루트에서
lab_up                                   # 기동 + Healthy 대기 + 실험 스키마 dd
```

예상 출력:

<!-- lab: expect -->
```text
준비 완료: PostgreSQL 18.7, commerce.orders 100000행
```

처음 기동하면 사용자 1만 명·주문 10만 건·주문 항목 30만 건이 자동으로 만들어집니다(약 10초).

### LAB 0-1. 버전과 데이터 확인

```bash
pg -c "SELECT version();" -c "SELECT count(*) FROM commerce.orders;"
pg -c "SHOW shared_buffers" -c "SHOW max_connections" -c "SHOW data_directory" -c "SHOW io_method"
```

예상 출력(PostgreSQL 18.7):

<!-- lab: expect -->
```text
                                                      version
--------------------------------------------------------------------------------------------------------------------
 PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5) on x86_64-pc-linux-gnu, compiled by gcc (Debian 14.2.0-19) 14.2.0, 64-bit
(1 row)

 count
--------
 100000
(1 row)

 shared_buffers
----------------
 128MB
(1 row)

 max_connections
-----------------
 100
(1 row)

        data_directory
-------------------------------
 /var/lib/postgresql/18/docker
(1 row)

 io_method
-----------
 worker
(1 row)
```

### LAB 0-2. 프로세스 구조 직접 보기

```bash
pgsh 'ps -o pid,ppid,cmd -u postgres'
pg -c "SELECT pid, backend_type FROM pg_stat_activity ORDER BY backend_type;"
```

예상 출력:

<!-- lab: expect -->
```text
    PID    PPID CMD
      1       0 postgres -c shared_preload_libraries=pg_stat_statements -c track_io_timing=on
     82       1 postgres: io worker 0
     83       1 postgres: io worker 1
     84       1 postgres: io worker 2
     85       1 postgres: checkpointer
     86       1 postgres: background writer
     88       1 postgres: walwriter
     89       1 postgres: autovacuum launcher
     90       1 postgres: logical replication launcher
 pid |         backend_type
-----+------------------------------
  89 | autovacuum launcher
  86 | background writer
  85 | checkpointer
 139 | client backend
  83 | io worker
  82 | io worker
  84 | io worker
  90 | logical replication launcher
  88 | walwriter
(9 rows)
```

`client backend` 한 줄이 지금 이 SELECT를 실행하는 backend입니다.

모든 프로세스의 PPID가 1(postmaster)입니다. `ps`에는 `client backend`가 없습니다. `ps`를 실행하는 동안에는 psql 접속이 없었기 때문입니다. 접속마다 프로세스가 새로 생기는지 확인합니다.

```bash
for i in 1 2 3; do pg -Atc "SELECT pg_backend_pid()"; done
```

세 번 모두 다른 PID가 나옵니다. 접속 → fork → 종료가 매번 반복된 것입니다. 접속 비용이 크기 때문에 실제 서비스는 커넥션 풀(PgBouncer, 애플리케이션 풀)을 씁니다([07강](07-operations.md)).

### LAB 0-3. 첫 실행 계획 읽기

첫 번째 명령의 `WHERE`는 배송 국가가 한국인 주문을 고릅니다. `GROUP BY status`는 골라낸 주문을 상태별로 묶고, `count(*)`는 각 묶음에 몇 건이 들었는지 셉니다. 두 번째 명령은 같은 작업을 다시 실행하면서 PostgreSQL이 중간에 몇 행을 처리했는지도 보여 달라는 요청입니다.

```bash
pg -c "SELECT status, count(*) FROM commerce.orders WHERE shipping_country = 'KR' GROUP BY status ORDER BY 1;"
pg -c "EXPLAIN (ANALYZE, BUFFERS, COSTS OFF, TIMING OFF)
       SELECT status, count(*) FROM commerce.orders WHERE shipping_country = 'KR' GROUP BY status ORDER BY 1;"
```

예상 출력:

<!-- lab: expect -->
```text
  status   | count
-----------+-------
 cancelled |  4811
 paid      |  4825
 pending   |  4937
 shipped   |  5017
(4 rows)

                          QUERY PLAN
---------------------------------------------------------------
 Sort (actual rows=4.00 loops=1)
   Sort Key: status
   Sort Method: quicksort  Memory: 25kB
   Buffers: shared hit=962
   ->  HashAggregate (actual rows=4.00 loops=1)
         Group Key: status
         Batches: 1  Memory Usage: 32kB
         Buffers: shared hit=959
         ->  Seq Scan on orders (actual rows=19590.00 loops=1)
               Filter: (shipping_country = 'KR'::bpchar)
               Rows Removed by Filter: 80410
               Buffers: shared hit=959
 Planning:
   Buffers: shared hit=96
 Planning Time: 0.480 ms
 Execution Time: 14.708 ms
(16 rows)
```

먼저 위쪽 결과를 더해 보세요. 취소 4,811건, 결제 4,825건, 대기 4,937건, 배송 5,017건을 합하면 **19,590건**입니다. 아래쪽에서 같은 숫자를 찾아보면 `Seq Scan` 옆에 `actual rows=19590.00`이라고 나옵니다. 이어서 `Rows Removed by Filter`의 80,410건까지 더하면 처음 확인한 10만 건이 됩니다.

이제 계획을 **아래에서 위로** 읽어 봅시다. ① `Seq Scan`이 orders의 959페이지(약 7.5MB)를 처음부터 끝까지 읽어 KR 주문 19,590건만 남기고, ② `HashAggregate`가 status별로 묶어 4행을 만들고, ③ `Sort`가 정렬합니다. `shared hit=959`는 959페이지 모두 메모리에서 찾았다는 뜻입니다. 같은 명령을 서버 재시작 직후에 실행하면 `read=`가 나타납니다.

```bash
docker compose -f "$PG_COMPOSE_FILE" restart postgres
pg -c "EXPLAIN (ANALYZE, BUFFERS, COSTS OFF, TIMING OFF) SELECT count(*) FROM commerce.orders;" | grep -m1 Buffers
```

예상 출력: `Buffers: shared read=959` 처럼 `read`가 보입니다. 재시작으로 shared buffers가 비었기 때문입니다.

### 정리

이 강의에서는 만든 객체가 없습니다. 서버는 다음 강의에서 계속 씁니다. 완전히 끄려면 `docker compose -f databases/postgresql/compose.yaml down`(데이터 유지), 데이터까지 지우려면 `down -v`입니다.

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 접속 하나 = 프로세스 하나 | 접속 수천 개면 메모리·문맥 전환 비용이 커지고 `max_connections`(기본 100)에서 거절 | 커넥션 풀 사용, 접속 수 상한을 앱에서 관리 |
| 한 쿼리는 기본적으로 CPU 코어 하나 | 큰 집계가 코어 하나만 씀 | 병렬 쿼리(`max_parallel_workers_per_gather`)는 큰 테이블 스캔에서만 자동으로 켜짐 |
| shared buffers 기본 128MB | 데이터가 크면 디스크 읽기 증가 | 운영 서버는 보통 RAM의 25% 정도부터 시작해 측정으로 조정 |
| 설정마다 반영 시점이 다름 | `ALTER SYSTEM` 후 값이 안 바뀐 것처럼 보임 | `SELECT name, context, pending_restart FROM pg_settings WHERE name='...'`로 `postmaster`(재시작 필요)인지 확인 |
| `postgres:18` 같은 메이저 태그는 계속 바뀜 | 몇 달 뒤 다른 마이너 버전이 받아짐 | 이 코스는 `postgres:18.7-trixie`처럼 패치와 OS 배포판까지 고정(PostgreSQL은 `18.7`의 7이 패치 번호). 더 엄격하게는 `docker image inspect postgres:18.7-trixie --format '{{index .RepoDigests 0}}'`로 digest를 기록 |
| backend 하나가 비정상 종료되면 | postmaster가 **모든 접속을 끊고** 복구 후 재시작 | 확장(extension)·C 함수는 검증된 것만 설치 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `lab_up` 후 바로 `relation "commerce.orders" does not exist` | 초기 데이터 생성이 끝나지 않음. 이 저장소의 compose는 `pg_isready -h 127.0.0.1`로 초기화가 끝나야 Healthy가 되도록 고침. 옛 설정이면 `docker compose logs postgres`에서 `ready to accept connections`가 두 번 나올 때까지 대기 |
| `port is already allocated` (5432) | 호스트에 다른 PostgreSQL이 있음. `sudo ss -ltnp | grep 5432`로 확인 후 중지하거나 compose의 포트를 `127.0.0.1:15432:5432`로 변경 |
| `Cannot connect to the Docker daemon` | Docker 서비스 시작: `sudo systemctl start docker`, WSL2는 Docker Desktop의 WSL integration 켜기 |
| `toomanyrequests` (이미지 받기 실패) | Docker Hub 익명 다운로드 한도. `docker login` 후 재시도 |
| `FATAL: sorry, too many clients already` | `SELECT count(*), state FROM pg_stat_activity GROUP BY 2;`로 어떤 접속이 자리를 차지하는지 확인 ([07강](07-operations.md)) |

## 확인 문제

1. psql 접속 3개를 동시에 열면 컨테이너 안의 `postgres` 프로세스는 몇 개 늘어날까요?
2. `EXPLAIN ANALYZE`에서 `Buffers: shared hit=959`와 `shared read=959`의 차이는?
3. checkpointer가 오래 멈춰 있으면 어떤 일이 생길까요?

<details><summary>답 보기</summary>

1. 3개입니다. 접속마다 postmaster가 backend 프로세스를 하나씩 fork합니다.
2. hit은 shared buffers(메모리)에서 바로 찾은 페이지, read는 메모리에 없어서 OS(디스크 또는 OS 페이지 캐시)에서 읽어 온 페이지입니다.
3. 바뀐 페이지가 데이터 파일에 반영되지 않으니 WAL을 지울 수 없어 `pg_wal`이 계속 커지고, 장애가 나면 마지막 checkpoint부터 다시 적용할 WAL이 많아 복구가 오래 걸립니다([01강](01-storage-wal.md)).

</details>

---

[학습 순서](../learning-path.md) · [다음: 01 저장소와 WAL →](01-storage-wal.md)
