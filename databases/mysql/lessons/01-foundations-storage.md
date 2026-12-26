# 01. 저장 구조 딥다이브 — 테이블스페이스·페이지·클러스터형 인덱스

[← 00 개요](00-overview-first-query.md) · [학습 순서](../learning-path.md) · [다음: 02 버퍼 풀·redo·MVCC →](02-buffer-redo-mvcc.md)

[용어 사전](../glossary.md) · [공식 문서: 클러스터형·보조 인덱스](https://dev.mysql.com/doc/refman/8.4/en/innodb-index-types.html) · [인덱스 물리 구조](https://dev.mysql.com/doc/refman/8.4/en/innodb-physical-structure.html) · [파일 공간 관리](https://dev.mysql.com/doc/refman/8.4/en/innodb-file-space.html) · [행 형식](https://dev.mysql.com/doc/refman/8.4/en/innodb-row-format.html)

주문 번호로 찾을 때와 다른 열로 찾을 때 읽는 페이지 수가 왜 다를까요? InnoDB는 **기본 키** 순서로 정렬된 인덱스 끝에 행을 저장합니다. 보조 인덱스에 필요한 값이 없으면 거기서 얻은 기본 키로 행을 다시 찾습니다.

이 강의를 마치면:

- 테이블스페이스 › 세그먼트 › 익스텐트 › 페이지 › 레코드 계층을 그림으로 설명합니다.
- `INNODB_INDEXES`의 필드 수로 "보조 인덱스에 PK가 들어 있다"를 직접 확인합니다.
- 순차 PK와 무작위 PK를 2만 행씩 넣고 리프 페이지 수 차이(304 vs 448)를 잽니다.
- 커버링 인덱스와 비커버링 인덱스의 실행 계획 차이를 읽습니다.
- `.ibd` 파일을 바이트로 열어 페이지 머리, 레코드 사슬, 삭제 표시, 숨은 열, 파일 안의 테이블 정의(SDI)를 직접 읽습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 테이블스페이스 | 장부철 | 페이지를 담은 파일. `innodb_file_per_table=ON`(기본)이면 테이블마다 `.ibd` 하나 |
| 페이지 | 장부 한 장 | 16KB 고정 크기. 디스크·메모리 사이 이동 단위 |
| 익스텐트 | 장부 64장 묶음 | 연속 페이지 64개(1MB). 큰 테이블은 익스텐트 단위로 공간을 받음 |
| 세그먼트 | 장부철 안의 칸막이 | 인덱스 하나는 리프용·비리프용 세그먼트 두 개를 가짐 |
| B+트리 | 목차 → 소목차 → 본문 | 위쪽 페이지는 "어느 페이지로 가라"만 담고, 맨 아래 리프에 실제 레코드 |
| 클러스터형 인덱스 | 주민번호 순으로 꽂힌 서류철 | 기본 키 순서로 행을 저장하는 B+트리. 가장 아래쪽 페이지에 실제 행 전체가 들어 있습니다. |
| 보조 인덱스 | 이름순 찾아보기 카드 | (보조 키, PK) 쌍을 담은 별도 B+트리. 행을 보려면 PK로 다시 찾음 |
| 커버링 인덱스 | 찾아보기 카드만으로 답이 됨 | 쿼리에 필요한 열이 전부 인덱스에 있어 행을 찾으러 가지 않음 |
| `GEN_CLUST_INDEX` | 자동 일련번호 | PK도 NOT NULL UNIQUE 키도 없으면 InnoDB가 6바이트 숨은 `DB_ROW_ID`로 만드는 클러스터형 인덱스 |
| 숨은 열 | 서류 뒷면 도장 | 모든 행에 붙는 `DB_TRX_ID`(마지막 수정 트랜잭션)·`DB_ROLL_PTR`(undo 위치) |
| 페이지 분할 | 장부가 꽉 차서 둘로 나눔 | 가운데에 끼워 넣을 자리가 없으면 페이지를 쪼갬. 반쯤 빈 페이지가 생김 |
| 오버플로 페이지 | 별첨 서류 | 행에 다 못 넣는 긴 TEXT·BLOB 값을 따로 담는 LOB 페이지 |

## 2. 구조

**그림 1-1. 물리 구조: 테이블 하나가 파일에 놓이는 모양**

```mermaid
flowchart TB
    subgraph FILE["파일 /var/lib/mysql/efl_lab/orders.ibd"]
        HDR["관리 페이지<br/>FSP 헤더 · IBUF 비트맵 · INODE · SDI"]
        subgraph SEG_P["PRIMARY 인덱스 세그먼트"]
            ROOT["루트 페이지<br/>(키, 자식 페이지 번호)"]
            L1["리프 페이지<br/>id 1..66 행 전체"]
            L2["리프 페이지<br/>id 67..132 행 전체"]
        end
        subgraph SEG_S["ix_customer 인덱스 세그먼트"]
            SROOT["루트 페이지"]
            SL["리프 페이지<br/>(customer_id, id) 쌍"]
        end
        LOB[("LOB 페이지<br/>긴 TEXT·BLOB 값")]
    end
    ROOT -->|"자식 포인터"| L1
    ROOT -->|"자식 포인터"| L2
    L1 -.->|"다음 페이지 링크"| L2
    SROOT -->|"자식 포인터"| SL
    L2 -.->|"20바이트 포인터"| LOB
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class ROOT,SROOT,HDR ctrl
    class L1,L2,SL,LOB store
```

새 `.ibd` 파일은 처음부터 관리 페이지 몇 장을 잡고 시작합니다. 00강에서 본 빈 테이블 파일 114,688바이트는 16KB 페이지 7장입니다. 데이터가 늘면 처음에는 페이지 단위로, 커지면 익스텐트(1MB) 단위로 파일이 자랍니다.

**그림 1-2. 논리 구조: 클러스터형 인덱스와 보조 인덱스의 관계**

```mermaid
flowchart LR
    Q["WHERE customer_id = 7"] -->|"1 보조 인덱스 탐색"| SEC["ix_customer<br/>(customer_id, id)"]
    SEC -->|"2 찾은 id로"| PK["PRIMARY<br/>(id → 행 전체)"]
    PK -->|"3 행 열 읽기"| ROW["행<br/>id · DB_TRX_ID · DB_ROLL_PTR<br/>customer_id · total"]
    ROW -.->|"옛 버전"| UNDO[("undo 로그")]
    Q2["SELECT id ... WHERE customer_id = 7"] -->|"커버링: 1에서 끝"| SEC
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class SEC,PK proc
    class ROW,UNDO store
    class Q,Q2 ext
```

### 2-1. 컴포넌트별 상세

위 두 그림에 나온 부품을 하나씩 떼어 봅니다. 모든 카드는 같은 여섯 칸(하는 일 · 구조 · 동작 · 저장 형식 · 기본값과 제약 · 관측)으로 씁니다.

#### 테이블스페이스 파일 (`.ibd`)

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 페이지를 담는 파일입니다. 서버 안에서는 파일 이름이 아니라 **공간 ID(space_id)** 로 구분합니다 |
| 구조 | 페이지 0 = FSP 머리(공간 ID·파일 크기·flags·빈 익스텐트 목록), 1 = IBUF 비트맵(페이지마다 남은 공간 등급), 2 = INODE(세그먼트 목록), 3 = SDI(테이블 정의), 4부터 = 인덱스 루트와 데이터 |
| 동작 | 세그먼트는 처음 32장까지 낱장(조각 페이지)으로 받고, 그 뒤로는 익스텐트(64장 = 1MiB) 단위로 받습니다. 그래서 작은 테이블 파일은 7페이지(112KiB)에서 시작해 조금씩, 큰 테이블은 1MiB 이상씩 커집니다 |
| 저장 형식 | 16,384바이트 페이지가 이어진 것뿐입니다. 페이지 n은 파일 offset `n × 16384`에서 시작합니다(그림 1-3) |
| 기본값과 제약 | `innodb_file_per_table=ON`. 파일만 다른 서버로 복사하면 못 씁니다. 공간 ID와 데이터 사전이 맞아야 하므로 `FLUSH TABLES ... FOR EXPORT` → 파일과 `.cfg` 복사 → `ALTER TABLE ... IMPORT TABLESPACE` 순서를 따릅니다 |
| 관측 | `information_schema.INNODB_TABLESPACES`, LAB 1-6 `ibf space` |

#### 페이지 (INDEX 페이지)

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 디스크와 버퍼 풀 사이를 오가는 단위입니다. B+트리의 노드 하나가 페이지 하나입니다 |
| 구조 | FIL 머리 38바이트 → INDEX 머리 36바이트 + 세그먼트 머리 20바이트 → infimum·supremum(가짜 최소·최대 레코드) → 사용자 레코드 더미(heap) → 빈 공간 → 페이지 디렉터리(뒤에서 앞으로 자람) → FIL 꼬리 8바이트 |
| 동작 | 레코드는 들어온 순서대로 heap에 쌓이고, 키 순서는 각 레코드의 **next 포인터** 사슬이 만듭니다. 페이지 디렉터리는 레코드 4~8개마다 하나씩 대표 레코드의 위치를 담아 페이지 안에서도 이진 탐색을 합니다 |
| 저장 형식 | 정수는 big-endian입니다. 머리의 `FIL_PAGE_LSN`(8바이트) 하위 4바이트를 꼬리에 한 번 더 적어, 둘이 다르면 쓰다 만 페이지로 판단합니다 |
| 기본값과 제약 | `innodb_page_size=16384`(데이터 디렉터리를 만들 때 정하면 못 바꿈). 페이지 한 장의 레코드 수는 디렉터리 슬롯 수와 heap 번호 13비트(최대 8,191)로 묶입니다 |
| 관측 | LAB 1-7 `ibf page`, `INNODB_BUFFER_PAGE`(메모리 쪽) |

#### 레코드 (행 형식 `DYNAMIC`)

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 행 하나를 바이트로 적은 것입니다. 클러스터형 인덱스 리프에서는 행 전체, 보조 인덱스에서는 (보조 키, PK)입니다 |
| 구조 | 레코드 시작점(origin) **앞쪽**에 가변 길이 목록(열 순서의 거꾸로) → NULL 비트맵 → 머리 5바이트, origin **뒤쪽**에 PK → `DB_TRX_ID` 6바이트 → `DB_ROLL_PTR` 7바이트 → 나머지 열 |
| 동작 | DELETE는 레코드를 바로 지우지 않고 머리의 **삭제 표시** 비트만 켭니다. 실제 제거는 purge([02](02-buffer-redo-mvcc.md))가 합니다. UPDATE는 가능하면 제자리에서 고치고, 옛 값은 undo로 보냅니다 |
| 저장 형식 | 부호 있는 정수는 부호 비트를 뒤집어 저장해(1 → `80 00 00 01`) 바이트 비교만으로 정렬됩니다. NULL 값은 비트맵의 비트 하나로 표현하고 값 칸은 차지하지 않습니다. `utf8mb4`의 `CHAR(n)`도 가변 길이로 저장됩니다(LAB 1-8) |
| 기본값과 제약 | `innodb_default_row_format=dynamic`. 긴 값이 행에 안 들어가면 20바이트 포인터만 남기고 LOB 페이지로 보냅니다 |
| 관측 | LAB 1-8 `ibf rows --hex` |

#### 클러스터형 인덱스

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 테이블 그 자체입니다. PK 순서로 정렬된 B+트리이고, 리프에 행 전체가 있습니다 |
| 구조 | 리프용·비리프용 세그먼트 두 개. 비리프 레코드는 (PK, 자식 페이지 번호 4바이트), 리프 레코드는 (PK, 숨은 열 2개, 나머지 열) |
| 동작 | PK 탐색은 루트 → 리프로 내려갑니다. 순차 PK는 오른쪽 끝 리프에 붙고, 무작위 PK는 찬 페이지 가운데를 쪼갭니다(LAB 1-2) |
| 저장 형식 | 리프 페이지끼리 FIL 머리의 prev·next(각 4바이트)로 이어져 범위 스캔을 합니다 |
| 기본값과 제약 | PK가 없으면 첫 NOT NULL UNIQUE 키, 그것도 없으면 숨은 6바이트 `DB_ROW_ID`로 `GEN_CLUST_INDEX`를 만듭니다 |
| 관측 | `INNODB_INDEXES`(`PAGE_NO` = 루트 페이지), `mysql.innodb_index_stats`(`n_leaf_pages`·`size`) |

#### 보조 인덱스

| 칸 | 내용 |
| --- | --- |
| 하는 일 | PK가 아닌 열로 찾게 하는 별도 B+트리입니다 |
| 구조 | 리프 레코드 = (보조 키, PK). 숨은 열 `DB_TRX_ID`·`DB_ROLL_PTR`가 없어서, 대신 페이지 머리의 `PAGE_MAX_TRX_ID`로 "이 페이지를 최근에 고친 트랜잭션"을 기억합니다 |
| 동작 | 찾은 PK로 클러스터형 인덱스를 다시 내려갑니다(비커버링). 필요한 열이 다 있으면 거기서 끝납니다(커버링, LAB 1-4) |
| 저장 형식 | 클러스터형 인덱스와 같은 INDEX 페이지 형식입니다. `PAGE_INDEX_ID`만 다릅니다 |
| 기본값과 제약 | PK 폭이 모든 보조 인덱스 항목에 복사됩니다. 키 하나 최대 3,072바이트 |
| 관측 | `INNODB_INDEXES.N_FIELDS`(LAB 1-1) |

#### LOB 저장

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 행에 다 못 넣는 긴 TEXT·BLOB·JSON 값을 따로 담습니다 |
| 구조 | 행에 20바이트 포인터(공간 ID·페이지 번호·offset·길이) → `LOB_FIRST` 페이지 → `LOB_DATA` 페이지들 |
| 동작 | 행 하나가 페이지의 절반 가까이를 넘으면 가장 긴 가변 길이 열부터 행 밖으로 보냅니다 |
| 저장 형식 | 페이지 유형 번호 24(`LOB_FIRST`)·23(`LOB_DATA`)·22(`LOB_INDEX`) |
| 기본값과 제약 | 40바이트 이하 열은 행 안에 남습니다. 긴 값을 통째로 고치면 새 LOB 페이지를 쓰고, 옛 값은 purge가 정리할 때까지 남습니다. `SELECT *`는 이 페이지까지 읽습니다 |
| 관측 | LAB 1-5 `INNODB_BUFFER_PAGE`의 `PAGE_TYPE` |

#### SDI (파일 안의 테이블 정의)

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 데이터 사전(`mysql.ibd`)에 있는 테이블 정의의 사본을 `.ibd` 안에도 둡니다. 데이터 사전이 망가졌을 때나 파일을 옮길 때 이 사본으로 열 구성을 압니다 |
| 구조 | 페이지 3에 있는 작은 B-트리. 레코드 하나 = (종류, ID, 숨은 열 2개, 원래 길이, 압축 길이, zlib으로 압축한 JSON) |
| 동작 | `CREATE`·`ALTER TABLE`이 데이터 사전과 SDI를 함께 고칩니다 |
| 저장 형식 | JSON 안에 열 이름·유형·순서와 숨은 열 `DB_TRX_ID`·`DB_ROLL_PTR`까지 있습니다 |
| 기본값과 제약 | 원래 도구는 `ibd2sdi`인데, 실습 이미지(서버 최소 패키지)에는 없어서 `ibf sdi`로 대신 봅니다 |
| 관측 | LAB 1-9 `ibf sdi` |

### 2-2. 파일 형식: `.ibd` 바이트 지도

아래 오프셋은 MySQL 소스 `mysql-8.4.11` 태그의 [fil0types.h](https://github.com/mysql/mysql-server/blob/mysql-8.4.11/storage/innobase/include/fil0types.h), [page0types.h](https://github.com/mysql/mysql-server/blob/mysql-8.4.11/storage/innobase/include/page0types.h), [rem/rec.h](https://github.com/mysql/mysql-server/blob/mysql-8.4.11/storage/innobase/rem/rec.h)에서 확인했습니다. LAB 1-6~1-9가 같은 값을 실제 파일에서 읽습니다.

**그림 1-3a. 논리 구조: INDEX 페이지의 앞과 뒤에 저장되는 정보**

```mermaid
flowchart TB
    A["0~37 · FIL 머리"] --> B["38~93 · INDEX와 세그먼트 머리"]
    B --> C["94~119 · infimum과 supremum"]
    C --> D["120부터 · 사용자 레코드"]
    D --> E["빈 공간"]
    E --> F["페이지 디렉터리"]
    F --> G["16376~16383 · FIL 꼬리"]
```

페이지 한 장은 16,384바이트입니다. 레코드는 앞에서부터 쌓이고, 디렉터리의 슬롯은 뒤에서부터 2바이트씩 늘어납니다.

| 영역 | 기록하는 값 |
| --- | --- |
| FIL 머리 38바이트 | 체크섬, 페이지 번호, 이전·다음 페이지, LSN, 유형, 공간 ID |
| INDEX 머리 36바이트와 세그먼트 머리 20바이트 | 슬롯 수, heap top, 레코드 수, 최대 트랜잭션 ID, 레벨, 인덱스 ID와 세그먼트 정보 |
| 경계 레코드 2개 | 각각 머리 5바이트와 문자열 8바이트 |
| FIL 꼬리 8바이트 | 체크섬과 LSN 하위 4바이트 |

**그림 1-3b. 논리 구조: 페이지 안에서 키를 찾는 순서**

```mermaid
flowchart LR
    D["디렉터리 슬롯"] -->|"이진 탐색"| R["대표 레코드 위치"]
    R -->|"next로 이동"| K["찾는 키"]
```

레코드는 삽입된 순서로 쌓입니다. 키 순서로 읽을 때는 `next`에 저장된 상대 위치를 따라갑니다.

**FIL 머리와 꼬리 (모든 페이지 공통)**

| offset | 크기 | 필드 | 뜻 |
| --- | --- | --- | --- |
| 0 | 4 | `FIL_PAGE_SPACE_OR_CHKSUM` | 페이지 체크섬(기본 `crc32`) |
| 4 | 4 | `FIL_PAGE_OFFSET` | 페이지 번호. 파일 offset ÷ 16384와 같아야 함 |
| 8 · 12 | 4 · 4 | `FIL_PAGE_PREV` · `NEXT` | 같은 레벨의 이웃 페이지. 없으면 `FF FF FF FF` |
| 16 | 8 | `FIL_PAGE_LSN` | 이 페이지를 마지막으로 고친 redo 위치 |
| 24 | 2 | `FIL_PAGE_TYPE` | 17855 = INDEX, 17853 = SDI, 8 = FSP_HDR, 5 = IBUF_BITMAP, 3 = INODE, 2 = UNDO_LOG, 24·23 = LOB |
| 34 | 4 | `FIL_PAGE_SPACE_ID` | 공간 ID |
| 16376 | 8 | 꼬리 | 체크섬 4 + LSN 하위 4바이트 |

**INDEX 머리 (38부터)**

| offset | 크기 | 필드 | 뜻 |
| --- | --- | --- | --- |
| 38 | 2 | `PAGE_N_DIR_SLOTS` | 페이지 디렉터리 슬롯 수 |
| 40 | 2 | `PAGE_HEAP_TOP` | heap의 끝(여기서부터 빈 공간) |
| 42 | 2 | `PAGE_N_HEAP` | heap 레코드 수(infimum·supremum·삭제 표시 포함). 최상위 비트 1 = COMPACT 계열 |
| 46 | 2 | `PAGE_GARBAGE` | 지워진 레코드가 남긴 재사용 가능 바이트 |
| 54 | 2 | `PAGE_N_RECS` | 사용자 레코드 수(삭제 표시 포함, infimum·supremum 제외) |
| 56 | 8 | `PAGE_MAX_TRX_ID` | 보조 인덱스 페이지를 고친 최대 트랜잭션 ID |
| 64 | 2 | `PAGE_LEVEL` | 0 = 리프 |
| 66 | 8 | `PAGE_INDEX_ID` | `INNODB_INDEXES.INDEX_ID`와 같은 값 |
| 99 · 112 | 8 · 8 | infimum · supremum | 문자열 `infimum`·`supremum`이 그대로 들어 있는 가짜 레코드(각각 앞에 머리 5바이트) |

**COMPACT·DYNAMIC 레코드 (origin 기준)**

| 위치 | 크기 | 필드 | 뜻 |
| --- | --- | --- | --- |
| origin − 5 − N − V … | V | 가변 길이 목록 | 가변 길이 열마다 1~2바이트, 열 순서의 **거꾸로** |
| origin − 5 − N … | N | NULL 비트맵 | NULL 허용 열마다 1비트 |
| origin − 5 | 1 | info 4비트 + n_owned 4비트 | info: 0x20 = 삭제 표시, 0x10 = 비리프 최소 레코드, 0x40 = 행 버전 있음(INSTANT) |
| origin − 4 | 2 | heap_no 13비트 + 상태 3비트 | 상태: 0 일반, 1 노드 포인터, 2 infimum, 3 supremum. heap_no는 잠금 비트맵의 번호([03](03-locking-transactions.md)) |
| origin − 2 | 2 | next | 다음 레코드까지의 **상대** offset(부호 있음) |
| origin | … | 열 값 | PK → `DB_TRX_ID` 6 → `DB_ROLL_PTR` 7(최상위 비트 1 = insert undo, 롤백 세그먼트 7비트, undo 페이지 4바이트, offset 2바이트) → 나머지 열 |

## 3. 동작 흐름

<a id="my02"></a>

**그림 1-4. 동작 흐름: 보조 인덱스로 행 하나 찾기**

```mermaid
sequenceDiagram
    autonumber
    participant E as 실행기
    participant S as ix_customer B+트리
    participant P as PRIMARY B+트리
    participant BP as 버퍼 풀
    E->>S: customer_id = 7 의 첫 항목
    S->>BP: 루트 → 리프 페이지 (없으면 디스크 읽기)
    S-->>E: (7, id=7)
    alt 커버링 (SELECT id)
        E->>E: 인덱스 값만으로 결과 행 완성
    else 비커버링 (SELECT id, total)
        E->>P: id = 7 로 다시 탐색
        P->>BP: 루트 → 리프 페이지
        P-->>E: 행 전체 (total 포함)
    end
    E->>S: 다음 항목 (같은 리프의 다음 레코드)
    Note over E,S: customer_id = 7 이 끝날 때까지 반복
```

**삽입과 페이지 분할:** 순차 PK(자동 증가 등)는 항상 맨 오른쪽 리프에 붙으므로 페이지를 거의 꽉 채웁니다. 무작위 PK(UUID 등)는 이미 찬 페이지 가운데에 끼어들어 페이지를 둘로 나누고, 나뉜 페이지는 반쯤 빈 채로 남습니다. 그래서 같은 행 수라도 무작위 PK 쪽 페이지가 더 많습니다(LAB 1-2).

## 4. 기능 한눈에

| 기능 | 대표 명령 |
| --- | --- |
| 인덱스 정의 보기 | `SHOW CREATE TABLE t;`, `SHOW INDEX FROM t;` |
| InnoDB 내부 인덱스·필드 | `information_schema.INNODB_INDEXES`(N_FIELDS), `INNODB_FIELDS` |
| 테이블스페이스 | `information_schema.INNODB_TABLESPACES`(파일·페이지 크기·행 형식) |
| 인덱스 페이지 수 | `mysql.innodb_index_stats`의 `size`(할당 페이지)·`n_leaf_pages` |
| 버퍼 풀에 올라온 페이지 | `information_schema.INNODB_BUFFER_PAGE`(운영 서버에서는 무거우니 피함) |
| 접근 경로 확인 | `EXPLAIN FORMAT=TREE SELECT ...` |
| 실제 읽은 행 수 | `FLUSH STATUS;` 후 쿼리, `SHOW SESSION STATUS LIKE 'Handler_read%';` |
| 인덱스 추가 | `ALTER TABLE t ADD INDEX ix (a, b), ALGORITHM=INPLACE, LOCK=NONE;` |
| 파일 바이트 해석 | `FLUSH TABLES t FOR EXPORT;` 후 사본에 `ibf space · page · rows · sdi`([innodb_files.py](../labs/innodb_files.py)) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　기본 키와 보조 키 → 레코드 위치를 찾는 순서

1. **Skydive에 요청** “이 실습에서 ‘기본 키와 보조 키’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 1-1. 보조 인덱스 안에 PK가 있다’입니다.
3. **결과 확인** **레코드 위치를 찾는 순서**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** SELECT id FROM orders WHERE customer&#95;id = 7이 PRIMARY를 읽지 않아도 되는 이유는?

실행기 계획 · 출력 대조 11 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/mysql/labs/env.sh
lab_up
```

### LAB 1-1. 보조 인덱스 안에 PK가 있다

2만 행짜리 주문 테이블을 만들고 InnoDB가 실제로 만든 인덱스와 필드 수를 봅니다.

```sql
SET SESSION cte_max_recursion_depth = 20000;
CREATE TABLE orders (
  id BIGINT PRIMARY KEY,
  customer_id INT NOT NULL,
  total DECIMAL(10,2) NOT NULL,
  KEY ix_customer (customer_id)
) ENGINE=InnoDB;
INSERT INTO orders
WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM s WHERE n < 20000)
SELECT n, n % 500, n % 97 FROM s;
ANALYZE TABLE orders;
CREATE TABLE nopk (a INT, b INT) ENGINE=InnoDB;

SELECT t.NAME AS table_name, i.NAME AS index_name, i.N_FIELDS,
       (SELECT GROUP_CONCAT(f.NAME ORDER BY f.POS) FROM information_schema.INNODB_FIELDS f
         WHERE f.INDEX_ID = i.INDEX_ID) AS key_fields
FROM information_schema.INNODB_INDEXES i
JOIN information_schema.INNODB_TABLES t USING (TABLE_ID)
WHERE t.NAME IN ('efl_lab/orders', 'efl_lab/nopk')
ORDER BY 1, 2;
```

예상 출력:

<!-- lab: expect -->
```text
+----------------+---------+----------+----------+
| Table          | Op      | Msg_type | Msg_text |
+----------------+---------+----------+----------+
| efl_lab.orders | analyze | status   | OK       |
+----------------+---------+----------+----------+
+----------------+-----------------+----------+-------------+
| table_name     | index_name      | N_FIELDS | key_fields  |
+----------------+-----------------+----------+-------------+
| efl_lab/nopk   | GEN_CLUST_INDEX |        5 | NULL        |
| efl_lab/orders | ix_customer     |        2 | customer_id |
| efl_lab/orders | PRIMARY         |        5 | id          |
+----------------+-----------------+----------+-------------+
```

읽는 법:

- `ix_customer`의 키 필드는 `customer_id` 하나인데 `N_FIELDS`는 2입니다. 나머지 하나가 PK `id`입니다. 보조 인덱스 항목은 (보조 키, PK)입니다.
- `PRIMARY`의 필드는 5개입니다. `id`, 숨은 열 `DB_TRX_ID`·`DB_ROLL_PTR`, 그리고 `customer_id`·`total`입니다. 클러스터형 인덱스 리프에 행 전체가 있다는 뜻입니다.
- PK가 없는 `nopk`에는 `GEN_CLUST_INDEX`가 생겼고 필드가 5개(`DB_ROW_ID`, 숨은 열 2개, `a`, `b`)입니다. 이 숨은 행 ID는 인스턴스 전체가 함께 쓰는 카운터라 동시 삽입이 많으면 경합 지점이 됩니다. PK는 항상 직접 정합니다.

### LAB 1-2. 순차 PK vs 무작위 PK

행 폭이 같은 두 테이블에 2만 행씩 넣습니다. 하나는 1, 2, 3… 순서, 다른 하나는 `MD5(n)`(UUID처럼 무작위 순서인 16바이트 키)입니다.

```sql
SET SESSION cte_max_recursion_depth = 20000;
CREATE TABLE seq_pk (id BIGINT PRIMARY KEY, pad CHAR(200) NOT NULL) ENGINE=InnoDB;
CREATE TABLE rnd_pk (id BINARY(16) PRIMARY KEY, pad CHAR(200) NOT NULL) ENGINE=InnoDB;
INSERT INTO seq_pk
WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM s WHERE n < 20000) SELECT n, 'x' FROM s;
INSERT INTO rnd_pk
WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM s WHERE n < 20000) SELECT UNHEX(MD5(n)), 'x' FROM s;
ANALYZE TABLE seq_pk, rnd_pk;
SELECT table_name, stat_name, stat_value
FROM mysql.innodb_index_stats
WHERE database_name = 'efl_lab' AND table_name IN ('seq_pk', 'rnd_pk') AND index_name = 'PRIMARY'
  AND stat_name IN ('n_leaf_pages', 'size')
ORDER BY table_name DESC, stat_name;
```

예상 출력:

<!-- lab: expect -->
```text
+----------------+---------+----------+----------+
| Table          | Op      | Msg_type | Msg_text |
+----------------+---------+----------+----------+
| efl_lab.seq_pk | analyze | status   | OK       |
| efl_lab.rnd_pk | analyze | status   | OK       |
+----------------+---------+----------+----------+
+------------+--------------+------------+
| table_name | stat_name    | stat_value |
+------------+--------------+------------+
| seq_pk     | n_leaf_pages |        304 |
| seq_pk     | size         |        353 |
| rnd_pk     | n_leaf_pages |        448 |
| rnd_pk     | size         |        545 |
+------------+--------------+------------+
```

```bash
mysh 'ls -l /var/lib/mysql/efl_lab/ | awk "/_pk.ibd/ {print \$5, \$9}"'
```

예상 출력:

<!-- lab: expect -->
```text
16777216 rnd_pk.ibd
13631488 seq_pk.ibd
```

같은 2만 행인데 무작위 PK는 리프 페이지가 448장으로 순차 PK(304장)보다 약 47% 많고 파일도 더 큽니다. 페이지 분할로 반쯤 빈 페이지가 생겼기 때문입니다. 리프가 많으면 같은 데이터를 버퍼 풀에 올리는 데 메모리가 더 들고, 범위 읽기가 더 많은 페이지를 지납니다. 무작위 키가 꼭 필요하면 시간 순서가 앞에 오는 UUIDv7 같은 키를 쓰거나 PK는 순차로 두고 무작위 값은 별도 UNIQUE 열로 둡니다.

### LAB 1-3. B+트리 높이 세기

방금 넣은 `seq_pk`의 페이지는 모두 버퍼 풀에 있습니다. 인덱스 페이지 수와 레코드 수를 셉니다.

```sql
SELECT INDEX_NAME, COUNT(*) AS pages, SUM(NUMBER_RECORDS) AS records, MAX(NUMBER_RECORDS) AS max_records
FROM information_schema.INNODB_BUFFER_PAGE
WHERE TABLE_NAME = '`efl_lab`.`seq_pk`' AND PAGE_TYPE = 'INDEX'
GROUP BY INDEX_NAME;
```

예상 출력:

<!-- lab: expect -->
```text
+------------+-------+---------+-------------+
| INDEX_NAME | pages | records | max_records |
+------------+-------+---------+-------------+
| PRIMARY    |   305 |   20304 |         304 |
+------------+-------+---------+-------------+
```

페이지 305장 = 리프 304장 + 루트 1장입니다. 레코드 20,304개 = 리프의 행 20,000개 + 루트의 자식 포인터 304개입니다. 즉 이 트리는 **높이 2**이고, PK로 행 하나를 찾을 때 페이지 2장만 읽습니다. 루트 한 장이 자식 포인터를 수백~천여 개 담을 수 있으므로, 높이 3이면 수천만 행까지 페이지 3장 읽기로 찾습니다.

### LAB 1-4. 커버링 인덱스와 PK 재탐색

```bash
myr -e "EXPLAIN FORMAT=TREE SELECT id FROM orders WHERE customer_id = 7"
myr -e "EXPLAIN FORMAT=TREE SELECT id, total FROM orders WHERE customer_id = 7"
```

예상 출력:

<!-- lab: expect -->
```text
-> Covering index lookup on orders using ix_customer (customer_id=7)  (cost=4.26 rows=40)

-> Index lookup on orders using ix_customer (customer_id=7)  (cost=14 rows=40)
```

첫 쿼리는 `id`가 보조 인덱스 항목에 이미 들어 있어 **Covering index lookup**입니다. 두 번째는 `total`이 없어 찾은 `id`마다 PRIMARY를 한 번 더 탐색하므로 추정 비용이 더 큽니다. 실제로 읽은 인덱스 항목 수도 셉니다.

```sql
FLUSH STATUS;
SELECT COUNT(*), SUM(total) FROM orders WHERE customer_id = 7;
SHOW SESSION STATUS WHERE Variable_name IN ('Handler_read_key', 'Handler_read_next', 'Handler_read_rnd_next');
```

예상 출력:

<!-- lab: expect -->
```text
+----------+------------+
| COUNT(*) | SUM(total) |
+----------+------------+
|       40 |    1795.00 |
+----------+------------+
+-----------------------+-------+
| Variable_name         | Value |
+-----------------------+-------+
| Handler_read_key      | 1     |
| Handler_read_next     | 40    |
| Handler_read_rnd_next | 0     |
+-----------------------+-------+
```

`Handler_read_key` 1은 "인덱스에서 첫 위치 찾기" 1번, `Handler_read_next` 40은 "같은 인덱스에서 다음 항목" 40번입니다. `Handler_read_rnd_next`가 0이므로 테이블 전체를 훑지 않았습니다.

### LAB 1-5. 긴 값은 행 밖으로

```sql
CREATE TABLE doc (id INT PRIMARY KEY, body MEDIUMTEXT) ENGINE=InnoDB;
INSERT INTO doc VALUES (1, REPEAT('a', 100)), (2, REPEAT('b', 40000));
SELECT ROW_FORMAT FROM information_schema.INNODB_TABLES WHERE NAME = 'efl_lab/doc';
SELECT b.PAGE_TYPE, COUNT(*) AS pages
FROM information_schema.INNODB_BUFFER_PAGE b
JOIN information_schema.INNODB_TABLESPACES t ON b.SPACE = t.SPACE
WHERE t.NAME = 'efl_lab/doc'
GROUP BY b.PAGE_TYPE ORDER BY b.PAGE_TYPE;
```

예상 출력:

<!-- lab: expect -->
```text
+------------+
| ROW_FORMAT |
+------------+
| Dynamic    |
+------------+
+-------------------+-------+
| PAGE_TYPE         | pages |
+-------------------+-------+
| FILE_SPACE_HEADER |     1 |
| IBUF_BITMAP       |     1 |
| INDEX             |     1 |
| INODE             |     1 |
| LOB_DATA          |     2 |
| LOB_FIRST         |     1 |
| SDI_INDEX         |     1 |
+-------------------+-------+
```

100바이트 값은 행 안에 들어갔지만 40,000바이트 값은 `LOB_FIRST` 1장 + `LOB_DATA` 2장으로 따로 저장됐습니다. `DYNAMIC` 행 형식은 페이지 하나에 행이 최소 2개는 들어가도록, 긴 값은 행에 20바이트 포인터만 남기고 LOB 페이지로 보냅니다. 나머지 페이지(`FILE_SPACE_HEADER`, `IBUF_BITMAP`, `INODE`, `SDI_INDEX`)는 그림 1-1의 관리 페이지입니다. `SELECT *`로 긴 열까지 읽으면 이 페이지들도 읽게 되므로 필요한 열만 고릅니다.

### LAB 1-6. `.ibd` 파일의 페이지 지도

여기서부터는 실제 파일을 바이트로 엽니다. 서버가 쓰는 중인 파일을 직접 읽지 않도록 `FLUSH TABLES ... FOR EXPORT`로 고친 페이지를 디스크에 내려 쓰게 한 뒤, 사본을 [innodb_files.py](../labs/innodb_files.py)(`ibf`)로 해석합니다. 행 하나를 지우기 전에 다른 세션에서 읽기 뷰를 열어 두면, purge가 그 레코드를 치우지 못해 **삭제 표시**만 된 채로 파일에 남습니다.

```bash
myl <<'SQL'
CREATE TABLE fmt (id INT PRIMARY KEY, code CHAR(4) NOT NULL, note VARCHAR(20) NULL);
INSERT INTO fmt VALUES (1, 'AAAA', 'first'), (2, 'BBBB', NULL), (3, 'CCCC', 'third');
SQL
my efl_lab -e "START TRANSACTION WITH CONSISTENT SNAPSHOT; SELECT SLEEP(6)" > /dev/null &
sleep 1
myl -e "DELETE FROM fmt WHERE id = 2; FLUSH TABLES fmt FOR EXPORT; UNLOCK TABLES;"
mycp /var/lib/mysql/efl_lab/fmt.ibd "${LAB_TMP:-/tmp}/fmt.ibd"
wait
ibf space "${LAB_TMP:-/tmp}/fmt.ibd"
myr -e "SELECT CONCAT('데이터 사전: space_id=', t.SPACE, ' index_id=', i.INDEX_ID, ' 루트 page ', i.PAGE_NO) FROM information_schema.INNODB_INDEXES i JOIN information_schema.INNODB_TABLES t USING (TABLE_ID) WHERE t.NAME = 'efl_lab/fmt'"
```

예상 출력:

<!-- lab: expect -->
```text
파일 fmt.ibd: 114688 바이트 = 페이지 7장 (16KiB)
FSP 머리(페이지 0, 38~): space_id=44 (테이블스페이스) size=7페이지 flags=0x4021
  flags 해석: COMPACT 이후 형식, 긴 값 행 밖 저장(DYNAMIC), 페이지 16KiB, SDI 있음
  page 0: FSP_HDR
  page 1: IBUF_BITMAP
  page 2: INODE
  page 3: SDI level=0 n_recs=2
  page 4: INDEX index_id=217 level=0 n_recs=3 prev=- next=-
유형별 페이지 수: FSP_HDR 1, IBUF_BITMAP 1, INODE 1, SDI 1, INDEX 1, (빈 페이지) 2
데이터 사전: space_id=44 index_id=217 루트 page 4
```

파일은 페이지 7장(114,688바이트)이고, 그림 1-1의 관리 페이지 네 장(0~3) 뒤 page 4가 PRIMARY 인덱스입니다. 행이 3개뿐이라 루트가 곧 리프(level 0)이고 이웃 페이지가 없습니다(prev·next `-`). 파일에서 읽은 `space_id`·`index_id`·루트 페이지가 데이터 사전 값과 같습니다. 나머지 두 장은 미리 잡아 둔 빈 페이지입니다.

### LAB 1-7. 페이지 안의 레코드 사슬

```bash
ibf page "${LAB_TMP:-/tmp}/fmt.ibd" 4
```

예상 출력:

<!-- lab: expect -->
```text
[FIL 머리 0~37] page_no=4 type=INDEX(17855) space_id=44 prev=- next=- lsn=114449090
[FIL 꼬리 16376~16383] 끝 4바이트가 머리 lsn의 하위 4바이트와 같음: 예
[INDEX 머리 38~93] index_id=217 level=0 n_recs=3 n_heap=5 n_dir_slots=2 heap_top=216 garbage=0바이트 형식=COMPACT
[레코드 사슬] offset  heap_no  상태        info      n_owned  next(상대)
                 99        0  infimum     -               1     +29
                128        2  일반          -               0     +33
                161        3  일반          삭제표시            0     +29
                190        4  일반          -               0     -78
                112        1  supremum    -               4      +0
[페이지 디렉터리 끝에서부터] 슬롯 2개 → offset [99, 112]
```

읽는 법:

- 사슬은 infimum(99)에서 시작해 next 상대 offset을 더해 가며 128 → 161 → 190 → supremum(112)으로 갑니다. 마지막 레코드의 next가 음수(−78)인 것은 supremum이 heap 앞쪽(112)에 있기 때문입니다.
- id=2 레코드(161)는 DELETE 뒤에도 사슬에 남아 있고 `삭제표시`만 켜져 있습니다. 그래서 `n_recs`도 아직 3입니다. 읽기 뷰가 닫히고 purge가 돌면 사슬에서 빠지고 그 바이트는 `garbage`로 셉니다.
- heap_no는 0(infimum)·1(supremum) 다음부터 들어온 순서로 2·3·4입니다. 잠금 관리자는 이 번호로 레코드를 가리킵니다([03](03-locking-transactions.md)).
- 디렉터리 슬롯 2개 중 supremum 슬롯이 레코드 4개(사용자 3 + 자기)를 대표합니다(`n_owned=4`).

### LAB 1-8. 레코드 한 줄을 바이트로 읽기

```bash
ibf rows "${LAB_TMP:-/tmp}/fmt.ibd" 4 --cols "id:int,code:char,note:varchar?" --hex
```

예상 출력:

<!-- lab: expect -->
```text
offset 128: 앞쪽 머리 8바이트, -, id=1 DB_TRX_ID=2716 DB_ROLL_PTR=insert(rseg=2 undo_page=176 undo_offset=272) code='AAAA' note='first'
    가변길이 05 04 | NULL비트 00 | 머리5 00 00 10 00 21 | id 80 00 00 01 | DB_TRX_ID 6바이트 | DB_ROLL_PTR 7바이트 | code 41 41 41 41 | note 66 69 72 73 74
offset 161: 앞쪽 머리 7바이트, 삭제표시, id=2 DB_TRX_ID=2719 DB_ROLL_PTR=update(rseg=2 undo_page=310 undo_offset=877) code='BBBB' note=NULL
    가변길이 04 | NULL비트 01 | 머리5 20 00 18 00 1d | id 80 00 00 02 | DB_TRX_ID 6바이트 | DB_ROLL_PTR 7바이트 | code 42 42 42 42
offset 190: 앞쪽 머리 8바이트, -, id=3 DB_TRX_ID=2716 DB_ROLL_PTR=insert(rseg=2 undo_page=176 undo_offset=298) code='CCCC' note='third'
    가변길이 05 04 | NULL비트 00 | 머리5 00 00 20 ff b2 | id 80 00 00 03 | DB_TRX_ID 6바이트 | DB_ROLL_PTR 7바이트 | code 43 43 43 43 | note 74 68 69 72 64
```

id=1 레코드를 2-2절 표와 맞춰 봅니다.

| 바이트 | 칸 | 해석 |
| --- | --- | --- |
| `05 04` | 가변 길이 목록(거꾸로) | origin에 가까운 쪽이 첫 가변 열: `code` 4바이트, 그 앞이 `note` 5바이트 |
| `00` | NULL 비트맵 | NULL 허용 열(`note`) 비트 0 = 값 있음. id=2는 `01` = NULL이라 값 칸도 없음 |
| `00 00 10 00 21` | 머리 5바이트 | info 0(삭제 아님) · heap_no `0x0010 >> 3` = 2 · 상태 0 · next `0x0021` = +33 → 161 |
| `80 00 00 01` | `id` | 부호 비트를 뒤집은 1. 그래서 음수 −1은 `7F FF FF FF`로 양수보다 앞에 정렬됨 |
| (6 · 7바이트) | `DB_TRX_ID` · `DB_ROLL_PTR` | 1·3은 같은 INSERT 트랜잭션, 2는 DELETE 트랜잭션. 롤 포인터 최상위 비트가 insert/update undo를 가름 |
| `41 41 41 41` · `66 69 72 73 74` | `code` · `note` | 'AAAA' · 'first' |

`CHAR(4)`인데 가변 길이 목록에 길이가 있는 것은 `utf8mb4`가 글자당 1~4바이트라서입니다. InnoDB는 가변 폭 문자셋의 `CHAR(n)`을 n바이트 이상 4n바이트 이하의 가변 길이로 저장합니다.

### LAB 1-9. 파일 안의 테이블 정의(SDI)

```bash
ibf sdi "${LAB_TMP:-/tmp}/fmt.ibd"
```

예상 출력:

<!-- lab: expect -->
```text
SDI 레코드(page 3): 종류=테이블(type 1) sdi_id=409 zlib_bytes=1010 → json_bytes=5557
  테이블 fmt 엔진 InnoDB row_format=2(2=DYNAMIC) mysqld_version_id=80411
  열 1: id           int            보임
  열 2: code         char(4)        보임
  열 3: note         varchar(20)    보임
  열 4: DB_TRX_ID                   숨김(SE)
  열 5: DB_ROLL_PTR                 숨김(SE)
  인덱스 PRIMARY: id, DB_TRX_ID(숨김), DB_ROLL_PTR(숨김), code(숨김), note(숨김)
SDI 레코드(page 3): 종류=테이블스페이스(type 2) sdi_id=49 zlib_bytes=253 → json_bytes=408
  Tablespace efl_lab/fmt
```

page 3에 레코드가 둘 있습니다. 하나는 테이블 정의, 하나는 테이블스페이스 정의입니다. 테이블 정의 JSON에는 `CREATE TABLE`에 쓰지 않은 `DB_TRX_ID`·`DB_ROLL_PTR`가 숨은 열(SE = 스토리지 엔진이 붙인 열)로 들어 있고, PRIMARY 인덱스의 요소 순서(id → 숨은 열 2개 → 나머지 열)가 LAB 1-8에서 읽은 바이트 순서와 같습니다.

### 정리

```bash
myl <<< "DROP TABLE orders, nopk, seq_pk, rnd_pk, doc, fmt;"
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 행 하나의 최대 크기 65,535바이트(긴 값 제외) | 서버 계층의 행 버퍼 한도 | 긴 문자열은 `TEXT`로. `VARCHAR`는 글자 수가 아니라 바이트로 계산(`utf8mb4`는 글자당 최대 4바이트) |
| 인덱스 키 하나 최대 3,072바이트(`DYNAMIC`) | 페이지 크기 16KB 기준 한도 | `utf8mb4` `VARCHAR(768)`까지. 더 길면 접두사 인덱스 `KEY (col(100))` |
| PK 폭이 모든 보조 인덱스에 복사됨 | 보조 인덱스 항목 = (키, PK) | PK는 좁게(`BIGINT` 8바이트). 36자 UUID 문자열 PK는 보조 인덱스마다 36바이트 이상 추가 |
| 무작위 순서 삽입은 페이지 분할 | 찬 페이지 가운데 끼워 넣기 | 순차 PK, UUIDv7, `UUID_TO_BIN(uuid, 1)`(시간 부분을 앞으로) |
| PK 없는 테이블은 숨은 `DB_ROW_ID` | 인스턴스 공유 카운터, 복제에서 행 식별이 어려움 | 항상 PK 정의. `sql_require_primary_key=ON`으로 강제 가능 |
| DELETE해도 `.ibd`는 줄지 않음 | 빈 페이지는 같은 테이블이 재사용 | 줄이려면 `OPTIMIZE TABLE`(= 테이블 재작성, [05](05-maintenance-recovery.md)) |
| `INNODB_BUFFER_PAGE` 조회는 무거움 | 버퍼 풀 전체를 훑으며 잠금 | 학습·작은 서버에서만. 운영에서는 `innodb_index_stats` |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 보조 인덱스를 쓰는데 느림 | 결과 행마다 PK 재탐색(비커버링) | `EXPLAIN FORMAT=TREE`에서 `Covering` 유무, `Handler_read_next` |
| 테이블 파일이 행 수에 비해 큼 | 무작위 PK 페이지 분할, 삭제 후 빈 공간 | `innodb_index_stats`의 `n_leaf_pages`·`size`, `information_schema.TABLES`의 `DATA_FREE` |
| `ERROR 1071 Specified key was too long` | 인덱스 키가 3,072바이트 초과 | 열 길이 × 4(utf8mb4) 계산, 접두사 인덱스 |
| `ERROR 1118 Row size too large` | 행 고정 부분이 한도 초과 | 긴 `VARCHAR`를 `TEXT`로 바꿈 |
| 복제본 적용이 PK 없는 테이블에서 매우 느림 | 행 기반 복제는 행을 찾을 키가 없으면 전체 탐색 | `SELECT ... FROM information_schema.TABLES`로 PK 없는 테이블 찾기, PK 추가 |

## 확인 문제

1. `SELECT id FROM orders WHERE customer_id = 7`이 PRIMARY를 읽지 않아도 되는 이유는?
2. PK를 `BIGINT`에서 `CHAR(36)` UUID로 바꾸면 보조 인덱스 크기는 어떻게 되나요?
3. LAB 1-3에서 레코드가 20,000개가 아니라 20,304개인 이유는?
4. 1억 행 테이블에서 PK로 행 하나를 찾을 때 대략 몇 페이지를 읽나요?
5. DELETE 직후 `.ibd`를 열었는데 지운 행의 바이트가 그대로 보였습니다. 왜 그렇고, 언제 사라지나요?

<details><summary>답 보기</summary>

1. 보조 인덱스 항목이 (customer_id, id)이므로 `id`가 이미 들어 있습니다. 필요한 열이 전부 인덱스에 있는 커버링 조회입니다.
2. 모든 보조 인덱스 항목에 PK가 복사되므로 항목마다 약 28바이트 이상 커집니다(8바이트 → 36바이트 이상). 페이지당 항목 수가 줄어 인덱스 페이지와 버퍼 풀 사용량이 늘어납니다.
3. 루트 페이지(비리프)에 리프 304장을 가리키는 자식 포인터 레코드 304개가 있기 때문입니다.
4. 비리프 페이지 한 장이 자식 포인터를 1,000개 안팎 담는다고 보면 높이 3이면 약 10억 개까지 가리킬 수 있으므로, 루트·중간·리프 3장 정도입니다. 위쪽 페이지는 보통 버퍼 풀에 있어 실제 디스크 읽기는 더 적습니다.
5. DELETE는 레코드 머리의 삭제 표시 비트(info 0x20)만 켭니다. 그 버전을 볼 수 있는 읽기 뷰가 모두 닫힌 뒤 purge가 사슬에서 빼고, 빈 바이트는 `PAGE_GARBAGE`로 잡혀 같은 페이지의 새 레코드가 재사용합니다. 파일 크기는 줄지 않습니다.

</details>

---

[← 00 개요](00-overview-first-query.md) · [학습 순서](../learning-path.md) · [다음: 02 버퍼 풀·redo·MVCC →](02-buffer-redo-mvcc.md)
