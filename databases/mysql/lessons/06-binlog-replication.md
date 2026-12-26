# 06. binlog·GTID·복제 딥다이브 — 커밋·수신·적용·읽기는 다른 시점

[← 05 DDL·백업·복구](05-maintenance-recovery.md) · [학습 순서](../learning-path.md) · [다음: 07 운영·관측·보안 →](07-production-research.md)

[용어 사전](../glossary.md) · [공식 문서: 바이너리 로그](https://dev.mysql.com/doc/refman/8.4/en/binary-log.html) · [GTID 개념](https://dev.mysql.com/doc/refman/8.4/en/replication-gtids-concepts.html) · [GTID 함수](https://dev.mysql.com/doc/refman/8.4/en/gtid-functions.html) · [복제 구현](https://dev.mysql.com/doc/refman/8.4/en/replication-implementation.html) · [반동기 복제](https://dev.mysql.com/doc/refman/8.4/en/replication-semisync.html) · [Group Replication 일관성](https://dev.mysql.com/doc/refman/8.4/en/group-replication-consistency-guarantees.html)

주문 저장에 성공했는데 복제본에서는 아직 보이지 않습니다. 복제본이 원본의 **binlog**를 받은 시점과 변경을 적용한 시점이 다르기 때문입니다. 반동기 복제도 수신까지만 기다립니다. 트랜잭션 번호인 GTID로 적용 여부를 확인합니다.

이 강의를 마치면:

- 트랜잭션 하나가 binlog에 어떤 이벤트(`Gtid`·`Table_map`·`Update_rows`·`Xid`)로 남는지 봅니다.
- 복제 부품(binlog·그룹 커밋·덤프 스레드·수신 스레드·relay log·적용 워커·GTID 상태·반동기 플러그인)을 하나씩 구분하고, binlog와 relay log 파일을 바이트로 읽습니다.
- 두 번째 서버를 실제 복제본으로 붙이고 `WAIT_FOR_EXECUTED_GTID_SET`으로 "쓴 직후 읽기"를 보장합니다.
- 적용 스레드를 멈춰 복제본에서 옛 값을 읽는 지연을 만들고, 수신 집합과 실행 집합의 차이를 확인합니다.
- `super_read_only`와 errant GTID(복제본에서만 실행된 트랜잭션)를 확인합니다.
- 반동기 복제가 복제본을 기다리다 타임아웃 후 비동기로 떨어지는 것을 잽니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| binlog | 거래 원장 | 변경을 확정한 순서대로 기록한 로그. 다른 서버에 변경을 복제하거나 원하는 시점까지 복구할 때 씁니다. |
| 행 기반 형식(ROW) | 바뀐 칸을 그대로 적기 | 문장 대신 바뀐 행의 전·후 이미지를 기록. 8.4 기본값 |
| GTID | 거래 고유번호 | `서버UUID:번호`. 트랜잭션마다 하나. 어느 서버에서 처음 커밋됐는지와 순번 |
| GTID 집합 | 받은 번호 목록 | `uuid:1-100,uuid2:1-5`처럼 범위로 적은 집합. `gtid_executed`·`gtid_purged` |
| 원본·복제본 | 본점·지점 | source·replica. 8.4는 master·slave 대신 이 이름 |
| 덤프 스레드 | 본점 발송 담당 | 원본에서 복제본마다 하나. binlog를 읽어 보냄 |
| 수신 스레드 | 지점 수령 담당 | 복제본의 I/O(receiver) 스레드. 받은 이벤트를 relay log에 씀 |
| relay log | 지점 수령함 | 복제본이 받아 둔 binlog 사본 |
| 적용 스레드 | 지점 처리 담당 | SQL(applier) 스레드. relay log를 실행. 8.4 기본 워커 4개 병렬 |
| 복제 지연 | 지점 반영이 늦음 | 원본 커밋과 복제본 적용 사이 시간 |
| 반동기 복제 | 지점 "받았음" 확인 후 응답 | 원본이 커밋 응답 전에 복제본 하나 이상의 **수신 확인**을 기다림. 타임아웃이면 비동기로 전환 |
| `super_read_only` | 지점은 열람 전용 | root(SUPER)도 쓰기 금지. 복제 적용 스레드만 씀 |
| errant GTID | 지점이 몰래 쓴 장부 | 복제본에서만 실행된 트랜잭션. 승격·재연결 때 문제를 일으킴 |
| 승격·펜싱 | 지점을 본점으로, 옛 본점은 봉쇄 | 장애 시 복제본을 새 원본으로. 옛 원본이 다시 쓰지 못하게 막는 것까지 포함 |

## 2. 구조

**그림 6-1. 물리 구조: 원본·복제본 컨테이너와 복제 스레드**

```mermaid
flowchart TB
    APP["클라이언트<br/>docker compose exec"]
    subgraph NET["compose 네트워크"]
        subgraph SRC["컨테이너 efl-mysql-lab (원본, server_id=8411)"]
            M1["mysqld<br/>커넥션 스레드"]
            DUMP["binlog 덤프 스레드<br/>복제본마다 1개"]
            BIN[("mysql-bin.00000N")]
        end
        subgraph REP["컨테이너 efl-mysql-replica (복제본, server_id=8412)"]
            IO["수신 스레드<br/>replication_connection_<br/>status"]
            RELAY[("relay log")]
            SQLT["적용 코디네이터 + 워커 4개<br/>replication_applier_status"]
            D2[("efl_lab/*.ibd")]
        end
    end
    APP -->|"쓰기"| M1
    M1 -->|"커밋 시 기록"| BIN
    DUMP -->|"읽기"| BIN
    IO -->|"TCP 3306 연결<br/>repl 계정"| DUMP
    DUMP -.->|"이벤트 전송"| IO
    IO -->|"쓰기"| RELAY
    SQLT -->|"읽기"| RELAY
    SQLT -->|"재실행"| D2
    IO -.->|"반동기 ACK"| DUMP
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class M1,DUMP,IO,SQLT proc
    class BIN,RELAY,D2 store
    class APP ext
```

**그림 6-2. 논리 구조: 한 트랜잭션의 binlog 이벤트와 GTID 집합**

```mermaid
flowchart LR
    G["Gtid 이벤트<br/>uuid:771"] -->|"다음"| Q["Query: BEGIN"]
    Q -->|"다음"| TM["Table_map<br/>efl_lab.account"]
    TM -->|"다음"| UR["Update_rows<br/>전 이미지 · 후 이미지"]
    UR -->|"다음"| X["Xid: COMMIT"]
    G -.->|"원본 커밋 후 추가"| SE["원본 gtid_executed<br/>uuid:1-771"]
    G -.->|"수신 후 추가"| RT["복제본 수신 집합<br/>RECEIVED_<br/>TRANSACTION_SET"]
    G -.->|"적용 후 추가"| RE["복제본 gtid_executed"]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class G,Q,TM,UR,X store
    class SE,RT,RE ctrl
```

| 집합·변수 | 어디 | 뜻 |
| --- | --- | --- |
| `@@gtid_executed` | 원본·복제본 | 이 서버에서 커밋된(적용된) 모든 GTID |
| `@@gtid_purged` | 원본·복제본 | 실행은 됐지만 binlog가 지워졌거나 백업 복원으로 설정된 GTID. 이 범위는 binlog로 보낼 수 없음 |
| `RECEIVED_TRANSACTION_SET` | 복제본 `replication_connection_status` | 받아서 relay log에 쓴 GTID(적용과 별개) |
| `SOURCE_AUTO_POSITION=1` | 복제본 설정 | 복제본이 자기 `gtid_executed`를 보내고, 원본은 그 차집합만 보냄. binlog 파일·위치를 지정할 필요 없음 |

### 2-1. 컴포넌트별 상세

복제는 "원본이 binlog를 쓰고, 복제본이 받아 적용한다" 한 줄로 끝나지 않습니다. 지연·유실·순서 문제를 진단하려면 아래 여덟 부품을 따로 봐야 합니다. 앞의 셋은 원본, 뒤의 넷은 복제본, GTID 상태는 양쪽에 있습니다.

#### binlog 파일과 인덱스 파일

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 커밋된 트랜잭션을 커밋 순서대로 이벤트로 적습니다 |
| 구조 | `mysql-bin.NNNNNN`(번호가 1씩 커짐) + 목록 파일 `mysql-bin.index`(텍스트, 한 줄에 파일 이름 하나) |
| 동작 | 파일이 `max_binlog_size`(1GiB)를 넘거나, `FLUSH BINARY LOGS`, 재시작 때 새 파일로 넘어갑니다. 넘어갈 때 옛 파일 끝에 `ROTATE` 이벤트를 씁니다 |
| 저장 형식 | 매직 4바이트 + 이벤트의 연속(2-2절, LAB 6-6) |
| 기본값과 제약 | `binlog_format=ROW`, `binlog_row_image=FULL`, `binlog_checksum=CRC32`, 보관 `binlog_expire_logs_seconds=2592000`(30일) |
| 관측 | `SHOW BINARY LOGS`, `SHOW BINARY LOG STATUS`, `SHOW BINLOG EVENTS` |

#### 순서 있는 커밋 (binlog 그룹 커밋)

| 칸 | 내용 |
| --- | --- |
| 하는 일 | InnoDB 커밋과 binlog 기록을 하나로 묶고(2단계 커밋), 여러 트랜잭션의 fsync를 한 번에 합칩니다 |
| 구조 | 세 단계 줄: **flush**(각 세션의 binlog 캐시를 파일에 씀) → **sync**(fsync 한 번) → **commit**(InnoDB 커밋을 같은 순서로) |
| 동작 | InnoDB가 먼저 prepare를 redo에 적고, binlog가 sync된 뒤 InnoDB commit을 합니다. 장애 뒤에는 "prepare됐고 binlog에 있으면 커밋, 없으면 롤백"으로 둘을 맞춥니다. 같은 sync에 묶인 트랜잭션은 GTID 이벤트에 같은 `last_committed`를 받아, 복제본이 병렬로 적용해도 되는 묶음이 됩니다 |
| 저장 형식 | 트랜잭션은 커밋 전까지 세션별 binlog 캐시(`binlog_cache_size` 32KiB, 넘으면 임시 파일)에 쌓입니다 |
| 기본값과 제약 | `sync_binlog=1`, `binlog_group_commit_sync_delay=0`. 지연을 주면 묶음이 커져 fsync는 줄지만 커밋이 늦어집니다 |
| 관측 | `Binlog_cache_disk_use`, GTID 이벤트의 `last_committed`·`sequence_number`(LAB 6-6) |

#### binlog 덤프 스레드 (원본)

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 복제본 하나마다 하나씩 떠서 binlog를 읽어 보냅니다 |
| 구조 | 원본의 일반 접속 스레드가 `COM_BINLOG_DUMP_GTID` 명령을 받으면 덤프 스레드가 됩니다 |
| 동작 | 복제본이 보낸 GTID 집합에 없는 트랜잭션부터 찾아 보내고, 끝에 닿으면 새 커밋을 기다립니다. 한가하면 하트비트 이벤트를 보냅니다 |
| 저장 형식 | 자기 파일 없음. binlog를 읽기만 함 |
| 기본값과 제약 | 복제 계정에 `REPLICATION SLAVE` 권한이 필요합니다. 복제본이 요구하는 GTID가 이미 지워진(`gtid_purged`) 범위면 연결이 1236 오류로 끊깁니다 |
| 관측 | 원본의 `SHOW PROCESSLIST`에서 `Binlog Dump GTID` |

#### 수신 스레드 (복제본, I/O 스레드)

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 원본에 접속해 이벤트를 받아 relay log에 씁니다 |
| 구조 | 접속 정보 저장소 `mysql.slave_master_info`(InnoDB 표, 이름은 옛 용어 그대로) + 수신 스레드 |
| 동작 | 받은 트랜잭션의 GTID를 `RECEIVED_TRANSACTION_SET`에 더합니다. **받았다 ≠ 적용했다**(LAB 6-3) |
| 저장 형식 | relay log에 원본 이벤트를 그대로 씀 |
| 기본값과 제약 | 끊기면 `SOURCE_CONNECT_RETRY`(60초)마다 다시 접속 |
| 관측 | `performance_schema.replication_connection_status`, `SHOW REPLICA STATUS`의 `Replica_IO_Running` |

#### relay log (복제본)

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 받은 이벤트를 적용 전까지 보관하는 복제본의 대기열입니다 |
| 구조 | `<호스트>-relay-bin.NNNNNN` + `.index` |
| 동작 | 적용이 끝난 파일은 자동으로 지웁니다(`relay_log_purge=ON`) |
| 저장 형식 | **binlog와 같은 형식**입니다. 원본 이벤트의 `server_id`(8411)가 그대로 남아, 어느 서버에서 온 변경인지 압니다(LAB 6-6) |
| 기본값과 제약 | `relay_log_recovery=OFF`. 복제본이 비정상 종료 뒤 relay log가 깨졌을 수 있으면 ON으로 두어 받은 것을 버리고 다시 받게 합니다 |
| 관측 | `SHOW REPLICA STATUS`의 `Relay_Log_File`·`Relay_Log_Space` |

#### 적용 코디네이터와 워커 (복제본, SQL 스레드)

| 칸 | 내용 |
| --- | --- |
| 하는 일 | relay log의 트랜잭션을 복제본 데이터에 다시 실행합니다 |
| 구조 | 코디네이터 1개 + 워커 `replica_parallel_workers`(4개). 적용 위치 저장소 `mysql.slave_relay_log_info`·`slave_worker_info` |
| 동작 | 코디네이터가 GTID 이벤트의 `last_committed`·`sequence_number`로 겹치지 않는 트랜잭션을 골라 워커에 나눠 줍니다. 원본에서 같은 행을 건드리지 않은 트랜잭션(쓰기 집합 기준)이 병렬로 갑니다. `replica_preserve_commit_order=ON`이라 커밋은 원본 순서대로 합니다 |
| 저장 형식 | 적용 결과는 복제본의 `.ibd`와 binlog(`log_replica_updates=ON`)에 다시 기록 |
| 기본값과 제약 | 큰 트랜잭션 하나는 병렬로 쪼갤 수 없어 지연이 그만큼 생깁니다. PK 없는 표는 행 찾기가 전체 스캔이라 매우 느립니다 |
| 관측 | `replication_applier_status_by_worker`, `SHOW REPLICA STATUS`의 `Replica_SQL_Running`·`Seconds_Behind_Source` |

#### GTID 상태

| 칸 | 내용 |
| --- | --- |
| 하는 일 | "이 서버가 어떤 트랜잭션을 이미 실행했나"를 집합으로 기록합니다 |
| 구조 | 메모리의 `@@gtid_executed`·`@@gtid_purged` + 디스크의 `mysql.gtid_executed` 표(UUID, 구간 시작, 구간 끝) |
| 동작 | 커밋할 때 GTID를 표에 넣고, 백그라운드에서 이어지는 구간을 한 줄로 합칩니다 |
| 저장 형식 | 표 한 줄 = 구간 하나(`uuid, 1, 664`). binlog 파일마다 앞머리 `PREVIOUS_GTIDS` 이벤트에 그 파일 이전까지의 집합 |
| 기본값과 제약 | `gtid_mode=ON`, `enforce_gtid_consistency=ON`. 복제본에서 직접 쓰면 그 서버 UUID의 errant GTID가 생깁니다(LAB 6-4) |
| 관측 | `SELECT * FROM mysql.gtid_executed`, `GTID_SUBSET`·`GTID_SUBTRACT` 함수 |

#### 반동기 복제 플러그인

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 커밋 성공을 클라이언트에 알리기 전에, 복제본 하나 이상이 "relay log에 받았다"(ACK)고 답할 때까지 기다립니다 |
| 구조 | 원본 `rpl_semi_sync_source` + 복제본 `rpl_semi_sync_replica` 플러그인. ACK 수신 스레드 |
| 동작 | 기본 대기 지점 `AFTER_SYNC`: binlog sync 뒤, InnoDB commit 전에 기다립니다. 시간 안에 ACK가 없으면 비동기로 후퇴합니다(LAB 6-5) |
| 저장 형식 | 없음(프로토콜) |
| 기본값과 제약 | 플러그인은 기본으로 설치돼 있지 않습니다. `rpl_semi_sync_source_timeout` 기본 10초. "받았다"이지 "적용했다"가 아닙니다 |
| 관측 | `Rpl_semi_sync_source_status`·`yes_tx`·`no_tx` |

### 2-2. 파일 형식: binlog 이벤트

오프셋은 `mysql-8.4.11` 태그의 [binlog_event.h](https://github.com/mysql/mysql-server/blob/mysql-8.4.11/libs/mysql/binlog/event/binlog_event.h)에서 확인했습니다. binlog의 정수는 **little-endian**입니다(InnoDB 페이지는 big-endian). relay log도 같은 형식입니다.

**binlog 파일과 이벤트 머리**

| 위치 | 크기 | 필드 | 뜻 |
| --- | --- | --- | --- |
| 파일 0 | 4 | 매직 | `FE 62 69 6E`(0xFE + "bin") |
| 이벤트 +0 | 4 | timestamp | 문장 시작 시각(초) |
| +4 | 1 | type | 이벤트 유형 번호(아래 표) |
| +5 | 4 | server_id | 이 이벤트를 처음 만든 서버. 복제본을 거쳐도 바뀌지 않음 |
| +9 | 4 | event_size | 머리 + 본문 + 체크섬 |
| +13 | 4 | log_pos | 다음 이벤트의 파일 위치 |
| +17 | 2 | flags | 이벤트 플래그 |
| +19 | … | 본문 | 유형별 |
| 끝 −4 | 4 | CRC32 | `binlog_checksum=CRC32`일 때 |

**한 트랜잭션을 이루는 이벤트**

| 번호 | 유형 | 본문의 주요 내용 |
| --- | --- | --- |
| 15 | `FORMAT_DESCRIPTION` | 파일 맨 앞. 서버 버전, 이벤트 머리 길이 19, 유형별 고정 머리 길이 표, 체크섬 알고리즘 |
| 35 | `PREVIOUS_GTIDS` | 이 파일 이전까지 실행된 GTID 집합 |
| 33 | `GTID` | 플래그 1 + 서버 UUID 16 + 번호 8 + 논리 시계(`last_committed`·`sequence_number` 각 8) + 커밋 시각 |
| 2 | `QUERY` | ROW 형식에서는 `BEGIN`과 DDL 문장 텍스트 |
| 19 | `TABLE_MAP` | 표 번호 6 + 스키마·표 이름 + 열 수 + 열 유형 코드(3 = LONG, 254 = STRING, 15 = VARCHAR …) + 열 메타데이터 |
| 30 · 31 · 32 | `WRITE_ROWS` · `UPDATE_ROWS` · `DELETE_ROWS` | 표 번호 + 포함 열 비트맵 + 행 이미지(NULL 비트맵 + 열 값). UPDATE는 전·후 이미지 쌍 |
| 16 | `XID` | 커밋. 2단계 커밋의 트랜잭션 번호 8바이트 |
| 4 | `ROTATE` | 파일 끝. 다음 파일 이름 |

## 3. 동작 흐름

<a id="my11"></a>

### 3-1. 커밋에서 복제본 읽기까지

**그림 6-3. 동작 흐름: 비동기 복제와 쓴 직후 읽기 (LAB 6-2·6-3)**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant S as 원본
    participant IO as 복제본 수신 스레드
    participant SQ as 복제본 적용 스레드
    C->>S: UPDATE + COMMIT
    S->>S: redo prepare → binlog 쓰기·fsync → InnoDB 커밋
    S-->>C: OK (GTID uuid:N)
    S-->>IO: 덤프 스레드가 이벤트 전송 (비동기)
    IO->>IO: relay log에 쓰기 → 수신 집합에 uuid:N
    SQ->>SQ: relay log 적용 → gtid_executed에 uuid:N
    C->>SQ: SELECT WAIT_FOR_EXECUTED_GTID_SET('uuid:N', 10)
    alt 10초 안에 적용
        SQ-->>C: 0 → 이제 SELECT하면 새 값
    else 시간 초과
        SQ-->>C: 1 → 원본에서 읽기 등 대체 경로
    end
```

원본 내부의 2·3단계(redo prepare → binlog → InnoDB 커밋)가 **내부 2단계 커밋**입니다. 장애 후 재시작하면 InnoDB는 prepare 상태로 남은 트랜잭션이 binlog에 있으면 커밋, 없으면 롤백합니다. 그래서 binlog와 InnoDB 데이터가 어긋나지 않고, binlog를 받은 복제본도 원본과 같은 결과가 됩니다. 사용자가 쓰는 `XA START ... XA PREPARE`(분산 트랜잭션)와는 다른 것입니다.

<a id="my12"></a>

### 3-2. 반동기 복제의 대기와 후퇴

**그림 6-4. 상태 변화: 복제본의 응답을 기다리는 조건**

```mermaid
stateDiagram-v2
    state "비동기 · ACK 대기 안 함" as ASYNC
    state "반동기 · ACK 대기" as SYNC
    [*] --> ASYNC
    ASYNC --> SYNC: 복제본이 따라잡음
    SYNC --> ASYNC: 응답 시간 초과
```

플러그인을 켠 직후에는 복제본이 따라잡기 전까지 비동기로 동작합니다. 이후 ACK를 받으면 `Rpl_semi_sync_source_yes_tx`가 늘고, `rpl_semi_sync_source_timeout`을 넘기면 `Rpl_semi_sync_source_no_tx`가 늘어납니다. 복제본이 다시 따라잡으면 반동기로 돌아옵니다.

반동기 복제의 ACK는 복제본이 **relay log에 쓰고 fsync했다**는 뜻이지 적용했다는 뜻이 아닙니다. 그리고 타임아웃(기본 10초)이 지나면 원본은 조용히 비동기로 돌아갑니다. "반동기라서 데이터 손실 0"은 이 후퇴 구간을 빼고 말한 것입니다.

## 4. 기능 한눈에

| 기능 | 대표 명령 |
| --- | --- |
| binlog 설정 | `SELECT @@log_bin, @@binlog_format, @@binlog_row_image, @@sync_binlog, @@gtid_mode;` |
| binlog 이벤트 | `SHOW BINARY LOGS;`, `SHOW BINLOG EVENTS IN 'mysql-bin.000003' LIMIT 20;` |
| GTID 집합 계산 | `GTID_SUBSET(a, b)`, `GTID_SUBTRACT(a, b)` |
| 복제 연결 | `CHANGE REPLICATION SOURCE TO SOURCE_HOST=..., SOURCE_USER=..., SOURCE_AUTO_POSITION=1;` |
| 시작·중지 | `START REPLICA;`, `STOP REPLICA SQL_THREAD;`, `START REPLICA UNTIL SQL_BEFORE_GTIDS='...';` |
| 상태 | `SHOW REPLICA STATUS\G`, `performance_schema.replication_connection_status`·`replication_applier_status_by_worker` |
| 쓴 직후 읽기 | `SELECT WAIT_FOR_EXECUTED_GTID_SET('uuid:N', 초);` |
| 복제본 쓰기 금지 | `SET PERSIST super_read_only = ON;` |
| 새 서버 GTID 비우기 | `RESET BINARY LOGS AND GTIDS;`(8.4. 옛 `RESET MASTER`) |
| 반동기 | `INSTALL PLUGIN rpl_semi_sync_source SONAME 'semisync_source.so';` + `rpl_semi_sync_source_enabled` |
| 고가용성 묶음 | Group Replication(합의 기반), InnoDB Cluster(= Group Replication + MySQL Router + MySQL Shell) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　원본과 복제본의 GTID → 복제본에 반영된 거래 범위

1. **Skydive에 요청** “이 실습에서 ‘원본과 복제본의 GTID’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 6-1. 트랜잭션 하나의 binlog 이벤트’입니다.
3. **결과 확인** **복제본에 반영된 거래 범위**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 반동기 복제에서 커밋 응답을 받았다면, 복제본에서 SELECT하면 그 값이 반드시 보이나요?

실행기 계획 · 출력 대조 8 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/mysql/labs/env.sh
lab_up
```

### LAB 6-1. 트랜잭션 하나의 binlog 이벤트

```bash
myl <<'SQL'
SELECT @@log_bin, @@binlog_format, @@binlog_row_image, @@sync_binlog, @@gtid_mode, @@binlog_expire_logs_seconds;
CREATE TABLE account (id CHAR(1) PRIMARY KEY, balance INT NOT NULL) ENGINE=InnoDB;
INSERT INTO account VALUES ('A', 100), ('B', 100);
UPDATE account SET balance = balance - 10 WHERE id = 'A';
SQL
F=$(my -N -e "SHOW BINARY LOGS" | tail -1 | cut -f1)
my -N -e "SHOW BINLOG EVENTS IN '$F'" | tail -5 | awk -F'\t' '{print $3 "\t" $6}' \
  | sed -E 's/table_id: [0-9]+ ?//; s/xid=[0-9]+/xid=N/'
```

예상 출력:

<!-- lab: expect -->
```text
+-----------+-----------------+--------------------+---------------+-------------+------------------------------+
| @@log_bin | @@binlog_format | @@binlog_row_image | @@sync_binlog | @@gtid_mode | @@binlog_expire_logs_seconds |
+-----------+-----------------+--------------------+---------------+-------------+------------------------------+
|         1 | ROW             | FULL               |             1 | ON          |                      2592000 |
+-----------+-----------------+--------------------+---------------+-------------+------------------------------+
Gtid	SET @@SESSION.GTID_NEXT= 'aa1ef847-f167-11f1-957c-faca9e18d7ac:848'
Query	BEGIN
Table_map	(efl_lab.account)
Update_rows	flags: STMT_END_F
Xid	COMMIT /* xid=N */
```

UPDATE 한 줄이 `Gtid`(번호 붙이기) → `BEGIN` → `Table_map`(어느 테이블인지) → `Update_rows`(바뀐 행의 전·후 이미지) → `Xid`(커밋)로 남았습니다. `binlog_row_image=FULL`이라 바뀌지 않은 열까지 모든 열의 전·후 값이 들어 있습니다. 이 이벤트들을 CDC 도구(Debezium 등)가 읽어 다른 시스템으로 보냅니다.

GTID 집합 계산은 함수로 합니다. 집합끼리의 포함·차집합이 복제 상태 판단의 기본입니다.

```sql
SET @u = '3e11fa47-71ca-11e1-9e33-c80aa9429562';
SELECT GTID_SUBSET(CONCAT(@u, ':3'), CONCAT(@u, ':1-5')) AS contains_3,
       GTID_SUBSET(CONCAT(@u, ':1-7'), CONCAT(@u, ':1-5')) AS contains_1_7,
       REPLACE(GTID_SUBTRACT(CONCAT(@u, ':1-10'), CONCAT(@u, ':1-4:6')), @u, 'uuid') AS missing;
```

예상 출력:

<!-- lab: expect -->
```text
+------------+--------------+-------------+
| contains_3 | contains_1_7 | missing     |
+------------+--------------+-------------+
|          1 |            0 | uuid:5:7-10 |
+------------+--------------+-------------+
```

### LAB 6-2. 두 번째 서버를 복제본으로 붙이기

새 서버를 띄우고, 그 서버가 초기화 때 만든 자기 GTID를 비운 뒤(`RESET BINARY LOGS AND GTIDS`), 원본의 백업을 복원하고 복제를 시작합니다. 서버를 하나 더 띄우므로 약 15초, 메모리 1GB가 더 듭니다.

```bash
myl <<< "CREATE USER IF NOT EXISTS 'repl'@'%' IDENTIFIED BY 'local_repl_not_for_production'; GRANT REPLICATION SLAVE ON *.* TO 'repl'@'%';"
my2_fresh
my2 -e "RESET BINARY LOGS AND GTIDS"
mysh 'mysqldump -uroot --single-transaction --databases efl_lab 2>/dev/null' | my2
my2 -e "CHANGE REPLICATION SOURCE TO SOURCE_HOST = 'mysql', SOURCE_USER = 'repl',
          SOURCE_PASSWORD = 'local_repl_not_for_production', SOURCE_AUTO_POSITION = 1, GET_SOURCE_PUBLIC_KEY = 1;
        START REPLICA;
        SET GLOBAL super_read_only = ON;"
my2l -e "SELECT c.SERVICE_STATE AS receiver, a.SERVICE_STATE AS applier, @@replica_parallel_workers AS workers, @@super_read_only
         FROM performance_schema.replication_connection_status c, performance_schema.replication_applier_status a"
```

예상 출력:

<!-- lab: expect -->
```text
replica 준비 완료: server_id=8412
+----------+---------+---------+-------------------+
| receiver | applier | workers | @@super_read_only |
+----------+---------+---------+-------------------+
| ON       | ON      |       4 |                 1 |
+----------+---------+---------+-------------------+
```

이제 원본에서 쓰고, 그 트랜잭션의 GTID가 복제본에 적용될 때까지 기다린 뒤 읽습니다.

```bash
G=$(my -N efl_lab -e "UPDATE account SET balance = balance - 10 WHERE id = 'A'; SELECT @@gtid_executed" | tr -d '\n')
my2 -N -e "SELECT 'wait 결과(0=적용됨)', WAIT_FOR_EXECUTED_GTID_SET('$G', 10);
           SELECT '복제본 A 잔액', balance FROM efl_lab.account WHERE id = 'A';"
```

예상 출력:

<!-- lab: expect -->
```text
wait 결과(0=적용됨)	0
복제본 A 잔액	80
```

`WAIT_FOR_EXECUTED_GTID_SET`은 "이 GTID 집합이 이 서버에 적용될 때까지 최대 N초 기다린다"는 함수입니다. 앱이 쓰기 응답으로 받은 GTID(세션 변수 `session_track_gtids`로 받을 수 있음)를 복제본 읽기 전에 넘기면 **내가 쓴 것을 내가 읽는** 일관성을 복제본에서도 얻습니다.

### LAB 6-3. 적용 지연과 옛 값 읽기

복제본의 적용 스레드만 멈추고 원본에서 씁니다. 수신은 계속되므로 relay log에는 들어오지만 테이블에는 반영되지 않습니다.

```bash
my2 -e "STOP REPLICA SQL_THREAD"
G=$(my -N efl_lab -e "UPDATE account SET balance = balance - 10 WHERE id = 'A'; SELECT @@gtid_executed" | tr -d '\n')
LAST="${G%%:*}:${G##*[-:]}"
sleep 1
echo "원본 A 잔액: $(my -N efl_lab -e "SELECT balance FROM account WHERE id = 'A'")"
my2 -N -e "SELECT '복제본 A 잔액', balance FROM efl_lab.account WHERE id = 'A';
           SELECT '마지막 GTID 수신됨', GTID_SUBSET('$LAST', RECEIVED_TRANSACTION_SET) FROM performance_schema.replication_connection_status;
           SELECT '마지막 GTID 적용됨', GTID_SUBSET('$LAST', @@gtid_executed);
           SELECT 'wait 2초 결과(1=시간 초과)', WAIT_FOR_EXECUTED_GTID_SET('$LAST', 2);"
my2 -e "START REPLICA SQL_THREAD"
my2 -N -e "SELECT 'wait 결과(0=적용됨)', WAIT_FOR_EXECUTED_GTID_SET('$LAST', 10);
           SELECT '복제본 A 잔액', balance FROM efl_lab.account WHERE id = 'A';"
```

예상 출력:

<!-- lab: expect -->
```text
원본 A 잔액: 70
복제본 A 잔액	80
마지막 GTID 수신됨	1
마지막 GTID 적용됨	0
wait 2초 결과(1=시간 초과)	1
wait 결과(0=적용됨)	0
복제본 A 잔액	70
```

원본은 70인데 복제본은 80(옛 값)을 돌려줍니다. 마지막 GTID는 **수신됨 1, 적용됨 0**입니다. 복제본에서 읽는 앱은 이 순간 옛 값을 보며, 연결 상태가 정상이어도 마찬가지입니다. `WAIT_FOR_EXECUTED_GTID_SET`은 2초 동안 기다리다 1(시간 초과)을 돌려줬고, 적용을 재개하자 0과 함께 새 값 70이 보입니다. 지연은 `SHOW REPLICA STATUS`의 `Seconds_Behind_Source` 숫자 하나보다 **필요한 GTID가 적용됐는지**로 판단하는 편이 정확합니다.

### LAB 6-4. `super_read_only`와 errant GTID

```bash
my2 efl_lab -e "INSERT INTO account VALUES ('C', 1)" 2>&1
my2 -e "SET GLOBAL super_read_only = OFF; INSERT INTO efl_lab.account VALUES ('Z', 0); SET GLOBAL super_read_only = ON;"
S=$(my -N -e "SELECT @@gtid_executed" | tr -d '\n')
R=$(my2 -N -e "SELECT @@gtid_executed" | tr -d '\n')
my2 -N -e "SELECT '복제본에만 있는 GTID', REPLACE(GTID_SUBTRACT('$R', '$S'), @@server_uuid, '<복제본 UUID>')"
```

예상 출력:

<!-- lab: expect -->
```text
ERROR 1290 (HY000) at line 1: The MySQL server is running with the --super-read-only option so it cannot execute this statement
복제본에만 있는 GTID	<복제본 UUID>:1
```

`super_read_only`는 root의 쓰기도 막습니다(`ERROR 1290`). 누군가 그것을 끄고 복제본에 직접 쓰면 그 트랜잭션은 **복제본 UUID의 GTID**를 받아 원본에는 없는 errant GTID가 됩니다. 이 복제본을 나중에 원본으로 승격하면 다른 복제본들이 이 GTID를 받아 가며 데이터가 갈라지고, 그 binlog가 이미 지워졌다면 복제가 멈춥니다. 승격 전 점검은 `GTID_SUBTRACT(후보의 gtid_executed, 원본의 gtid_executed)`가 비었는지 보는 것입니다.

### LAB 6-5. 반동기 복제의 대기와 후퇴

원본과 복제본에 반동기 플러그인을 켜고 타임아웃을 2초로 둡니다. 복제본이 연결된 동안의 커밋과, 수신 스레드를 멈춘 뒤의 커밋을 비교합니다.

```bash
ss() { my -N -e "SELECT VARIABLE_VALUE FROM performance_schema.global_status WHERE VARIABLE_NAME = 'Rpl_semi_sync_source_$1'"; }
[ "$(my -N -e "SELECT COUNT(*) FROM information_schema.PLUGINS WHERE PLUGIN_NAME = 'rpl_semi_sync_source'")" = "0" ] \
  && my -e "INSTALL PLUGIN rpl_semi_sync_source SONAME 'semisync_source.so'"
my -e "SET GLOBAL rpl_semi_sync_source_enabled = ON; SET GLOBAL rpl_semi_sync_source_timeout = 2000;"
my2 -e "SET GLOBAL super_read_only = OFF; INSTALL PLUGIN rpl_semi_sync_replica SONAME 'semisync_replica.so';
        SET GLOBAL rpl_semi_sync_replica_enabled = ON; SET GLOBAL super_read_only = ON;
        STOP REPLICA IO_THREAD; START REPLICA IO_THREAD;"
for i in $(seq 1 20); do [ "$(ss status)" = "ON" ] && break; my efl_lab -e "DO 1"; sleep 1; done
echo "반동기 상태: $(ss status)"
Y0=$(ss yes_tx)
my efl_lab -e "UPDATE account SET balance = balance + 1 WHERE id = 'B'"
echo "복제본 ACK 받은 커밋: $(( $(ss yes_tx) - Y0 ))건"
my2 -e "STOP REPLICA IO_THREAD"
t0=$(date +%s%N)
my efl_lab -e "UPDATE account SET balance = balance + 1 WHERE id = 'B'"
ms=$(( ($(date +%s%N) - t0) / 1000000 ))
echo "수신 스레드 정지 후 커밋 2초 이상 걸림: $([ $ms -ge 2000 ] && echo 예 || echo 아니오)"
echo "반동기 상태: $(ss status)"
my2 -e "START REPLICA IO_THREAD"
for i in $(seq 1 20); do [ "$(ss status)" = "ON" ] && break; my efl_lab -e "DO 1"; sleep 1; done
echo "복제본 재연결 후 반동기 상태: $(ss status)"
my -e "SET GLOBAL rpl_semi_sync_source_enabled = OFF"
```

예상 출력:

<!-- lab: expect -->
```text
반동기 상태: ON
복제본 ACK 받은 커밋: 1건
수신 스레드 정지 후 커밋 2초 이상 걸림: 예
반동기 상태: OFF
복제본 재연결 후 반동기 상태: ON
```

복제본이 붙어 있을 때 커밋은 복제본의 수신 ACK를 받고 끝났습니다. 수신 스레드를 멈추자 커밋이 타임아웃 2초를 꽉 채워 기다린 뒤 **성공**했고, 원본은 반동기 OFF(비동기)로 떨어졌습니다. 이 커밋은 어느 복제본에도 없으므로, 이 순간 원본이 사라지면 잃습니다. 복제본이 돌아와 따라잡으면 다시 ON이 됩니다. 마지막 줄은 원본의 반동기를 꺼서 다음 강의에 영향을 남기지 않게 합니다. 플러그인을 지우는 `UNINSTALL PLUGIN`은 반동기 복제본의 연결이 완전히 끊긴 뒤에야 됩니다.

### LAB 6-6. binlog와 relay log를 바이트로 읽기

공식 이미지에 `mysqlbinlog`가 없으므로 [innodb_files.py](../labs/innodb_files.py)의 `ibf binlog`로 2-2절 표를 직접 확인합니다. 새 binlog 파일로 넘긴 뒤 트랜잭션 두 개를 만들고, 원본의 binlog와 복제본의 relay log를 차례로 엽니다.

```bash
my -e "FLUSH BINARY LOGS"
myl -e "INSERT INTO account VALUES ('C', 50); UPDATE account SET balance = balance - 5 WHERE id = 'C';"
F=$(my -N -e "SHOW BINARY LOG STATUS" | cut -f1)
mycp "/var/lib/mysql/$F" "${LAB_TMP:-/tmp}/binlog"
ibf binlog "${LAB_TMP:-/tmp}/binlog"
my2 -N -e "SELECT WAIT_FOR_EXECUTED_GTID_SET('$(my -N -e "SELECT @@gtid_executed" | tr -d '\n')', 30) AS waited" | sed 's/^/복제본 적용 대기 결과(0=완료): /'
RF=$(my2 -e "SHOW REPLICA STATUS\G" | awk '/ Relay_Log_File:/ {print $2}')
docker compose -f "$MY_COMPOSE_FILE" --profile replica cp "replica:/var/lib/mysql/$RF" "${LAB_TMP:-/tmp}/relay" 2> /dev/null
ibf binlog "${LAB_TMP:-/tmp}/relay" --no-pos | grep -E "WRITE_ROWS|UPDATE_ROWS" | tail -2
```

예상 출력:

<!-- lab: expect -->
```text
파일 binlog: 803 바이트, 매직 fe 62 69 6e
  pos   유형                크기  server_id  next_pos  내용
    4   FORMAT_DESCRIPTION   123       8411       127  server_version=8.4.11 머리길이=19 체크섬=CRC32(이벤트마다 끝 4바이트)
  127   PREVIOUS_GTIDS        71       8411       198  이전 파일까지의 GTID 집합 1개 UUID
  198   GTID                  79       8411       277  GTID aa1ef847-f167-11f1-957c-faca9e18d7ac:855 last_committed=0 sequence_number=1
  277   QUERY                 78       8411       355  db=efl_lab query=BEGIN
  355   TABLE_MAP             64       8411       419  table_id=610 efl_lab.account 열 2개 유형=STRING,LONG
  419   WRITE_ROWS            42       8411       461  table_id=610 행 ('C', 50)
  461   XID                   31       8411       492  xid=9520
  492   GTID                  79       8411       571  GTID aa1ef847-f167-11f1-957c-faca9e18d7ac:856 last_committed=1 sequence_number=2
  571   QUERY                 87       8411       658  db=efl_lab query=BEGIN
  658   TABLE_MAP             64       8411       722  table_id=610 efl_lab.account 열 2개 유형=STRING,LONG
  722   UPDATE_ROWS           50       8411       772  table_id=610 전 ('C', 50) → 후 ('C', 45)
  772   XID                   31       8411       803  xid=9521
복제본 적용 대기 결과(0=완료): 0
WRITE_ROWS          server_id 8411  table_id=610 행 ('C', 50)
UPDATE_ROWS         server_id 8411  table_id=610 전 ('C', 50) → 후 ('C', 45)
```

읽는 법:

- 파일은 `FORMAT_DESCRIPTION`(4) → `PREVIOUS_GTIDS`로 시작하고, 트랜잭션마다 `GTID` → `QUERY BEGIN` → `TABLE_MAP` → `*_ROWS` → `XID` 다섯 이벤트입니다. 각 줄의 `next_pos`가 다음 줄의 `pos`와 같아서, 이벤트 머리의 `log_pos`만으로 파일을 끝까지 따라갈 수 있습니다.
- 행 이미지에 열 값이 그대로 들어 있습니다. UPDATE는 바뀌지 않은 `id`까지 전·후 이미지에 다 있습니다(`binlog_row_image=FULL`). CDC 도구가 이 값을 읽습니다.
- 두 번째 트랜잭션의 `last_committed=1`은 "`sequence_number` 1번이 커밋된 뒤에 적용하라"는 뜻이라, 복제본은 두 트랜잭션을 병렬로 적용하지 않습니다(같은 행 C를 고쳤으니 당연합니다). 겹치지 않는 트랜잭션들은 같은 `last_committed`를 받아 워커 여럿이 동시에 적용합니다.
- 복제본의 relay log에도 같은 행 이미지가 있고 `server_id`는 원본의 8411입니다. relay log는 원본 이벤트를 그대로 옮겨 적은 대기열입니다.

### 정리

```bash
myl <<< "DROP TABLE account;"
docker compose -f "$MY_COMPOSE_FILE" --profile replica rm -sfv replica > /dev/null 2>&1; echo "replica 정리"
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 기본 복제는 비동기 | 원본은 복제본을 기다리지 않음 | 원본 장애 시 최근 커밋 손실 가능. 손실 허용 범위를 문서화 |
| 반동기 ACK = 수신, 적용 아님 | relay log 기록까지만 기다림 | 복제본 읽기 일관성은 `WAIT_FOR_EXECUTED_GTID_SET`으로 따로 |
| 반동기 타임아웃 후 조용히 비동기 | `rpl_semi_sync_source_timeout` 기본 10초 | `Rpl_semi_sync_source_status` 감시·알림 |
| 복제본은 실수도 복제 | 정상 커밋은 그대로 전달 | 백업 + binlog 보관을 따로([05](05-maintenance-recovery.md)) |
| PK 없는 테이블은 행 기반 적용이 느림 | 행을 찾을 키가 없어 전체 탐색 | 모든 테이블에 PK |
| `gtid_purged` 이전은 binlog로 못 보냄 | binlog가 삭제됨 | 새 복제본은 백업(또는 clone)으로 시작 |
| errant GTID | 복제본에 직접 쓴 트랜잭션 | `super_read_only=ON` 고정, 승격 전 `GTID_SUBTRACT` 점검 |
| 승격은 후보 선택만이 아님 | 옛 원본이 살아 있으면 두 곳에서 쓰기(split-brain) | 옛 원본 펜싱(쓰기 차단·네트워크 격리), 라우팅 전환, 미확정 요청 재확인 |
| Group Replication은 별도 시스템 | 합의·인증 단계, 쓰기 충돌 시 롤백 | 일관성 수준(`group_replication_consistency`)에 따라 읽기 보장이 다름 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 복제본에서 방금 쓴 값이 안 보임 | 적용 지연 | 쓴 트랜잭션 GTID를 `GTID_SUBSET(g, @@gtid_executed)`, `replication_applier_status_by_worker` |
| `Replica_SQL_Running: No` | 적용 오류(중복 키, 행 없음 등) | `SHOW REPLICA STATUS\G`의 `Last_SQL_Error`, `performance_schema.replication_applier_status_by_worker`의 `LAST_ERROR_MESSAGE` |
| `Replica_IO_Running: Connecting` | 네트워크·계정·인증 문제 | `Last_IO_Error`, `repl` 계정 권한, `GET_SOURCE_PUBLIC_KEY` |
| `Got fatal error 1236 ... purged binary logs` | 복제본에 필요한 binlog가 원본에서 삭제됨 | 원본 `@@gtid_purged`, 복제본을 백업·clone으로 다시 만들기 |
| `Seconds_Behind_Source`가 0인데 값이 옛것 | 수신 자체가 늦거나 멈춤(값은 relay log 기준) | 원본 `gtid_executed`와 복제본 `RECEIVED_TRANSACTION_SET` 비교 |
| 원본 커밋이 주기적으로 수 초씩 멈춤 | 반동기 ACK 대기·타임아웃 | `Rpl_semi_sync_source_no_tx`·`status`, 복제본 네트워크 |

## 확인 문제

1. 반동기 복제에서 커밋 응답을 받았다면, 복제본에서 SELECT하면 그 값이 반드시 보이나요?
2. LAB 6-3에서 "수신됨 1, 적용됨 0"은 무슨 상태인가요?
3. 복제본에서 `super_read_only`를 끄고 테이블을 고치면 무엇이 문제인가요?
4. 앱이 "쓴 직후 복제본에서 읽기"를 안전하게 하려면?

<details><summary>답 보기</summary>

1. 아닙니다. 반동기 ACK는 복제본이 relay log에 받았다는 뜻이고 적용은 그 뒤입니다. 또 타임아웃이 나면 비동기로 후퇴해 ACK 없이 커밋됩니다.
2. 복제본의 수신 스레드는 그 트랜잭션을 받아 relay log에 썼지만, 적용 스레드가 아직 실행하지 않은 상태입니다. 복제본 테이블에는 옛 값이 있습니다.
3. 복제본 UUID의 errant GTID가 생겨 원본과 데이터가 갈라집니다. 나중에 그 복제본을 승격하면 다른 복제본에 그 트랜잭션이 전파되거나, binlog가 지워졌다면 복제가 멈춥니다.
4. 쓰기 응답에서 GTID를 받고(`session_track_gtids`), 복제본에서 `WAIT_FOR_EXECUTED_GTID_SET(gtid, 제한시간)`으로 기다린 뒤 읽습니다. 시간 초과면 원본에서 읽는 대체 경로를 둡니다.

</details>

---

[← 05 DDL·백업·복구](05-maintenance-recovery.md) · [학습 순서](../learning-path.md) · [다음: 07 운영·관측·보안 →](07-production-research.md)
