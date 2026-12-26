# 04. Spark의 메모리가 부족하면 디스크에 무엇을 쓸까?

[← 03 셔플·조인](03-shuffle-joins.md) · [학습 순서](../learning-path.md) · [다음: 05 Structured Streaming →](05-structured-streaming.md)

정렬할 데이터는 똑같은데 Spark에 쓸 메모리를 줄이자 디스크에 쓰는 양이 늘었습니다. 아직 결과를 파일로 저장하라고 하지도 않았는데 무슨 일이 벌어진 걸까요?

한꺼번에 정렬할 공간이 모자라면 Spark는 중간 결과를 디스크에 잠시 적어 둡니다. 이 동작을 **스필**이라고 합니다. 정렬은 그대로 두고 메모리만 바꿔 어느 지표에 흔적이 남는지 확인해 봅니다. 이어서 처음부터 읽는 양을 줄일 수 있도록 파일을 어떻게 배치하면 좋을지도 비교합니다.

[용어 사전](../glossary.md) · [공식 문서: 튜닝(메모리 관리)](https://spark.apache.org/docs/4.3.0/tuning.html#memory-management-overview) · [Parquet 파일](https://spark.apache.org/docs/4.3.0/sql-data-sources-parquet.html) · [파일 소스 옵션](https://spark.apache.org/docs/4.3.0/sql-performance-tuning.html)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- 드라이버 메모리 설정에서 통합 메모리 크기를 계산하고 실측값과 맞춥니다.
- 같은 정렬을 512MB와 2GB에서 실행해 스필이 생기고 사라지는 것을 지표로 봅니다.
- 같은 데이터를 세 가지 파일 배치로 저장하고 날짜 필터가 읽는 파일·행 수를 비교합니다.
- 정렬해 쓴 Parquet에서 행 그룹 건너뛰기가 읽는 행을 줄이는 것과, 끄면 되돌아오는 것을 확인합니다.

<a id="sp07"></a>

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 예약 메모리(reserved) | 주방 통로 | 힙에서 먼저 빼 두는 300MB. Spark 내부 객체용 |
| 통합 메모리(unified memory) | 조리대 + 진열대 공용 공간 | (힙 − 300MB) × `spark.memory.fraction`(0.6). 실행과 저장이 경계를 움직이며 나눠 씀 |
| 실행 메모리(execution) | 조리대 | 정렬·해시 집계·조인 해시표·셔플 버퍼가 쓰는 공간 |
| 저장 메모리(storage) | 진열대 | 캐시 블록·broadcast 변수. `spark.memory.storageFraction`(0.5)까지는 실행 쪽이 빼앗지 못함 |
| 사용자 메모리(user) | 개인 사물함 | 나머지 40%. 사용자 자료구조·UDF 객체 |
| 스필(spill) | 조리대가 차면 재료를 바닥 상자로 | 정렬할 공간이 부족할 때 중간 결과를 디스크에 쓰고 나중에 다시 읽어 합치는 동작. 작업은 계속되지만 시간이 더 걸릴 수 있습니다. |
| 메모리 스필 · 디스크 스필 | 바닥으로 옮긴 양(원래 크기) · 상자에 담긴 양(압축) | UI의 Spill(Memory)는 메모리에서의 크기, Spill(Disk)는 직렬화·압축 후 파일 크기 |
| 메모리 오버헤드(overhead) | 주방 밖 창고 | 힙 밖에서 쓰는 메모리(스레드 스택, 직접 버퍼, Python worker). 컨테이너 한도 계산에 포함 |
| 디렉터리 파티션(partitionBy) | 날짜별 서랍 | `dt=2026-12-02/` 같은 폴더로 파일을 나눠 저장. 실행 파티션과 다른 개념 |
| 파티션 가지치기(partition pruning) | 필요한 서랍만 열기 | 폴더 이름 값으로 필터해 아예 그 폴더 파일을 열지 않음(`PartitionFilters`) |
| 행 그룹(row group) | 상자 안의 칸 | Parquet 파일 안의 행 묶음(기본 128MB). 열별 최솟값·최댓값 통계를 가짐 |
| 조건 내리기·행 그룹 건너뛰기 | 칸 라벨만 보고 넘기기 | 필터를 Parquet 리더에 넘겨(`PushedFilters`) 통계상 해당 없는 행 그룹을 건너뜀 |
| 열 가지치기(column pruning) | 필요한 열만 꺼내기 | 열 저장 형식이라 쓰는 열만 읽음(`ReadSchema`) |
| 작은 파일 문제 | 서랍마다 메모 한 장 | 파일이 많으면 열기·목록 조회·태스크 수가 늘어 같은 양을 읽어도 느려짐 |

## 2. 구조

**그림 4-1. 물리 구조: 실행기 JVM 힙과 디스크(512MB 예)**

```mermaid
flowchart TB
    subgraph CONT["실행기 컨테이너 한도 = 힙 + 메모리 오버헤드"]
        subgraph HEAP["JVM 힙 512MB (spark.executor.memory)"]
            RES["예약 300MB"]
            subgraph UNI["통합 메모리 (512-300)×0.6 = 127.2MB"]
                EXM["실행 메모리<br/>정렬 버퍼 · 해시 집계"]
                STM["저장 메모리<br/>캐시 블록 · broadcast"]
            end
            USR["사용자 메모리 84.8MB"]
        end
        OFF["힙 밖<br/>스레드 스택 · 직접 버퍼"]
        PYW["Python worker<br/>UDF 실행 시"]
    end
    SPILL[("spark.local.dir<br/>스필 파일 · 셔플 파일")]
    EXM -->|"넘치면 정렬 조각 쓰기"| SPILL
    EXM -.->|"저장 쪽 여유분 빌림"| STM
    STM -.->|"넘치면 디스크로 내림 (MEMORY_AND_DISK)"| SPILL
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class EXM,USR,OFF,PYW proc
    class STM,SPILL store
    class RES ctrl
```

| 영역 | 크기 공식(기본값) | 넘치면 |
| --- | --- | --- |
| 예약 | 300MB 고정 | — |
| 통합(실행 + 저장) | (힙 − 300MB) × 0.6 | 실행: 스필 / 저장: 디스크로 내리거나 버림 |
| 저장 보호 구간 | 통합 × 0.5 | 이 아래 캐시는 실행 메모리가 빼앗지 못함 |
| 사용자 | (힙 − 300MB) × 0.4 | `OutOfMemoryError` |
| 메모리 오버헤드 | max(힙 × 0.1, 384MB) | 컨테이너 한도 초과로 YARN·Kubernetes가 프로세스를 종료 |

**그림 4-2. 논리 구조: 파일 배치의 세 층과 최적화가 걸리는 곳**

```mermaid
flowchart LR
    TABLE["테이블 경로<br/>by_date/"] -->|"PartitionFilters: 폴더 건너뛰기"| DIR["디렉터리 파티션<br/>dt=2026-12-02/"]
    DIR -->|"1:N"| FILE[("Parquet 파일<br/>part-*.parquet")]
    FILE -->|"PushedFilters: 통계로 건너뛰기"| RG["행 그룹<br/>열별 min · max"]
    RG -->|"ReadSchema: 쓰는 열만"| COL["열 청크<br/>cust · amt · payload"]
    FILE -.->|"maxPartitionBytes 128MB 단위로 묶음"| SPLIT["실행 파티션<br/>= 읽기 태스크"]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class FILE store
```

디렉터리 파티션(폴더), Parquet 행 그룹(파일 안), 실행 파티션(태스크)은 서로 다른 단위입니다. 읽기 태스크 수는 폴더 수가 아니라 파일 크기를 `spark.sql.files.maxPartitionBytes`(128MB)와 파일 열기 비용 `openCostInBytes`(4MB)로 묶어 정해집니다.

## 3. 동작 흐름

### 3-1. 정렬이 스필하는 순서

**그림 4-3. 동작 흐름: 실행 메모리가 모자랄 때의 정렬**

```mermaid
sequenceDiagram
    autonumber
    participant T as 정렬 태스크
    participant M as 메모리 관리자 (UnifiedMemoryManager)
    participant D as 로컬 디스크
    T->>M: 페이지 요청 (정렬 버퍼)
    M-->>T: 허용 (실행 메모리 여유)
    loop 행을 계속 넣는 동안
        T->>M: 추가 페이지 요청
        alt 여유 있음 또는 저장 쪽에서 빌림
            M-->>T: 허용
        else 부족
            M-->>T: 거절
            T->>T: 지금까지 모은 행 정렬
            T->>D: 정렬 조각 파일 쓰기 (스필)
            T->>M: 메모리 반환 후 다시 요청
        end
    end
    T->>D: 조각 파일들을 병합하며 읽기
    T-->>T: 정렬된 출력
```

<a id="sp08"></a>

### 3-2. Parquet 읽기에서 줄어드는 순서

**그림 4-4. 동작 흐름: 날짜 필터 쿼리의 파일 읽기**

```mermaid
sequenceDiagram
    autonumber
    participant D as 드라이버 (FileSourceScanExec)
    participant L as 파일 목록 (InMemoryFileIndex)
    participant T as 읽기 태스크
    participant P as Parquet 리더
    D->>L: 테이블 경로 목록
    L-->>D: 폴더·파일 목록 (dt=... 값 포함)
    D->>D: PartitionFilters로 폴더 제외
    D->>T: 남은 파일을 128MB 단위로 묶어 태스크 배정
    T->>P: 파일 열기 + 푸터(행 그룹 통계) 읽기
    P->>P: PushedFilters로 해당 없는 행 그룹 건너뛰기
    P-->>T: ReadSchema 열만 열 단위 배치로
    T->>T: 남은 행에 필터 다시 적용 (정확성)
```

마지막 단계가 중요합니다. 행 그룹 건너뛰기는 "이 묶음에는 확실히 없다"만 판단하므로, 읽은 행에는 필터를 다시 적용합니다. `PushedFilters`가 보인다고 해서 조건에 맞는 행만 디스크에서 읽었다는 뜻은 아닙니다.

## 4. 기능 한눈에

| 하고 싶은 것 | API·설정 |
| --- | --- |
| 실행기·드라이버 메모리 | `spark.executor.memory`, `spark.driver.memory`(JVM 시작 전에만 적용) |
| 통합 메모리 비율 | `spark.memory.fraction`(0.6), `spark.memory.storageFraction`(0.5) |
| 힙 밖 여유 | `spark.executor.memoryOverhead`(기본 max(10%, 384MB)) |
| 스필·셔플 위치 | `spark.local.dir`(여러 디스크면 쉼표로) |
| 스필 지표 | 스테이지의 `memoryBytesSpilled`, `diskBytesSpilled`(UI, REST `/stages`) |
| 날짜별 폴더로 쓰기 | `df.write.partitionBy("dt").parquet(path)` |
| 행 그룹 크기 | `.option("parquet.block.size", 바이트)`(기본 128MB) |
| 조건 내리기 켜기·끄기 | `spark.sql.parquet.filterPushdown`(기본 true) |
| 파일당 최대 행 | `.option("maxRecordsPerFile", N)` |
| 계획의 파일 필터 확인 | `explain("formatted")`의 `PartitionFilters`, `PushedFilters`, `ReadSchema` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　실행 메모리와 데이터 크기 → 메모리 밖으로 내보낸 데이터 양

1. **Skydive에 요청** “이 실습에서 ‘실행 메모리와 데이터 크기’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 4-1. 통합 메모리 크기 계산과 실측’입니다.
3. **결과 확인** **메모리 밖으로 내보낸 데이터 양**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 실행기 힙이 4GB일 때 기본 설정의 통합 메모리는 약 몇 MB인가요?

실행기 계획 · 출력 대조 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-job.md#lab-0-1-환경-준비)의 터미널에서 시작합니다. `spark.driver.memory`는 JVM이 뜰 때 정해지므로 메모리를 바꾸는 LAB은 블록마다 새 JVM으로 실행합니다.

### LAB 4-1. 통합 메모리 크기 계산과 실측

```bash
for mem in 512m 1g 2g; do
LAB_MEM=$mem spy <<'PY'
import os
from lab_session import session, _rest
mem = os.environ["LAB_MEM"]
spark = session(ui=True, conf={"spark.driver.memory": mem})
heap = spark.sparkContext._jvm.java.lang.Runtime.getRuntime().maxMemory() / 2**20
unified = _rest(spark, "/executors")[0]["maxMemory"] / 2**20
print(f"{mem:5s} 힙 {heap:.0f}MiB → 계산 ({heap:.0f}-300)×0.6 = {(heap - 300) * 0.6:.1f} | 실측 통합 메모리 {unified:.1f}MiB")
PY
done
```

예상 출력:

<!-- lab: expect -->
```text
512m  힙 512MiB → 계산 (512-300)×0.6 = 127.2 | 실측 통합 메모리 127.2MiB
1g    힙 1024MiB → 계산 (1024-300)×0.6 = 434.4 | 실측 통합 메모리 434.4MiB
2g    힙 2048MiB → 계산 (2048-300)×0.6 = 1048.8 | 실측 통합 메모리 1048.8MiB
```

REST `/executors`의 `maxMemory`가 통합 메모리(실행 + 저장)입니다. 512MB 힙에서 실제로 정렬·캐시에 쓸 수 있는 것은 127MB뿐입니다. "입력 1GB면 메모리 1GB면 된다"가 틀린 첫 번째 이유입니다.

### LAB 4-2. 같은 정렬, 512MB에서는 스필

300만 행(행마다 100바이트 문자열)을 정렬합니다. 결과는 버리고(`noop`) 실행만 시킵니다.

```bash
for mem in 512m 2g; do
LAB_MEM=$mem spy <<'PY'
import os
from pyspark.sql import functions as F
from lab_session import session, stage_rows
mem = os.environ["LAB_MEM"]
spark = session(ui=True, conf={"spark.driver.memory": mem, "spark.sql.shuffle.partitions": "4",
                               "spark.sql.adaptive.enabled": "false"})
df = spark.range(3_000_000).select((F.rand(7) * 1e9).cast("long").alias("k"), F.repeat(F.lit("x"), 100).alias("pad"))
df.sort("k").write.format("noop").mode("overwrite").save()
s = stage_rows(spark)
print(f"{mem:4s} 스테이지별 태스크 {[x['tasks'] for x in s]}, 스필(메모리) {sum(x['spill_mem'] for x in s) >> 20} MiB, 스필(디스크) {sum(x['spill_disk'] for x in s) >> 20} MiB")
PY
done
```

예상 출력:

<!-- lab: expect -->
```text
512m 스테이지별 태스크 [2, 2, 4], 스필(메모리) 321 MiB, 스필(디스크) 29 MiB
2g   스테이지별 태스크 [2, 2, 4], 스필(메모리) 0 MiB, 스필(디스크) 0 MiB
```

- 스테이지가 3개인 이유: `sort`는 범위 분할(range partitioning)을 하므로 먼저 표본을 뽑아 경계를 정하는 스테이지가 하나 더 있습니다.
- 512MB에서는 정렬 스테이지가 메모리 기준 수백 MiB를 스필했고, 디스크에는 압축돼 수십 MiB가 쓰였습니다. 2GB에서는 0입니다. 둘 다 **성공**했습니다. 스필은 실패가 아니라 디스크 I/O만큼 느려지는 완충 장치라서, 0을 목표로 하기보다 시간과 디스크 여유를 함께 봅니다.

### LAB 4-3. 캐시는 메모리에 얼마를 차지하나

```bash
spy <<'PY'
import os
from pyspark.sql import functions as F
from lab_session import session, workdir
d = workdir("l04c")
spark = session()
spark.range(1_000_000).select((F.col("id") % 1000).alias("cust"), (F.col("id") % 97).alias("amt"),
    F.sha2(F.col("id").cast("string"), 256).alias("payload")).write.parquet(str(d / "t"))
size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(d / "t") for f in fs if f.endswith(".parquet"))
t = spark.read.parquet(str(d / "t")).cache()
t.count()
info = spark.sparkContext._jsc.sc().getRDDStorageInfo()[0]
print(f"Parquet 파일 {size >> 20} MiB | 캐시 메모리 {info.memSize() >> 20} MiB, 디스크 {info.diskSize() >> 20} MiB | {info.storageLevel().description()}")
PY
```

예상 출력:

<!-- lab: expect -->
```text
Parquet 파일 63 MiB | 캐시 메모리 66 MiB, 디스크 0 MiB | Disk Memory Deserialized 1x Replicated
```

DataFrame `cache()`의 기본 저장 수준은 `MEMORY_AND_DISK`(표시: Disk Memory Deserialized)이고 메모리에는 열 단위 압축 형식으로 올라갑니다. 이 데이터는 무작위 해시 문자열이라 압축이 거의 안 돼 파일과 캐시 크기가 비슷합니다. 반복이 많은 데이터는 둘의 비율이 크게 달라지니 Storage 탭에서 실측합니다.

### LAB 4-4. 같은 데이터, 세 가지 파일 배치

40만 행(날짜 4개, 64바이트 payload)을 ① 파일 2개 평면, ② 날짜 폴더마다 파일 1개, ③ 날짜 폴더마다 작은 파일 64개로 씁니다.

```bash
spy <<'PY'
import os
from pyspark.sql import functions as F
from lab_session import session, workdir, sql_metrics, _rest
d = workdir("l04")
spark = session(ui=True)
src = spark.range(400_000).select(
    F.date_add(F.lit("2026-12-01").cast("date"), (F.col("id") % 4).cast("int")).alias("dt"),
    (F.col("id") % 1000).alias("cust"), (F.col("id") % 97).alias("amt"),
    F.sha2(F.col("id").cast("string"), 256).alias("payload"))
src.coalesce(2).write.parquet(str(d / "flat"))
src.repartition(4, "dt").write.partitionBy("dt").parquet(str(d / "by_date"))
src.repartition(64).write.partitionBy("dt").parquet(str(d / "tiny"))
def rows_read():
    e = max(_rest(spark, "/sql"), key=lambda e: e["id"])
    jobs = {j["jobId"]: j for j in _rest(spark, "/jobs")}
    st = {s["stageId"]: s for s in _rest(spark, "/stages")}
    return sum(st[i].get("inputRecords", 0) for jid in e["successJobIds"] for i in jobs[jid]["stageIds"] if i in st)
for name in ["flat", "by_date", "tiny"]:
    files = [os.path.join(r, f) for r, _, fs in os.walk(d / name) for f in fs if f.endswith(".parquet")]
    total = spark.read.parquet(str(d / name)).where("dt = DATE'2026-12-02'").agg(F.sum("amt")).first()[0]
    read = dict(sql_metrics(spark, ("number of files read",), ops=("Scan parquet",)))["Scan parquet"]
    print(f"{name:8s} 파일 {len(files):3d}개 {sum(map(os.path.getsize, files)) >> 20}MiB | dt=12-02 합 {total} | 읽은 파일 {read['number of files read']:>2s}개, 읽은 행 {rows_read()}")
PY
```

예상 출력:

<!-- lab: expect -->
```text
flat     파일   2개 25MiB | dt=12-02 합 4799762 | 읽은 파일  2개, 읽은 행 400000
by_date  파일   4개 25MiB | dt=12-02 합 4799762 | 읽은 파일  1개, 읽은 행 100000
tiny     파일 256개 26MiB | dt=12-02 합 4799762 | 읽은 파일 64개, 읽은 행 100000
```

- 세 배치 모두 합계가 같습니다(정답 동등성부터 확인).
- 평면 배치는 날짜 필터가 있어도 파일 2개의 **40만 행 전부**를 읽은 뒤 거릅니다. 날짜 폴더 배치는 폴더 하나의 파일 1개, 10만 행만 읽습니다(파티션 가지치기).
- 작은 파일 배치도 10만 행만 읽지만 파일을 64개 엽니다. 같은 데이터인데 전체 크기가 커진 것은 파일마다 붙는 푸터·통계·압축 효율 손실 때문입니다. 클라우드 객체 저장소에서는 파일 하나 여는 비용이 훨씬 커서 이 차이가 시간으로 드러납니다.

### LAB 4-5. 행 그룹 건너뛰기와 열 가지치기

평면 배치를 날짜순으로 정렬해 다시 쓰되 행 그룹을 1MB로 작게 만듭니다.

```bash
spy <<'PY'
import re
from pyspark.sql import functions as F
from lab_session import session, workdir, plan_text, _rest
d = workdir("l04", fresh=False)
spark = session(ui=True)
spark.read.parquet(str(d / "flat")).coalesce(2).sortWithinPartitions("dt") \
     .write.option("parquet.block.size", 1024 * 1024).mode("overwrite").parquet(str(d / "sorted"))
def rows_read():
    e = max(_rest(spark, "/sql"), key=lambda e: e["id"])
    jobs = {j["jobId"]: j for j in _rest(spark, "/jobs")}
    st = {s["stageId"]: s for s in _rest(spark, "/stages")}
    return sum(st[i].get("inputRecords", 0) for jid in e["successJobIds"] for i in jobs[jid]["stageIds"] if i in st)
for name, pushdown in [("flat", "true"), ("sorted", "true"), ("sorted", "false")]:
    spark.conf.set("spark.sql.parquet.filterPushdown", pushdown)
    q = spark.read.parquet(str(d / name)).where("dt = DATE'2026-12-02'").agg(F.sum("amt"))
    print(f"{name:6s} pushdown={pushdown:5s} 합 {q.first()[0]} 읽은 행 {rows_read()}")
spark.conf.set("spark.sql.parquet.filterPushdown", "true")
q = spark.read.parquet(str(d / "by_date")).where("dt = DATE'2026-12-02' AND cust = 7").select("amt")
for line in plan_text(q, "formatted").splitlines():
    if line.startswith(("PartitionFilters", "PushedFilters", "ReadSchema")):
        print(re.sub(r"#\d+", "", line))
PY
```

예상 출력:

<!-- lab: expect -->
```text
flat   pushdown=true  합 4799762 읽은 행 400000
sorted pushdown=true  합 4799762 읽은 행 119140
sorted pushdown=false 합 4799762 읽은 행 400000
PartitionFilters: [isnotnull(dt), (dt = 2026-12-02)]
PushedFilters: [IsNotNull(cust), EqualTo(cust,7)]
ReadSchema: struct<cust:bigint,amt:bigint>
```

- 섞인 평면 파일은 모든 행 그룹에 네 날짜가 다 있어 통계로 건너뛸 수 없습니다(40만 행).
- 날짜순으로 정렬해 쓰면 행 그룹마다 날짜 범위가 좁아져, 통계상 12-02가 없는 행 그룹을 건너뛰고 약 12만 행만 읽습니다. 조건 내리기를 끄면 다시 40만 행입니다.
- 마지막 세 줄: 폴더 값 조건은 `PartitionFilters`, 파일 안 열 조건은 `PushedFilters`로 갈리고, `ReadSchema`에는 쓰는 열(`cust`, `amt`)만 있습니다. 64바이트 `payload` 열은 읽지 않습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 힙 설정 ≠ 프로세스 메모리 | 힙 밖(오버헤드)·Python worker·Arrow 버퍼는 별도 | 컨테이너 한도 = 힙 + `memoryOverhead`(기본 max(10%, 384MB)) + Python 메모리 |
| 작은 힙에서 통합 메모리가 급격히 작아짐 | 예약 300MB를 먼저 뺌 | 실행기 힙은 최소 수 GB, 코어당 메모리로 계산 |
| 동시 태스크가 실행 메모리를 나눠 씀 | 태스크 N개면 각자 1/N ~ 1/(2N)을 보장받음 | 코어 수(동시 태스크)를 늘리면 태스크당 메모리는 줄어듦 |
| 스필은 실패가 아니지만 느림 | 정렬 조각을 디스크에 쓰고 다시 병합 | 파티션을 늘려 태스크당 데이터를 줄이거나 메모리 증가, 빠른 로컬 디스크 |
| 드라이버로 모으면 드라이버 메모리 | `collect`·`toPandas`·broadcast 준비는 드라이버에서 | `spark.driver.maxResultSize`(기본 1g), 큰 결과는 파일로 |
| 폴더 파티션 키의 값 종류가 많으면 폴더 폭증 | 고객 ID 같은 키로 `partitionBy`하면 수만 폴더·작은 파일 | 날짜처럼 값 종류가 적고 필터에 자주 쓰는 열만 |
| 행 그룹 건너뛰기는 데이터 정렬에 달림 | 통계(min·max)가 넓으면 아무것도 못 건너뜀 | 자주 거르는 열로 정렬해 쓰기(`sortWithinPartitions`), Z-order는 테이블 형식 기능 |
| `coalesce(1)`로 파일 수를 줄이면 쓰기 태스크 1개 | 셔플 없이 파티션을 합쳐 앞 단계까지 병렬성이 사라짐 | `repartition(n)`으로 셔플 후 쓰기, 또는 테이블 형식의 컴팩션 |
| 문자열 날짜 열 | 비교가 사전순이 되고 통계·형 변환이 섞임 | `DATE`·`TIMESTAMP` 타입으로 저장 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `java.lang.OutOfMemoryError: Java heap space` | 사용자 메모리 초과, 큰 broadcast, 드라이버 수집 | 어느 JVM인지(드라이버·실행기) 로그 확인, `collect` 위치 |
| 컨테이너가 exit 137로 종료 | 힙 밖 메모리 포함 컨테이너 한도 초과 | `memoryOverhead`, Python worker RSS |
| 스테이지가 느리고 Spill(Disk)이 큼 | 실행 메모리 부족 | REST `/stages`의 `diskBytesSpilled`, 파티션 수 |
| `Total size of serialized results ... is bigger than spark.driver.maxResultSize` | 드라이버로 너무 많이 수집 | 결과를 파일로 쓰기, 집계 후 수집 |
| 날짜 필터인데 전체 파일을 읽음 | 폴더 파티션 없음·필터 열 타입 불일치 | `explain("formatted")`의 `PartitionFilters`가 비었는지 |
| 같은 양인데 읽기가 느림 | 작은 파일이 많음 | Scan 지표 `number of files read`, 파일 수 |

## 확인 문제

1. 실행기 힙이 4GB일 때 기본 설정의 통합 메모리는 약 몇 MB인가요?
2. LAB 4-2에서 512MB 실행이 스필했는데도 작업이 성공한 이유는?
3. `PushedFilters: [EqualTo(cust,7)]`가 계획에 보입니다. 디스크에서 `cust = 7`인 행만 읽었다고 말할 수 있나요?
4. 고객 ID(100만 종류)로 `partitionBy`하면 어떤 일이 생기나요?

<details><summary>답 보기</summary>

1. (4096 − 300) × 0.6 ≈ 2,278MB입니다.
2. 스필은 실행 메모리가 모자랄 때 정렬 조각을 디스크에 쓰고 나중에 병합하는 정상 동작입니다. 느려질 뿐 실패하지 않습니다.
3. 아닙니다. 행 그룹 통계상 7이 확실히 없는 묶음만 건너뛰고, 읽은 묶음의 행에는 필터를 다시 적용합니다.
4. 폴더가 100만 개 생기고 폴더마다 작은 파일이 생겨 목록 조회·파일 열기 비용이 폭증합니다. 값 종류가 적은 열(날짜)만 폴더 파티션으로 씁니다.

</details>

---

[← 03 셔플·조인](03-shuffle-joins.md) · [학습 순서](../learning-path.md) · [다음: 05 Structured Streaming →](05-structured-streaming.md)
