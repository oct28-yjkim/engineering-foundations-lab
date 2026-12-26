# 07. Hadoop 장애 훈련 — 파일이 읽혀도 복구가 필요한 순간

[← 이전: 06 Spark on YARN](06-spark-on-yarn.md) · [학습 순서](../learning-path.md) · [코스 처음으로 →](../README.md)

파일을 읽어 보니 내용이 맞고, 검사 결과도 `HEALTHY`입니다. 그런데 다른 화면에서는 손상된 복제본이 있다고 합니다. 이대로 점검을 마쳐도 될까요?

정상인 사본이 하나라도 있으면 파일을 읽을 수 있습니다. 하지만 그 마지막 사본이 있는 서버까지 멈추면 이야기가 달라집니다. 먼저 매일 보는 상태표에서 이 두 상황을 구분해 봅니다. 이어서 저장 한도와 삭제 복구, 서버 교체를 연습한 뒤 마지막에는 새 복제본을 둘 자리가 없어 복구가 멈추는 상황을 실습용 클러스터에서 재현합니다.

[용어 사전](../glossary.md) · [공식 문서: HDFS 관리 명령](https://hadoop.apache.org/docs/r3.5.0/hadoop-project-dist/hadoop-hdfs/HDFSCommands.html#dfsadmin) · [쿼터](https://hadoop.apache.org/docs/r3.5.0/hadoop-project-dist/hadoop-hdfs/HdfsQuotaAdminGuide.html) · [스냅샷](https://hadoop.apache.org/docs/r3.5.0/hadoop-project-dist/hadoop-hdfs/HdfsSnapshots.html) · [DataNode 관리(디커미션·유지 보수)](https://hadoop.apache.org/docs/r3.5.0/hadoop-project-dist/hadoop-hdfs/HdfsDataNodeAdminGuide.html)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- `dfsadmin -report`와 `yarn node -list`로 아침 점검 항목을 30초 안에 확인합니다.
- 이름 쿼터·공간 쿼터가 무엇을 세는지 설명하고, 작은 파일이 공간 쿼터에 막히는 이유를 계산합니다.
- 휴지통과 스냅샷의 차이를 알고, 지운 파일을 스냅샷에서 되살립니다.
- DataNode를 디커미션해 데이터 손실 없이 빼고 다시 넣습니다.
- `Failed to place enough replicas` 경고를 보고 원인(랙당 최대 복제본 수)을 찾아 복구합니다.

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 이름 쿼터(name quota) | 서랍에 넣을 수 있는 물건 개수 | 폴더 아래 파일·폴더 수 한도. **폴더 자신도 1개로 셈** |
| 공간 쿼터(space quota) | 서랍 부피 한도 | 해당 폴더의 파일이 디스크에서 차지할 수 있는 최대 용량. 복제본도 하나씩 포함해 계산합니다. |
| 휴지통(trash) | 쓰레기통 | `hdfs dfs -rm`이 파일을 `/user/사용자/.Trash/Current`로 옮김. `fs.trash.interval`(이 LAB 60분) 뒤 비움 |
| 스냅샷(snapshot) | 특정 순간의 사진 | 폴더의 읽기 전용 시점 사본. 블록을 복사하지 않고 메타데이터만 기록 → 만들 때 비용 거의 0 |
| 디커미션(decommission) | 이사 전에 짐 옮기기 | DataNode를 빼기 전에 그 노드의 블록을 다른 노드로 복제한 뒤 빼는 절차 |
| 유지 보수 모드(maintenance) | 잠깐 자리 비움 | 몇 시간 내 돌아올 노드. 최소 복제본(기본 1)만 남아 있으면 재복제하지 않음 |
| 안전 모드(safe mode) | 점검 중 팻말 | NameNode가 읽기만 받고 쓰기·삭제를 거부하는 상태. 시작 직후 자동, 운영자가 수동으로도 켬 |
| 밸런서(balancer) | 창고 간 짐 고르게 나누기 | 노드 디스크 사용률 차이가 임계값(%)보다 크면 블록을 옮겨 고르게 함 |
| 랙당 최대 복제본 | 한 건물에 둘 수 있는 사본 수 | 배치 정책이 계산하는 한도. 복제 2·랙 2이면 랙마다 1개 |

## 2. 구조

**그림 7-1. 물리 구조: 운영 명령이 닿는 곳**

```mermaid
flowchart TB
    OP["운영자<br/>client 게이트웨이에서 명령"]
    subgraph NNBOX["namenode 컨테이너"]
        NN["NameNode<br/>쿼터 · 스냅샷 · 안전 모드 · 노드 관리 상태"]
        EX["dfs.exclude 파일<br/>뺄 노드 목록"]
    end
    RM["ResourceManager<br/>노드 상태 · 큐"]
    subgraph R1["/rack1"]
        W1["worker1<br/>DataNode + NodeManager"]
        W2["worker2<br/>DataNode + NodeManager"]
    end
    subgraph R2["/rack2"]
        W3["worker3<br/>DataNode + NodeManager"]
    end
    OP -->|"dfsadmin -report · -setQuota · -safemode"| NN
    OP -->|"exclude 파일 편집 후 -refreshNodes"| EX
    EX -.->|"다시 읽기"| NN
    OP -->|"yarn node -list"| RM
    NN -.->|"하트비트 응답: 블록 복사 명령"| W1
    NN -.->|"디커미션 중 = 블록 내보내기"| W2
    NN -.->|"복제본 자리"| W3
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class W1,W2,W3 proc
    class EX store
    class NN,RM ctrl
    class OP ext
```

| 구성 요소 | 운영에서 하는 일 |
| --- | --- |
| NameNode | 쿼터·스냅샷 같은 이름 공간 규칙 적용, 노드 관리 상태(In Service·Decommission In Progress·Decommissioned) 관리, 재복제 지시 |
| `dfs.hosts.exclude` 파일 | 뺄 DataNode 이름 목록. [hdfs-site.xml](../labs/conf/hdfs-site.xml)에서 `/tmp/hadoop-hadoop/dfs.exclude`로 지정. 편집만으로는 반영되지 않고 `-refreshNodes`가 필요 |
| ResourceManager | NodeManager 상태와 큐. YARN 쪽 노드 빼기는 `yarn.resourcemanager.nodes.exclude-path` + `yarn rmadmin -refreshNodes` |
| DataNode | 디커미션 중에도 읽기를 계속 받으며 자기 블록을 다른 노드로 복사. 끝나면 남은 복제본은 마지막 수단으로만 읽힘 |

**그림 7-2. 논리 구조: DataNode 관리 상태가 바뀌는 길**

```mermaid
stateDiagram-v2
    state "In Service (정상)" as InService
    state "Decommission In Progress (블록 내보내는 중)" as DIP
    state "Decommissioned (빼도 됨)" as Decom
    state "Entering Maintenance" as EM
    state "In Maintenance (재복제 보류)" as IM
    [*] --> InService
    InService --> DIP: exclude 등록 + refreshNodes
    DIP --> Decom: 모든 블록이 다른 노드에서 복제 계수 충족
    DIP --> InService: exclude 해제 + refreshNodes
    Decom --> InService: exclude 해제 + refreshNodes (남는 복제본 삭제)
    InService --> EM: 호스트 JSON adminState=IN_MAINTENANCE
    EM --> IM: 다른 노드에 최소 복제본(기본 1) 확인
    IM --> InService: 만료 시각 도달 또는 해제
```

## 3. 동작 흐름

### 3-1. 디커미션

**그림 7-3. 동작 흐름: worker2를 데이터 손실 없이 빼기**

```mermaid
sequenceDiagram
    autonumber
    participant OP as 운영자
    participant NN as NameNode
    participant W2 as worker2 (빼는 노드)
    participant W1 as worker1 (같은 랙)
    OP->>NN: dfs.exclude에 worker2 + dfsadmin -refreshNodes
    NN->>NN: worker2 = Decommission In Progress, 그 노드의 블록을 "복제 부족"처럼 취급
    loop decommission.interval(30초)마다 점검, 재복제는 3초마다
        NN->>W2: 하트비트 응답: 블록을 worker1로 복사하라
        W2->>W1: 블록 전송
        W1-->>NN: 블록 받음 보고
    end
    NN->>NN: worker2에만 의존하는 블록 0개 → Decommissioned
    OP->>OP: 이제 worker2를 꺼도 됨 (교체·폐기)
    OP->>NN: exclude 비우고 -refreshNodes (다시 넣을 때)
    NN->>W2: 남는 복제본 삭제 (복제 과잉 해소)
```

1. 디커미션은 노드를 끄는 것이 아니라 **끄기 전에 블록을 미리 옮기는 것**입니다. 그동안 노드는 계속 읽기를 받습니다.
2. 재복제 속도는 `dfs.namenode.replication.work.multiplier.per.iteration`(기본 2 → LAB 10)과 DataNode당 동시 복사 수 `dfs.namenode.replication.max-streams`(기본 2 → LAB 10)가 정합니다. 기본값이면 이 LAB의 블록 160여 개에 약 2분 반, LAB 값으로 약 40초가 걸렸습니다.
3. 복제 계수보다 노드가 적어지면 디커미션은 끝나지 않습니다. 복제 3인 파일이 있는 노드 3대 클러스터에서 1대를 빼면 영원히 `Decommission In Progress`입니다. 이 LAB이 작업 제출 파일 복제 수(`mapreduce.client.submit.file.replication`, 기본 10)를 3으로 낮춘 이유이기도 합니다([mapred-site.xml](../labs/conf/mapred-site.xml)).

### 3-2. 손상 복제본 교체가 멈추는 경우

**그림 7-4. 동작 흐름: 자리가 없어서 손상 복제본을 못 바꿈**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트 (worker3에서 읽기)
    participant W3 as worker3 /rack2 (손상)
    participant NN as NameNode
    participant W2 as worker2 /rack1 (정상)
    C->>W3: 블록 읽기 (같은 노드 복제본 우선)
    W3-->>C: 체크섬 불일치
    C->>W2: 같은 위치부터 다시 읽기 → 정상 데이터
    C->>NN: reportBadBlocks(worker3)
    NN->>NN: 새 자리 찾기: /rack2는 worker3뿐(이미 그 블록 보유), /rack1은 랙당 최대 1개 초과
    Note over NN: Failed to place enough replicas → 3초마다 재시도, 영원히 실패
    Note over NN: 정상 복제본이 복제 계수보다 적어 손상 복제본도 지우지 않음
```

랙당 최대 복제본 수는 `BlockPlacementPolicyDefault`가 `(복제 계수 - 1) / 랙 수 + 2`로 계산하고, 그 값이 복제 계수와 같으면 1을 뺍니다. 복제 2·랙 2이면 (2 − 1) / 2 + 2 = 2(정수 나눗셈) → 복제 계수와 같으므로 1입니다. 즉 랙마다 1개만 둘 수 있는데, `/rack2`의 유일한 노드가 손상 복제본을 들고 있으니 새 복제본을 둘 곳이 없습니다. DataNode는 블록 목록을 메모리에 들고 있어서 `-triggerBlockReport`를 해도 손상 파일을 계속 "있다"고 보고합니다. 디렉터리 스캐너(`dfs.datanode.directoryscan.interval`, 기본 6시간)가 돌 때까지 기다리거나, 손상 파일을 지우고 DataNode를 재시작해야 풀립니다(LAB 7-6).

## 4. 기능 한눈에

| 하고 싶은 것 | 명령 |
| --- | --- |
| HDFS 전체 상태 | `hdfs dfsadmin -report`, `hdfs fsck /`, NameNode JMX `FSNamesystem`(UnderReplicatedBlocks 등) |
| YARN 노드 상태 | `yarn node -list -all`, `yarn node -status 노드:포트` |
| 쿼터 걸기·풀기 | `hdfs dfsadmin -setQuota N 폴더`, `-setSpaceQuota 10g 폴더`, `-clrQuota`, `-clrSpaceQuota` |
| 쿼터 사용량 | `hdfs dfs -count -q -v -h 폴더` |
| 휴지통 | `hdfs dfs -rm`(휴지통으로), `-rm -skipTrash`(바로 삭제), `hdfs dfs -expunge`(비우기) |
| 스냅샷 | `hdfs dfsadmin -allowSnapshot 폴더`, `hdfs dfs -createSnapshot 폴더 이름`, `hdfs snapshotDiff 폴더 s1 s2`, `폴더/.snapshot/이름/` 읽기 |
| DataNode 빼기·넣기 | `dfs.hosts.exclude` 파일 편집 → `hdfs dfsadmin -refreshNodes` |
| 안전 모드 | `hdfs dfsadmin -safemode get`, `enter`, `leave`, `wait` |
| 디스크 고르게 | `hdfs balancer -threshold 10` |
| 이 코스 도구 | `hview.py health|nodes|blocks|ok`, `hwait_repl`, `hwait_admin 워커 상태`, `hlog 노드 패턴` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　장애 전후의 파일 상태 → 복제 상태와 다시 읽은 데이터

1. **Skydive에 요청** “이 실습에서 ‘장애 전후의 파일 상태’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 7-1. 아침 점검 30초’입니다.
3. **결과 확인** **복제 상태와 다시 읽은 데이터**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 이름 쿼터 100인 폴더에 하위 폴더 9개를 만들었습니다. 파일은 몇 개까지 넣을 수 있나요?

실행기 계획 · 출력 대조 8 / 실행 후 직접 확인 1 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의](00-overview-first-job.md)의 `lab_up`으로 클러스터를 띄운 상태에서 시작합니다. 이 강의의 LAB은 모두 무료(로컬 Docker)입니다.

```bash
source data-processing/hadoop/labs/env.sh
```

### LAB 7-1. 아침 점검 30초

```bash
hx bash -c 'hdfs dfsadmin -report 2>/dev/null | grep -E "^Live datanodes|^Dead datanodes"
hdfs dfsadmin -report 2>/dev/null | grep -m3 -E "Under replicated blocks|Blocks with corrupt replicas|Missing blocks:"
hdfs dfsadmin -safemode get
yarn node -list 2>/dev/null | grep -c RUNNING | sed "s/^/RUNNING NodeManager /"' 2>/dev/null
```

예상 출력:

<!-- lab: expect -->
```text
Live datanodes (3):
	Under replicated blocks: 0
	Blocks with corrupt replicas: 0
	Missing blocks: 0
Safe mode is OFF
RUNNING NodeManager 3
```

- 여섯 줄이 아침 점검의 전부입니다. 살아 있는 DataNode 수, 복제 부족·손상·유실 블록 0, 안전 모드 OFF, NodeManager 수. 운영에서는 같은 값을 NameNode JMX(`NumLiveDataNodes`, `UnderReplicatedBlocks`, `CorruptBlocks`, `MissingBlocks`)로 모니터링 시스템이 읽습니다([온프레미스 모니터링 코스](../../../observability/onprem-monitoring/README.md)).
- `Missing blocks`가 0이 아니면 그 블록을 가진 파일은 읽을 수 없습니다. 가장 먼저 볼 숫자입니다.
- `Under replicated`가 계속 0이 아니면 이유를 찾아야 합니다. 흔한 원인은 복제 계수가 노드 수보다 큰 파일입니다. MapReduce 작업 제출 파일은 기본 복제 10이라 노드 3대 클러스터에서 작업이 도는 동안 늘 복제 부족으로 보입니다(이 LAB은 3으로 낮춤).

### LAB 7-2. 쿼터: 무엇을 세는가

```bash
hx bash -c 'Q=/user/hadoop/l07
for s in $(hdfs dfs -ls -C $Q/snap/.snapshot 2>/dev/null); do hdfs dfs -deleteSnapshot $Q/snap ${s##*/} >/dev/null; done   # 다시 실행할 때 정리
hdfs dfs -rm -r -f -skipTrash $Q >/dev/null 2>&1; hdfs dfs -mkdir -p $Q/names $Q/space
hdfs dfsadmin -setQuota 3 $Q/names
for i in 1 2 3; do echo $i | hdfs dfs -put - $Q/names/f$i 2>/tmp/e && echo "f$i 저장" || echo "f$i 거부: $(grep -o "quota=[0-9]* file count=[0-9]*" /tmp/e)"; done
hdfs dfsadmin -setSpaceQuota 10m $Q/space
echo hello | hdfs dfs -put - $Q/space/a.txt 2>/tmp/e && echo "a.txt 저장" || echo "a.txt 거부: $(grep -o "diskspace consumed = .*" /tmp/e)"
echo hello | hdfs dfs -D dfs.blocksize=1m -put - $Q/space/b.txt 2>/dev/null && echo "b.txt(블록 1MB) 저장"
hdfs dfs -count -q -v $Q/names $Q/space | awk "{printf \"%-12s %-10s %-12s %-16s %-11s %s\n\", \$1, \$2, \$3, \$4, \$6, \$8}"' 2>/dev/null
```

예상 출력:

<!-- lab: expect -->
```text
f1 저장
f2 저장
f3 거부: quota=3 file count=4
a.txt 거부: diskspace consumed = 268435456 B = 256 MB
b.txt(블록 1MB) 저장
QUOTA        REM_QUOTA  SPACE_QUOTA  REM_SPACE_QUOTA  FILE_COUNT  PATHNAME
3            0          none         inf              2           /user/hadoop/l07/names
none         inf        10485760     10485748         1           /user/hadoop/l07/space
```

- 이름 쿼터 3인데 파일이 2개만 들어갔습니다. **폴더 자신이 1개로 세어지기** 때문입니다(폴더 1 + 파일 2 = 3).
- 6바이트 파일 `a.txt`가 공간 쿼터 10MB에 막혔습니다. HDFS는 블록을 쓰기 시작할 때 "블록 크기 × 복제 수" = 128MB × 2 = 256MB를 미리 잡아 쿼터와 비교하기 때문입니다. 다 쓰고 나면 실제 크기(6B × 2 = 12B)만 사용량으로 남습니다.
- 블록 크기를 1MB로 낮추면(1MB × 2 = 2MB 예약) 같은 파일이 들어갑니다. `REM_SPACE_QUOTA`가 10,485,760 − 12 = 10,485,748입니다. 운영에서 공간 쿼터는 "블록 크기 × 복제 수"보다 충분히 크게 잡아야 합니다.

### LAB 7-3. 휴지통과 스냅샷

```bash
hx bash -c 'D=/user/hadoop/l07/snap
hdfs dfs -rm -r -f -skipTrash /user/hadoop/.Trash >/dev/null 2>&1
hdfs dfs -mkdir -p $D; echo "v1" | hdfs dfs -put - $D/report.csv
hdfs dfsadmin -allowSnapshot $D
hdfs dfs -createSnapshot $D s1
echo "v2" | hdfs dfs -appendToFile - $D/report.csv
echo "new" | hdfs dfs -put - $D/extra.csv
hdfs dfs -createSnapshot $D s2
hdfs snapshotDiff $D s1 s2 | grep -E "^[-+MR]"
hdfs dfs -rm $D/report.csv 2>/dev/null
echo "휴지통: $(hdfs dfs -ls -C -R /user/hadoop/.Trash/Current | grep report)"
echo "s1 시점: $(hdfs dfs -cat $D/.snapshot/s1/report.csv | tr "\n" " ")"
echo "s2 시점: $(hdfs dfs -cat $D/.snapshot/s2/report.csv | tr "\n" " ")"
hdfs dfs -cp $D/.snapshot/s1/report.csv $D/report.csv && echo "s1에서 복원: $(hdfs dfs -cat $D/report.csv)"
hdfs dfs -rm -r $D 2>&1 | grep -o "cannot be deleted since .*"' 2>/dev/null
```

예상 출력:

<!-- lab: expect -->
```text
Allowing snapshot on /user/hadoop/l07/snap succeeded
Created snapshot /user/hadoop/l07/snap/.snapshot/s1
Created snapshot /user/hadoop/l07/snap/.snapshot/s2
M	.
+	./extra.csv
M	./report.csv
휴지통: /user/hadoop/.Trash/Current/user/hadoop/l07/snap/report.csv
s1 시점: v1
s2 시점: v1 v2
s1에서 복원: v1
cannot be deleted since /user/hadoop/l07/snap is snapshottable and already has snapshots
```

- `snapshotDiff` 결과의 `M`은 수정, `+`는 생성입니다. 덧붙인(`appendToFile`) 파일은 `M`, 새 파일은 `+`입니다. 참고로 `put -f`로 덮어쓰면 지우고 새로 만든 것이라 `-`와 `+`가 함께 나옵니다.
- `-rm`은 파일을 휴지통 `/user/hadoop/.Trash/Current/원래경로`로 옮겼습니다. `-skipTrash`를 쓰거나 다른 사용자가 지우면 휴지통을 거치지 않습니다. 휴지통은 클라이언트 기능이라 Java API `FileSystem.delete()`로 지운 파일은 휴지통에 가지 않습니다(Spark `overwrite`도 마찬가지).
- 스냅샷은 지워진 파일도 그 시점 내용 그대로 보여 줍니다. 블록을 복사하지 않으므로 만들 때 비용은 거의 0이지만, 스냅샷이 가리키는 블록은 원본을 지워도 디스크에서 사라지지 않습니다. 오래된 스냅샷을 지우지 않으면 공간이 계속 찹니다.
- 스냅샷이 있는 폴더는 지울 수 없습니다. 실수로 폴더 전체를 지우는 사고도 막아 줍니다.

### LAB 7-4. DataNode 디커미션과 되돌리기

worker2를 뺍니다. 블록이 모두 worker1(같은 랙)로 옮겨진 뒤 `Decommissioned`가 되는지, 다시 넣으면 남는 복제본이 정리되는지 봅니다.

```bash
hx python3 /opt/efl/tools/hview.py nodes
start=$(date +%s)
hon namenode bash -c 'echo worker2 > /tmp/hadoop-hadoop/dfs.exclude && hdfs dfsadmin -refreshNodes' 2>/dev/null
sleep 1; hx python3 /opt/efl/tools/hview.py nodes | grep worker2
hwait_admin worker2 Decommissioned
[ $(( $(date +%s) - start )) -le 180 ] && echo "디커미션 3분 이내 완료"
hx python3 /opt/efl/tools/hview.py nodes
hx python3 /opt/efl/tools/hview.py health /
```

예상 출력:

<!-- lab: expect -->
```text
worker1  live   In Service               블록 352
worker2  live   In Service               블록 12
worker3  live   In Service               블록 361
Refresh nodes successful
worker2  live   Decommission In Progress 블록 12
worker2: Decommissioned
디커미션 3분 이내 완료
worker1  live   In Service               블록 361
worker2  live   Decommissioned           블록 12
worker3  live   In Service               블록 361
상태 HEALTHY | 블록 361 | 복제 부족 0 | 복제 과잉 0 | 손상 0 | 유실 0
```

- `refreshNodes` 직후 worker2가 `Decommission In Progress`가 됐고, worker2의 블록이 worker1로 복사된 뒤 `Decommissioned`가 됐습니다. 블록 수는 실행마다 다릅니다. 이번 실측은 worker2 블록 166개, 약 40초였습니다.
- `Decommissioned` 노드의 블록 수는 줄지 않습니다. 복제본은 디스크에 남아 있고 다른 복제본이 모두 사라졌을 때만 읽힙니다. 이제 컨테이너를 꺼도 복제 부족이 생기지 않습니다.
- worker3 블록 수는 변하지 않습니다. 모든 블록이 이미 `/rack2`의 유일한 노드인 worker3에 있기 때문입니다([02 강의](02-hdfs-replication-failure.md)).

다시 넣고, 디스크 균형을 확인합니다.

```bash
hon namenode bash -c ': > /tmp/hadoop-hadoop/dfs.exclude && hdfs dfsadmin -refreshNodes' 2>/dev/null
hwait_admin worker2 "In Service"
hwait_repl /
hx python3 /opt/efl/tools/hview.py nodes
hx bash -c 'hdfs balancer -threshold 1 2>&1 | grep -o "The cluster is balanced. Exiting..."'
```

예상 출력:

<!-- lab: expect -->
```text
Refresh nodes successful
worker2: In Service
회복 완료: 상태 HEALTHY | 블록 361 | 복제 부족 0 | 복제 과잉 0 | 손상 0 | 유실 0
worker1  live   In Service               블록 361
worker2  live   In Service               블록 3
worker3  live   In Service               블록 361
The cluster is balanced. Exiting...
```

- 다시 넣자 같은 블록이 worker1·worker2에 모두 있게 되어(복제 과잉) NameNode가 worker2 쪽 복제본을 지웠습니다. 결과적으로 worker2는 거의 빈 노드가 됐습니다.
- 그런데 밸런서는 "균형 잡혔다"고 합니다. 밸런서는 블록 수가 아니라 **디스크 사용률(%)** 을 비교하는데, 이 LAB 노드의 디스크는 각 250GB 정도라 사용률 차이가 1%도 안 되기 때문입니다. 실제 클러스터에서 노드를 새로 넣거나 되돌린 뒤에는 `-threshold 10`(기본) 정도로 밸런서를 돌립니다. 대역폭은 `dfs.datanode.balance.bandwidthPerSec`(기본 100MB/s)로 제한합니다.

### LAB 7-5. 안전 모드: 쓰기만 막기

업그레이드·백업처럼 이름 공간을 잠시 얼려야 할 때 씁니다.

```bash
hx bash -c 'hdfs dfsadmin -safemode enter
echo x | hdfs dfs -put -f - /user/hadoop/l07/sm.txt 2>&1 | grep -o "Name node is in safe mode."
echo "읽기: $(hdfs dfs -cat /user/hadoop/l07/snap/report.csv)"
hdfs dfsadmin -safemode leave
echo x | hdfs dfs -put -f - /user/hadoop/l07/sm.txt && echo "쓰기 성공"' 2>/dev/null
```

예상 출력:

<!-- lab: expect -->
```text
Safe mode is ON
Name node is in safe mode.
읽기: v1
Safe mode is OFF
쓰기 성공
```

- 안전 모드에서는 쓰기(파일 만들기·지우기·이름 바꾸기)가 거부되고 읽기는 됩니다. NameNode가 시작할 때도 블록 보고가 `dfs.namenode.safemode.threshold-pct`(기본 0.999)만큼 모일 때까지 이 상태입니다([03 강의](03-namenode-metadata.md)).
- 실행 중인 MapReduce·Spark 작업은 출력 쓰기에서 실패합니다. 수동 안전 모드는 작업이 없는 시간에 켭니다.

### LAB 7-6. 장애 훈련: 복구가 멈춘 손상 복제본

[02 강의](02-hdfs-replication-failure.md) LAB 2-5에서는 worker1 복제본을 깨뜨렸고 몇 초 만에 worker2로 교체됐습니다. 이번에는 **worker3**(`/rack2`에 혼자 있는 노드) 복제본을 깨뜨립니다.

```bash
hx bash -c 'seq 1 200000 > /tmp/l07.txt; hdfs dfs -put -f /tmp/l07.txt /user/hadoop/l07/stuck.txt' 2>/dev/null
ID=$(hx bash -c "hdfs fsck /user/hadoop/l07/stuck.txt -files -blocks 2>/dev/null | grep -o 'blk_[0-9]*' | head -1")
hon worker3 bash -c "f=\$(find /tmp/hadoop-hadoop/dfs/data -name $ID)
printf XXXXXXXX | dd of=\$f bs=1 seek=100 conv=notrunc 2>/dev/null
echo \"읽은 내용 = 원본: \$( [ \"\$(hdfs dfs -cat /user/hadoop/l07/stuck.txt 2>/tmp/err | md5sum)\" = \"\$(seq 1 200000 | md5sum)\" ] && echo 예)\"
echo \"클라이언트 경고: \$(grep -c 'Found Checksum error' /tmp/err)줄\""
sleep 20
hx python3 /opt/efl/tools/hview.py blocks /user/hadoop/l07/stuck.txt | head -1
hx python3 /opt/efl/tools/hview.py health /user/hadoop/l07/stuck.txt
hlog namenode 'Failed to place enough replicas' | tail -1 | grep -o 'still in need of 1 to reach 2'
```

예상 출력:

<!-- lab: expect -->
```text
읽은 내용 = 원본: 예
클라이언트 경고: 1줄
블록 0   1288895 B  복제 1  worker1(/rack1) worker3(/rack2)[CORRUPT]
상태 HEALTHY | 블록 1 | 복제 부족 1 | 복제 과잉 0 | 손상 0 | 유실 0
still in need of 1 to reach 2
```

- 사용자는 정상 데이터를 받았습니다(LAB 2-5와 같음). 하지만 20초가 지나도 블록은 `복제 1`이고 worker3 복제본에 `[CORRUPT]`가 붙어 있습니다. `복제 부족 1`이 줄지 않습니다.
- NameNode 로그의 `Failed to place enough replicas, still in need of 1 to reach 2`가 원인입니다. 그림 7-4대로 랙마다 1개만 둘 수 있는데 `/rack2`의 유일한 자리는 손상 복제본이 차지하고 있습니다.
- `fsck` 상태가 `HEALTHY`이고 `손상 0`인 점에 주의하세요. `fsck`의 손상 블록은 **모든** 복제본이 손상된 블록만 셉니다. 복제본 하나가 손상된 블록은 `dfsadmin -report`의 `Blocks with corrupt replicas`나 JMX `CorruptBlocks`로 봐야 합니다.

복구: worker3의 손상 블록 파일을 지우고 DataNode를 재시작합니다. DataNode가 새로 블록 보고를 보내면 NameNode는 worker3에 그 블록이 없다고 보고 정상 복제본(worker1·2)에서 다시 복사합니다.

```bash
ID=$(hx bash -c "hdfs fsck /user/hadoop/l07/stuck.txt -files -blocks 2>/dev/null | grep -o 'blk_[0-9]*' | head -1")
hon worker3 bash -c "find /tmp/hadoop-hadoop/dfs/data -name '${ID}*' -delete
hdfs --daemon stop datanode; hdfs --daemon start datanode" 2>/dev/null
hwait_dn 3
hwait_repl /user/hadoop/l07/stuck.txt
hx python3 /opt/efl/tools/hview.py blocks /user/hadoop/l07/stuck.txt | head -1
```

예상 출력:

<!-- lab: expect -->
```text
live DataNode 3
회복 완료: 상태 HEALTHY | 블록 1 | 복제 부족 0 | 복제 과잉 0 | 손상 0 | 유실 0
블록 0   1288895 B  복제 2  worker1(/rack1) worker3(/rack2)
```

- 블록이 다시 `복제 2`이고 worker3 복제본이 정상입니다.
- 운영에서 같은 상황이 생기면 ① 랙을 하나 더 만들거나 노드를 작은 랙에 추가해 자리를 만들고 ② 급하면 손상 복제본 파일을 지우고 DataNode를 재시작합니다. 손상된 디스크 자체가 원인이면 그 디스크를 `dfs.datanode.data.dir`에서 빼고(핫 스왑: `hdfs dfsadmin -reconfig datanode 호스트:포트 start`) 교체합니다.
- 근본 원인은 랙 불균형입니다. 랙마다 노드 수를 비슷하게 두면 같은 랙 안에서 새 자리를 찾을 수 있습니다.

실습을 마치면 클러스터를 내립니다(컨테이너·볼륨 삭제, 이미지는 남김).

<!-- lab: skip -->
```bash
lab_down
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 공간 쿼터가 작은 파일에도 걸림 | 쓰기 시작 시 블록 크기 × 복제 수를 예약 | 쿼터를 블록 크기 × 복제 수 × 동시 쓰기 수보다 크게. 작은 쿼터 폴더는 `dfs.blocksize`를 낮춤 |
| 이름 쿼터는 폴더 자신을 포함 | 이름 공간 객체 수를 셈 | 한도 = 원하는 파일 수 + 폴더 수 |
| 휴지통은 셸 기능 | `FileSystem.delete()`는 바로 삭제 | 중요한 폴더는 스냅샷으로 보호. 스냅샷이 있는 폴더는 지울 수 없음 |
| 스냅샷이 공간을 붙잡음 | 지운 파일의 블록도 스냅샷이 참조 | 보존 기간을 정해 오래된 스냅샷 삭제(`-deleteSnapshot`) |
| 디커미션이 끝나지 않음 | 복제 계수 > 남은 노드 수, 또는 랙 규칙 | `hlog namenode 'still has .* blocks to replicate'`, 파일 복제 계수 낮추기, 노드 추가 |
| 디커미션이 느림 | 재복제 속도 제한(기본 multiplier 2, max-streams 2) | 업무 시간 밖이면 값을 올림. 이 LAB은 10 |
| 랙 불균형이면 복구가 멈춤 | 랙당 최대 복제본 수 | 랙마다 노드 수 비슷하게. 1노드 랙은 피함 |
| 밸런서는 사용률(%)만 봄 | 블록 수·파일 수가 아니라 디스크 비율 | 디스크 크기가 다른 노드가 섞이면 블록 수가 달라도 균형으로 봄 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `Under replicated blocks`가 줄지 않음 | 복제 계수 > 노드 수인 파일, 랙 규칙, 디스크 꽉 참 | `hx hdfs fsck /` 출력의 `Target Replicas is N but found M` 줄 |
| `Blocks with corrupt replicas`가 0이 아닌데 fsck는 HEALTHY | 복제본 일부만 손상 | `hx python3 /opt/efl/tools/hview.py blocks 경로`의 `[CORRUPT]`, `hlog namenode 'Failed to place'` |
| `NSQuotaExceededException` | 이름 쿼터(폴더 포함) 초과 | `hx hdfs dfs -count -q -v 폴더`, `-setQuota`로 늘리거나 작은 파일 합치기(HAR, [03 강의](03-namenode-metadata.md)) |
| `DSQuotaExceededException`(작은 파일인데) | 블록 크기 × 복제 수 예약 | 쿼터 늘리기 또는 `-D dfs.blocksize=` |
| `Name node is in safe mode` | 시작 직후 블록 보고 대기, 또는 누가 수동으로 켬 | `hx hdfs dfsadmin -safemode get`, 블록 보고 대기면 `-safemode wait` |
| 디커미션 영원히 진행 중 | 남은 노드로 복제 계수를 못 채움 | `hlog namenode DatanodeAdminDefaultMonitor` |
| 노드를 뺐다 넣었더니 거의 빈 노드 | 남는 복제본이 그 노드에서 지워짐 | `hx python3 /opt/efl/tools/hview.py nodes`, `hdfs balancer` |

## 확인 문제

1. 이름 쿼터 100인 폴더에 하위 폴더 9개를 만들었습니다. 파일은 몇 개까지 넣을 수 있나요?
2. 블록 크기 256MB, 복제 3인 클러스터에서 공간 쿼터 500MB 폴더에 1KB 파일을 쓰면 어떻게 되나요?
3. 휴지통과 스냅샷 중 Spark 작업이 `overwrite`로 지운 파일을 되살릴 수 있는 것은?
4. 노드 4대(랙 하나), 복제 3에서 노드 2대를 동시에 디커미션하면 어떻게 되나요?
5. LAB 7-6과 같은 멈춤을 노드를 추가해서 풀려면 어느 랙에 넣어야 하나요?

<details><summary>답 보기</summary>

1. 폴더 자신 1 + 하위 폴더 9 = 10개를 이미 썼으므로 파일은 90개입니다.
2. 쓰기 시작 시 256MB × 3 = 768MB를 예약하므로 500MB 쿼터를 넘어 거부됩니다.
3. 스냅샷입니다. 휴지통은 `hdfs dfs -rm` 셸 명령만 거치고, Spark는 `FileSystem.delete()`를 직접 부르므로 휴지통에 가지 않습니다. 스냅샷이 걸린 폴더라면 `.snapshot/이름/`에서 복사해 되살립니다.
4. 남는 노드가 2대라 복제 3을 채울 수 없어 디커미션이 끝나지 않습니다(`Decommission In Progress` 유지). 한 대씩 하거나, 노드를 먼저 추가합니다.
5. `/rack2`입니다. `/rack2`에 노드가 하나 더 있으면 같은 랙 안에 새 복제본 자리가 생깁니다. `/rack1`에 넣어도 랙당 최대 1개 규칙 때문에 풀리지 않습니다.

</details>
