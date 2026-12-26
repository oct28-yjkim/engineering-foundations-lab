# 00. Spark로 주문 여섯 건을 고객별로 더해 보기

[학습 순서](../learning-path.md) · [다음: 01 실행 모델 →](01-execution-model.md)

주문 내역에서 고객 `a`의 금액만 뽑아 보니 `10`, 빈칸, `10`입니다. 이 고객이 주문한 건수와 금액의 합계를 적어 보세요. 빈칸을 만났을 때 주문 한 건을 세야 할지 잠깐 고민하게 됩니다.

여기서는 주문 번호가 있으면 한 건으로 세고, 금액은 기록된 값만 더하기로 합시다. 그러면 **주문 세 건, 확인된 금액의 합은 20**입니다. 아직 모르는 금액이 있으므로 최종 결제액이라고 부르기는 어렵습니다.

이제 첫 주문과 마지막 주문을 서로 다른 곳에 저장했다고 해 보세요. 양쪽에서 센 건수와 금액을 같은 고객끼리 합쳐야 합니다. **Spark**는 이 계산을 어떻게 나눌지 계획하고 각 조각의 결과를 모읍니다. [첫 집계](#lab-0-2-첫-작업-고객별-주문-집계)에서는 내 컴퓨터 한 대로 주문 여섯 건을 처리해 봅니다. 그러고 나면 한 가지 질문이 더 생깁니다. Python으로 작성한 이 계산을 실제로 누가 실행할까요?

[용어 사전](../glossary.md) · [공식 문서: Spark 4.3.0 개요](https://spark.apache.org/docs/4.3.0/) · [클러스터 모드 개요](https://spark.apache.org/docs/4.3.0/cluster-overview.html)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- 드라이버·실행기·클러스터 관리자가 각각 어디서 실행되는지 그림으로 설명합니다.
- `lab_up`으로 PySpark 4.3.0 환경을 만들고 첫 DataFrame 집계를 실행합니다.
- Python 프로세스 아래에 JVM이 하나 더 뜨는 PySpark의 실제 프로세스 구조를 확인합니다.
- 코스 전체(00~08)가 어떤 순서로 무엇을 다루는지 압니다.

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Spark | 주방 하나를 지휘하는 체계 | 여러 컴퓨터의 CPU·메모리로 큰 데이터를 나눠 계산하는 엔진. SQL·DataFrame·스트리밍을 같은 엔진으로 실행 |
| 드라이버(driver) | 주방장 | 사용자의 계산을 작은 작업으로 나눠 실행기에 배정하고 결과를 모으는 프로그램 |
| 실행기(executor) | 요리사 | 드라이버가 준 태스크를 실행하고 캐시·셔플 파일을 보관하는 JVM 프로세스 |
| 클러스터 관리자(cluster manager) | 인력 사무소 | 실행기 자리를 빌려주는 시스템. Standalone·YARN·Kubernetes. `local[N]`은 관리자 없이 한 JVM에서 실행 |
| SparkSession | 주방 출입증 | 프로그램이 Spark를 쓰는 입구 객체. `spark.read`, `spark.sql`이 여기서 시작 |
| DataFrame | 열 이름이 있는 표 | 행과 열(스키마)을 가진 분산 데이터. 변환을 이어 붙여도 바로 계산하지 않음 |
| 파티션(partition) | 재료를 나눈 접시 | 데이터를 나눈 한 조각. 태스크 하나가 파티션 하나를 처리 |
| 작업·스테이지·태스크(job·stage·task) | 주문·코스·접시 하나 | action 하나가 작업을 만들고, 셔플 경계로 스테이지가 나뉘고, 스테이지는 파티션마다 태스크 하나를 만듦 ([01 강의](01-execution-model.md)) |
| `local[2]` | 주방장이 요리사 2명 몫까지 하는 작은 가게 | 드라이버 JVM 안에서 태스크 슬롯 2개(스레드)로 실행하는 모드 |
| Py4J | 통역사 | Python 코드가 JVM 안의 Spark 객체를 부르는 다리. PySpark 클래식 모드가 사용 |
| Spark UI | 주방 상황판 | 드라이버가 4040 포트로 여는 웹 화면과 REST API(`/api/v1`). 작업·스테이지·태스크 지표 |

## 2. 구조

이 코스의 LAB이 실제로 띄우는 구조입니다. 실행기와 드라이버가 한 JVM에 있지만 역할(계획 / 태스크 실행)은 분산 클러스터와 같습니다.

**그림 0-1. 물리 구조: LAB의 local[2] 실행(한 호스트)**

```mermaid
flowchart TB
    USER["터미널<br/>spy · sparkpy"]
    subgraph HOST["호스트 (Ubuntu · Amazon Linux · WSL2)"]
        subgraph PYP["Python 프로세스 (lab-workspaces/spark-venv)"]
            APP["사용자 코드<br/>PySpark API"]
        end
        subgraph JVM["JVM 프로세스 (SparkSubmit, 힙 기본 1g)"]
            DRV["드라이버<br/>계획 · 스케줄러"]
            EXE["실행기 스레드 풀<br/>태스크 슬롯 2개"]
        end
        PYW["Python worker 프로세스<br/>UDF가 있을 때만"]
        TMP[("spark.local.dir<br/>lab-workspaces/spark/tmp")]
    end
    USER -->|"실행"| APP
    APP -->|"Py4J 소켓 호출"| DRV
    DRV -->|"태스크 제출"| EXE
    EXE -.->|"행 묶음 전달"| PYW
    EXE -->|"셔플·스필 파일"| TMP
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class APP,EXE,PYW proc
    class DRV ctrl
    class TMP store
    class USER ext
```

| 구성 요소 | 하는 일 | 분산 클러스터에서는 |
| --- | --- | --- |
| Python 프로세스 | 사용자 코드를 실행하고 DataFrame 연산을 JVM에 전달 | 같음(드라이버 쪽 프로그램) |
| 드라이버 | 논리·물리 계획을 만들고 작업을 스테이지·태스크로 나눔 | 별도 JVM. client 모드면 제출한 곳, cluster 모드면 클러스터 안 |
| 실행기 | 태스크 실행, 캐시 블록·셔플 파일 보관 | 워커 노드마다 별도 JVM 여러 개 |
| Python worker | Python UDF·pandas UDF를 실행 | 실행기마다 따로 뜸 |
| `spark.local.dir` | 셔플 출력, 메모리가 모자랄 때의 스필 파일 | 실행기 노드의 로컬 디스크 |

**그림 0-2. 논리 구조: 코드에서 태스크까지(코스 지도)**

```mermaid
flowchart LR
    CODE["DataFrame · SQL 코드"] -->|"01 · 02"| LPLAN["논리 계획<br/>Catalyst 최적화"]
    LPLAN -->|"02"| PPLAN["물리 계획<br/>연산자 · Exchange"]
    PPLAN -->|"action 1번"| JOB["작업"]
    JOB -->|"셔플 경계로 나눔 03"| STAGE["스테이지"]
    STAGE -->|"파티션마다"| TASK["태스크"]
    TASK -->|"메모리·파일 04"| DATA[("Parquet · 셔플 파일")]
    STREAM["스트리밍 쿼리 05"] -.->|"마이크로 배치마다 반복"| JOB
    OPS["UI · 이벤트 로그 · 클러스터 06"] -.->|"관측"| STAGE
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class DATA store
    class OPS ctrl
```

| 강의 | 주제 | 대표 LAB |
| --- | --- | --- |
| [01](01-execution-model.md) | 지연 실행, 작업·스테이지·태스크, lineage, 캐시 | action 전후 작업 수, 재계산과 누산기 |
| [02](02-sql-catalyst.md) | Catalyst 4단계 계획, NULL·ANSI, codegen·UDF | outer join이 inner join으로 바뀌는 최적화, UDF 4종 비교 |
| [03](03-shuffle-joins.md) | 셔플, 조인 전략, AQE, 스큐 | broadcast·sort-merge 계획, 스큐 파티션 분할 |
| [04](04-memory-io.md) | 통합 메모리, 스필, Parquet 배치 | 512MB 드라이버에서 스필, 행 그룹 건너뛰기 |
| [05](05-structured-streaming.md) | 마이크로 배치, 워터마크, 체크포인트 | 늦은 이벤트 포함·버림, foreachBatch 재실행 중복 |
| [06](06-operations.md) | 배포 모드, standalone, Connect, UI·이벤트 로그 | master·worker 2개 클러스터, Connect 서버, History Server |
| [07](07-research-capstone.md) | 소스 읽기, 논문 주장 검증, 캡스톤 | 고정 태그 소스에서 규칙 찾기, 가설·대조군 실험 |
| [08](08-tables-writes.md) | 날짜별로 저장하기, 테이블과 파일 | 같은 주문에서 파일 12개·3개·24개 만들기, 하루치 덮어쓰기 비교 |

## 3. 동작 흐름

**그림 0-3. 동작 흐름: 첫 집계 한 번이 실행되는 순서**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자 코드 (Python)
    participant D as 드라이버 (JVM)
    participant S as 스케줄러 (DAGScheduler)
    participant E as 실행기 (태스크 슬롯 2)
    U->>D: SparkSession 생성 (JVM 시작)
    U->>D: createDataFrame · groupBy · count 정의
    Note over D: 계획만 쌓음. 아직 계산 없음
    U->>D: collect() (action)
    D->>D: 논리 계획 → 최적화 → 물리 계획
    D->>S: 작업 제출
    S->>E: 스테이지 1 태스크 (파티션 수만큼)
    E-->>S: 셔플 파일 위치 보고
    S->>E: 스테이지 2 태스크 (셔플 읽기·집계)
    E-->>D: 태스크 결과
    D-->>U: 행 목록 반환
```

1. `SparkSession.builder...getOrCreate()`가 JVM을 띄우고 드라이버를 만듭니다. 이 코스의 `session()`은 `local[2]`, UI 끔, 작업 폴더를 `lab-workspaces/spark/` 아래로 고정합니다.
2. 변환(`groupBy`, `filter`)은 계획만 쌓습니다. action(`collect`, `count`, `write`)이 와야 작업이 생깁니다.
3. 셔플이 필요한 연산(`groupBy`)이 있으면 스테이지가 둘로 나뉘고, 앞 스테이지의 출력이 셔플 파일로 디스크에 쓰인 뒤 뒤 스테이지가 읽습니다.

## 4. 기능 한눈에

| 하고 싶은 것 | API·명령 |
| --- | --- |
| 표 데이터 변환·집계 | `df.filter(...).groupBy(...).agg(...)`, `spark.sql("SELECT ...")` |
| 파일 읽기·쓰기 | `spark.read.parquet(path)`, `df.write.partitionBy("dt").parquet(path)` |
| 실행 계획 보기 | `df.explain("formatted")` ([02](02-sql-catalyst.md)) |
| 스트리밍 | `spark.readStream...writeStream.start()` ([05](05-structured-streaming.md)) |
| Python 함수 적용 | `@udf`, `@pandas_udf` ([02](02-sql-catalyst.md)) |
| 원격 접속 | `SparkSession.builder.remote("sc://host:15002")` ([06](06-operations.md)) |
| 애플리케이션 제출 | `spark-submit --master spark://host:7077 app.py` ([06](06-operations.md)) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　고객별 주문 묶음 → 입력 건수와 집계 결과의 행 수

1. **Skydive에 요청** “이 실습에서 ‘고객별 주문 묶음’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 0-1. 환경 준비’입니다.
3. **결과 확인** **입력 건수와 집계 결과의 행 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** local&#91;2&#93;에서 드라이버와 실행기는 각각 어떤 프로세스에 있나요?

실행기 계획 · 출력 대조 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

모든 명령은 저장소 루트에서 실행합니다. `spy`는 `labs/env.sh`가 만드는 함수로, 표준 입력의 PySpark 코드를 venv 파이썬으로 실행합니다. 코드 첫 줄의 `from lab_session import session`은 [labs/lab_session.py](../labs/lab_session.py)의 도우미를 가져옵니다(`session()`, 정렬 출력 `show()`, 계획 요약 `plan()`).

### LAB 0-1. 환경 준비

[준비물](../labs/README.md)을 확인하세요. Python 3.11 이상과 Java 17 또는 21을 사용합니다. 저장소의 `data-processing` 폴더가 보이는 위치에서 Bash 터미널을 열고, 이후 실습도 같은 창에서 이어 갑니다.

```bash
source data-processing/spark/labs/env.sh
lab_up
```

예상 출력:

<!-- lab: expect -->
```text
Java 21, PySpark 4.3.0
```

`lab_up`은 Java 17/21을 확인하고 `lab-workspaces/spark-venv`에 `pyspark[connect]==4.3.0`을 설치합니다(처음 한 번 약 400MB 다운로드, 1분 안팎). PySpark 패키지 안에 Spark JAR 전체가 들어 있어서 Spark를 따로 내려받을 필요가 없습니다. Java가 25뿐이면 `lab_up`이 실패하니 17 또는 21을 설치합니다(설치 명령은 `env.sh` 맨 위 주석).

### LAB 0-2. 첫 작업: 고객별 주문 집계

아래 코드에서 `(1, "a", 10)`은 주문 번호가 1이고 고객이 a이며 금액은 10인 주문입니다. 빈칸은 Python에서 `None`으로 적고 Spark 표에서는 `NULL`로 보입니다. 이번에는 금액 외에 **고객 칸도 비어 있는 주문**이 두 건 있습니다. 이 두 주문은 결과에서 빠질까요?

`groupBy("customer")`는 고객별로 행을 모읍니다. `count("*")`는 그 안에서 행을 세고, `sum("amount")`는 금액을 더합니다. `spy`부터 마지막 `PY`까지 한 번에 실행합니다.

```bash
spy <<'PY'
from pyspark.sql import functions as F
from lab_session import session, show
spark = session()
print("version", spark.version, "| master", spark.sparkContext.master,
      "| 슬롯", spark.sparkContext.defaultParallelism)
orders = spark.createDataFrame(
    [(1, "a", 10), (2, "a", None), (3, "b", 5), (4, None, 7), (5, "a", 10), (6, None, None)],
    "id INT, customer STRING, amount INT")
show(orders.groupBy("customer").agg(F.count("*").alias("rows"), F.sum("amount").alias("total")))
PY
```

예상 출력:

<!-- lab: expect -->
```text
version 4.3.0 | master local[2] | 슬롯 2
a 3 20
b 1 5
NULL 2 7
```

`a 3 20`은 손으로 구한 값과 같습니다. 마지막 줄 `NULL 2 7`은 고객을 알 수 없는 주문 두 건을 한데 모은 결과입니다. 그중 금액이 적힌 한 건의 값이 7입니다. 세 그룹의 건수를 더하면 3 + 1 + 2로 처음 여섯 건이 모두 남아 있습니다.

여기서 한 가지 조심할 점이 있습니다. Spark는 고객 이름이 비어 있는 주문을 한데 모았습니다. **두 주문을 같은 사람이 했는지**는 이 표만으로 알 수 없습니다.

- `슬롯 2`는 `local[2]`의 태스크 슬롯 수입니다. 파티션을 따로 지정하지 않은 `createDataFrame` 결과는 이 수만큼 나뉩니다.

### LAB 0-3. PySpark의 실제 프로세스 구조

그림 0-1처럼 Python 프로세스 아래에 JVM이 하나 더 뜨는지 확인합니다.

```bash
spy <<'PY'
import os, subprocess
from lab_session import session
spark = session()
kids = subprocess.run(["ps", "-o", "comm=,args=", "--ppid", str(os.getpid())],
                      capture_output=True, text=True).stdout.splitlines()
java = [k for k in kids if k.startswith("java")]
print("Python의 자식 JVM 수:", len(java))
print("JVM 메인 클래스:", "org.apache.spark.deploy.SparkSubmit" if "org.apache.spark.deploy.SparkSubmit" in java[0] else java[0][:80])
infos = spark.sparkContext._jsc.sc().statusTracker().getExecutorInfos()
print("실행기 수(드라이버 포함):", len(infos), "| 호스트:", infos[0].host())
jvm = spark.sparkContext._jvm
print("JVM 최대 힙 MiB:", jvm.java.lang.Runtime.getRuntime().maxMemory() // 2**20)
PY
```

예상 출력:

<!-- lab: expect -->
```text
Python의 자식 JVM 수: 1
JVM 메인 클래스: org.apache.spark.deploy.SparkSubmit
실행기 수(드라이버 포함): 1 | 호스트: 127.0.0.1
JVM 최대 힙 MiB: 1024
```

- PySpark 클래식 모드는 Python 프로세스가 `spark-submit`을 통해 JVM을 자식으로 띄우고 Py4J로 대화합니다. Python 코드가 계산하는 것이 아니라 JVM의 드라이버가 계산합니다.
- local 모드에서는 실행기 목록에 드라이버 하나만 보입니다. 같은 JVM이 실행기 역할까지 합니다. 힙은 기본 `spark.driver.memory=1g`입니다.

### LAB 0-4. 제공 runner로 배치·스트리밍 정답 확인

```bash
sparkpy data-processing/spark/labs/spark_runner.py --lab all 2>/dev/null | grep -E '"status"|"spark"|"scope"'
```

예상 출력:

<!-- lab: expect -->
```text
  "spark": "4.3.0",
      "status": "PASS",
      "scope": "actual local Spark batch on six synthetic rows",
      "status": "PASS",
      "scope": "local file source + parquet sink, normal stop/restart, same checkpoint",
  "status": "PASS"
```

[spark_runner.py](../labs/spark_runner.py)는 6행 배치(그룹 집계·일반 조인·NULL 안전 조인)를 미리 손으로 계산한 정답과 비교하고, 파일 소스 스트리밍을 멈췄다가 같은 체크포인트로 다시 시작해 결과가 이어지는지 봅니다. `lab_check`가 이 명령을 씁니다. 실행 폴더는 `lab-workspaces/spark/run-*`에 남습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| Java 17 또는 21 필요 | Spark 4.3은 Java 17/21/25를 지원하지만 이 LAB은 17/21로 검증 | `env.sh`가 source 시점에 설치된 21·17로 `JAVA_HOME`을 바꿈 |
| Python 3.11 이상 | Spark 4.3의 PySpark 최소 버전 | venv를 3.11 이상으로 만듦 |
| local 모드는 분산 실패를 재현하지 못함 | 드라이버·실행기가 한 JVM이라 노드 장애·네트워크 분할이 없음 | 프로세스 분리는 [06 standalone LAB](06-operations.md#lab-6-1-master-1--worker-2-클러스터-띄우기) |
| `collect()`는 결과 전체를 드라이버로 가져옴 | 드라이버 힙(기본 1g)과 `spark.driver.maxResultSize`(기본 1g)를 넘으면 실패 | 큰 결과는 파일로 쓰고, 화면에는 집계나 `limit`만 |
| Windows 기본 셸에서 실행하지 않음 | Hadoop `winutils.exe` 문제 | WSL2 Ubuntu에서 실행 |
| pandas 3은 아직 경고 | PySpark 4.3이 pandas 3을 완전 지원하지 않는다고 경고 | `lab_up`이 `pandas<3`을 설치 |
| Spark 4.0 계열은 지원 종료 | 4.0은 2026-11-23에 지원 종료([endoflife.date](https://endoflife.date/apache-spark)) | 이 코스는 4.3.0 기준. 장기 지원이 필요하면 3.5 LTS(2027-11 종료) |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `FAIL: Java 17 또는 21 필요` | 기본 java가 다른 버전 | `java -version`, `ls /usr/lib/jvm` |
| `JAVA_GATEWAY_EXITED` | JVM이 시작 직후 종료(Java 없음·메모리 부족) | `cat lab-workspaces/spark/spy-stderr.log` |
| 첫 실행이 10초 넘게 걸림 | JVM 시작과 클래스 로딩 | 두 번째부터는 SparkSession 생성 약 3~5초가 정상 |
| `ModuleNotFoundError: pyarrow` (UDF 실행 중) | 실행기의 Python worker가 시스템 python3를 씀 | `session()`은 `PYSPARK_PYTHON`을 venv로 지정. 직접 만들 때도 같은 설정 |
| 결과 순서가 실행마다 다름 | 분산 집계는 순서를 보장하지 않음 | `orderBy`를 붙이거나 `show()`처럼 정렬해 출력 |

## 확인 문제

1. `local[2]`에서 드라이버와 실행기는 각각 어떤 프로세스에 있나요?
2. `orders.groupBy("customer").count()`를 실행했는데 Spark UI에 작업이 하나도 없습니다. 왜인가요?
3. LAB 0-2에서 NULL 고객 그룹의 `sum(amount)`가 7인 이유는?
4. PySpark에서 `df.filter(...)`를 부르면 실제 필터 계산은 어느 프로세스에서 일어나나요?

<details><summary>답 보기</summary>

1. 둘 다 Python 프로세스가 띄운 JVM 하나에 있습니다. 드라이버는 계획·스케줄링을, 실행기 스레드 풀(슬롯 2개)은 태스크를 맡습니다.
2. `groupBy().count()`는 DataFrame을 돌려주는 변환일 뿐입니다. `collect`·`show`·`write` 같은 action을 불러야 작업이 생깁니다.
3. NULL 고객 행은 금액 7과 NULL 두 개입니다. `sum`은 NULL을 건너뛰므로 7이고, `count(*)`는 행 수라 2입니다.
4. JVM의 실행기 태스크 안에서 일어납니다. Python은 계획을 전달할 뿐이고, Python UDF를 쓸 때만 실행기가 Python worker에 행을 넘깁니다.

</details>

---

[학습 순서](../learning-path.md) · [다음: 01 실행 모델 →](01-execution-model.md)
