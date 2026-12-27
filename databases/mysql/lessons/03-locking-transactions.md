# 03. 잠금과 트랜잭션 딥다이브 — 갭 잠금·교착·write skew

[← 02 버퍼 풀·redo·MVCC](02-buffer-redo-mvcc.md) · [학습 순서](../learning-path.md) · [다음: 04 옵티마이저와 실행 →](04-optimizer-execution.md)

[용어 사전](../glossary.md) · [공식 문서: InnoDB 잠금](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking.html) · [SQL 문별 잠금](https://dev.mysql.com/doc/refman/8.4/en/innodb-locks-set.html) · [교착 상태](https://dev.mysql.com/doc/refman/8.4/en/innodb-deadlocks.html) · [오류 처리](https://dev.mysql.com/doc/refman/8.4/en/innodb-error-handling.html) · [data_locks](https://dev.mysql.com/doc/refman/8.4/en/performance-schema-data-locks-table.html)

기존 행을 수정하는 동안 새 행을 추가하려는 작업까지 기다릴 수 있습니다. InnoDB가 인덱스 항목 사이의 **간격**도 잠글 수 있기 때문입니다. 교착(1213)은 한쪽 트랜잭션을, 대기 시간 초과(1205)는 기본적으로 실패한 문장만 되돌립니다.

이 강의를 마치면:

- 같은 테이블에서 조건 다섯 가지의 잠금을 `performance_schema.data_locks`로 비교합니다.
- 갭 잠금 때문에 INSERT가 기다리다 1205로 실패하는 것과 READ COMMITTED에서 성공하는 것을 봅니다.
- 1205 뒤에도 트랜잭션이 살아 있어 앞의 변경이 커밋될 수 있다는 함정을 재현합니다.
- 교착(1213)을 만들고 `LATEST DETECTED DEADLOCK`을 읽습니다.
- REPEATABLE READ에서 write skew를 만들고 `FOR UPDATE`로 고칩니다.
- 잠금 부품(트랜잭션 시스템·레코드 잠금·테이블 잠금·교착 감지기·대기 시간 초과·MDL)을 하나씩 구분하고, 행 1만 개 잠금이 비트맵 몇 장인지 잽니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 공유 잠금(S)·배타 잠금(X) | 열람용·수정용 열쇠 | S끼리는 함께 잡을 수 있고, X는 혼자만 |
| 의도 잠금(IS·IX) | 건물 입구의 "안에 작업 중" 표지 | 행을 잠그기 전에 테이블에 거는 표시. 테이블 잠금과의 충돌만 빠르게 판단 |
| 레코드 잠금 | 서류 한 장에 붙인 메모 | 인덱스 레코드 하나. `data_locks`에 `X,REC_NOT_GAP` |
| 갭 잠금 | 서류 사이 빈 칸 막기 | 인덱스의 두 항목 사이에 새 값을 넣지 못하게 하는 잠금. `X,GAP` 등으로 표시됩니다. |
| 넥스트키 잠금 | 서류 + 그 앞 빈 칸 | 레코드와 바로 앞 갭을 함께. RR 범위 검색의 기본. `X` |
| 삽입 의도 잠금 | "이 칸에 넣을게요" 줄서기 | INSERT가 갭에 거는 잠금. 서로 다른 위치 INSERT끼리는 충돌 안 함 |
| supremum | 맨 끝 책갈피 | 페이지의 마지막 가상 레코드. 여기 잠금 = 마지막 값 뒤 전부 |
| 잠금 대기 시간 초과 | 줄 서다 포기 | `innodb_lock_wait_timeout`(기본 50초) 넘으면 `ERROR 1205` |
| 교착(deadlock) | 좁은 길에 마주 선 두 차 | 서로의 잠금을 기다리는 순환. 감지 즉시 한쪽 롤백 `ERROR 1213` |
| write skew | 둘 다 "한 명은 남겠지" 하고 퇴근 | 각자 같은 사실을 읽고 서로 다른 행을 고쳐 규칙(불변식)이 깨지는 이상 |
| `SKIP LOCKED` | 남이 잡은 일감은 건너뛰기 | 잠긴 행을 기다리지 않고 건너뜀. 작업 큐에 사용 |

## 2. 구조

**그림 3-1. 물리 구조: 잠금 정보가 사는 곳**

```mermaid
flowchart TB
    subgraph MYSQLD["프로세스 mysqld"]
        subgraph SRV["서버 계층"]
            MDL["메타데이터 잠금(MDL)<br/>테이블 정의 보호"]
        end
        subgraph INNO["InnoDB"]
            LSYS["잠금 시스템<br/>해시 테이블(페이지별 비트맵)"]
            WFG["교착 감지기<br/>대기 그래프 탐색"]
            TRX["트랜잭션 목록<br/>INNODB_TRX"]
        end
        PS["performance_schema<br/>data_locks · data_lock_waits · metadata_locks"]
    end
    REDO[("redo · undo")]
    LSYS -->|"대기 발생 시"| WFG
    WFG -.->|"희생자 롤백"| TRX
    TRX -->|"롤백 시 undo 적용"| REDO
    PS -.->|"조회"| LSYS
    PS -.->|"조회"| MDL
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class MDL,LSYS,TRX proc
    class WFG,PS ctrl
    class REDO store
```

행 잠금은 디스크에 저장되지 않는 **메모리 구조**입니다. 페이지마다 레코드 수만큼의 비트맵으로 "이 트랜잭션이 이 페이지의 몇 번째 레코드를 잠갔다"를 표시하므로 많은 행을 잠가도 메모리가 크지 않습니다. 서버가 재시작하면 잠금은 모두 사라지고, 커밋되지 않은 트랜잭션은 undo로 롤백됩니다.

**그림 3-2. 논리 구조: 인덱스 위의 레코드와 갭 (LAB 3-1 테이블)**

```mermaid
flowchart LR
    INF["-∞"] -->|"갭 (-∞,10)"| R10["10"]
    R10 -->|"갭 (10,20)"| R20["20"]
    R20 -->|"갭 (20,30)"| R30["30"]
    R30 -->|"갭 (30,40) …"| R80["80"]
    R80 -->|"갭 (80,+∞)"| SUP["supremum"]
    Q1["id > 10 AND id < 20<br/>X,GAP on 20"] -.->|"갭만"| R20
    Q2["id = 20<br/>X,REC_NOT_GAP on 20"] -.->|"레코드만"| R20
    Q3["id = 25 (없음)<br/>X,GAP on 30"] -.->|"갭만"| R30
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class INF,R10,R20,R30,R80,SUP store
    class Q1,Q2,Q3 ctrl
```

`data_locks`의 `LOCK_DATA`가 20이고 `LOCK_MODE`가 `X,GAP`이면 "20 **앞의** 갭 (10,20)"입니다. 갭 잠금은 서로 충돌하지 않습니다(같은 갭을 여러 트랜잭션이 잡을 수 있음). 막는 대상은 그 갭에 들어가려는 INSERT의 삽입 의도 잠금뿐입니다.

| 잠금 종류 | `LOCK_MODE` 표시 | 막는 것 |
| --- | --- | --- |
| 테이블 의도 | `IX`, `IS` | `LOCK TABLES ... WRITE` 같은 테이블 잠금 |
| 레코드만 | `X,REC_NOT_GAP` | 그 레코드 수정·잠금 |
| 갭만 | `X,GAP` | 그 갭으로의 INSERT |
| 넥스트키 | `X` | 레코드 + 앞 갭 |
| 삽입 의도 | `X,GAP,INSERT_INTENTION` | (기다리는 쪽에 보임) |

### 2-1. 컴포넌트별 상세

잠금에 관여하는 부품은 다섯입니다. 넷은 InnoDB 안에, MDL 하나는 서버 계층에 있습니다. 모두 **디스크 형식이 없는 메모리 구조**라서, 카드의 저장 형식 칸에는 무엇이 메모리에 어떻게 놓이는지와 재시작 뒤 어떻게 되는지를 적습니다.

#### 트랜잭션 시스템

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 트랜잭션에 ID를 주고, 진행 중인 트랜잭션 목록을 관리합니다. 읽기 뷰([02](02-buffer-redo-mvcc.md))와 purge가 이 목록을 봅니다 |
| 구조 | 전역 카운터(다음 트랜잭션 ID), 읽기·쓰기 트랜잭션 목록, 트랜잭션 객체(상태·잠금 목록·undo 위치) |
| 동작 | 처음 쓰는 순간 ID를 받습니다. 읽기만 하는 트랜잭션은 ID를 받지 않아 `INNODB_TRX`에 아주 큰 임시 번호로 보입니다 |
| 저장 형식 | 카운터는 `ibdata1` page 5(트랜잭션 시스템 머리)에 256개마다 한 번씩 적어 두고, 재시작 때 그 값에 여유분을 더해 이어 갑니다 |
| 기본값과 제약 | 격리 수준 기본 `REPEATABLE-READ` |
| 관측 | `information_schema.INNODB_TRX`, `SHOW ENGINE INNODB STATUS`의 `TRANSACTIONS` |

#### 레코드 잠금 시스템

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 인덱스 레코드와 갭에 S·X 잠금을 걸고, 충돌하면 기다리게 합니다 |
| 구조 | (공간 ID, 페이지 번호)로 찾는 해시 표 + 잠금 객체. 잠금 객체 하나가 "트랜잭션 T가 페이지 P에 모드 M으로" 걸고, 페이지의 레코드마다 비트 하나인 **비트맵**을 가집니다. 비트 번호가 [01](01-foundations-storage.md) LAB 1-7에서 본 레코드 머리의 `heap_no`입니다 |
| 동작 | 같은 트랜잭션이 같은 페이지에 같은 모드로 여러 행을 잠그면 비트만 켭니다. 그래서 행 1만 개를 잠가도 잠금 객체는 페이지 수만큼만 생깁니다. 래치는 페이지 단위로 나뉘어(샤딩) 다른 페이지의 잠금끼리는 서로 막지 않습니다 |
| 저장 형식 | 메모리 전용. 재시작하면 모두 사라지고, 커밋 안 된 트랜잭션은 undo로 롤백됩니다 |
| 기본값과 제약 | 잠금은 행이 아니라 **인덱스 레코드**에 겁니다. 인덱스를 못 쓰는 조건은 훑은 레코드를 전부 잠급니다(LAB 3-1) |
| 관측 | `performance_schema.data_locks`(`LOCK_MODE`·`LOCK_DATA`), `INNODB_TRX.trx_rows_locked` |

#### 테이블 잠금 (의도 잠금·AUTO-INC)

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 테이블 전체를 잠그는 요청(`LOCK TABLES`, 일부 DDL)과 행 잠금이 충돌하는지를 레코드를 훑지 않고 판단합니다 |
| 구조 | 테이블마다 IS·IX·S·X·AUTO-INC 잠금 목록 |
| 동작 | 행을 S로 잠그기 전에 테이블에 IS, X로 잠그기 전에 IX를 겁니다. IS·IX끼리는 충돌하지 않습니다 |
| 저장 형식 | 메모리 전용 |
| 기본값과 제약 | `innodb_autoinc_lock_mode=2`(8.0부터 기본, interleaved): INSERT가 AUTO-INC 테이블 잠금을 잡지 않고 가벼운 뮤텍스로 번호만 받습니다. 대신 한 문장의 번호가 연속이 아닐 수 있어 `binlog_format=ROW`가 필요합니다 |
| 관측 | `data_locks`의 `LOCK_TYPE = 'TABLE'` 행 |

#### 교착 감지기

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 기다림이 순환(A가 B를, B가 A를)이면 한쪽을 희생자로 골라 롤백합니다 |
| 구조 | 기다리는 트랜잭션들의 대기 그래프. 백그라운드 스레드(`srv_lock_timeout_thread`)가 스냅샷을 떠서 순환을 찾습니다 |
| 동작 | 희생자는 되돌리기 싼 쪽(고친 행·잠금이 적은 쪽)입니다. 희생자는 `ERROR 1213`을 받고 트랜잭션 전체가 롤백됩니다 |
| 저장 형식 | 메모리 전용. 마지막 교착 하나만 `SHOW ENGINE INNODB STATUS`의 `LATEST DETECTED DEADLOCK`에 남습니다 |
| 기본값과 제약 | `innodb_deadlock_detect=ON`. 끄면 순환도 `innodb_lock_wait_timeout`까지 기다립니다. 모든 교착을 에러 로그에 남기려면 `innodb_print_all_deadlocks=ON` |
| 관측 | `information_schema.INNODB_METRICS`의 `lock_deadlocks`, LAB 3-4 |

#### 잠금 대기 시간 초과

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 순환은 아니지만 너무 오래 기다리는 요청을 포기시킵니다 |
| 구조 | 교착 감지기와 같은 백그라운드 스레드가 대기 시작 시각을 봅니다 |
| 동작 | 시간을 넘으면 `ERROR 1205`. 기본으로 **그 문장만** 롤백하고 트랜잭션은 살아 있습니다(LAB 3-3) |
| 저장 형식 | 메모리 전용 |
| 기본값과 제약 | `innodb_lock_wait_timeout=50`초, `innodb_rollback_on_timeout=OFF`. 앱은 1205를 받으면 트랜잭션 전체를 `ROLLBACK`하고 처음부터 다시 하는 편이 안전합니다 |
| 관측 | `Innodb_row_lock_waits`·`Innodb_row_lock_time`, `sys.innodb_lock_waits` |

#### 메타데이터 잠금 (MDL, 서버 계층)

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 문장이 쓰는 동안 테이블 정의가 바뀌지 않게 막습니다. InnoDB가 아니라 서버 계층 소속이라 모든 엔진에 공통입니다 |
| 구조 | 객체(스키마·테이블 등)마다 대기열. 모드는 `SHARED_READ`(SELECT)·`SHARED_WRITE`(DML)·`EXCLUSIVE`(DDL) 등 |
| 동작 | DML은 트랜잭션이 끝날 때까지 MDL을 쥐고 있습니다. 그래서 열린 트랜잭션 하나가 DDL을, 그 DDL이 뒤따르는 SELECT를 줄 세웁니다([05](05-maintenance-recovery.md) LAB 5-1) |
| 저장 형식 | 메모리 전용 |
| 기본값과 제약 | `lock_wait_timeout=31536000`(1년). DDL에는 세션 단위로 짧게 줄여 씁니다 |
| 관측 | `performance_schema.metadata_locks` |

## 3. 동작 흐름

<a id="my05"></a>

### 3-1. 대기와 교착 감지

**그림 3-3. 동작 흐름: 반대 순서로 두 행을 고치는 교착 (LAB 3-4)**

```mermaid
sequenceDiagram
    autonumber
    participant A as 트랜잭션 A
    participant L as 잠금 시스템
    participant D as 교착 감지기
    participant B as 트랜잭션 B
    A->>L: UPDATE id=1 → X 잠금 획득
    B->>L: UPDATE id=2 → X 잠금 획득
    A->>L: UPDATE id=2 → B가 보유, 대기
    B->>L: UPDATE id=1 → A가 보유, 대기 요청
    L->>D: 대기 그래프 검사 (innodb_deadlock_detect=ON)
    D-->>D: A→B→A 순환 발견
    D->>A: 희생자 선택 (변경 행이 적은 쪽 등)
    A-->>A: ERROR 1213, 트랜잭션 전체 롤백
    L-->>B: id=1 잠금 획득 → 진행 → COMMIT
```

교착 감지는 대기를 시작하는 순간 바로 돌기 때문에 기다리지 않고 즉시 끝납니다. 희생자는 고칠 행이 적은(롤백 비용이 작은) 트랜잭션을 고르지만 어느 쪽이 될지 앱이 정할 수는 없습니다.

<a id="my06"></a>

### 3-2. 오류별로 되돌려지는 범위

| 오류 | 되돌리는 범위 | 앱이 할 일 |
| --- | --- | --- |
| `1213 Deadlock found` | **트랜잭션 전체** 롤백 | 트랜잭션을 처음(읽기·판단 포함)부터 다시 |
| `1205 Lock wait timeout` | 기본은 **실패한 문장만**(`innodb_rollback_on_timeout=OFF`) | 명시적으로 `ROLLBACK` 후 처음부터. 그냥 `COMMIT`하면 앞 문장 변경이 커밋됨 |
| `1062 Duplicate entry` | 실패한 문장만 | 업무 의미에 따라 처리(이미 처리된 요청일 수 있음) |
| 커밋 응답 유실(네트워크) | 알 수 없음 | 같은 요청 ID로 결과를 조회해 확인. 무조건 재시도하면 이중 처리 위험 |

**그림 3-4. 상태 변화: 재시도 가능한 트랜잭션**

```mermaid
stateDiagram-v2
    state "실행 중" as RUNNING
    state "잠금 대기" as WAITING
    state "커밋됨" as COMMITTED
    state "전체 롤백됨" as ROLLED_BACK
    state "문장만 실패" as STMT_FAILED
    state "결과 불명" as UNKNOWN
    [*] --> RUNNING: START TRANSACTION
    RUNNING --> WAITING: 잠금 충돌
    WAITING --> RUNNING: 잠금 획득
    WAITING --> ROLLED_BACK: 1213 교착 희생
    WAITING --> STMT_FAILED: 1205 시간 초과
    STMT_FAILED --> ROLLED_BACK: 앱이 ROLLBACK
    RUNNING --> COMMITTED: COMMIT 응답 받음
    RUNNING --> UNKNOWN: COMMIT 응답 유실
    UNKNOWN --> COMMITTED: 요청 ID로 조회해 확인
    ROLLED_BACK --> RUNNING: 처음부터 재시도 (상한·지연)
    COMMITTED --> [*]
```

## 4. 기능 한눈에

| 기능 | 대표 명령 |
| --- | --- |
| 지금 잡힌 잠금 | `SELECT * FROM performance_schema.data_locks;` |
| 누가 누구를 기다리나 | `SELECT * FROM sys.innodb_lock_waits\G`(대기 쿼리·보유 쿼리·kill 문까지) |
| 열린 트랜잭션 | `SELECT trx_id, trx_state, trx_started, trx_rows_locked FROM information_schema.INNODB_TRX;` |
| 마지막 교착 | `SHOW ENGINE INNODB STATUS\G`의 `LATEST DETECTED DEADLOCK` |
| 모든 교착을 에러 로그에 | `SET GLOBAL innodb_print_all_deadlocks = ON;` |
| 행 잠금 읽기 | `SELECT ... FOR UPDATE`(X), `SELECT ... FOR SHARE`(S) |
| 기다리지 않기 | `FOR UPDATE NOWAIT`(즉시 `ERROR 3572`), `FOR UPDATE SKIP LOCKED`(건너뜀) |
| 대기 한도 | `SET SESSION innodb_lock_wait_timeout = 5;` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　두 트랜잭션의 조회 범위 → 잠긴 레코드와 다른 세션의 대기

1. **Skydive에 요청** “이 실습에서 ‘두 트랜잭션의 조회 범위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 3-1. 조건마다 다른 잠금 범위’입니다.
3. **결과 확인** 1213 오류와 커밋이 한 번씩 나오는지 세고, 두 행의 최종 값과 잠금 기록을 대조하세요. Skydive에 “내 결과와 아래 재검증 기록을 비교하고, 차이가 있으면 처음 달라진 단계에서 멈춰 줘.”라고 요청하세요.

**마무리 질문** 결과가 0행인 SELECT ... WHERE id &gt; 10 AND id &lt; 20 FOR UPDATE가 왜 다른 세션의 INSERT를 막나요?

실행기 계획 · 출력 대조 8 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/mysql/labs/env.sh
lab_up
```

LAB은 세션 A를 백그라운드(`&`)로 띄워 잠금을 잡고 몇 초 기다리게 한 뒤, 그사이 다른 세션으로 관찰하거나 충돌을 일으킵니다.

### LAB 3-1. 조건마다 다른 잠금 범위

10, 20, …, 80 여덟 행을 넣고 조건 다섯 가지를 `FOR UPDATE`로 잠가 봅니다.

```bash
myl <<'SQL'
CREATE TABLE gap_demo (id INT PRIMARY KEY, n INT NOT NULL) ENGINE=InnoDB;
INSERT INTO gap_demo VALUES (10,1),(20,1),(30,1),(40,1),(50,1),(60,1),(70,1),(80,1);
ANALYZE TABLE gap_demo;
SQL
for q in "id > 10 AND id < 20" "id BETWEEN 20 AND 30" "id = 20" "id = 25" "n = 1"; do
  my -N efl_lab -e "START TRANSACTION; SELECT id FROM gap_demo WHERE $q FOR UPDATE; DO SLEEP(2); ROLLBACK;" > /dev/null &
  sleep 1
  echo "[$q] $(my -N efl_lab -e "SELECT CONCAT(LOCK_MODE, ' ', LOCK_DATA) FROM performance_schema.data_locks
    WHERE OBJECT_NAME = 'gap_demo' AND LOCK_TYPE = 'RECORD' ORDER BY LOCK_DATA + 0" | paste -sd ';')"
  wait
done
```

예상 출력:

<!-- lab: expect -->
```text
+------------------+---------+----------+----------+
| Table            | Op      | Msg_type | Msg_text |
+------------------+---------+----------+----------+
| efl_lab.gap_demo | analyze | status   | OK       |
+------------------+---------+----------+----------+
[id > 10 AND id < 20] X,GAP 20
[id BETWEEN 20 AND 30] X,REC_NOT_GAP 20;X 30
[id = 20] X,REC_NOT_GAP 20
[id = 25] X,GAP 30
[n = 1] X supremum pseudo-record;X 10;X 20;X 30;X 40;X 50;X 60;X 70;X 80
```

| 조건 | 잡힌 잠금 | 뜻 |
| --- | --- | --- |
| `id > 10 AND id < 20` | `X,GAP 20` | 결과는 0행이지만 갭 (10,20)을 막음. 15는 못 넣음 |
| `id BETWEEN 20 AND 30` | 20 레코드만 + 30 넥스트키 | 20은 시작점이라 레코드만, 30은 레코드와 갭 (20,30) |
| `id = 20` | `X,REC_NOT_GAP 20` | 존재하는 값을 UNIQUE로 정확히 찾으면 레코드만 |
| `id = 25` | `X,GAP 30` | 없는 값이면 그 자리 갭 (20,30)을 막음(나중에 25가 생기지 않게) |
| `n = 1` | 모든 레코드 + supremum | 인덱스가 없어 전체를 훑었고, 훑은 것을 전부 잠금 = 사실상 테이블 잠금 |

마지막 줄이 이 강의의 핵심입니다. **WHERE에 인덱스가 없으면 UPDATE·DELETE·FOR UPDATE가 테이블 전체를 잠급니다.**

### LAB 3-2. 갭 때문에 기다리는 INSERT와 대기 관찰

A가 갭 (10,20)을 잡은 동안 B가 15를 넣으려 합니다. 기다리는 동안 C에서 `sys.innodb_lock_waits`로 원인을 봅니다.

```bash
my -N efl_lab -e "START TRANSACTION; SELECT id FROM gap_demo WHERE id > 10 AND id < 20 FOR UPDATE; DO SLEEP(4); ROLLBACK;" > /dev/null &
sleep 0.5
my efl_lab -e "SET SESSION innodb_lock_wait_timeout = 2; INSERT INTO gap_demo VALUES (15, 1);" 2> "${LAB_TMP:-/tmp}/b.err" &
sleep 1
myl <<< "SELECT locked_index, locked_type, waiting_lock_mode, blocking_lock_mode, waiting_query FROM sys.innodb_lock_waits;"
wait
cat "${LAB_TMP:-/tmp}/b.err"
my efl_lab -e "INSERT INTO gap_demo VALUES (15, 1); DELETE FROM gap_demo WHERE id = 15;" && echo "A가 끝난 뒤 15 넣기: 성공"
```

예상 출력:

<!-- lab: expect -->
```text
+--------------+-------------+------------------------+--------------------+-------------------------------------+
| locked_index | locked_type | waiting_lock_mode      | blocking_lock_mode | waiting_query                       |
+--------------+-------------+------------------------+--------------------+-------------------------------------+
| PRIMARY      | RECORD      | X,GAP,INSERT_INTENTION | X,GAP              | INSERT INTO gap_demo VALUES (15, 1) |
+--------------+-------------+------------------------+--------------------+-------------------------------------+
ERROR 1205 (HY000) at line 1: Lock wait timeout exceeded; try restarting transaction
A가 끝난 뒤 15 넣기: 성공
```

B의 요청은 `X,GAP,INSERT_INTENTION`, A가 쥔 것은 `X,GAP`입니다. 2초 뒤 `ERROR 1205`로 포기했고, A가 끝난 뒤에는 같은 INSERT가 성공했습니다.

같은 실험을 READ COMMITTED로 바꿉니다. RC는 일반 검색·잠금 읽기에서 갭 잠금을 쓰지 않습니다(외래 키·중복 키 검사는 예외).

```bash
my -N efl_lab -e "SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED; START TRANSACTION;
  SELECT id FROM gap_demo WHERE id > 10 AND id < 20 FOR UPDATE; DO SLEEP(3); ROLLBACK;" > /dev/null &
sleep 0.5
echo "RC 잠금: $(my -N efl_lab -e "SELECT COUNT(*) FROM performance_schema.data_locks WHERE OBJECT_NAME = 'gap_demo' AND LOCK_TYPE = 'RECORD'")개"
my efl_lab -e "SET SESSION innodb_lock_wait_timeout = 2; INSERT INTO gap_demo VALUES (15, 1); DELETE FROM gap_demo WHERE id = 15;" && echo "RC에서 15 넣기: 바로 성공"
wait
```

예상 출력:

<!-- lab: expect -->
```text
RC 잠금: 0개
RC에서 15 넣기: 바로 성공
```

RC에서는 레코드 잠금이 0개이고 INSERT가 바로 성공합니다. 대신 같은 범위를 다시 읽으면 새 행(15)이 보일 수 있는 **팬텀 읽기**를 받아들이는 것입니다.

### LAB 3-3. 1205 뒤에도 트랜잭션은 살아 있다

B가 트랜잭션 안에서 5를 넣고(성공), 15를 넣다 1205로 실패한 뒤, 오류를 무시하고 `COMMIT`하면 어떻게 될까요? `--force`는 오류가 나도 다음 문장을 계속 실행하게 합니다(오류를 무시하는 앱 흉내). `-e`로 넘긴 문장에는 적용되지 않으므로 표준 입력으로 넘깁니다.

```bash
my -N efl_lab -e "START TRANSACTION; SELECT id FROM gap_demo WHERE id > 10 AND id < 20 FOR UPDATE; DO SLEEP(4); ROLLBACK;" > /dev/null &
sleep 0.5
my -N --force efl_lab 2>&1 <<'SQL'
SET SESSION innodb_lock_wait_timeout = 2;
START TRANSACTION;
INSERT INTO gap_demo VALUES (5, 1);
INSERT INTO gap_demo VALUES (15, 1);
COMMIT;
SQL
wait
myl <<< "SELECT GROUP_CONCAT(id ORDER BY id) AS ids FROM gap_demo WHERE id < 20; SELECT @@innodb_rollback_on_timeout;"
myl <<< "DELETE FROM gap_demo WHERE id = 5;"
```

예상 출력:

<!-- lab: expect -->
```text
ERROR 1205 (HY000) at line 4: Lock wait timeout exceeded; try restarting transaction
+------+
| ids  |
+------+
| 5,10 |
+------+
+------------------------------+
| @@innodb_rollback_on_timeout |
+------------------------------+
|                            0 |
+------------------------------+
```

15는 실패했지만 5는 커밋됐습니다. 1205는 기본 설정에서 **실패한 문장 하나만** 되돌리기 때문입니다. "송금 차감은 됐는데 입금은 실패한 채 커밋" 같은 반쪽 트랜잭션이 이렇게 생깁니다. 1205를 받으면 반드시 `ROLLBACK`하고 처음부터 다시 실행합니다(`innodb_rollback_on_timeout=ON`은 재시작이 필요한 설정입니다).

<a id="lab-recheck"></a>

### LAB 3-4. 교착 1213

> **재검증 통과 · 2026-12-27**　1213 오류와 커밋이 한 건씩 나왔고, InnoDB는 트랜잭션 (2)를 롤백했습니다. 두 행 모두 `n=1`이었습니다. 희생되는 세션의 순서는 달라질 수 있습니다. [Ubuntu 실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639571)

그림 3-3을 그대로 실행합니다. 어느 쪽이 희생될지는 매번 다를 수 있지만, 살아남은 쪽이 두 행을 모두 고치므로 최종 값은 항상 (1, 1)입니다. 일부 Compose 버전이 실패한 세션에 덧붙이는 `exit status 1` 한 줄만 제외합니다. MySQL 오류 1213, 커밋 한 건, 두 행과 잠금 기록을 모두 비교합니다.

```bash
myl <<< "CREATE TABLE dl (id INT PRIMARY KEY, n INT NOT NULL) ENGINE=InnoDB; INSERT INTO dl VALUES (1,0),(2,0);"
my -N efl_lab -e "START TRANSACTION; UPDATE dl SET n = n + 1 WHERE id = 1; DO SLEEP(1);
  UPDATE dl SET n = n + 1 WHERE id = 2; COMMIT; SELECT '커밋 성공';" 2>&1 | sed '/^exit status 1$/d' &
my -N efl_lab -e "START TRANSACTION; UPDATE dl SET n = n + 1 WHERE id = 2; DO SLEEP(1);
  UPDATE dl SET n = n + 1 WHERE id = 1; COMMIT; SELECT '커밋 성공';" 2>&1 | sed '/^exit status 1$/d' &
wait
myl <<< "SELECT * FROM dl ORDER BY id;"
my -e "SHOW ENGINE INNODB STATUS\G" | sed -n '/LATEST DETECTED DEADLOCK/,/WE ROLL BACK/p' \
  | grep -E "^\*\*\*|lock_mode" | sed -E 's/space id [0-9]+ page no [0-9]+ n bits [0-9]+ //; s/trx id [0-9]+ //'
```

예상 출력:

<!-- lab: expect match=lines -->
```text
ERROR 1213 (40001) at line 2: Deadlock found when trying to get lock; try restarting transaction
커밋 성공
+----+---+
| id | n |
+----+---+
|  1 | 1 |
|  2 | 1 |
+----+---+
*** (1) TRANSACTION:
*** (1) HOLDS THE LOCK(S):
RECORD LOCKS index PRIMARY of table `efl_lab`.`dl` lock_mode X locks rec but not gap
*** (1) WAITING FOR THIS LOCK TO BE GRANTED:
RECORD LOCKS index PRIMARY of table `efl_lab`.`dl` lock_mode X locks rec but not gap waiting
*** (2) TRANSACTION:
*** (2) HOLDS THE LOCK(S):
RECORD LOCKS index PRIMARY of table `efl_lab`.`dl` lock_mode X locks rec but not gap
*** (2) WAITING FOR THIS LOCK TO BE GRANTED:
RECORD LOCKS index PRIMARY of table `efl_lab`.`dl` lock_mode X locks rec but not gap waiting
*** WE ROLL BACK TRANSACTION (2)
```

`LATEST DETECTED DEADLOCK`은 두 트랜잭션이 각각 **쥔 잠금(HOLDS)** 과 **기다린 잠금(WAITING FOR)**, 그리고 롤백한 쪽(`WE ROLL BACK TRANSACTION`)을 보여 줍니다. 고치는 방법은 모든 코드 경로가 같은 순서(예: id 오름차순)로 행을 잠그는 것입니다. 그래도 교착은 완전히 없앨 수 없으므로 앱은 1213을 받으면 트랜잭션 전체를 다시 실행해야 합니다.

### LAB 3-5. write skew와 고치기

업무 규칙은 "당직 의사는 항상 1명 이상"입니다. 두 의사가 동시에 "지금 2명이니 나는 빠져도 된다"고 판단합니다. 판단에 쓰는 읽기를 일반 SELECT로 하면 둘 다 2를 보고 각자 다른 행을 고칩니다.

```bash
myl <<< "CREATE TABLE duty (doctor_id INT PRIMARY KEY, on_call BOOLEAN NOT NULL) ENGINE=InnoDB; INSERT INTO duty VALUES (1, TRUE), (2, TRUE);"
for d in 1 2; do
  my -N efl_lab -e "START TRANSACTION;
    SELECT SUM(on_call) INTO @s FROM duty;
    DO SLEEP(1);
    UPDATE duty SET on_call = FALSE WHERE doctor_id = $d AND @s >= 2;
    COMMIT;" &
done
wait
myl <<< "SELECT SUM(on_call) AS on_call_now FROM duty;"
```

예상 출력:

<!-- lab: expect -->
```text
+-------------+
| on_call_now |
+-------------+
|           0 |
+-------------+
```

규칙이 깨져 당직이 0명입니다. 두 트랜잭션이 서로 다른 행을 고쳤으므로 잠금 충돌도 없었고, RR의 일관된 읽기는 서로의 변경을 보지 못했습니다. **REPEATABLE READ는 직렬 실행을 보장하지 않습니다.**

판단에 쓰는 읽기를 `FOR UPDATE`로 바꾸면 두 번째 트랜잭션은 첫 번째가 끝날 때까지 기다린 뒤 **최신 값(1명)** 을 읽고 빠지지 않습니다.

```bash
myl <<< "UPDATE duty SET on_call = TRUE;"
for d in 1 2; do
  my -N efl_lab -e "START TRANSACTION;
    SELECT SUM(on_call) INTO @s FROM duty FOR UPDATE;
    DO SLEEP(1);
    UPDATE duty SET on_call = FALSE WHERE doctor_id = $d AND @s >= 2;
    SELECT CONCAT('의사 $d: 읽은 당직 수 ', @s, ', 빠짐 ', ROW_COUNT());
    COMMIT;" &
  sleep 0.2
done
wait
myl <<< "SELECT SUM(on_call) AS on_call_now FROM duty;"
```

예상 출력:

<!-- lab: expect -->
```text
의사 1: 읽은 당직 수 2, 빠짐 1
의사 2: 읽은 당직 수 1, 빠짐 0
+-------------+
| on_call_now |
+-------------+
|           1 |
+-------------+
```

먼저 잠근 의사 1은 2명을 읽고 빠졌고, 의사 2는 기다렸다가 1명을 읽고 빠지지 않았습니다. 규칙을 지키는 다른 방법은 모든 관련 쓰기가 같은 "가드 행"을 먼저 `FOR UPDATE`로 잠그는 것, 또는 SERIALIZABLE(일반 SELECT도 `FOR SHARE`로 바뀜, 대신 교착이 늘어남)입니다.

### LAB 3-6. 잠금 1만 개는 비트맵 몇 장인가

2-1절 레코드 잠금 시스템 카드의 "페이지마다 잠금 객체 하나 + 레코드마다 비트 하나"를 숫자로 확인합니다.

```sql
SET SESSION cte_max_recursion_depth = 20000;
CREATE TABLE bm (id INT PRIMARY KEY, pad CHAR(100) NOT NULL DEFAULT '');
INSERT INTO bm WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM s WHERE n < 20000) SELECT n, '' FROM s;
START TRANSACTION;
SELECT COUNT(*) AS locked_by_query FROM (SELECT id FROM bm WHERE id <= 10000 FOR UPDATE) t;
SELECT trx_rows_locked, trx_lock_structs, trx_lock_memory_bytes
FROM information_schema.INNODB_TRX WHERE trx_mysql_thread_id = CONNECTION_ID();
SELECT LOCK_TYPE, LOCK_MODE, COUNT(*) AS data_locks_rows
FROM performance_schema.data_locks WHERE OBJECT_NAME = 'bm' GROUP BY LOCK_TYPE, LOCK_MODE;
ROLLBACK;
```

예상 출력:

<!-- lab: expect -->
```text
+-----------------+
| locked_by_query |
+-----------------+
|           10000 |
+-----------------+
+-----------------+------------------+-----------------------+
| trx_rows_locked | trx_lock_structs | trx_lock_memory_bytes |
+-----------------+------------------+-----------------------+
|           10081 |               83 |                 24696 |
+-----------------+------------------+-----------------------+
+-----------+-----------+-----------------+
| LOCK_TYPE | LOCK_MODE | data_locks_rows |
+-----------+-----------+-----------------+
| TABLE     | IX        |               1 |
| RECORD    | X         |           10081 |
+-----------+-----------+-----------------+
```

1만 행을 잠갔는데 잠금 객체(`trx_lock_structs`)는 83개, 메모리는 약 24KB입니다. 83 = 테이블 IX 1개 + 리프 페이지 82장마다 1개입니다. 행 1만 개가 페이지 82장에 나뉘어 있고, 페이지마다 잠금 객체 하나가 레코드 수만큼의 비트맵을 들고 있습니다. 잠긴 레코드가 10,000개보다 81개 많은 것은 범위 끝 다음 레코드(id 10001)와 페이지마다의 supremum에도 넥스트키 잠금이 걸리기 때문입니다. `performance_schema.data_locks`는 이 비트맵을 레코드마다 한 행으로 펼쳐 보여 주므로 행 수는 많지만, 실제 메모리는 비트입니다.

### 정리

```bash
myl <<< "DROP TABLE gap_demo, dl, duty, bm;"
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 잠금 범위 = 훑은 인덱스 범위 | 엔진은 조건을 평가하기 전에 레코드를 잠금 | UPDATE·DELETE·`FOR UPDATE`의 WHERE에 인덱스, `EXPLAIN`으로 접근 경로 확인 |
| RR 범위 검색은 갭까지 잠금 | 팬텀 방지 | INSERT 경합이 심하면 RC 검토(팬텀 허용 여부 판단 후) |
| 1205는 기본으로 문장만 롤백 | `innodb_rollback_on_timeout=OFF`(재시작해야 바꿀 수 있음) | 1205 받으면 항상 `ROLLBACK` 후 재시도 |
| `innodb_lock_wait_timeout` 기본 50초 | 사용자 요청이 50초간 멈출 수 있음 | 온라인 요청은 세션에서 짧게(예: 3~5초) |
| 교착은 없앨 수 없음 | 동시성에서 순환은 언제든 가능 | 같은 잠금 순서 + 1213 재시도(횟수 상한, 지연에 무작위 값) |
| RR도 write skew 가능 | 일관된 읽기는 잠그지 않음 | 판단에 쓰는 읽기는 `FOR UPDATE`, 또는 제약 조건(UNIQUE 등)으로 표현 |
| 대량 동시 쓰기에서 교착 감지 비용 | 대기 그래프 탐색 | 극단적인 경우 `innodb_deadlock_detect=OFF` + 짧은 대기 한도(드문 선택) |
| 트랜잭션 안의 외부 호출 | 잠금을 쥔 채 네트워크를 기다림 | 외부 API 호출은 트랜잭션 밖으로, 결과는 아웃박스 테이블로 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 갑자기 쓰기가 줄줄이 멈춤 | 한 트랜잭션이 잠금을 쥔 채 방치(`BEGIN` 후 커밋 안 함) | `SELECT * FROM sys.innodb_lock_waits\G`의 `blocking_pid`, `sql_kill_blocking_connection` |
| `ERROR 1205` 반복 | 긴 트랜잭션 또는 인덱스 없는 UPDATE의 전체 잠금 | `information_schema.INNODB_TRX`의 `trx_rows_locked`, 해당 쿼리 `EXPLAIN` |
| `ERROR 1213` 증가 | 접근 순서 불일치, 인덱스·계획 변화로 잠금 범위 확대 | `SHOW ENGINE INNODB STATUS\G`, `innodb_print_all_deadlocks=ON` 후 에러 로그 |
| 데이터가 반쪽만 반영됨 | 1205 뒤 롤백 없이 커밋 | 앱 오류 처리 코드, 같은 트랜잭션의 다른 변경 확인 |
| 규칙(재고·잔액 등)이 가끔 깨짐 | write skew 또는 갱신 손실 | 판단 읽기가 `FOR UPDATE`인지, `UPDATE ... SET n = n - 1 WHERE n >= 1`처럼 조건부 갱신인지 |

## 확인 문제

1. 결과가 0행인 `SELECT ... WHERE id > 10 AND id < 20 FOR UPDATE`가 왜 다른 세션의 INSERT를 막나요?
2. `UPDATE orders SET state = 'x' WHERE memo = 'y'`(memo에 인덱스 없음)는 무엇을 잠그나요?
3. 1205를 받은 뒤 `COMMIT`하면 무슨 일이 생기나요?
4. LAB 3-5의 원래 코드에 `SET SESSION TRANSACTION ISOLATION LEVEL SERIALIZABLE`만 추가하면 결과는?

<details><summary>답 보기</summary>

1. RR은 범위 검색에서 갭 (10,20)에 갭 잠금을 걸어, 그 사이에 새 행이 생기는 팬텀을 막습니다. INSERT는 그 갭에 삽입 의도 잠금을 요청하고 기다립니다.
2. 인덱스가 없어 클러스터형 인덱스를 처음부터 끝까지 훑으므로 모든 레코드와 갭(supremum 포함)을 잠급니다. 사실상 테이블 전체 쓰기가 막힙니다.
3. 실패한 문장만 되돌려졌고 트랜잭션은 열려 있으므로, 그 전에 성공한 문장의 변경이 커밋됩니다.
4. SERIALIZABLE에서는 일반 SELECT가 `FOR SHARE`(S 잠금)가 되어 두 트랜잭션이 모두 S를 잡은 뒤 서로의 X 요청을 기다리므로 교착이 나고 한쪽이 1213으로 롤백됩니다. 규칙은 지켜지지만 앱이 재시도해야 합니다.

</details>

---

[← 02 버퍼 풀·redo·MVCC](02-buffer-redo-mvcc.md) · [학습 순서](../learning-path.md) · [다음: 04 옵티마이저와 실행 →](04-optimizer-execution.md)
