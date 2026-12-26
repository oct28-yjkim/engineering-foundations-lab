# 05. Structured Streaming — 재시작했더니 주문이 두 번 기록됐다

[← 04 메모리·I/O](04-memory-io.md) · [학습 순서](../learning-path.md) · [다음: 06 운영·배포 →](06-operations.md)

주문을 모아 장부에 적은 직후 프로그램이 멈췄습니다. ‘여기까지 처리했다’는 기록을 남기기 직전이었습니다. 다시 시작한 프로그램은 마지막 주문을 또 적을까요?

계속 들어오는 주문을 짧은 묶음으로 나눠 처리하는 Spark의 **Structured Streaming**은 어디까지 처리했는지 파일로 남깁니다. 이 기록을 체크포인트라고 합니다. 실습에서는 같은 묶음이 다시 도착할 때마다 장부 끝에 덧붙인 경우와 묶음 번호별로 파일을 덮어쓴 경우를 비교합니다. 재시작에 성공해도 장부를 다시 확인해야 하는 이유가 보입니다.

[용어 사전](../glossary.md) · [공식 문서: Structured Streaming 가이드](https://spark.apache.org/docs/4.3.0/streaming/index.html) · [워터마크·상태](https://spark.apache.org/docs/4.3.0/streaming/apis-on-dataframes-and-datasets.html) · [장애 복구 의미](https://spark.apache.org/docs/4.3.0/streaming/apis-on-dataframes-and-datasets.html#recovering-from-failures-with-checkpointing)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- 10분 윈도·5분 워터마크 집계에서 늦은 이벤트가 **포함되는 경우와 버려지는 경우**를 진행 지표로 확인합니다.
- 체크포인트 폴더의 `offsets`·`commits`·`state`·`sources`가 각각 무엇을 기록하는지 봅니다.
- 같은 쿼리를 append·update·complete 모드로 실행해 배치마다 무엇이 출력되는지 비교합니다.
- `foreachBatch`가 커밋 전에 실패하면 재시작 때 같은 배치를 다시 실행해 중복을 만드는 것과, 배치 ID로 멱등하게 쓰면 막히는 것을 확인합니다.

<a id="sp09"></a>

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 마이크로 배치(micro-batch) | 택배를 일정 간격으로 모아 배송 | 새로 도착한 데이터만 작은 배치 작업으로 실행하는 방식(기본 실행 모드) |
| 트리거(trigger) | 배송 출발 규칙 | 배치를 언제 시작할지. 기본(앞 배치 끝나면 바로), `processingTime="10 seconds"`, `availableNow=True`(지금 있는 것만 처리하고 종료) |
| 소스 · 싱크(source · sink) | 입고처 · 출고처 | 읽는 곳(파일·Kafka)과 쓰는 곳(파일·Kafka·`foreachBatch`) |
| 오프셋(offset) | 송장 번호 | 소스에서 어디까지 읽었는지. 파일 소스는 파일 목록 번호, Kafka는 파티션별 오프셋 |
| 체크포인트(checkpoint) | 배송 장부 | 어디까지 읽고 처리했는지, 어떤 중간 결과가 남았는지 저장해 재시작할 때 이어서 처리할 수 있게 하는 폴더 |
| 오프셋 로그 · 커밋 로그 | 출발 기록 · 도착 기록 | 배치 N을 **시작하기 전** `offsets/N`, **끝낸 뒤** `commits/N`을 씀. 커밋이 없으면 재시작 때 N을 다시 실행 |
| 이벤트 시간(event time) | 물건이 만들어진 시각 | 데이터 안의 시각 열. 도착 시각(처리 시간)과 다름 |
| 워터마크(watermark) | "이보다 오래된 건 이제 안 받음" 선 | 관측한 최대 이벤트 시간 − 지연 허용. 배치가 끝난 뒤 다음 배치에 적용 |
| 상태(state) · 상태 저장소 | 집계 중간 장부 | 윈도별 합계처럼 배치를 넘어 유지할 값. 기본 HDFS 기반 저장소(메모리 + 체크포인트 파일), 대안 RocksDB |
| 출력 모드(output mode) | 보고서 형식 | append: 확정된 행만 한 번 / update: 바뀐 행만 / complete: 전체 결과 매번 |
| 데이터 없는 배치(no-data batch) | 빈 트럭이지만 장부 정리 출발 | 새 데이터가 없어도 워터마크가 움직이면 상태 정리·윈도 확정을 위해 도는 배치 |
| `foreachBatch` | 배치마다 직접 출고 | 배치 결과 DataFrame과 배치 ID를 받아 사용자 코드로 아무 곳에나 씀. 재실행될 수 있음 |
| 멱등(idempotent) | 같은 송장은 한 번만 접수 | 같은 배치를 두 번 써도 결과가 한 번 쓴 것과 같은 성질 |

## 2. 구조

**그림 5-1. 물리 구조: 스트리밍 쿼리가 쓰는 프로세스와 저장 위치**

```mermaid
flowchart TB
    subgraph JVM["드라이버 JVM"]
        MB["MicroBatchExecution 스레드<br/>배치 루프"]
        EXE["실행기 태스크<br/>읽기 · 집계 · 쓰기"]
        SS["상태 저장소 (HDFSBackedStateStore)<br/>파티션별 메모리 맵"]
    end
    IN[("입력 폴더<br/>l05/in/*.json")]
    subgraph CK["체크포인트 폴더 l05/ckpt"]
        OFF[("offsets/N")]
        COM[("commits/N")]
        SRC[("sources/0/N<br/>처리한 파일 목록")]
        ST[("state/0/파티션/N.delta")]
    end
    OUT[("출력 폴더<br/>Parquet + _spark_metadata")]
    MB -->|"1 새 파일 목록 조회"| IN
    MB -->|"2 배치 계획 기록"| OFF
    MB -->|"3 배치 실행"| EXE
    EXE -->|"읽기"| IN
    EXE -->|"상태 갱신"| SS
    SS -->|"버전 파일 쓰기"| ST
    EXE -->|"결과 쓰기"| OUT
    MB -->|"4 완료 기록"| COM
    MB -.->|"파일 목록 기록"| SRC
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class EXE,SS proc
    class IN,OFF,COM,SRC,ST,OUT store
    class MB ctrl
```

| 저장 위치 | 내용 | 지우면 |
| --- | --- | --- |
| `offsets/N` | 배치 N이 처리할 소스 범위 + 워터마크 + 쿼리 설정 | 어디까지 읽었는지 잃음 |
| `commits/N` | 배치 N 완료 표시 | 마지막 배치를 다시 실행 |
| `sources/0/` | 파일 소스가 처리한 파일 목록 | 같은 파일을 다시 읽음 |
| `state/` | 윈도·키별 상태의 버전 파일 | 집계가 처음부터 다시 쌓임 |
| `metadata` | 쿼리 ID | 다른 쿼리로 취급 |
| 출력의 `_spark_metadata` | 파일 싱크가 커밋한 파일 목록 | 읽는 쪽이 반쯤 쓴 파일까지 볼 수 있음 |

**그림 5-2. 논리 구조: 이벤트 → 윈도 상태 → 출력**

```mermaid
flowchart LR
    EV["이벤트<br/>id · ts · amount"] -->|"ts로 윈도 배정"| WIN["윈도 [00:00, 00:10)"]
    EV -.->|"최대 ts 갱신"| WM["워터마크<br/>최대 ts − 5분"]
    WIN -->|"합계 갱신"| STATE[("상태<br/>윈도별 total · n")]
    WM -.->|"윈도 끝 ≤ 워터마크면 확정"| STATE
    STATE -->|"append: 확정 시 1번"| OUT["싱크"]
    STATE -->|"update: 바뀔 때마다"| OUT
    WM -.->|"윈도 끝 ≤ 워터마크인 늦은 행은 버림"| DROP["버린 행 수<br/>numRowsDropped<br/>ByWatermark"]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class STATE store
    class WM ctrl
```

## 3. 동작 흐름

### 3-1. 마이크로 배치 한 번

**그림 5-3. 동작 흐름: 배치 N의 기록 순서**

```mermaid
sequenceDiagram
    autonumber
    participant M as MicroBatchExecution
    participant S as 소스 (파일)
    participant C as 체크포인트
    participant E as 실행기
    participant K as 싱크
    M->>S: 새 데이터 있나? (최신 오프셋)
    M->>C: offsets/N 쓰기 (범위 + 워터마크)
    M->>E: 배치 N 실행 (상태 버전 N 읽기)
    E->>C: state 버전 N+1 쓰기
    E->>K: 결과 쓰기 (배치 ID N)
    M->>C: commits/N 쓰기
    M->>M: 최대 이벤트 시간으로 다음 워터마크 계산
    Note over M: 워터마크가 바뀌면 새 데이터 없이도 배치 N+1 실행
```

### 3-2. 워터마크로 포함·버림이 갈리는 기준

LAB 5-1의 이벤트(10분 윈도, 지연 허용 5분)입니다.

| 배치 | 들어온 이벤트 | 시작 시 워터마크 | 결과 |
| --- | --- | --- | --- |
| 0 | e1 00:01, e2 00:07, e3 00:12 | 0(없음) | 모두 상태에 들어감. 최대 00:12 → 다음 워터마크 00:07 |
| 2 | e4 00:04 (늦게 도착) | 00:07 | 00:04 < 00:07이지만 **윈도 [00:00,00:10)의 끝 00:10이 워터마크보다 뒤라 포함** |
| 3 | e5 00:21 | 00:07 | 최대 00:21 → 다음 워터마크 00:16 |
| 4 | (없음, 데이터 없는 배치) | 00:16 | 윈도 끝 00:10 ≤ 00:16 → [00:00,00:10) 합계 70 확정·출력, 상태에서 제거 |
| 5 | e6 00:08 (아주 늦음) | 00:16 | 윈도 [00:00,00:10)은 이미 닫힘 → **버림**(dropped 1) |

워터마크는 "지연 허용보다 덜 늦은 데이터는 반드시 받는다"만 보장합니다. 더 늦은 데이터가 **반드시 버려진다**는 보장은 아닙니다(e4처럼 윈도가 아직 열려 있으면 들어감).

<a id="sp10"></a>

### 3-3. foreachBatch와 재실행

**그림 5-4. 동작 흐름: 싱크 쓰기 후 커밋 전에 죽으면**

```mermaid
sequenceDiagram
    autonumber
    participant M as MicroBatchExecution
    participant C as 체크포인트
    participant F as foreachBatch 함수
    participant X as 외부 저장소
    M->>C: offsets/1
    M->>F: 배치 1 (o3)
    F->>X: o3 추가
    F--xM: 예외 (커밋 전 장애)
    Note over C: commits/1 없음
    M->>C: 재시작: offsets/1 있음, commits/1 없음
    M->>F: 배치 1 다시 (같은 o3, 같은 배치 ID)
    alt 덧붙이기 싱크
        F->>X: o3 또 추가 → 중복
    else 배치 ID로 덮어쓰기
        F->>X: batch-1 자리 덮어씀 → 한 번
    end
    M->>C: commits/1
```

## 4. 기능 한눈에

| 하고 싶은 것 | API |
| --- | --- |
| 파일 스트림 읽기 | `spark.readStream.schema(s).json(dir)` (스트림은 스키마 지정 필수) |
| 윈도 집계 | `groupBy(F.window("ts", "10 minutes")).agg(...)` |
| 늦은 데이터 한도 | `.withWatermark("ts", "5 minutes")` |
| 출력 모드 | `.outputMode("append")`, `"update"`, `"complete"` |
| 배치마다 사용자 코드 | `.foreachBatch(lambda df, batch_id: ...)` |
| 지금 있는 것만 처리 후 종료 | `.trigger(availableNow=True)` |
| 진행 지표 | `query.lastProgress`, `query.recentProgress` (`eventTime.watermark`, `stateOperators`) |
| 상태 저장소 바꾸기 | `spark.sql.streaming.stateStore.providerClass`(RocksDB 제공자) |
| 체크포인트 상태 읽기 | `spark.read.format("statestore").load(ckpt)` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　입력 시각과 워터마크 → 배치마다 남은 상태와 늦게 온 행

1. **Skydive에 요청** “이 실습에서 ‘입력 시각과 워터마크’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 5-1. 워터마크: 늦은 이벤트의 포함과 버림’입니다.
3. **결과 확인** **배치마다 남은 상태와 늦게 온 행**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** LAB 5-1에서 e4(00:04)는 워터마크(00:07)보다 이른데 왜 집계에 포함됐나요?

실행기 계획 · 출력 대조 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-job.md#lab-0-1-환경-준비)의 터미널에서 시작합니다. 모든 LAB은 `trigger(availableNow=True)`로 "지금 있는 파일만 처리하고 종료"를 반복해 배치 경계를 고정합니다. 같은 체크포인트로 다시 시작할 때마다 앞 배치에서 이어 갑니다.

### LAB 5-1. 워터마크: 늦은 이벤트의 포함과 버림

```bash
spy <<'PY'
import json
from pyspark.sql import functions as F
from lab_session import session, workdir
d = workdir("l05"); (d / "in").mkdir()
spark = session(conf={"spark.sql.shuffle.partitions": "2"})
def put(n, rows):
    (d / "in" / f"part-{n}.json").write_text("".join(
        json.dumps({"id": i, "ts": f"2026-12-06T00:{m}:00Z", "amount": a}) + "\n" for i, m, a in rows))
def run():
    agg = (spark.readStream.schema("id STRING, ts TIMESTAMP, amount INT").json(str(d / "in"))
           .withWatermark("ts", "5 minutes").groupBy(F.window("ts", "10 minutes"))
           .agg(F.sum("amount").alias("total"), F.count("*").alias("n"))
           .select(F.date_format("window.start", "HH:mm").alias("start"), "total", "n"))
    q = (agg.writeStream.outputMode("append").format("parquet").option("path", str(d / "out"))
         .option("checkpointLocation", str(d / "ckpt")).trigger(availableNow=True).start())
    q.awaitTermination()
    for p in q.recentProgress:
        so = p["stateOperators"][0]
        wm = p["eventTime"].get("watermark", "")[11:16]
        print(f"  배치 {p['batchId']}: 입력 {p['numInputRows']}행, 워터마크 {wm}, 상태 윈도 {so['numRowsTotal']}개, 버림 {so['numRowsDroppedByWatermark']}")
    out = sorted(tuple(r) for r in spark.read.parquet(str(d / "out")).collect()) if (d / "out" / "_spark_metadata").exists() else []
    print("  출력:", out)
for n, rows, label in [(1, [("e1", "01", 10), ("e2", "07", 20), ("e3", "12", 30)], "e1 00:01, e2 00:07, e3 00:12"),
                       (2, [("e4", "04", 40)], "e4 00:04 (늦게 도착)"),
                       (3, [("e5", "21", 50)], "e5 00:21"),
                       (4, [("e6", "08", 60)], "e6 00:08 (아주 늦음)")]:
    print("+", label); put(n, rows); run()
PY
```

예상 출력:

<!-- lab: expect -->
```text
+ e1 00:01, e2 00:07, e3 00:12
  배치 0: 입력 3행, 워터마크 00:00, 상태 윈도 2개, 버림 0
  배치 1: 입력 0행, 워터마크 00:07, 상태 윈도 2개, 버림 0
  출력: []
+ e4 00:04 (늦게 도착)
  배치 2: 입력 1행, 워터마크 00:07, 상태 윈도 2개, 버림 0
  출력: []
+ e5 00:21
  배치 3: 입력 1행, 워터마크 00:07, 상태 윈도 3개, 버림 0
  배치 4: 입력 0행, 워터마크 00:16, 상태 윈도 2개, 버림 0
  출력: [('00:00', 70, 3)]
+ e6 00:08 (아주 늦음)
  배치 5: 입력 1행, 워터마크 00:16, 상태 윈도 2개, 버림 1
  출력: [('00:00', 70, 3)]
```

- 첫 실행은 배치 0(데이터)과 배치 1(데이터 없음, 워터마크 00:07로 이동)을 돌았습니다. 윈도 끝 00:10이 워터마크보다 뒤라 아직 출력이 없습니다.
- e4(00:04)는 워터마크 00:07보다 이르지만 버려지지 않았습니다(버림 0). 윈도 [00:00,00:10)이 아직 열려 있기 때문입니다.
- e5(00:21)로 워터마크가 00:16이 되자 데이터 없는 배치 4가 [00:00,00:10) 합계 70(e1+e2+e4, 3건)을 확정·출력했습니다. append 모드는 이렇게 **확정된 윈도만 한 번** 씁니다.
- e6(00:08)은 이미 닫힌 윈도라 버려졌습니다(버림 1). 출력은 그대로입니다.

### LAB 5-2. 체크포인트 안 들여다보기

```bash
spy <<'PY'
import json, os
from lab_session import workdir
ck = workdir("l05", fresh=False) / "ckpt"
for sub in ["offsets", "commits", "sources/0"]:
    print(f"{sub:10s}", sorted(int(f) for f in os.listdir(ck / sub) if f.isdigit()))
lines = (ck / "offsets" / "4").read_text().splitlines()
meta = json.loads(lines[1])
print("offsets/4 첫 줄:", lines[0], "| 워터마크 ms:", meta["batchWatermarkMs"], "| 소스 오프셋:", lines[2])
print("offsets/4 설정 예:", "spark.sql.shuffle.partitions =", meta["conf"]["spark.sql.shuffle.partitions"])
print("sources/0/0:", [json.loads(l)["path"].rsplit("/", 1)[-1] for l in (ck / "sources" / "0" / "0").read_text().splitlines()[1:]])
print("state 파티션:", sorted(os.listdir(ck / "state" / "0")))
print("state/0/0 파일 수:", len([f for f in os.listdir(ck / "state" / "0" / "0") if f.endswith(".delta")]))
PY
```

예상 출력:

<!-- lab: expect -->
```text
offsets    [0, 1, 2, 3, 4, 5]
commits    [0, 1, 2, 3, 4, 5]
sources/0  [0, 1, 2, 3]
offsets/4 첫 줄: v1 | 워터마크 ms: 1796516160000 | 소스 오프셋: {"logOffset":2}
offsets/4 설정 예: spark.sql.shuffle.partitions = 2
sources/0/0: ['part-1.json']
state 파티션: ['0', '1', '_metadata']
state/0/0 파일 수: 6
```

- 배치 0~5마다 `offsets`와 `commits`가 한 쌍씩 있습니다. 둘의 마지막 번호가 같으면 깨끗하게 끝난 상태입니다.
- `offsets/4`에는 그 배치가 쓸 워터마크(00:16을 ms로)와 셔플 파티션 수 같은 **쿼리 설정**이 들어 있습니다. 재시작할 때 이 값을 다시 씁니다. 그래서 상태가 있는 쿼리는 체크포인트를 유지한 채 셔플 파티션 수를 바꿀 수 없습니다.
- 상태는 셔플 파티션(2개)마다 폴더가 있고 배치마다 `.delta` 버전 파일이 쌓입니다.

### LAB 5-3. 출력 모드 세 가지

같은 이벤트 세 묶음(e1~e3, e4, e5)을 모드만 바꿔 처리하고 배치마다 싱크가 받은 행을 적습니다.

```bash
spy <<'PY'
import json
from pyspark.sql import functions as F
from lab_session import session, workdir
spark = session(conf={"spark.sql.shuffle.partitions": "2"})
batches = [[("e1", "01", 10), ("e2", "07", 20), ("e3", "12", 30)], [("e4", "04", 40)], [("e5", "21", 50)]]
for mode in ["append", "update", "complete"]:
    d = workdir(f"l05m-{mode}"); (d / "in").mkdir()
    got = []
    def sink(df, batch_id):
        rows = sorted(f"{r.start}={r.total}" for r in df.collect())
        if rows:
            got.append(f"배치{batch_id} " + ",".join(rows))
    for n, rows in enumerate(batches, 1):
        (d / "in" / f"p{n}.json").write_text("".join(
            json.dumps({"id": i, "ts": f"2026-12-06T00:{m}:00Z", "amount": a}) + "\n" for i, m, a in rows))
        agg = (spark.readStream.schema("id STRING, ts TIMESTAMP, amount INT").json(str(d / "in"))
               .withWatermark("ts", "5 minutes").groupBy(F.window("ts", "10 minutes"))
               .agg(F.sum("amount").alias("total"))
               .select(F.date_format("window.start", "HH:mm").alias("start"), "total"))
        agg.writeStream.outputMode(mode).foreachBatch(sink).option("checkpointLocation", str(d / "ck")) \
           .trigger(availableNow=True).start().awaitTermination()
    print(f"{mode:8s} → " + " | ".join(got))
PY
```

예상 출력:

<!-- lab: expect -->
```text
append   → 배치4 00:00=70
update   → 배치0 00:00=30,00:10=30 | 배치2 00:00=70 | 배치3 00:20=50
complete → 배치0 00:00=30,00:10=30 | 배치1 00:00=70,00:10=30 | 배치2 00:00=70,00:10=30,00:20=50
```

- **append**: 워터마크가 윈도를 닫은 뒤에만, 확정값 70을 한 번 씁니다. 파일 싱크처럼 덧붙이기만 되는 곳에 맞습니다.
- **update**: 값이 바뀐 윈도만 매번 씁니다(00:00이 30 → 70). 받는 쪽이 키로 덮어써야(upsert) 합니다.
- **complete**: 매 배치 전체 결과를 씁니다. 상태를 지우지 않으므로 키가 계속 늘면 메모리도 계속 늡니다. 누적 결과를 변화량으로 착각해 다시 더하면 중복 집계가 됩니다.

### LAB 5-4. foreachBatch 재실행: 중복과 멱등 쓰기

배치 1을 처리하던 중 **싱크에 쓴 뒤, 커밋 전에** 한 번 실패시킵니다. 덧붙이기 장부(`ledger.txt`)와 배치 ID별 파일(`batch-N.txt`, 덮어쓰기)에 동시에 씁니다.

```bash
spy <<'PY'
import json, os
from lab_session import session, workdir
d = workdir("l05b"); (d / "in").mkdir(); (d / "by_batch").mkdir()
spark = session(conf={"spark.sql.shuffle.partitions": "2"})
crash = {"once": True}
query_ids = []
def sink(df, batch_id):
    ids = sorted(r.id for r in df.collect())
    with (d / "ledger.txt").open("a") as f:                       # 멱등 아님: 덧붙이기
        f.write("".join(f"{batch_id} {i}\n" for i in ids))
    (d / "by_batch" / f"batch-{batch_id}.txt").write_text("".join(f"{i}\n" for i in ids))  # 멱등: 배치 ID로 덮어쓰기
    if batch_id == 1 and crash.pop("once", False):
        raise RuntimeError("싱크 쓰기 뒤, 커밋 전 장애(모의)")
def run(tag):
    q = (spark.readStream.schema("id STRING, amount INT").json(str(d / "in")).writeStream.foreachBatch(sink)
         .option("checkpointLocation", str(d / "ckpt")).trigger(availableNow=True).start())
    try:
        q.awaitTermination(); result = "정상 종료"
    except Exception as e:
        result = "실패 " + type(e).__name__
    nums = lambda sub: sorted(int(x) for x in os.listdir(d / "ckpt" / sub) if x.isdigit())
    query_ids.append(q.id)
    print(f"{tag:6s} {result:30s} offsets {nums('offsets')} commits {nums('commits')}")
for n, ids in [(1, ["o1", "o2"]), (2, ["o3"])]:
    (d / "in" / f"part-{n}.json").write_text("".join(json.dumps({"id": i, "amount": 10}) + "\n" for i in ids))
    run(f"{n}차")
run("재시작")
print("세 번 실행의 쿼리 ID가 모두 같음:", len(set(query_ids)) == 1)
print("ledger.txt     :", (d / "ledger.txt").read_text().split("\n")[:-1])
print("batch-N 파일 합:", sorted(l for f in sorted(os.listdir(d / "by_batch")) for l in (d / "by_batch" / f).read_text().split()))
PY
```

예상 출력:

<!-- lab: expect -->
```text
1차     정상 종료                          offsets [0] commits [0]
2차     실패 StreamingQueryException     offsets [0, 1] commits [0]
재시작    정상 종료                          offsets [0, 1] commits [0, 1]
세 번 실행의 쿼리 ID가 모두 같음: True
ledger.txt     : ['0 o1', '0 o2', '1 o3', '1 o3']
batch-N 파일 합: ['o1', 'o2', 'o3']
```

- 2차 실행은 `offsets/1`만 쓰고 `commits/1` 없이 실패했습니다. 재시작하자 Spark가 배치 1을 **같은 배치 ID, 같은 입력**으로 다시 실행하고 그제야 커밋했습니다.
- 덧붙이기 장부에는 `1 o3`이 두 번 남았습니다. 배치 ID로 덮어쓴 파일은 o3이 한 번뿐입니다. Spark가 보장하는 것은 "커밋되지 않은 배치는 다시 실행한다"까지이고, 싱크가 그 재실행을 흡수해야 결과가 정확히 한 번(exactly-once)이 됩니다.
- 쿼리 ID는 체크포인트의 `metadata`에 고정돼 재시작해도 같습니다(실행마다 바뀌는 것은 run ID).
- 외부 DB라면 "배치 ID 기록 + 업무 갱신"을 한 트랜잭션에 넣고, 같은 (쿼리, 배치 ID)가 이미 있으면 건너뛰게 만듭니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 스트림 소스는 스키마 지정 필수(파일) | 실행 중 스키마 추론을 하지 않음 | `.schema(...)` 명시, 스키마가 다른 파일은 별도 경로 |
| `foreachBatch`는 재실행될 수 있음 | 커밋 전 실패 시 같은 배치 ID로 다시 실행 | 배치 ID·업무 키로 멱등 쓰기, DB는 트랜잭션 |
| 워터마크 보장은 한 방향 | 지연 허용 안 데이터만 반드시 포함. 더 늦은 데이터는 윈도 상태에 따라 들어올 수도 있음 | "버려짐"을 가정하지 말고 `numRowsDroppedByWatermark`로 관측 |
| 워터마크는 다음 배치부터 적용 | 배치가 끝난 뒤 최대 이벤트 시간으로 계산 | 확정 지연 = 지연 허용 + 배치 간격 |
| 미래 시각 이벤트 하나가 워터마크를 끌어올림 | 최대 이벤트 시간 기준 | 입력 검증으로 시각 이상치를 걸러 냄 |
| 상태가 있는 쿼리의 변경 제한 | 셔플 파티션 수·그룹 키·집계 형태가 체크포인트에 고정 | 바꾸려면 새 체크포인트로 재처리 |
| complete 모드는 상태를 지우지 않음 | 전체 결과를 매번 내야 함 | 키 수가 한정된 집계에만 |
| 체크포인트를 두 쿼리가 공유하면 안 됨 | 오프셋·상태가 섞임 | 쿼리마다 별도 경로, 손으로 고치지 않음 |
| 파일 소스는 이미 처리한 파일의 수정을 무시 | 파일 이름 목록으로 진행을 기록 | 원본 파일을 덮어쓰지 않고 새 파일로 추가 |
| 기본 상태 저장소는 JVM 메모리 사용 | HDFS 기반 저장소는 상태 전체를 힙에 유지 | 상태가 크면 RocksDB 제공자 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| append 모드인데 출력이 안 나옴 | 워터마크가 아직 윈도 끝을 못 넘음 | `lastProgress["eventTime"]["watermark"]`, 최대 이벤트 시간 |
| 늦은 데이터가 사라짐 | 윈도가 이미 닫힘 | `stateOperators[0]["numRowsDroppedByWatermark"]` |
| 재시작 후 결과 중복 | 멱등하지 않은 싱크 + 커밋 전 실패 | `offsets`와 `commits`의 마지막 번호 비교 |
| 재시작이 `StateSchemaNotCompatible` 등으로 실패 | 상태 있는 쿼리를 바꿈 | 쿼리 변경 내용, 새 체크포인트로 재처리 |
| 상태가 계속 커짐 | 워터마크 없음 또는 complete 모드 | `numRowsTotal` 추세, `withWatermark` 유무 |
| 배치가 점점 느려짐 | 상태 증가, 작은 파일 누적 | `durationMs` 항목별 시간, 출력 파일 수 |

## 확인 문제

1. LAB 5-1에서 e4(00:04)는 워터마크(00:07)보다 이른데 왜 집계에 포함됐나요?
2. `offsets/7`은 있는데 `commits/7`이 없습니다. 재시작하면 무슨 일이 일어나나요?
3. update 모드 결과를 받는 테이블이 덧붙이기만 한다면 어떤 문제가 생기나요?
4. `foreachBatch`로 외부 DB에 쓸 때 정확히 한 번을 만들려면 무엇을 해야 하나요?

<details><summary>답 보기</summary>

1. 상태에서 윈도를 지우는 기준은 윈도 끝입니다. [00:00,00:10)의 끝 00:10이 워터마크 00:07보다 뒤라 윈도가 아직 열려 있었습니다.
2. 배치 7을 같은 오프셋 범위와 같은 배치 ID로 다시 실행한 뒤 `commits/7`을 씁니다.
3. 같은 윈도가 값이 바뀔 때마다 새 행으로 쌓여 중복 집계가 됩니다(LAB 5-3의 30과 70이 둘 다 남음). 키로 덮어쓰는 upsert가 필요합니다.
4. 배치 ID(와 쿼리 식별자)를 업무 갱신과 같은 트랜잭션에 기록하고, 이미 기록된 배치면 건너뛰게 합니다. 외부 HTTP 같은 부수 효과는 별도 멱등 키가 필요합니다.

</details>

---

[← 04 메모리·I/O](04-memory-io.md) · [학습 순서](../learning-path.md) · [다음: 06 운영·배포 →](06-operations.md)
