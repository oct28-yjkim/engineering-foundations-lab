# 06. 배포와 복구 딥다이브 — 재시도해도 한 번만 쓰고, 되돌릴 수 있는 범위를 안다

[← 05 성능과 비용](05-performance-cost.md) · [학습 순서](../learning-path.md) · [다음: 07 운영과 장애 훈련 →](07-research-capstone.md)

[용어 사전](../glossary.md) · [공식 문서: Lakeflow Jobs](https://docs.databricks.com/aws/en/jobs/) · [번들 실행 ID(run_as)](https://docs.databricks.com/aws/en/dev-tools/bundles/run-as) · [멱등 쓰기](https://docs.delta.io/latest/delta-streaming.html#idempotent-table-writes-in-foreachbatch) · [RESTORE](https://docs.delta.io/latest/delta-utility.html#restore-a-delta-table-to-an-earlier-state) · [VACUUM](https://docs.delta.io/latest/delta-utility.html#remove-files-no-longer-referenced-by-a-delta-table) · [UC 테이블 복제(clone)](https://docs.databricks.com/aws/en/tables/operations/clone-unity-catalog)

<a id="d11"></a><a id="d12"></a>

주문을 저장한 직후 작업이 실패했습니다. 같은 작업을 다시 실행할 때 Delta는 `(앱 ID, 버전)`으로 이미 끝난 쓰기를 구별할 수 있습니다. 잘못 쓴 데이터를 `RESTORE`로 되돌리려면 이전 파일이 남아 있어야 합니다. `VACUUM`이 그 파일을 지우면 복구와 얕은 복제에 영향을 줍니다.

이 강의를 마치면:

- "쓰기 후 실패 → 재시도"가 중복을 만드는 것을 재현하고, `txnAppId`·`txnVersion`으로 막습니다.
- 같은 앱 ID로 **과거 날짜를 백필하면 조용히 건너뛰는** 함정을 직접 봅니다.
- 잘못된 UPDATE를 `RESTORE`로 되돌리고, 그것도 새 커밋이라는 것을 커밋 기록으로 확인합니다.
- `VACUUM`이 시간 여행과 얕은 복제를 함께 깨는 것을 재현합니다.
- 번들 YAML에서 대상(target)·실행 ID·재시도·동시 실행 수를 읽어 배포 전 검토를 합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Lakeflow Jobs(작업) | 공장 작업 지시서 | 태스크 여러 개를 순서·일정·재시도 규칙과 함께 실행. 옛 이름 Databricks Workflows |
| 태스크(task) | 지시서의 한 줄 | 노트북·Python·SQL·파이프라인 하나를 실행하는 단위. 앞 태스크에 의존 가능 |
| 재시도(retry) | 실패하면 다시 해 보기 | 태스크 설정 `max_retries`. 같은 코드를 처음부터 다시 실행 |
| 수리 실행(repair run) | 불량 공정만 다시 돌리기 | 실패한 태스크와 그 뒤 태스크만 다시 실행. 성공한 태스크는 건너뜀 |
| 멱등(idempotent) | 엘리베이터 버튼 여러 번 눌러도 한 번 | 같은 입력으로 여러 번 실행해도 결과가 한 번 실행과 같음 |
| `txnAppId`·`txnVersion` | 송장 번호 | Delta 쓰기 옵션. 같은 앱 ID에서 이미 커밋한 버전 이하의 쓰기는 건너뜀 |
| 번들(bundle) | 작업 지시서 묶음의 설계도 | `databricks.yml`에 작업·파이프라인·대상을 적고 CLI로 검증·배포 |
| 대상(target) | 개발·운영 라인 | 번들 안의 배포 환경 묶음(`dev`, `prod`). 작업 공간·스키마·실행 ID를 다르게 |
| 실행 ID(`run_as`) | 공장장 대신 기계에 꽂는 출입증 | 작업이 실행될 때의 사용자·서비스 주체. 배포한 사람과 다를 수 있음 |
| 서비스 주체(service principal) | 사람 아닌 직원증 | 자동화용 ID. 운영 작업의 실행 ID로 권장 |
| RESTORE | 저장 지점 불러오기 | 이전 버전의 내용을 복원하는 새 변경 기록을 추가합니다. 그때 쓰던 파일이 남아 있어야 합니다. |
| VACUUM | 휴지통 비우기 | 현재 표에서 제외된 지 보존 기간(기본 7일)이 지난 파일을 삭제합니다. 이전 버전을 읽거나 복구할 수 없게 될 수 있습니다. |
| 얕은 복제(shallow clone) | 원본 책을 가리키는 목차만 복사 | 커밋 기록만 새로 만들고 데이터 파일은 원본 것을 참조 |
| 깊은 복제(deep clone) | 책 전체 복사 | 데이터 파일까지 복사. 원본과 독립 |
| RPO·RTO | 잃어도 되는 시간·복구에 걸리는 시간 | 복구 목표 시점(데이터 손실 허용 범위)·복구 목표 시간 |

## 2. 구조

| 구성 | 하는 일 | 이 강의 LAB에서 |
| --- | --- | --- |
| Git 리포지토리 + 번들 | 코드·작업 정의·대상을 한 곳에 | `databricks.yml` 검토(LAB 6-6) |
| CI(GitHub Actions 등) | `bundle validate` → `deploy -t prod` | 유료 선택 블록 |
| Jobs 컨트롤 플레인 | 일정·재시도·동시 실행 수·수리 실행 | `job.py`를 두 번 실행해 재시도 흉내 |
| 실행 ID(서비스 주체) | 작업이 UC 테이블을 읽고 쓰는 권한 주체 | 03강의 권한 실습과 같은 원리 |
| Delta 커밋 기록 | `txn` 액션(앱 ID·버전), 버전 히스토리 | `dlog`로 `txn app=… v=…` 확인 |
| 데이터 파일 + 보존 기간 | 시간 여행·RESTORE·얕은 복제의 재료 | VACUUM으로 지워서 깨뜨리기 |

**그림 6-1. 물리 구조: 번들 배포부터 테이블 쓰기까지**

```mermaid
flowchart TB
    DEV["개발자"] -->|"push"| GIT[("Git 리포지토리<br/>databricks.yml + 코드")]
    GIT -->|"트리거"| CI["CI 러너<br/>bundle validate · deploy"]
    CI -->|"배포 ID로 API 호출"| JOBS["Jobs 컨트롤 플레인<br/>일정·재시도·수리 실행"]
    JOBS -->|"run_as로 실행"| COMP["서버리스 작업 컴퓨트"]
    COMP -->|"권한 확인"| UC["Unity Catalog"]
    COMP -->|"커밋 (txn 앱 ID·버전)"| LOG[("_delta_log")]
    COMP -->|"Parquet 쓰기"| DATA[("S3 데이터 파일")]
    UC -. "임시 자격 증명" .-> COMP
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#ede7f6,stroke:#5e35b1,color:#311b92
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class DEV ext
    class CI,COMP proc
    class JOBS,UC ctrl
    class GIT,LOG,DATA store
```

**그림 6-2. 논리 구조: 번들 → 대상 → 작업 → 태스크**

```mermaid
flowchart LR
    B["번들<br/>bundle.name"] -->|"targets"| TD["대상 dev<br/>mode: development"]
    B -->|"targets"| TP["대상 prod<br/>mode: production"]
    TP -->|"run_as"| SP["서비스 주체"]
    TD -->|"run_as"| ME["배포한 본인"]
    B -->|"resources.jobs"| J["작업 daily_orders<br/>max_concurrent_runs: 1"]
    J -->|"tasks"| T1["태스크 load<br/>max_retries: 2"]
    T1 -->|"depends_on"| T2["태스크 notify"]
    T1 -->|"쓰기 옵션"| TX["txnAppId = daily_orders<br/>txnVersion = 날짜"]
```

## 3. 동작 흐름

**그림 6-3. 동작 흐름: 쓰기 후 실패 → 재시도**

```mermaid
sequenceDiagram
    autonumber
    participant J as Jobs
    participant T as 태스크 load
    participant L as _delta_log
    J->>T: 1회차 실행 (날짜 20261206)
    T->>L: 커밋 v1 + txn(daily_orders, 20261206)
    T-->>J: 다음 단계에서 실패 (종료 코드 1)
    J->>T: 재시도 (같은 코드, 같은 날짜)
    T->>L: 마지막 txn 버전 조회
    L-->>T: daily_orders = 20261206
    Note over T,L: 요청 버전 20261206 ≤ 기록된 버전 → 쓰기 건너뜀
    T-->>J: 성공
```

- 4~6단계가 없으면(옵션을 안 붙이면) 재시도는 그냥 두 번째 `append`라서 행이 두 배가 됩니다.
- 비교는 "같은지"가 아니라 **"기록된 버전 이하인지"**입니다. 그래서 날짜를 되돌린 백필은 같은 앱 ID로는 들어가지 않습니다(LAB 6-2).

**그림 6-4. 상태 변화: 데이터 파일 하나의 일생과 복구 가능 범위**

```mermaid
stateDiagram-v2
    state "현재 버전에서 사용 중" as LIVE
    state "remove됨 (시간 여행으로 읽힘)" as TOMB
    state "삭제됨 (복구 불가)" as GONE
    [*] --> LIVE: INSERT·MERGE·OPTIMIZE가 add
    LIVE --> TOMB: UPDATE·DELETE·OPTIMIZE가 remove
    TOMB --> LIVE: RESTORE가 다시 add
    TOMB --> GONE: VACUUM (보존 기간 지남)
    GONE --> [*]
```

- `TOMB` 상태에 있는 동안은 시간 여행·RESTORE·얕은 복제가 모두 됩니다. `GONE`이 되는 순간 이 파일을 참조하는 **모든 옛 버전과 복제본**이 읽기 실패합니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 명령·설정 |
| --- | --- |
| 멱등 쓰기 | `df.write.option("txnAppId", "앱").option("txnVersion", n)` |
| 스트리밍 배치별 멱등 MERGE | `foreachBatch` 안에서 위 옵션, `n = batch_id` |
| 테이블 되돌리기 | `RESTORE TABLE t TO VERSION AS OF n` (`TIMESTAMP AS OF`도 가능) |
| 옛 버전 읽기 | `SELECT … FROM t VERSION AS OF n` |
| 테스트 사본 | `CREATE TABLE t_test SHALLOW CLONE t` (데이터 복사 없음), `DEEP CLONE` |
| 지워진 테이블 되살리기(Databricks UC 관리형) | `UNDROP TABLE t` (기본 7일 안) |
| 보존 기간 | `delta.deletedFileRetentionDuration`(기본 7일), `delta.logRetentionDuration`(기본 30일) |
| 지울 파일 미리 보기 | `VACUUM t DRY RUN` |
| 번들 검증·배포·실행 | `databricks bundle validate -t dev`, `deploy -t dev`, `run -t dev daily_orders` |
| 수리 실행 | 작업 실행 화면 "Repair run", `databricks jobs repair-run` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　작업을 재시도하는 시점 → 중복 처리 여부와 되돌릴 수 있는 범위

1. **Skydive에 요청** “이 실습에서 ‘작업을 재시도하는 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 6-1. 쓰기 후 실패 → 재시도가 중복을 만든다’입니다.
3. **결과 확인** **중복 처리 여부와 되돌릴 수 있는 범위**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** LAB 6-1에서 작업 상태는 성공인데 데이터가 틀렸습니다. 어떤 검증 태스크를 추가하면 이 상황을 잡을 수 있나요?

실행기 계획 · 출력 대조 7 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-table.md#lab-0-1-세-층-띄우기)처럼 `source data-processing/databricks/labs/env.sh`와 `lab_up`을 실행한 터미널에서 진행합니다.

### LAB 6-1. 쓰기 후 실패 → 재시도가 중복을 만든다

일일 주문 적재 태스크를 흉내 내는 스크립트입니다. 쓰기를 끝낸 뒤 `--fail`이면 "다음 단계 실패"로 종료 코드 1을 냅니다. Jobs의 재시도는 이 스크립트를 처음부터 다시 실행하는 것과 같습니다.

```bash
dsql "DROP SCHEMA IF EXISTS ops CASCADE; CREATE SCHEMA ops;
CREATE TABLE ops.naive (day INT, order_id STRING, amount INT) USING DELTA;
CREATE TABLE ops.idem (day INT, order_id STRING, amount INT) USING DELTA"
cat > "$DBX_WORK/job.py" <<'PY'
import os, sys
from pyspark.sql import SparkSession
table, day = sys.argv[1], int(sys.argv[2].replace("-", ""))  # 2026-12-06도 허용
spark = SparkSession.builder.remote(os.environ["DBX_REMOTE"]).getOrCreate()
df = spark.createDataFrame([(day, "A", 100), (day, "B", 200)], "day INT, order_id STRING, amount INT")
w = df.write.format("delta").mode("append")
if "--idem" in sys.argv:  # 송장 번호: 앱 ID + 날짜
    w = w.option("txnAppId", "daily_orders").option("txnVersion", day)
w.saveAsTable(table)
print(f"쓰기 명령 끝 table={table} day={day}")
if "--fail" in sys.argv:
    print("다음 단계 실패: 알림 API 시간 초과")
    sys.exit(1)
PY
dpy "$DBX_WORK/job.py" ops.naive 20261206 --fail; echo "종료 코드 $?"
dpy "$DBX_WORK/job.py" ops.naive 20261206; echo "종료 코드 $?"
dsql "SELECT day, count(*) AS n, sum(amount) AS total FROM ops.naive GROUP BY day"
```

예상 출력:

<!-- lab: expect -->
```text
쓰기 명령 끝 table=ops.naive day=20261206
다음 단계 실패: 알림 API 시간 초과
종료 코드 1
쓰기 명령 끝 table=ops.naive day=20261206
종료 코드 0
day | n | total
20261206 | 4 | 600
```

작업은 결국 "성공"으로 끝났지만 행은 2개가 아니라 4개, 금액은 300이 아니라 600입니다. **작업 상태가 성공이어도 데이터가 맞다는 뜻은 아닙니다.**

### LAB 6-2. 멱등 쓰기와 백필 함정

같은 시나리오를 `--idem`으로 돌리고, 다음 날(1207)과 **지난 날(1205) 백필**도 해 봅니다.

```bash
dpy "$DBX_WORK/job.py" ops.idem 20261206 --idem --fail; echo "종료 코드 $?"
dpy "$DBX_WORK/job.py" ops.idem 20261206 --idem
dpy "$DBX_WORK/job.py" ops.idem 20261207 --idem
dpy "$DBX_WORK/job.py" ops.idem 20261205 --idem
dsql "SELECT day, count(*) AS n, sum(amount) AS total FROM ops.idem GROUP BY day ORDER BY day"
dlog "$(dbx_tbl ops.idem)"
```

예상 출력:

<!-- lab: expect -->
```text
쓰기 명령 끝 table=ops.idem day=20261206
다음 단계 실패: 알림 API 시간 초과
종료 코드 1
쓰기 명령 끝 table=ops.idem day=20261206
쓰기 명령 끝 table=ops.idem day=20261207
쓰기 명령 끝 table=ops.idem day=20261205
day | n | total
20261206 | 2 | 300
20261207 | 2 | 300
v0: op=CREATE TABLE ; metaData cols=day,order_id,amount ; protocol r1/w2
v1: op=WRITE ; txn app=daily_orders v=20261206 ; add part-00000 rows=1 ; add part-00001 rows=1
v2: op=WRITE ; txn app=daily_orders v=20261207 ; add part-00000 rows=1 ; add part-00001 rows=1
```

- 재시도(두 번째 1206)는 "쓰기 명령 끝"을 출력했지만 커밋이 생기지 않았습니다. 1206은 2행 그대로입니다.
- 커밋 기록의 `txn app=daily_orders v=20261206`이 송장 번호입니다. 다음 쓰기는 이 값과 비교됩니다.
- **1205 백필도 조용히 건너뛰었습니다.** 오류도 경고도 없습니다. 기록된 버전(20261207)보다 작기 때문입니다. 백필은 다른 앱 ID(예: `daily_orders_backfill_20261205`)로 하거나, 날짜 파티션을 `replaceWhere`로 덮어쓰는 방식으로 설계합니다.

### LAB 6-3. 잘못된 배포를 RESTORE로 되돌리기

가격 단위를 바꾸는 "잘못된 배포"가 모든 행을 100배로 만들었다고 합시다.

```bash
dsql "CREATE TABLE ops.price (sku STRING, price INT) USING DELTA;
INSERT INTO ops.price VALUES ('a', 100), ('b', 200), ('c', 300)"
dsql "UPDATE ops.price SET price = price * 100" > /dev/null
dsql "SELECT * FROM ops.price ORDER BY sku"
dsql --cols version,operation "DESCRIBE HISTORY ops.price"
dsql --cols num_removed_files,num_restored_files "RESTORE TABLE ops.price TO VERSION AS OF 1"
dsql "SELECT * FROM ops.price ORDER BY sku"
dsql --cols version,operation "DESCRIBE HISTORY ops.price LIMIT 1"
```

예상 출력:

<!-- lab: expect -->
```text
sku | price
a | 10000
b | 20000
c | 30000
version | operation
2 | UPDATE
1 | WRITE
0 | CREATE TABLE
num_removed_files | num_restored_files
2 | 2
sku | price
a | 100
b | 200
c | 300
version | operation
3 | RESTORE
```

- RESTORE는 히스토리를 지우지 않고 **버전 3이라는 새 커밋**을 만듭니다. v2(잘못된 UPDATE)의 파일을 `remove`하고 v1의 파일을 다시 `add`했습니다.
- 그래서 RESTORE 자체도 되돌릴 수 있습니다(`RESTORE … TO VERSION AS OF 2`). 다만 RESTORE 사이에 다른 작업이 쓴 행도 함께 사라지므로, 운영에서는 쓰기 작업을 멈추고 실행합니다.

### LAB 6-4. 얕은 복제로 테스트 사본 만들기

운영 테이블을 건드리지 않고 새 코드를 시험하려면 사본이 필요합니다. 얕은 복제는 데이터를 복사하지 않습니다.

```bash
dsql --cols source_num_of_files,num_copied_files "CREATE TABLE ops.price_test SHALLOW CLONE ops.price"
ls "$(dbx_tbl ops.price_test)"
dsql "INSERT INTO ops.price_test VALUES ('d', 400)" > /dev/null
dsql "SELECT count(*) AS prod_rows FROM ops.price; SELECT count(*) AS test_rows FROM ops.price_test"
```

예상 출력:

<!-- lab: expect -->
```text
source_num_of_files | num_copied_files
2 | 0
_delta_log
prod_rows
3
test_rows
4
```

- 복제 직후 폴더에는 `_delta_log`만 있습니다. 복사한 파일 0개. 커밋 기록의 `add`가 원본 테이블의 파일 경로를 가리킵니다.
- 사본에 쓴 행은 사본 폴더에 새 파일로 들어가고, 원본(3행)은 그대로입니다.

### LAB 6-5. VACUUM이 시간 여행과 복제를 함께 깬다

원본에서 행 하나를 지운 뒤, 안전장치를 끄고 보존 기간 0시간으로 VACUUM 합니다. **실제 테이블에서는 절대 하지 않는 조작**입니다.

<!-- lab: expect-fail -->
```bash
dsql "DELETE FROM ops.price WHERE sku = 'a'" > /dev/null
dsql "VACUUM ops.price RETAIN 0 HOURS"
```

예상 출력:

<!-- lab: expect -->
```text
ERROR [DELTA_VACUUM_RETENTION_PERIOD_TOO_SHORT] The specified VACUUM retention period is too low and may corrupt this Delta table if any writes are in progress.
```

기본 안전장치가 7일보다 짧은 보존 기간을 막습니다. 같은 세션에서 확인을 끄고 다시 실행합니다.

<!-- lab: expect-fail -->
```bash
dsql "SET spark.databricks.delta.retentionDurationCheck.enabled = false; VACUUM ops.price RETAIN 0 HOURS" > /dev/null
dsql "SELECT * FROM ops.price ORDER BY sku"
dsql "SELECT sum(price) AS total FROM ops.price VERSION AS OF 1"
dsql "SELECT sum(price) AS total FROM ops.price_test"
```

예상 출력:

<!-- lab: expect -->
```text
sku | price
b | 200
c | 300
ERROR [FAILED_READ_FILE.FILE_NOT_EXIST] Encountered error while reading file file:<REPO>/lab-workspaces/databricks/warehouse/ops.db/price/part-00000-47e7ab64-403f-4d68-9aba-4a7e86d45514-c000.snappy.parquet. File does not exist. It is possible the underlying files have been updated.
ERROR [FAILED_READ_FILE.FILE_NOT_EXIST] Encountered error while reading file file:<REPO>/lab-workspaces/databricks/warehouse/ops.db/price/part-00000-47e7ab64-403f-4d68-9aba-4a7e86d45514-c000.snappy.parquet. File does not exist. It is possible the underlying files have been updated.
```

- `count(*)`가 아니라 `sum(price)`로 읽는 이유: `count(*)`는 커밋 기록의 행 수 통계만으로 답해서 파일이 없어도 성공합니다(05강 LAB 5-1). 실제 값을 읽어야 깨진 것이 드러납니다.
- 현재 버전(b, c)은 멀쩡합니다. 하지만 `a`가 들어 있던 파일을 참조하는 **버전 1과 얕은 복제본**은 같은 오류로 읽기에 실패합니다. 이 상태에서는 `RESTORE TO VERSION AS OF 1`도 같은 이유로 실패합니다.
- 기본값(7일)을 지키면 7일 안의 시간 여행과 복제는 안전합니다. 얕은 복제를 테스트 이상으로 오래 쓰려면 깊은 복제를 씁니다.
- Databricks UC 관리형 테이블은 VACUUM이 얕은 복제본이 참조하는 파일을 고려하고, `UNDROP`(기본 7일)이 있지만, 이것도 "원본과 같은 저장소 안의 사본"일 뿐 리전 장애 대비 백업은 아닙니다.

### LAB 6-6. 번들 YAML 배포 전 검토

번들 CLI 없이도 YAML을 읽어 검토 항목을 표로 뽑을 수 있습니다. 운영 대상이 서비스 주체로 실행되는지, 재시도와 동시 실행 수가 맞는지가 첫 확인 항목입니다.

```bash
mkdir -p "$DBX_WORK/bundle" && cat > "$DBX_WORK/bundle/databricks.yml" <<'YML'
bundle:
  name: daily_orders
resources:
  jobs:
    daily_orders:
      name: daily_orders
      max_concurrent_runs: 1
      schedule:
        quartz_cron_expression: "0 0 2 * * ?"
        timezone_id: Asia/Seoul
        pause_status: PAUSED
      tasks:
        - task_key: load
          spark_python_task: {python_file: ./job.py, parameters: ["main.ops.idem", "{{job.start_time.iso_date}}", "--idem"]}
          max_retries: 2
          min_retry_interval_millis: 60000
          environment_key: default
        - task_key: notify
          depends_on: [{task_key: load}]
          spark_python_task: {python_file: ./notify.py}
          environment_key: default
      environments:
        - environment_key: default
          spec: {client: "4"}
targets:
  dev:
    mode: development
    default: true
  prod:
    mode: production
    run_as:
      service_principal_name: 00000000-0000-0000-0000-000000000000
YML
dpy - "$DBX_WORK/bundle/databricks.yml" <<'PY'
import sys, yaml
b = yaml.safe_load(open(sys.argv[1]))
for name, job in b["resources"]["jobs"].items():
    print(f"작업 {name}: 동시 실행 {job.get('max_concurrent_runs', 1)}, 일정 {job['schedule']['pause_status']}")
    for t in job["tasks"]:
        deps = ",".join(d["task_key"] for d in t.get("depends_on", [])) or "-"
        print(f"  태스크 {t['task_key']}: 재시도 {t.get('max_retries', 0)}, 의존 {deps}")
for tname, t in b["targets"].items():
    ra = t.get("run_as", {})
    who = ("서비스 주체" if "service_principal_name" in ra else "사용자") if ra else "배포한 사람"
    print(f"대상 {tname}: mode={t.get('mode')}, 실행 ID={who}, 기본={t.get('default', False)}")
PY
```

예상 출력:

<!-- lab: expect -->
```text
작업 daily_orders: 동시 실행 1, 일정 PAUSED
  태스크 load: 재시도 2, 의존 -
  태스크 notify: 재시도 0, 의존 load
대상 dev: mode=development, 실행 ID=배포한 사람, 기본=True
대상 prod: mode=production, 실행 ID=서비스 주체, 기본=False
```

- `load`는 재시도 2회이므로 LAB 6-1처럼 쓰기 후 실패하면 최대 3번 씁니다. 그래서 `--idem`과 실행 날짜(`{{job.start_time.iso_date}}`, 예: `2026-12-06`)를 같이 넘기고, `job.py`가 이것을 `20261206`으로 바꿔 txnVersion에 씁니다.
- `dev`는 실행 ID가 배포한 사람입니다. `mode: development`는 이름 앞에 `[dev 사용자명]`을 붙이고 일정을 멈춰 두어 운영 작업과 겹치지 않게 합니다.
- 일정은 `PAUSED`로 배포하고, 첫 실행을 손으로 확인한 뒤 켭니다.

실제 작업 공간이 있으면(Free Edition 가능) Databricks CLI로 검증·배포합니다. 서버리스 작업 컴퓨트 사용량만큼 DBU가 나갑니다(Free Edition은 할당량 안에서 $0).

<!-- lab: paid tier=cloud -->
```bash
cd "$DBX_WORK/bundle"
databricks bundle validate -t dev
databricks bundle deploy -t dev
databricks bundle run -t dev daily_orders
databricks bundle destroy -t dev   # 실습 자원 정리
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 작업 성공 ≠ 데이터 정답 | 재시도가 쓰기를 반복할 수 있음(LAB 6-1) | 쓰기를 멱등으로, 끝에 행 수·합계 검증 태스크 |
| `txnVersion`은 단조 증가해야 함 | 기록된 버전 이하는 조용히 건너뜀(LAB 6-2) | 백필은 다른 앱 ID나 `replaceWhere` 덮어쓰기 |
| 스트리밍 체크포인트를 새로 만들면 `batch_id`가 0부터 | 같은 앱 ID면 옛 버전보다 작아 전부 건너뜀 | 체크포인트를 바꿀 때 앱 ID도 바꿈 |
| RESTORE는 그 사이 다른 쓰기도 되돌림 | 테이블 전체 상태를 옛 버전으로 | 쓰기 작업 정지 후 실행, 이후 쓰기 다시 적용 |
| 시간 여행·RESTORE는 보존 기간 안에서만 | VACUUM이 옛 파일 삭제(기본 7일) | 복구 창이 더 필요하면 보존 기간을 늘리거나(저장 비용 증가) 깊은 복제 |
| 얕은 복제는 원본 파일에 의존 | 데이터 복사 없음(LAB 6-4·6-5) | 테스트용 단기 사본으로만. 얕은 복제의 얕은 복제는 불가 |
| 같은 저장소 안 사본은 백업이 아님 | 계정·리전·버킷 장애에 함께 영향 | 다른 리전·계정으로 깊은 복제 또는 Delta Sharing 복제, 복원 훈련 |
| `run_as`가 배포자와 다르면 작업·파이프라인만 지원 | 번들 제약 | 서비스 주체에 `CAN_USE` 권한을 가진 CI ID로 배포 |
| 번들에서 자원을 지우면 원격에서도 삭제 | 번들은 선언형(정의 = 원하는 상태) | `bundle plan`·리뷰 후 배포, 운영 대상은 CI에서만 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 재시도 뒤 행 수가 두 배 | 쓰기 후 실패, 멱등 옵션 없음 | `DESCRIBE HISTORY t`에서 같은 시각대 WRITE 두 번, `dlog`에 `txn` 없음 |
| 백필했는데 행이 안 들어옴 | 같은 앱 ID, 더 작은 txnVersion | `dlog`의 마지막 `txn app=… v=…` |
| `FAILED_READ_FILE.FILE_NOT_EXIST` | VACUUM이 옛 파일 삭제, 또는 원본을 VACUUM한 얕은 복제 | `DESCRIBE HISTORY t`의 VACUUM 기록, 복제본 커밋의 `add.path` |
| `DELTA_VACUUM_RETENTION_PERIOD_TOO_SHORT` | 보존 기간 7일 미만 요청 | 의도한 것인지 다시 확인. 보통은 기본값 유지 |
| RESTORE 후 최근 데이터가 사라짐 | RESTORE는 테이블 전체를 되돌림 | RESTORE 이전 버전과 `EXCEPT`로 비교해 다시 적용 |
| 운영 작업이 권한 오류 | `run_as` 서비스 주체에 UC 권한 없음 | 작업 실행 화면의 "Run as", `SHOW GRANTS ON TABLE t` |
| dev 배포가 운영 작업과 겹침 | `mode: development` 없음 | `databricks bundle summary -t dev`의 자원 이름 |

## 확인 문제

1. LAB 6-1에서 작업 상태는 성공인데 데이터가 틀렸습니다. 어떤 검증 태스크를 추가하면 이 상황을 잡을 수 있나요?
2. LAB 6-2에서 1205 백필이 건너뛰어진 이유를 `txn` 기록으로 설명하고, 백필을 안전하게 하는 방법 두 가지를 쓰세요.
3. RESTORE가 "되돌리기"인데도 새 버전을 만드는 것이 운영에 왜 유리한가요?
4. LAB 6-5에서 현재 버전은 읽히는데 얕은 복제본은 왜 읽히지 않았나요?

<details><summary>답</summary>

1. 적재 뒤에 "그날 행 수·합계가 원천 시스템의 값과 같은가"를 확인하는 태스크를 두고, 다르면 실패시킵니다. 1206 날짜의 행이 4개면 실패로 잡힙니다.
2. 마지막 `txn app=daily_orders v=20261207`이 기록돼 있고, 1205는 그보다 작아서 "이미 처리한 버전"으로 간주됩니다. 백필 전용 앱 ID를 쓰거나, `replaceWhere "day = 20261205"`로 그 날짜만 덮어씁니다.
3. 히스토리가 남으므로 RESTORE 자체를 되돌릴 수 있고, 누가 언제 되돌렸는지 감사 기록이 남습니다. 다운스트림(CDF·스트리밍)도 새 커밋으로 변화를 알 수 있습니다.
4. 얕은 복제본의 커밋 기록은 원본 폴더의 파일 경로를 가리킵니다. 원본 VACUUM이 `a`가 들어 있던 파일을 지웠으므로 그 파일을 참조하는 복제본 버전도 읽을 수 없습니다. 현재 원본 버전은 그 파일을 참조하지 않아 영향이 없습니다.

</details>

---

[← 05 성능과 비용](05-performance-cost.md) · [학습 순서](../learning-path.md) · [다음: 07 운영과 장애 훈련 →](07-research-capstone.md)
