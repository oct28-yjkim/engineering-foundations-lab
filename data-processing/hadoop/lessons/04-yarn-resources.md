# 04. YARN에 메모리가 남았는데도 일이 밀릴 때

[← 이전: 03 NameNode 메타데이터](03-namenode-metadata.md) · [학습 순서](../learning-path.md) · [다음: 05 MapReduce →](05-mapreduce.md)

작업 하나를 넣고 기다리는데, 메모리가 남아 있어도 일을 더 시작하지 않습니다. 실행 중인 작업을 세어 보니 한꺼번에 세 개까지만 자리를 차지합니다. 어디에서 막힌 걸까요?

이번 실습에서 **YARN**이 나눠 줄 수 있는 가상 CPU는 여섯 개입니다. 작업을 넣은 대기열인 `etl`은 그중 절반까지만 쓸 수 있습니다. 자리를 하나씩 빌려 쓰면 세 자리인데, 작업을 지휘하는 프로그램도 한 자리를 씁니다. 실제로 데이터를 읽는 작업은 몇 개까지 동시에 실행될까요? 같은 작업을 다른 대기열에도 넣어 결과를 비교합니다.

[용어 사전](../glossary.md) · [공식 문서: YARN 아키텍처](https://hadoop.apache.org/docs/r3.5.0/hadoop-yarn/hadoop-yarn-site/YARN.html) · [Capacity Scheduler](https://hadoop.apache.org/docs/r3.5.0/hadoop-yarn/hadoop-yarn-site/CapacityScheduler.html) · [RM REST API](https://hadoop.apache.org/docs/r3.5.0/hadoop-yarn/hadoop-yarn-site/ResourceManagerRest.html)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- ResourceManager·NodeManager·ApplicationMaster·컨테이너의 관계를 그림으로 설명합니다.
- 애플리케이션 상태 변화(ACCEPTED → RUNNING → FINISHED)를 REST API로 관찰합니다.
- 큐 용량(capacity)과 최대 용량(maximum-capacity)이 동시 실행 수를 정하는 방식을 계산합니다.
- 요청한 메모리가 최소 할당 단위로 올림되는 것을 확인합니다.
- `yarn logs`로 끝난 작업의 컨테이너 로그를 모아 봅니다.

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| ResourceManager(RM) | 배정 사무소장 | 클러스터 전체의 자원을 배분하는 YARN 프로세스. 스케줄러와 애플리케이션 관리자(ApplicationsManager)로 구성됩니다. |
| 스케줄러(scheduler) | 배정 규칙표 | 어느 큐·애플리케이션에 자원을 줄지 정하는 RM 안의 부품. 기본 Capacity Scheduler |
| NodeManager(NM) | 현장 반장 | 노드마다 하나. 컨테이너 시작·감시·종료, 노드 자원과 상태를 RM에 하트비트로 보고 |
| ApplicationMaster(AM) | 작업 현장 감독 | 애플리케이션마다 하나. 첫 컨테이너로 뜨고, 나머지 컨테이너를 RM에 요청해 태스크를 배치 |
| 컨테이너(container) | 작업대 하나 | "메모리 N MB + vCPU M개" 할당과 그 안에서 도는 프로세스 |
| 큐(queue) | 부서별 예산 | 자원을 나눠 쓰는 단위. `root.default`, `root.etl`처럼 트리 구조 |
| 용량(capacity) | 부서 보장 예산 | 큐가 보장받는 몫(부모 대비 %). 다른 큐가 비면 이보다 더 쓸 수 있음 |
| 최대 용량(maximum-capacity) | 부서 지출 상한 | 다른 큐가 비어 있어도 넘을 수 없는 상한(%) |
| 사용자 한도 배수(user-limit-factor) | 한 사람이 쓸 수 있는 부서 예산 배수 | 사용자 한 명이 큐 용량의 몇 배까지 쓸 수 있는지. 기본 1이면 최대 용량이 커도 큐 용량에서 멈춤. LAB 2 |
| 최소 할당(minimum-allocation) | 작업대 최소 크기 | 컨테이너 메모리 요청을 이 값의 배수로 올림. 기본 1024MB, LAB 256MB |
| DRF(Dominant Resource Fairness) | 가장 빠듯한 자원 기준 공평 | `DominantResourceCalculator`. 메모리·vCPU 중 더 많이 쓴 비율로 사용량을 계산 |
| 로그 모으기(log aggregation) | 현장 일지를 본사로 | 끝난 컨테이너 로그를 HDFS(`/app-logs`)로 옮겨 `yarn logs`로 보게 하는 기능 |
| 선점(preemption) | 예산 회수 | 보장 용량보다 덜 받은 큐를 위해 다른 큐의 컨테이너를 끝내는 기능. 이 LAB은 꺼짐 |

## 2. 구조

**그림 4-1. 물리 구조: LAB의 YARN 자원(노드 3대 × 2GB · vCPU 2)**

```mermaid
flowchart TB
    CL["client<br/>yarn · mapred · spark-submit"]
    subgraph RMN["resourcemanager"]
        RM["ResourceManager<br/>Capacity Scheduler · REST 8088"]
    end
    subgraph W1["worker1 · 2048MB · vCPU 2"]
        NM1["NodeManager"]
        C11["컨테이너<br/>MRAppMaster 512MB"]
        C12["컨테이너<br/>맵 태스크 768MB"]
    end
    subgraph W2["worker2 · 2048MB · vCPU 2"]
        NM2["NodeManager"]
        C21["컨테이너<br/>맵 태스크 768MB"]
    end
    subgraph W3["worker3 · 2048MB · vCPU 2"]
        NM3["NodeManager"]
    end
    LOGS[("HDFS /app-logs<br/>모은 컨테이너 로그")]
    CL -->|"앱 제출 :8032"| RM
    NM1 -.->|"하트비트 · 자원·컨테이너 상태"| RM
    NM2 -.->|"하트비트"| RM
    NM3 -.->|"하트비트"| RM
    C11 -->|"컨테이너 요청·반납 :8030"| RM
    C11 -->|"태스크 시작 요청"| NM2
    NM1 -->|"앱 종료 후 로그 업로드"| LOGS
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class NM1,NM2,NM3,C12,C21 proc
    class RM,C11 ctrl
    class LOGS store
    class CL ext
```

| 구성 요소 | 하는 일 | 이 LAB 설정([yarn-site.xml](../labs/conf/yarn-site.xml)) |
| --- | --- | --- |
| ResourceManager | 큐별 자원 계산, 컨테이너 배정, 애플리케이션 상태 관리 | `yarn.resourcemanager.hostname=resourcemanager` |
| NodeManager | 컨테이너 실행·감시, 메모리 초과 컨테이너 종료, 디스크 상태 검사 | `resource.memory-mb=2048`, `resource.cpu-vcores=2`, 주소 `:45454` |
| ApplicationMaster | 앱별 계획·재시도. MapReduce는 `MRAppMaster`, Spark는 `ExecutionLauncher`/`ApplicationMaster` | MapReduce AM 512MB([mapred-site.xml](../labs/conf/mapred-site.xml)) |
| 보조 서비스(aux service) | NodeManager 안에서 도는 공용 서비스. MapReduce 셔플 서버 | `aux-services=mapreduce_shuffle` |
| Capacity Scheduler | 큐 트리와 용량 규칙 | [capacity-scheduler.xml](../labs/conf/capacity-scheduler.xml): default 60%, etl 40%(최대 50%), 사용자 한도 배수 2, DRF |

**그림 4-2. 논리 구조: 큐 트리와 이 LAB의 한도**

```mermaid
flowchart LR
    ROOT["root<br/>6,144MB · vCPU 6"]
    DEF["root.default<br/>용량 60% · 최대 100%"]
    ETL["root.etl<br/>용량 40% · 최대 50%"]
    ROOT --> DEF
    ROOT --> ETL
    ETL -->|"최대 50% = vCPU 3"| CAP["etl 동시 컨테이너 최대 3개<br/>AM 1 + 태스크 2"]
    DEF -->|"최대 100% = vCPU 6"| CAP2["default 동시 컨테이너 최대 6개<br/>AM 1 + 태스크 5"]
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class ROOT,DEF,ETL ctrl
```

DRF에서는 컨테이너 하나가 메모리 512MB(전체의 8.3%)와 vCPU 1개(전체의 16.7%)를 쓰므로 vCPU 쪽이 "지배 자원"입니다. etl의 최대 50%는 vCPU 3개, 즉 컨테이너 3개입니다. 메모리만 보는 기본 계산기(`DefaultResourceCalculator`)였다면 3,072MB ÷ 512MB = 6개까지 들어갔을 것입니다.

사용자 한 명이 실제로 쓸 수 있는 상한은 `min(최대 용량, 큐 용량 × user-limit-factor)`입니다. 기본값 1이면 default 큐의 한 사용자는 60%(vCPU 3.6)에서 멈춥니다. 이 코스를 만들 때 기본값으로 먼저 돌렸더니 default 큐 작업이 최대 용량 100%가 아니라 컨테이너 4개(vCPU 4, 한도를 컨테이너 하나만큼 넘는 것까지 허용)에서 멈췄습니다. 그래서 LAB 설정은 두 큐 모두 2로 올렸습니다(default 120% → 최대 100%로 잘림, etl 80% → 최대 50%로 잘림).

## 3. 동작 흐름

**그림 4-3. 동작 흐름: 애플리케이션 하나의 일생**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant RM as ResourceManager
    participant NM as NodeManager
    participant AM as ApplicationMaster
    C->>RM: 새 애플리케이션 ID 요청 → 제출 (큐, AM 크기)
    Note over RM: NEW → SUBMITTED → ACCEPTED (AM 자리 기다림)
    RM->>NM: AM 컨테이너 시작
    NM->>AM: 프로세스 실행
    AM->>RM: 등록 (RUNNING)
    loop 하트비트마다 (기본 1초)
        AM->>RM: 컨테이너 요청 (크기, 선호 노드·랙)
        RM-->>AM: 배정된 컨테이너 목록
        AM->>NM: 컨테이너 시작 (명령, 환경, 파일)
        NM-->>AM: 컨테이너 종료 상태
    end
    AM->>RM: 등록 해제 (성공·실패)
    Note over RM: FINISHED, 최종 상태 SUCCEEDED · FAILED · KILLED
    NM->>NM: 로그를 HDFS /app-logs로 모음
```

**그림 4-4. 상태 변화: YARN 애플리케이션 상태**

```mermaid
stateDiagram-v2
    [*] --> NEW
    NEW --> SUBMITTED: 제출
    SUBMITTED --> ACCEPTED: 큐가 받아 줌
    ACCEPTED --> RUNNING: AM 등록
    RUNNING --> FINISHED: AM이 등록 해제
    RUNNING --> FAILED: AM 재시도 소진
    ACCEPTED --> KILLED: yarn application -kill
    RUNNING --> KILLED: yarn application -kill
    FINISHED --> [*]
    FAILED --> [*]
    KILLED --> [*]
```

1. `ACCEPTED`는 "큐가 받아 줬지만 AM 컨테이너를 아직 못 받음"입니다. 큐의 AM 한도(`maximum-am-resource-percent`, 기본 10%, LAB 50%)나 클러스터 자원이 모자라면 여기서 오래 머뭅니다.
2. AM 프로세스가 죽으면 RM이 새 AM을 다시 띄웁니다(`yarn.resourcemanager.am.max-attempts` 기본 2). MapReduce AM은 이전 시도에서 끝난 태스크 결과를 재사용할 수 있습니다.
3. 컨테이너 배정은 AM의 요청에 담긴 **선호 위치**(블록이 있는 노드 → 같은 랙 → 아무 곳)를 따릅니다. Capacity Scheduler는 `node-locality-delay`(LAB 40번의 스케줄링 기회)만큼 원하는 노드를 기다린 뒤 랙·아무 곳으로 넓힙니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 명령·API |
| --- | --- |
| 노드 목록과 상태 | `yarn node -list -all`, REST `/ws/v1/cluster/nodes` |
| 클러스터 자원 | REST `/ws/v1/cluster/metrics` (`totalMB`, `availableMB`, `totalVirtualCores`) |
| 큐 상태 | `yarn queue -status etl`, REST `/ws/v1/cluster/scheduler` |
| 큐를 정해 제출 | MapReduce `-D mapreduce.job.queuename=etl`, Spark `--queue etl` |
| 애플리케이션 목록·상태 | `yarn application -list -appStates ALL`, `yarn application -status ID` |
| 애플리케이션 종료 | `yarn application -kill ID` |
| 컨테이너 로그 | `yarn logs -applicationId ID [-log_files stderr]` |
| 큐 설정 다시 읽기 | `yarn rmadmin -refreshQueues` |
| 이 코스 도구 | `yrm 경로 [jq]`(REST), `ywatch 앱이름`(상태 변화·최대 동시 컨테이너) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　작업이 요구한 자원 → 남은 메모리와 실제 컨테이너 할당 여부

1. **Skydive에 요청** “이 실습에서 ‘작업이 요구한 자원’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 4-1. 클러스터 자원과 노드’입니다.
3. **결과 확인** **남은 메모리와 실제 컨테이너 할당 여부**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** ResourceManager와 ApplicationMaster의 역할 차이는?

실행기 계획 · 출력 대조 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 4-1. 클러스터 자원과 노드

```bash
yrm metrics '.clusterMetrics | "전체 \(.totalMB)MB · vCPU \(.totalVirtualCores) · 노드 \(.activeNodes) · 사용 중 \(.allocatedMB)MB"'
yrm nodes '.nodes.node | sort_by(.id)[] | "\(.id) \(.rack) 가용 \(.availMemoryMB)MB · vCPU \(.availableVirtualCores) · \(.state)"'
```

예상 출력:

<!-- lab: expect -->
```text
전체 6144MB · vCPU 6 · 노드 3 · 사용 중 0MB
worker1:45454 /rack1 가용 2048MB · vCPU 2 · RUNNING
worker2:45454 /rack1 가용 2048MB · vCPU 2 · RUNNING
worker3:45454 /rack2 가용 2048MB · vCPU 2 · RUNNING
```

ResourceManager도 [rack.sh](../labs/conf/rack.sh)로 노드의 랙을 압니다. AM이 "이 블록이 있는 노드나 같은 랙"을 요청하면 이 정보로 배정합니다.

### LAB 4-2. 큐 설정 읽기

```bash
hx bash -c 'yarn queue -status etl 2>/dev/null | grep -E "Queue Name|Capacity"'
yrm scheduler '.scheduler.schedulerInfo.queues.queue[] | "\(.queueName): 용량 \(.capacity | round)% · 최대 \(.maxCapacity | round)% · AM 한도 \(.AMResourceLimit.memory)MB"'
grep -o 'resource-calculator</name><value>[^<]*' data-processing/hadoop/labs/conf/capacity-scheduler.xml | sed 's/.*\.//'
```

예상 출력:

<!-- lab: expect -->
```text
Scheduler Name : CapacityScheduler
Queue Name : etl
	Capacity : 40.00%
	Current Capacity : .00%
	Maximum Capacity : 50.00%
default: 용량 60% · 최대 100% · AM 한도 3072MB
etl: 용량 40% · 최대 50% · AM 한도 1536MB
DominantResourceCalculator
```

`Current Capacity`는 보장 용량 대비 현재 사용률입니다. 100%를 넘을 수 있고(남는 자원을 빌려 씀), 최대 용량에서 멈춥니다.

### LAB 4-3. etl 큐에서 작업 하나: 상태 변화와 동시 컨테이너

입력 6줄을 한 줄씩 맵 태스크 6개에 나누고(`NLineInputFormat`), 맵마다 4초 기다리게 합니다. 맵 컨테이너 메모리는 일부러 700MB를 요청합니다. `-D`·`-files` 같은 공통 옵션은 `-input`·`-mapper` 같은 Streaming 옵션보다 앞에 와야 합니다(뒤에 두면 `Unrecognized option: -files`).

```bash
hx bash -c 'seq 1 6 > /tmp/six.txt
hdfs dfs -rm -r -f -skipTrash /user/hadoop/l04 >/dev/null; hdfs dfs -mkdir -p /user/hadoop/l04
hdfs dfs -put -f /tmp/six.txt /user/hadoop/l04/six.txt' 2>/dev/null
submit() {  # submit 큐 출력이름
  hx bash -c "mapred streaming -D mapreduce.job.queuename=$1 -D mapreduce.job.name=sleep-$1 \
    -D mapreduce.map.memory.mb=700 -D mapreduce.input.lineinputformat.linespermap=1 -files /opt/efl/jobs/sleep_mapper.sh \
    -inputformat org.apache.hadoop.mapred.lib.NLineInputFormat -input /user/hadoop/l04/six.txt -output /user/hadoop/l04/$2 -mapper sleep_mapper.sh -numReduceTasks 0" \
    > /tmp/l04-$2.log 2>&1 &
}
submit etl out-etl
ywatch sleep-etl
wait
grep -E "completed successfully|Launched map tasks" /tmp/l04-out-etl.log
```

예상 출력:

<!-- lab: expect -->
```text
ACCEPTED → RUNNING → FINISHED
최대 동시 컨테이너 3 (메모리 2048MB, vCPU 3)
2026-12-09 15:07:54 INFO  Job:1765 - Job job_1796828737379_0002 completed successfully
		Launched map tasks=6
```

- 상태가 `ACCEPTED`(AM 자리 대기) → `RUNNING` → `FINISHED`로 바뀝니다. `NEW`·`SUBMITTED`는 1초도 안 걸려 0.5초 간격 관찰에는 보통 잡히지 않습니다.
- 동시 컨테이너가 3개(AM 1 + 맵 2)에서 멈췄습니다. etl 최대 용량 50% = vCPU 3개이기 때문입니다(DRF, 그림 4-2). 맵 6개가 2개씩 3번에 나눠 돌았습니다.
- 메모리 2,048MB = AM 512 + 맵 768 × 2입니다. 700MB 요청이 최소 할당 256MB의 배수인 768MB로 올림됐습니다. 요청을 512나 768처럼 배수로 맞추지 않으면 그 차이만큼 버려집니다.

### LAB 4-4. 같은 작업을 default 큐에

```bash
submit default out-default
ywatch sleep-default
wait
yrm "apps?states=FINISHED" '.apps.app | map(select(.name == "sleep-etl" or .name == "sleep-default")) | group_by(.name) | map(max_by(.finishedTime))[] | "\(.name): 큐 \(.queue) · \(.finalStatus) · \((.finishedTime - .startedTime) / 1000 | floor)초"'
```

예상 출력(정규식 비교, 초는 PC마다 다름. 실측: default 20초, etl 27초):

<!-- lab: expect match=regex -->
```text
상태 변화: .*ACCEPTED → RUNNING → FINISHED
최대 동시 컨테이너 6 \(메모리 4352MB, vCPU 6\)
sleep-default: 큐 root.default · SUCCEEDED · \d+초
sleep-etl: 큐 root.etl · SUCCEEDED · \d+초
```

- default는 최대 100%(사용자 한도 60% × 2 = 120%도 넘음)라서 vCPU 6개를 모두 써 컨테이너 6개(AM 1 + 맵 5)까지 늘었습니다. 메모리 4,352MB = 512 + 768 × 5. 맵 6개가 두 번(5개 + 1개)에 끝나 etl보다 빠릅니다.
- `user-limit-factor`가 기본값 1이었다면 같은 작업이 컨테이너 4개에서 멈춥니다(그림 4-2 아래 설명). 큐 최대 용량을 올렸는데 작업이 빨라지지 않으면 이 값을 먼저 봅니다.
- 두 작업을 동시에 넣으면 default가 보장 60%(vCPU 3.6)를 넘겨 쓰던 자원을, etl이 보장 40%를 요구할 때 돌려받아야 합니다. 선점이 꺼져 있으면 default 컨테이너가 끝날 때까지 기다립니다.

### LAB 4-5. 끝난 작업의 컨테이너 로그 모아 보기

```bash
APP=$(yrm "apps?states=FINISHED" '.apps.app | map(select(.name == "sleep-etl")) | max_by(.finishedTime) | .id')
hx bash -c "yarn logs -applicationId $APP -log_files stderr 2>/dev/null | grep -c '^map on worker'"
hx bash -c "yarn logs -applicationId $APP -log_files stderr 2>/dev/null | grep -o '^Container: container_[0-9_]* on worker[0-9]' | wc -l"
hx bash -c 'hdfs dfs -ls -C /app-logs/hadoop/bucket-logs-tfile 2>/dev/null | head -1 | sed -E "s#/[0-9]+\$#/<번호>#"'
```

예상 출력:

<!-- lab: expect -->
```text
6
7
/app-logs/hadoop/bucket-logs-tfile/<번호>
```

- 맵 6개가 남긴 `map on workerN` 줄이 6개 모였습니다. 컨테이너 7개(AM 1 + 맵 6)의 로그가 각 NodeManager에서 HDFS로 옮겨져 한 명령으로 보입니다.
- 로그 모으기가 꺼져 있으면(`yarn.log-aggregation-enable` 기본 false) 로그는 각 노드의 `userlogs` 폴더에 흩어져 남고, 일정 시간 뒤 지워집니다.

### LAB 4-6. 실행 중인 애플리케이션 끝내기

```bash
hx bash -c "SLEEP_SECONDS=60 mapred streaming -D mapreduce.job.name=sleep-kill -cmdenv SLEEP_SECONDS=60 \
  -input /user/hadoop/l04/six.txt -output /user/hadoop/l04/out-kill -mapper /opt/efl/jobs/sleep_mapper.sh -numReduceTasks 0" > /tmp/l04-kill.log 2>&1 &
for i in $(seq 1 60); do
  APP=$(yrm "apps?states=RUNNING" '.apps.app // [] | map(select(.name == "sleep-kill"))[0].id // empty'); [ -n "$APP" ] && break; sleep 1
done
hx yarn application -kill "$APP" 2>/dev/null | grep -o "Killed application.*" | sed -E 's/application_[0-9_]+/application_<ID>/'
wait
yrm "apps/$APP" '.app | "\(.state) · \(.finalStatus) · 진단: \(.diagnostics | split("\n")[0])"'
```

예상 출력:

<!-- lab: expect -->
```text
KILLED · KILLED · 진단: Application application_1796828737379_0004 was killed by user hadoop at 172.18.0.3
```

`-kill`은 RM이 AM과 모든 컨테이너를 끝내고 상태를 `KILLED`로 바꿉니다. 이미 HDFS에 쓴 중간 출력은 MapReduce 커밋 규칙상 최종 출력 폴더로 옮겨지지 않습니다([05 강의](05-mapreduce.md) 그림 5-4).

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 요청 메모리가 최소 할당 배수로 올림 | 스케줄러가 단위 블록으로 계산 | 컨테이너 크기를 `minimum-allocation-mb` 배수로. 운영 기본 1024MB면 1,100MB 요청 = 2,048MB |
| DRF에서는 vCPU가 먼저 바닥날 수 있음 | 지배 자원 기준 계산 | 노드 vCPU 수를 실제 코어에 맞추고, 큰 메모리 작업은 `executor-cores`를 늘려 비율을 맞춤 |
| 최대 용량을 넘을 수 없음 | 큐 상한 | 급한 작업용 큐를 따로 두거나 `maximum-capacity`를 높임. 바꾼 뒤 `yarn rmadmin -refreshQueues` |
| 사용자 한 명은 기본적으로 큐 용량까지만 | `user-limit-factor` 기본 1 | 혼자 쓰는 큐면 1보다 크게. 여러 사용자가 나눠 쓰면 `minimum-user-limit-percent`와 함께 조정 |
| AM 한도에 걸리면 `ACCEPTED`에서 멈춤 | 큐의 AM 자원 비율(기본 10%) | 작은 작업이 많으면 `maximum-am-resource-percent` 조정 |
| 메모리를 넘긴 컨테이너는 NodeManager가 종료 | 물리 메모리 감시(`pmem-check`) | `Container killed ... beyond physical memory limits`면 컨테이너 크기와 JVM `-Xmx`(약 75~80%)를 같이 조정 |
| 죽은 NodeManager 판정 10분 | `yarn.nm.liveness-monitor.expiry-interval-ms` 기본 600000 | 그동안 그 노드의 컨테이너는 실행 중으로 보임. AM이 태스크 시간 초과로 먼저 감지하기도 함 |
| 로그 모으기는 앱이 끝난 뒤 | NodeManager가 앱 종료 후 업로드 | 실행 중 로그는 NM 웹(`:8042`)이나 노드의 `userlogs` |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 앱이 `ACCEPTED`에서 안 넘어감 | AM 자리 없음(큐 AM 한도·자원 부족) | `yrm "apps?states=ACCEPTED" '.apps.app[0].diagnostics'` |
| 동시 태스크가 예상보다 적음 | 큐 최대 용량, 사용자 한도 배수, DRF의 vCPU 한도 | `yrm scheduler '.scheduler.schedulerInfo.queues.queue[].userLimitFactor'`, LAB 4-3의 계산 |
| `Container killed on request. Exit code is 143` | 메모리 초과나 선점, 앱 종료로 NM이 SIGTERM | `yarn logs -applicationId ID`의 진단 줄 |
| `Queue's AM resource limit exceeded` | AM 한도 초과 | `yarn queue -status 큐`, `maximum-am-resource-percent` |
| `yarn logs`가 비어 있음 | 로그 모으기 꺼짐, 앱이 아직 실행 중 | `hx hdfs getconf -confKey yarn.log-aggregation-enable`, 앱 상태 |
| 노드가 `UNHEALTHY` | 디스크 사용률이 한도(기본 90%) 초과 | `yarn node -list -all`, 노드 웹 `:8042`의 Health Report |

## 확인 문제

1. ResourceManager와 ApplicationMaster의 역할 차이는?
2. 노드 3대 × (8GB, vCPU 4), 컨테이너 2GB · vCPU 1, DRF일 때 클러스터의 최대 동시 컨테이너 수는? 메모리만 보는 계산기라면?
3. 최소 할당 1024MB에서 1,500MB를 요청하면 몇 MB를 받나요?
4. LAB 4-3에서 etl 작업이 동시 컨테이너 3개에서 멈춘 이유를 계산으로 설명하세요.
5. 앱이 몇 분째 `ACCEPTED`입니다. 무엇부터 확인하나요?

<details><summary>답 보기</summary>

1. ResourceManager는 클러스터 전체 자원을 큐 규칙에 따라 배정하는 하나뿐인 관리자이고, ApplicationMaster는 애플리케이션 하나를 위해 필요한 컨테이너를 요청하고 태스크를 지휘·재시도하는 앱별 감독입니다.
2. 메모리 기준 8 ÷ 2 × 3 = 12개, vCPU 기준 4 × 3 = 12개라 DRF에서도 12개입니다. 메모리만 보는 계산기도 12개입니다. 컨테이너가 vCPU 2개라면 DRF는 6개, 메모리 계산기는 12개가 됩니다.
3. 1024의 배수로 올림해 2,048MB를 받습니다. 548MB가 낭비됩니다.
4. 클러스터 vCPU 6개 × etl 최대 50% = vCPU 3개입니다. 컨테이너마다 vCPU 1개라 AM 1개 + 맵 2개에서 멈췄습니다(메모리로는 3,072MB라 여유가 있었음).
5. `yrm "apps?states=ACCEPTED"`의 `diagnostics`로 AM 한도·큐 한도 문구를 보고, `yrm metrics`로 가용 메모리·vCPU, `yrm scheduler`로 큐 사용률을 확인합니다.

</details>

---

[← 이전: 03 NameNode 메타데이터](03-namenode-metadata.md) · [학습 순서](../learning-path.md) · [다음: 05 MapReduce →](05-mapreduce.md)
