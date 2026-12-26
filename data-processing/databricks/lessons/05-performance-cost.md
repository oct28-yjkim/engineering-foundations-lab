# 05. 성능과 비용 딥다이브 — 덜 읽으면 빠르고, 빨라도 싸다는 보장은 없다

[← 04 수집과 스트리밍](04-ingestion-streaming.md) · [학습 순서](../learning-path.md) · [다음: 06 배포와 복구 →](06-delivery-recovery.md)

[용어 사전](../glossary.md) · [공식 문서: 리퀴드 클러스터링](https://docs.databricks.com/aws/en/tables/clustering) · [Photon](https://docs.databricks.com/aws/en/compute/photon) · [서버리스 DBU 사용량](https://learn.microsoft.com/en-us/azure/databricks/resources/pricing)

<a id="d09"></a><a id="d10"></a>

하루치 주문을 조회할 때 모든 파일을 열 필요는 없습니다. Delta는 파일마다 기록한 날짜의 최솟값과 최댓값으로 읽을 파일을 고릅니다. 파일 배치를 바꿔 읽은 양과 실행 시간을 비교하고, 시간당 요금과 사용 시간으로 비용을 계산합니다.

이 강의를 마치면:

- 작은 파일 문제를 만들고, OPTIMIZE 전후로 읽은 파일 수를 비교합니다.
- 커밋 기록의 열 통계(최솟값·최댓값)로 어떤 파일이 건너뛰어지는지 설명합니다.
- 리퀴드 클러스터링으로 같은 쿼리의 읽은 파일 수를 8개 → 1개로 줄입니다.
- "성공한 업무 단위당 비용"으로 두 웨어하우스 설정을 비교합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 데이터 건너뛰기(data skipping) | 상자 겉면 라벨 보고 안 열기 | 파일별 열 최솟값·최댓값으로 조건에 안 맞는 파일을 읽지 않음. 처음 32개 열 기본 |
| 작은 파일 문제 | 편지 1만 통을 하나씩 열기 | 파일마다 위치와 정보를 확인하고 열어야 해서 실제 데이터를 읽는 시간보다 준비 시간이 길어지는 현상 |
| OPTIMIZE | 작은 상자를 큰 상자로 합치기 | 작은 파일을 목표 크기(Databricks 기본 자동 조정, OSS 1GB)로 다시 씀 |
| Z-order | 비슷한 물건끼리 같은 상자에 | 여러 열 값을 섞은 순서로 행을 정렬해 파일별 범위를 좁힘. OPTIMIZE 때 1회성 |
| 리퀴드 클러스터링(liquid clustering) | 정리 규칙을 상자에 붙여 둠 | `CLUSTER BY (열)`을 테이블에 저장. OPTIMIZE가 점진적으로 그 열 기준으로 모음. 키 변경 가능 |
| 파티셔닝(partitioning) | 서랍을 날짜별로 나눔 | 열 값마다 폴더를 나눔. 값 종류가 많으면 작은 파일 폭증 → 새 테이블은 리퀴드 권장 |
| 예측 최적화(predictive optimization) | 알아서 정리하는 관리인 | Databricks가 UC 관리형 테이블에 OPTIMIZE·VACUUM을 자동 실행 |
| 디스크 캐시 | 자주 쓰는 책을 책상 위에 | 워커 로컬 SSD에 원격 파일 사본. 두 번째 쿼리가 빨라지는 이유 |
| DBU(Databricks Unit) | 전기 계량기 단위 | 컴퓨트 사용량 단위. 서버리스 SQL 2X-Small = 4 DBU/시간, Small = 12 |
| 업무 단위당 비용 | 개당 원가 | 총비용 ÷ 검증을 통과한 결과 수(주문 수, 리포트 수) |

## 2. 구조

| 구성 | 성능에 주는 영향 |
| --- | --- |
| 커밋 기록의 `add.stats` | 파일별 `numRecords`, `minValues`, `maxValues`, `nullCount`. 데이터 건너뛰기의 재료 |
| 파일 크기·개수 | 개수가 많으면 계획(드라이버)·열기 비용, 너무 크면 병렬성 부족 |
| 행 배치(정렬·클러스터링) | 같은 값이 한 파일에 모일수록 건너뛰는 파일이 많아짐 |
| 컴퓨트 크기·Photon | 같은 바이트를 얼마나 빨리 처리하나. 읽는 양 자체는 못 줄임 |
| 캐시 | 반복 쿼리의 원격 읽기를 줄임. 실험 때는 통제 변수 |

**그림 5-1. 물리 구조: 클러스터링 전후의 파일 배치**

```mermaid
flowchart TB
    Q["쿼리<br/>WHERE cust = 42"]
    subgraph BEFORE["클러스터링 전 (8개 파일, 모든 파일에 cust 0~999)"]
        B1[("파일 1<br/>cust 0~999")]
        B2[("파일 2<br/>cust 0~999")]
        B8[("… 파일 8<br/>cust 0~999")]
    end
    subgraph AFTER["OPTIMIZE 후 (7개 안팎, cust 범위가 나뉨)"]
        A1[("파일 1<br/>cust 0~123")]
        A2[("파일 2<br/>cust 123~269")]
        A8[("… 마지막 파일<br/>cust 842~999")]
    end
    Q -->|"8개 모두 읽음"| B1
    Q -->|"읽음"| B2
    Q -->|"읽음"| B8
    Q -->|"통계로 1개만 읽음"| A1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class B1,B2,B8,A1,A2,A8 store
    class Q ext
```

**그림 5-2. 논리 구조: 쿼리 시간과 비용을 이루는 것**

```mermaid
flowchart LR
    COST["업무 단위당 비용"] -->|"분자"| TOTAL["총비용"]
    COST -->|"분모"| OK["검증 통과 결과 수"]
    TOTAL -->|"="| DBU["DBU/시간 × 단가 × 켜진 시간"]
    DBU -->|"켜진 시간 ="| TIME["시작 + 대기 + 실행 + 유휴"]
    TIME -->|"실행 시간 ∝"| BYTES["읽은 바이트·파일 수"]
    BYTES -->|"줄이는 방법"| LAYOUT["OPTIMIZE · 클러스터링 · 열 줄이기"]
    TIME -->|"유휴 줄이기"| STOP["자동 중지"]
```

## 3. 동작 흐름

**그림 5-3. 동작 흐름: 데이터 건너뛰기가 일어나는 곳**

```mermaid
sequenceDiagram
    autonumber
    participant D as 드라이버
    participant L as _delta_log
    participant E as 실행기
    participant F as 데이터 파일
    D->>L: 스냅샷의 add 목록과 stats 읽기
    D->>D: WHERE cust = 42와 각 파일의 min·max 비교
    Note over D: min ≤ 42 ≤ max인 파일만 남김 (8개 → 1개)
    D->>E: 남은 파일만 태스크로
    E->>F: 1개 파일 읽기
    E-->>D: 결과
```

- 2~3단계는 파일을 열지 않고 로그의 통계만 봅니다. 파일 안 행이 정렬돼 있지 않으면 모든 파일의 범위가 0~999라 하나도 건너뛰지 못합니다.
- **상태 변화가 핵심인 부분**: 리퀴드 클러스터링 테이블은 새로 쓴 파일이 "아직 안 모인" 상태로 들어오고, OPTIMIZE가 모아 줍니다.

**그림 5-4. 상태 변화: 리퀴드 클러스터링 테이블의 파일**

```mermaid
stateDiagram-v2
    state "새로 씀 (클러스터링 안 됨)" as NEW
    state "클러스터링됨" as CLUSTERED
    state "옛 파일 (remove됨)" as REMOVED
    [*] --> NEW: INSERT·MERGE
    NEW --> CLUSTERED: OPTIMIZE (새 파일로 다시 씀)
    NEW --> REMOVED: OPTIMIZE가 대체
    CLUSTERED --> REMOVED: 다음 OPTIMIZE·UPDATE
    REMOVED --> [*]: VACUUM (보존 기간 후)
```

## 4. 기능 한눈에

| 하고 싶은 것 | 명령 |
| --- | --- |
| 파일 수·크기 | `DESCRIBE DETAIL t` (`numFiles`, `sizeInBytes`) |
| 작은 파일 합치기 | `OPTIMIZE t` |
| Z-order(1회성) | `OPTIMIZE t ZORDER BY (c1, c2)` |
| 리퀴드 클러스터링 | `CREATE TABLE … CLUSTER BY (c)`, `ALTER TABLE t CLUSTER BY (c)`, 이후 `OPTIMIZE t` |
| 자동 키 선택(Databricks) | `ALTER TABLE t CLUSTER BY AUTO` |
| 통계 다시 모으기 | `ANALYZE TABLE t COMPUTE DELTA STATISTICS` |
| 읽은 파일 수 | Databricks 쿼리 프로필 "files read", LAB `dprof` |
| 비용 원장(Databricks) | `system.billing.usage` × `system.billing.list_prices` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　테이블 배치와 조회 범위 → 읽은 파일 수와 실행 비용

1. **Skydive에 요청** “이 실습에서 ‘테이블 배치와 조회 범위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 5-1. 작은 파일 문제 만들기’입니다.
3. **결과 확인** **읽은 파일 수와 실행 비용**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 파티셔닝을 cust(값 1,000개)로 하면 어떤 문제가 생길 수 있고, 리퀴드 클러스터링은 왜 그 문제가 덜한가요?

실행기 계획 · 출력 대조 6 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-table.md#lab-0-1-세-층-띄우기)처럼 `source data-processing/databricks/labs/env.sh`와 `lab_up`을 실행한 터미널에서 진행합니다. 시간은 PC마다 다르므로 **읽은 파일 수**로 비교합니다.

### LAB 5-1. 작은 파일 문제 만들기

1행짜리 INSERT를 20번 합니다. 스트리밍이나 잦은 작은 배치가 이런 테이블을 만듭니다. `count(*)`는 Delta가 로그의 파일별 행 수 통계만으로 답하므로(파일을 열지 않음) 일부러 `WHERE v <> ''` 조건을 붙여 파일을 읽게 합니다.

```bash
dsql "DROP SCHEMA IF EXISTS perf CASCADE; CREATE SCHEMA perf; CREATE TABLE perf.small (id BIGINT, v STRING) USING DELTA"
for i in $(seq 1 20); do dsql "INSERT INTO perf.small VALUES ($i, 'v$i')" > /dev/null; done
dsql --cols numFiles,sizeInBytes "DESCRIBE DETAIL perf.small"
dsql "SELECT count(*) AS n FROM perf.small WHERE v <> ''"
dprof
```

예상 출력:

<!-- lab: expect -->
```text
numFiles | sizeInBytes
20 | 14035
n
20
scan spark_catalog.perf.small: files_read=20 size_of_files_read=13.7 KiB output_rows=20 metadata_time=0 ms
```

20행을 읽으려고 파일 20개를 열었습니다. 파일마다 목록 조회·열기·Parquet 푸터 읽기가 따로 들어가므로 행보다 파일 수가 비용을 정합니다.

```bash
dsql "OPTIMIZE perf.small" > /dev/null
dsql --cols numFiles,sizeInBytes "DESCRIBE DETAIL perf.small"
dsql "SELECT count(*) AS n FROM perf.small WHERE v <> ''"
dprof
dlog "$(dbx_tbl perf.small)" 21 | tr ';' '\n' | sed 's/^ *//; s/ *$//' | sort | uniq -c
```

예상 출력:

<!-- lab: expect match=regex -->
```text
numFiles \| sizeInBytes
^1 \| 8\d\d$
^20$
files_read=1 size_of_files_read=8\d\d\.0 B output_rows=20
1 add part-00000 rows=20
20 remove part-00000
1 v21: op=OPTIMIZE
```

크기(`8\d\d`, 800바이트대)는 OPTIMIZE가 행을 합치는 순서에 따라 압축률이 조금씩 달라 실행마다 몇 바이트 다릅니다. 그래서 이 블록은 줄마다 정규식으로 비교합니다.


OPTIMIZE도 커밋 하나(버전 21)입니다. 파일 20개를 `remove`하고 1개를 `add`했으므로 데이터 내용은 같고, 옛 파일은 시간 여행을 위해 VACUUM 전까지 디스크에 남습니다.

### LAB 5-2. 파일별 통계 보기

20만 행을 8개 파일로 씁니다. `cust`는 `id % 1000`이라 모든 파일에 0~999가 고르게 섞입니다.

```bash
dsql "CREATE TABLE perf.ev (id BIGINT, cust BIGINT, amt INT) USING DELTA CLUSTER BY (cust);
INSERT INTO perf.ev SELECT id, id % 1000, CAST(id % 997 AS INT) FROM range(0, 200000, 1, 8)"
V=$(ls "$(dbx_tbl perf.ev)/_delta_log/"*.json | tail -1)
jq -r 'select(.add) | .add.stats | fromjson | "rows=\(.numRecords) cust=\(.minValues.cust)~\(.maxValues.cust)"' "$V"
```

예상 출력:

<!-- lab: expect -->
```text
rows=25000 cust=0~999
rows=25000 cust=0~999
rows=25000 cust=0~999
rows=25000 cust=0~999
rows=25000 cust=0~999
rows=25000 cust=0~999
rows=25000 cust=0~999
rows=25000 cust=0~999
```

모든 파일의 `cust` 범위가 0~999입니다. `WHERE cust = 42`는 어느 파일도 건너뛸 수 없습니다.

### LAB 5-3. 리퀴드 클러스터링으로 8개 → 1개

```bash
dsql "SELECT count(*) AS n, sum(amt) AS total FROM perf.ev WHERE cust = 42"
dprof
```

예상 출력:

<!-- lab: expect -->
```text
n | total
200 | 68100
scan spark_catalog.perf.ev: files_read=8 size_of_files_read=992.5 KiB output_rows=200,000 metadata_time=0 ms
```

테이블을 만들 때 `CLUSTER BY (cust)`를 저장했으므로 OPTIMIZE만 하면 됩니다. 파일이 여러 개 나오게 목표 파일 크기를 128KB로 낮춥니다(실제로는 기본값을 씀).

```bash
dsql "SET spark.databricks.delta.optimize.maxFileSize = 131072; OPTIMIZE perf.ev" > /dev/null
V=$(ls "$(dbx_tbl perf.ev)/_delta_log/"*.json | tail -1)
jq -r 'select(.add) | .add.stats | fromjson | "rows=\(.numRecords) cust=\(.minValues.cust)~\(.maxValues.cust)"' "$V" | sort -t= -k3 -n
jq -rs '[.[] | select(.add) | .add.stats | fromjson | select(.minValues.cust <= 42 and .maxValues.cust >= 42)] | "cust=42가 들어 있을 수 있는 파일: \(length)개"' "$V"
dsql "SELECT count(*) AS n, sum(amt) AS total FROM perf.ev WHERE cust = 42"
dprof
```

예상 출력:

<!-- lab: expect match=regex -->
```text
^rows=\d+ cust=0~1\d\d$
...
^rows=\d+ cust=\d+~999$
cust=42가 들어 있을 수 있는 파일: 1개
^200 \| 68100$
files_read=1 size_of_files_read=1\d\d\.\d KiB
```

리퀴드 클러스터링이 고르는 파일 경계는 실행마다 조금씩 달라서(예: 0~123, 0~144) 파일 수·경계·바이트는 정규식으로 비교합니다. 실제 출력 예:

```text
rows=24706 cust=0~123
rows=29229 cust=123~269
rows=31701 cust=269~428
rows=28451 cust=428~570
rows=26389 cust=570~702
rows=28108 cust=702~842
rows=31416 cust=842~999
cust=42가 들어 있을 수 있는 파일: 1개
n | total
200 | 68100
scan spark_catalog.perf.ev: files_read=1 size_of_files_read=112.9 KiB output_rows=24,706 metadata_time=0 ms
```


- 정답(`n=200`, 합계)이 OPTIMIZE 전과 같은지 **먼저** 봅니다.
- 파일 8개가 `cust` 범위별로 다시 쓰였고(예시 실행에서는 7개), 범위는 경계값 하나만 겹칩니다. `cust = 42`는 범위가 0~1xx인 파일 하나만 읽었습니다. 읽은 바이트도 992.5 KiB → 110~140 KiB로 약 1/7~1/9입니다.
- Z-order(`OPTIMIZE perf.ev ZORDER BY (cust)`)도 같은 효과를 내지만, 클러스터링 키를 테이블에 저장하지 않아 매번 지정해야 하고, 리퀴드 테이블과 함께 쓸 수 없습니다.

### LAB 5-4. 업무 단위당 비용 계산

하루 주문 리포트 작업을 두 설정으로 돌린다고 가정합니다. 서버리스 SQL 웨어하우스 2X-Small(4 DBU/시간)과 Small(12 DBU/시간). DBU 단가는 클라우드·리전·플랜마다 다르니 [요금 페이지](https://www.databricks.com/product/pricing/databricks-sql)에서 확인하고 `PRICE`에 넣습니다(아래 0.70은 계산용 예시).

```bash
PRICE=0.70
report() {  # 이름 DBU/시간 시작초 실행초 유휴초 검증통과리포트수
  awk -v n="$1" -v dbu="$2" -v s="$3" -v r="$4" -v i="$5" -v ok="$6" -v p="$PRICE" 'BEGIN {
    h = (s + r + i) / 3600; cost = dbu * h * p
    printf "%-8s 켜진시간 %5.1f분  DBU %5.2f  비용 $%.3f  리포트당 $%.4f\n", n, h*60, dbu*h, cost, cost/ok }'
}
report 2XS 4 5 1500 300 1000
report S 12 5 480 300 1000
report S-idle0 12 5 480 0 1000
```

예상 출력:

<!-- lab: expect -->
```text
2XS      켜진시간  30.1분  DBU  2.01  비용 $1.404  리포트당 $0.0014
S        켜진시간  13.1분  DBU  2.62  비용 $1.832  리포트당 $0.0018
S-idle0  켜진시간   8.1분  DBU  1.62  비용 $1.132  리포트당 $0.0011
```

- Small은 3배 비싸지만 3배 넘게 빨라서(25분 → 8분) 실행 비용만 보면 비슷합니다.
- 차이를 만든 것은 **유휴 5분**입니다. Small의 유휴 5분은 2X-Small 유휴의 3배 값입니다. 자동 중지를 짧게(서버리스 최소 1분) 하면 Small이 가장 쌉니다.
- 같은 1,000개라도 검증에 실패한 리포트는 분모에서 뺍니다. 빠르지만 틀린 설정은 비교 대상이 아닙니다.

### LAB 5-5. (선택) Databricks에서 실제 사용량 보기

<!-- lab: paid tier=cloud -->
```sql
-- 계정 관리자가 시스템 테이블 접근을 준 경우. 최근 7일 웨어하우스별 DBU와 정가 기준 금액
SELECT u.usage_metadata.warehouse_id, sum(u.usage_quantity) AS dbu,
       sum(u.usage_quantity * p.pricing.default) AS list_cost_usd
FROM system.billing.usage u
JOIN system.billing.list_prices p
  ON u.sku_name = p.sku_name AND u.usage_start_time >= p.price_start_time
 AND (p.price_end_time IS NULL OR u.usage_start_time < p.price_end_time)
WHERE u.usage_date >= current_date() - 7 AND u.usage_metadata.warehouse_id IS NOT NULL
GROUP BY 1 ORDER BY dbu DESC;
```

정가(list price)로 계산한 값은 계약 할인이 반영된 청구서와 다를 수 있고, 사용량은 몇 시간 늦게 반영됩니다. Free Edition은 계정 콘솔·계정 수준 API가 없어 시스템 테이블 권한을 직접 줄 수 없으므로, 이 쿼리가 실패하면 유료 작업 공간의 계정 관리자에게 요청합니다([Free Edition 제한](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations)).

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 데이터 건너뛰기는 통계가 있는 열만(기본 처음 32개 열) | `delta.dataSkippingNumIndexedCols` | 자주 거르는 열을 앞쪽에 두거나 `delta.dataSkippingStatsColumns` 지정 |
| 함수로 감싼 조건은 건너뛰기 어려움 | `WHERE substr(cust, 1, 2) = …`는 min·max와 비교 불가 | 원래 열 그대로 비교하도록 쿼리 작성 |
| 리퀴드 클러스터링과 파티셔닝·Z-order는 함께 못 씀 | 배치 방식이 충돌 | 새 테이블은 리퀴드, 기존 파티션 테이블은 이전 계획 |
| 클러스터링 키는 최대 4개 | 키가 많으면 효과 희석 | 거르는 빈도 높은 열 1~2개 |
| OPTIMIZE는 새 파일을 쓰는 작업(비용·커밋 발생) | 다시 쓰기 | 쓰기가 끝난 시간대에, 또는 예측 최적화에 맡김 |
| Photon on/off 비교는 지원 런타임에서만 | 로컬 Spark에는 Photon 없음 | 성능 수치는 Databricks 쿼리 프로필로. 정답이 같은지 먼저 |
| 예산 알림은 지출 상한이 아님 | 사용량 집계 지연 | 웨어하우스 최대 크기·자동 중지·작업 시간 제한을 같이 설정 |
| 1회 측정은 결론이 아님 | 캐시·시작 시간·동시 부하 | 같은 조건 반복 측정, 첫 실행(콜드)과 이후(웜) 분리 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 조건이 좁은데 모든 파일을 읽음 | 행이 섞여 있어 파일별 범위가 넓음 | 커밋 `add.stats`의 min·max(LAB 5-2), `dprof` |
| 쿼리 계획 시간이 김 | 파일 수가 수만 개 | `DESCRIBE DETAIL t`의 `numFiles` → `OPTIMIZE` |
| OPTIMIZE 뒤에도 그대로 | 클러스터링 키가 쿼리 조건과 다름 | `DESCRIBE DETAIL t`의 `clusteringColumns` |
| 두 번째 실행만 빠름 | 디스크 캐시·결과 캐시 | 쿼리 프로필의 캐시 적중 비율 |
| 비용이 예상보다 큼 | 유휴 시간, 시작 대기, 재시도 | `system.billing.usage`의 시간대별 사용량, 웨어하우스 자동 중지 설정 |
| 쿼리 프로필에 Photon 아닌 연산자 | Photon 미지원 함수·UDF | 연산자 이름 확인, 내장 함수로 바꾸기 |

## 확인 문제

1. LAB 5-2에서 `WHERE cust = 42`가 어떤 파일도 건너뛰지 못한 이유를 통계로 설명하세요.
2. 파티셔닝을 `cust`(값 1,000개)로 하면 어떤 문제가 생길 수 있고, 리퀴드 클러스터링은 왜 그 문제가 덜한가요?
3. LAB 5-4에서 Small이 2X-Small보다 싸지는 조건은 무엇이었나요?

<details><summary>답</summary>

1. 8개 파일 모두 `cust` 최솟값 0, 최댓값 999라서 42가 모든 파일의 범위 안에 들어갑니다. 통계만으로는 어느 파일에도 42가 없다고 말할 수 없습니다.
2. 값마다 폴더가 생겨 하루 배치마다 작은 파일이 수천 개 생기고, 키를 바꾸려면 테이블을 다시 써야 합니다. 리퀴드는 폴더를 나누지 않고 OPTIMIZE 때 목표 크기의 파일로 모으며 키도 바꿀 수 있습니다.
3. 유휴 시간을 줄였을 때입니다. 실행 시간 비용은 비슷하고, 큰 웨어하우스일수록 켜 둔 채 노는 시간의 비용이 커지므로 자동 중지가 짧으면 Small이 가장 쌉니다.

</details>

---

[← 04 수집과 스트리밍](04-ingestion-streaming.md) · [학습 순서](../learning-path.md) · [다음: 06 배포와 복구 →](06-delivery-recovery.md)
