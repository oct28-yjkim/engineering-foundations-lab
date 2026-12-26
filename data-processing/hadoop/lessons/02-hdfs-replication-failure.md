# 02. 서버를 껐는데 HDFS는 왜 계속 읽힐까?

[← 이전: 01 HDFS 구조](01-hdfs-architecture.md) · [학습 순서](../learning-path.md) · [다음: 03 NameNode 메타데이터 →](03-namenode-metadata.md)

파일을 저장한 서버 한 대를 멈췄습니다. 파일은 여전히 잘 읽히고, 상태 화면에도 잠시 동안 서버 세 대가 모두 살아 있다고 나옵니다. 어떻게 된 걸까요?

두 현상은 이유가 다릅니다. 읽는 쪽은 다른 서버에 남은 **복제본**을 쓸 수 있습니다. 한편 서버 상태를 관리하는 NameNode는 잠깐 통신이 늦은 경우까지 고장으로 처리하지 않도록 주기적인 생존 신호를 기다립니다. 이번 실습에서는 그 대기 시간을 약 60초로 설정했습니다. 초시계를 켜고 서버를 멈춘 순간부터 새 복제본이 생기기까지 어떤 변화가 있는지 따라가 봅니다.

[용어 사전](../glossary.md) · [공식 문서: 복제와 랙 인식](https://hadoop.apache.org/docs/r3.5.0/hadoop-project-dist/hadoop-hdfs/HdfsDesign.html#Data_Replication) · [랙 인식](https://hadoop.apache.org/docs/r3.5.0/hadoop-project-dist/hadoop-common/RackAwareness.html)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- 복제본 배치 규칙으로 어느 노드가 블록을 받을지 예측하고 `fsck`로 확인합니다.
- 같은 랙의 복제본이 먼저 읽힌다는 것을 DataNode 지표로 확인합니다.
- 노드 하나를 멈추고 죽은 노드 판정 시간 계산식과 실측을 맞춥니다.
- 손상된 복제본이 읽기 중에 발견·보고·교체되는 과정을 설명합니다.

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 복제 계수(replication factor) | 같은 상자를 몇 군데 둘지 | 파일마다 정하는 복제본 수. 기본 `dfs.replication`, 바꾸려면 `hdfs dfs -setrep` |
| 쓰기 파이프라인(write pipeline) | 양동이 릴레이 | 클라이언트가 보낸 데이터 조각(64KB)을 각 DataNode가 다음 서버에 전달합니다. 저장 확인 응답은 반대 방향으로 돌아옵니다. |
| 배치 정책(placement policy) | 상자를 둘 창고 고르는 규칙 | 기본 정책: 첫 복제본은 쓰는 노드(아니면 임의), 둘째는 다른 랙, 셋째는 둘째와 같은 랙의 다른 노드 |
| 랙 인식(rack awareness) | 건물 정보까지 아는 배정 | 노드가 어느 랙에 있는지 스크립트로 알려 줘서 배치·읽기 순서에 쓰는 기능 |
| 네트워크 거리 | 같은 방 < 같은 건물 < 다른 건물 | 같은 노드 0, 같은 랙 2, 다른 랙 4. 읽을 때 가까운 복제본부터 |
| 죽은 노드(dead node) | 연락 끊긴 창고 | 하트비트가 `2 × recheck-interval + 10 × heartbeat.interval` 동안 없으면 판정. 기본 10분 30초 |
| 복제 부족 블록(under-replicated) | 사본이 모자란 상자 | 살아 있는 복제본이 복제 계수보다 적은 블록. NameNode가 다시 복제할 목록 |
| 복제 과잉 블록(over/excess) | 사본이 남는 상자 | 복제본이 복제 계수보다 많은 블록. 죽었던 노드가 돌아오면 생김. 남는 것을 지움 |
| 손상 복제본(corrupt replica) | 내용이 상한 사본 | 체크섬이 맞지 않는 복제본. 다른 정상 복제본으로 새 복제본을 만든 뒤 지움 |
| 유실 블록(missing block) | 모든 사본이 사라진 상자 | 정상 복제본이 하나도 없는 블록. 파일을 읽으면 오류. 자동 복구 불가 |

## 2. 구조

**그림 2-1. 물리 구조: LAB의 랙 배치와 복제본 2개의 자리**

```mermaid
flowchart TB
    CL["client (게이트웨이)<br/>DataNode 아님 → 첫 복제본은 임의 노드"]
    subgraph R1["/rack1 (스위치 1)"]
        W1["worker1<br/>DataNode"]
        W2["worker2<br/>DataNode"]
    end
    subgraph R2["/rack2 (스위치 2)"]
        W3["worker3<br/>DataNode · 이 랙에 혼자"]
    end
    NN["NameNode<br/>배치 결정 · 복제 명령"]
    CL -->|"패킷"| W1
    W1 -->|"파이프라인 전달 (다른 랙)"| W3
    W3 -.->|"ack"| W1
    W1 -.->|"ack"| CL
    NN -.->|"하트비트 응답에 복제·삭제 명령"| W2
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class W1,W2,W3 proc
    class NN ctrl
    class CL ext
```

| 구성 요소 | 하는 일 |
| --- | --- |
| [rack.sh](../labs/conf/rack.sh) | NameNode·ResourceManager가 IP를 주면 랙 경로를 돌려줌(`net.topology.script.file.name`). worker1·2 = `/rack1`, worker3 = `/rack2` |
| NameNode 배치 정책 | `BlockPlacementPolicyDefault`. 블록마다 복제본 자리를 고르고, 부족·과잉을 하트비트 응답으로 고침 |
| DataNode | 파이프라인으로 패킷을 받아 디스크에 쓰고 다음 노드로 넘김. 받은 명령에 따라 다른 노드로 블록 복사·삭제 |
| 클라이언트 | 패킷 전송, ack 확인, 읽을 때 체크섬 검증과 손상 보고 |

이 LAB은 랙 하나에 노드가 하나(worker3)라서, 복제 2개를 "서로 다른 랙"에 두는 규칙 때문에 **worker3가 모든 블록을 받습니다**. 운영에서 랙마다 노드 수가 크게 다르면 작은 랙의 디스크가 먼저 차는 이유입니다. 이 배치가 장애 복구까지 막는 경우는 [07 강의](07-operations-incidents.md) LAB 7-6에서 봅니다.

**그림 2-2. 논리 구조: 복제본 상태가 바뀌는 길**

```mermaid
flowchart LR
    OK["정상<br/>살아 있는 복제본 = 복제 계수"]
    UNDER["복제 부족<br/>노드 사망 · 손상 · setrep 증가"]
    OVER["복제 과잉<br/>노드 복귀 · setrep 감소"]
    MISSING["유실<br/>정상 복제본 0"]
    OK -->|"노드 사망 판정"| UNDER
    UNDER -->|"남은 복제본에서 복사"| OK
    OK -->|"죽었던 노드 복귀"| OVER
    OVER -->|"남는 복제본 삭제"| OK
    UNDER -->|"마지막 복제본도 잃음"| MISSING
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class OK store
    class UNDER,OVER,MISSING ctrl
```

## 3. 동작 흐름

### 3-1. 쓰기 파이프라인

**그림 2-3a. 동작 흐름: 복제본 두 개를 쓸 경로 연결**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant NN as NameNode
    participant D1 as DataNode 1
    participant D2 as DataNode 2 (다른 랙)
    C->>NN: create(경로) → 이름 공간에 파일 추가 (쓰는 중)
    C->>NN: addBlock → 새 블록 ID + DataNode 2대 (배치 정책)
    C->>D1: 파이프라인 연결 (D2 주소 포함)
    D1->>D2: 파이프라인 연결
```

두 DataNode가 연결되면 같은 경로로 패킷을 보내고 반대 방향으로 확인을 받습니다.

**그림 2-3b. 동작 흐름: 패킷 전송과 저장 확인**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant NN as NameNode
    participant D1 as DataNode 1
    participant D2 as DataNode 2 (다른 랙)
    loop 패킷(64KB)마다
        C->>D1: 패킷 + 체크섬
        D1->>D2: 같은 패킷 전달 (디스크 쓰기와 동시에)
        D2-->>D1: ack
        D1-->>C: ack
    end
    C->>NN: complete → 블록 확정, 파일 닫힘
    D1-->>NN: 블록 받음 보고 (incremental block report)
    D2-->>NN: 블록 받음 보고
```

1. 클라이언트는 블록마다 NameNode에 자리를 받고, 데이터는 DataNode끼리 릴레이로 넘깁니다. 클라이언트 네트워크는 복제 수와 관계없이 한 번만 보냅니다.
2. `hdfs dfs -put`은 먼저 `파일명._COPYING_`으로 쓰고 끝나면 이름을 바꿉니다. 쓰다 실패해도 완성된 것처럼 보이는 파일이 남지 않습니다([03 강의](03-namenode-metadata.md) LAB 3-2에서 edits로 확인).
3. 파이프라인 중간 노드가 죽으면 클라이언트는 남은 노드로 파이프라인을 다시 짜고(세대 스탬프 증가) 계속 씁니다. 모자란 복제본은 나중에 NameNode가 채웁니다.

### 3-2. 노드 손실과 재복제

**그림 2-4. 동작 흐름: DataNode가 멈췄을 때**

```mermaid
sequenceDiagram
    autonumber
    participant W1 as worker1 (멈춤)
    participant NN as NameNode
    participant W3 as worker3 (남은 복제본)
    participant W2 as worker2 (새 자리)
    W1--xNN: 하트비트 끊김 (3초 간격)
    Note over NN: 2 x 15초 + 10 x 3초 = 60초 기다림
    NN->>NN: worker1 = dead, 그 노드의 블록 = 복제 부족
    NN->>W3: 하트비트 응답: 블록을 worker2로 복사하라
    W3->>W2: 블록 전송
    W2-->>NN: 블록 받음 보고
    Note over NN: 복제 부족 0
    W1->>NN: (재시작) 등록 + 블록 보고
    NN->>W2: 남는 복제본 삭제 (복제 과잉 해소)
```

죽은 노드 판정 시간 = `2 × dfs.namenode.heartbeat.recheck-interval + 10 × dfs.heartbeat.interval`입니다. 기본값은 2 × 300초 + 10 × 3초 = 630초(10분 30초), 이 LAB은 recheck를 15초로 줄여 2 × 15 + 10 × 3 = 60초입니다. 판정을 일부러 늦게 하는 이유는, 노드 재부팅처럼 잠깐 사라진 경우까지 블록을 대량 복사하면 네트워크가 마비되기 때문입니다.

### 3-3. 손상 복제본 교체

클라이언트가 읽다가 체크섬 불일치를 만나면 ① 그 복제본을 건너뛰고 다른 복제본에서 읽어 사용자에게는 정상 데이터를 주고 ② NameNode에 `reportBadBlocks`로 알립니다. NameNode는 정상 복제본에서 새 복제본을 만든 뒤 손상 복제본을 지우라고 명령합니다. DataNode의 블록 스캐너도 읽히지 않는 블록을 미리 검사해 같은 보고를 합니다. 블록마다 `dfs.datanode.scan.period.hours`(기본 504시간 = 3주)에 한 번, 디스크당 초당 1MB(`dfs.block.scanner.volume.bytes.per.second`) 속도로 훑습니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 명령 |
| --- | --- |
| 복제 계수 바꾸기(완료까지 대기) | `hdfs dfs -setrep -w 3 경로` |
| 랙·노드 목록 | `hdfs dfsadmin -printTopology` |
| 노드별 상태·블록 수 | `hdfs dfsadmin -report`, `hx python3 /opt/efl/tools/hview.py nodes` |
| 복제 부족·손상·유실 요약 | `hdfs fsck /`, `hx python3 /opt/efl/tools/hview.py health` |
| 손상 블록이 있는 파일 | `hdfs fsck / -list-corruptfileblocks` |
| 특정 노드에서 블록 보고 강제 | `hdfs dfsadmin -triggerBlockReport worker3:9867` |
| DataNode 읽기 지표 | `/jmx?qry=Hadoop:service=DataNode,name=DataNodeActivity-*`의 `ReadsFromLocalClient`·`ReadsFromRemoteClient` |
| 이 코스 도구 | `hwait_dn N`(살아 있는 노드 수 대기), `hwait_repl 경로`(복구 대기), `hlog 노드 패턴`(로그) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　복제본의 배치와 노드 상태 → 살아 있는 복제본 수와 재복제 여부

1. **Skydive에 요청** “이 실습에서 ‘복제본의 배치와 노드 상태’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 2-1. 게이트웨이에서 쓰면 첫 복제본은 임의 노드’입니다.
3. **결과 확인** **살아 있는 복제본 수와 재복제 여부**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 복제 3, 랙 2개(/r1에 4대, /r2에 4대)에서 게이트웨이가 파일을 쓰면 복제본은 어떻게 배치되나요?

실행기 계획 · 출력 대조 7 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 2-1. 게이트웨이에서 쓰면 첫 복제본은 임의 노드

```bash
hx bash -c 'hdfs dfs -rm -r -f -skipTrash /user/hadoop/l02 >/dev/null
hdfs dfs -mkdir -p /user/hadoop/l02
seq 1 300000 > /tmp/l02.txt
hdfs dfs -D dfs.blocksize=1048576 -put -f /tmp/l02.txt /user/hadoop/l02/from-client.txt
python3 /opt/efl/tools/hview.py blocks /user/hadoop/l02/from-client.txt'
```

예상 출력:

<!-- lab: expect -->
```text
블록 0   1048576 B  복제 2  worker2(/rack1) worker3(/rack2)
블록 1    940319 B  복제 2  worker2(/rack1) worker3(/rack2)
블록 2개, 노드별 복제본: worker2=2 worker3=2
```

`client`는 DataNode가 아니라서 첫 복제본은 임의 노드에, 둘째는 첫째와 다른 랙에 갑니다. 랙이 둘뿐이고 `/rack2`에 worker3 하나라서 어느 쪽이 먼저 뽑혀도 결과는 "worker3 + rack1의 한 노드"입니다.

### LAB 2-2. DataNode에서 쓰면 첫 복제본은 자기 자신

```bash
hon worker1 bash -c 'seq 1 300000 > /tmp/l02.txt
hdfs dfs -D dfs.blocksize=1048576 -put -f /tmp/l02.txt /user/hadoop/l02/from-worker1.txt 2>/dev/null
python3 /opt/efl/tools/hview.py blocks /user/hadoop/l02/from-worker1.txt | tee /tmp/l02-blocks.txt
echo "worker1에 복제본이 있는 블록: $(grep -c "worker1(" /tmp/l02-blocks.txt)개 / 2개"'
```

예상 출력:

<!-- lab: expect -->
```text
블록 0   1048576 B  복제 2  worker1(/rack1) worker3(/rack2)
블록 1    940319 B  복제 2  worker1(/rack1) worker3(/rack2)
블록 2개, 노드별 복제본: worker1=2 worker3=2
worker1에 복제본이 있는 블록: 2개 / 2개
```

블록 2개 모두 worker1에 있습니다. 쓰는 프로세스가 DataNode와 같은 노드에 있으면 첫 복제본을 그 노드에 둡니다(네트워크를 타지 않는 쓰기). MapReduce·Spark 태스크가 출력 파일을 쓸 때 이 규칙 때문에 첫 복제본이 태스크를 돌린 노드에 남습니다.

### LAB 2-3. 같은 랙 복제본이 먼저 읽힌다

worker2(`/rack1`)에서 방금 파일을 읽습니다. 복제본은 worker1(같은 랙, 거리 2)과 worker3(다른 랙, 거리 4)에 있습니다. 어느 DataNode가 읽기 요청을 받았는지 지표로 셉니다. DataNode 지표는 약 10초마다 갱신되므로 값이 바뀔 때까지 기다립니다.

```bash
rr() { hjmx "$1" 'Hadoop:service=DataNode,name=DataNodeActivity-*' '.beans[0].ReadsFromRemoteClient'; }
b1=$(rr worker1); b3=$(rr worker3)
hon worker2 bash -c 'hdfs dfs -cat /user/hadoop/l02/from-worker1.txt 2>/dev/null | wc -l'
for i in $(seq 1 20); do a1=$(rr worker1); [ "$a1" != "$b1" ] && break; sleep 1; done
a3=$(rr worker3)
echo "블록 읽기 요청: worker1 +$((a1 - b1)), worker3 +$((a3 - b3))"
```

예상 출력:

<!-- lab: expect -->
```text
300000
블록 읽기 요청: worker1 +2, worker3 +0
```

블록 2개를 모두 worker1에서 읽었습니다. NameNode가 위치 목록을 worker2 기준 거리 순(같은 랙 worker1 먼저)으로 정렬해 주기 때문입니다. 다른 랙으로 가는 트래픽은 랙 사이 상위 스위치를 지나므로 보통 더 비싸고 느립니다.

### LAB 2-4. 복제 계수 올리고 내리기

```bash
hx bash -c 'hdfs dfs -setrep -w 3 /user/hadoop/l02/from-client.txt 2>/dev/null | tail -1
python3 /opt/efl/tools/hview.py blocks /user/hadoop/l02/from-client.txt
hdfs dfs -setrep 2 /user/hadoop/l02/from-client.txt 2>/dev/null
hdfs dfs -stat "복제 계수 %r" /user/hadoop/l02/from-client.txt'
hwait_repl /user/hadoop/l02/from-client.txt
```

예상 출력:

<!-- lab: expect -->
```text
Waiting for /user/hadoop/l02/from-client.txt
블록 0   1048576 B  복제 3  worker1(/rack1) worker2(/rack1) worker3(/rack2)
블록 1    940319 B  복제 3  worker1(/rack1) worker2(/rack1) worker3(/rack2)
블록 2개, 노드별 복제본: worker1=2 worker2=2 worker3=2
Replication 2 set: /user/hadoop/l02/from-client.txt
복제 계수 2
회복 완료: 상태 HEALTHY | 블록 2 | 복제 부족 0 | 복제 과잉 0 | 손상 0 | 유실 0
```

- 3으로 올리면 노드 3대 모두가 블록마다 복제본 하나씩 가집니다. `-w`는 복제가 끝날 때까지 기다립니다.
- 2로 내리면 파일의 복제 계수는 즉시 바뀌고, 남는 복제본은 NameNode가 하트비트 응답으로 지웁니다(복제 과잉 → 정상). 어느 복제본을 지울지는 랙 분산을 유지하는 쪽으로 고릅니다.

### LAB 2-5. 복제본 하나를 깨뜨리고 읽기

worker1에 있는 `from-worker1.txt`의 첫 블록 파일 중간 8바이트를 덮어씁니다. 그다음 worker1에서 파일을 읽습니다(같은 노드라 손상된 worker1 복제본을 먼저 읽음).

```bash
ID=$(hx bash -c "hdfs fsck /user/hadoop/l02/from-worker1.txt -files -blocks 2>/dev/null | grep -o 'blk_[0-9]*' | head -1")
hon worker1 bash -c "f=\$(find /tmp/hadoop-hadoop/dfs/data -name $ID)
printf XXXXXXXX | dd of=\$f bs=1 seek=100 conv=notrunc 2>/dev/null
echo \"읽은 내용: \$(hdfs dfs -cat /user/hadoop/l02/from-worker1.txt 2>/tmp/err | md5sum | cut -c1-12)\"
echo \"원본 내용: \$(md5sum < /tmp/l02.txt | cut -c1-12)\"
echo \"클라이언트 경고: \$(grep -c 'Found Checksum error' /tmp/err)줄\""
hwait_repl /user/hadoop/l02/from-worker1.txt
hx python3 /opt/efl/tools/hview.py blocks /user/hadoop/l02/from-worker1.txt
hlog namenode reportBadBlocks | grep -c "$ID"
```

예상 출력:

<!-- lab: expect -->
```text
읽은 내용: daef482d6c69
원본 내용: daef482d6c69
클라이언트 경고: 1줄
회복 완료: 상태 HEALTHY | 블록 2 | 복제 부족 0 | 복제 과잉 0 | 손상 0 | 유실 0
블록 0   1048576 B  복제 2  worker2(/rack1) worker3(/rack2)
블록 1    940319 B  복제 2  worker1(/rack1) worker3(/rack2)
블록 2개, 노드별 복제본: worker1=1 worker2=1 worker3=2
1
```

- 읽은 내용의 해시가 원본과 같습니다. 클라이언트가 체크섬 오류를 발견하고 worker3 복제본으로 넘어가 다시 읽었기 때문입니다. 사용자에게는 경고 한 줄(표준 오류)만 남습니다.
- 클라이언트의 `reportBadBlocks` 보고를 받은 NameNode는 손상 복제본을 빼고 worker2에 새 복제본을 만들었습니다(같은 `/rack1`에 남은 노드). 몇 초 안에 끝납니다.

### LAB 2-6. 노드 하나 멈추기 → 죽은 노드 판정 → 재복제

worker1 컨테이너를 통째로 멈춥니다(DataNode·NodeManager 모두). `from-worker1.txt`의 둘째 블록은 worker1·worker3에 있었으므로 복제 부족이 됩니다.

```bash
hx python3 /opt/efl/tools/hview.py blocks /user/hadoop/l02/from-worker1.txt | tail -1
docker compose -f data-processing/hadoop/labs/compose.yaml stop worker1 2>/dev/null
start=$(date +%s)
hwait_dn 2
took=$(( $(date +%s) - start ))
[ "$took" -ge 45 ] && [ "$took" -le 90 ] && echo "죽은 노드 판정까지 약 60초 (계산값 60초)"
hx python3 /opt/efl/tools/hview.py nodes
hwait_repl /user/hadoop/l02
hx python3 /opt/efl/tools/hview.py blocks /user/hadoop/l02/from-worker1.txt
```

예상 출력:

<!-- lab: expect -->
```text
블록 2개, 노드별 복제본: worker1=1 worker2=1 worker3=2
live DataNode 2
죽은 노드 판정까지 약 60초 (계산값 60초)
worker1  dead   dead                     블록 -
worker2  live   In Service               블록 23
worker3  live   In Service               블록 123
회복 완료: 상태 HEALTHY | 블록 4 | 복제 부족 0 | 복제 과잉 0 | 손상 0 | 유실 0
블록 0   1048576 B  복제 2  worker2(/rack1) worker3(/rack2)
블록 1    940319 B  복제 2  worker2(/rack1) worker3(/rack2)
블록 2개, 노드별 복제본: worker2=2 worker3=2
```

- 컨테이너를 멈춘 직후에는 NameNode가 아직 worker1을 살아 있다고 봅니다. 60초 동안 하트비트가 없어야 `dead`가 됩니다. 그 사이 worker1에 있는 블록을 읽으려는 클라이언트는 연결 실패 후 다른 복제본으로 넘어갑니다.
- 판정 뒤 몇 초 안에 worker3의 복제본이 worker2로 복사됐습니다. worker1이 가지고 있던 블록이 모두 다시 복제 2가 됩니다.

worker1을 다시 켜고, 남는 복제본이 정리되는지 봅니다.

```bash
docker compose -f data-processing/hadoop/labs/compose.yaml start worker1 2>/dev/null
hwait_dn 3
hwait_repl /user/hadoop/l02
hjmx namenode 'Hadoop:service=NameNode,name=FSNamesystem' '.beans[0] | {UnderReplicatedBlocks, CorruptBlocks, MissingBlocks}'
```

예상 출력:

<!-- lab: expect -->
```text
live DataNode 3
회복 완료: 상태 HEALTHY | 블록 4 | 복제 부족 0 | 복제 과잉 0 | 손상 0 | 유실 0
{
  "UnderReplicatedBlocks": 0,
  "CorruptBlocks": 0,
  "MissingBlocks": 0
}
```

돌아온 worker1이 블록 보고를 보내면 일부 블록은 복제본이 3개가 됩니다(복제 과잉). NameNode는 랙 분산을 해치지 않는 복제본 하나를 골라 지웁니다. 남은 지표가 모두 0이면 정상입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 기본 죽은 노드 판정 10분 30초 | 잠깐 끊긴 노드 때문에 대량 복사가 일어나지 않게 | 이 LAB만 60초. 운영은 기본값 유지가 보통. 계획 정지는 [07 강의](07-operations-incidents.md)의 디커미션·유지 보수 모드 |
| 작은 랙이 블록을 몰아서 받음 | 서로 다른 랙에 복제본을 두는 규칙 | 랙마다 노드 수를 비슷하게. 불균형이면 [07 강의](07-operations-incidents.md) LAB 7-6의 복구 멈춤까지 생김 |
| 복제 2는 노드 2대 동시 손실을 못 견딤 | 같은 블록의 두 복제본이 동시에 사라지면 유실 | 운영 기본 3. 비용이 크면 이레이저 코딩(RS-6-3 등, 저장 1.5배) |
| 재복제는 네트워크·디스크를 씀 | 큰 노드 하나를 잃으면 수 TB 복사 | `dfs.namenode.replication.work.multiplier.per.iteration`, `dfs.namenode.replication.max-streams`로 속도 조절 |
| 손상은 읽거나 스캔할 때만 발견 | DataNode가 블록을 늘 검사하지는 않음 | 블록 스캐너 주기(기본 504시간 = 3주) 안에 발견. 중요한 데이터는 주기적 `fsck` |
| 클라이언트 경고는 표준 오류로 | 이 LAB의 [log4j.properties](../labs/conf/log4j.properties)가 콘솔 로그를 stderr로 보냄 | 이미지 기본값은 stdout이라 `hdfs dfs -cat > 파일`에 경고 줄이 섞임. 운영 설정에서도 확인 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `Under replicated blocks`가 줄지 않음 | 복사할 자리가 없음(노드 부족, 랙 규칙, 디스크 꽉 참) | `hlog namenode 'Failed to place enough replicas'`, `hx hdfs dfsadmin -report` |
| `Missing blocks: N` | 모든 복제본을 잃음 | `hx hdfs fsck / -list-corruptfileblocks`, 잃은 노드를 되살리거나 원본에서 다시 적재 |
| 노드를 멈췄는데 `live`로 보임 | 죽은 노드 판정 시간 전 | `hjmx namenode 'Hadoop:service=NameNode,name=NameNodeInfo' '.beans[0].LiveNodes'`의 `lastContact` |
| 읽기가 다른 랙에서만 일어남 | 랙 스크립트가 `/default-rack`을 돌려줌 | `hx hdfs dfsadmin -printTopology`, `hx /opt/efl/rack.sh worker1` |
| `Found Checksum error` 경고 | 복제본 손상(디스크 오류, 손으로 수정) | `hlog namenode reportBadBlocks`, `hx python3 /opt/efl/tools/hview.py blocks 경로`의 `[CORRUPT]` |

## 확인 문제

1. 복제 3, 랙 2개(`/r1`에 4대, `/r2`에 4대)에서 게이트웨이가 파일을 쓰면 복제본은 어떻게 배치되나요?
2. `dfs.heartbeat.interval=3`, `recheck-interval=300000`(밀리초)일 때 죽은 노드 판정 시간은?
3. LAB 2-5에서 손상된 블록을 읽었는데 결과가 정상인 이유는?
4. 노드를 잠깐 껐다 켤 때 재복제를 피하려면 판정 시간을 늘리는 것 말고 어떤 방법이 있나요?

<details><summary>답 보기</summary>

1. 첫 복제본은 임의 노드(예: `/r1`의 A), 둘째는 다른 랙(`/r2`의 B), 셋째는 둘째와 같은 랙의 다른 노드(`/r2`의 C)입니다. 한 랙에 2개, 다른 랙에 1개가 됩니다.
2. 2 × 300초 + 10 × 3초 = 630초(10분 30초)입니다.
3. 클라이언트가 512바이트 단위로 체크섬을 검증하다가 불일치를 발견하면 그 복제본을 버리고 다른 복제본에서 같은 위치부터 다시 읽기 때문입니다. 동시에 NameNode에 손상을 보고합니다.
4. 유지 보수 모드를 씁니다. `CombinedHostFileManager`의 JSON 호스트 파일에 노드의 `adminState`를 `IN_MAINTENANCE`, 만료 시각을 적고 `-refreshNodes` 하면, 그동안은 다른 노드에 복제본이 `dfs.namenode.maintenance.replication.min`(기본 1)개 이상 있는 한 재복제하지 않습니다. 오래 빼는 노드는 디커미션합니다([07 강의](07-operations-incidents.md)).

</details>

---

[← 이전: 01 HDFS 구조](01-hdfs-architecture.md) · [학습 순서](../learning-path.md) · [다음: 03 NameNode 메타데이터 →](03-namenode-metadata.md)
