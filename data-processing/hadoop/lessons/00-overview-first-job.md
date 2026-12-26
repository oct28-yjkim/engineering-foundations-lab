# 00. 세 줄짜리 파일로 Hadoop의 일을 따라가 보기

[학습 순서](../learning-path.md) · [다음: 01 HDFS 구조 →](01-hdfs-architecture.md)

아래 세 줄에서 `hadoop`이 몇 번 나오는지 세어 볼까요?

> hadoop yarn hdfs<br>
> hadoop spark<br>
> hadoop

한 줄에 한 번씩, 모두 세 번입니다. 지금은 눈으로 세는 편이 빠릅니다. 그런데 이 세 줄이 서로 다른 컴퓨터에 쌓인 어제 하루치 검색 기록이라면 어떨까요? 기록을 한곳에 다 모으려면 단어를 세기도 전에 파일을 옮기느라 한참 걸릴 겁니다.

기록을 가진 컴퓨터가 각자 단어를 세고, 마지막에 단어별로 횟수를 더하면 어떨까요? 이게 **MapReduce**의 기본 아이디어입니다. 여러 컴퓨터에 파일을 나눠 보관하는 일은 **HDFS**가, 계산에 쓸 메모리와 CPU를 나눠 주는 일은 **YARN**이 맡습니다.

오늘은 이 과정을 [세 줄짜리 파일로 확인합니다](#lab-0-4-첫-mapreduce-작업-wordcount). 입력이 작아서 실제로는 한 곳에서 읽고 셉니다. 손으로 직접 해 보려면 [실습 환경을 띄우는 단계](#lab-0-1-클러스터-띄우기)부터 따라오세요. 같은 방식으로 20만 줄을 나눠 세는 실험은 [05강](05-mapreduce.md)에서 이어집니다.

[용어 사전](../glossary.md) · [공식 문서: Hadoop 3.5.0](https://hadoop.apache.org/docs/r3.5.0/) · [클러스터 설정](https://hadoop.apache.org/docs/r3.5.0/hadoop-project-dist/hadoop-common/ClusterSetup.html)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- HDFS·YARN·MapReduce가 각각 어떤 프로세스로 어느 노드에서 도는지 그림으로 설명합니다.
- `lab_up`으로 Hadoop 3.5.0 클러스터를 띄우고, 노드마다 실제로 떠 있는 데몬을 확인합니다.
- 첫 MapReduce 작업(wordcount)을 실행하고 결과 파일이 HDFS 어디에 생기는지 봅니다.
- 코스 전체(00~07)와 [Spark 코스](../../spark/README.md)가 어디서 만나는지 압니다.

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Hadoop | 큰 창고 + 일꾼 배정 사무소 + 작업 방식 | HDFS·YARN·MapReduce·Common(공통 라이브러리)을 묶은 Apache 프로젝트. 3.5.0은 2026-04-02 출시 |
| HDFS | 여러 창고에 나눠 보관하는 물류 시스템 | Hadoop 분산 파일 시스템. 파일을 블록으로 잘라 여러 서버 디스크에 복제본으로 저장 |
| 블록(block) | 상자 하나 | HDFS 파일을 자른 단위. 기본 128MB(`dfs.blocksize`). 마지막 블록은 남은 크기만큼만 차지 |
| 복제본(replica) | 같은 상자를 다른 창고에 하나 더 | 같은 블록을 다른 서버에 둔 사본. 기본 3개(`dfs.replication`), 이 LAB은 2개 |
| NameNode | 창고 장부 담당자 | 어떤 파일이 어떤 블록으로, 블록이 어느 서버에 있는지 메모리에 들고 있는 HDFS 관리 프로세스 |
| DataNode | 창고 하나 | 블록을 실제 디스크에 저장하고 읽기·쓰기를 처리하는 HDFS 워커 프로세스 |
| YARN | 일꾼 배정 사무소 | 여러 서버의 메모리와 CPU를 작업별로 배정하는 시스템(Yet Another Resource Negotiator) |
| ResourceManager | 배정 사무소장 | 클러스터 전체 자원을 보고 어느 노드에 컨테이너를 줄지 정하는 YARN 관리 프로세스 |
| NodeManager | 현장 반장 | 노드마다 하나. 받은 컨테이너를 실제로 띄우고 자원 사용을 감시 |
| 컨테이너(container) | 일꾼 한 명에게 준 작업대 | YARN이 나눠 준 "메모리 N MB + vCPU M개" 묶음과 그 안에서 도는 프로세스. Docker 컨테이너와 다른 개념 |
| ApplicationMaster | 작업 현장 감독 | 애플리케이션마다 하나. 필요한 컨테이너를 ResourceManager에 요청하고 태스크를 지휘 |
| MapReduce | 나눠서 세고(Map) 모아서 합치는(Reduce) 방식 | 입력을 조각마다 처리하는 맵 태스크와, 키별로 모아 합치는 리듀스 태스크로 된 일괄 처리 모델 |
| 게이트웨이 노드(gateway) | 사무소 접수 창구 | 데이터를 저장하지 않고 `hdfs`·`yarn`·`spark-submit` 명령만 실행하는 클라이언트 서버. 이 LAB의 `client` |
| 랙(rack) | 같은 건물에 있는 창고들 | 같은 네트워크 스위치에 묶인 서버 무리. HDFS는 복제본을 다른 랙에도 두어 랙 전체 장애에 대비 |

## 2. 구조

이 코스의 LAB이 실제로 띄우는 클러스터입니다. 운영 클러스터는 서버 한 대가 노드 하나지만, 여기서는 Docker 컨테이너 하나가 노드 하나입니다. 이름(호스트 이름)도 운영과 같은 역할 이름을 씁니다.

**그림 0-1. 물리 구조: LAB 클러스터(한 PC의 컨테이너 7개)**

```mermaid
flowchart TB
    USER["터미널<br/>hx · hon 함수"]
    subgraph HOST["호스트 (Docker 네트워크 efl-hadoop_default)"]
        subgraph MASTERS["관리 노드"]
            NN["namenode<br/>NameNode :8020 · 웹 9870"]
            RM["resourcemanager<br/>ResourceManager :8032 · 웹 8088"]
            JHS["historyserver<br/>JobHistoryServer 웹 19888"]
        end
        subgraph RACK1["/rack1"]
            W1["worker1<br/>DataNode + NodeManager"]
            W2["worker2<br/>DataNode + NodeManager"]
        end
        subgraph RACK2["/rack2"]
            W3["worker3<br/>DataNode + NodeManager"]
        end
        CL["client (게이트웨이)<br/>hdfs · yarn · mapred · spark-submit"]
        D1[("worker 디스크<br/>/tmp/hadoop-hadoop/dfs/data")]
    end
    USER -->|"docker compose exec"| CL
    CL -->|"메타데이터 RPC"| NN
    CL -->|"앱 제출"| RM
    CL -->|"블록 읽기·쓰기"| W1
    W1 -.->|"하트비트·블록 보고"| NN
    W3 -.->|"하트비트·컨테이너 상태"| RM
    W2 -->|"블록 파일"| D1
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class W1,W2,W3,CL proc
    class NN,RM,JHS ctrl
    class D1 store
    class USER ext
```

| 노드 | 떠 있는 프로세스 | 하는 일 | 운영 클러스터에서는 |
| --- | --- | --- | --- |
| namenode | NameNode | 파일 이름·디렉터리·블록 위치 장부(메모리 + fsimage·edits 파일) | 보통 2대(Active·Standby) + JournalNode 3대([03 강의](03-namenode-metadata.md)) |
| resourcemanager | ResourceManager | 컨테이너 배정, 큐 관리 | 보통 2대(Active·Standby), ZooKeeper로 선출 |
| historyserver | JobHistoryServer | 끝난 MapReduce 작업의 기록·로그 보관 | 1대 |
| worker1~3 | DataNode + NodeManager | 블록 저장 + 컨테이너 실행. 같은 서버에 두어 "데이터가 있는 곳에서 계산" | 수십~수천 대 |
| client | (명령 실행 때만 JVM) | 사용자가 명령을 내리는 곳. 데이터는 저장하지 않음 | 게이트웨이·에지 노드 |

**그림 0-2. 논리 구조: Hadoop 계층과 이 코스의 지도**

```mermaid
flowchart LR
    subgraph APPS["처리 엔진"]
        MR["MapReduce 05"]
        SP["Spark 06"]
    end
    subgraph RES["자원 관리"]
        YARN["YARN 04<br/>큐 · 컨테이너"]
    end
    subgraph STORE["저장"]
        HDFS["HDFS 01 · 02<br/>블록 · 복제본"]
        META["NameNode 장부 03<br/>fsimage · edits"]
    end
    OPS["운영 07<br/>스냅샷 · 할당량 · 디커미션"]
    MR -->|"컨테이너 요청"| YARN
    SP -->|"컨테이너 요청"| YARN
    MR -->|"입력·출력 파일"| HDFS
    SP -->|"입력·출력 파일"| HDFS
    HDFS -->|"이름·위치"| META
    OPS -.->|"관측·조정"| HDFS
    OPS -.->|"관측·조정"| YARN
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class HDFS,META store
    class YARN,OPS ctrl
```

| 강의 | 주제 | 대표 LAB(실측) |
| --- | --- | --- |
| [01](01-hdfs-architecture.md) | NameNode·DataNode·블록, 디스크 위의 블록 파일 | 6.9MB 파일 = 1MB 블록 7개, 블록 파일 + 체크섬 파일 8,199바이트 |
| [02](02-hdfs-replication-failure.md) | 쓰기 파이프라인, 랙 배치, 노드 손실·손상 복제본 | worker3 혼자인 랙이 모든 블록을 받음, 노드 정지 60초 뒤 재복제 |
| [03](03-namenode-metadata.md) | fsimage·edits, 체크포인트, 안전 모드, 작은 파일 | edits 안의 연산 기록, 재시작 후 안전 모드 약 13초 |
| [04](04-yarn-resources.md) | ResourceManager·NodeManager·ApplicationMaster, 큐 | etl 큐 최대 50% = 컨테이너 3개(vCPU가 병목) |
| [05](05-mapreduce.md) | 맵 → 셔플·정렬 → 리듀스, 컴바이너, 재시도 | 컴바이너로 셔플 16,193,305바이트 → 2,763바이트 |
| [06](06-spark-on-yarn.md) | Spark를 YARN·HDFS 위에서 실행 | client·cluster 모드 드라이버 위치, 파티션 2개 vs 10개 |
| [07](07-operations-incidents.md) | 휴지통·스냅샷·할당량·디커미션, 장애 훈련 | 공간 할당량 10MB에 6바이트 파일도 거부, 손상 복제본 복구가 멈추는 랙 배치 |

## 3. 동작 흐름

**그림 0-3a. 동작 흐름: wordcount 작업 제출과 실행 준비**

```mermaid
sequenceDiagram
    autonumber
    participant C as client (hadoop jar)
    participant NN as NameNode
    participant RM as ResourceManager
    participant NM as NodeManager (worker)
    participant AM as MRAppMaster (컨테이너)
    C->>NN: 입력 파일의 블록 목록 조회 (입력 분할 계산)
    C->>NN: 작업 JAR·설정을 HDFS 스테이징 폴더에 쓰기
    C->>RM: 애플리케이션 제출 (큐 default)
    RM->>NM: ApplicationMaster 컨테이너 시작
    NM->>AM: MRAppMaster JVM 실행
```

작업을 맡은 MRAppMaster가 준비됐습니다. 이제 맵 태스크를 실행할 컨테이너를 요청합니다.

**그림 0-3b. 동작 흐름: 맵과 리듀스를 거쳐 HDFS에 결과 저장**

```mermaid
sequenceDiagram
    autonumber
    participant C as client (hadoop jar)
    participant NN as NameNode
    participant RM as ResourceManager
    participant AM as MRAppMaster (컨테이너)
    participant T as 맵·리듀스 태스크 (컨테이너)
    AM->>RM: 맵 태스크 수만큼 컨테이너 요청 (블록 위치 힌트 포함)
    RM-->>AM: 컨테이너 배정 (가능하면 블록이 있는 노드)
    AM->>T: 맵 태스크 → 셔플 → 리듀스 태스크 실행
    T->>NN: 결과를 HDFS 출력 폴더에 쓰기 (part-r-00000)
    AM->>RM: 완료 보고, 컨테이너 반납
    C->>RM: 상태 조회 (completed successfully)
```

1. 클라이언트는 데이터를 직접 처리하지 않습니다. NameNode에서 블록 목록을 받아 **입력 분할(split)**을 계산하고, 작업 파일을 HDFS에 올린 뒤 ResourceManager에 제출합니다.
2. ResourceManager는 애플리케이션마다 **ApplicationMaster** 컨테이너 하나를 먼저 띄웁니다. MapReduce의 ApplicationMaster 이름은 `MRAppMaster`입니다.
3. ApplicationMaster가 맵 태스크 수만큼 컨테이너를 요청하고, 배정받은 컨테이너에서 맵 → 셔플·정렬 → 리듀스를 진행합니다([05 강의](05-mapreduce.md)).
4. 결과는 HDFS 출력 폴더에 리듀스 태스크 수만큼의 `part-r-NNNNN` 파일과 성공 표시 파일 `_SUCCESS`로 남습니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 명령(게이트웨이 노드에서) |
| --- | --- |
| HDFS 파일 다루기 | `hdfs dfs -put 로컬 HDFS`, `hdfs dfs -ls`, `hdfs dfs -cat`, `hdfs dfs -rm` |
| 블록·복제본 상태 보기 | `hdfs fsck 경로 -files -blocks -locations` ([01](01-hdfs-architecture.md)) |
| 클러스터 용량·노드 상태 | `hdfs dfsadmin -report`, `hdfs dfsadmin -printTopology` |
| YARN 노드·애플리케이션 | `yarn node -list`, `yarn application -list`, `yarn logs -applicationId ID` ([04](04-yarn-resources.md)) |
| MapReduce 작업 제출 | `hadoop jar 예제.jar wordcount 입력 출력`, `mapred streaming ...` ([05](05-mapreduce.md)) |
| Spark 작업 제출 | `spark-submit --master yarn ...` ([06](06-spark-on-yarn.md)) |
| 설정값 확인 | `hdfs getconf -confKey 키` |
| 웹 화면 | NameNode `http://127.0.0.1:9870`, ResourceManager `:8088`, JobHistory `:19888` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　작은 입력 파일과 분할 방식 → 부분 집계와 최종 단어 수

1. **Skydive에 요청** “이 실습에서 ‘작은 입력 파일과 분할 방식’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 0-1. 클러스터 띄우기’입니다.
3. **결과 확인** **부분 집계와 최종 단어 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 이 LAB에서 블록을 실제로 디스크에 저장하는 프로세스는 무엇이고 어느 노드에 있나요?

실행기 계획 · 출력 대조 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

모든 명령은 저장소 루트에서 실행합니다. `hx 명령`은 게이트웨이 노드(`client` 컨테이너)에서, `hon 노드 명령`은 지정한 노드에서 명령을 실행하는 [labs/env.sh](../labs/env.sh)의 함수입니다. 파이프(`|`)나 `*`가 컨테이너 안에서 해석돼야 하면 `hx bash -c '...'`로 감쌉니다. 이 코스의 설정 파일은 [labs/conf 폴더](https://github.com/oct28-yjkim/engineering-foundations-lab/tree/main/data-processing/hadoop/labs/conf)에 있고 모든 노드가 같은 파일을 읽습니다.

### LAB 0-1. 클러스터 띄우기

[준비물](../README.md)을 확인하고, `data-processing` 폴더가 보이는 위치에서 Bash 터미널을 여세요. 첫 줄은 실습 명령을 이 터미널에 불러오고, 둘째 줄은 실습용 서버를 시작합니다. 다음 실습에서도 이 창을 그대로 씁니다.

```bash
source data-processing/hadoop/labs/env.sh
lab_up
```

예상 출력:

<!-- lab: expect -->
```text
Hadoop 3.5.0: DataNode 3, NodeManager 3, 안전 모드 OFF
```

`lab_up`은 `apache/hadoop:3.5.0` 이미지(약 800MB, 처음 한 번 다운로드)로 컨테이너 7개를 띄우고, NameNode 포맷 → DataNode 3개 등록 → NodeManager 3개 등록 → 안전 모드 해제까지 기다립니다. 두 번째부터는 약 25초 걸립니다.

컨테이너는 일곱 개인데 출력에는 3과 3만 보입니다. 두 숫자를 더하면 여섯 대일까요? 아래 목록에서 `worker1` 한 줄에 어떤 이름이 함께 찍히는지 살펴보세요. 참고로 [설정 파일](../labs/compose.yaml)에 있는 여덟 번째 서비스 `spark-dist`는 [06강](06-spark-on-yarn.md)에서 Spark 파일을 준비할 때만 잠시 실행됩니다.

### LAB 0-2. 노드마다 떠 있는 데몬

그림 0-1처럼 관리 노드에는 데몬이 하나씩, 워커에는 DataNode와 NodeManager가 함께 떠 있는지 `jps`(실행 중인 JVM 목록)로 확인합니다.

```bash
for n in namenode resourcemanager historyserver worker1 worker2 worker3 client; do
  printf '%-16s %s\n' "$n" "$(hon "$n" jps | awk '$2 != "Jps" {print $2}' | sort | tr '\n' ' ')"
done
```

예상 출력:

<!-- lab: expect -->
```text
namenode         NameNode
resourcemanager  ResourceManager
historyserver    JobHistoryServer
worker1          DataNode NodeManager
worker2          DataNode NodeManager
worker3          DataNode NodeManager
client
```

- `client`에는 상주 데몬이 없습니다. `hdfs dfs` 같은 명령을 칠 때만 JVM이 잠깐 떴다가 끝납니다.
- 워커에 DataNode와 NodeManager를 같이 두는 것이 Hadoop의 기본 배치입니다. 블록이 있는 노드에서 태스크를 돌리면 네트워크로 데이터를 옮기지 않아도 됩니다(**데이터 지역성**, [05](05-mapreduce.md)·[06](06-spark-on-yarn.md) 강의).

### LAB 0-3. 클러스터가 아는 노드와 랙

```bash
hx hdfs dfsadmin -printTopology
hx bash -c 'yarn node -list 2>/dev/null | sort'
```

예상 출력:

<!-- lab: expect -->
```text
Rack: /rack1
   (efl-hadoop-worker
   (efl-hadoop-worker

Rack: /rack2
   172.18.0.5:9866 (efl-hadoop-worker3-1.efl-hadoop_default) In Service

         Node-Id	     Node-State	Node-Http-Address	Number-of-Running-Containers
Total Nodes:3
   worker1:45454	        RUNNING	     worker1:8042	                           0
   worker2:45454	        RUNNING	     worker2:8042	                           0
   worker3:45454	        RUNNING	     worker3:8042	                           0
```

- 같은 랙 안 노드 순서는 IP 주소 순이라 실행마다 바뀔 수 있습니다. NameNode는 DataNode를 IP 주소로 기억하고, 랙은 [labs/conf/rack.sh](../labs/conf/rack.sh)가 정합니다(`net.topology.script.file.name`). worker3 하나만 `/rack2`에 둔 것은 02·07 강의에서 랙 정책이 만드는 쏠림과 장애를 보기 위해서입니다.
- NodeManager는 `노드:45454` 주소로 등록합니다. 컨테이너가 하나도 없는 상태라 `Number-of-Running-Containers`는 0입니다.

### LAB 0-4. 첫 MapReduce 작업: wordcount

이제 첫머리에서 센 세 줄을 Hadoop에 맡깁니다. 첫 줄이 만든 `/tmp/first.txt`는 아직 명령을 실행한 컴퓨터에만 있습니다. `-put`에서 파일을 HDFS로 보내고, `wordcount`에서 그 파일을 읽어 결과를 `out`에 씁니다. 다시 실행해도 같은 경로를 쓰려고 예제의 이전 `out` 폴더를 먼저 지웁니다. 실습 전용 경로를 그대로 사용하세요.

```bash
hx bash -c 'printf "hadoop yarn hdfs\nhadoop spark\nhadoop\n" > /tmp/first.txt
hdfs dfs -mkdir -p /user/hadoop/l00
hdfs dfs -put -f /tmp/first.txt /user/hadoop/l00/first.txt
hdfs dfs -rm -r -f -skipTrash /user/hadoop/l00/out >/dev/null
hadoop jar /opt/hadoop/share/hadoop/mapreduce/hadoop-mapreduce-examples-3.5.0.jar wordcount \
  /user/hadoop/l00/first.txt /user/hadoop/l00/out 2>&1 | grep -E "Running job|completed successfully|Launched (map|reduce) tasks"
hdfs dfs -ls -C /user/hadoop/l00/out
hdfs dfs -cat /user/hadoop/l00/out/part-r-00000'
```

예상 출력:

<!-- lab: expect -->
```text
2026-12-09 14:24:44 INFO  Job:1726 - Running job: job_1796825109112_0009
2026-12-09 14:24:56 INFO  Job:1765 - Job job_1796825109112_0009 completed successfully
		Launched map tasks=1
		Launched reduce tasks=1
/user/hadoop/l00/out/_SUCCESS
/user/hadoop/l00/out/part-r-00000
hadoop	3
hdfs	1
spark	1
yarn	1
```

마지막 네 줄을 읽어 보세요. `hadoop`은 세 번, 나머지 세 단어는 한 번씩 나옵니다. 합하면 여섯 번으로, 입력의 단어 수 3 + 2 + 1과도 맞습니다. 그렇다면 이 일을 세 서버가 나눠서 했을까요? 이번에는 출력 위쪽의 `Launched` 두 줄이 답을 알려 줍니다.

- `Launched map tasks=1`: 입력 파일이 블록 하나라 맵 태스크도 하나입니다. 리듀스 태스크 수는 기본 1이라 결과 파일도 `part-r-00000` 하나입니다.
- 결과는 키(단어) 순서로 정렬돼 있습니다. MapReduce는 리듀스에 넘기기 전에 키로 정렬합니다([05 강의](05-mapreduce.md)).
- `_SUCCESS`는 작업이 끝까지 성공했을 때만 생기는 빈 파일입니다. 다음 단계 작업은 이 파일이 있는지 보고 시작합니다.

### LAB 0-5. 작업 기록 확인

```bash
curl -s --noproxy '*' 'http://127.0.0.1:8088/ws/v1/cluster/apps?states=FINISHED' |
  jq -r '.apps.app | max_by(.finishedTime) | "\(.name) | \(.applicationType) | 큐 \(.queue) | \(.finalStatus)"'
curl -s --noproxy '*' http://127.0.0.1:8088/ws/v1/cluster/metrics | jq '.clusterMetrics | {totalMB, totalVirtualCores, activeNodes}'
```

예상 출력:

<!-- lab: expect -->
```text
word count | MAPREDUCE | 큐 root.default | SUCCEEDED
{
  "totalMB": 6144,
  "totalVirtualCores": 6,
  "activeNodes": 3
}
```

- 클러스터 자원은 NodeManager 3개 × (메모리 2,048MB, vCPU 2개) = 6,144MB, vCPU 6개입니다([labs/conf/yarn-site.xml](../labs/conf/yarn-site.xml)의 `yarn.nodemanager.resource.*`). 컨테이너 크기와 큐는 [04 강의](04-yarn-resources.md)에서 다룹니다.
- 끝난 작업의 카운터·로그는 JobHistory 웹 화면(`http://127.0.0.1:19888`)에도 남습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 메모리 약 6GB 필요 | 데몬 JVM 9개(각 최대 힙 384MB) + YARN 컨테이너(노드당 최대 2GB) | 다른 큰 프로그램을 끄고 실행. 부족하면 `labs/conf/yarn-site.xml`의 노드 메모리를 줄임 |
| 한 PC 안의 "노드" | 컨테이너 7개가 한 커널·디스크를 공유 | 디스크 장애·네트워크 분할은 재현하지 않음. 노드 손실은 컨테이너 정지로 흉내 냄([02](02-hdfs-replication-failure.md)) |
| HDFS 데이터는 컨테이너 안에만 있음 | 볼륨 없이 `/tmp/hadoop-hadoop` 기본 경로 사용 | `lab_down`이나 `docker compose rm`이면 데이터가 사라짐. 컨테이너 `stop`·`start`는 유지 |
| 보안 꺼짐 | Kerberos 없이 `hadoop` 사용자로 동작(SIMPLE 인증) | 운영은 Kerberos + 서비스 계정 분리. 이 LAB 포트는 127.0.0.1에만 엶 |
| HA 없음 | NameNode·ResourceManager가 한 대씩 | HA 구조는 [03 강의](03-namenode-metadata.md) 그림으로만 다룸 |
| Hadoop 3.5는 서버 Java 17 필요 | 3.5.0이 Java 17을 완전 지원하는 첫 릴리스. 서버는 17, 클라이언트는 17·21 지원([3.5.0 개요](https://hadoop.apache.org/docs/r3.5.0/index.html)) | 이미지에 JDK 17 포함. 호스트에 Java는 필요 없음 |
| Windows 기본 셸에서 실행하지 않음 | bash 함수와 Docker Compose 사용 | WSL2 Ubuntu에서 실행 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `FAIL: namenode 기동 실패` | 9870 포트를 다른 프로그램이 사용, 이미지 다운로드 실패 | `docker compose -f data-processing/hadoop/labs/compose.yaml logs --tail 30 namenode` |
| `FAIL: DataNode 3개가 붙지 않음` | 워커가 NameNode보다 먼저 떠서 등록 재시도 중, 메모리 부족으로 종료 | `docker compose -f data-processing/hadoop/labs/compose.yaml ps`, `hon worker1 tail -20 /var/log/hadoop/hadoop-hadoop-datanode-worker1.log` |
| 작업이 `ACCEPTED`에서 멈춤 | ApplicationMaster 컨테이너를 줄 자원이 없음 | `curl -s --noproxy '*' http://127.0.0.1:8088/ws/v1/cluster/metrics` |
| `Name node is in safe mode` | NameNode가 막 시작해 블록 보고를 기다리는 중 | `hx hdfs dfsadmin -safemode get` ([03 강의](03-namenode-metadata.md)) |
| `Output directory ... already exists` | MapReduce는 기존 출력 폴더를 덮어쓰지 않음 | 출력 폴더를 지우고(`hdfs dfs -rm -r`) 다시 실행 |

## 확인 문제

1. 이 LAB에서 블록을 실제로 디스크에 저장하는 프로세스는 무엇이고 어느 노드에 있나요?
2. YARN의 컨테이너와 Docker 컨테이너는 어떻게 다른가요?
3. LAB 0-4의 wordcount가 맵 태스크 1개로 끝난 이유는?
4. 워커 노드에 DataNode와 NodeManager를 같이 두는 이유는?

<details><summary>답 보기</summary>

1. DataNode입니다. worker1~3에 하나씩 있고, NameNode는 장부(메타데이터)만 들고 블록 내용은 저장하지 않습니다.
2. YARN 컨테이너는 NodeManager가 "메모리 N MB + vCPU M개"를 할당해 띄운 프로세스(보통 JVM)입니다. 이 LAB에서는 Docker 컨테이너(노드) 안에서 YARN 컨테이너가 여러 개 뜹니다.
3. 입력 파일이 블록 하나보다 작아서 입력 분할이 1개였기 때문입니다. MapReduce는 기본적으로 블록 하나당 맵 태스크 하나를 만듭니다.
4. 블록이 있는 노드에서 태스크를 실행하면 데이터를 네트워크로 옮기지 않고 로컬 디스크에서 읽을 수 있기 때문입니다(데이터 지역성).

</details>

---

[학습 순서](../learning-path.md) · [다음: 01 HDFS 구조 →](01-hdfs-architecture.md)
