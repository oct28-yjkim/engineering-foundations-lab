# 14. 로깅과 복구 — 커밋한 것은 남기고, 안 한 것은 지운다

[학습 순서](../learning-path.md) · [← 13 낙관적 제어와 MVCC](13-occ-mvcc.md) · [다음: 15 분산 데이터베이스 →](15-distributed.md)

[용어 사전](../glossary.md#14-로깅과-복구) · 원 강의 [#21 Database Logging](https://www.youtube.com/watch?v=CedEy54pe3g) · [#22 Database Recovery](https://www.youtube.com/watch?v=X2jc4qalNy0) · 노트 [22-logging.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/22-logging.pdf) · [23-recovery.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/23-recovery.pdf)

저장에 성공했다는 응답 직후 서버가 멈췄습니다. 바뀐 페이지를 아직 디스크에 쓰지 않았다면 어떻게 복구할까요? **WAL**은 변경 내용을 페이지보다 먼저 기록합니다. ARIES는 그 기록을 분석하고 변경을 재현한 뒤 끝나지 않은 작업을 되돌립니다.

이 강의를 마치면:

- steal/force 정책 조합과 각각 필요한 undo·redo를 표로 정리합니다.
- WAL 규칙, 그룹 커밋, 체크포인트(blocking, fuzzy)를 설명합니다.
- LSN 종류(pageLSN, flushedLSN, recLSN, lastLSN)와 ARIES 3단계를 예제로 추적합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| undo | 취소 | 미완료·중단 트랜잭션의 효과 제거 |
| redo | 다시 적용 | 커밋된 트랜잭션 효과를 재적용 |
| steal | 퇴근 전 서랍 정리 허용 | 미커밋 dirty 페이지를 디스크에 써도 됨 |
| force | 퇴근 전 반드시 금고에 | 커밋 전에 그 트랜잭션 페이지를 모두 디스크에 |
| WAL | 블랙박스 | 변경된 데이터 페이지를 디스크에 쓰기 전에 그 변경을 로그에 먼저 남기는 규칙 |
| 그림자 페이징 | 사본을 고치고 표지만 바꿔 끼우기 | 새 페이지에 쓰고 루트 포인터를 원자적으로 교체 |
| 그룹 커밋 | 승객을 모아 버스 한 대로 | 여러 커밋의 로그를 fsync 한 번에 |
| 체크포인트 | 중간 저장 | 복구 시작 지점을 앞당김 |
| LSN | 로그 일련번호 | 로그 레코드마다 단조 증가하는 번호 |
| CLR | 취소했다는 기록 | undo할 때 쓰는 보상 로그. 다음에 되돌릴 위치(undoNext)를 가짐 |

| 정책 | 평상시 성능 | 복구 성능 | 필요한 것 |
| --- | --- | --- | --- |
| no-steal + force | 가장 느림 | 가장 빠름(할 일 없음) | 그림자 페이징 |
| steal + no-force | 가장 빠름 | 가장 느림 | undo + redo 로그(WAL). 대부분의 DBMS |

## 2. 구조: ARIES의 상태

**그림 14-1. 물리 구조: ARIES의 메모리 표와 디스크 로그**

```mermaid
flowchart LR
    subgraph MEM["메모리"]
        LB["로그 버퍼"]
        ATT["활성 트랜잭션 표(ATT)<br/>txn, 상태, lastLSN"]
        DPT["dirty 페이지 표(DPT)<br/>page, recLSN"]
        FL["flushedLSN"]
    end
    subgraph DISK["디스크"]
        LOG[("WAL")]
        PAGES[("데이터 페이지<br/>헤더에 pageLSN")]
        MR["MasterRecord<br/>마지막 체크포인트 위치"]
    end
    LB -- "fsync" --> LOG
    PAGES -. "pageLSN ≤ flushedLSN 일 때만 기록 가능" .- FL
```

**그림 14-2. 논리 구조: 로그 레코드의 LSN 연결**

```mermaid
flowchart LR
    L10["LSN 10<br/>T1 BEGIN"] --> L20["LSN 20<br/>T1 UPDATE A<br/>prevLSN 10"]
    L20 --> L30["LSN 30<br/>T2 UPDATE B"]
    L30 --> L40["LSN 40<br/>CLR: T1 UPDATE A 되돌림<br/>undoNext 10"]
    L40 -. "prevLSN" .-> L20
    CK["체크포인트<br/>ATT·DPT 사본"] -.-> L30
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class L10,L20,L30,L40 store
    class CK ctrl
```

## 3. 동작 흐름: 커밋과 복구

**그림 14-3. 동작 흐름: 커밋**

```mermaid
sequenceDiagram
    autonumber
    participant T as 트랜잭션
    participant LB as 로그 버퍼
    participant L as WAL(디스크)
    participant A as 앱
    T->>LB: UPDATE 로그 레코드(before, after, prevLSN)
    T->>LB: COMMIT 레코드
    LB->>L: fsync(그룹 커밋으로 여러 트랜잭션 함께)
    L-->>A: 커밋 성공 응답
    T->>LB: TXN-END (즉시 flush 불필요)
```

**그림 14-4. 동작 흐름: 장애 뒤 복구(분석·redo·undo)**

```mermaid
sequenceDiagram
    autonumber
    participant R as 복구 관리자
    participant L as WAL
    participant P as 페이지
    R->>L: 1) 분석: MasterRecord의 체크포인트부터 끝까지 → ATT·DPT 재구성
    R->>P: 2) 재실행: DPT의 최소 recLSN부터 모든 변경 재적용(패자 포함) 단, pageLSN ≥ LSN이면 건너뜀
    R->>L: 3) 취소: 패자 트랜잭션을 큰 LSN부터 거꾸로, 되돌릴 때마다 CLR 기록 → TXN-END
```

## 4. 기능 한눈에

| 주제 | 강의 포인트 |
| --- | --- |
| 원자적 쓰기 | 하드웨어는 4KB만 보장. 8KB 페이지는 찢어질 수 있음 → PostgreSQL full_page_writes |
| 그림자 페이징 | System R이 쓰다 버림(단편화로 순차 I/O 깨짐). LMDB, CouchDB. SQLite는 2010년 전까지 rollback journal(원본 페이지를 저널에) → 이후 WAL 모드 |
| WAL 규칙 | 페이지 기록 전에 그 로그가 디스크에. 커밋 응답 전에 COMMIT 레코드까지 디스크에 |
| 그룹 커밋 | fsync 1~5ms면 초당 수백~수천이 한계 → 묶어서 |
| 동기 커밋 | PostgreSQL `synchronous_commit` 기본 on, MySQL `innodb_flush_log_at_trx_commit` 기본 1. 끄면 수 ms의 커밋 손실 가능 |
| 로그 종류 | 물리(바이트 diff), 논리(SQL 문: 작지만 NOW()·RANDOM() 비결정성), 물리논리(페이지+슬롯 단위, 대부분) |
| WAL 활용 | 복제(로그를 보내 재생), CDC(Debezium, GoldenGate) |
| blocking 체크포인트 | 모두 멈추고 dirty 페이지를 다 쓴 뒤 기록. 100TB 버퍼 풀이면? |
| fuzzy 체크포인트 | CHECKPOINT-BEGIN … END(BEGIN 시점 ATT·DPT 포함). 그동안 트랜잭션 계속 |
| ARIES(Mohan 외 1992, IBM) | WAL, 재실행 때 역사 반복, 취소 때 CLR 기록. 약 70쪽 논문 |
| 복구 중 크래시 | 분석·재실행은 멱등이라 처음부터 다시. CLR 덕분에 취소도 중복 없이 이어감 |
| 최적화 | 재실행 중 flush 생략, 취소를 지연(페이지 접근 시 적용하고 바로 새 트랜잭션 받기) |

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　장애 직전의 로그와 커밋 여부 → 다시 적용할 변경과 되돌릴 변경

1. **Skydive에 요청** “이 실습에서 ‘장애 직전의 로그와 커밋 여부’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘5-1. ARIES 3단계 추적’입니다.
3. **결과 확인** **다시 적용할 변경과 되돌릴 변경**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** ARIES가 패자 트랜잭션의 변경까지 재실행하는 이유는?

실행기 계획 · 출력 대조 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 5-1. ARIES 3단계 추적

```bash
source databases/db-internals/labs/env.sh
dbi aries
```

예상 출력:

<!-- lab: expect -->
```text
로그(크래시 직전까지 flush됨):
  LSN  10 T1  BEGIN            ->      prevLSN=None
  LSN  20 T1  UPDATE  P1  A=1  -> A=2  prevLSN=10
  LSN  30 T2  BEGIN            ->      prevLSN=None
  LSN  40 T2  UPDATE  P2  B=5  -> B=6  prevLSN=30
  LSN  50 -   CKPT             ->      prevLSN=None
  LSN  60 T1  UPDATE  P3  C=7  -> C=8  prevLSN=20
  LSN  70 T1  COMMIT           ->      prevLSN=60
  LSN  80 T3  BEGIN            ->      prevLSN=None
  LSN  90 T3  UPDATE  P1  A=2  -> A=3  prevLSN=80
  LSN 100 T2  UPDATE  P3  C=8  -> C=9  prevLSN=40
디스크 페이지 pageLSN: {'P1': 20, 'P2': 40, 'P3': 0}

[1 분석] 체크포인트(LSN 50)의 ATT={'T1': 20, 'T2': 40}, DPT={'P1': 20, 'P2': 40}에서 시작
  LSN 60: P3 처음 더러워짐 -> DPT[P3] recLSN=60
  LSN 70: T1 커밋 -> ATT에서 제거
  결과 ATT(lastLSN)={'T2': 100, 'T3': 90}  DPT(recLSN)={'P1': 20, 'P2': 40, 'P3': 60}

[2 재실행] min(recLSN)=20부터, 커밋 여부와 상관없이 '역사 반복'
  LSN 20 P1: 건너뜀 (pageLSN 20 >= 20, 이미 디스크에 있음)
  LSN 40 P2: 건너뜀 (pageLSN 40 >= 40, 이미 디스크에 있음)
  LSN 60 P3: C=8 재적용, pageLSN=60
  LSN 90 P1: A=3 재적용, pageLSN=90
  LSN 100 P3: C=9 재적용, pageLSN=100

[3 취소] 패자 ['T2', 'T3']를 큰 LSN부터 되돌림. 되돌릴 때마다 CLR(보상 로그) 추가
  LSN 110: CLR T2 undo LSN 100 (P3 C=9 -> C=8), undoNext=40
  LSN 120: CLR T3 undo LSN 90 (P1 A=3 -> A=2), undoNext=80
  LSN 130: T3 END (취소 완료)
  LSN 140: CLR T2 undo LSN 40 (P2 B=6 -> B=5), undoNext=30
  LSN 150: T2 END (취소 완료)

CLR은 undoNext만 따라가므로 취소 도중 또 크래시가 나도 같은 일을 두 번 되돌리지 않음
```

읽는 법:

- 분석 결과 패자(ATT에 남은 것)는 T2·T3입니다. T1은 COMMIT을 봤으므로 승자입니다.
- 재실행은 LSN 20부터 시작하지만 P1·P2는 디스크 pageLSN이 이미 같아서 건너뜁니다. LSN 90(T3, 패자)도 재적용합니다. 역사를 그대로 반복한 뒤 취소하는 것이 ARIES의 규칙입니다.
- 취소는 가장 큰 LSN(100)부터 거꾸로, prevLSN 사슬을 따라갑니다.

### 5-2. 정책과 그룹 커밋

```bash
source databases/db-internals/labs/env.sh
dbi policy
```

예상 출력:

<!-- lab: expect -->
```text
버퍼 풀 정책과 필요한 로그
  | 정책 | 미커밋 페이지를 디스크에 써도 되나(steal) | 커밋 시 페이지를 꼭 내려야 하나(force) | 필요 |
  | no-steal + force | 아니오 | 예 | 로그 없음(그림자 페이징). 느림, 메모리 한계 |
  | steal + no-force | 예 | 아니오 | undo + redo 로그 = WAL. 대부분의 DB |

그룹 커밋: 커밋 여러 개를 모아 fsync 1번
  fsync 1회 2ms, 한 번에  1개 커밋 -> 최대 500 커밋/초
  fsync 1회 2ms, 한 번에  8개 커밋 -> 최대 4,000 커밋/초
  fsync 1회 2ms, 한 번에 64개 커밋 -> 최대 32,000 커밋/초
```

### 5-3. SQLite 저널 모드 확인

```bash
python3 - <<'PY'
import sqlite3, tempfile, os
d = tempfile.mkdtemp(); path = os.path.join(d, "j.db")
db = sqlite3.connect(path)
print("기본 저널 모드:", db.execute("PRAGMA journal_mode").fetchone()[0])
print("WAL로 전환:", db.execute("PRAGMA journal_mode=WAL").fetchone()[0])
db.execute("CREATE TABLE t(x)"); db.execute("INSERT INTO t VALUES (1)"); db.commit()
print("디렉터리 파일:", sorted(os.listdir(d)))
print("체크포인트(busy, WAL 프레임 수, 옮긴 프레임 수):", db.execute("PRAGMA wal_checkpoint").fetchone())
PY
```

예상 출력:

<!-- lab: expect -->
```text
기본 저널 모드: delete
WAL로 전환: wal
디렉터리 파일: ['j.db', 'j.db-shm', 'j.db-wal']
체크포인트(busy, WAL 프레임 수, 옮긴 프레임 수): (0, 3, 3)
```

WAL 모드에서는 변경이 `j.db-wal`에 먼저 쌓이고, 체크포인트가 그것을 본 파일로 옮깁니다. SQLite는 파일 형식을 2050년까지 지원하겠다고 밝혔습니다([SQLite LTS](https://www.sqlite.org/lts.html)).

## 6. 제약사항

| 항목 | 내용 |
| --- | --- |
| 로그 증가 | 체크포인트 없으면 무한 증가, 복구 시간도 증가 |
| fsync 비용 | 커밋 지연의 하한. 그룹 커밋으로 처리량은 올리지만 개별 지연은 남음 |
| 논리 로그 | 비결정 함수, 동시성 순서 재현이 어려움 |
| 긴 트랜잭션 | undo할 양이 많아 복구가 느림 |
| 감사 보관 | 금융은 로그를 수년 보관(Sarbanes-Oxley 7년) |

## 7. 문제 해결 (자주 헷갈리는 것)

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| PostgreSQL WAL 디렉터리가 꽉 참 | 복제 슬롯이 WAL을 붙잡음, 아카이브 실패 | pg_replication_slots 확인 |
| 체크포인트 때마다 I/O 급증 | dirty 페이지를 한꺼번에 기록 | checkpoint_completion_target으로 분산 |
| synchronous_commit=off인데 데이터가 사라짐 | 커밋 응답 후 로그 flush 전에 크래시 | 손실 허용 범위를 결정하고 켜기 |
| 크래시 후 재시작이 오래 걸림 | 마지막 체크포인트 이후 로그가 많음 | 체크포인트 주기 단축(평상시 I/O와 균형) |

## 8. 확인 문제

1. 페이지 i를 디스크에 쓸 수 있는 조건을 LSN으로 말해 보세요.

<details><summary>답</summary>
pageLSN<sub>i</sub> ≤ flushedLSN 입니다. 그 페이지를 마지막으로 고친 로그 레코드가 이미 디스크에 있어야 합니다.
</details>

2. ARIES가 패자 트랜잭션의 변경까지 재실행하는 이유는?

<details><summary>답</summary>
크래시 순간의 상태를 정확히 복원(역사 반복)한 다음 일반적인 취소 절차로 되돌리기 위해서입니다. 그래야 페이지 상태와 로그(CLR 포함)가 일관되고, 취소 중 다시 크래시가 나도 같은 절차로 이어갈 수 있습니다.
</details>

3. CLR 자체는 왜 취소(undo)하지 않나요?

<details><summary>답</summary>
CLR은 이미 취소를 했다는 기록이기 때문입니다. 대신 undoNext로 다음에 되돌릴 레코드를 가리켜서 같은 작업을 두 번 되돌리지 않게 합니다.
</details>
