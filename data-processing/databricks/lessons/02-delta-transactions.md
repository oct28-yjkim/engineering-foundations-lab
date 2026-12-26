# 02. Delta 트랜잭션 딥다이브 — 파일이 있어도 커밋되지 않으면 테이블이 아니다

[← 01 런타임과 실행 계층](01-lakehouse-runtime.md) · [학습 순서](../learning-path.md) · [다음: 03 Unity Catalog →](03-unity-catalog.md)

[용어 사전](../glossary.md) · [Delta 프로토콜(고정 커밋)](https://github.com/delta-io/delta/blob/6d055c5c8a2e16bbf4458268a1bc271c7afcc4d2/PROTOCOL.md) · [공식 문서: 격리 수준과 쓰기 충돌](https://docs.databricks.com/aws/en/optimizations/isolation)

<a id="d03"></a><a id="d04"></a>

Delta 테이블에서 행을 지웠는데 예전 파일은 폴더에 그대로 남아 있습니다. 어떤 파일을 읽을지는 **`_delta_log`**에 기록된 추가·제외 내역이 결정합니다. 두 작업이 같은 버전에 동시에 쓰려고 할 때 어느 변경이 반영되는지도 살펴봅니다.

이 강의를 마치면:

- UPDATE·DELETE가 파일을 고치지 않고 `remove` + `add`로 바꾸는 과정을 커밋 기록에서 봅니다.
- 커밋되지 않은 파일이 결과에 나오지 않는 것을 직접 확인합니다.
- 동시에 두 쓰기를 실행해 `ConcurrentAppendException`을 재현하고 이유를 설명합니다.
- MERGE로 중복·옛 버전·삭제 표시를 다루는 계약을 실행하고, 변경 데이터 피드로 바뀐 행을 읽습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 트랜잭션 로그(`_delta_log`) | 장부 | 테이블의 변경 이력. 버전마다 JSON 파일 하나에 파일 추가·제외 같은 동작을 한 줄씩 기록합니다. |
| 동작(action) | 장부 한 줄 | `add`(파일 추가), `remove`(파일 제외), `metaData`(스키마), `protocol`, `commitInfo` |
| 스냅샷(snapshot) | 특정 쪽까지 읽은 장부 | 특정 버전까지의 변경을 반영한 파일 목록과 열 정의 |
| 체크포인트(checkpoint) | 장부 중간 요약본 | 기본 10커밋마다 쓰는 Parquet 요약. 처음부터 다시 읽지 않게 해 줌 |
| 낙관적 동시성 제어(OCC) | 먼저 쓰고 나중에 확인 | 잠금 없이 계산한 뒤, 커밋 직전에 그사이 다른 커밋과 겹치는지 검사 |
| 쓰기 충돌 | 같은 쪽에 두 사람이 적으려 함 | 내가 읽은 범위에 다른 트랜잭션이 파일을 추가·제외함 → 예외 |
| 시간 여행(time travel) | 지난 쪽 펴 보기 | `VERSION AS OF 3`. 그 버전의 파일이 아직 지워지지 않았을 때만 가능 |
| MERGE | 대조 후 고치기 | 원본과 대상을 키로 맞춰 UPDATE·INSERT·DELETE를 한 커밋에 |
| 삭제 표시(tombstone) | 줄 긋기 | 행을 지우지 않고 `is_deleted=true`로 남겨 늦게 온 옛 이벤트가 되살리지 못하게 함 |
| 변경 데이터 피드(CDF) | 변경 내역 사본 | 행 단위 insert·update 전후·delete를 버전과 함께 읽는 기능 |
| 스키마 강제·진화 | 양식 검사·양식 개정 | 다른 열이 오면 거절(기본), 허락하면 열을 추가(autoMerge) |

## 2. 구조

| 구성 | 하는 일 |
| --- | --- |
| 데이터 파일 | 행이 담긴 Parquet. 한번 쓰면 고치지 않음(불변) |
| 커밋 파일 `NNNNNNNNNNNNNNNNNNNN.json` | 그 버전에 일어난 동작 목록. 번호가 곧 버전 |
| 체크포인트 `….checkpoint.parquet` + `_last_checkpoint` | 버전 N까지의 상태 요약. 읽기 시작점 |
| `.crc` | 버전별 파일 수·크기 요약(검증용) |
| `_change_data/` | CDF를 켠 테이블에서 UPDATE·DELETE가 남긴 변경 행 파일 |
| 쓰기 주체(Spark 드라이버) | 스냅샷 읽기 → 파일 쓰기 → 충돌 검사 → 커밋 파일 생성 |

**그림 2-1. 물리 구조: 테이블 폴더 안**

```mermaid
flowchart TB
    W["쓰기 주체<br/>Spark 드라이버"]
    subgraph DIR["테이블 폴더 tx.acct/ (객체 스토리지)"]
        P1[("part-00000-….parquet<br/>v1에 add")]
        P2[("part-00000-….parquet<br/>v2에 add, v1 파일 대체")]
        ORPHAN[("part-…parquet<br/>커밋 안 된 파일")]
        subgraph LOG["_delta_log/"]
            C0[("…000.json v0")]
            C1[("…001.json v1")]
            C2[("…002.json v2")]
            CK[("…010.checkpoint.parquet")]
        end
    end
    W -->|"1. 데이터 파일 먼저"| P2
    W -->|"2. 다음 번호 파일을 없을 때만 생성"| C2
    C1 -->|"add"| P1
    C2 -->|"remove v1 파일 + add"| P2
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class W proc
    class P1,P2,ORPHAN,C0,C1,C2,CK store
```

"없을 때만 생성(put-if-absent)"이 원자성의 핵심입니다. 로컬 파일 시스템·ADLS·GCS는 이 기능을 직접 주고, S3는 조건부 쓰기 또는 Databricks의 커밋 서비스가 대신 보장합니다.

**그림 2-2. 논리 구조: 버전과 스냅샷**

```mermaid
flowchart LR
    V0["v0 CREATE<br/>metaData · protocol"] -->|"다음 커밋"| V1["v1 WRITE<br/>add f1 f2"]
    V1 -->|"다음 커밋"| V2["v2 UPDATE<br/>remove f1 · add f3"]
    V2 -->|"다음 커밋"| V3["v3 DELETE<br/>remove f2 · add f4"]
    V2 -->|"스냅샷 v2 = f2 f3"| S2["SELECT … VERSION AS OF 2"]
    V3 -->|"스냅샷 v3 = f3 f4"| S3["SELECT (최신)"]
```

## 3. 동작 흐름

### 3-1. 쓰기 하나가 커밋되기까지

**그림 2-3. 동작 흐름: UPDATE 한 번**

```mermaid
sequenceDiagram
    autonumber
    participant D as 드라이버 (쓰기 주체)
    participant L as _delta_log
    participant F as 데이터 파일
    D->>L: 최신 스냅샷 읽기 (예: v1)
    D->>F: 조건에 맞는 행이 든 파일 찾기 (읽은 범위 기록)
    D->>F: 바뀐 내용으로 새 파일 쓰기 (아직 아무도 못 봄)
    D->>L: 00…002.json을 없을 때만 생성 (remove 옛 파일 + add 새 파일)
    alt 성공
        L-->>D: v2 커밋 완료, 이제 모두에게 보임
    else 이미 v2가 있음 (다른 쓰기가 먼저 커밋)
        D->>L: 그사이 커밋 v2 내용 읽기
        D->>D: 내가 읽은 범위와 겹치나? 충돌 검사
        D->>L: 안 겹치면 00…003.json으로 재시도, 겹치면 예외
    end
```

- 3단계에서 죽으면 새 파일은 폴더에 남지만 커밋에 없으므로 **아무 결과에도 나오지 않습니다**(LAB 2-2). 나중에 `VACUUM`이 보존 기간(기본 7일)이 지난 이런 파일을 지웁니다.
- 7단계의 "겹침"은 OSS Delta에서 **파일 단위**입니다. 서로 다른 행을 고쳐도 같은 파일을 읽었으면 충돌합니다(LAB 2-4). Databricks는 삭제 벡터 + 행 추적이 켜진 테이블에서 **행 단위 동시성**으로 이 충돌을 줄입니다.

### 3-2. 격리 수준

| 격리 수준 | 뜻 | 기본 |
| --- | --- | --- |
| `WriteSerializable` | 쓰기끼리만 직렬 순서 보장. 읽기는 스냅샷 | Databricks 기본 |
| `Serializable` | 읽기 포함 완전한 직렬 순서. 충돌이 더 잦음 | OSS 기록에 표시되는 값 |

## 4. 기능 한눈에

| 하고 싶은 것 | 명령 |
| --- | --- |
| 커밋 기록 | `DESCRIBE HISTORY t` |
| 지난 버전 읽기 | `SELECT * FROM t VERSION AS OF 3`, `TIMESTAMP AS OF '2026-12-06'` |
| 지난 버전으로 되돌리기 | `RESTORE TABLE t TO VERSION AS OF 3` (새 커밋을 만듦) |
| 키 기준 병합 | `MERGE INTO t USING s ON … WHEN MATCHED … WHEN NOT MATCHED …` |
| 변경 행 읽기 | `ALTER TABLE t SET TBLPROPERTIES (delta.enableChangeDataFeed = true)` 후 `table_changes('t', 시작버전)` |
| 열 추가 허용 | `SET spark.databricks.delta.schema.autoMerge.enabled = true` + `INSERT … BY NAME` |
| 안 쓰는 파일 정리 | `VACUUM t` (기본 7일 보존), `VACUUM t DRY RUN` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　커밋 파일의 유무 → 현재 버전이 참조하는 데이터 파일

1. **Skydive에 요청** “이 실습에서 ‘커밋 파일의 유무’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 2-1. UPDATE·DELETE는 파일을 바꿔 끼운다’입니다.
3. **결과 확인** **현재 버전이 참조하는 데이터 파일**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** 쓰기 중 데이터 파일은 다 썼는데 커밋 파일을 쓰기 전에 드라이버가 죽었습니다. 다른 사용자의 SELECT 결과는 어떻게 되고, 남은 파일은 누가 언제 지우나요?

실행기 계획 · 출력 대조 11 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-table.md#lab-0-1-세-층-띄우기)처럼 `source data-processing/databricks/labs/env.sh`와 `lab_up`을 실행한 터미널에서 진행합니다.

### LAB 2-1. UPDATE·DELETE는 파일을 바꿔 끼운다

```sql
DROP SCHEMA IF EXISTS tx CASCADE;
CREATE SCHEMA tx;
CREATE TABLE tx.acct (id INT, owner STRING, bal BIGINT) USING DELTA;
INSERT INTO tx.acct VALUES (1, 'kim', 100), (2, 'lee', 200), (3, 'park', 300);
UPDATE tx.acct SET bal = bal + 50 WHERE id = 1;
DELETE FROM tx.acct WHERE id = 3;
SELECT * FROM tx.acct ORDER BY id;
```

예상 출력:

<!-- lab: expect -->
```text
num_affected_rows
1
num_affected_rows
1
id | owner | bal
1 | kim | 150
2 | lee | 200
```

```bash
T=$(dbx_tbl tx.acct)
dlog "$T"
```

예상 출력:

<!-- lab: expect -->
```text
v0: op=CREATE TABLE ; metaData cols=id,owner,bal ; protocol r1/w2
v1: op=WRITE ; add part-00000 rows=1 ; add part-00001 rows=2
v2: op=UPDATE ; add part-00000 rows=1 ; remove part-00000
v3: op=DELETE ; remove part-00001 ; add part-00000 rows=1
```

v2(UPDATE)는 id 1이 들어 있던 파일을 `remove`하고 고친 행이 든 새 파일을 `add`했습니다. v3(DELETE)도 같습니다. 원래 파일은 지워지지 않고 폴더에 남아 있어서 시간 여행이 가능합니다.

```bash
echo "폴더의 parquet 파일: $(ls "$T"/*.parquet | wc -l)개"
dsql --cols numFiles "DESCRIBE DETAIL tx.acct"
```

예상 출력:

<!-- lab: expect -->
```text
폴더의 parquet 파일: 4개
numFiles
2
```

### LAB 2-2. 커밋되지 않은 파일은 보이지 않는다

쓰기 도중 커밋 직전에 죽은 상황을 흉내 냅니다. 살아 있는 파일 하나를 새 이름으로 복사해 폴더에 넣기만 하고 커밋은 하지 않습니다.

```bash
cp "$(ls "$T"/*.parquet | head -1)" "$T/part-99999-00000000-0000-0000-0000-000000000000-c000.snappy.parquet"
echo "폴더의 parquet 파일: $(ls "$T"/*.parquet | wc -l)개"
dsql "SELECT count(*) AS n FROM tx.acct"
dsql "SELECT count(*) AS n FROM parquet.\`$T\`"
```

예상 출력:

<!-- lab: expect -->
```text
폴더의 parquet 파일: 5개
n
2
n
6
```

Delta로 읽으면 2행 그대로입니다. 같은 폴더를 **Parquet으로 읽으면** 커밋 기록을 무시하고 폴더의 파일을 전부 읽어서 옛 버전 행과 복사한 파일 행까지 섞입니다. Delta 테이블 폴더를 다른 도구가 "Parquet 폴더"로 읽으면 안 되는 이유입니다.

### LAB 2-3. 시간 여행

```sql
SELECT * FROM tx.acct VERSION AS OF 1 ORDER BY id;
```

예상 출력:

<!-- lab: expect -->
```text
id | owner | bal
1 | kim | 100
2 | lee | 200
3 | park | 300
```

### LAB 2-4. 두 쓰기가 부딪히면

쓰기 A는 원본 쿼리 안에서 4초를 기다리게 해서 일부러 느리게 만들고(`reflect('java.lang.Thread','sleep',…)`), 그 사이에 쓰기 B를 커밋합니다. A와 B는 **서로 다른 행**(id 1, id 2)을 고칩니다.

```bash
dsql "MERGE INTO tx.acct t
      USING (SELECT 1 AS id, 10L AS d FROM range(1) WHERE reflect('java.lang.Thread', 'sleep', 4000L) = 'null') s
      ON t.id = s.id WHEN MATCHED THEN UPDATE SET bal = t.bal + s.d" > /tmp/efl-dbx-writer-a.out 2>&1 &
sleep 2
dsql "UPDATE tx.acct SET bal = bal + 1 WHERE id = 2" > /dev/null && echo "B: 커밋 성공"
wait
echo "A: $(cat /tmp/efl-dbx-writer-a.out | cut -c1-150)"
dsql --cols version,operation,readVersion "DESCRIBE HISTORY tx.acct LIMIT 2"
```

예상 출력:

<!-- lab: expect -->
```text
B: 커밋 성공
A: ERROR [DELTA_CONCURRENT_APPEND.WITHOUT_HINT] Transaction conflict detected. a concurrent UPDATE added data to table spark_catalog.tx.acct committed at
version | operation | readVersion
4 | UPDATE | 3
3 | DELETE | 2
```

- B는 v3를 읽고 v4로 커밋했습니다.
- A도 v3를 읽었지만 커밋하려는 순간 v4가 이미 있었습니다. v4가 A가 읽은 범위(테이블 전체를 스캔한 MERGE)에 파일을 추가했으므로 OSS Delta는 `ConcurrentAppendException`으로 A를 실패시킵니다.
- 행은 겹치지 않았는데도 실패한 것이 핵심입니다. 충돌 판정 단위가 파일이고 A가 모든 파일을 읽었기 때문입니다.

A를 다시 실행하면(최신 스냅샷 v4에서 다시 계산) 성공합니다. **재시도는 같은 계산 결과를 다시 내는 것이 아니라 새 스냅샷에서 다시 계산하는 것**이어야 합니다.

```bash
dsql "MERGE INTO tx.acct t USING (SELECT 1 AS id, 10L AS d) s ON t.id = s.id
      WHEN MATCHED THEN UPDATE SET bal = t.bal + s.d" > /dev/null
dsql "SELECT * FROM tx.acct ORDER BY id"
```

예상 출력:

<!-- lab: expect -->
```text
id | owner | bal
1 | kim | 160
2 | lee | 201
```

### LAB 2-5. MERGE 계약: 중복·옛 버전·삭제 표시

[delta-contract.sql](../labs/delta-contract.sql)은 이벤트 6개(중복 1개, 삭제 1개)를 받아 엔터티별 최신 상태를 만들고, 늦게 온 옛 버전이 삭제를 되살리지 못하는지 검사합니다. `assert_true`는 통과하면 NULL입니다.

```bash
dsql --param lab_table=spark_catalog.tx.efl_dbx_orders_run01 < data-processing/databricks/labs/delta-contract.sql
```

예상 출력:

<!-- lab: expect -->
```text
check_name
NULL
check_conflict
NULL
check_equal_version
NULL
num_affected_rows | num_updated_rows | num_deleted_rows | num_inserted_rows
3 | 0 | 0 | 3
num_affected_rows | num_updated_rows | num_deleted_rows | num_inserted_rows
0 | 0 | 0 | 0
check_rows
NULL
check_active
NULL
entity_id | entity_version | amount | is_deleted | last_event_id
A | 2 | 125 | false | a2
B | 2 | NULL | true | b2
C | 1 | 50 | false | c1
```

- 첫 MERGE는 3행을 넣었습니다(A는 중복 a2가 있었지만 최신 하나만, B는 삭제 표시 행).
- 두 번째 MERGE(B v1 늦게 도착)는 `entity_version > 기존 버전` 조건에 걸려 0행입니다. 행을 진짜로 지웠다면 B가 다시 INSERT됐을 것입니다.

같은 MERGE를 한 번 더 돌려도 바뀌는 행이 없어야 합니다(멱등).

```bash
dsql --param lab_table=spark_catalog.tx.efl_dbx_orders_run01 < data-processing/databricks/labs/delta-contract.sql 2>&1 | grep -A1 'num_affected_rows' | head -2
```

<!-- lab: expect -->
```text
num_affected_rows | num_updated_rows | num_deleted_rows | num_inserted_rows
0 | 0 | 0 | 0
```

스크립트의 2번(임시 뷰)과 4번(테이블 생성)은 이미 있어서 오류가 나지만, 5번 MERGE는 0행으로 끝납니다.

### LAB 2-6. 스키마 강제와 진화, 변경 데이터 피드

<!-- lab: expect-fail -->
```sql
CREATE TABLE tx.cust (id INT, amt BIGINT) USING DELTA TBLPROPERTIES (delta.enableChangeDataFeed = true);
INSERT INTO tx.cust VALUES (1, 10), (2, 20);
INSERT INTO tx.cust BY NAME SELECT 3 AS id, 30L AS amt, 'kr' AS region;
```

예상 출력:

<!-- lab: expect -->
```text
ERROR [DELTA_METADATA_MISMATCH] A metadata mismatch was detected when writing to the Delta table.
```

열이 하나 더 오자 Delta가 거절했습니다(스키마 강제). 열 추가를 허락하면 기존 행은 NULL로 채워집니다.

```sql
SET spark.databricks.delta.schema.autoMerge.enabled = true;
INSERT INTO tx.cust BY NAME SELECT 3 AS id, 30L AS amt, 'kr' AS region;
UPDATE tx.cust SET amt = 15 WHERE id = 1;
DELETE FROM tx.cust WHERE id = 2;
SELECT id, amt, region, _change_type, _commit_version FROM table_changes('tx.cust', 1) ORDER BY _commit_version, id, _change_type;
```

예상 출력:

<!-- lab: expect -->
```text
key | value
spark.databricks.delta.schema.autoMerge.enabled | true
num_affected_rows
1
num_affected_rows
1
id | amt | region | _change_type | _commit_version
1 | 10 | NULL | insert | 1
2 | 20 | NULL | insert | 1
3 | 30 | kr | insert | 2
1 | 15 | NULL | update_postimage | 3
1 | 10 | NULL | update_preimage | 3
2 | 20 | NULL | delete | 4
```

CDF는 UPDATE를 전(`update_preimage`)·후(`update_postimage`) 두 행으로, DELETE를 지워진 행 내용과 함께 돌려줍니다. 하류 테이블은 이 행들을 `_commit_version` 순서로 적용하면 됩니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 트랜잭션 범위는 테이블 하나 | 커밋 파일이 테이블 폴더마다 따로 | 여러 테이블을 한 번에 바꿔야 하면 작업을 멱등하게 짜고 순서·재실행으로 맞춤. Databricks의 다중 테이블 트랜잭션은 제품 문서의 지원 조건 확인 |
| OSS Delta 충돌 판정은 파일 단위 | 행 위치를 모름 | 파티션·클러스터링으로 쓰기 범위를 나누거나 재시도. Databricks는 삭제 벡터 + 행 추적으로 행 단위 동시성 |
| 시간 여행 범위 = 로그 보존(기본 30일) ∩ 파일 보존(VACUUM 기본 7일) | `delta.logRetentionDuration`, `delta.deletedFileRetentionDuration` | 시간 여행은 백업이 아님. 오래 보관할 버전은 별도 사본(06 강의) |
| `VACUUM … RETAIN 0 HOURS`는 기본 거부 | 진행 중인 쓰기·읽기 파일까지 지울 수 있음 | 보존 기간 검사(`retentionDurationCheck`)를 끄지 말 것(07 강의에서 사고 재현) |
| MERGE 원본에 같은 키가 여러 행이면 실패 | 대상 한 행을 여러 번 바꾸게 됨 | 원본을 키별로 하나로 줄인 뒤 MERGE(LAB 2-5의 `row_number`) |
| 스키마 자동 병합은 세션 전체에 적용 | 설정이 세션 단위 | 필요한 쓰기에만 켜고, 잘못된 열 이름이 새 열로 생기지 않는지 확인 |
| CDF는 켠 뒤의 변경만 기록 | 켜기 전 버전에는 변경 파일이 없음 | 처음 한 번은 전체 스냅샷으로 하류를 맞춘 뒤 CDF로 이어감 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `DELTA_CONCURRENT_APPEND` / `…DELETE_READ` | 그사이 다른 커밋이 내가 읽은 파일 범위를 바꿈 | `DESCRIBE HISTORY t`의 `readVersion`과 다음 버전 작업 |
| `DELTA_METADATA_MISMATCH` | 입력에 테이블에 없는 열 | `DESCRIBE t`, 입력 스키마 비교 |
| `DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW_IN_MERGE` | MERGE 원본 키 중복 | `SELECT key, count(*) FROM 원본 GROUP BY key HAVING count(*) > 1` |
| 시간 여행이 `FILE_NOT_EXIST` | VACUUM이 그 버전의 파일을 지움 | `DESCRIBE HISTORY`에서 VACUUM 기록 |
| 폴더 파일 수와 `numFiles`가 다름 | 옛 버전 파일·커밋 안 된 파일 | `dlog 폴더`, `VACUUM t DRY RUN` |
| 다른 도구가 지워진 행까지 읽음 | Delta 폴더를 Parquet으로 읽음 | 그 도구의 Delta 지원(DuckDB `delta_scan` 등) 사용 |

## 확인 문제

1. 쓰기 중 데이터 파일은 다 썼는데 커밋 파일을 쓰기 전에 드라이버가 죽었습니다. 다른 사용자의 SELECT 결과는 어떻게 되고, 남은 파일은 누가 언제 지우나요?
2. LAB 2-4에서 A와 B가 고친 행이 다른데도 A가 실패한 이유는 무엇이고, 실패를 줄이는 방법 두 가지는?
3. LAB 2-5에서 B를 진짜로 DELETE했다면 늦게 온 B v1 이벤트는 어떻게 처리됐을까요?

<details><summary>답</summary>

1. 커밋이 없으므로 결과는 이전 버전 그대로입니다. 남은 파일은 어떤 커밋에도 없는 파일이라 보존 기간(기본 7일)이 지난 뒤 `VACUUM`이 지웁니다.
2. OSS Delta는 파일 단위로 충돌을 보는데, A의 MERGE가 테이블 전체 파일을 읽었고 B가 그 범위에 새 파일을 추가했기 때문입니다. 쓰기 범위를 파티션·클러스터링으로 나눠 서로 다른 파일만 읽게 하거나, Databricks에서 삭제 벡터·행 추적을 켜 행 단위 동시성을 씁니다. 실패하면 새 스냅샷에서 다시 계산해 재시도합니다.
3. 대상에 B가 없으므로 `WHEN NOT MATCHED THEN INSERT`로 다시 들어가 삭제된 주문이 되살아납니다. 그래서 삭제 표시와 버전을 남깁니다.

</details>

---

[← 01 런타임과 실행 계층](01-lakehouse-runtime.md) · [학습 순서](../learning-path.md) · [다음: 03 Unity Catalog →](03-unity-catalog.md)
