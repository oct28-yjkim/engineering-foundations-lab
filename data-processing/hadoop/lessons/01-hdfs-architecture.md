# 01. HDFS에서 파일 이름을 바꿔도 블록은 그대로인 이유

[← 이전: 00 개요](00-overview-first-job.md) · [학습 순서](../learning-path.md) · [다음: 02 복제·장애 →](02-hdfs-replication-failure.md)

큰 파일을 다른 디렉터리로 옮겼는데 바로 끝났습니다. 이름을 바꿔도 마찬가지입니다. 여러 서버에 흩어진 파일 조각을 그 짧은 시간에 어떻게 다 옮겼을까요?

HDFS에서 파일 이름과 실제 내용은 따로 관리합니다. **NameNode**는 이름과 파일을 구성하는 조각의 목록을 기억하고, **DataNode**는 조각 하나하나를 디스크에 저장합니다. 이 조각을 **블록**이라고 합니다. 같은 HDFS 안에서 이름만 바꾸면 NameNode의 기록만 바뀌어도 되겠죠. 6.9MB짜리 파일을 일곱 조각으로 나눠 넣고, 이름을 바꾸기 전후에 블록 번호가 달라지는지 비교해 봅니다.

[용어 사전](../glossary.md) · [공식 문서: HDFS 아키텍처](https://hadoop.apache.org/docs/r3.5.0/hadoop-project-dist/hadoop-hdfs/HdfsDesign.html) · [hdfs-default.xml](https://hadoop.apache.org/docs/r3.5.0/hadoop-project-dist/hadoop-hdfs/hdfs-default.xml)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- 파일 하나가 블록 몇 개로, 어느 DataNode에 저장됐는지 `fsck`로 읽습니다.
- DataNode 디스크의 블록 파일(`blk_ID`)과 체크섬 파일(`.meta`) 크기를 계산으로 맞힙니다.
- 이름 바꾸기(`mv`)가 블록을 옮기지 않는 메타데이터 연산임을 블록 ID로 확인합니다.
- 블록 크기가 다르면 같은 내용이어도 기본 체크섬이 달라지는 이유를 설명합니다.

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 이름 공간(namespace) | 도서관 목록 카드 전체 | 디렉터리 트리, 파일 이름, 권한, 파일 → 블록 목록. NameNode 메모리에 있음 |
| 블록 ID | 상자 번호 | 블록마다 붙는 64비트 번호. 새 클러스터의 첫 블록은 1073741825(2^30 + 1)부터 |
| 블록 풀(block pool) | 한 NameNode가 관리하는 상자 묶음 | `BP-번호-IP-시각` 형식 ID. 여러 NameNode가 한 DataNode를 나눠 쓰는 페더레이션용 구분 |
| 블록 파일 | 상자 안 내용물 | DataNode가 실제 파일 내용을 나눠 저장하는 파일. 디스크에서는 `blk_<ID>`라는 이름으로 보입니다. |
| 체크섬 파일(.meta) | 상자 봉인 스티커 | `blk_<ID>_<세대>.meta`. 512바이트마다 CRC32C 4바이트 + 헤더 7바이트 |
| 세대 스탬프(generation stamp) | 상자 개정 번호 | 블록이 다시 쓰이거나 복구될 때 올라가는 번호. 오래된 복제본을 가려냄 |
| 하트비트(heartbeat) | "살아 있어요" 신호 | DataNode가 3초마다 NameNode에 보내는 신호. 명령(복제·삭제)을 돌려받는 통로 |
| 블록 보고(block report) | 창고 재고 목록 제출 | DataNode가 가진 블록 전체 목록을 NameNode에 보내는 것. 시작 시와 6시간마다 |
| 입력 분할(input split) | 일감 한 묶음 | 맵 태스크 하나가 처리하는 입력 범위. 기본적으로 블록 하나([05 강의](05-mapreduce.md)) |
| 파일 체크섬 | 파일 전체 지문 | `hdfs dfs -checksum`. 기본은 블록별 MD5를 다시 MD5 한 값이라 블록 크기에 따라 달라짐 |

## 2. 구조

**그림 1-1. 물리 구조: 파일 하나가 디스크에 놓이는 모습(LAB의 nums.txt)**

```mermaid
flowchart TB
    subgraph NNODE["namenode"]
        NN["NameNode JVM<br/>이름 공간 · 블록 → 위치 지도 (메모리)"]
        NDISK[("name 디렉터리<br/>fsimage · edits")]
    end
    subgraph R1["/rack1"]
        subgraph W1["worker1"]
            D1["DataNode"]
            F1[("blk_… · blk_….meta<br/>블록 일부")]
        end
        subgraph W2["worker2"]
            D2["DataNode"]
            F2[("blk_… · blk_….meta<br/>나머지 블록")]
        end
    end
    subgraph R2["/rack2"]
        subgraph W3["worker3"]
            D3["DataNode"]
            F3[("블록 7개 전부<br/>랙이 혼자라서")]
        end
    end
    NN -->|"변경 기록"| NDISK
    D1 -->|"로컬 파일"| F1
    D2 -->|"로컬 파일"| F2
    D3 -->|"로컬 파일"| F3
    D1 -.->|"하트비트 3초 · 블록 보고"| NN
    D2 -.->|"하트비트 3초 · 블록 보고"| NN
    D3 -.->|"하트비트 3초 · 블록 보고"| NN
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class D1,D2,D3 proc
    class NN ctrl
    class NDISK,F1,F2,F3 store
```

| 구성 요소 | 하는 일 | 저장 위치(이 LAB) |
| --- | --- | --- |
| NameNode | 이름 공간과 "블록 → DataNode" 지도를 메모리에 유지. 클라이언트에 블록 위치를 알려 줌 | 메모리 + `/tmp/hadoop-hadoop/dfs/name` |
| DataNode | 블록을 로컬 파일로 저장, 읽기·쓰기 처리, 하트비트·블록 보고 | `/tmp/hadoop-hadoop/dfs/data/current/BP-…/current/finalized/` |
| 블록 파일 + `.meta` | 사용자 데이터 + 체크섬. DataNode는 내용을 해석하지 않음 | DataNode 디스크 |
| 클라이언트 라이브러리 | NameNode에 위치를 묻고, DataNode와 직접 데이터를 주고받음 | 명령을 실행한 JVM(`client`) |

NameNode가 블록 위치를 디스크에 저장하지 않는다는 점이 중요합니다. fsimage에는 "파일 → 블록 ID 목록"만 있고, "블록 → 어느 DataNode"는 NameNode가 시작할 때마다 블록 보고로 다시 만듭니다([03 강의](03-namenode-metadata.md)).

**그림 1-2. 논리 구조: 파일 → 블록 → 복제본**

```mermaid
flowchart LR
    PATH["/user/hadoop/l01/nums.txt<br/>6,888,896 B · 블록 크기 1MB · 복제 2"]
    PATH --> B0["블록 0<br/>1,048,576 B"]
    PATH --> B1["블록 1 ~ 5<br/>각 1,048,576 B"]
    PATH --> B6["블록 6<br/>597,440 B (남은 만큼)"]
    B0 --> R0A["복제본: worker3"]
    B0 --> R0B["복제본: worker1 또는 worker2"]
    B6 --> R6A["복제본: worker3"]
    B6 --> R6B["복제본: worker1 또는 worker2"]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class B0,B1,B6,R0A,R0B,R6A,R6B store
```

## 3. 동작 흐름

**그림 1-3. 동작 흐름: 파일을 읽을 때 NameNode와 DataNode의 역할**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트 (hdfs dfs -cat)
    participant NN as NameNode
    participant DA as DataNode (가까운 복제본)
    participant DB as DataNode (다른 복제본)
    C->>NN: getBlockLocations(경로, 0, 길이)
    NN-->>C: 블록 목록 + 블록마다 DataNode 목록 (가까운 순 정렬)
    loop 블록마다
        C->>DA: 블록 읽기 요청 (오프셋)
        DA-->>C: 데이터 + 체크섬 (512바이트 단위)
        Note over C: 체크섬 검증. 틀리면 DB에서 다시 읽고 NameNode에 보고
    end
    C->>C: 바이트를 이어 붙여 출력
```

1. 클라이언트는 NameNode에서 **위치만** 받습니다. 데이터는 NameNode를 거치지 않고 DataNode에서 바로 옵니다. 그래서 NameNode 한 대가 수천 대 DataNode를 감당할 수 있습니다.
2. NameNode는 DataNode 목록을 클라이언트와의 **네트워크 거리** 순으로 정렬합니다. 같은 노드 → 같은 랙 → 다른 랙 순입니다([02 강의](02-hdfs-replication-failure.md) LAB 2-3).
3. 클라이언트는 받은 데이터의 체크섬을 직접 검증합니다. 틀린 복제본은 NameNode에 보고하고 다른 복제본에서 읽습니다([02 강의](02-hdfs-replication-failure.md) LAB 2-6).

쓰기 흐름(복제 파이프라인)은 [02 강의](02-hdfs-replication-failure.md) 그림 2-3에서 다룹니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 명령 |
| --- | --- |
| 블록 크기를 정해 올리기 | `hdfs dfs -D dfs.blocksize=1048576 -put 로컬 HDFS` |
| 파일의 크기·블록 크기·복제 수 | `hdfs dfs -stat "%b %o %r" 경로` |
| 블록 목록과 위치·랙 | `hdfs fsck 경로 -files -blocks -locations -racks` |
| 사용량(논리 크기와 복제 포함 크기) | `hdfs dfs -du -s 경로` |
| 디렉터리·파일·바이트 수 | `hdfs dfs -count 경로` |
| 파일 체크섬(블록 크기 무관하게) | `hdfs dfs -D dfs.checksum.combine.mode=COMPOSITE_CRC -checksum 경로` |
| NameNode 지표 | `http://127.0.0.1:9870/jmx?qry=Hadoop:service=NameNode,name=FSNamesystem` |
| 이 코스 도구 | `hx python3 /opt/efl/tools/hview.py blocks 경로`(블록별 노드 이름), `nodes`, `health` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　파일 이름과 블록 위치 → 메타데이터와 실제 데이터의 담당 노드

1. **Skydive에 요청** “이 실습에서 ‘파일 이름과 블록 위치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 1-1. 클러스터 설정 읽기’입니다.
3. **결과 확인** **메타데이터와 실제 데이터의 담당 노드**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 128MB 블록 크기에서 300MB 파일은 블록 몇 개이고, 디스크는 복제 3일 때 얼마나 쓰나요?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의](00-overview-first-job.md)의 `lab_up`이 끝난 터미널에서 이어 갑니다. 새 터미널이면 `source data-processing/hadoop/labs/env.sh`부터 실행합니다.

### LAB 1-1. 클러스터 설정 읽기

```bash
hx bash -c 'for k in fs.defaultFS dfs.blocksize dfs.replication dfs.namenode.heartbeat.recheck-interval; do
  printf "%-42s %s\n" "$k" "$(hdfs getconf -confKey $k 2>/dev/null)"; done'
```

예상 출력:

<!-- lab: expect -->
```text
fs.defaultFS                               hdfs://namenode:8020
dfs.blocksize                              134217728
dfs.replication                            2
dfs.namenode.heartbeat.recheck-interval    15000
```

- 블록 크기 기본값은 128MB(134217728)입니다. 이 LAB은 작은 파일로 여러 블록을 보려고 명령마다 `-D dfs.blocksize=1048576`(1MB, 허용 최솟값)을 붙입니다.
- 복제 수는 기본 3이지만 워커가 3대뿐이라 2로 낮췄습니다. 그래야 노드 하나를 잃었을 때 다른 노드로 다시 복제하는 모습을 볼 수 있습니다.
- `heartbeat.recheck-interval`은 기본 300000(5분)인데 LAB용으로 15000(15초)으로 줄였습니다. 죽은 노드 판정 시간은 [02 강의](02-hdfs-replication-failure.md)에서 계산합니다.

### LAB 1-2. 6.9MB 파일을 1MB 블록으로 올리기

```bash
hx bash -c 'seq 1 1000000 > /tmp/nums.txt
hdfs dfs -rm -r -f -skipTrash /user/hadoop/l01 >/dev/null
hdfs dfs -mkdir -p /user/hadoop/l01
hdfs dfs -D dfs.blocksize=1048576 -put -f /tmp/nums.txt /user/hadoop/l01/nums.txt
hdfs dfs -stat "크기=%b 블록크기=%o 복제=%r" /user/hadoop/l01/nums.txt
python3 /opt/efl/tools/hview.py blocks /user/hadoop/l01/nums.txt'
```

예상 출력:

<!-- lab: expect -->
```text
크기=6888896 블록크기=1048576 복제=2
블록 0   1048576 B  복제 2  worker1(/rack1) worker3(/rack2)
블록 1   1048576 B  복제 2  worker1(/rack1) worker3(/rack2)
블록 2   1048576 B  복제 2  worker1(/rack1) worker3(/rack2)
블록 3   1048576 B  복제 2  worker2(/rack1) worker3(/rack2)
블록 4   1048576 B  복제 2  worker2(/rack1) worker3(/rack2)
블록 5   1048576 B  복제 2  worker2(/rack1) worker3(/rack2)
블록 6    597440 B  복제 2  worker2(/rack1) worker3(/rack2)
블록 7개, 노드별 복제본: worker1=3 worker2=4 worker3=7
```

- 6,888,896 ÷ 1,048,576 = 6.57이라 꽉 찬 블록 6개 + 597,440바이트 블록 1개입니다. 마지막 블록도 1MB를 차지하지 않고 실제 크기만큼만 디스크를 씁니다.
- 모든 블록이 worker3에 있습니다. 복제 2개를 서로 다른 랙에 두는 기본 배치 정책 때문에, `/rack2`에 혼자 있는 worker3가 블록마다 하나씩 받습니다. 다른 하나는 worker1·worker2 중 임의로 정해지므로 두 노드의 개수는 실행마다 다릅니다([02 강의](02-hdfs-replication-failure.md)).
- [hview.py](../labs/tools/hview.py)는 `hdfs fsck -files -blocks -replicaDetails -racks` 출력을 노드 이름으로 바꿔 보여 주는 이 코스 도구입니다. 원본 출력은 `hx hdfs fsck /user/hadoop/l01/nums.txt -files -blocks -locations -racks`로 봅니다.

### LAB 1-3. DataNode 디스크에서 블록 파일 찾기

worker3는 블록 7개를 모두 가지고 있으니 거기서 실제 파일을 봅니다.

```bash
ID=$(hx bash -c "hdfs fsck /user/hadoop/l01/nums.txt -files -blocks 2>/dev/null | grep -o 'blk_[0-9]*' | head -1")
hon worker3 bash -c "cd /tmp/hadoop-hadoop/dfs/data/current
f=\$(find . -name $ID); m=\$(ls \${f}_*.meta)
echo \"블록 파일: \$(stat -c %s \$f) B, 체크섬 파일: \$(stat -c %s \$m) B\"
echo \"계산: 헤더 7 + (1048576 / 512) x 4 = \$(( 7 + 1048576 / 512 * 4 ))\"
echo \"내용 앞부분: \$(head -c 21 \$f | tr '\n' ' ')\"
grep -E 'storageType|clusterID' VERSION | sort"
hon namenode grep clusterID /tmp/hadoop-hadoop/dfs/name/current/VERSION
```

예상 출력:

<!-- lab: expect -->
```text
블록 파일: 1048576 B, 체크섬 파일: 8199 B
계산: 헤더 7 + (1048576 / 512) x 4 = 8199
내용 앞부분: 1 2 3 4 5 6 7 8 9 10
clusterID=CID-a7bf3048-0728-4e59-a091-4d8fb67cd210
storageType=DATA_NODE
clusterID=CID-a7bf3048-0728-4e59-a091-4d8fb67cd210
```

- 블록 파일은 사용자 데이터 그대로입니다(`seq` 출력 1, 2, 3, …). HDFS는 내용을 압축·암호화하지 않습니다. 압축은 파일 형식(Parquet, ORC, gzip)의 일입니다.
- `.meta`는 `dfs.bytes-per-checksum`(512바이트)마다 CRC32C 4바이트입니다. 1MB 블록 = 2,048조각 × 4 + 헤더 7 = 8,199바이트. 블록 크기의 약 0.8%가 체크섬입니다.
- DataNode의 `clusterID`가 NameNode와 같아야 등록됩니다. NameNode를 다시 포맷하면 ID가 바뀌어 기존 DataNode가 거부됩니다([07 강의](07-operations-incidents.md) 문제 해결).

### LAB 1-4. 이름 바꾸기는 블록을 옮기지 않는다

```bash
hx bash -c 'ids() { hdfs fsck "$1" -files -blocks 2>/dev/null | grep -o "blk_[0-9]*" | tr "\n" " "; }
before=$(ids /user/hadoop/l01/nums.txt)
hdfs dfs -mkdir -p /user/hadoop/l01/archive
hdfs dfs -mv /user/hadoop/l01/nums.txt /user/hadoop/l01/archive/nums.txt
after=$(ids /user/hadoop/l01/archive/nums.txt)
[ "$before" = "$after" ] && echo "mv 전후 블록 ID 같음 (7개)"
hdfs dfs -du -s /user/hadoop/l01
hdfs dfs -count /user/hadoop/l01'
```

예상 출력:

<!-- lab: expect -->
```text
mv 전후 블록 ID 같음 (7개)
6888896  13777792  /user/hadoop/l01
           2            1            6888896 /user/hadoop/l01
```

- `mv`는 NameNode 메모리의 이름 공간만 바꾸고 edits 로그에 한 줄을 남깁니다. 6.9MB든 6.9TB든 걸리는 시간이 같습니다. 반대로 `cp`는 블록 전체를 새로 씁니다.
- `-du`의 두 숫자는 논리 크기(6,888,896)와 복제를 포함한 실제 디스크 사용량(× 2 = 13,777,792)입니다. 용량 계획과 할당량([07 강의](07-operations-incidents.md))은 두 번째 숫자로 계산합니다.
- `-count`는 `디렉터리 수 · 파일 수 · 바이트`입니다. `l01`과 `archive` 두 디렉터리가 셉니다.

### LAB 1-5. 같은 내용, 다른 블록 크기, 다른 체크섬

```bash
hx bash -c 'hdfs dfs -put -f /tmp/nums.txt /user/hadoop/l01/nums-128m.txt
hdfs dfs -checksum /user/hadoop/l01/archive/nums.txt /user/hadoop/l01/nums-128m.txt
hdfs dfs -D dfs.checksum.combine.mode=COMPOSITE_CRC -checksum /user/hadoop/l01/archive/nums.txt /user/hadoop/l01/nums-128m.txt'
```

예상 출력:

<!-- lab: expect -->
```text
/user/hadoop/l01/archive/nums.txt	MD5-of-2048MD5-of-512CRC32C	000002000000000000000800c6bb94b41b890680850798e2ed88e9fc
/user/hadoop/l01/nums-128m.txt	MD5-of-0MD5-of-512CRC32C	000002000000000000000000f9830043c49ee2d98ca4aa394e54a337
/user/hadoop/l01/archive/nums.txt	COMPOSITE-CRC32C	8dcb0344
/user/hadoop/l01/nums-128m.txt	COMPOSITE-CRC32C	8dcb0344
```

- 기본 방식 `MD5-of-NMD5-of-512CRC32C`는 "블록마다 CRC 목록의 MD5 → 그것들의 MD5"라서 블록 경계가 다르면 값이 달라집니다. 같은 내용을 다른 블록 크기로 복사한 뒤 체크섬으로 비교하면 "다르다"고 나오는 이유입니다(`distcp`가 블록 크기를 보존하는 이유이기도 합니다).
- `COMPOSITE_CRC`는 CRC를 수학적으로 합쳐 파일 전체 CRC를 만들므로 블록 크기와 무관합니다. 서로 다른 블록 크기·다른 저장소 사이 복사를 검증할 때 씁니다.

### LAB 1-6. NameNode가 세는 객체 수

```bash
hjmx namenode 'Hadoop:service=NameNode,name=FSNamesystem' '.beans[0] | {FilesTotal, BlocksTotal, CapacityUsed, NumLiveDataNodes}'
```

출력 예시(앞 강의에서 만든 파일 수에 따라 달라짐):

```text
{
  "FilesTotal": 14,
  "BlocksTotal": 12,
  "CapacityUsed": 56029184,
  "NumLiveDataNodes": 3
}
```

- `FilesTotal`은 파일과 디렉터리를 합친 수, `BlocksTotal`은 블록 수(복제본이 아니라 블록 기준)입니다. NameNode 힙은 이 객체 수에 비례합니다. 작은 파일이 많으면 왜 문제인지는 [03 강의](03-namenode-metadata.md) LAB 3-5에서 잽니다.
- `hjmx`는 노드의 `/jmx` 웹 주소를 읽어 `jq`로 거르는 [env.sh](../labs/env.sh) 함수입니다. 같은 값이 NameNode 웹 화면(`http://127.0.0.1:9870`) 첫 화면에도 있습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 블록 크기 최솟값 1MB | `dfs.namenode.fs-limits.min-block-size` 기본 1048576. 너무 작은 블록은 NameNode 객체만 늘림 | 운영은 128MB~256MB. 이 LAB의 1MB는 블록 여러 개를 보려는 것 |
| 이름 공간 전체가 NameNode 메모리에 있음 | 빠른 조회를 위해 디스크에 두지 않음. 객체(파일·디렉터리·블록) 하나당 약 150바이트 | 파일 수 1억 개면 힙 수십 GB. 작은 파일을 합치거나 HAR·SequenceFile·Parquet로 묶음([03](03-namenode-metadata.md)) |
| 파일은 한 번 쓰면 덧붙이기만 가능 | 쓰기 모델이 write-once(append는 지원, 중간 수정은 불가) | 수정은 새 파일을 쓰고 이름 바꾸기. 테이블 수준 갱신은 Hive ACID·Iceberg·Delta 같은 상위 형식 |
| 블록 위치는 NameNode 디스크에 없음 | DataNode 블록 보고로 메모리에서 재구성 | NameNode 재시작 후 블록 보고가 모일 때까지 안전 모드([03](03-namenode-metadata.md)) |
| 기본 체크섬은 블록 크기에 따라 다름 | 블록별 MD5를 다시 MD5 | 다른 블록 크기·다른 저장소와 비교할 때 `COMPOSITE_CRC` |
| 블록 파일을 손으로 고치면 안 됨 | DataNode는 체크섬과 세대 스탬프로 정합성을 지킴 | LAB 1-3은 읽기만. 일부러 깨는 실험은 [02 강의](02-hdfs-replication-failure.md) LAB 2-6 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `Specified block size is less than configured minimum value` | 1MB보다 작은 블록 크기 지정 | `hx hdfs getconf -confKey dfs.namenode.fs-limits.min-block-size` |
| 파일 크기보다 디스크 사용량이 2~3배 | 복제본 수만큼 사용 | `hx hdfs dfs -du -s 경로`(두 번째 숫자), `hx hdfs dfs -stat %r 경로` |
| 복사한 파일의 체크섬이 원본과 다름 | 블록 크기가 다른 상태에서 기본 체크섬 비교 | `hx hdfs dfs -stat %o 원본 사본`, `COMPOSITE_CRC`로 다시 비교 |
| `fsck` 결과에 노드 이름 대신 IP만 보임 | NameNode가 DataNode를 IP로 등록 | `hx python3 /opt/efl/tools/hview.py blocks 경로` |
| DataNode가 `Incompatible clusterIDs`로 종료 | NameNode를 다시 포맷 | `hon worker1 grep clusterID /tmp/hadoop-hadoop/dfs/data/current/VERSION`과 NameNode VERSION 비교 |

## 확인 문제

1. 128MB 블록 크기에서 300MB 파일은 블록 몇 개이고, 디스크는 복제 3일 때 얼마나 쓰나요?
2. NameNode가 꺼진 동안 DataNode 디스크의 블록 파일은 그대로인데 왜 파일을 읽을 수 없나요?
3. LAB 1-3의 `.meta` 파일이 8,199바이트인 이유를 계산으로 설명하세요.
4. LAB 1-4에서 `mv`가 즉시 끝나는 이유는?
5. 블록 크기 64MB로 복사한 파일과 128MB 원본의 내용이 같은지 확인하려면 어떤 체크섬을 쓰나요?

<details><summary>답 보기</summary>

1. 128 + 128 + 44MB로 블록 3개입니다. 디스크는 300MB × 3 = 900MB를 씁니다(마지막 블록도 44MB만 차지).
2. 파일 이름 → 블록 ID, 블록 ID → DataNode 위치를 아는 곳이 NameNode뿐이기 때문입니다. DataNode는 블록 파일만 있고 어떤 파일의 몇 번째 조각인지 모릅니다.
3. 512바이트마다 CRC32C 4바이트이므로 1,048,576 ÷ 512 × 4 = 8,192바이트, 여기에 헤더 7바이트를 더해 8,199바이트입니다.
4. NameNode 메모리의 이름 공간에서 경로만 바꾸고 edits에 한 줄 기록하기 때문입니다. 블록 ID와 DataNode의 블록 파일은 그대로입니다.
5. `-D dfs.checksum.combine.mode=COMPOSITE_CRC`로 `hdfs dfs -checksum`을 실행합니다. 기본 MD5 방식은 블록 경계가 달라 값이 다릅니다.

</details>

---

[← 이전: 00 개요](00-overview-first-job.md) · [학습 순서](../learning-path.md) · [다음: 02 복제·장애 →](02-hdfs-replication-failure.md)
