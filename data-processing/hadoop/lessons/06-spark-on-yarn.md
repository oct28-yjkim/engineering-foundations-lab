# 06. Spark on YARN으로 같은 파일을 다르게 읽기

[← 이전: 05 MapReduce](05-mapreduce.md) · [학습 순서](../learning-path.md) · [다음: 07 운영·장애 훈련 →](07-operations-incidents.md)

[앞에서](05-mapreduce.md) 단어를 셀 때 쓴 파일을 그대로 두고 계산 도구만 Spark로 바꿔 봅니다. 단어별 횟수는 같은데, MapReduce가 열 조각으로 읽은 파일을 Spark는 처음에 두 조각으로 읽습니다. 저장된 조각 수가 계산 횟수까지 결정하는 건 아니었네요.

HDFS에는 여전히 블록 열 개가 있습니다. Spark는 이 파일을 읽을 때 한 번에 얼마씩 처리할지 별도로 정합니다. 이 계산 단위를 **파티션**이라고 합니다. Spark도 YARN에서 자원을 빌리도록 한 뒤, 파일을 자르는 설정을 바꿔 실제로 어디에서 몇 번 읽었는지 살펴봅니다.

[용어 사전](../glossary.md) · [공식 문서: Running Spark on YARN (4.3.0)](https://spark.apache.org/docs/4.3.0/running-on-yarn.html) · [Spark 클러스터 모드 개요](https://spark.apache.org/docs/4.3.0/cluster-overview.html) · [Spark 코스](../../spark/README.md)

[Spark 코스](../../spark/README.md)는 한 PC의 `local[2]`와 Standalone 클러스터로 실행 원리를 다룹니다. 이 강의는 그 Spark를 Hadoop 클러스터에 올렸을 때 달라지는 부분(자원 요청, 드라이버 위치, 데이터 지역성, 배포 파일)만 다룹니다.

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- Spark 드라이버·실행기가 YARN의 ApplicationMaster·컨테이너와 어떻게 대응되는지 그림으로 설명합니다.
- client 모드와 cluster 모드에서 드라이버가 어디서 도는지 실행으로 확인합니다.
- 실행기 메모리 요청이 YARN 컨테이너 크기로 바뀌는 계산(오버헤드 + 올림)을 맞힙니다.
- 같은 9.8MB 파일을 MapReduce는 10조각, Spark는 2조각으로 나누는 이유를 설명합니다.
- 이벤트 로그로 태스크의 데이터 지역성(NODE_LOCAL 등)을 확인합니다.

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Spark on YARN | 외부 인력 사무소를 쓰는 주방 | Spark가 계산에 쓸 CPU와 메모리를 YARN의 자원 관리자에게 요청하는 실행 방식(`--master yarn`) |
| client 모드 | 주방장이 사무실(게이트웨이)에서 지휘 | 드라이버가 `spark-submit`을 실행한 프로세스 안에서 돎. 결과를 바로 화면에 출력. 대화형·개발용 |
| cluster 모드 | 주방장도 현장 작업대에서 지휘 | 드라이버가 YARN ApplicationMaster 컨테이너 안에서 돎. 제출한 터미널이 끊겨도 계속됨. 운영 배치용 |
| Spark ApplicationMaster | 인력 사무소와 통화하는 담당 | 실행기 컨테이너를 RM에 요청하는 Spark의 AM. cluster 모드면 드라이버도 여기 들어 있음 |
| 메모리 오버헤드(memoryOverhead) | 작업대 주변 여유 공간 | 실행기 JVM 힙 밖에서 쓰는 메모리(스레드 스택, 네트워크 버퍼, Python 워커). 기본 max(384MB, 힙의 10%) |
| spark.yarn.archive | 공구 상자를 창고에 미리 보관 | Spark JAR 묶음을 HDFS에 한 번 올려 두고 매번 업로드하지 않게 하는 설정 |
| 스테이징 폴더(staging) | 작업 서류 임시 보관함 | 제출할 때 앱 파일(Python 파일, 설정, JAR)을 올리는 HDFS 폴더. `/user/<사용자>/.sparkStaging/<앱 ID>` |
| 데이터 지역성 수준(locality level) | 재료와 요리사의 거리 | PROCESS_LOCAL(같은 실행기 메모리) → NODE_LOCAL(같은 노드 디스크) → RACK_LOCAL(같은 랙) → ANY |
| 이벤트 로그(event log) | 주방 기록 일지 | 작업·스테이지·태스크 이벤트를 JSON 줄로 남긴 파일. History Server와 이 LAB 도구가 읽음 |
| maxPartitionBytes | 접시 하나 최대 분량 | 파일을 읽을 때 파티션 하나의 최대 바이트(`spark.sql.files.maxPartitionBytes`, 기본 128MB) |

## 2. 구조

**그림 6-1. 물리 구조: client 모드와 cluster 모드의 드라이버 위치**

```mermaid
flowchart TB
    subgraph CLIENT["client (게이트웨이)"]
        SS["spark-submit<br/>/opt/spark (Spark 4.3.0)"]
        DRVC["드라이버 (client 모드)"]
    end
    subgraph RMN["resourcemanager"]
        RM["ResourceManager"]
    end
    subgraph WA["worker (한 대)"]
        AM["Spark AM 컨테이너<br/>cluster 모드면 드라이버 포함"]
    end
    subgraph WB["worker (다른 두 대)"]
        E1["실행기 컨테이너 1<br/>512MB 힙 + 384MB 오버헤드"]
        E2["실행기 컨테이너 2"]
    end
    HDFS[("HDFS<br/>입력 블록 · /spark/spark-libs.jar · /spark-logs")]
    SS -->|"앱 제출"| RM
    SS --- DRVC
    RM -->|"AM 컨테이너"| AM
    AM -->|"실행기 컨테이너 요청"| RM
    DRVC -.->|"태스크 배정 (client 모드)"| E1
    AM -.->|"태스크 배정 (cluster 모드)"| E2
    E1 -->|"블록 로컬 읽기"| HDFS
    E2 -->|"블록 로컬 읽기"| HDFS
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class E1,E2,SS proc
    class RM,AM,DRVC ctrl
    class HDFS store
```

| 구성 요소 | client 모드 | cluster 모드 |
| --- | --- | --- |
| 드라이버 | 게이트웨이의 `spark-submit` 프로세스 | AM 컨테이너 안(워커 노드) |
| Spark AM | 실행기 요청만(`ExecutionLauncher`), 메모리 `spark.yarn.am.memory`(기본 512MB) | 드라이버 겸 AM, 메모리 `spark.driver.memory`(기본 1GB) |
| 실행기 | YARN 컨테이너(NodeManager가 띄운 JVM) | 같음 |
| 결과 출력(`print`) | 제출한 터미널 | AM 컨테이너의 stdout 로그(`yarn logs`) |
| 터미널이 끊기면 | 앱도 끝남 | 앱은 계속 |

이 LAB의 게이트웨이(`client`)에는 Spark 배포본이 `spark-dist` 볼륨으로 `/opt/spark`에 들어갑니다([compose.yaml](../labs/compose.yaml)). `apache/spark:4.3.0-java17` 이미지의 파일을 복사만 하고, 실행은 Hadoop 이미지 안에서 합니다. 실행기의 Python은 워커 노드의 `python3`(3.12)이고 드라이버(게이트웨이)도 같은 이미지라 버전이 맞습니다. PySpark는 드라이버와 실행기의 Python 부 버전이 다르면 실패합니다.

**그림 6-2. 논리 구조: 같은 HDFS 파일, 다른 분할**

```mermaid
flowchart LR
    F["words.txt 9,793,185 B<br/>HDFS 블록 1MB × 10"]
    F -->|"FileInputFormat: 블록마다 분할"| MR["MapReduce<br/>맵 태스크 10개"]
    F -->|"maxSplitBytes = min(128MB, max(4MB, 총량 / 병렬도))"| SP["Spark DataFrame<br/>파티션 2개 (병렬도 2)"]
    F -->|"maxPartitionBytes = 1MB"| SP2["Spark DataFrame<br/>파티션 10개"]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class F store
```

Spark SQL 파일 소스는 HDFS 블록 경계를 그대로 쓰지 않습니다. 파티션 크기 = `min(maxPartitionBytes, max(openCostInBytes, (총 바이트 + 파일 수 × openCostInBytes) ÷ 기본 병렬도))`입니다. 이 LAB은 실행기 2개 × 코어 1개라 병렬도 2이고, (9.79MB + 4MB) ÷ 2 ≈ 6.9MB씩이라 파티션 2개가 됩니다. 블록 경계를 넘는 파티션은 여러 블록을 읽으므로, 선호 위치는 가장 많은 바이트를 가진 노드로 정합니다.

## 3. 동작 흐름

**그림 6-3a. 동작 흐름: 클라이언트 모드에서 실행기 등록**

```mermaid
sequenceDiagram
    autonumber
    participant S as spark-submit (client, 드라이버)
    participant H as HDFS
    participant RM as ResourceManager
    participant AM as Spark AM (ExecutionLauncher)
    participant E as 실행기 컨테이너 2개
    S->>H: 스테이징 폴더에 pyspark.zip · py4j · 앱 파일 업로드 (Spark JAR는 spark.yarn.archive 재사용)
    S->>RM: 애플리케이션 제출 (유형 SPARK, 큐)
    RM->>AM: AM 컨테이너 시작
    AM->>RM: 실행기 2개 요청 (선호 노드 = 입력 블록 위치)
    RM-->>AM: 컨테이너 배정
    AM->>E: CoarseGrainedExecutorBackend 실행
    E->>S: 드라이버에 등록 (RPC)
```

드라이버에 등록된 실행기가 태스크를 받아 블록을 읽습니다.

**그림 6-3b. 동작 흐름: 태스크 처리와 컨테이너 반환**

```mermaid
sequenceDiagram
    autonumber
    participant S as spark-submit (client, 드라이버)
    participant H as HDFS
    participant RM as ResourceManager
    participant E as 실행기 컨테이너 2개
    S->>E: 태스크 배정 (지역성 대기 spark.locality.wait 3초)
    E->>H: 블록 읽기 (같은 노드 디스크)
    E-->>S: 결과 · 셔플 상태
    S->>RM: 종료 → 컨테이너 반납, 스테이징 폴더 삭제
```

1. 실행기는 앱이 끝날 때까지 컨테이너를 붙잡고 있습니다(MapReduce처럼 태스크마다 컨테이너를 새로 받지 않음). 그래서 Spark는 태스크 시작이 빠르지만, 쉬는 실행기도 큐 자원을 차지합니다. 쉬는 실행기를 돌려주려면 동적 할당(`spark.dynamicAllocation.enabled`)을 켭니다.
2. 실행기 컨테이너 크기 = 힙(`--executor-memory`) + 오버헤드(max(384MB, 힙 × 0.10))를 YARN 최소 할당(이 LAB 256MB) 배수로 올림. 512MB 힙이면 512 + 384 = 896 → 1,024MB입니다.
3. 드라이버는 태스크를 줄 때 데이터가 있는 실행기를 `spark.locality.wait`(기본 3초) 동안 기다립니다. 그래도 자리가 없으면 한 단계 먼 수준(NODE → RACK → ANY)으로 넓힙니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 명령·설정 |
| --- | --- |
| YARN에 제출 | `spark-submit --master yarn --deploy-mode client\|cluster app.py` |
| 큐 지정 | `--queue etl` |
| 실행기 수·크기 | `--num-executors 2 --executor-memory 512m --executor-cores 1` |
| Spark JAR 재사용 | `--conf spark.yarn.archive=hdfs:///spark/spark-libs.jar` |
| 이벤트 로그 남기기 | `--conf spark.eventLog.enabled=true --conf spark.eventLog.dir=hdfs:///spark-logs` |
| cluster 모드 드라이버 출력 | `yarn logs -applicationId ID -log_files stdout` |
| 파일 분할 크기 | `--conf spark.sql.files.maxPartitionBytes=1m` |
| 동적 할당 | `spark.dynamicAllocation.enabled=true` + `spark.dynamicAllocation.shuffleTracking.enabled=true`(외부 셔플 서비스 없이) |
| 이 코스 도구 | `spark_up`(배포본 준비), `ywatch spark-wordcount`, `hx python3 /opt/efl/tools/sparklog.py 이벤트로그` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　애플리케이션 실행 방식 → 드라이버와 실행기의 위치

1. **Skydive에 요청** “이 실습에서 ‘애플리케이션 실행 방식’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 6-1. Spark 배포본 준비와 버전’입니다.
3. **결과 확인** **드라이버와 실행기의 위치**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** client 모드와 cluster 모드에서 드라이버는 각각 어디서 돌고, 제출한 터미널을 닫으면 어떻게 되나요?

실행기 계획 · 출력 대조 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 6-1. Spark 배포본 준비와 버전

```bash
spark_up
hx bash -c '/opt/spark/bin/spark-submit --version 2>&1 | grep -E "version [0-9]|Using Scala"
ls /opt/spark/jars | grep -E "^hadoop-client-(api|runtime)"
echo "Spark JAR $(ls /opt/spark/jars | wc -l)개, $(du -sh /opt/spark/jars | cut -f1)"'
```

예상 출력:

<!-- lab: expect -->
```text
Spark 4.3.0 준비: client:/opt/spark
   /___/ .__/\_,_/_/ /_/\_\   version 4.3.0
Using Scala version 2.13.18, OpenJDK 64-Bit Server VM, 17.0.18
hadoop-client-api-3.5.0.jar
hadoop-client-runtime-3.5.0.jar
Spark JAR 280개, 462M
```

- `spark_up`은 `apache/spark:4.3.0-java17` 이미지(약 800MB, 처음 한 번)에서 `/opt/spark`를 볼륨으로 복사합니다.
- Spark 4.3.0 배포본에는 Hadoop 3.5.0 클라이언트(`hadoop-client-api`·`runtime`)가 들어 있습니다. 서버(이 클러스터)와 같은 3.5.0이라 HDFS·YARN 프로토콜 호환을 따로 맞출 필요가 없습니다.

### LAB 6-2. Spark JAR 묶음을 HDFS에 한 번 올리기

```bash
hx bash -c 'cd /tmp && jar cf0 spark-libs.jar -C /opt/spark/jars .
hdfs dfs -mkdir -p /spark /spark-logs && hdfs dfs -chmod 1777 /spark-logs
hdfs dfs -put -f /tmp/spark-libs.jar /spark/spark-libs.jar
hdfs dfs -du -s -h /spark/spark-libs.jar' 2>/dev/null
```

예상 출력:

<!-- lab: expect -->
```text
460.7 M  921.5 M  /spark/spark-libs.jar
```

`spark.yarn.archive`나 `spark.yarn.jars`를 지정하지 않으면 `spark-submit`이 매번 `/opt/spark/jars` 전체(약 460MB)를 압축해 스테이징 폴더에 올립니다. 앱마다 수백 MB를 쓰고 지우는 셈이라 [공식 문서](https://spark.apache.org/docs/4.3.0/running-on-yarn.html#preparations)도 HDFS에 한 번 올려 두기를 권합니다. NodeManager는 이 파일을 노드 로컬 캐시에 받아 두고 재사용합니다.

### LAB 6-3. client 모드: 드라이버는 게이트웨이에

[05 강의](05-mapreduce.md)와 같은 말뭉치를 만들고, [spark_wordcount.py](../labs/jobs/spark_wordcount.py)로 셉니다. 이 스크립트는 상위 3단어와 드라이버·실행기 호스트를 출력합니다. 실행하는 동안 `ywatch`로 YARN 쪽에서 컨테이너를 셉니다.

```bash
hx bash -c 'python3 /opt/efl/jobs/gen_words.py 200000 > /tmp/words.txt
hdfs dfs -rm -r -f -skipTrash /user/hadoop/l06 >/dev/null; hdfs dfs -mkdir -p /user/hadoop/l06
hdfs dfs -D dfs.blocksize=1048576 -put -f /tmp/words.txt /user/hadoop/l06/words.txt' 2>/dev/null
SUBMIT="/opt/spark/bin/spark-submit --master yarn --conf spark.yarn.archive=hdfs:///spark/spark-libs.jar"
SUBMIT+=" --conf spark.eventLog.enabled=true --conf spark.eventLog.dir=hdfs:///spark-logs --conf spark.eventLog.compress=false"
SUBMIT+=" --num-executors 2 --executor-memory 512m --executor-cores 1"
hx bash -c "$SUBMIT --deploy-mode client /opt/efl/jobs/spark_wordcount.py /user/hadoop/l06/words.txt /user/hadoop/l06/out-client" \
  > /tmp/l06-client.out 2>/tmp/l06-client.err &
ywatch spark-wordcount
wait
cat /tmp/l06-client.out
```

예상 출력:

<!-- lab: expect -->
```text
상태 변화: ACCEPTED → RUNNING → FINISHED
최대 동시 컨테이너 3 (메모리 3072MB, vCPU 3)
입력 파티션: 2
hadoop 444507
spark 222394
yarn 147781
드라이버 호스트: client | master: yarn | deploy-mode: client
실행기 호스트: worker
```

- 실행기 호스트 줄은 실행마다 달라 예상 출력에서 `worker`까지만 비교합니다. 이번 실측은 `worker1 worker3`이었습니다.
- YARN에는 AM 1개 + 실행기 2개 = 컨테이너 3개, 메모리 3,072MB가 잡혔습니다. AM은 `spark.yarn.am.memory` 512MB + 오버헤드 384MB = 896 → 1,024MB, 실행기도 512 + 384 = 896 → 1,024MB입니다(YARN 최소 할당 256MB 배수로 올림).
- 드라이버 호스트가 `client`입니다. `print` 결과가 이 터미널에 바로 나온 이유입니다. 실행기 두 개가 어느 워커에 갈지는 실행마다 다릅니다.
- 입력 파티션이 2개입니다. 그림 6-2의 공식대로 실행기 코어 2개에 맞춰 약 6.9MB씩 나눴습니다. MapReduce는 같은 파일을 블록마다 맵 10개로 나눴습니다.

### LAB 6-4. MapReduce 결과와 같은가

```bash
hx bash -c 'python3 /opt/efl/jobs/wc_mapper.py < /tmp/words.txt | sort | python3 /opt/efl/jobs/wc_reducer.py | sort > /tmp/oracle.tsv
hdfs dfs -cat "/user/hadoop/l06/out-client/part-*" | sort > /tmp/spark.tsv
wc -l < /tmp/spark.tsv
diff /tmp/oracle.tsv /tmp/spark.tsv && echo "Spark 결과 = MapReduce 방식 정답"
hdfs dfs -ls -C /user/hadoop/l06/out-client | sed -E "s/part-([0-9]+)-.*/part-\1-<UUID>.csv/"' 2>/dev/null
```

예상 출력:

<!-- lab: expect -->
```text
20
Spark 결과 = MapReduce 방식 정답
/user/hadoop/l06/out-client/_SUCCESS
/user/hadoop/l06/out-client/part-00000-<UUID>.csv
```

- 결과는 같고 출력 형식만 다릅니다. Spark DataFrame 쓰기도 Hadoop 출력 커미터(`FileOutputCommitter`)를 써서 성공하면 `_SUCCESS`를 남깁니다. 파일 이름에 작업 UUID가 붙고, 파일 수는 마지막 스테이지 파티션 수(AQE가 합친 결과)를 따릅니다. 출력 파일 수·커밋 규칙은 [Spark 08 강의](../../spark/lessons/08-tables-writes.md)에서 다룹니다.

### LAB 6-5. cluster 모드 + 블록 크기 파티션 + 지역성

이번에는 드라이버를 클러스터 안으로 보내고, 파티션을 1MB로 잘라 블록과 맞춥니다.

```bash
hx bash -c "$SUBMIT --deploy-mode cluster --conf spark.sql.files.maxPartitionBytes=1m \
  /opt/efl/jobs/spark_wordcount.py /user/hadoop/l06/words.txt /user/hadoop/l06/out-cluster" > /tmp/l06-cluster.out 2>/tmp/l06-cluster.err
grep -E "final status" /tmp/l06-cluster.err | tail -1
APP=$(grep -o 'application_[0-9]*_[0-9]*' /tmp/l06-cluster.err | tail -1)
sleep 5   # 로그 모으기(앱 종료 후 업로드) 대기
hx bash -c "yarn logs -applicationId $APP -log_files stdout 2>/dev/null | grep -E '입력 파티션|드라이버 호스트|^hadoop '"
hx python3 /opt/efl/tools/sparklog.py "/spark-logs/eventlog_v2_${APP}_1" 2>/dev/null | grep -E "스테이지 0:"
```

예상 출력:

<!-- lab: expect match=regex -->
```text
final status: SUCCEEDED
입력 파티션: 10
^hadoop 444507
드라이버 호스트: worker[123] \| master: yarn \| deploy-mode: cluster
스테이지 0: 태스크 10 \| NODE_LOCAL=\d+
```

- `deploy-mode: cluster`에서 드라이버 호스트는 워커 중 하나(AM 컨테이너가 뜬 곳)입니다. `spark-submit` 터미널에는 상태 보고만 나오고, `print` 결과는 AM 컨테이너의 stdout 로그에 남아 `yarn logs`로 읽습니다.
- 예상 출력은 정규식입니다(드라이버 호스트·지역성 수가 실행마다 달라질 수 있음). 실측은 `드라이버 호스트: worker2`, `스테이지 0: 태스크 10 | NODE_LOCAL=10`이었습니다.
- 파티션 10개 = 블록 10개. 첫 스테이지(파일 읽기) 태스크 10개가 모두 `NODE_LOCAL`, 즉 실행기와 같은 노드 디스크의 블록을 읽었습니다. 복제 2개 중 하나는 늘 worker3에, 다른 하나는 worker1·2 중 하나에 있으므로([02 강의](02-hdfs-replication-failure.md)) 실행기가 서로 다른 두 노드에 뜨면 모든 블록에 같은 노드 복제본이 있습니다. 두 실행기가 worker1(또는 worker2) 한 곳에 몰리면 다른 rack1 노드에만 있는 블록은 3초(`spark.locality.wait`)를 기다린 뒤 `RACK_LOCAL`로 읽습니다.
- cluster 모드 이벤트 로그 폴더 이름에는 시도 번호(`_1`)가 붙습니다. [sparklog.py](../labs/tools/sparklog.py)는 그 폴더의 `events_*` 파일을 읽어 스테이지별 지역성을 셉니다. 이벤트 로그는 `spark.eventLog.compress=false`로 써야 이 도구로 읽을 수 있습니다(4.3 기본은 zstd 압축).

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 드라이버·실행기 Python 부 버전이 같아야 함 | PySpark 워커가 드라이버와 직렬화 형식을 맞춤 | 모든 노드에 같은 Python(또는 `--archives`로 conda·venv 묶음 배포) + `PYSPARK_PYTHON` |
| 실행기 크기 = 힙 + 오버헤드, 그리고 올림 | YARN은 컨테이너 전체 메모리를 감시 | 512MB 힙도 1GB 컨테이너. 작게 여러 개보다 코어 2~5개짜리 실행기가 효율적 |
| 오버헤드를 넘으면 YARN이 실행기를 죽임 | Python 워커·Arrow 버퍼·네트워크 버퍼는 힙 밖 | `exceeding memory limits ... Consider boosting spark.executor.memoryOverhead`면 오버헤드를 늘림 |
| 쉬는 실행기도 자원을 차지 | 실행기는 앱이 끝날 때까지 컨테이너 유지 | 동적 할당 + `shuffleTracking`(외부 셔플 서비스 없이) 또는 NodeManager에 `spark_shuffle` 보조 서비스 |
| client 모드는 게이트웨이에 묶임 | 드라이버가 제출 프로세스 안 | 운영 배치는 cluster 모드. 게이트웨이와 클러스터 사이 방화벽도 드라이버 포트를 열어야 함(client 모드) |
| 파일 분할이 블록과 다름 | Spark SQL 파일 소스는 바이트 기준으로 분할 | 지역성이 중요하면 `maxPartitionBytes`를 블록 크기와 맞추거나 병렬도를 늘림 |
| Spark JAR 매번 업로드 | `spark.yarn.archive` 없음 | LAB 6-2처럼 HDFS에 한 번. Spark 버전을 올릴 때 묶음도 교체 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `Python in worker has different version ... than that in driver` | 노드마다 Python 버전 다름 | `hon worker1 python3 --version`, `hx python3 --version` |
| 앱이 `ACCEPTED`에서 멈춤 | AM 컨테이너 자리 없음(큐 한도, 다른 앱) | `yrm "apps?states=ACCEPTED" '.apps.app[0].diagnostics'` |
| `Container killed by YARN for exceeding physical memory limits` | 실행기 오버헤드 부족 | `yarn logs -applicationId ID`의 진단, `spark.executor.memoryOverhead` |
| cluster 모드인데 결과 출력이 안 보임 | `print`는 AM 컨테이너 stdout | `hx yarn logs -applicationId ID -log_files stdout` |
| 제출마다 수백 MB 업로드로 느림 | `spark.yarn.archive` 미지정 | 제출 로그의 `Uploading resource ... __spark_libs__` |
| 태스크가 모두 `ANY`·`RACK_LOCAL` | 실행기가 블록 없는 노드에만 뜸, 지역성 대기 짧음 | `sparklog.py`, `hx python3 /opt/efl/tools/hview.py blocks 입력` |

## 확인 문제

1. client 모드와 cluster 모드에서 드라이버는 각각 어디서 돌고, 제출한 터미널을 닫으면 어떻게 되나요?
2. `--executor-memory 2g`, YARN 최소 할당 1024MB이면 실행기 컨테이너는 몇 MB인가요?
3. LAB 6-3에서 같은 파일을 MapReduce는 10개, Spark는 2개로 나눈 이유는?
4. Spark를 YARN 위에서 돌릴 때 MapReduce 대비 장점과, 큐 관점의 단점을 하나씩 들어 보세요.
5. 실행기 10개가 쉬는 동안에도 큐를 차지합니다. 어떻게 돌려주게 하나요?

<details><summary>답 보기</summary>

1. client 모드는 `spark-submit`을 실행한 게이트웨이 프로세스 안, cluster 모드는 YARN AM 컨테이너 안입니다. client 모드에서 터미널을 닫으면 드라이버가 죽어 앱이 끝나고, cluster 모드는 계속 실행됩니다.
2. 오버헤드 max(384MB, 2,048 × 0.1 = 204.8MB) = 384MB, 합계 2,432MB를 1024 배수로 올려 3,072MB입니다.
3. MapReduce는 HDFS 블록(1MB)마다 입력 분할 하나를 만들고, Spark SQL 파일 소스는 (총 바이트 + 파일 수 × 4MB) ÷ 병렬도(2)와 128MB 중 작은 값으로 나눠 약 6.9MB씩 2개를 만들기 때문입니다.
4. 장점: 실행기를 유지하며 태스크를 빠르게 시작하고, 여러 단계를 메모리·셔플 재사용으로 이어 갑니다. 단점: 실행기가 앱이 끝날 때까지 컨테이너를 붙잡아 쉬는 동안에도 큐 자원을 씁니다.
5. 동적 할당(`spark.dynamicAllocation.enabled=true`)을 켜고, 셔플 파일을 지키기 위해 `shuffleTracking.enabled=true`나 NodeManager의 Spark 외부 셔플 서비스를 씁니다. 쉬는 시간이 `executorIdleTimeout`(기본 60초)을 넘으면 실행기를 반납합니다.

</details>

---

[← 이전: 05 MapReduce](05-mapreduce.md) · [학습 순서](../learning-path.md) · [다음: 07 운영·장애 훈련 →](07-operations-incidents.md)
