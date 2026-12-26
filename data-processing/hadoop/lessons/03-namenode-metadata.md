# 03. NameNode를 다시 켜도 파일 목록이 남는 이유

[← 이전: 02 복제·장애](02-hdfs-replication-failure.md) · [학습 순서](../learning-path.md) · [다음: 04 YARN →](04-yarn-resources.md)

파일 이름과 블록 목록을 기억하는 NameNode를 껐다 켜면 어떻게 될까요? 서버가 꺼지면 메모리도 비워질 텐데, 다시 켜자 이전에 만든 폴더와 파일이 그대로 보입니다.

이름과 디렉터리 구조를 한 시점에 저장한 파일이 **fsimage**입니다. 그 뒤에 일어난 변경을 **edits**라는 기록에 남겨 두면, 재시작할 때 두 가지를 차례로 읽어 마지막 상태를 복원할 수 있습니다. 파일 하나를 올려서 어떤 변경이 기록됐는지 찾아보고, 재시작한 서버가 잠시 쓰기를 받지 않는 이유도 확인해 봅니다.

[용어 사전](../glossary.md) · [공식 문서: HDFS 사용자 가이드(체크포인트·안전 모드)](https://hadoop.apache.org/docs/r3.5.0/hadoop-project-dist/hadoop-hdfs/HdfsUserGuide.html) · [HA with QJM](https://hadoop.apache.org/docs/r3.5.0/hadoop-project-dist/hadoop-hdfs/HDFSHighAvailabilityWithQJM.html) · [오프라인 이미지·edits 뷰어](https://hadoop.apache.org/docs/r3.5.0/hadoop-project-dist/hadoop-hdfs/HdfsImageViewer.html)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- NameNode 디렉터리의 fsimage·edits·seen_txid가 각각 무엇인지 설명합니다.
- `hdfs dfs -put` 한 번이 edits에 어떤 연산들로 남는지 `oev`로 확인합니다.
- 체크포인트를 만들고 `oiv`로 fsimage 안의 파일 목록을 읽습니다.
- 재시작 뒤 안전 모드가 왜 생기고 언제 풀리는지 설명합니다.
- 작은 파일이 NameNode 메모리를 얼마나 쓰는지 계산하고 HAR로 줄입니다.

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| fsimage | 장부를 통째로 복사해 둔 사진 | 어느 시점의 이름 공간 전체(디렉터리·파일·블록 ID 목록·권한)를 담은 파일. `fsimage_<트랜잭션 ID>` |
| edits(편집 로그) | 사진 뒤에 적은 변경 메모 | fsimage 이후의 변경을 순서대로 적은 로그. `edits_<시작>-<끝>`(닫힌 구간), `edits_inprogress_<시작>`(쓰는 중) |
| 트랜잭션 ID(txid) | 변경 메모 번호 | 이름 공간을 바꾸는 연산마다 1씩 증가하는 번호 |
| seen_txid | 마지막으로 본 메모 번호 | 재시작할 때 변경 기록이 필요한 지점까지 남아 있는지 확인하는 번호 |
| 체크포인트(checkpoint) | 사진을 새로 찍기 | fsimage + edits를 합쳐 새 fsimage를 만드는 것. Standby NameNode나 Secondary NameNode가 주기적으로 수행 |
| 안전 모드(safe mode) | 개점 준비 중 | 읽기만 되고 이름 공간 변경·복제는 막힌 상태. 시작 직후 블록의 99.9%가 보고될 때까지 |
| Secondary NameNode | 사진 찍어 주는 조수 | HA가 아닐 때 체크포인트만 대신 해 주는 프로세스. 이름과 달리 대기 NameNode가 아님 |
| Standby NameNode | 대기 중인 부점장 | HA 구성에서 edits를 따라 읽으며 메모리를 맞춰 두는 두 번째 NameNode. 장애 시 Active로 전환 |
| JournalNode | 변경 메모를 나눠 보관하는 공증인 | HA에서 edits를 다수결(3대 중 2대)로 저장하는 프로세스. Active만 쓸 수 있음(QJM) |
| ZKFC | 점장 교대 감시원 | ZooKeeper Failover Controller. NameNode 상태를 보고 ZooKeeper 잠금으로 Active를 정함 |
| 작은 파일 문제(small files) | 손톱만 한 상자 수백만 개 | 블록보다 훨씬 작은 파일이 많아 NameNode 객체 수와 맵 태스크 수가 폭증하는 문제 |
| HAR(Hadoop Archive) | 작은 상자들을 큰 상자 하나에 담기 | 여러 파일을 `part-*` 파일 몇 개와 인덱스로 묶은 읽기 전용 보관 형식. `har://`로 그대로 읽음 |

## 2. 구조

**그림 3-1a. 물리 구조: 실습에서 변경 기록을 쓰는 위치**

```mermaid
flowchart TB
    N["NameNode 한 대"] -->|"edits 추가 후 fsync"| D[("로컬 name 디렉터리")]
```

`/tmp/hadoop-hadoop/dfs/name/current`에 `VERSION`, `seen_txid`, `fsimage_N`, `edits_A-B`, `edits_inprogress_C`가 있습니다. 이 서버가 멈추면 바로 이어받을 대기 서버가 없습니다.

**그림 3-1b. 물리 구조: 운영 환경에서 대기 서버가 따라가는 경로**

```mermaid
flowchart TB
    Z["ZooKeeper 3대 · ZKFC 2개"] -.->|"Active 선출"| A["Active NameNode"]
    A -->|"edits 기록"| J[("JournalNode 3대")]
    J -.->|"변경 기록 제공"| S["Standby NameNode"]
```

Active는 세 대 중 두 대 이상에 기록해야 성공으로 봅니다. Standby는 변경을 읽어 체크포인트를 만들고 새 fsimage를 Active에 보냅니다.

| 구성 요소 | 하는 일 | LAB에 있나 |
| --- | --- | --- |
| NameNode 메모리 | 이름 공간 + 블록 위치 지도. 모든 메타데이터 요청을 처리 | 있음 |
| name 디렉터리 | fsimage·edits 보관. 여러 디스크(`dfs.namenode.name.dir`에 쉼표로 여러 경로)에 같은 내용을 씀 | 있음(1개) |
| JournalNode | HA에서 edits를 과반수로 저장. Active 한 대만 쓰도록 에포크 번호로 막음 | 없음 |
| Standby NameNode | edits를 따라 읽어 메모리를 맞춤, 체크포인트를 만들어 Active에 올림 | 없음(체크포인트는 LAB 3-3에서 손으로) |
| ZKFC + ZooKeeper | Active 장애를 감지하고 자동 전환, 옛 Active 차단(펜싱) | 없음 |

**그림 3-2. 논리 구조: 재시작할 때 메모리를 다시 만드는 재료**

```mermaid
flowchart LR
    IMG["fsimage_N<br/>N번 시점 이름 공간"] -->|"1 읽기"| MEM["NameNode 메모리<br/>이름 공간"]
    ED["edits N+1 ~ M<br/>그 뒤 변경"] -->|"2 다시 적용"| MEM
    BR["DataNode 블록 보고"] -->|"3 블록 위치 채우기"| MAP["블록 → DataNode 지도"]
    MEM --> MAP
    MAP -->|"보고된 블록 99.9% 이상 + 5초"| OUT["안전 모드 해제"]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class IMG,ED store
    class MEM,MAP,OUT ctrl
```

fsimage에는 블록 위치가 없다는 점([01 강의](01-hdfs-architecture.md))이 그림 3-2의 3단계를 만듭니다. 블록 위치는 DataNode가 알려 줘야만 알 수 있으므로, 그 전에는 복제 부족 판단도 할 수 없어 쓰기와 복제를 막습니다.

## 3. 동작 흐름

### 3-1. 변경 한 번이 기록되는 순서

**그림 3-3. 동작 흐름: 클라이언트의 mkdir 한 번**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant NN as NameNode (메모리)
    participant E as edits_inprogress (디스크)
    C->>NN: mkdirs(/a/b)
    NN->>NN: 권한 확인, 이름 공간 잠금 안에서 변경
    NN->>E: OP_MKDIR 기록 (txid +1)
    NN->>E: fsync (여러 요청을 묶어 한 번에)
    NN-->>C: 성공
    Note over NN,E: 변경은 메모리 + edits에만. fsimage는 체크포인트 때만 갱신
```

### 3-2. 체크포인트와 재시작

**그림 3-4. 상태 변화: NameNode가 안전 모드를 벗어나는 조건**

```mermaid
stateDiagram-v2
    state "fsimage 읽기" as LOAD
    state "edits 다시 적용" as REPLAY
    state "안전 모드 · 읽기 전용" as SAFE
    state "정상 운영" as ACTIVE
    [*] --> LOAD
    LOAD --> REPLAY
    REPLAY --> SAFE: 새 edits_inprogress 열기
    SAFE --> ACTIVE: 블록 보고율 충족 후 대기 시간 경과
```

안전 모드에서 블록 보고를 모읍니다. 이 예에서는 보고율이 99.9% 이상이 된 뒤 추가 대기 시간(`extension`)이 지나야 쓰기가 열립니다.

디스크 여유 공간이 부족하거나 `dfsadmin -safemode enter`를 실행하면 다시 안전 모드에 들어갑니다. 수동 해제 명령은 `dfsadmin -safemode leave`입니다.

1. 체크포인트 주기는 `dfs.namenode.checkpoint.period`(기본 3600초) 또는 `dfs.namenode.checkpoint.txns`(기본 1,000,000건) 중 먼저 오는 쪽입니다. 체크포인트가 오래 없으면 edits가 길어져 재시작이 몇십 분씩 걸립니다.
2. 안전 모드 해제 조건은 보고된 블록 비율 `dfs.namenode.safemode.threshold-pct`(기본 0.999) 이상, 그 뒤 `dfs.namenode.safemode.extension`(기본 30초, LAB 5초)만큼 더 기다리기입니다.
3. NameNode 디스크 여유가 `dfs.namenode.resource.du.reserved`(기본 100MB) 아래로 떨어져도 스스로 안전 모드에 들어갑니다. edits를 못 쓰면 변경을 받을 수 없기 때문입니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 명령 |
| --- | --- |
| 안전 모드 상태·진입·해제·대기 | `hdfs dfsadmin -safemode get` · `enter` · `leave` · `wait` |
| 지금 edits 구간 닫기 | `hdfs dfsadmin -rollEdits` |
| 체크포인트 직접 만들기 | 안전 모드에서 `hdfs dfsadmin -saveNamespace` |
| edits를 XML로 보기 | `hdfs oev -i edits_파일 -o 출력.xml` (NameNode 노드에서) |
| fsimage를 표로 보기 | `hdfs oiv -p Delimited -i fsimage_파일 -o 출력.tsv` |
| 최신 fsimage 받아 오기(백업) | `hdfs dfsadmin -fetchImage 폴더` |
| 작은 파일 묶기 | `hadoop archive -archiveName 이름.har -p 부모 원본 대상` |
| NameNode 객체 수 | JMX `FSNamesystem`의 `FilesTotal`·`BlocksTotal` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　이름 노드의 변경 기록 → 재시작 후 복구된 경로와 블록

1. **Skydive에 요청** “이 실습에서 ‘이름 노드의 변경 기록’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 3-1. NameNode 디렉터리 들여다보기’입니다.
3. **결과 확인** **재시작 후 복구된 경로와 블록**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** fsimage와 edits만 있으면 재시작 직후 바로 쓰기를 받을 수 있나요? 이유는?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 3-1. NameNode 디렉터리 들여다보기

```bash
hon namenode bash -c 'cd /tmp/hadoop-hadoop/dfs/name/current
ls | sed -E "s/[0-9]{19}/<txid>/g" | sort -u
grep -E "^(storageType|layoutVersion|blockpoolID|clusterID)" VERSION | sort
echo "seen_txid = $(cat seen_txid) (가장 최근 edits 구간의 시작 번호)"'
```

예상 출력:

<!-- lab: expect -->
```text
edits_inprogress_<txid>
fsimage_<txid>
fsimage_<txid>.md5
seen_txid
VERSION
blockpoolID=BP-516799062-172.18.0.2-1796825091487
clusterID=CID-a7bf3048-0728-4e59-a091-4d8fb67cd210
layoutVersion=-67
storageType=NAME_NODE
seen_txid = 
```

- 파일 이름의 19자리 숫자는 트랜잭션 ID입니다. `fsimage_<txid>`는 그 번호까지 반영된 이미지이고, 그 뒤 변경은 `edits_*`에 있습니다. `.md5`는 fsimage 손상 확인용입니다.
- 막 띄운 클러스터에는 쓰는 중인 `edits_inprogress_*` 하나만 있습니다. NameNode가 재시작하거나 체크포인트·로그 굴리기(`hdfs dfsadmin -rollEdits`)를 하면 닫힌 구간 `edits_<시작>-<끝>`이 생깁니다. 앞 강의에서 클러스터를 다시 띄운 적이 있다면 그런 파일이 함께 보입니다.
- `blockpoolID`·`clusterID`는 [01 강의](01-hdfs-architecture.md) LAB 1-3에서 본 DataNode의 값과 같습니다. `layoutVersion -67`은 Hadoop 3.5 NameNode 메타데이터 형식 버전으로, 버전을 올릴 때 `-upgrade`가 필요한지 판단하는 데 씁니다.

### LAB 3-2. `put` 한 번이 edits에 남기는 연산

변경 전후로 edits 구간을 닫아(`-rollEdits`) 이 실험의 연산만 든 구간을 만든 뒤, XML로 풀어 연산 종류를 셉니다.

```bash
hx bash -c 'hdfs dfs -rm -r -f -skipTrash /user/hadoop/l03 >/dev/null
hdfs dfsadmin -rollEdits >/dev/null
hdfs dfs -mkdir /user/hadoop/l03
for i in 1 2 3; do echo "file $i" | hdfs dfs -put - /user/hadoop/l03/f$i.txt; done
hdfs dfs -mv /user/hadoop/l03/f3.txt /user/hadoop/l03/g3.txt
hdfs dfs -rm -skipTrash /user/hadoop/l03/f1.txt >/dev/null
hdfs dfsadmin -rollEdits >/dev/null' 2>/dev/null
hon namenode bash -c 'cd /tmp/hadoop-hadoop/dfs/name/current
e=$(ls edits_0* | sort | tail -1)
hdfs oev -i $e -o /tmp/l03-edits.xml 2>/dev/null
python3 /opt/efl/tools/edits.py /tmp/l03-edits.xml /user/hadoop/l03'
```

예상 출력:

<!-- lab: expect -->
```text
  3 OP_ADD
  3 OP_ADD_BLOCK
  3 OP_CLOSE
  1 OP_DELETE
  1 OP_MKDIR
  4 OP_RENAME_OLD
  예: /user/hadoop/l03/f1.txt._COPYING_ → /user/hadoop/l03/f1.txt
경로 없는 연산(블록 ID·세대 스탬프 발급):
```

- 같은 시간에 NodeManager의 로그 모으기 같은 다른 클라이언트도 edits에 기록하므로, [edits.py](../labs/tools/edits.py)로 `/user/hadoop/l03` 경로의 연산만 셉니다. 경로가 없는 블록 ID·세대 스탬프 발급 연산은 다른 클라이언트 몫까지 섞여 수가 달라질 수 있습니다.
- 파일 하나를 올리는 데 연산이 6개입니다: `OP_ADD`(파일 생성, 쓰는 중) → `OP_ALLOCATE_BLOCK_ID`·`OP_SET_GENSTAMP_V2`(블록 ID와 세대 스탬프 발급) → `OP_ADD_BLOCK` → `OP_CLOSE`(파일 닫음) → `OP_RENAME_OLD`(`._COPYING_` → 진짜 이름).
- `OP_RENAME_OLD` 4개 = `put`의 이름 바꾸기 3개 + `mv` 1개. `-skipTrash` 없는 `rm`이었다면 휴지통으로 가는 이름 바꾸기가 되어 `OP_DELETE` 대신 `OP_RENAME_OLD`가 하나 더 남았을 것입니다([07 강의](07-operations-incidents.md)).
- 블록 데이터는 edits에 없습니다. edits는 이름 공간 변경만 기록합니다.

### LAB 3-3. 체크포인트 만들고 fsimage 읽기

```bash
hx bash -c 'hdfs dfsadmin -safemode enter && hdfs dfsadmin -saveNamespace && hdfs dfsadmin -safemode leave' 2>/dev/null
hon namenode bash -c 'cd /tmp/hadoop-hadoop/dfs/name/current
img=$(ls fsimage_0* | grep -v md5 | sort | tail -1)
hdfs oiv -p Delimited -i $img -o /tmp/l03-image.tsv 2>/dev/null
head -1 /tmp/l03-image.tsv | cut -f1,2,6,7
grep "/user/hadoop/l03" /tmp/l03-image.tsv | cut -f1,2,6,7 | sort
echo "fsimage 안 전체 경로 수: $(( $(wc -l < /tmp/l03-image.tsv) - 1 ))"'
```

예상 출력:

<!-- lab: expect -->
```text
Safe mode is ON
Save namespace successful
Safe mode is OFF
Path	Replication	BlocksCount	FileSize
/user/hadoop/l03	0	0	0
/user/hadoop/l03/f2.txt	2	1	7
/user/hadoop/l03/g3.txt	2	1	7
fsimage 안 전체 경로 수:
```

- `-saveNamespace`는 안전 모드에서만 됩니다(그동안 변경이 없어야 일관된 이미지). 운영에서는 Standby NameNode가 같은 일을 서비스 중단 없이 합니다.
- fsimage 행에 블록 수(`BlocksCount`)는 있지만 블록 위치는 없습니다. 디렉터리는 복제 계수 0, 블록 0으로 나옵니다.
- 마지막 숫자(경로 수)는 앞 강의에서 만든 파일 수에 따라 달라집니다.

### LAB 3-4. NameNode 재시작 → 안전 모드 → 해제

```bash
docker compose -f data-processing/hadoop/labs/compose.yaml restart namenode >/dev/null 2>&1
start=$(date +%s)
until s=$(hx hdfs dfsadmin -safemode get 2>/dev/null) && [ -n "$s" ]; do sleep 1; done
echo "재시작 직후: $s"
hx hdfs dfs -mkdir /user/hadoop/l03/during-safemode 2>&1 | grep -o "Name node is in safe mode" | head -1
hx hdfs dfsadmin -safemode wait 2>/dev/null
echo "해제까지 약 $(( $(date +%s) - start ))초"
hx hdfs dfs -ls -C /user/hadoop/l03 2>/dev/null
```

출력 예시(초는 PC마다 다름):

```text
재시작 직후: Safe mode is ON
Name node is in safe mode
Safe mode is OFF
해제까지 약 13초
/user/hadoop/l03/f2.txt
/user/hadoop/l03/g3.txt
```

- 재시작 직후 이름 공간(파일 목록)은 fsimage + edits로 이미 복원돼 읽을 수 있습니다. 그러나 블록 위치를 모르므로 쓰기는 거부됩니다.
- DataNode 3대의 블록 보고가 모이고 5초(LAB의 `safemode.extension`) 뒤 자동으로 해제됩니다. 운영 클러스터는 블록 수억 개를 보고받느라 수 분에서 수십 분 걸리기도 합니다.

### LAB 3-5. 작은 파일 1,000개의 비용과 HAR

```bash
fsn() { hjmx namenode 'Hadoop:service=NameNode,name=FSNamesystem' '.beans[0] | "\(.FilesTotal) \(.BlocksTotal)"' | tr -d '"'; }
read f0 b0 <<< "$(fsn)"
hx bash -c 'rm -rf /tmp/small && mkdir -p /tmp/small && for i in $(seq 1 1000); do echo "row $i" > /tmp/small/s$i.txt; done
hdfs dfs -put /tmp/small /user/hadoop/l03/small
cat /tmp/small/* > /tmp/one.txt && hdfs dfs -put /tmp/one.txt /user/hadoop/l03/one.txt
hdfs dfs -du -s /user/hadoop/l03/small /user/hadoop/l03/one.txt' 2>/dev/null
read f1 b1 <<< "$(fsn)"
echo "늘어난 객체: 파일·디렉터리 $((f1 - f0)), 블록 $((b1 - b0))"
echo "NameNode 힙 추정(객체당 약 150바이트): 약 $(( (f1 - f0 + b1 - b0) * 150 / 1024 ))KB"
```

예상 출력:

<!-- lab: expect -->
```text
7893  15786  /user/hadoop/l03/small
7893  15786  /user/hadoop/l03/one.txt
늘어난 객체: 파일·디렉터리 1002, 블록 1001
NameNode 힙 추정(객체당 약 150바이트): 약 293KB
```

- 같은 7,893바이트가 작은 파일 1,000개로는 파일 1,000 + 디렉터리 1 + 블록 1,000개, 한 파일로는 파일 1 + 블록 1입니다. NameNode 객체 수가 약 1,000배 차이 납니다.
- 객체당 약 150바이트는 [Cloudera 문서(디스크 공간과 이름 공간)](https://docs.cloudera.com/runtime/7.3.2/hdfs-overview/topics/hdfs-disk-space-versus-namespace.html)가 쓰는 어림값입니다(128MB 파일 하나 = 객체 2개 ≈ 300바이트). 파일 1억 개면 블록까지 합쳐 약 30GB 힙입니다. 맵 태스크도 파일마다 하나씩 생겨 1,000개가 됩니다([05 강의](05-mapreduce.md)).

HAR로 묶으면 파일 수가 줄어듭니다. `hadoop archive`는 MapReduce 작업으로 실행됩니다.

```bash
hx bash -c 'hadoop archive -archiveName small.har -p /user/hadoop/l03 small /user/hadoop/l03/archive 2>&1 | grep -E "completed successfully"
hdfs dfs -ls -C /user/hadoop/l03/archive/small.har
hdfs dfs -count /user/hadoop/l03/archive/small.har
hdfs dfs -cat har:///user/hadoop/l03/archive/small.har/small/s777.txt
hdfs dfs -rm -r -skipTrash /user/hadoop/l03/small >/dev/null && echo "원본 1,000개 삭제"' 2>/dev/null
```

예상 출력:

<!-- lab: expect -->
```text
2026-12-09 14:52:01 INFO  Job:1765 - Job job_1796825109112_0022 completed successfully
/user/hadoop/l03/archive/small.har/_SUCCESS
/user/hadoop/l03/archive/small.har/_index
/user/hadoop/l03/archive/small.har/_masterindex
/user/hadoop/l03/archive/small.har/part-0
           1            4
row 777
원본 1,000개 삭제
```

- HAR 안은 `_index`(파일 → 위치), `_masterindex`(인덱스의 인덱스), `part-0`(내용을 이어 붙인 파일) 등 몇 개뿐이라 NameNode 객체가 수천 개에서 몇 개로 줄어듭니다.
- 대신 HAR는 읽기 전용이고, 읽을 때 인덱스를 한 번 더 거칩니다. 새 데이터라면 처음부터 큰 파일(SequenceFile, Parquet, ORC)로 쓰는 편이 낫습니다. Spark에서 출력 파일 수를 줄이는 방법은 [Spark 08 강의](../../spark/lessons/08-tables-writes.md)에서 다룹니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 이름 공간 크기 = NameNode 힙 | 모든 객체가 메모리에 있음. 객체당 약 150바이트 | 파일 수를 관리(작은 파일 합치기, HAR), 힙 크게, 필요하면 Router-based Federation으로 이름 공간 나누기 |
| 체크포인트가 없으면 재시작이 느림 | 재시작 때 마지막 fsimage 뒤 edits 전부를 다시 적용 | HA의 Standby가 주기적으로 체크포인트. 단일 NameNode면 Secondary NameNode를 띄움(이 LAB은 손으로) |
| 안전 모드에서는 쓰기 불가 | 블록 위치를 모르는 상태에서 복제 판단 금지 | 재시작 직후 작업 제출 전 `-safemode wait`. 억지 `leave`는 유실 블록을 놓칠 수 있음 |
| NameNode 디스크가 차면 스스로 안전 모드 | edits를 못 쓰면 변경 불가 | `dfs.namenode.name.dir`를 여유 있는 별도 디스크에, 여러 디스크에 동시 기록 |
| 단일 NameNode는 단일 장애점 | 이 LAB처럼 Active 하나면 장애 = HDFS 전체 중단 | 운영은 HA(Active·Standby + JournalNode 3대 + ZKFC). Hadoop 3은 NameNode 3대 이상(Standby 여러 대)도 지원 |
| HAR는 읽기 전용·추가 인덱스 조회 | 묶은 뒤 수정 불가 | 보관용으로만. 새 데이터는 큰 파일 형식으로 |
| 3.5의 잠금 세분화 | 3.5.0에서 NameNode 동시 연산 잠금이 세분화됨([3.5.0 개요](https://hadoop.apache.org/docs/r3.5.0/index.html)) | 이전 버전보다 동시 메타데이터 처리량이 늘지만, 객체 수 = 힙 관계는 그대로 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `Name node is in safe mode` 오류 | 재시작 직후, 블록 보고 부족, 디스크 여유 부족 | `hx hdfs dfsadmin -safemode get`, `hjmx namenode 'Hadoop:service=NameNode,name=NameNodeInfo' '.beans[0].Safemode'` |
| 안전 모드가 계속 안 풀림 | 보고된 블록이 99.9% 미만(DataNode가 덜 붙음, 유실 블록) | `hx hdfs dfsadmin -report`, `hx hdfs fsck / -list-corruptfileblocks` |
| NameNode 재시작이 수십 분 | 마지막 체크포인트 뒤 edits가 매우 김 | `hon namenode ls -l /tmp/hadoop-hadoop/dfs/name/current`에서 fsimage 시각과 edits 수 |
| NameNode GC가 길고 응답이 느림 | 객체 수 대비 힙 부족 | JMX `FilesTotal`·`BlocksTotal`, `hjmx namenode 'java.lang:type=Memory'` |
| 맵 태스크가 파일 수만큼 생김 | 작은 파일 | `hx hdfs dfs -count 경로`(파일 수 대비 바이트) |

## 확인 문제

1. fsimage와 edits만 있으면 재시작 직후 바로 쓰기를 받을 수 있나요? 이유는?
2. LAB 3-2에서 파일 하나를 `put`했을 때 `OP_RENAME_OLD`가 남는 이유는?
3. Secondary NameNode와 Standby NameNode의 차이는?
4. 파일 5,000만 개(평균 블록 1개)인 클러스터의 NameNode 힙을 어림해 보세요.
5. 안전 모드를 `leave`로 억지로 끄면 어떤 위험이 있나요?

<details><summary>답 보기</summary>

1. 아닙니다. 이름 공간은 복원되지만 블록 위치는 DataNode 블록 보고로만 알 수 있어서, 보고율이 기준(99.9%)을 넘을 때까지 안전 모드로 쓰기를 막습니다.
2. `hdfs dfs -put`이 먼저 `이름._COPYING_`으로 쓰고 다 쓴 뒤 진짜 이름으로 바꾸기 때문입니다. 중간에 실패해도 완성된 이름의 파일이 생기지 않습니다.
3. Secondary NameNode는 체크포인트만 만들어 주는 조수이고 장애 시 대신 서비스하지 못합니다. Standby NameNode는 JournalNode에서 edits를 따라 읽어 메모리를 같게 유지하다가 Active 장애 시 전환되고, 체크포인트도 맡습니다.
4. 파일 5,000만 + 블록 5,000만 = 객체 1억 개 × 약 150바이트 ≈ 15GB입니다. 디렉터리·여유분을 더해 힙 20GB 이상을 잡습니다.
5. 아직 보고되지 않은 블록을 유실로 판단하지 못한 채 쓰기·삭제가 진행됩니다. 실제로 유실된 블록이 있어도 늦게 발견하고, 복제 판단이 잘못될 수 있습니다.

</details>

---

[← 이전: 02 복제·장애](02-hdfs-replication-failure.md) · [학습 순서](../learning-path.md) · [다음: 04 YARN →](04-yarn-resources.md)
