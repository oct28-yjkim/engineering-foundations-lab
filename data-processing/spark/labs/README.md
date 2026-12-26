# Spark 실습 안내 — 환경 함수·도우미·제공 runner

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 행을 키별로 모을 때 데이터가 어디에서 줄고 어디로 이동하는지 추적합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 입력 건수와 고객 수, 집계 합계를 대조하고 실행 계획에서 Exchange를 찾습니다. Python과 Java를 준비합니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 코스 학습 순서](../learning-path.md) · [코스 개요](../README.md)

| 칸 | 내용 |
| --- | --- |
| 목적 | 강의 00~08의 LAB 블록을 한 PC에서 실행하기 위한 환경(`env.sh`)·도우미(`lab_session.py`)·제공 runner(`spark_runner.py`) 안내 |
| 관련 강의 | LAB은 모두 강의 본문 `## 5. LAB`에 있습니다. 시작은 [00 강의 LAB 0-1](../lessons/00-overview-first-job.md#lab-0-1-환경-준비) |
| 구조 | local 모드는 [그림 0-1](../lessons/00-overview-first-job.md#2-구조), standalone 클러스터는 [그림 6-1](../lessons/06-operations.md#2-구조) |
| 제약 | 한 호스트 실행(다중 노드 장애·YARN·Kubernetes·클라우드 저장소 없음). 비용 $0, 디스크 약 1GB, 전체 LAB 약 10분. Java 17/21, Python 3.11+ |

## 1. 환경 함수 (`env.sh`)

저장소 루트에서 `source data-processing/spark/labs/env.sh` 한 번이면 아래 함수가 생깁니다. 기본 `java`가 17·21이 아니면 설치된 21·17을 찾아 `JAVA_HOME`을 바꿉니다(GitHub `ubuntu-latest`의 기본 Java 25 대응).

| 함수 | 하는 일 |
| --- | --- |
| `lab_up` | Java 확인, `lab-workspaces/spark-venv`에 `pyspark[connect]==4.3.0`과 `pandas<3` 설치(처음 약 400MB, 이미 있으면 그대로) |
| `lab_check` | `spark_runner.py --lab all`로 배치·스트리밍 정답 확인 |
| `lab_down` | 아래 별도 프로세스를 모두 멈추고 venv와 `lab-workspaces/spark/` 삭제 |
| `spy` | 표준 입력의 PySpark 코드를 venv 파이썬으로 실행. `lab_session` import 가능, JVM 로그는 `lab-workspaces/spark/spy-stderr.log` |
| `sparkpy` | venv 파이썬 그대로 |
| `cluster_up` · `cluster_down` | standalone master 1 + worker 2(코어 1·1GB씩), `spark://127.0.0.1:7077`, UI 8080~8082 |
| `connect_up` · `connect_down` · `cpy` | Spark Connect 서버(127.0.0.1:15002)와, 프록시 변수를 지우고 붙는 `spy` |
| `history_up` · `history_down` | History Server(127.0.0.1:18080), 이벤트 로그 `lab-workspaces/spark/events` |

`spy`에 `LAB_MASTER=spark://127.0.0.1:7077`을 붙이면 같은 코드가 standalone 클러스터에서 돕니다([06 LAB 6-2](../lessons/06-operations.md#lab-6-2-클러스터에서-실행-실행기-배치와-프로세스)).

## 2. 강의 도우미 (`lab_session.py`)

| 함수 | 하는 일 |
| --- | --- |
| `session(app, ui, conf, master)` | `local[2]` SparkSession. 학습자의 `SPARK_HOME`·conf를 읽지 않고 파일은 `lab-workspaces/spark/` 아래에만. 실행기 Python worker도 venv 파이썬 사용 |
| `show(df)` | `collect()` 결과를 정렬해 한 줄씩(작은 결과에만) |
| `plan(df)` | 물리 계획을 들여쓰기 트리로. 식 ID를 지우고 codegen 연산자 앞에 `* ` |
| `plan_text(df, mode)` | `explain(mode)` 문자열 |
| `stage_rows(spark)` · `sql_metrics(spark, names, ops)` | REST API(`ui=True`)에서 스테이지 태스크·셔플·스필, SQL 연산자 지표 |
| `workdir(name, fresh)` | `lab-workspaces/spark/<name>` 폴더 |

## 3. 제공 runner (`spark_runner.py`)

6행 배치(그룹 집계·일반 조인·NULL 안전 조인)를 손으로 계산한 정답과 비교하고, 파일 소스 → Parquet 싱크 스트리밍을 멈췄다가 같은 체크포인트로 다시 시작해 결과가 이어지는지 확인합니다. `lab_check`가 이것을 씁니다.

```bash
sparkpy data-processing/spark/labs/spark_runner.py --lab all --explain
```

| key | `count(*)` | `count(amount)` | `sum(amount)` |
| --- | --- | --- | --- |
| a | 3 | 2 | 20 |
| b | 1 | 1 | 5 |
| NULL | 2 | 1 | 7 |

- 행: `(1,a,10),(2,a,NULL),(3,b,5),(4,NULL,7),(5,a,10),(6,NULL,NULL)`. 일반 조인 결과 ID는 `1,2,3,5`, NULL 안전 조인은 `1~6`입니다.
- `local[2]`만 쓰고 `SPARK_REMOTE`·`SPARK_HOME`·custom `PYSPARK_SUBMIT_ARGS`가 있으면 거부합니다. 실행 폴더는 `lab-workspaces/spark/run-*`에 남고 자동 삭제하지 않습니다.
- 스트리밍 쿼리 대기 한도는 기본 120초(`--timeout-seconds`로 5~300초).
- 정상 종료·재시작 한 시나리오만 봅니다. 커밋 전 장애와 재실행은 [05 LAB 5-4](../lessons/05-structured-streaming.md#lab-5-4-foreachbatch-재실행-중복과-멱등-쓰기), 실행기 손실은 [06 LAB 6-3](../lessons/06-operations.md#lab-6-3-작업-중-실행기-하나를-강제-종료)입니다.

## 4. 테스트

```bash
python3 -m unittest discover -s data-processing/spark/labs -p "test_*.py" -v
python3 scripts/lab_run.py data-processing/spark          # 강의 LAB 전체
python3 scripts/lab_run.py data-processing/spark 03 05    # 일부 강의만
```

`test_runner_contract.py`는 Spark를 실행하지 않는 정적·mock 계약 테스트, `test_offline_lab.py`는 아래 원리 모형 테스트입니다. 실행 기록은 [검증 기록](validation.md)에 남깁니다.

## 선택 부록: 설치 없는 원리 모형

저장소 루트에서 Python 3.10 이상으로 실행한다. 전체 데이터는 합성이며 원리 실험은 파일을 읽거나 쓰지 않고 네트워크를 사용하지 않는다. Python 자체의 일반적인 import 캐시는 별개다.

```bash
python3 data-processing/spark/labs/offline_lab.py --lab all
python3 -m unittest discover -s data-processing/spark/labs -p "test_offline_lab.py" -v
```

선택 실행값은 `partition-skew`, `merge`, `watermark`, `budget`, `all`이다. `assert` 최적화 제거에 의존하지 않으므로 `python -O`에서도 실험의 핵심 검사 조건은 실행한다.

### A. partition-skew: 부하와 응답시간을 구분

합성 240행을 SHA-256 기반의 **자체** 4개 파티션으로 배치한다. Spark의 Murmur3 해시를 재현한 것이 아니다. hot key만 8개 salt로 분리한 뒤, 원래 key별 `(sum, count)`를 재결합한다. 전후 파티션 행 수와 결과의 일치가 관측값이다.

- salt는 업무 key를 바꾸는 것이 아니라 부분 집계의 내부 key다. 2단계 집계로 원래 key의 결과를 복원한다.
- 부분 집계 `(sum=100,count=1)`과 `(sum=0,count=9)`의 전체 평균은 `10`이다. 부분 평균을 단순 평균하면 `50`으로 틀린다.
- 파티션 행 수의 균등함은 실행시간 단축의 증명이 아니다. 직렬화·셔플·부분 집계 overhead, 값 크기, executor 자원, hot key의 실제 분포를 측정해야 한다.
- 선택 실험: salt 수 1/2/4/8/16을 비교하고, 모든 key에 무조건 salt를 적용했을 때 늘어나는 중간 key 수를 기록한다. median·distinct·ordered aggregation에도 같은 재결합식이 성립하는지 반례를 찾아라.

### B. merge: 버전·동률·삭제의 업무 계약

이 실험은 SQL `MERGE` 구현이 아니다. `(key, business_version)`을 사용하는 별도의 애플리케이션 계약이다. 동일 key에서는 가장 큰 버전이 남고, 관측 가능한 동일 버전의 payload가 충돌하면 거부한다. 동일 배치를 다시 넣어도 상태는 바뀌지 않는다.

- tombstone도 버전을 가진 상태로 보존한다. `delete v3` 다음 `update v2`가 늦게 도착해도 부활하지 않는다.
- `update v4`에 의한 재생성은 이 예제에서는 허용한다. 업무가 금지한다면 계약 자체를 바꿔야 한다.
- source의 중복을 입력 순서로 임의 해결하지 않는다. 실제 Delta 실험에서는 원본 중복 검증, 선택 runtime의 `MERGE` semantics, 동시 writer 충돌, 트랜잭션 경계를 따로 측정한다.
- 최신 상태만 보관하므로 폐기된 과거 버전의 payload와 나중에 온 과거 payload의 불일치까지 증명하지는 못한다. 역사적 충돌 검증에는 별도의 immutable ledger가 필요하다.

### C. watermark: 도착 순서와 event time 분리

정수 초 단위·10초 tumbling window·5초 delay의 **명시적 단일 입력 모델**이다. batch 진입 시점의 `W = 이전 batch까지 관측한 최대 event time - 5`를 쓴다. 이 모델에서는 `t < W`만 버리고 `t == W`는 수용한다. `[start,end)`별 count를 만든 뒤 `end <= W`인 window를 내보내고 마지막에 max event time을 갱신한다.

1. `(e1,2),(e2,12)` 입력: 아직 watermark 없이 수용한다.
2. `(late,3),(boundary,7),(future,25)` 입력: 진입 `W=7`, `late`만 버린다.
3. 빈 batch: `W=20`, `[0,10)` count 2와 `[10,20)` count 1을 내보낸다. `[20,30)` count 1은 남는다.
4. 빈 batch를 반복해도 event time이 진행되지 않으므로 마지막 window는 닫히지 않는다.

이 모델의 경계 비교 연산, batch 시점, multi-input 정책을 Spark의 일반 보장으로 인용하지 않는다. Spark에서는 operator, output mode, trigger, watermark propagation, state cleanup을 고정하고 실제 `lastProgress`/state metrics와 소스로 반증해야 한다. event ID 중복 제거도 구현하지 않았으므로 같은 ID를 두 번 주면 두 번 센다. 임의 미래 heartbeat를 넣는 것은 실제 이벤트 의미와 지연 허용 범위를 바꾸므로 운영 처방으로 쓰지 않는다.

### D. budget: 비용 모델과 강제 중단은 다름

`units = (workers × worker_units_per_hour + driver_units_per_hour) × hours × attempts`로 계산한다. 각 시도가 같은 시간 동안 모든 자원을 사용한다고 가정한 **가상 자원 단위**다. DBU·통화 가격·청구 API가 아니다.

예시 `workers=2, hours=0.5, worker_rate=2, driver_rate=1, cap=4`는 한 번에 `2.5 units`, 전체 재시도 한 번을 더하면 `5 units`다. 첫 시도는 cap 이내이고 두 시도는 초과한다. 이 코드는 리소스를 생성하거나 중단하지 않는다. 저장소·네트워크·idle startup·최소 과금 단위는 제외되어 있다.
