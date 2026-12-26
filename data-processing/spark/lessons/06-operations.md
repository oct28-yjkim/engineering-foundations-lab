# 06. Spark 운영 — 실행기가 멈췄던 흔적을 찾아서

[← 05 Structured Streaming](05-structured-streaming.md) · [학습 순서](../learning-path.md) · [다음: 07 연구·캡스톤 →](07-research-capstone.md)

계산에 참여하던 프로그램 하나가 중간에 꺼졌습니다. 그런데 결과는 정상으로 나왔습니다. 나중에 돌아온 사람이 결과만 보고도 중간에 무슨 일이 있었는지 알 수 있을까요?

이번에는 작업을 지시하는 드라이버와 실제 계산을 하는 실행기를 별도 프로세스로 띄웁니다. 실습용 실행기 하나가 멈추면 어느 작업을 누가 다시 맡는지 살펴봅니다. 계산이 끝나고 실시간 화면이 사라진 뒤에는 저장해 둔 이벤트 기록으로 같은 순간을 다시 찾아봅니다.

[용어 사전](../glossary.md) · [공식 문서: 클러스터 모드 개요](https://spark.apache.org/docs/4.3.0/cluster-overview.html) · [Standalone 모드](https://spark.apache.org/docs/4.3.0/spark-standalone.html) · [Spark Connect](https://spark.apache.org/docs/4.3.0/spark-connect-overview.html) · [모니터링](https://spark.apache.org/docs/4.3.0/monitoring.html) · [보안](https://spark.apache.org/docs/4.3.0/security.html)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- 한 호스트에 master 1개·worker 2개 standalone 클러스터를 띄우고 애플리케이션의 실행기 배치를 확인합니다.
- 작업 중에 실행기 JVM 하나를 강제 종료하고, 새 실행기와 태스크 재시도로 결과가 맞게 끝나는 것을 봅니다.
- 이벤트 로그를 남기고 History Server REST API로 끝난 애플리케이션의 작업을 다시 읽습니다.
- Spark Connect 서버에 JVM 없는 Python 클라이언트로 붙고, 클래식 API와의 차이를 확인합니다.

<a id="sp11"></a>

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 클러스터 관리자(cluster manager) | 인력 사무소 | 실행기용 CPU·메모리를 빌려주는 시스템. Standalone(Spark 내장), YARN, Kubernetes |
| master · worker | 사무소 본부 · 지점 | Standalone의 프로세스. master는 자원 장부, worker는 자기 노드에 실행기 JVM을 띄움 |
| 배포 모드(deploy mode) | 주방장이 어디 앉나 | `client`: 제출한 머신에서 드라이버 실행 / `cluster`: 클러스터 안 노드에서 드라이버 실행 |
| `spark-submit` | 작업 의뢰서 | 애플리케이션을 클러스터에 제출하는 명령. `--master`, `--deploy-mode`, `--conf` |
| Spark Connect | 원격 주문 창구 | 클라이언트가 gRPC(기본 포트 15002)로 **해석 전 논리 계획**을 보내고 서버의 드라이버가 실행. 클라이언트에 JVM 불필요 |
| 클래식 PySpark | 주방 안에서 직접 주문 | Python이 Py4J로 같은 머신의 드라이버 JVM을 직접 호출. `sparkContext`·RDD 사용 가능 |
| Spark UI · REST API | 실시간 상황판 | 드라이버가 4040 포트로 제공. `/api/v1/applications/<id>/jobs`, `/stages`, `/executors` |
| 이벤트 로그(event log) | 블랙박스 기록 | 리스너 이벤트(작업 시작·태스크 끝 등)를 JSON 줄로 파일에 저장. `spark.eventLog.enabled` |
| History Server | 블랙박스 판독기 | 저장한 이벤트 기록을 읽어 종료된 애플리케이션의 화면과 REST API를 다시 제공하는 서버(기본 포트 18080) |
| 실행기 손실(executor lost) | 요리사 결근 | 실행기 JVM이 죽음. 그 실행기의 태스크·캐시·셔플 출력이 사라져 다시 계산 |
| 동적 할당(dynamic allocation) | 바쁠 때만 인력 추가 | 대기 태스크 수에 따라 실행기 수를 늘리고 줄임. `spark.dynamicAllocation.enabled` |
| RPO · RTO | 잃어도 되는 기간 · 복구 목표 시간 | 장애 시 허용 데이터 손실 범위와 정상화까지 걸리는 시간 |

## 2. 구조

**그림 6-1. 물리 구조: LAB의 standalone 클러스터(한 호스트, 프로세스 4개 + 클라이언트)**

```mermaid
flowchart TB
    subgraph HOST["호스트 127.0.0.1"]
        subgraph CLIENT["클라이언트 Python + 드라이버 JVM (client 모드)"]
            DRV["드라이버<br/>UI :4040"]
        end
        MASTER["Master JVM<br/>:7077 · UI :8080 · REST :6066"]
        subgraph W1["Worker 1 JVM (코어 1 · 1g) UI :8081"]
            E1["실행기 JVM<br/>CoarseGrained<br/>ExecutorBackend"]
        end
        subgraph W2["Worker 2 JVM (코어 1 · 1g) UI :8082"]
            E2["실행기 JVM"]
        end
        WD[("worker 작업 폴더<br/>app-*/N/stdout · stderr")]
        EV[("이벤트 로그<br/>lab-workspaces/spark/events")]
        HS["History Server<br/>:18080"]
    end
    DRV -->|"애플리케이션 등록·자원 요청"| MASTER
    MASTER -.->|"실행기 띄우기 지시"| W1
    MASTER -.->|"실행기 띄우기 지시"| W2
    DRV -->|"태스크 전송"| E1
    DRV -->|"태스크 전송"| E2
    E1 -->|"로그"| WD
    DRV -->|"이벤트 기록"| EV
    HS -->|"읽기"| EV
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class E1,E2,HS proc
    class WD,EV store
    class DRV,MASTER ctrl
```

| 구성 요소 | 하는 일 | 운영에서는 |
| --- | --- | --- |
| Master | 워커·코어·메모리 장부, 애플리케이션에 실행기 배정 | ZooKeeper로 대기 master를 둠. YARN에서는 ResourceManager, Kubernetes에서는 API 서버가 이 역할 |
| Worker | 자기 노드에 실행기 JVM을 띄우고 감시 | 노드마다 하나. YARN NodeManager, Kubernetes kubelet에 해당 |
| 실행기 JVM | 태스크 실행, 캐시·셔플 파일 보관 | Kubernetes에서는 실행기마다 파드 하나 |
| 드라이버 | 계획·스케줄링. client 모드면 제출한 머신에서 | cluster 모드면 클러스터 안 노드(Kubernetes는 드라이버 파드) |
| REST 제출 서버 :6066 | HTTP로 애플리케이션 제출 | 인증이 없으므로 외부에서 닿지 않게 막거나 끔 |
| History Server | 끝난 애플리케이션 조회 | 이벤트 로그를 공유 저장소(S3·HDFS)에 두고 한 대 운영 |

**그림 6-2. 논리 구조: 클라이언트 연결 방식과 배포 모드는 다른 축**

```mermaid
flowchart LR
    subgraph CONN["클라이언트가 드라이버에 붙는 방식"]
        CLASSIC["클래식<br/>Py4J, 같은 머신 JVM"]
        SC["Spark Connect<br/>gRPC 15002, 원격"]
    end
    subgraph DEPLOY["드라이버가 도는 위치"]
        CM["client 모드<br/>제출한 머신"]
        CL["cluster 모드<br/>클러스터 안"]
    end
    subgraph RM["실행기를 빌려주는 곳"]
        LOCAL["local 모드 (스레드 N개)"]
        STD["Standalone"]
        YARN["YARN"]
        K8S["Kubernetes"]
    end
    CLASSIC -->|"드라이버를 직접 소유"| CM
    SC -->|"서버가 드라이버를 소유"| CL
    CM -->|"자원 요청"| STD
    CL -->|"자원 요청"| K8S
    CM -.->|"관리자 없음"| LOCAL
    CL -.->|"자원 요청"| YARN
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class STD,YARN,K8S ctrl
```

Spark 4.3 Standalone은 Python 애플리케이션의 cluster 배포 모드를 지원하지 않습니다. 그래서 LAB은 client 모드입니다. Spark Connect 서버는 그 자체가 드라이버를 가진 애플리케이션이므로, 클라이언트 입장에서는 드라이버가 원격에 있는 구조가 됩니다.

**YARN에서는 무엇이 달라지나.** Master 역할은 ResourceManager, Worker 역할은 NodeManager가 맡고, 실행기는 "메모리 + 오버헤드"를 최소 할당 배수로 올린 YARN 컨테이너로 뜹니다. Python 애플리케이션도 cluster 모드가 되며, 이때 드라이버는 ApplicationMaster 컨테이너 안에서 돌고 `print` 결과는 `yarn logs`로 읽습니다. 입력이 HDFS면 실행기를 블록이 있는 노드에 두어 `NODE_LOCAL`로 읽습니다. 실제 Hadoop 3.5.0 클러스터에서 client·cluster 모드를 실행하고 컨테이너 크기(AM 1,024MB + 실행기 2 × 1,024MB = 3,072MB)를 맞혀 보는 LAB은 [Hadoop 06 강의](../../hadoop/lessons/06-spark-on-yarn.md)에 있습니다.

## 3. 동작 흐름

### 3-1. 애플리케이션 시작과 실행기 배치

**그림 6-3. 동작 흐름: standalone에서 실행기가 뜨기까지**

```mermaid
sequenceDiagram
    autonumber
    participant D as 드라이버
    participant M as Master
    participant W as Worker 1·2
    participant E as 실행기 JVM
    D->>M: 애플리케이션 등록 (코어·메모리 요청)
    M->>W: 실행기 시작 지시 (코어 1, 512m)
    W->>E: 실행기 JVM 프로세스 생성
    E->>D: 등록 (호스트·포트·코어)
    D->>E: 태스크 전송
    E-->>D: 태스크 결과 · 하트비트 (10초)
    D->>M: 애플리케이션 종료
    M->>W: 실행기 종료
```

<a id="sp12"></a>

### 3-2. 실행기가 죽었을 때

**그림 6-4. 동작 흐름: 실행기 손실 → 새 실행기 → 태스크 재실행**

```mermaid
sequenceDiagram
    autonumber
    participant D as 드라이버
    participant M as Master
    participant E1 as 실행기 1 (죽음)
    participant W as Worker
    participant E2 as 새 실행기
    D->>E1: 태스크 실행 중
    E1--xD: 연결 끊김 (프로세스 종료)
    D->>D: 실행기 손실 처리: 실행 중 태스크 실패, 그 실행기의 셔플 출력 무효
    W->>M: 실행기 종료 보고
    M->>W: 새 실행기 시작 (자원이 남아 있으면)
    W->>E2: JVM 생성
    E2->>D: 등록
    D->>E2: 실패한 태스크 다시 실행 (attempt 1)
    Note over D: 같은 스테이지 재시도는 spark.task.maxFailures(4) 안에서
```

### 3-3. 이벤트 로그와 History Server

**그림 6-5. 상태 변화: 애플리케이션 기록의 수명**

```mermaid
stateDiagram-v2
    state "실행 중 (UI 4040)" as RUNNING
    state "로그 기록 중 (.inprogress)" as WRITING
    state "완료 로그" as COMPLETED
    state "History Server에 표시" as LISTED
    state "보존 기한 지나 삭제" as CLEANED
    [*] --> RUNNING: SparkSession 시작
    RUNNING --> WRITING: eventLog.enabled
    WRITING --> COMPLETED: spark.stop()
    COMPLETED --> LISTED: 폴더 주기 검사
    LISTED --> CLEANED: history.fs.cleaner
    RUNNING --> [*]: 드라이버 종료 시 UI 사라짐
```

## 4. 기능 한눈에

| 하고 싶은 것 | 명령·설정 |
| --- | --- |
| standalone 띄우기 | `spark-class org.apache.spark.deploy.master.Master`, `...worker.Worker spark://host:7077`(LAB은 `cluster_up`) |
| 클러스터에 제출 | `spark-submit --master spark://host:7077 --executor-memory 2g --total-executor-cores 4 app.py` |
| 실행기 크기 | `spark.executor.memory`, `spark.executor.cores`, `spark.executor.memoryOverhead` |
| 실행기 수 자동 조절 | `spark.dynamicAllocation.enabled=true`(+ 셔플 추적 또는 외부 셔플 서비스) |
| 실행 중 지표 | `http://드라이버:4040/api/v1/applications/<id>/stages` |
| 끝난 뒤 지표 | `spark.eventLog.enabled=true`, `spark.eventLog.dir`, History Server `:18080/api/v1/applications` |
| Connect 서버 | `start-connect-server.sh`(LAB은 `connect_up`), 클라이언트 `SparkSession.builder.remote("sc://host:15002")` |
| 설정 우선순위 | 코드의 `SparkConf` > `spark-submit --conf` > `spark-defaults.conf` |
| 인증·암호화 | `spark.authenticate`, `spark.network.crypto.enabled`, `spark.ui.filters`, `spark.acls.enable`(모두 기본 꺼짐) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　작업을 실행한 환경과 자원 → 실행기별 작업 수와 실패 기록

1. **Skydive에 요청** “이 실습에서 ‘작업을 실행한 환경과 자원’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 6-1. master 1 + worker 2 클러스터 띄우기’입니다.
3. **결과 확인** **실행기별 작업 수와 실패 기록**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** client 배포 모드와 Spark Connect는 각각 무엇을 정하는 선택인가요?

실행기 계획 · 출력 대조 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-job.md#lab-0-1-환경-준비)의 터미널에서 시작합니다. 이 강의는 별도 프로세스를 띄우므로 끝에서 반드시 `cluster_down`, `history_down`, `connect_down`을 실행합니다(`lab_down`도 모두 멈춥니다). 포트 7077·8080~8082·6066·15002·18080을 씁니다.

### LAB 6-1. master 1 + worker 2 클러스터 띄우기

```bash
cluster_up
curl -s --noproxy '*' http://127.0.0.1:8080/json/ | jq -c '{status, aliveworkers, cores, memory_mb: .memory}'
echo "REST 제출 서버(6066) 응답:"
curl -s --noproxy '*' http://127.0.0.1:6066/v1/submissions/status/none | jq -c '{action, serverSparkVersion}'
```

예상 출력:

<!-- lab: expect -->
```text
master ALIVE, workers 2
{"status":"ALIVE","aliveworkers":2,"cores":2,"memory_mb":2048}
REST 제출 서버(6066) 응답:
{"action":"SubmissionStatusResponse","serverSparkVersion":"4.3.0"}
```

- worker 2개가 코어 1개·메모리 1GB씩 등록해 클러스터 합계는 코어 2, 2048MB입니다. 웹 UI는 `http://127.0.0.1:8080`입니다.
- 6066 포트의 REST 제출 서버가 인증 없이 응답했습니다. 이 서버로 누구나 애플리케이션(= 임의 코드)을 제출할 수 있으므로, 운영에서는 `spark.master.rest.enabled=false`로 끄거나 네트워크로 막습니다.

### LAB 6-2. 클러스터에서 실행: 실행기 배치와 프로세스

```bash
LAB_MASTER=spark://127.0.0.1:7077 spy <<'PY'
import subprocess, time
from pyspark.sql import functions as F
from lab_session import session, _rest
spark = session(ui=True, conf={"spark.executor.memory": "512m", "spark.executor.cores": "1"})
sc = spark.sparkContext
while len(_rest(spark, "/executors")) < 3:
    time.sleep(0.5)
print("master:", sc.master, "| 기본 병렬도:", sc.defaultParallelism)
print("결과:", spark.range(1_000_000).repartition(4).groupBy((F.col("id") % 3).alias("k")).count().count(), "그룹")
for e in sorted(_rest(spark, "/executors"), key=lambda e: e["id"]):
    print(f"실행기 {e['id']:6s} 코어 {e['totalCores']} 통합 메모리 {e['maxMemory'] >> 20}MiB 태스크 {'있음' if e['totalTasks'] else '없음'}")
n = len(subprocess.run(["pgrep", "-f", "CoarseGrainedExecutorBackend"], capture_output=True, text=True).stdout.split())
print("실행기 JVM 프로세스 수:", n)
PY
ls lab-workspaces/spark/worker1/ | sed 's/app-[0-9-]*/app-<ID>/' | sort -u
```

예상 출력:

<!-- lab: expect -->
```text
master: spark://127.0.0.1:7077 | 기본 병렬도: 2
결과: 3 그룹
실행기 0      코어 1 통합 메모리 127MiB 태스크 있음
실행기 1      코어 1 통합 메모리 127MiB 태스크 있음
실행기 driver 코어 0 통합 메모리 434MiB 태스크 없음
실행기 JVM 프로세스 수: 2
app-<ID>
```

- local 모드와 달리 드라이버는 코어 0개(태스크를 실행하지 않음)이고, 실행기 2개가 별도 JVM 프로세스로 떴습니다. 512MB 실행기의 통합 메모리 127MiB는 [04 LAB 4-1](04-memory-io.md#lab-4-1-통합-메모리-크기-계산과-실측) 계산과 같습니다.
- 기본 병렬도는 클러스터의 전체 실행기 코어 수(2)입니다.
- 실행기의 표준 출력·오류 로그는 worker 작업 폴더 `app-<ID>/<실행기 번호>/`에 남습니다. 드라이버 로그만 보고 실행기 오류를 놓치는 일이 흔합니다.

### LAB 6-3. 작업 중 실행기 하나를 강제 종료

400개 값을 8개 파티션으로 나눠 천천히 처리하는 동안(약 10초), 4초 뒤 실행기 JVM 하나를 `SIGKILL`합니다.

```bash
LAB_MASTER=spark://127.0.0.1:7077 spy <<'PY'
import os, signal, subprocess, threading, time
from lab_session import session, _rest
spark = session(ui=True, conf={"spark.executor.memory": "512m", "spark.executor.cores": "1"})
sc = spark.sparkContext
while len(_rest(spark, "/executors")) < 3:
    time.sleep(0.5)
def kill_one():
    time.sleep(4)
    pid = subprocess.run(["pgrep", "-f", "CoarseGrainedExecutorBackend"], capture_output=True, text=True).stdout.split()[0]
    os.kill(int(pid), signal.SIGKILL)
    print("4초 뒤 실행기 JVM 하나 SIGKILL")
threading.Thread(target=kill_one).start()
def slow(rows):
    for x in rows:
        time.sleep(0.05)
        yield x
print("합계:", sc.parallelize(range(400), 8).mapPartitions(slow).sum(), "(정답 79800)")
ex = [e for e in _rest(spark, "/allexecutors") if e["id"] != "driver"]
print("지금까지 실행기:", len(ex), "개 | 살아 있음:", sum(e["isActive"] for e in ex), "| 잃음:", sum(not e["isActive"] for e in ex))
st = _rest(spark, "/stages?status=complete")[0]
print("스테이지 태스크:", st["numTasks"], "| 실패한 태스크 시도:", st["numFailedTasks"], "| 작업 상태:", _rest(spark, "/jobs")[0]["status"])
PY
```

예상 출력:

<!-- lab: expect -->
```text
4초 뒤 실행기 JVM 하나 SIGKILL
합계: 79800 (정답 79800)
지금까지 실행기: 3 개 | 살아 있음: 2 | 잃음: 1
스테이지 태스크: 8 | 실패한 태스크 시도: 1 | 작업 상태: SUCCEEDED
```

- 실행기 하나가 죽자 그 위에서 돌던 태스크 시도 1개가 실패로 기록됐습니다. master가 worker에 새 실행기를 띄워(실행기 총 3개, 살아 있는 것 2개) 실패한 태스크를 다시 실행했고, 작업은 정답으로 성공했습니다.
- 셔플이 있는 작업이었다면 죽은 실행기의 셔플 출력도 사라져 앞 스테이지 일부를 다시 실행합니다. 외부 셔플 서비스(YARN·Standalone)나 셔플 데이터 이전(decommission)이 이 재계산을 줄입니다.

### LAB 6-4. 이벤트 로그와 History Server

```bash
LAB_MASTER=spark://127.0.0.1:7077 spy <<'PY'
import collections, json, os
from lab_session import session
ev = os.environ["SPARK_RUNS"] + "/events"
spark = session(app="eventlog-demo", conf={"spark.eventLog.enabled": "true", "spark.eventLog.dir": "file://" + ev,
                                            "spark.eventLog.compress": "false",   # 기본은 zstd 압축. 읽기 쉽게 끔
                                            "spark.executor.memory": "512m"})
spark.range(1000).selectExpr("id % 3 AS k").groupBy("k").count().collect()
spark.stop()
app_dir = os.path.join(ev, os.listdir(ev)[0])
files = sorted(f for f in os.listdir(app_dir) if not f.startswith("."))
print("로그 폴더 안:", [f.split("_")[0] for f in files])
events = collections.Counter(json.loads(l)["Event"].rsplit(".", 1)[-1]
                             for f in files if f.startswith("events") for l in open(os.path.join(app_dir, f)))
for name in ["SparkListenerApplicationStart", "SparkListenerJobStart", "SparkListenerStageCompleted", "SparkListenerTaskEnd", "SparkListenerApplicationEnd"]:
    print(f"{name:32s} {events[name]}")
PY
history_up
sleep 3
app=$(curl -s --noproxy '*' http://127.0.0.1:18080/api/v1/applications | jq -r '.[0].id')
curl -s --noproxy '*' http://127.0.0.1:18080/api/v1/applications | jq -c '.[0] | {name, completed: .attempts[0].completed}'
curl -s --noproxy '*' "http://127.0.0.1:18080/api/v1/applications/$app/jobs" | jq -c '[.[] | {jobId, status, numTasks}] | sort_by(.jobId)'
```

예상 출력:

<!-- lab: expect -->
```text
로그 폴더 안: ['appstatus', 'events']
SparkListenerApplicationStart    1
SparkListenerJobStart            2
SparkListenerStageCompleted      2
SparkListenerTaskEnd             3
SparkListenerApplicationEnd      1
history 서버 127.0.0.1:18080
{"name":"eventlog-demo","completed":true}
[{"jobId":0,"status":"SUCCEEDED","numTasks":2},{"jobId":1,"status":"SUCCEEDED","numTasks":3}]
```

- Spark 4.x 기본 이벤트 로그는 애플리케이션마다 폴더 하나(`eventlog_v2_*`)에 `events_N_...` 파일을 굴려 가며 쓰고, 기본으로 zstd 압축합니다(`spark.eventLog.compress`). 압축을 끄면 각 줄이 리스너 이벤트 하나인 JSON이고, 태스크마다 `TaskEnd`가 하나씩 쌓입니다. `appstatus` 파일은 아직 기록 중인지 표시합니다.
- 애플리케이션은 이미 끝났지만 History Server가 로그를 읽어 4040과 같은 REST API(`/jobs`)를 다시 제공합니다. AQE 때문에 `collect` 한 번에 작업이 둘입니다([01 LAB 1-2](01-execution-model.md#lab-1-2-action-하나가-작업-여러-개를-만드는-경우)와 같은 이유).

### LAB 6-5. Spark Connect: JVM 없는 클라이언트

```bash
connect_up
cpy <<'PY'
import os, subprocess
from pyspark.sql import SparkSession
spark = SparkSession.builder.remote("sc://127.0.0.1:15002").getOrCreate()
print("세션 클래스:", type(spark).__module__, "| 서버 버전:", spark.version)
df = spark.range(10).selectExpr("id % 3 AS k").groupBy("k").count()
print("결과:", sorted(tuple(r) for r in df.collect()))
kids = subprocess.run(["ps", "-o", "comm=", "--ppid", str(os.getpid())], capture_output=True, text=True).stdout.split()
print("클라이언트의 자식 JVM 수:", kids.count("java"))
try:
    spark.sparkContext
except Exception as e:
    print("sparkContext 접근:", str(e).split("]")[0] + "]")
PY
```

예상 출력:

<!-- lab: expect -->
```text
connect 서버 127.0.0.1:15002
세션 클래스: pyspark.sql.connect.session | 서버 버전: 4.3.0
결과: [(0, 4), (1, 3), (2, 3)]
클라이언트의 자식 JVM 수: 0
sparkContext 접근: [JVM_ATTRIBUTE_NOT_SUPPORTED]
```

- 클래식 세션([00 LAB 0-3](00-overview-first-job.md#lab-0-3-pyspark의-실제-프로세스-구조))은 Python 아래에 JVM이 하나 떴지만, Connect 클라이언트는 자식 JVM이 0개입니다. 계획을 gRPC로 서버에 보내고 결과를 Arrow로 받습니다.
- JVM에 직접 닿는 API(`sparkContext`, RDD, `_jvm`)는 Connect에서 쓸 수 없습니다. 클래식 전용 진단 코드(이 코스의 `lab_session` REST 도우미 포함)는 Connect 환경으로 그대로 옮겨지지 않습니다.
- Connect 클라이언트는 gRPC가 프록시 환경 변수를 따르므로, `cpy`는 로컬 서버에 붙을 때 프록시 변수를 지우고 실행합니다.

### 정리

```bash
connect_down
history_down
cluster_down
```

예상 출력:

<!-- lab: expect -->
```text
connect 프로세스: 0
history 프로세스: 0
standalone 프로세스: 0
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 보안 기능 대부분 기본 꺼짐 | `spark.authenticate`, RPC 암호화, UI ACL 모두 false. Standalone REST 제출 서버(6066)는 인증 없음 | 사설망에만 두고, 인증·암호화 설정, REST 서버 끄기, UI 앞에 인증 프록시 |
| Standalone은 Python cluster 모드 미지원 | 드라이버를 클러스터 안에서 띄우는 기능이 JVM 애플리케이션 전용 | client 모드, 또는 YARN·Kubernetes |
| UI는 드라이버가 살아 있을 때만 | 4040은 드라이버 프로세스가 제공 | 이벤트 로그 + History Server, 공유 저장소에 로그 |
| 실행기 손실은 캐시·셔플 출력도 잃음 | 그 JVM의 메모리·로컬 디스크에 있었음 | 외부 셔플 서비스, 중요 중간 결과는 파일로 |
| Connect는 JVM API 불가 | 클라이언트에 JVM이 없음 | RDD·`sparkContext` 의존 코드를 DataFrame API로 |
| Connect 클라이언트·서버 버전 | 프로토콜 호환 범위가 있음 | 같은 마이너 버전 사용 |
| 이벤트 로그는 크고 계속 쌓임 | 태스크마다 이벤트 1줄 이상 | `spark.history.fs.cleaner.enabled`, 롤링 로그(4.x 기본) |
| 실행기 재시작은 자원이 남을 때만 | master가 줄 코어·메모리가 없으면 대기 | 여유 노드, 동적 할당 상한 |
| 로컬 LAB은 노드 장애·네트워크 분할을 재현 못 함 | 모든 프로세스가 한 호스트 | 실제 다중 노드 환경에서 별도 장애 훈련 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 애플리케이션이 `WAITING`에서 멈춤 | 요청한 코어·메모리를 줄 worker가 없음 | master `:8080/json/`의 `cores`·`memory`, `--executor-memory` |
| `ExecutorLostFailure` | 실행기 JVM 종료(OOM, 컨테이너 한도, 노드 장애) | worker 작업 폴더의 실행기 `stderr`, 커널 OOM 로그 |
| 드라이버 로그에는 오류가 없는데 태스크 실패 | 실행기 쪽 예외 | UI 스테이지 상세의 오류 메시지, 실행기 `stderr` |
| History Server에 애플리케이션이 안 보임 | 이벤트 로그 경로 불일치, 아직 `.inprogress` | `spark.eventLog.dir`와 `spark.history.fs.logDirectory` 비교 |
| Connect 클라이언트가 멈춤 | 프록시 경유 시도, 서버 미기동 | `connect.log`의 "Spark Connect server started", 프록시 변수 |
| 같은 코드가 Connect에서 실패 | JVM 의존 API | 오류 코드 `JVM_ATTRIBUTE_NOT_SUPPORTED` |

## 확인 문제

1. client 배포 모드와 Spark Connect는 각각 무엇을 정하는 선택인가요?
2. LAB 6-3에서 실행기가 죽었는데도 합계가 맞게 나온 과정을 순서대로 설명하세요.
3. 애플리케이션이 끝난 뒤 스테이지별 태스크 시간을 보려면 무엇이 미리 켜져 있어야 하나요?
4. Standalone master의 6066 포트가 인터넷에 열려 있으면 어떤 위험이 있나요?

<details><summary>답 보기</summary>

1. 배포 모드는 드라이버 프로세스가 어디서 도는지(제출한 머신 / 클러스터 안), Connect는 클라이언트가 드라이버와 어떻게 통신하는지(Py4J 직접 호출 / gRPC 원격)입니다. 서로 다른 축입니다.
2. 실행기 JVM이 죽어 그 위의 태스크 시도가 실패 → 드라이버가 실행기 손실 처리 → master가 worker에 새 실행기를 띄움 → 드라이버가 실패한 태스크를 새 시도 번호로 다시 실행 → 모든 파티션 결과가 모여 합계 계산.
3. `spark.eventLog.enabled=true`와 History Server가 읽을 수 있는 `spark.eventLog.dir`입니다.
4. 인증 없는 REST 제출 서버라 누구나 애플리케이션, 즉 임의 코드를 클러스터에서 실행할 수 있습니다. 끄거나(`spark.master.rest.enabled=false`) 네트워크에서 막아야 합니다.

</details>

---

[← 05 Structured Streaming](05-structured-streaming.md) · [학습 순서](../learning-path.md) · [다음: 07 연구·캡스톤 →](07-research-capstone.md)
