# 07. 운영과 장애 훈련 — 증상에서 원인까지 같은 순서로 따라간다

[← 06 배포와 복구](06-delivery-recovery.md) · [학습 순서](../learning-path.md) · [평가·완료 확인 →](../assessment.md)

[용어 사전](../glossary.md) · [운영 가이드](../operations.md) · [소스·논문 지도](../source-reading.md) · [Delta 프로토콜](https://github.com/delta-io/delta/blob/9f600c42dd9bc383c025ee6e43f8199571a2783b/PROTOCOL.md)

<a id="d13"></a><a id="d14"></a>

어제보다 주문이 늘었습니다. 주문 번호의 개수도 같은 만큼 늘었을까요? 예상한 건수와 실제 건수를 비교하고, Delta가 반영한 변경 내역과 수집 작업의 진행 기록을 대조합니다. 조회가 403 오류로 막히면 카탈로그 권한부터 확인합니다.

이 강의를 마치면:

- 체크포인트 삭제로 생긴 중복을 커밋 기록의 `txn` 앱 ID로 진단하고 RESTORE로 복구합니다.
- 403 권한 오류를 카탈로그 → 스키마 → 테이블 순서로 따라가 빠진 권한 하나를 찾습니다.
- 멱등 쓰기와 VACUUM 안전장치가 Delta 소스의 어느 줄에서 판정되는지 찾습니다.
- 장애 하나를 사후 분석(포스트모템) 형식으로 정리합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 런북(runbook) | 화재 대피 안내도 | 증상별 확인 명령·복구 절차를 미리 적은 문서 |
| 정답 검사(oracle) | 정답지 | 행 수, 고유 키 수, 합계처럼 별도로 계산해 두고 실제 결과가 맞는지 확인할 때 쓰는 기준값 |
| 쿼리 ID(query ID) | 스트림의 주민번호 | 체크포인트 `metadata` 파일에 저장된 ID. Delta 싱크의 `txn` 앱 ID로 쓰임 |
| 배치 ID(batch ID) | 몇 번째 묶음인지 | 체크포인트 `commits/` 번호. Delta 싱크의 `txn` 버전으로 쓰임 |
| 권한 사슬 | 건물 → 층 → 방 출입증 | 테이블을 읽으려면 `USE CATALOG` + `USE SCHEMA` + `SELECT`가 모두 필요 |
| 영향 범위(blast radius) | 불이 번진 범위 | 잘못된 데이터가 흘러간 다운스트림 테이블·대시보드·작업 |
| 사후 분석(postmortem) | 사고 보고서 | 타임라인·원인·영향·복구·재발 방지를 비난 없이 기록 |
| 고정 커밋(pinned commit) | 판본이 정해진 교과서 | 소스를 읽을 때 태그가 아니라 커밋 SHA로 위치를 고정 |
| 시스템 테이블(system tables) | 건물 출입 기록 | Databricks의 `system.access.audit`·`system.lakeflow.*`·`system.billing.*` 운영 기록 |

## 2. 구조

| 장부 | 어디에 | 무엇을 기록 | 어긋나면 |
| --- | --- | --- | --- |
| 커밋 기록 | 테이블 폴더 `_delta_log/` | 버전별 add·remove·txn·commitInfo | 시간 여행 실패, 중복·누락의 증거 |
| 체크포인트 | 스트림마다 지정한 폴더 | 쿼리 ID, 처리한 오프셋(파일), 커밋한 배치 | 삭제하면 처음부터 재처리 |
| 카탈로그 | Unity Catalog | 이름 → 위치, 소유자, 권한 | 403, 이름은 지웠는데 파일은 남음 |
| 작업 실행 기록 | Jobs, `system.lakeflow.*` | 실행·재시도·종료 코드 | 성공인데 데이터 틀림(06강) |
| 감사 로그 | `system.access.audit` | 누가 어떤 개체에 무엇을 했나 | 권한 변경 추적 |

**그림 7-1. 물리 구조: 진단할 때 보는 위치**

```mermaid
flowchart TB
    OP["운영자 터미널<br/>dsql · dlog · ucapi"]
    subgraph PC["LAB PC (Databricks에서는 작업 공간 + S3)"]
        SC["Spark Connect 서버<br/>:15002 · UI :4040"]
        UC["Unity Catalog<br/>:18080 권한 API"]
        LOG[("테이블 폴더<br/>_delta_log/")]
        CHK[("체크포인트 폴더<br/>metadata · offsets · commits")]
        DATA[("Parquet 데이터 파일")]
    end
    OP -->|"정답 검사 SQL"| SC
    OP -->|"권한 조회"| UC
    OP -->|"커밋 기록 읽기"| LOG
    OP -->|"처리 위치 읽기"| CHK
    SC -->|"읽기·쓰기"| DATA
    SC -->|"커밋"| LOG
    SC -->|"오프셋·배치 기록"| CHK
    SC -. "이름·권한 확인" .-> UC
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#ede7f6,stroke:#5e35b1,color:#311b92
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class OP ext
    class SC proc
    class UC ctrl
    class LOG,CHK,DATA store
```

**그림 7-2. 논리 구조: 증상에서 장부로**

```mermaid
flowchart LR
    S1["행이 늘었다"] -->|"고유 키 수 비교"| L1["커밋 기록<br/>txn 앱 ID·버전"]
    L1 -->|"앱 ID가 바뀜"| C1["체크포인트 교체·삭제"]
    L1 -->|"txn 없음"| C2["멱등 옵션 없는 재시도"]
    S2["403 PERMISSION_DENIED"] -->|"사슬 따라가기"| L2["카탈로그 권한<br/>catalog → schema → table"]
    S3["옛 버전이 안 읽힘"] -->|"히스토리 확인"| L3["VACUUM 기록·보존 기간"]
    S4["쿼리가 느려졌다"] -->|"numFiles·dprof"| L4["작은 파일·클러스터링"]
```

## 3. 동작 흐름

**그림 7-3. 동작 흐름: 체크포인트를 지우면 왜 중복이 생기나**

```mermaid
sequenceDiagram
    autonumber
    participant Q as 스트리밍 쿼리
    participant C as 체크포인트
    participant L as _delta_log
    Q->>C: metadata 읽기 (쿼리 ID A)
    Q->>L: 배치 0 커밋 + txn(A, 0)
    Note over C: 운영자가 체크포인트 폴더 삭제
    Q->>C: metadata 없음 → 새 쿼리 ID B 생성
    Q->>Q: 처리한 파일 목록도 없음 → 모든 파일이 새 파일
    Q->>L: 마지막 txn 버전 조회 (앱 ID B)
    L-->>Q: B는 기록 없음
    Q->>L: 배치 0 커밋 + txn(B, 0) → 같은 행이 한 번 더
```

- Delta 싱크의 중복 방지는 **(쿼리 ID, 배치 ID)** 쌍입니다. 체크포인트를 지우면 쿼리 ID가 바뀌므로 6~7단계의 방어가 통하지 않습니다.
- 반대로 체크포인트를 다른 쿼리에 복사하면 쿼리 ID가 같아져, 새 쿼리의 배치가 "이미 처리됨"으로 건너뛰어질 수 있습니다. 체크포인트는 쿼리 하나에 하나입니다.

**그림 7-4. 상태 변화: 장애 대응 단계**

```mermaid
stateDiagram-v2
    state "탐지 (알림·사용자 신고)" as DETECT
    state "정답 확인 (영향 범위)" as SCOPE
    state "원인 좁히기 (장부 대조)" as DIAG
    state "복구 (RESTORE·권한·재처리)" as FIX
    state "검증 (정답 다시 확인)" as VERIFY
    state "재발 방지 (런북·검사 추가)" as LEARN
    [*] --> DETECT
    DETECT --> SCOPE: 쓰기 작업 일시 정지
    SCOPE --> DIAG
    DIAG --> FIX: 원인 하나 확정
    FIX --> VERIFY
    VERIFY --> DIAG: 정답 불일치
    VERIFY --> LEARN: 정답 일치
    LEARN --> [*]
```

## 4. 기능 한눈에

| 증상 | 첫 명령 | 다음 명령 |
| --- | --- | --- |
| 행 수가 늘었다 | `SELECT count(*), count(DISTINCT 키) FROM t` | `DESCRIBE HISTORY t`, `dlog`의 `txn app=` |
| 스트림이 옛 파일을 다시 읽는다 | 체크포인트 폴더 `ls`(metadata·offsets·commits) | 히스토리에서 앱 ID 변화 |
| 403 | `ucapi GET permissions/catalog/…`, `schema/…`, `table/…` | Databricks: `SHOW GRANTS ON TABLE t` |
| 옛 버전·복제본 읽기 실패 | `DESCRIBE HISTORY t`의 VACUUM 기록 | `SHOW TBLPROPERTIES t`의 보존 기간 |
| 쿼리가 느려졌다 | `DESCRIBE DETAIL t`의 `numFiles` | `dprof`, 쿼리 프로필 |
| 쓰기 충돌 | 오류의 `DELTA_CONCURRENT_*` 이름 | 히스토리의 겹친 시각 커밋(02강) |
| 누가 바꿨나(Databricks) | `system.access.audit` | `DESCRIBE HISTORY t`의 `userName` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　실패한 단계와 마지막 성공 기록 → 복구 후 같은 입력의 결과

1. **Skydive에 요청** “이 실습에서 ‘실패한 단계와 마지막 성공 기록’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 7-1. 장애 훈련: 체크포인트 삭제로 생긴 중복’입니다.
3. **결과 확인** **복구 후 같은 입력의 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** LAB 7-1에서 RESTORE 뒤 f3를 넣었을 때 f1·f2가 다시 들어오지 않은 이유는?

실행기 계획 · 출력 대조 7 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-table.md#lab-0-1-세-층-띄우기)처럼 `source data-processing/databricks/labs/env.sh`와 `lab_up`을 실행한 터미널에서 진행합니다. 각 훈련은 **장애 만들기 → 진단 → 복구 → 검증** 순서입니다.

### LAB 7-1. 장애 훈련: 체크포인트 삭제로 생긴 중복

**장애 만들기.** 이벤트 3개(파일 2개)를 스트림으로 적재하고, 다시 실행해도 늘지 않는 것을 본 뒤, 누군가 "용량 정리"로 체크포인트 폴더를 지웠다고 합시다.

```bash
dsql "DROP SCHEMA IF EXISTS drill CASCADE; CREATE SCHEMA drill"
D=$DBX_STORAGE/drill && rm -rf "$D" && mkdir -p "$D/in"
printf '%s\n' '{"event_id":"e1","amount":100}' '{"event_id":"e2","amount":200}' > "$D/in/f1.json"
printf '%s\n' '{"event_id":"e3","amount":300}' > "$D/in/f2.json"
cat > "$DBX_WORK/drill_stream.py" <<'PY'
import os
from pyspark.sql import SparkSession
spark = SparkSession.builder.remote(os.environ["DBX_REMOTE"]).getOrCreate()
d = os.environ["DBX_STORAGE"] + "/drill"
q = (spark.readStream.format("json").schema("event_id STRING, amount BIGINT").load(d + "/in")
     .writeStream.format("delta").option("checkpointLocation", d + "/_chk")
     .trigger(availableNow=True).toTable("drill.events"))
q.awaitTermination()
PY
dpy "$DBX_WORK/drill_stream.py"; dpy "$DBX_WORK/drill_stream.py"
dsql "SELECT count(*) AS n, count(DISTINCT event_id) AS uniq FROM drill.events"
rm -rf "$D/_chk"
dpy "$DBX_WORK/drill_stream.py"
dsql "SELECT count(*) AS n, count(DISTINCT event_id) AS uniq, sum(amount) AS total FROM drill.events"
```

예상 출력:

<!-- lab: expect -->
```text
n | uniq
3 | 3
n | uniq | total
6 | 3 | 1200
```

**진단.** 정답 검사(고유 키 3개)와 행 수(6개)가 다릅니다. 커밋 기록에서 누가 넣었는지 봅니다.

```bash
dsql --cols version,operation "DESCRIBE HISTORY drill.events"
dlog "$(dbx_tbl drill.events)"
dlog "$(dbx_tbl drill.events)" | grep -o 'app=[^ ]*' | sort -u | wc -l
ls "$D/_chk"
```

예상 출력:

<!-- lab: expect -->
```text
version | operation
2 | STREAMING UPDATE
1 | STREAMING UPDATE
0 | CREATE TABLE
v0: op=CREATE TABLE ; metaData cols=event_id,amount ; protocol r1/w2
v1: op=STREAMING UPDATE ; txn app=e18f932a-5171-4d1d-911b-fd1c8e609b61 v=0 ; add part-00000 rows=2 ; add part-00001 rows=1
v2: op=STREAMING UPDATE ; txn app=16f49ca0-6909-4c87-84cc-87d688b8436e v=0 ; add part-00000 rows=2 ; add part-00001 rows=1
2
commits
metadata
offsets
sources
```

- v1과 v2가 둘 다 **배치 0**(`v=0`)인데 앱 ID가 다릅니다(마지막 숫자 2 = 서로 다른 쿼리 ID 2개). 같은 쿼리가 재시작했다면 앱 ID가 같고 배치 번호가 늘어야 합니다. 그러므로 원인은 "체크포인트가 새로 만들어졌다"입니다.
- 지금 체크포인트 폴더는 v2를 만든 새 쿼리의 것입니다. 이미 f1·f2를 처리했다고 기록하고 있습니다.

**복구와 검증.** 중복이 들어오기 직전 버전(v1)으로 되돌립니다. 새 체크포인트가 f1·f2를 이미 처리한 것으로 알고 있으므로 RESTORE만으로 앞으로의 실행도 정상입니다. 새 파일 f3로 확인합니다.

```bash
dsql --cols num_removed_files,num_restored_files "RESTORE TABLE drill.events TO VERSION AS OF 1"
printf '%s\n' '{"event_id":"e4","amount":400}' > "$D/in/f3.json"
dpy "$DBX_WORK/drill_stream.py"
dsql "SELECT count(*) AS n, count(DISTINCT event_id) AS uniq, sum(amount) AS total FROM drill.events"
```

예상 출력:

<!-- lab: expect -->
```text
num_removed_files | num_restored_files
2 | 0
n | uniq | total
4 | 4 | 1000
```

- 정답(행 4 = 고유 키 4, 합계 1000)이 맞습니다. RESTORE 뒤에 다른 쓰기가 있었다면 RESTORE 대신 `event_id` 기준으로 중복만 지우는 MERGE·DELETE를 씁니다.
- **재발 방지:** 체크포인트 폴더를 테이블과 같은 수준으로 보호(삭제 권한 분리), 적재 후 `count(*) = count(DISTINCT 키)` 검사 태스크, 실버 단계는 04강처럼 업무 키 MERGE.

### LAB 7-2. 장애 훈련: "어제 받은 테이블이 403이에요"

**장애 만들기.** 관리자가 분석가 `analyst_a`에게 테이블 `SELECT`와 카탈로그 `USE CATALOG`는 줬지만 스키마 권한을 빠뜨렸습니다.

<!-- lab: expect-fail -->
```bash
dsql "DROP SCHEMA IF EXISTS main.drill CASCADE" > /dev/null; rm -rf "$DBX_STORAGE/drill_uc"
dsql "CREATE SCHEMA main.drill;
CREATE TABLE main.drill.kpi (day INT, revenue BIGINT) USING DELTA LOCATION '$DBX_STORAGE/drill_uc/kpi';
INSERT INTO main.drill.kpi VALUES (20261206, 1000)" > /dev/null
uc_user analyst_a@lab.local
grant() { ucapi PATCH "permissions/$1" "{\"changes\":[{\"principal\":\"$2\",\"add\":[$3]}]}" > /dev/null; }
grant catalog/main analyst_a@lab.local '"USE CATALOG"'
grant table/main.drill.kpi analyst_a@lab.local '"SELECT"'
dsql --as analyst_a@lab.local "SELECT * FROM main.drill.kpi"
```

예상 출력:

<!-- lab: expect -->
```text
사용자 준비됨: analyst_a@lab.local
ERROR [UnknownException] HTTP 403 PERMISSION_DENIED: Access denied.
```

**진단.** 오류 메시지는 어느 권한이 빠졌는지 말해 주지 않습니다(존재를 숨기기 위해). 관리자가 사슬을 위에서부터 따라갑니다.

```bash
chain() {  # 사용자 카탈로그 스키마 테이블
  for s in "catalog/$2" "schema/$2.$3" "table/$2.$3.$4"; do
    printf '%-24s ' "$s"
    ucapi GET "permissions/$s" | jq -c --arg p "$1" '[.privilege_assignments[]? | select(.principal == $p) | .privileges[]]'
  done
}
chain analyst_a@lab.local main drill kpi
```

예상 출력:

<!-- lab: expect -->
```text
catalog/main             ["USE CATALOG"]
schema/main.drill        []
table/main.drill.kpi     ["SELECT"]
```

스키마 칸이 비어 있습니다. 테이블 권한이 있어도 위층 출입증(`USE SCHEMA`)이 없으면 들어갈 수 없습니다.

**복구와 검증.**

```bash
grant schema/main.drill analyst_a@lab.local '"USE SCHEMA"'
chain analyst_a@lab.local main drill kpi
dsql --as analyst_a@lab.local "SELECT * FROM main.drill.kpi"
```

예상 출력:

<!-- lab: expect -->
```text
catalog/main             ["USE CATALOG"]
schema/main.drill        ["USE SCHEMA"]
table/main.drill.kpi     ["SELECT"]
day | revenue
20261206 | 1000
```

- Databricks에서는 `SHOW GRANTS ON SCHEMA main.drill`처럼 층마다 SQL로 같은 사슬을 봅니다. 그룹을 통해 받은 권한, 상위 개체에서 물려받은 권한도 함께 보입니다.
- **재발 방지:** 사람 대신 그룹에 주고, "읽기 묶음"(`USE CATALOG`·`USE SCHEMA`·`SELECT`)을 한 번에 주는 스크립트나 번들 `grants`로 관리합니다.

### LAB 7-3. 소스에서 판정 줄 찾기

06강의 "백필이 조용히 건너뛰어진다", 이 강의의 "체크포인트를 지우면 중복"이 사실인지 Delta 4.2.0 소스(이 LAB의 Spark 서버가 쓰는 버전)에서 확인합니다. 필요한 폴더만 받습니다(약 8MB).

```bash
S=$DBX_WORK/delta-src && rm -rf "$S"
git clone -q --depth 1 --branch v4.2.0 --filter=blob:none --sparse https://github.com/delta-io/delta.git "$S" 2> /dev/null
git -C "$S" sparse-checkout set spark/src/main/scala/org/apache/spark/sql/delta
git -C "$S" rev-parse HEAD
cd "$S/spark/src/main/scala/org/apache/spark/sql/delta"
grep -n "currentVersion >= " commands/DeltaCommand.scala sources/DeltaSink.scala
grep -n 'lazy val queryId\|appId = queryId' sources/DeltaSink.scala
grep -n 'retentionSafe = ' commands/VacuumCommand.scala
cd - > /dev/null
```

예상 출력:

<!-- lab: expect -->
```text
9f600c42dd9bc383c025ee6e43f8199571a2783b
commands/DeltaCommand.scala:364:      if (currentVersion >= version) {
sources/DeltaSink.scala:143:    if (currentVersion >= batchId) {
70:  lazy val queryId = sqlContext.sparkContext.getLocalProperty(StreamExecution.QUERY_ID_KEY)
91:      val setTxn = SetTransaction(appId = queryId, version = batchId,
773:    val retentionSafe = retentionMs.forall(_ >= configuredRetention)
```

| 찾은 줄 | 뜻 | 연결된 LAB |
| --- | --- | --- |
| `DeltaCommand.scala` `currentVersion >= version` | 배치 쓰기 멱등 판정이 "같다"가 아니라 "이하"라서 작은 버전(과거 날짜)도 건너뜀 | 06강 LAB 6-2 |
| `DeltaSink.scala` `currentVersion >= batchId` | 스트리밍 싱크도 같은 규칙, 기준은 배치 ID | 04강 LAB 4-2 |
| `DeltaSink.scala` `appId = queryId` | 앱 ID가 체크포인트의 쿼리 ID → 체크포인트를 지우면 새 앱 ID | LAB 7-1 |
| `VacuumCommand.scala` `retentionSafe` | 요청 보존 기간이 설정 보존 기간 이상인지 검사 | 06강 LAB 6-5 |

주소를 커밋 SHA(`9f600c42…`)로 고정했으므로 나중에 Delta가 바뀌어도 이 줄 번호는 같습니다. 웹에서 보려면 `https://github.com/delta-io/delta/blob/9f600c42dd9bc383c025ee6e43f8199571a2783b/<경로>#L<줄>` 형식을 씁니다. Databricks Runtime 내부 코드는 공개되지 않으므로, 이 확인은 "오픈 소스 Delta에서 이렇게 동작한다"까지입니다.

### LAB 7-4. 사후 분석 작성

LAB 7-1을 아래 틀로 정리합니다. 시간은 LAB을 실행한 시각으로 채웁니다.

| 항목 | 내용 |
| --- | --- |
| 제목 | drill.events 중복 적재 (체크포인트 삭제) |
| 영향 | drill.events 행 6개 중 3개 중복, 합계 600 → 1200. 다운스트림: (없음 / 대시보드 이름) |
| 타임라인 | 탐지 hh:mm / 쓰기 정지 hh:mm / 원인 확정 hh:mm / RESTORE hh:mm / 검증 hh:mm |
| 탐지 방법 | `count(*)` 6 ≠ `count(DISTINCT event_id)` 3 |
| 근본 원인 | 체크포인트 폴더 삭제 → 새 쿼리 ID → Delta 싱크의 (쿼리 ID, 배치 ID) 중복 방지가 통하지 않음 |
| 근거 | DESCRIBE HISTORY v1·v2 모두 STREAMING UPDATE, txn v=0, 앱 ID 2개 |
| 복구 | RESTORE TO VERSION AS OF 1, 새 파일 f3로 정상 적재 확인 (행 4 = 고유 4, 합계 1000) |
| 재발 방지 | 체크포인트 삭제 권한 분리, 적재 후 고유 키 검사 태스크, 런북에 "체크포인트 삭제 금지" 추가 |

LAB 7-1에서 복구한 테이블을 다시 읽어 보고서의 종료 조건을 검증합니다. `drill.events`를 정리했다면 7-1의 복구 직후 실행합니다.

<!-- lab: skip reason="LAB 7-1에서 생성하고 복구한 Delta 테이블 필요" -->
```bash
dsql "SELECT event_id, count(*) AS copies FROM drill.events GROUP BY event_id HAVING count(*) > 1"
dsql "SELECT count(*) AS rows_after, count(DISTINCT event_id) AS ids_after, sum(amount) AS total_after FROM drill.events"
dsql --cols version,operation "DESCRIBE HISTORY drill.events"
```

첫 조회가 0행이고 다음 조회가 `3, 3, 600`이어야 합니다. 이력이 가리키는 복구 버전과 중복이 생긴 버전을 함께 적으세요. 합계만 맞으면 누락과 중복이 서로 상쇄됐을 가능성이 남습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 오류 메시지만으로 빠진 권한을 알 수 없음 | UC는 권한 없는 개체의 존재를 숨김 | 관리자가 사슬을 위에서부터 조회(LAB 7-2) |
| `count(*)`는 파일 없이도 답함 | Delta가 로그의 행 수 통계로 답함 | 손상 확인은 실제 값을 읽는 쿼리(`sum`, 특정 열) |
| RESTORE는 그 사이 정상 쓰기도 되돌림 | 테이블 전체 버전 단위 | 쓰기 정지 후 실행, 정상 쓰기가 섞였으면 키 기준 정리 |
| 체크포인트는 쿼리 하나 전용 | 쿼리 ID가 체크포인트에 저장됨 | 복사·공유 금지, 쿼리를 바꾸면 체크포인트와 함께 새로 |
| 체크포인트 재생성 시 원천 보존 기간 | 원천(Kafka 등)이 옛 데이터를 지웠으면 재처리 불가 | 원천 보존 기간 안에 복구, 브론즈를 재처리 원천으로 |
| 감사 로그·시스템 테이블은 지연 반영 | 수집 파이프라인 경유 | 실시간 대응은 히스토리·작업 실행 화면 |
| 로컬 LAB은 Databricks 내부 동작의 근사 | DBR·Photon·관리형 UC 코드는 비공개 | 오픈 소스 Delta·UC 기준이라고 기록, 차이는 공식 문서로 확인 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `count(*)`와 고유 키 수가 다름 | 체크포인트 교체, 멱등 없는 재시도, 원천 중복 | `dlog`의 `txn app=… v=…` 패턴 |
| 같은 `v=`가 앱 ID만 바꿔 반복 | 체크포인트 삭제·교체 | 체크포인트 `metadata`의 `id`와 히스토리 비교 |
| `txn` 없이 같은 크기 WRITE 반복 | 배치 작업 재시도 | 작업 실행 기록의 재시도 횟수 |
| 특정 사용자만 403 | 사슬 중 한 칸 누락 | `chain` 함수(LAB 7-2), `SHOW GRANTS` |
| 모두 403 | 소유자·카탈로그 바인딩·저장소 자격 증명 | 카탈로그 `owner`, 외부 위치 권한 |
| RESTORE 실패 `FILE_NOT_EXIST` | 대상 버전 파일이 VACUUM됨 | 히스토리의 VACUUM, 깊은 복제·백업에서 복원 |
| 스트림이 새 파일을 안 읽음 | 체크포인트를 다른 쿼리에서 복사 | 체크포인트 `metadata`의 `id`가 다른 스트림과 같은지 |

## 확인 문제

1. LAB 7-1에서 "체크포인트가 새로 만들어졌다"고 판단한 근거 두 가지를 커밋 기록에서 고르세요.
2. LAB 7-1에서 RESTORE 뒤 f3를 넣었을 때 f1·f2가 다시 들어오지 않은 이유는?
3. LAB 7-2에서 테이블 권한(`SELECT`)이 있는데도 403이 난 이유와, 관리자가 사슬을 위에서부터 보는 이유를 쓰세요.
4. LAB 7-3의 `currentVersion >= version`이 `==`였다면 06강의 백필 함정은 어떻게 바뀌었을까요? 그 대신 어떤 위험이 생기나요?

<details><summary>답</summary>

1. v1과 v2가 모두 배치 번호 `v=0`이고, 앱 ID가 서로 다릅니다(고유 앱 ID 2개). 같은 쿼리의 재시작이면 앱 ID가 같고 배치 번호가 1, 2로 늘어납니다.
2. RESTORE는 테이블만 되돌리고 체크포인트는 건드리지 않습니다. 남아 있는 새 체크포인트가 f1·f2를 처리한 것으로 기록하므로 f3만 새 파일로 읽습니다.
3. 테이블에 들어가려면 위층 개체의 `USE CATALOG`·`USE SCHEMA`가 모두 필요하고, 하나라도 없으면 거절됩니다. UC가 존재를 숨기기 때문에 오류에 빠진 칸이 나오지 않으므로, 위에서부터 차례로 확인해야 처음 끊긴 칸을 찾습니다.
4. 과거 날짜 백필은 들어갔을 것입니다. 대신 같은 앱 ID에서 옛 배치가 늦게 재시도되면(예: 1205 재시도가 1207 뒤에 도착) 중복으로 들어갑니다. "이하"는 버전이 단조 증가한다는 가정 위에서 늦은 재시도를 막는 선택입니다.

</details>

---

[← 06 배포와 복구](06-delivery-recovery.md) · [학습 순서](../learning-path.md) · [평가·완료 확인 →](../assessment.md)
