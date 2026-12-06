# 01. 저장 구조 딥다이브 — 테이블스페이스·페이지·클러스터형 인덱스

[← 00 개요](00-overview-first-query.md) · [학습 순서](../learning-path.md) · [다음: 02 버퍼 풀·redo·MVCC →](02-buffer-redo-mvcc.md)

[용어 사전](../glossary.md) · [공식 문서: 클러스터형·보조 인덱스](https://dev.mysql.com/doc/refman/8.4/en/innodb-index-types.html) · [인덱스 물리 구조](https://dev.mysql.com/doc/refman/8.4/en/innodb-physical-structure.html) · [파일 공간 관리](https://dev.mysql.com/doc/refman/8.4/en/innodb-file-space.html) · [행 형식](https://dev.mysql.com/doc/refman/8.4/en/innodb-row-format.html)

**한 줄 요약:** InnoDB 테이블은 **PK 순서로 정렬된 B+트리 하나(클러스터형 인덱스)** 이고, 행 데이터는 그 리프 페이지에 들어 있습니다. 보조 인덱스의 항목은 "보조 키 + PK"라서, 보조 인덱스로 찾으면 PK로 한 번 더 내려가야 합니다. PK를 어떤 순서로 넣느냐가 페이지 수와 파일 크기를 바꿉니다.

이 강의를 마치면:

- 테이블스페이스 › 세그먼트 › 익스텐트 › 페이지 › 레코드 계층을 그림으로 설명합니다.
- `INNODB_INDEXES`의 필드 수로 "보조 인덱스에 PK가 들어 있다"를 직접 확인합니다.
- 순차 PK와 무작위 PK를 2만 행씩 넣고 리프 페이지 수 차이(304 vs 448)를 잽니다.
- 커버링 인덱스와 비커버링 인덱스의 실행 계획 차이를 읽습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 테이블스페이스 | 장부철 | 페이지를 담은 파일. `innodb_file_per_table=ON`(기본)이면 테이블마다 `.ibd` 하나 |
| 페이지 | 장부 한 장 | 16KB 고정 크기. 디스크·메모리 사이 이동 단위 |
| 익스텐트 | 장부 64장 묶음 | 연속 페이지 64개(1MB). 큰 테이블은 익스텐트 단위로 공간을 받음 |
| 세그먼트 | 장부철 안의 칸막이 | 인덱스 하나는 리프용·비리프용 세그먼트 두 개를 가짐 |
| B+트리 | 목차 → 소목차 → 본문 | 위쪽 페이지는 "어느 페이지로 가라"만 담고, 맨 아래 리프에 실제 레코드 |
| 클러스터형 인덱스 | 주민번호 순으로 꽂힌 서류철 | PK B+트리. 리프에 행 전체가 있음. 테이블 = 이 인덱스 |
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

| 구성 요소 | 담는 것 | 크기에 영향을 주는 것 |
| --- | --- | --- |
| 클러스터형 인덱스 리프 | 행 전체 + 숨은 열 2개(`DB_TRX_ID` 6바이트, `DB_ROLL_PTR` 7바이트) | 행 폭, 삽입 순서(페이지 분할) |
| 클러스터형 인덱스 비리프 | (PK 값, 자식 페이지 번호) | PK 폭 |
| 보조 인덱스 리프 | (보조 키, PK 값) | 보조 키 폭 **+ PK 폭**. PK가 넓으면 모든 보조 인덱스가 커짐 |
| LOB 페이지 | 행에 다 못 넣은 긴 값(`DYNAMIC` 형식은 행에 20바이트 포인터만 남김) | 긴 TEXT·BLOB·JSON 값 |

## 3. 동작 흐름

<a id="my02"></a>

**그림 1-3. 동작 흐름: 보조 인덱스로 행 하나 찾기**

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

## 5. LAB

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

-> Index lookup on orders using ix_customer (customer_id=7)  (cost=4.75 rows=40)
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

### 정리

```bash
myl <<< "DROP TABLE orders, nopk, seq_pk, rnd_pk, doc;"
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

<details><summary>답 보기</summary>

1. 보조 인덱스 항목이 (customer_id, id)이므로 `id`가 이미 들어 있습니다. 필요한 열이 전부 인덱스에 있는 커버링 조회입니다.
2. 모든 보조 인덱스 항목에 PK가 복사되므로 항목마다 약 28바이트 이상 커집니다(8바이트 → 36바이트 이상). 페이지당 항목 수가 줄어 인덱스 페이지와 버퍼 풀 사용량이 늘어납니다.
3. 루트 페이지(비리프)에 리프 304장을 가리키는 자식 포인터 레코드 304개가 있기 때문입니다.
4. 비리프 페이지 한 장이 자식 포인터를 1,000개 안팎 담는다고 보면 높이 3이면 약 10억 개까지 가리킬 수 있으므로, 루트·중간·리프 3장 정도입니다. 위쪽 페이지는 보통 버퍼 풀에 있어 실제 디스크 읽기는 더 적습니다.

</details>

---

[← 00 개요](00-overview-first-query.md) · [학습 순서](../learning-path.md) · [다음: 02 버퍼 풀·redo·MVCC →](02-buffer-redo-mvcc.md)
