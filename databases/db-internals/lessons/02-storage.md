# 02. 디스크 저장소 — 파일, 페이지, 튜플, 그리고 LSM

[학습 순서](../learning-path.md) · [← 01 관계 모델과 SQL](01-relational-sql.md) · [다음: 03 버퍼 풀 →](03-buffer-pool.md)

[용어 사전](../glossary.md#02-디스크-저장소) · 원 강의 [#03 Database Storage: Files, Pages, Tuples](https://www.youtube.com/watch?v=PRLXdIMJhOg) · [#05 Log-Structured Database Storage](https://www.youtube.com/watch?v=2_sTdS4h-bY) · 노트 [03-storage1.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/03-storage1.pdf) · [05-storage2.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/05-storage2.pdf)

한 행을 읽을 때 데이터베이스는 디스크에서 일정한 크기의 **페이지**를 가져옵니다. 페이지 안에서 길이가 다른 행의 위치를 어떻게 찾는지, 변경 사항을 따로 모아 쓰면 디스크에 쓰는 순서가 어떻게 달라지는지 살펴봅니다.

이 강의를 마치면:

- 저장 계층에서 각 장치의 지연 시간을 사람 시간으로 환산해 감을 잡습니다.
- 슬롯 페이지가 삭제·압축 뒤에도 record ID를 유지하는 원리를 설명합니다.
- LSM 트리의 쓰기 경로(MemTable → SSTable → 병합)와 읽기 경로, 쓰기 증폭을 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 휘발성 경계 | 화이트보드와 공책 | 위(메모리)는 꺼지면 사라지고 바이트 단위 접근, 아래(디스크)는 남고 블록 단위 접근 |
| 페이지 | 공책 한 장 | 고정 크기 데이터 블록. PostgreSQL 8KB, MySQL 16KB, SQLite 4KB |
| 힙 파일 | 순서 없이 끼워 넣은 바인더 | 정렬 순서를 정하지 않고 행을 저장한 페이지들의 모음. 페이지의 위치는 별도 목록에서 찾습니다. |
| 슬롯 페이지 | 목차가 앞에 있는 장 | 앞쪽 슬롯 배열이 뒤쪽 튜플 위치를 가리킴 |
| record ID | 주소(장 번호, 줄 번호) | (페이지, 슬롯). PostgreSQL ctid 6바이트 |
| NULL 비트맵 | 결석 체크 칸 | 튜플 헤더의 비트 하나가 열 하나의 NULL 여부 |
| 오버플로 페이지 | 별지 | 페이지에 안 들어가는 큰 값. PostgreSQL TOAST(2KB 초과) |
| LSM 트리 | 메모장에 적고 밤에 정리 | 쓰기를 메모리에 모았다가 정렬된 파일로 내리고 주기적으로 병합 |
| SSTable | 정리된 사본 | 키로 정렬된 불변 파일 |
| 쓰기 증폭 | 같은 내용을 여러 번 옮겨 적기 | 논리 쓰기 1번에 실제 디스크 쓰기가 몇 번인가 |

Jim Gray의 비유(1ns를 1초로 바꾸면): L1 캐시 1초, DRAM 100초, SSD 약 4.4시간, HDD 약 3.3주, 테이프 31년. 그래서 DBMS의 목표는 **디스크 I/O를 줄이고, 해야 한다면 순차 I/O로** 하는 것입니다.

## 2. 구조: 디스크 지향 DBMS의 층

**그림 2-1. 물리 구조: 디스크 지향 DBMS의 층과 슬롯 페이지**

```mermaid
flowchart TB
    Q["쿼리 계획(11강)"] --> X["연산자 실행(10강)"]
    X --> AM["접근 방법: 힙·인덱스(05~06강)"]
    AM --> BP["버퍼 풀 관리자(03강)"]
    BP --> DM["디스크 관리자(이번 강의)"]
    DM --> F[("데이터 파일<br/>페이지 0, 1, 2 ...")]
    subgraph PAGE["슬롯 페이지 하나"]
        H["헤더"] --> SL["슬롯 배열 →"]
        SL -. "빈 공간" .- TD["← 튜플 데이터"]
    end
```

**그림 2-2. 논리 구조: 레코드 ID로 튜플 찾기**

```mermaid
flowchart LR
    RID["레코드 ID<br/>(page 2, slot 3)"] --> PD["페이지 디렉터리<br/>page 2 → 파일 위치"]
    PD --> PG["page 2"]
    PG --> SL["슬롯 배열 3번 칸<br/>오프셋 · 길이"]
    SL --> TU["튜플"]
    TU -. "옮겨도 슬롯만 고침<br/>레코드 ID는 그대로" .-> SL
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class RID ctrl
    class PD,PG,SL,TU store
```

슬롯 배열은 앞에서 뒤로, 튜플은 뒤에서 앞으로 자라고 둘이 만나면 페이지가 가득 찬 것입니다. 인덱스는 (페이지, 슬롯)만 기억하므로 페이지 **안에서** 튜플을 옮겨도 인덱스는 바뀌지 않습니다. 강사의 표현으로 "변경의 폭발 반경이 페이지 하나"입니다.

## 3. 동작 흐름: 페이지 하나를 읽고 고치기, 그리고 LSM 쓰기

**그림 2-3. 동작 흐름: 페이지 하나를 읽고 고치기**

```mermaid
sequenceDiagram
    autonumber
    participant E as 실행 엔진
    participant B as 버퍼 풀
    participant D as 디스크
    E->>B: page 2 주세요
    B->>D: 페이지 디렉터리로 위치 확인 후 읽기
    D-->>B: 프레임에 적재
    B-->>E: 포인터 반환(pin: 쓰는 동안 쫓아내지 않음)
    E->>E: 슬롯 3 튜플 수정, 페이지 dirty 표시
    E->>B: unpin
    B->>D: 나중에(교체될 때) dirty 페이지 기록
```

LSM은 다른 길을 택합니다.

**그림 2-4. 동작 흐름: LSM 쓰기**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant W as WAL
    participant M as MemTable
    participant L0 as L0 SSTable
    participant L1 as L1 SSTable
    C->>W: PUT k=v (크래시 대비 먼저 로그)
    C->>M: 메모리 정렬 구조에 기록(같은 키는 덮어씀)
    M->>L0: 가득 차면 키 순서로 정렬된 파일로 flush
    L0->>L1: 파일이 쌓이면 병합(같은 키는 최신만, 삭제 표시 정리)
    C->>M: GET k: MemTable → L0(최신부터) → L1 ...
```

## 4. 기능 한눈에

| 주제 | 강의 포인트 |
| --- | --- |
| 페이지 크기 | 읽기 위주는 큰 페이지, 쓰기 위주는 4~16KB(1바이트만 바꿔도 페이지를 통째로 씀) |
| 원자적 쓰기 | 하드웨어는 4KB만 원자적. DB 페이지가 더 크면 찢어진 쓰기(torn write) 대비 필요(MySQL doublewrite, PostgreSQL full_page_writes) |
| 페이지 헤더 | 크기, 체크섬, 버전, 압축 정보. Oracle은 스키마까지 넣어 페이지가 자급자족 |
| 튜플 헤더 | 가시성 정보(MVCC, 13강), NULL 비트맵 |
| 정렬(alignment) | 열을 8바이트 경계에 맞추려 패딩. 열 순서에 따라 튜플 크기가 달라짐 |
| 숫자 | float는 근사(0.1+0.2≠0.3). PostgreSQL numeric은 정확하지만 느림 |
| 큰 값 | 오버플로 페이지 체인, 압축, 접두사만 인라인(German string). 외부 파일(Oracle BFILE) |
| record ID | 앱이 의존하면 안 됨. 압축·VACUUM으로 바뀜 |
| 인덱스 조직 테이블 | 리프에 튜플 자체를 정렬해 저장(MySQL InnoDB, SQLite 기본) |
| LSM 압축 방식 | 레벨(L1부터 키 범위가 겹치지 않음, 읽기 유리) vs 유니버설(시간순 인접 파일 병합, 쓰기 유리) |
| 계보 | LSM 논문(O'Neil 1996) → Bigtable·LevelDB → RocksDB(Facebook 포크) → CockroachDB Pebble |

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　페이지 안의 행 이동 → 슬롯 번호와 실제 바이트 위치

1. **Skydive에 요청** “이 실습에서 ‘페이지 안의 행 이동’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘5-1. 슬롯 페이지: 삽입, 삭제, 압축, 슬롯 재사용’입니다.
3. **결과 확인** **슬롯 번호와 실제 바이트 위치**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 슬롯 페이지에서 튜플을 페이지 안에서 옮겨도 인덱스를 고치지 않아도 되는 이유는?

실행기 계획 · 출력 대조 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 5-1. 슬롯 페이지: 삽입, 삭제, 압축, 슬롯 재사용

```bash
source databases/db-internals/labs/env.sh
dbi page --size 128
```

예상 출력:

<!-- lab: expect -->
```text
[1] 가변 길이 튜플을 페이지(128B)가 찰 때까지 삽입
  삽입 'GZA'                  -> record ID (page 0, slot 0), 남은 공간 113B
  삽입 'RZA'                  -> record ID (page 0, slot 1), 남은 공간 106B
  삽입 'Method Man'           -> record ID (page 0, slot 2), 남은 공간 92B
  삽입 'Ghostface Killah'     -> record ID (page 0, slot 3), 남은 공간 72B
  삽입 'Raekwon'              -> record ID (page 0, slot 4), 남은 공간 61B
  삽입 'Inspectah Deck'       -> record ID (page 0, slot 5), 남은 공간 43B
  삽입 'U-God'                -> record ID (page 0, slot 6), 남은 공간 34B
  삽입 'Masta Killa'          -> record ID (page 0, slot 7), 남은 공간 19B
  삽입 'Cappadonna'           -> record ID (page 0, slot 8), 남은 공간 5B
  "Ol' Dirty Bastard" 삽입 실패: 빈 공간 5B < 필요 21B -> 새 페이지 필요
  페이지 0: 크기 128B | 헤더+슬롯배열 0..44 | 빈 공간 5B | 데이터 49..128 | 죽은 바이트 0B
    슬롯 0: offset=125 len= 3 -> 'GZA'
    슬롯 1: offset=122 len= 3 -> 'RZA'
    슬롯 2: offset=112 len=10 -> 'Method Man'
    슬롯 3: offset= 96 len=16 -> 'Ghostface Killah'
    슬롯 4: offset= 89 len= 7 -> 'Raekwon'
    슬롯 5: offset= 75 len=14 -> 'Inspectah Deck'
    슬롯 6: offset= 70 len= 5 -> 'U-God'
    슬롯 7: offset= 59 len=11 -> 'Masta Killa'
    슬롯 8: offset= 49 len=10 -> 'Cappadonna'

[2] 슬롯 1, 3 삭제 (데이터는 그대로, 슬롯만 비움)
  페이지 0: 크기 128B | 헤더+슬롯배열 0..44 | 빈 공간 5B | 데이터 49..128 | 죽은 바이트 19B
    슬롯 0: offset=125 len= 3 -> 'GZA'
    슬롯 1: (삭제됨)
    슬롯 2: offset=112 len=10 -> 'Method Man'
    슬롯 3: (삭제됨)
    슬롯 4: offset= 89 len= 7 -> 'Raekwon'
    슬롯 5: offset= 75 len=14 -> 'Inspectah Deck'
    슬롯 6: offset= 70 len= 5 -> 'U-God'
    슬롯 7: offset= 59 len=11 -> 'Masta Killa'
    슬롯 8: offset= 49 len=10 -> 'Cappadonna'

[3] 압축(compaction): 살아 있는 튜플을 뒤로 모음. 슬롯 번호는 그대로라 인덱스의 record ID가 깨지지 않음
  페이지 0: 크기 128B | 헤더+슬롯배열 0..44 | 빈 공간 24B | 데이터 68..128 | 죽은 바이트 0B
    슬롯 0: offset=125 len= 3 -> 'GZA'
    슬롯 1: (삭제됨)
    슬롯 2: offset=115 len=10 -> 'Method Man'
    슬롯 3: (삭제됨)
    슬롯 4: offset=108 len= 7 -> 'Raekwon'
    슬롯 5: offset= 94 len=14 -> 'Inspectah Deck'
    슬롯 6: offset= 89 len= 5 -> 'U-God'
    슬롯 7: offset= 78 len=11 -> 'Masta Killa'
    슬롯 8: offset= 68 len=10 -> 'Cappadonna'

[4] 빈 슬롯 재사용 삽입
  'Wu-Tang' -> slot 1
  페이지 0: 크기 128B | 헤더+슬롯배열 0..44 | 빈 공간 17B | 데이터 61..128 | 죽은 바이트 0B
    슬롯 0: offset=125 len= 3 -> 'GZA'
    슬롯 1: offset= 61 len= 7 -> 'Wu-Tang'
    슬롯 2: offset=115 len=10 -> 'Method Man'
    슬롯 3: (삭제됨)
    슬롯 4: offset=108 len= 7 -> 'Raekwon'
    슬롯 5: offset= 94 len=14 -> 'Inspectah Deck'
    슬롯 6: offset= 89 len= 5 -> 'U-God'
    슬롯 7: offset= 78 len=11 -> 'Masta Killa'
    슬롯 8: offset= 68 len=10 -> 'Cappadonna'
```

삭제는 슬롯만 비우고 데이터는 그대로 두므로 "죽은 바이트"가 생기고, 압축(compaction)으로 회수합니다. 압축 뒤에도 슬롯 번호(record ID)가 같다는 점을 확인하세요.

### 5-2. 튜플의 실제 바이트

```bash
source databases/db-internals/labs/env.sh
dbi tuple
```

예상 출력:

<!-- lab: expect -->
```text
행 (1, 21, 'GZA', 3.9)
  헤더: txn=0xABCD0001, NULL 비트맵=0000 (1=NULL, 오른쪽이 첫 컬럼)
  id         offset  5 len  4  1
  age        offset  9 len  2  21
  name       offset 11 len 16  인라인 문자열 길이 3
  (padding)  offset 27 len  5  word 정렬
  gpa        offset 32 len  8  3.9
  전체 40B: 01 00 cd ab 00 01 00 00 00 15 00 03 00 00 00 47 5a 41 00 00 00 00 00 00 00 00 00 00 00 00 00 00 33 33 33 33 33 33 0f 40

행 (2, None, 'Raekwon the Chef', None)
  헤더: txn=0xABCD0001, NULL 비트맵=1010 (1=NULL, 오른쪽이 첫 컬럼)
  id         offset  5 len  4  2
  age        offset  9 len  0  NULL(비트맵에만 표시, 공간 없음)
  name       offset  9 len 16  길이 16 > 12 -> 접두사 'Raek' + 오버플로 포인터(page 7, off 120)
  gpa        offset 25 len  0  NULL(비트맵에만 표시, 공간 없음)
  전체 25B: 01 00 cd ab 0a 02 00 00 00 10 00 00 00 52 61 65 6b 07 00 00 00 78 00 00 00
```

NULL인 열은 비트맵에 1로만 표시되고 공간을 차지하지 않습니다. 첫 행에서 `gpa`(8바이트 double) 앞에 5바이트 패딩이 들어간 것도 보세요. 열 순서를 바꾸면 패딩이 줄어듭니다.

### 5-3. LSM 트리

```bash
source databases/db-internals/labs/env.sh
dbi lsm --memtable 4 --fanout 3
```

예상 출력:

<!-- lab: expect -->
```text
[1] 쓰기: MemTable 4개가 차면 정렬해 SSTable로 내림, 한 레벨에 3개 모이면 병합
    flush -> L0 SSTable ['k01', 'k02', 'k07', 'k08']
    flush -> L0 SSTable ['k03', 'k04', 'k09', 'k10']
    flush -> L0 SSTable ['k05', 'k06', 'k11', 'k12']
    compaction L0 -> L1: 12개 키로 병합(삭제 표시 정리)
    flush -> L0 SSTable ['k00', 'k01', 'k07', 'k08']
    flush -> L0 SSTable ['k02', 'k03', 'k09', 'k10']
    flush -> L0 SSTable ['k04', 'k05', 'k11', 'k12']
    compaction L0 -> L1: 13개 키로 병합(삭제 표시 정리)

[2] 현재 구조
  MemTable: ['k05', 'k99']
  L0:
  L1: ['k00', 'k01', 'k02', 'k03', 'k04', 'k05', 'k06', 'k07', 'k08', 'k09', 'k10', 'k11', 'k12']

[3] 읽기 경로: MemTable -> L0(최신부터) -> L1 ... 처음 찾은 값이 최신
  get(k99) = 'last'  경로: MemTable
  get(k03) = 'v19'   경로: MemTable -> L1#0:이진탐색
  get(k05) = None    경로: MemTable
  get(k50) = None    경로: MemTable -> L1#0:범위밖

[4] 쓰기 증폭: 논리 쓰기 26회, SSTable에 실제로 쓴 레코드 49개 = 1.88배
```

`k05`는 MemTable의 삭제 표시(tombstone) 때문에 아래 레벨을 볼 필요도 없이 "없음"입니다. 쓰기 증폭이 1보다 큰 이유는 병합할 때 같은 레코드를 다시 쓰기 때문입니다. 레벨이 깊어질수록 이 값은 커집니다.

## 6. 제약사항

| 항목 | 내용 |
| --- | --- |
| 단일 사본 | 저장소 관리자는 페이지 사본을 하나만 관리. 복제는 아래(RAID)나 위(복제, 15강)에서 |
| 열 수 | PostgreSQL 테이블 최대 1600열([공식 문서 Appendix K](https://www.postgresql.org/docs/current/limits.html)) |
| 제자리 갱신 | 새 값이 자리에 안 맞으면 삭제 후 다른 곳에 삽입. 단편화와 임의 I/O |
| 클라우드 객체 저장소 | S3·HDFS는 덮어쓰기가 안 됨 → 추가 전용 설계가 필요 |
| LSM 읽기 | 여러 레벨을 봐야 함. 블룸 필터(06강)로 줄이지만 거짓 양성은 남음 |
| LSM 쓰기 증폭 | 병합이 같은 데이터를 반복해서 읽고 씀. SSD 수명·대역폭 소모 |

## 7. 문제 해결 (자주 헷갈리는 것)

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| 삭제했는데 테이블 파일 크기가 그대로 | 슬롯만 비우고 공간은 페이지 안에 남음 | PostgreSQL은 VACUUM이 재사용 표시, 반환은 VACUUM FULL |
| ctid가 바뀌었다 | 갱신·VACUUM으로 튜플 위치 이동 | 앱은 PK를 쓰고 record ID에 의존하지 않기 |
| 열 순서만 바꿨는데 테이블이 작아짐 | 정렬 패딩이 줄어듦 | 큰 고정 길이 열을 앞에 |
| RocksDB 디스크 사용량이 들쭉날쭉 | 병합 중에는 옛 파일과 새 파일이 같이 존재 | 병합 여유 공간 확보, 압축 방식 조정 |

## 8. 확인 문제

1. 슬롯 페이지에서 튜플을 페이지 안에서 옮겨도 인덱스를 고치지 않아도 되는 이유는?

<details><summary>답</summary>
인덱스는 (페이지, 슬롯)만 저장하고, 슬롯이 실제 오프셋을 가리키는 간접 참조이기 때문입니다. 튜플이 움직이면 슬롯의 오프셋만 바꾸면 됩니다.
</details>

2. LSM에서 `GET k`가 MemTable에서 tombstone을 만나면 왜 바로 "없음"이라고 답할 수 있나요?

<details><summary>답</summary>
읽기는 최신에서 오래된 순서(MemTable → L0 → L1)로 보고 처음 만난 기록이 최신 상태입니다. 최신 기록이 삭제 표시이므로 아래 레벨의 옛 값은 무효입니다.
</details>

3. 쓰기가 아주 많은 시계열 데이터에 레벨 압축과 유니버설 압축 중 어느 쪽이 맞을까요?

<details><summary>답</summary>
유니버설 압축입니다. 시간순으로 인접한 파일끼리만 병합해 쓰기 증폭이 적고, 시계열은 주로 최신 데이터를 읽기 때문입니다. 읽기가 많고 키 범위 조회가 잦으면 레벨 압축이 낫습니다.
</details>
