# 02. 버퍼 풀·redo·undo·MVCC 딥다이브 — 내구성과 가시성을 나눠 보기

[← 01 저장 구조](01-foundations-storage.md) · [학습 순서](../learning-path.md) · [다음: 03 잠금과 트랜잭션 →](03-locking-transactions.md)

[용어 사전](../glossary.md) · [공식 문서: 버퍼 풀](https://dev.mysql.com/doc/refman/8.4/en/innodb-buffer-pool.html) · [redo 로그](https://dev.mysql.com/doc/refman/8.4/en/innodb-redo-log.html) · [체크포인트](https://dev.mysql.com/doc/refman/8.4/en/innodb-checkpoints.html) · [다중 버전](https://dev.mysql.com/doc/refman/8.4/en/innodb-multi-versioning.html) · [일관된 읽기](https://dev.mysql.com/doc/refman/8.4/en/innodb-consistent-read.html)

**한 줄 요약:** InnoDB는 페이지를 **버퍼 풀**에서 고치고, 고친 내용을 **redo**에 먼저 적어 커밋을 보장합니다(WAL). 데이터 파일은 나중에 내려 씁니다. 동시에 고치기 전 값을 **undo**에 남겨, 다른 트랜잭션이 자기 **읽기 뷰(read view)** 시점의 옛 버전을 읽게 합니다. "커밋이 디스크에 남았나"(내구성)와 "누가 무엇을 보나"(가시성)는 서로 다른 장치가 맡습니다.

이 강의를 마치면:

- UPDATE 2만 행이 redo를 얼마나 쓰는지 LSN으로 재고, 체크포인트가 뒤따라오는 것을 봅니다.
- REPEATABLE READ에서 읽기 뷰가 **첫 일반 SELECT 때** 만들어진다는 것을 시간표로 확인합니다.
- 같은 트랜잭션 안에서 일반 SELECT와 `FOR UPDATE`가 다른 값을 보는 이유를 설명합니다.
- 오래 열린 읽기 뷰가 undo를 쌓는 것을 history list로 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 버퍼 풀 | 작업대 | 페이지 캐시. `innodb_buffer_pool_size`(이 실습 128MiB = 페이지 8192장) |
| LRU 목록 | 자주 쓰는 서류는 앞쪽 | 버퍼 풀 페이지 순서. 새 페이지는 중간(old 구역 37%)에 넣어 한 번 훑는 스캔이 캐시를 밀어내지 않게 함 |
| 더티 페이지 | 고쳤지만 원본 장부에 아직 안 옮긴 장 | 버퍼 풀에서 바뀌었고 `.ibd`에는 아직 옛 내용인 페이지 |
| WAL | 일지 먼저, 장부는 나중 | Write-Ahead Logging. 페이지를 내려 쓰기 전에 그 변경의 redo가 먼저 디스크에 있어야 함 |
| LSN | 일지 쪽번호 | Log Sequence Number. redo에 쓴 바이트 누적 위치 |
| 체크포인트 | "여기까지는 장부에 옮김" 표시 | 이 LSN 이전 변경은 모두 데이터 파일에 반영됨. 장애 복구는 여기서부터 redo를 다시 적용 |
| undo 로그 | 수정 전 사본 | 롤백과 옛 버전 읽기에 쓰는 변경 전 값. undo 테이블스페이스에 저장 |
| MVCC | 시점별 사진 | 다중 버전 동시성 제어. 읽기는 잠금 없이 자기 시점 버전을 봄 |
| 읽기 뷰 | 사진 찍은 순간의 명단 | 만든 순간 "진행 중이던 트랜잭션 목록"과 경계 ID. 이걸로 각 행 버전을 볼지 정함 |
| 일관된 읽기 | 사진 보기 | 잠금 없는 일반 `SELECT`. 읽기 뷰 시점의 버전을 undo로 재구성해 읽음 |
| 현재 읽기 | 실물 보기 | `SELECT ... FOR UPDATE`·`UPDATE`·`DELETE`. 최신 커밋 버전을 읽고 잠금 |
| purge | 오래된 사본 파쇄 | 어떤 읽기 뷰도 필요 없는 undo와 삭제 표시 행을 지우는 백그라운드 작업 |
| history list | 파쇄 대기 서류 더미 | purge를 기다리는 커밋된 트랜잭션 undo 수. 길면 긴 트랜잭션을 의심 |

## 2. 구조

**그림 2-1. 물리 구조: 메모리와 디스크 사이의 쓰기 경로**

```mermaid
flowchart TB
    subgraph MEM["mysqld 메모리"]
        BP["버퍼 풀 128MiB<br/>LRU: young 63% · old 37%"]
        LB["로그 버퍼 64MiB<br/>innodb_log_buffer_size"]
    end
    subgraph THR["백그라운드 스레드"]
        LW["log_writer · log_flusher"]
        PC["page_flush_coordinator<br/>page cleaner"]
        PU["srv_purge"]
    end
    subgraph DISK["볼륨 /var/lib/mysql"]
        REDO[("#35;innodb_redo/<br/>32개 · 합계 100MiB")]
        DBLWR[("#35;ib_16384_0.dblwr<br/>doublewrite")]
        IBD[("efl_lab/acct.ibd")]
        UNDO[("undo_001 · undo_002")]
    end
    LB -->|"쓰기 + 커밋 시 fsync"| LW
    LW -->|"순차 쓰기"| REDO
    BP -.->|"더티 페이지"| PC
    PC -->|"먼저 사본"| DBLWR
    PC -->|"제자리 쓰기"| IBD
    BP -.->|"undo 페이지도 버퍼 풀 경유"| UNDO
    PU -.->|"필요 없는 undo 정리"| UNDO
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class BP,LB,LW,PC,PU proc
    class REDO,DBLWR,IBD,UNDO store
```

redo는 파일 끝에 계속 이어 쓰는 **순차 쓰기**라 빠르고, 데이터 페이지는 흩어진 위치에 쓰는 **무작위 쓰기**라 느립니다. 그래서 커밋은 redo만 기다리고 페이지 쓰기는 미룹니다. 페이지를 쓰다 전원이 끊겨 반쪽만 쓰이면 redo로도 복구가 안 되므로, 페이지 클리너는 doublewrite 파일에 먼저 사본을 씁니다.

**그림 2-2. 논리 구조: 행 버전 사슬과 읽기 뷰**

```mermaid
flowchart LR
    VIEW["읽기 뷰 (A)<br/>만든 시점의 활성 트랜잭션 목록"] -->|"이 버전은 보이나?"| V3
    V3["최신 행<br/>n=30 · DB_TRX_ID=트랜잭션 3"] -->|"DB_ROLL_PTR"| V2["undo: n=20<br/>트랜잭션 2"]
    V2 -->|"DB_ROLL_PTR"| V1["undo: n=10<br/>트랜잭션 1"]
    VIEW -.->|"보이는 첫 버전 반환"| V2
    PURGE["purge"] -.->|"어떤 뷰도 안 보면 삭제"| V1
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class VIEW,PURGE ctrl
    class V3,V2,V1 store
```

행에는 최신 값만 있고, 옛 값은 `DB_ROLL_PTR`이 가리키는 undo 레코드 사슬로 이어집니다. 일관된 읽기는 최신 행부터 사슬을 거슬러 가며 "내 읽기 뷰에서 커밋된 것으로 보이는 첫 버전"을 고릅니다.

| 구성 요소 | 내구성 | 가시성 | 크기·기본값 |
| --- | --- | --- | --- |
| 버퍼 풀 | 아님(메모리) | 최신 페이지 보관 | `innodb_buffer_pool_size` 기본 128MiB |
| redo | **커밋 보장** | 관여 안 함 | `innodb_redo_log_capacity` 기본 100MiB |
| undo | 롤백 보장 | **옛 버전 제공** | 테이블스페이스 2개, 긴 트랜잭션이 있으면 커짐 |
| binlog | 복제·PITR 보장 | 관여 안 함 | [06](06-binlog-replication.md)에서 다룸 |
| doublewrite | 반쪽 페이지 방지 | 관여 안 함 | `innodb_doublewrite=ON` |

## 3. 동작 흐름

<a id="my03"></a>

### 3-1. 커밋과 페이지 쓰기는 따로 간다

**그림 2-3. 동작 흐름: UPDATE 커밋에서 체크포인트까지**

```mermaid
sequenceDiagram
    autonumber
    participant T as 트랜잭션
    participant BP as 버퍼 풀
    participant LB as 로그 버퍼
    participant R as redo 파일
    participant PC as 페이지 클리너
    participant D as .ibd 파일
    T->>BP: 페이지 수정 (더티 표시, undo 기록)
    T->>LB: redo 레코드 (LSN 증가)
    T->>R: COMMIT: 로그 버퍼 쓰기 + fsync
    R-->>T: 커밋 완료 → 클라이언트 OK
    Note over BP,D: 이 시점에 .ibd는 옛 페이지
    PC->>BP: 오래된 더티 페이지 선택
    PC->>D: doublewrite 거쳐 페이지 쓰기
    PC->>R: 체크포인트 LSN 전진
    Note over R: 체크포인트 이전 redo 공간은 재사용 가능
```

`innodb_flush_log_at_trx_commit`이 1(기본)이면 커밋마다 redo를 fsync합니다. 2는 운영체제 캐시까지만 쓰고 fsync는 약 1초마다, 0은 쓰기와 fsync 모두 약 1초마다입니다. 2나 0은 빨라지는 대신 서버 또는 OS가 죽으면 최근 커밋이 사라질 수 있습니다. "정확히 1초 이내 손실"도 보장이 아닙니다.

<a id="my04"></a>

### 3-2. 읽기 뷰는 언제 만들어지나

REPEATABLE READ(기본)에서는 **트랜잭션의 첫 일반 SELECT**가 읽기 뷰를 만들고, 커밋할 때까지 그 뷰를 다시 씁니다. `START TRANSACTION`만으로는 뷰가 생기지 않습니다(`START TRANSACTION WITH CONSISTENT SNAPSHOT`은 바로 만듦). READ COMMITTED는 SELECT마다 새 뷰를 만듭니다.

**그림 2-4. 동작 흐름: RR 트랜잭션 A와 자동 커밋 B (LAB 2-3의 시간표)**

```mermaid
sequenceDiagram
    autonumber
    participant A as 세션 A (RR)
    participant DB as 행 id=1
    participant B as 세션 B (autocommit)
    Note over DB: n=10
    A->>DB: START TRANSACTION (뷰 아직 없음)
    B->>DB: UPDATE n=20 → 커밋
    A->>DB: 첫 SELECT → 뷰 생성 → 20
    B->>DB: UPDATE n=30 → 커밋
    A->>DB: 같은 SELECT → 같은 뷰 → 20
    A->>DB: SELECT ... FOR UPDATE → 현재 읽기 → 30
    A->>DB: UPDATE n=40
    A->>DB: 일반 SELECT → 자기 변경은 보임 → 40
    A->>DB: COMMIT
```

## 4. 기능 한눈에

| 기능 | 대표 명령 |
| --- | --- |
| 버퍼 풀 상태 | `SELECT * FROM information_schema.INNODB_BUFFER_POOL_STATS\G`, `SHOW GLOBAL STATUS LIKE 'Innodb_buffer_pool%';` |
| 버퍼 풀 크기 변경 | `SET GLOBAL innodb_buffer_pool_size = 268435456;`(재시작 없이, 청크 단위로 조정) |
| redo 위치 | `SHOW GLOBAL STATUS LIKE 'Innodb_redo_log%';`(current·flushed·checkpoint LSN) |
| redo 용량 변경 | `SET GLOBAL innodb_redo_log_capacity = 209715200;`(재시작 없이) |
| 엔진 종합 상태 | `SHOW ENGINE INNODB STATUS\G`의 `LOG`, `BUFFER POOL AND MEMORY`, `TRANSACTIONS` |
| 격리 수준 | `SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;` |
| 즉시 뷰 만들기 | `START TRANSACTION WITH CONSISTENT SNAPSHOT;` |
| 긴 트랜잭션 찾기 | `SELECT * FROM information_schema.INNODB_TRX ORDER BY trx_started;` |
| purge 대기량 | `SELECT COUNT FROM information_schema.INNODB_METRICS WHERE NAME = 'trx_rseg_history_len';` |

## 5. LAB

```bash
source databases/mysql/labs/env.sh
lab_up
```

### LAB 2-1. 버퍼 풀 크기와 캐시 적중

2만 행 테이블을 만들고 두 번 훑습니다. 방금 쓴 페이지는 버퍼 풀에 있으므로 디스크 읽기가 거의 늘지 않아야 합니다.

```sql
SET SESSION cte_max_recursion_depth = 20000;
CREATE TABLE acct (id INT PRIMARY KEY, balance INT NOT NULL, pad CHAR(100) NOT NULL DEFAULT '') ENGINE=InnoDB;
INSERT INTO acct
WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM s WHERE n < 20000) SELECT n, 100, '' FROM s;

SELECT POOL_SIZE, POOL_SIZE * 16 / 1024 AS pool_mib FROM information_schema.INNODB_BUFFER_POOL_STATS;
SELECT @@innodb_old_blocks_pct, @@innodb_old_blocks_time;

SELECT VARIABLE_VALUE INTO @req0 FROM performance_schema.global_status WHERE VARIABLE_NAME = 'Innodb_buffer_pool_read_requests';
SELECT VARIABLE_VALUE INTO @rd0 FROM performance_schema.global_status WHERE VARIABLE_NAME = 'Innodb_buffer_pool_reads';
SELECT SUM(balance) FROM acct;
SELECT SUM(balance) FROM acct;
SELECT VARIABLE_VALUE INTO @req1 FROM performance_schema.global_status WHERE VARIABLE_NAME = 'Innodb_buffer_pool_read_requests';
SELECT VARIABLE_VALUE INTO @rd1 FROM performance_schema.global_status WHERE VARIABLE_NAME = 'Innodb_buffer_pool_reads';
SELECT @req1 - @req0 > 1000 AS many_page_requests, @rd1 - @rd0 <= 5 AS almost_no_disk_reads;
```

예상 출력:

<!-- lab: expect -->
```text
+-----------+----------+
| POOL_SIZE | pool_mib |
+-----------+----------+
|      8192 | 128.0000 |
+-----------+----------+
+-------------------------+--------------------------+
| @@innodb_old_blocks_pct | @@innodb_old_blocks_time |
+-------------------------+--------------------------+
|                      37 |                     1000 |
+-------------------------+--------------------------+
+--------------+
| SUM(balance) |
+--------------+
|      2000000 |
+--------------+
+--------------+
| SUM(balance) |
+--------------+
|      2000000 |
+--------------+
+--------------------+----------------------+
| many_page_requests | almost_no_disk_reads |
+--------------------+----------------------+
|                  0 |                    1 |
+--------------------+----------------------+
```

`Innodb_buffer_pool_read_requests`는 "버퍼 풀에 페이지를 요청한 횟수", `Innodb_buffer_pool_reads`는 "버퍼 풀에 없어서 디스크에서 읽은 횟수"입니다. 두 번 훑으며 페이지 요청은 수천 번이었지만 디스크 읽기는 거의 없습니다. 운영에서 `reads / read_requests`가 커지면 작업 데이터가 버퍼 풀보다 크다는 신호입니다.

### LAB 2-2. redo LSN과 체크포인트

2만 행을 한 번에 고치고 redo가 얼마나 늘었는지, 커밋 직후 체크포인트와 더티 페이지가 어떤지 봅니다. 이어서 체크포인트가 이 UPDATE의 redo 끝을 넘어설 때까지 기다립니다.

```bash
gs() { my -N -e "SELECT VARIABLE_VALUE FROM performance_schema.global_status WHERE VARIABLE_NAME = '$1'"; }
L0=$(gs Innodb_redo_log_current_lsn)
# UPDATE와 같은 접속에서 커밋 직후 값을 바로 읽음
read -r L1 C1 D1 < <(my -N efl_lab -e "UPDATE acct SET balance = balance + 1;
  SELECT MAX(IF(VARIABLE_NAME = 'Innodb_redo_log_current_lsn', VARIABLE_VALUE, NULL)),
         MAX(IF(VARIABLE_NAME = 'Innodb_redo_log_checkpoint_lsn', VARIABLE_VALUE, NULL)),
         MAX(IF(VARIABLE_NAME = 'Innodb_buffer_pool_pages_dirty', VARIABLE_VALUE, NULL))
  FROM performance_schema.global_status
  WHERE VARIABLE_NAME IN ('Innodb_redo_log_current_lsn', 'Innodb_redo_log_checkpoint_lsn', 'Innodb_buffer_pool_pages_dirty')")
echo "redo 증가 1MB 이상: $([ $((L1 - L0)) -gt 1000000 ] && echo 예 || echo 아니오)"
echo "커밋 직후 체크포인트가 UPDATE 끝보다 뒤: $([ "$C1" -lt "$L1" ] && echo 예 || echo 아니오)"
echo "커밋 직후 더티 페이지 있음: $([ "$D1" -gt 0 ] && echo 예 || echo 아니오)"
for i in $(seq 1 60); do
  [ "$(gs Innodb_redo_log_checkpoint_lsn)" -ge "$L1" ] && break
  sleep 1
done
echo "잠시 뒤 체크포인트가 UPDATE 끝을 넘음: $([ "$(gs Innodb_redo_log_checkpoint_lsn)" -ge "$L1" ] && echo 예 || echo 아니오)"
```

예상 출력:

<!-- lab: expect -->
```text
redo 증가 1MB 이상: 예
커밋 직후 체크포인트가 UPDATE 끝보다 뒤: 예
커밋 직후 더티 페이지 있음: 예
잠시 뒤 체크포인트가 UPDATE 끝을 넘음: 예
```

내 환경에서 redo는 약 1.7MB(행당 약 85바이트) 늘었습니다. 커밋은 끝났지만 체크포인트는 아직 뒤에 있고 더티 페이지가 남아 있습니다. 즉 **바뀐 페이지는 아직 `.ibd`에 없고 redo에만 있습니다.** 서버가 한가하면 페이지 클리너가 더티 페이지를 내려 쓰고, 몇 초 안에 체크포인트가 UPDATE의 redo 끝을 넘어섭니다. 그 뒤에 장애가 나면 이 UPDATE를 위해 다시 적용할 redo가 없습니다.

반대로 쓰기가 계속 많으면 체크포인트와 현재 LSN의 차이(체크포인트 나이)가 redo 용량에 가까워지고, InnoDB는 공간을 만들려고 페이지를 급하게 내려 쓰며 쓰기를 늦춥니다.

### LAB 2-3. RR 읽기 뷰 시간표

그림 2-4를 두 세션으로 실행합니다. A는 백그라운드로 돌며 `SLEEP`으로 차례를 기다리고, B는 그 사이에 자동 커밋 UPDATE를 합니다. 줄 순서는 실행마다 바뀔 수 있어 집합으로 비교합니다.

```bash
myl <<< "CREATE TABLE view_demo (id INT PRIMARY KEY, n INT NOT NULL) ENGINE=InnoDB; INSERT INTO view_demo VALUES (1, 10);"
my -N efl_lab -e "
  SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
  START TRANSACTION;
  DO SLEEP(2);
  SELECT 'A 첫 SELECT', n FROM view_demo WHERE id = 1;
  DO SLEEP(3);
  SELECT 'A 같은 SELECT', n FROM view_demo WHERE id = 1;
  SELECT 'A FOR UPDATE', n FROM view_demo WHERE id = 1 FOR UPDATE;
  UPDATE view_demo SET n = 40 WHERE id = 1;
  SELECT 'A 자기 변경 후', n FROM view_demo WHERE id = 1;
  COMMIT;" &
sleep 0.5
my efl_lab -e "UPDATE view_demo SET n = 20 WHERE id = 1" && echo "B n=20 커밋"
sleep 2.5
my efl_lab -e "UPDATE view_demo SET n = 30 WHERE id = 1" && echo "B n=30 커밋"
wait
```

예상 출력:

<!-- lab: expect match=lines -->
```text
B n=20 커밋
B n=30 커밋
A 첫 SELECT	20
A 같은 SELECT	20
A FOR UPDATE	30
A 자기 변경 후	40
```

A는 `START TRANSACTION` 뒤에 B가 커밋한 20을 봅니다. 뷰가 첫 SELECT 때 만들어졌기 때문입니다. 그 뒤 B가 30으로 커밋해도 A의 일반 SELECT는 같은 뷰로 20을 봅니다. 하지만 `FOR UPDATE`는 현재 읽기라 최신 30을 읽고 잠급니다. A가 직접 고친 40은 자기 변경이라 일반 SELECT에도 보입니다. **같은 트랜잭션 안에서도 읽는 방식에 따라 다른 시점의 값을 봅니다.**

### LAB 2-4. READ COMMITTED는 SELECT마다 새 뷰

같은 시간표를 READ COMMITTED로 바꿉니다.

```bash
myl <<< "UPDATE view_demo SET n = 10 WHERE id = 1;"
my -N efl_lab -e "
  SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;
  START TRANSACTION;
  DO SLEEP(2);
  SELECT 'A 첫 SELECT', n FROM view_demo WHERE id = 1;
  DO SLEEP(3);
  SELECT 'A 같은 SELECT', n FROM view_demo WHERE id = 1;
  COMMIT;" &
sleep 0.5
my efl_lab -e "UPDATE view_demo SET n = 20 WHERE id = 1" && echo "B n=20 커밋"
sleep 2.5
my efl_lab -e "UPDATE view_demo SET n = 30 WHERE id = 1" && echo "B n=30 커밋"
wait
```

예상 출력:

<!-- lab: expect match=lines -->
```text
B n=20 커밋
B n=30 커밋
A 첫 SELECT	20
A 같은 SELECT	30
```

두 번째 SELECT가 30입니다. RC는 SELECT마다 새 뷰를 만들어 그 사이 커밋된 값을 봅니다. 같은 트랜잭션에서 같은 쿼리가 다른 결과를 내는 것(반복 불가능한 읽기)을 받아들이는 대신, 뷰를 오래 붙잡지 않아 undo가 덜 쌓입니다.

### LAB 2-5. 긴 읽기 뷰와 history list

읽기 뷰를 6초간 붙잡은 채 다른 세션이 5번 커밋합니다. 뷰가 열린 동안에는 그 5개 트랜잭션의 undo를 지울 수 없습니다.

```bash
hist() { my -N -e "SELECT COUNT FROM information_schema.INNODB_METRICS WHERE NAME = 'trx_rseg_history_len'"; }
my -N efl_lab -e "START TRANSACTION WITH CONSISTENT SNAPSHOT;
  SELECT 'A 시작 합계', SUM(balance) FROM acct; DO SLEEP(6);
  SELECT 'A 끝 합계', SUM(balance) FROM acct; COMMIT;" > "${LAB_TMP:-/tmp}/longview.out" &
sleep 1
for i in 1 2 3 4 5; do my efl_lab -e "UPDATE acct SET balance = balance + 1 WHERE id <= 200"; done
H1=$(hist)
wait
echo "뷰가 열린 동안 history list 5 이상: $([ "$H1" -ge 5 ] && echo 예 || echo 아니오)"
cat "${LAB_TMP:-/tmp}/longview.out"
myl <<< "SELECT SUM(balance) AS now_sum FROM acct;"
```

예상 출력:

<!-- lab: expect -->
```text
뷰가 열린 동안 history list 5 이상: 예
A 시작 합계	2020000
A 끝 합계	2020000
+---------+
| now_sum |
+---------+
| 2021000 |
+---------+
```

A는 시작과 끝에 같은 합계(2,020,000)를 봅니다. 그사이 B가 200행 × 5번 = 1,000을 더했지만 A의 뷰에서는 보이지 않고, A가 끝난 뒤에야 2,021,000이 보입니다. A가 옛 값을 읽으려면 그 5개 트랜잭션의 undo는 A가 끝날 때까지 purge할 수 없고, history list는 적어도 5입니다. 몇 시간짜리 트랜잭션(또는 `BEGIN` 후 방치된 접속)이 있으면 undo가 계속 쌓여 undo 테이블스페이스가 커지고, 읽기가 긴 버전 사슬을 거슬러 가느라 느려집니다.

### 정리

```bash
myl <<< "DROP TABLE acct, view_demo;"
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 커밋 보장은 `innodb_flush_log_at_trx_commit=1` + 저장 장치가 fsync를 지킬 때만 | 0·2는 약 1초 주기 flush, 쓰기 캐시를 거짓 보고하는 장치도 있음 | 운영은 1 유지. 값을 낮추면 손실 허용 범위를 문서화 |
| redo가 가득 차면 쓰기가 느려짐 | 체크포인트 나이가 용량 한계에 닿으면 강제 flush | `innodb_redo_log_capacity`를 쓰기량에 맞게(재시작 없이 변경 가능), `Innodb_redo_log_*` 감시 |
| 버퍼 풀이 작업 데이터보다 작으면 디스크 읽기 폭증 | 캐시 적중률 하락 | `Innodb_buffer_pool_reads` 증가율 감시, 메모리의 50~75% 정도로 설정 |
| RR 읽기 뷰는 첫 SELECT 때 생성 | `START TRANSACTION`만으로는 시점이 고정되지 않음 | 시점을 먼저 고정하려면 `WITH CONSISTENT SNAPSHOT` |
| 일반 SELECT와 `FOR UPDATE`가 다른 값을 볼 수 있음 | 일관된 읽기 vs 현재 읽기 | 읽고 판단해서 쓰는 코드는 판단에 쓰는 읽기를 `FOR UPDATE`로([03](03-locking-transactions.md)) |
| 긴 트랜잭션은 undo를 붙잡음 | purge가 뷰보다 오래된 버전만 지울 수 있음 | `INNODB_TRX`의 `trx_started` 감시, 배치를 잘게 나눔 |
| `ROLLBACK`은 오래 걸릴 수 있음 | 고친 행 수만큼 undo를 거꾸로 적용 | 큰 변경은 나눠서 커밋. 롤백 중 서버를 죽여도 재시작 후 계속 롤백함 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 쓰기가 주기적으로 멈칫함 | 체크포인트 나이가 한계에 닿아 강제 flush | `SHOW ENGINE INNODB STATUS\G`의 `LOG` 절(LSN·체크포인트 차이), redo 용량 |
| 읽기가 점점 느려지고 undo 파일이 큼 | 긴 트랜잭션이 purge를 막음 | `SELECT trx_id, trx_started, trx_mysql_thread_id FROM information_schema.INNODB_TRX ORDER BY trx_started LIMIT 5;` |
| 다른 세션이 커밋한 값이 안 보임 | RR 읽기 뷰가 이미 만들어짐 | 같은 트랜잭션인지 확인, 새 트랜잭션에서 다시 읽기 |
| 재시작 후 시작이 오래 걸림 | 체크포인트 뒤 redo가 많아 복구 적용 | 에러 로그의 `Starting crash recovery`·`Apply batch completed` |
| 디스크 읽기가 많음 | 버퍼 풀 부족 또는 전체 스캔 | `Innodb_buffer_pool_reads` 증가량, [04](04-optimizer-execution.md)의 실행 계획 |

## 확인 문제

1. LAB 2-2 직후 서버 전원이 꺼졌다면 2만 행 UPDATE는 살아남나요? 근거는?
2. RR 트랜잭션에서 `START TRANSACTION` 직후 다른 세션이 커밋한 값은 보이나요?
3. 같은 RR 트랜잭션에서 `SELECT n`은 20, `SELECT n ... FOR UPDATE`는 30이 나왔습니다. 왜 다른가요?
4. history list가 수백만으로 늘었습니다. 무엇부터 확인하나요?

<details><summary>답 보기</summary>

1. 살아남습니다. 커밋 시 redo가 fsync됐으므로(`innodb_flush_log_at_trx_commit=1`), 재시작 때 체크포인트 이후 redo를 다시 적용해 더티였던 페이지 내용을 복구합니다.
2. 첫 일반 SELECT 전에 커밋됐다면 보입니다. RR의 읽기 뷰는 `START TRANSACTION`이 아니라 첫 일반 SELECT 때 만들어집니다.
3. 일반 SELECT는 읽기 뷰 시점의 버전을 undo로 재구성하는 일관된 읽기이고, `FOR UPDATE`는 최신 커밋 버전을 읽고 잠그는 현재 읽기입니다.
4. 가장 오래된 열린 트랜잭션입니다. `information_schema.INNODB_TRX`를 `trx_started` 순으로 보고, 해당 `trx_mysql_thread_id`의 접속(방치된 `BEGIN`, 긴 배치, 덤프)을 찾습니다.

</details>

---

[← 01 저장 구조](01-foundations-storage.md) · [학습 순서](../learning-path.md) · [다음: 03 잠금과 트랜잭션 →](03-locking-transactions.md)
