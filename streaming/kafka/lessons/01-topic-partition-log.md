# 01. Topic·Partition·로그 저장 딥다이브 — 장부는 디스크에 어떻게 쌓이나

[← 00 한눈에 보기](00-overview-first-message.md) · [학습 순서](../learning-path.md) · [다음: 02 생산자 →](02-producer.md)

[용어 사전](../glossary.md#토픽과-저장) · [공식 문서: Topic Configs](https://kafka.apache.org/43/configuration/topic-configs/)

Kafka에 보낸 메시지는 어디에 저장될까요? 메시지를 받아 저장하는 서버를 **브로커**라고 합니다. 메시지는 토픽을 나눈 단위인 **파티션**에 순서대로 쌓입니다. 브로커에서 파티션별 폴더를 열어 새 메시지가 어느 파일에 추가되는지 확인합니다.

이 강의를 마치면:

- 파티션 폴더 안의 `.log`, `.index`, `.timeindex` 파일이 각각 무엇인지 직접 열어 봅니다.
- segment가 언제 새로 만들어지고 언제 지워지는지 설정으로 조절해 봅니다.
- delete 정책과 compact 정책의 차이를 결과로 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Partition 폴더 | 장부 한 권을 담은 서랍 | 브로커가 한 파티션의 데이터를 저장하는 디렉터리. 경로는 `<log.dirs>/<토픽>-<번호>/`입니다. |
| Segment | 서랍 속 노트 한 권 | 파티션의 기록을 나눈 단위. 데이터 파일(`.log`)이 정해진 크기나 시간 기준에 이르면 새 파일을 만듭니다. |
| Active segment | 지금 쓰고 있는 노트 | 새로 들어온 메시지를 끝에 덧붙이는 현재 세그먼트 |
| Base offset | 노트 첫 줄 번호 | segment 파일 이름 (`00000000000000009472.log`) |
| Offset index | 목차 | "offset N은 파일의 몇 번째 바이트" 일부 기록 |
| Time index | 날짜 목차 | "시각 T 이후 첫 offset은 N" 기록 |
| Retention (delete) | 오래된 노트 폐기 | 시간·크기 기준을 넘은 segment를 통째로 삭제 |
| Compaction | 주소록 정리 | 같은 key의 예전 값을 지우고 마지막 값만 남김 |
| Tombstone | "이 key 삭제" 표시 | value가 null인 레코드. compaction 후 key 자체가 사라짐 |

## 2. 구조

**그림 1-1. 물리 구조: 파티션 디렉터리와 segment 파일**

```mermaid
flowchart TB
    T["토픽 orders<br/>(논리 이름)"] --> P0["파티션 0"]
    T --> P1["파티션 1"]
    T --> P2["파티션 2"]
    P2 --> DIR["broker 디스크<br/>/var/lib/kafka/data/logs/orders-2/"]
    DIR --> S1["00000000000000000000.log<br/>(닫힌 segment)"]
    DIR --> S2["00000000000000009472.log<br/>(닫힌 segment)"]
    DIR --> S3["00000000000000018944.log<br/>(active segment, 여기에만 추가)"]
    S3 --> IDX[".index: offset → 파일 위치"]
    S3 --> TIDX[".timeindex: 시각 → offset"]
```

**그림 1-2. 논리 구조: 파티션 로그와 offset 경계**

```mermaid
flowchart LR
    subgraph LOG["파티션 orders-2 로그"]
        O0["offset 0"] --> O1["1"] --> O2["…"] --> OL["LEO<br/>다음에 쓸 자리"]
    end
    LSO["log start offset<br/>보존 기간이 지나면 앞에서 삭제"] -.-> O0
    HW["high watermark<br/>소비자가 읽을 수 있는 끝"] -.-> O2
    P["생산자"] -- "끝에 추가만" --> OL
    C["소비자"] -- "자기 offset부터 읽기" --> O1
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class P,C proc
    class O0,O1,O2,OL store
    class LSO,HW ctrl
```

| 파일 | 내용 | 왜 필요한가 |
| --- | --- | --- |
| `*.log` | 레코드 배치를 그대로 이어 붙인 파일 | 실제 데이터. 순차 쓰기·순차 읽기 |
| `*.index` | 일정 간격(기본 4KB마다)으로 offset → 바이트 위치 | "offset 12345부터 읽기"를 빠르게 찾기 |
| `*.timeindex` | 시각 → offset | "어제 10시부터 다시 읽기" 같은 시간 기준 탐색 |
| `leader-epoch-checkpoint` | 리더가 바뀐 시점의 offset 기록 | 리더 교체 후 복제본끼리 어디까지 같은지 맞추기 |
| `partition.metadata` | 토픽 ID | 같은 이름으로 지웠다 다시 만든 토픽과 구별 |

## 3. 동작 흐름

### 3-1. 쓰기와 segment 교체

**그림 1-3. 동작 흐름: 쓰기와 segment 교체**

```mermaid
sequenceDiagram
    autonumber
    participant P as 생산자
    participant L as 리더 broker
    participant A as active segment
    P->>L: 배치 (레코드 N개)
    L->>A: 파일 끝에 덧붙이기, offset 부여
    L->>L: 4KB마다 .index에 한 줄 추가
    alt segment.bytes(기본 1GB) 또는 segment.ms(기본 7일) 초과
        L->>L: 현재 segment 닫기
        L->>A: 새 segment 생성 (파일 이름 = 다음 offset)
    end
```

### 3-2. 지우기: delete 정책과 compact 정책

| 항목 | `cleanup.policy=delete` (기본) | `cleanup.policy=compact` |
| --- | --- | --- |
| 무엇을 지우나 | 보존 기준을 넘은 **segment 전체** | 같은 key의 **예전 레코드** |
| 기준 | `retention.ms`(기본 7일), `retention.bytes`(기본 무제한) | 정리 대상 비율 `min.cleanable.dirty.ratio`(기본 0.5) |
| 남는 것 | 최근 기간의 모든 레코드 | key마다 마지막 값 1개 (+ active segment 전체) |
| 쓰임새 | 이벤트 로그, 주문·클릭 이력 | 최신 상태 저장 (사용자 프로필, 설정, `__consumer_offsets`) |
| 주의 | active segment는 지워지지 않음 | active segment는 정리되지 않음 |

삭제·정리는 **닫힌 segment 단위로만** 일어납니다. 그래서 `retention.ms`를 1분으로 줄여도 active segment가 닫히기 전까지는 데이터가 남아 있습니다.

## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 토픽 생성 (설정 포함) | `kafka-topics.sh --create --topic T --partitions 3 --replication-factor 3 --config retention.ms=86400000` |
| 토픽 설정 보기·바꾸기 | `kafka-configs.sh --entity-type topics --entity-name T --describe` / `--alter --add-config k=v` |
| 파티션 늘리기 | `kafka-topics.sh --alter --topic T --partitions 6` |
| 파티션별 시작·끝 offset | `kafka-get-offsets.sh --topic T --time earliest` / `--time latest` |
| 디스크 사용량 | `kafka-log-dirs.sh --describe --topic-list T` |
| segment 파일 열어 보기 | `kafka-dump-log.sh --files <경로>.log --print-data-log` |
| 앞부분 강제 삭제 | `kafka-delete-records.sh --offset-json-file F` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　파티션 안의 기록 순서 → 레코드 위치와 세그먼트 경계

1. **Skydive에 요청** “이 실습에서 ‘파티션 안의 기록 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 1-1. 파티션 폴더 열어 보기’입니다.
3. **결과 확인** **레코드 위치와 세그먼트 경계**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** retention.ms=60000(1분)인 토픽에 segment.ms는 기본값(7일)입니다. 레코드를 하나 쓰고 10분 뒤에 읽으면 보일까요?

실행기 계획 · 출력 대조 7 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의의 LAB 0-1](00-overview-first-message.md#lab-0-1-3대짜리-클러스터-띄우기)처럼 `source streaming/kafka/labs/env.sh`와 `lab_up`을 실행한 터미널에서 시작합니다. 로그 파일은 컨테이너 안에 있으므로 파일을 보는 명령에는 `kx 1`(kafka-1 안에서 실행)을 붙입니다.

### LAB 1-1. 파티션 폴더 열어 보기

00 강의에서 만든 `orders` 토픽의 2번 파티션을 봅니다.

```bash
kx 1 ls /var/lib/kafka/data/logs | grep orders
kx 1 ls -l --time-style=+ /var/lib/kafka/data/logs/orders-2/    # --time-style=+ : 날짜 칸 생략
```

예상 출력:

<!-- lab: expect -->
```text
orders-0
orders-1
orders-2
-rw-r--r-- 1 appuser appuser 10485760  00000000000000000000.index
-rw-r--r-- 1 appuser appuser      145  00000000000000000000.log
-rw-r--r-- 1 appuser appuser 10485756  00000000000000000000.timeindex
-rw-r--r-- 1 appuser appuser        8  leader-epoch-checkpoint
-rw-r--r-- 1 appuser appuser       43  partition.metadata
```

- `kafka-1`에 `orders-0`, `orders-1`, `orders-2`가 모두 있습니다. replication factor 3이라 모든 broker가 모든 파티션의 복제본을 갖습니다.
- `.index` 파일이 10MB로 보이는 것은 미리 공간을 잡아 둔 것입니다. segment가 닫히면 실제 크기로 줄어듭니다.

segment 파일 안을 열어 봅니다.

```bash
kafka-dump-log.sh --files /var/lib/kafka/data/logs/orders-2/00000000000000000000.log --print-data-log
```

예상 출력:

<!-- lab: expect -->
```text
Dumping /var/lib/kafka/data/logs/orders-2/00000000000000000000.log
Log starting offset: 0
baseOffset: 0 lastOffset: 3 count: 4 baseSequence: 0 lastSequence: 3 producerId: 0 producerEpoch: 0 partitionLeaderEpoch: 0 isTransactional: false isControl: false
| offset: 0 CreateTime: 1796545101370 keySize: 6 valueSize: 8 sequence: 0 headerKeys: [] key: user-1 payload: 주문 A
| offset: 1 CreateTime: 1796545101395 keySize: 6 valueSize: 8 sequence: 1 headerKeys: [] key: user-2 payload: 주문 B
| offset: 2 CreateTime: 1796545101395 keySize: 6 valueSize: 8 sequence: 2 headerKeys: [] key: user-1 payload: 주문 C
| offset: 3 CreateTime: 1796545101395 keySize: 6 valueSize: 8 sequence: 3 headerKeys: [] key: user-3 payload: 주문 D
```

4개 레코드가 **배치 하나**(`count: 4`)로 저장됐습니다. Kafka는 레코드를 하나씩이 아니라 배치 단위로 저장하고 복제합니다. `producerId`와 `sequence`는 [02 생산자](02-producer.md)의 중복 방지에 쓰입니다.

### LAB 1-2. segment가 넘어가는 순간 보기

segment 크기를 1MB로 작게 만든 토픽에 3MB쯤 써 봅니다.

```bash
kafka-topics.sh --bootstrap-server $B --create --topic seg-lab --partitions 1 \
  --replication-factor 3 --config segment.bytes=1048576
kafka-producer-perf-test.sh --topic seg-lab --num-records 30000 --record-size 100 \
  --throughput -1 --bootstrap-server $B
kx 1 ls -l --time-style=+ /var/lib/kafka/data/logs/seg-lab-0/ | grep -E '\.log$'
```

예상 출력:

<!-- lab: expect -->
```text
Created topic seg-lab.
30000 records sent,
-rw-r--r-- 1 appuser appuser 1041728  00000000000000000000.log
-rw-r--r-- 1 appuser appuser 1041728  00000000000000009472.log
-rw-r--r-- 1 appuser appuser 1041728  00000000000000018944.log
-rw-r--r-- 1 appuser appuser  174207  00000000000000028416.log
```

파일 이름이 각 segment의 첫 offset입니다. 0~9471번이 첫 파일, 9472번부터 두 번째 파일입니다. 마지막 파일이 active segment입니다.

```bash
kafka-log-dirs.sh --bootstrap-server $B --describe --topic-list seg-lab | tail -1 \
  | jq -r '.brokers[] | "broker \(.broker) size=\(.logDirs[0].partitions[0].size)"'
```

예상 출력:

<!-- lab: expect -->
```text
broker 1 size=3299391
broker 2 size=3299391
broker 3 size=3299391
```

broker별로 `seg-lab-0`의 크기(`size`)가 약 3.2MB로 같게 나오면 세 복제본이 모두 같은 양을 갖고 있는 것입니다.

### LAB 1-3. 앞부분 지우기와 log start offset

retention을 기다리지 않고 "offset 10000 앞을 지워라"를 직접 요청합니다.

```bash
kafka-get-offsets.sh --bootstrap-server $B --topic seg-lab --time earliest   # seg-lab:0:0
echo '{"partitions":[{"topic":"seg-lab","partition":0,"offset":10000}],"version":1}' \
  | kx 1 sh -c 'cat > /tmp/del.json'    # 요청 파일은 컨테이너 안에 만듭니다
kafka-delete-records.sh --bootstrap-server $B --offset-json-file /tmp/del.json
kafka-get-offsets.sh --bootstrap-server $B --topic seg-lab --time earliest   # seg-lab:0:10000
kx 1 ls /var/lib/kafka/data/logs/seg-lab-0/ | grep -E '\.log'
```

예상 출력:

<!-- lab: expect -->
```text
seg-lab:0:0
Executing records delete operation
Records delete operation completed:
partition: seg-lab-0	low_watermark: 10000
seg-lab:0:10000
00000000000000009472.log
00000000000000018944.log
00000000000000028416.log
```

가장 오래된 offset이 0에서 10000으로 바뀝니다. 이제 offset 0~9999를 요청하는 소비자(consumer)는 데이터를 받을 수 없습니다. `0000…0000.log` 파일은 곧바로 사라지거나, 잠시 `.deleted` 이름으로 남았다가 삭제됩니다.

retention(시간 기준 삭제)도 같은 원리로 log start offset을 앞으로 옮깁니다. 차이는 **누가 언제 옮기느냐**입니다. retention은 broker가 주기적으로(기본 5분, `log.retention.check.interval.ms`) 검사해서 기준을 넘은 닫힌 segment를 지웁니다.

### LAB 1-4. compaction: key별 마지막 값만 남기기

정리가 빨리 일어나도록 설정을 극단적으로 줄인 compact 토픽을 만듭니다.

```bash
kafka-topics.sh --bootstrap-server $B --create --topic profile --partitions 1 --replication-factor 3 \
  --config cleanup.policy=compact --config segment.ms=5000 \
  --config min.cleanable.dirty.ratio=0.01 --config delete.retention.ms=1000

for r in 1 2 3; do
  printf "user-1|v$r\nuser-2|v$r\n" | kafka-console-producer.sh --bootstrap-server $B --topic profile \
    --reader-property parse.key=true --reader-property key.separator='|'
  sleep 6
done
printf 'user-1|final\n' | kafka-console-producer.sh --bootstrap-server $B --topic profile \
  --reader-property parse.key=true --reader-property key.separator='|'
```

1분쯤 기다린 뒤 처음부터 읽습니다.

```bash
sleep 60
kafka-console-consumer.sh --bootstrap-server $B --topic profile --from-beginning --timeout-ms 8000 \
  --formatter-property print.key=true --formatter-property print.offset=true
```

예상 출력:

<!-- lab: expect -->
```text
Offset:4	user-1	v3
Offset:5	user-2	v3
Offset:6	user-1	final
[2026-12-06 08:20:40,267] ERROR Error processing message, terminating consumer process:  (org.apache.kafka.tools.consumer.ConsoleConsumer)
org.apache.kafka.common.errors.TimeoutException
Processed a total of 3 messages
```

- 0~3번(v1, v2)은 사라졌습니다. 같은 key의 더 새로운 값이 있기 때문입니다.
- offset 번호는 **다시 매겨지지 않습니다**. 4, 5, 6이 그대로 남아 중간이 비어 있습니다.
- `user-1`이 `v3`와 `final` 두 번 보이는 이유는 `final`이 아직 active segment에 있어서 정리 대상이 아니기 때문입니다.

### LAB 1-5. 토픽 설정 확인과 변경

```bash
kafka-configs.sh --bootstrap-server $B --entity-type topics --entity-name orders --describe
kafka-configs.sh --bootstrap-server $B --entity-type topics --entity-name orders \
  --alter --add-config retention.ms=86400000
kafka-configs.sh --bootstrap-server $B --entity-type topics --entity-name orders --describe
```

예상 출력:

<!-- lab: expect -->
```text
Dynamic configs for topic orders are:
Completed updating config for topic orders.
Dynamic configs for topic orders are:
  retention.ms=86400000 sensitive=false synonyms={DYNAMIC_TOPIC_CONFIG:retention.ms=86400000}
```

처음에는 `Dynamic configs for topic orders are:` 아래가 비어 있습니다. 토픽에 따로 정한 값이 없고 모두 broker 기본값을 쓰기 때문입니다. 변경 후에는 `retention.ms=86400000`(1일)이 보입니다. 토픽 설정은 재시작 없이 바로 적용됩니다. 기본값까지 모두 보려면 `--describe --all`을 붙입니다.

### 정리

```bash
kafka-topics.sh --bootstrap-server $B --delete --topic seg-lab
kafka-topics.sh --bootstrap-server $B --delete --topic profile
kafka-configs.sh --bootstrap-server $B --entity-type topics --entity-name orders --alter --delete-config retention.ms
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 삭제·정리는 닫힌 segment 단위 | `retention.ms`를 줄여도 active segment의 데이터는 남음 | `segment.ms`/`segment.bytes`도 함께 고려. 정확한 시각 삭제를 기대하지 않음 |
| retention 검사는 주기적 | 설정 변경 직후 바로 지워지지 않음 (기본 5분 주기) | 디스크가 급할 때는 `kafka-delete-records.sh` |
| compaction은 "최종적으로" 정리 | 같은 key의 예전 값이 한동안 함께 보임 | 소비자는 같은 key가 여러 번 와도 마지막 값으로 덮어쓰도록 작성 |
| offset은 재사용되지 않음 | compaction·삭제 후 번호 사이가 비어 있음 | "offset 차이 = 레코드 수"로 계산하지 않음 |
| 파티션은 늘리기만 가능 | 줄이려면 새 토픽을 만들어 옮겨야 함. 늘리면 key → 파티션 매핑이 바뀜 | 예상 처리량의 여유를 두고 처음에 결정 |
| 파티션 수 = 병렬 처리 상한 | 한 group 안에서 소비자를 파티션 수보다 많이 띄워도 남는 소비자는 놂 | 소비자 최대 수를 고려해 파티션 수 결정 |
| 파티션이 많을수록 부담 | 파일 핸들·메모리·리더 선출 시간·메타데이터 증가 | broker당 파티션 수를 모니터링 |
| `segment.bytes` 최소 1MB | 더 작게 설정하면 거부됨 | 실습에서도 1MB(1048576) 이상 사용 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 디스크가 계속 참 | `kafka-log-dirs.sh`로 큰 토픽 찾기 → `retention.ms`/`retention.bytes` 확인 → active segment 크기 |
| 소비자가 `OffsetOutOfRange` | 읽으려던 offset이 log start offset보다 앞(retention으로 삭제됨). `auto.offset.reset` 동작 확인 |
| compact 토픽에 예전 값이 남아 있음 | active segment에 있는지, `min.cleanable.dirty.ratio`, broker 로그의 log cleaner 오류 |
| 토픽을 지웠는데 같은 이름으로 생성 실패 | 삭제가 끝나지 않았을 수 있음. 잠시 후 재시도, `kafka-topics.sh --list` 확인 |

## 확인 문제

1. `retention.ms=60000`(1분)인 토픽에 `segment.ms`는 기본값(7일)입니다. 레코드를 하나 쓰고 10분 뒤에 읽으면 보일까요?
2. compact 토픽에서 `user-1`을 완전히 지우고 싶습니다. 어떤 레코드를 보내야 하나요?
3. offset 100부터 200 사이에 레코드가 100개 있다고 말할 수 있나요?

<details><summary>답 보기</summary>

1. 보입니다. 그 레코드가 active segment에 있어서 segment가 닫히기 전까지 삭제 대상이 아닙니다.
2. key는 `user-1`, value는 null인 tombstone 레코드. compaction과 `delete.retention.ms`가 지나면 key 자체가 사라집니다.
3. 아니요. compaction, 트랜잭션 마커 등으로 번호 사이가 비어 있을 수 있습니다.

</details>

---

[← 00 한눈에 보기](00-overview-first-message.md) · [학습 순서](../learning-path.md) · [다음: 02 생산자 →](02-producer.md)
