---
template: reading.html
title: 00. Kafka에서 이미 읽은 주문을 다시 읽는 법
series: 이벤트 스트리밍 · Apache Kafka
lesson: Kafka 00강
description: 배송 앱이 읽은 주문을 매출 앱도 읽을 수 있을까? 같은 주문을 두 번 읽으며 브로커와 오프셋의 역할을 확인한다.
---

# Kafka에서 이미 읽은 주문을 다시 읽는 법

<a id="00-kafka-한눈에-보기와-첫-메시지"></a>오전 9시, 주문 A가 들어왔다. 배송 앱은 바로 주문을 읽고 송장을 만들었다. 점검 중이던 매출 앱은 한 시간 뒤에야 켜졌다. 배송 앱이 이미 읽은 주문을 매출 앱도 읽을 수 있을까?

**읽을 수 있다.** Kafka는 누군가 읽었다고 해서 주문을 지우지 않는다. 주문이 아직 남아 있다면 매출 앱은 그 주문이 저장된 위치부터 읽으면 된다.

## 주문이 저장되는 곳 { #1-쉬운-말로-먼저 }

주문 앱은 주문 내용을 메시지로 만들어 Kafka에 보낸다. **브로커(Broker)**는 이 메시지를 저장해 두었다가 다른 앱이 요청하면 보내 주는 서버다.

![주문 앱이 주문 A를 한 번 보낸다. 배송 앱은 오전 9시, 매출 앱은 오전 10시에 브로커에 읽기를 요청한다.](images/order-wide.svg){ .reading-wide }
![주문 앱은 한 번 보내고 배송 앱과 매출 앱은 서로 다른 시각에 브로커에 읽기를 요청한다.](images/order-narrow.svg){ .reading-narrow }

**그림 0-1. 논리 구조: 주문은 한 번만 보내고, 두 앱은 각자 필요할 때 읽는다.**

메시지를 보내는 주문 앱을 **생산자**, 메시지를 요청해 읽는 배송 앱과 매출 앱을 **소비자**라고 한다.

## 주문 A의 위치 { #2-구조-한-장으로-보기 }

주문 기록을 한데 모으려고 `orders`라는 이름의 **토픽**을 만든다. 토픽은 여러 저장 구역으로 나눌 수 있다. 각 구역을 **파티션**이라고 한다.

[첫 메시지 실습](#lab-0-3-첫-토픽과-첫-메시지)에서 주문 네 건을 보내고 처음부터 읽어 보자. 예상 출력의 첫 줄은 이렇다.

> `Partition:2`　`Offset:0`　`user-1`　**주문 A**

`Partition:2`는 2번 파티션을, `Offset:0`은 그 안의 0번 위치를 뜻한다. 파티션 안에서 메시지의 위치를 나타내는 번호가 **오프셋**이다. 매출 앱이 주문 A를 찾으려면 `orders`의 2번 파티션에서 0번부터 읽으면 된다.

### 실제로는 어디에 저장될까?

실습에서는 PC 한 대에 Kafka 서버 세 개를 띄운다. 이렇게 묶어 운영하는 서버들을 **클러스터**라고 한다.

각 파티션에서 읽기와 쓰기 요청을 맡은 브로커를 **리더**라고 한다. 어느 브로커가 리더를 맡을지 관리하는 것이 **컨트롤러**의 역할이다. 이 실습에서는 각 서버가 브로커와 컨트롤러 역할을 함께 맡는다.

**그림 0-2. 물리 구조: PC 한 대에 저장한 주문 A 세 벌**

```mermaid
flowchart TB
    subgraph HOST["실습 PC 한 대 · Docker"]
        K1["kafka-1<br/>리더"] --- V1[("주문 A")]
        K2["kafka-2<br/>팔로워"] --- V2[("주문 A")]
        K3["kafka-3<br/>팔로워"] --- V3[("주문 A")]
    end
```

그림에서 2번 파티션의 리더는 `kafka-1`이다. 나머지 두 서버는 리더에서 주문을 복제해 오는 **팔로워**다. 리더가 멈추면 복제를 마친 팔로워가 이어받을 수 있다. 하지만 **실습 PC가 꺼지면 서버 세 개가 모두 멈춘다.**

<details markdown="1">
<summary>주문 예시로 용어 다시 보기</summary>

| 용어 | 주문 예시 | 하는 일 또는 의미 |
| --- | --- | --- |
| 레코드 | 주문 A | Kafka에 저장한 메시지 한 건 |
| 생산자 | 주문 앱 | 메시지를 보낸다 |
| 브로커 | `kafka-1` | 메시지를 저장하고 읽기 요청에 응답한다 |
| 리더와 팔로워 | 2번 파티션을 맡은 서버 세 개 | 리더가 요청을 처리하고 팔로워가 기록을 복제한다 |
| 컨트롤러 | 실습 서버 세 개가 함께 맡는 역할 | 토픽, 파티션 리더와 서버 상태를 관리한다 |
| 소비자 | 배송 앱 | 메시지를 요청해 읽는다 |
| 소비자 그룹 | 배송 담당 그룹 | 같은 일을 나눠 맡고 다음에 읽을 위치를 공유한다 |
| 토픽 | `orders` | 같은 종류의 메시지를 모으는 이름 |
| 파티션 | 2번 | 토픽을 나눈 저장 단위 |
| 오프셋 | 0번 | 한 파티션에서 메시지가 저장된 위치 |

</details>

## 두 앱이 따로 읽는 과정 { #3-동작-흐름-메시지-하나의-여행 }

같은 일을 나눠 맡는 소비자들을 **소비자 그룹**이라고 한다. 배송과 매출은 서로 다른 일을 하므로 두 앱을 별도 그룹으로 둔다. 각 그룹은 파티션마다 **다음에 읽을 위치**를 저장할 수 있다. 이 작업을 **커밋**이라고 한다.

**그림 0-3. 동작 흐름: 배송 앱이 읽은 뒤 매출 앱도 0번부터 읽는다.**

```mermaid
%%{init: {"sequence":{"width":80,"height":40,"actorMargin":24,"diagramMarginX":5,"mirrorActors":false}}}%%
sequenceDiagram
    participant S as 배송 앱
    participant B as 브로커
    participant M as 매출 앱
    S->>B: 9시, 0번 요청
    B-->>S: 주문 A
    S->>B: 다음 위치 1 저장
    M->>B: 10시, 0번 요청
    B-->>M: 주문 A
```

배송 앱이 주문 A를 처리하고 다음 위치로 1을 저장해도 **주문 A의 오프셋은 여전히 0**이다. 매출 그룹의 위치도 바뀌지 않는다. 매출 앱은 0번에서 같은 주문을 읽을 수 있다.

<details markdown="1">
<summary>주문을 보낸 뒤 읽을 수 있기까지</summary>

1. 생산자는 브로커에서 파티션별 리더 정보를 받는다. 이 실습에서는 사용자 ID를 키로 삼아 파티션을 고른다.
2. 리더는 파티션의 로그 끝에 주문을 추가하고 오프셋을 부여한다. 팔로워는 리더에서 새 기록을 가져간다.
3. `acks=all`이면 리더는 동기화 상태인 복제본들(ISR)이 모두 기록한 뒤 성공을 알린다. 실습 설정에서는 ISR이 최소 2개 필요하다.
4. 소비자는 읽을 위치를 지정해 요청한다. 리더는 복제가 완료돼 읽을 수 있는 범위에서 주문을 돌려준다.

</details>

## 실습에 쓸 명령 { #4-기능-한눈에 }

실습에서는 토픽을 만들고 주문 네 건을 한 번만 보낸다. 그다음 읽기 시작 위치를 바꿔 가며 결과를 비교한다.

<details markdown="1">
<summary>기능별 명령과 관련 강의 보기</summary>

| 기능 | 대표 명령 | 자세히 |
| --- | --- | --- |
| 토픽 만들기·조회 | `kafka-topics.sh --create`, `--describe` | [01](01-topic-partition-log.md) |
| 메시지 보내기 | `kafka-console-producer.sh` | [02](02-producer.md) |
| 복제 상태 보기 | `kafka-topics.sh --describe` (Leader, Isr 칸) | [03](03-replication-isr.md) |
| 메시지 읽기·그룹 | `kafka-console-consumer.sh`, `kafka-consumer-groups.sh` | [04](04-consumer-group.md) |
| 트랜잭션 | `kafka-transactions.sh` | [05](05-transactions.md) |
| 컨트롤러 상태 | `kafka-metadata-quorum.sh` | [06](06-kraft-controller.md) |

</details>

## 같은 주문을 두 번 읽어 보기 { #5-lab }

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 주문을 읽는 소비자 그룹 → 각 그룹의 다음 읽기 위치

1. **Skydive에 요청** “이 실습에서 ‘같은 주문을 읽는 소비자 그룹’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 0-1. 3대짜리 클러스터 띄우기’입니다.
3. **결과 확인** **각 그룹의 다음 읽기 위치**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 실습 명령은 어디에서 실행될까?

실행기 계획 · 출력 대조 7 / 실행 후 직접 확인 1 / 기본 제외 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab-links -->

### 준비물

[실습 저장소](https://github.com/oct28-yjkim/engineering-foundations-lab)를 내려받고 Bash, Docker Compose v2, jq를 준비한다. 메모리는 4GB 이상 비워 둔다. Windows에서는 WSL2 Ubuntu를, macOS에서는 Docker Desktop을 쓸 수 있다.

### LAB 0-1. 3대짜리 클러스터 띄우기

저장소 최상위 폴더에서 실행한다. `env.sh`는 이 터미널에서 쓸 Kafka 명령과 서버 주소를 불러온다.

```bash
source streaming/kafka/labs/env.sh
lab_up
$KC ps --format '{{.Service}} {{.Health}}'
```

<!-- lab: expect -->
```text
kafka-1 healthy
kafka-2 healthy
kafka-3 healthy
```

세 컨테이너 모두 `healthy`가 나오면 준비가 끝난다. 다음 실습도 같은 터미널에서 진행한다. 새 터미널을 열었다면 첫 줄의 `source` 명령을 다시 실행한다.

<details markdown="1">
<summary>실습 명령은 어디에서 실행될까?</summary>

`kafka-*.sh` 명령은 기본적으로 `kafka-1` 컨테이너 안에서 실행된다. PC에 Java를 따로 설치할 필요가 없다. `$B`에는 서버 주소 세 개가 들어 있다. 특정 컨테이너에서 실행하려면 `kx 1 ls /var/lib/kafka/data/logs`처럼 번호를 지정한다.

`env.sh`는 여러 소비자를 띄워도 컨테이너 메모리 한도(1GiB)를 넘기지 않도록 명령 도구의 힙을 `-Xms32m -Xmx128m`로 제한한다. 컨테이너에 직접 들어가려면 아래 명령을 실행한 뒤 `export PATH=/opt/kafka/bin:$PATH KAFKA_HEAP_OPTS="-Xms32m -Xmx128m"`와 `B=kafka-1:19092,kafka-2:19092,kafka-3:19092`를 설정한다. 다음 실습으로 넘어가기 전에 `exit`로 나온다.

<!-- lab: skip reason="대화형 셸" -->
```bash
$KC exec kafka-1 bash
```

</details>

### LAB 0-2. 클러스터 상태 확인

Kafka 버전과 컨트롤러 세 개의 상태를 확인한다.

```bash
kafka-topics.sh --version
kafka-metadata-quorum.sh --bootstrap-server $B describe --status
```

<details markdown="1">
<summary>버전과 컨트롤러 상태의 예상 출력 보기</summary>

<!-- lab: expect -->
```text
4.3.1
ClusterId:              5L6g3nShT-eMCtK--X86sw
LeaderId:               1
LeaderEpoch:            1
HighWatermark:          36
MaxFollowerLag:         0
MaxFollowerLagTimeMs:   0
CurrentVoters:          [{"id": 1, "endpoints": ["CONTROLLER://kafka-1:9093"]}, {"id": 2, "endpoints": ["CONTROLLER://kafka-2:9093"]}, {"id": 3, "endpoints": ["CONTROLLER://kafka-3:9093"]}]
CurrentObservers:       []
```

</details>

`CurrentVoters`에 세 서버가 등록돼 있고 `LeaderId`가 그중 하나인지 확인한다. 이 값은 컨트롤러의 리더 번호다. 각 파티션의 리더는 다음 단계에서 확인한다.

### LAB 0-3. 첫 토픽과 첫 메시지

`orders` 토픽을 만든다. 파티션은 3개, 각 파티션의 복제본은 리더를 포함해 3개로 지정한다.

```bash
kafka-topics.sh --bootstrap-server $B --create --topic orders --partitions 3 --replication-factor 3
kafka-topics.sh --bootstrap-server $B --describe --topic orders
```

<details markdown="1">
<summary>파티션 세 개의 예상 출력 보기</summary>

<!-- lab: expect -->
```text
Created topic orders.
Topic: orders	TopicId: J7ayeHFjQiCtca1QgqAxdw	PartitionCount: 3	ReplicationFactor: 3	Configs: min.insync.replicas=2
	Topic: orders	Partition: 0	Leader: 2	Replicas: 2,3,1	Isr: 2,3,1	Elr: 	LastKnownElr:
	Topic: orders	Partition: 1	Leader: 3	Replicas: 3,1,2	Isr: 3,1,2	Elr: 	LastKnownElr:
	Topic: orders	Partition: 2	Leader: 1	Replicas: 1,2,3	Isr: 1,2,3	Elr: 	LastKnownElr:
```

</details>

`Partition: 2` 옆에 `Leader: 1`이 보이면 2번 파티션의 요청을 `kafka-1`이 맡았다는 뜻이다. 리더 번호는 달라질 수 있다.

이제 주문 네 건을 **한 번만** 보낸다. 각 줄의 `|` 앞은 사용자를 나타내는 키, 뒤는 주문 내용이다.

```bash
printf 'user-1|주문 A\nuser-2|주문 B\nuser-1|주문 C\nuser-3|주문 D\n' | \
  kafka-console-producer.sh --bootstrap-server $B --topic orders \
  --reader-property parse.key=true --reader-property key.separator='|'
```

`--from-beginning`을 붙여 처음부터 읽는다. 주문 A 옆의 파티션 번호와 오프셋을 확인한다.

```bash
kafka-console-consumer.sh --bootstrap-server $B --topic orders --from-beginning \
  --max-messages 4 --timeout-ms 10000 \
  --formatter-property print.key=true --formatter-property print.partition=true \
  --formatter-property print.offset=true
```

**예상 출력**

<!-- lab: expect -->
```text
Partition:2	Offset:0	user-1	주문 A
Partition:2	Offset:1	user-2	주문 B
Partition:2	Offset:2	user-1	주문 C
Partition:2	Offset:3	user-3	주문 D
Processed a total of 4 messages
```

주문 A는 2번 파티션의 0번, 주문 D는 3번에 있다. 이제 파티션별로 다음 메시지를 쓸 위치를 확인한다.

```bash
kafka-get-offsets.sh --bootstrap-server $B --topic orders
```

**예상 출력**

<!-- lab: expect -->
```text
orders:0:0
orders:1:0
orders:2:4
```

`orders:2:4`에서 마지막 숫자 4는 **다음 메시지를 쓸 위치**다. 0번부터 3번까지 이미 네 건이 들어 있다. 서로 다른 키 세 개가 모두 2번 파티션에 배정된 이유는 [생산자가 파티션을 정하는 방법](02-producer.md)에서 살펴본다.

### LAB 0-4. "읽었는데 안 지워진다" 확인

주문을 더 보내지 않고 다시 처음부터 읽는다. 앞에서 읽은 주문 A가 이번에도 같은 번호로 나올까?

```bash
kafka-console-consumer.sh --bootstrap-server $B --topic orders --from-beginning \
  --max-messages 4 --timeout-ms 10000 --formatter-property print.offset=true
```

**예상 출력**

<!-- lab: expect -->
```text
Offset:0	주문 A
Offset:1	주문 B
Offset:2	주문 C
Offset:3	주문 D
Processed a total of 4 messages
```

주문 A가 다시 `Offset:0`으로 나온다. 같은 파티션에 주문 A를 한 번 더 썼다면 새 번호가 붙었을 것이다. **저장해 둔 같은 주문을 두 번 읽었다.**

### LAB 0-5. `--from-beginning`을 빼면?

이번에는 저장한 위치가 없는 새 그룹 `first-group`으로 읽는다. 새 주문은 보내지 않는다.

```bash
kafka-console-consumer.sh --bootstrap-server $B --topic orders --group first-group --timeout-ms 8000
```

**예상 출력**

<!-- lab: expect -->
```text
[2026-12-06 08:18:41,238] ERROR Error processing message, terminating consumer process:  (org.apache.kafka.tools.consumer.ConsoleConsumer)
org.apache.kafka.common.errors.TimeoutException
Processed a total of 0 messages
```

8초를 기다린 뒤 `0 messages`로 끝난다. 이 실습에서 새 그룹은 기본 설정인 `auto.offset.reset=latest`에 따라 새로 들어올 주문을 기다린다. **0건이라는 결과만으로 이전 주문이 사라졌다고 판단할 수 없다.**

이미 유효한 위치를 저장한 그룹이라면 그 위치에서 이어 읽는다. 이때는 `--from-beginning`을 붙여도 저장한 위치가 바뀌지 않는다.

### 정리

다음 강의에서도 `orders`를 사용하므로 그대로 둔다. **아래 명령은 실습용 컨테이너와 데이터 볼륨을 모두 삭제한다.** 모든 실습을 끝내고 데이터를 지워도 될 때만 실행한다.

<!-- lab: skip reason="다음 강의에서 클러스터를 계속 사용" -->
```bash
lab_down
```

## 운영할 때 확인할 점 { #6-제약사항과-주의점 }

매출이 누락됐다면 먼저 그 시간대의 주문이 남아 있는지 확인한다. 보관 기간이나 용량 제한으로 이미 삭제된 주문은 시작 위치를 바꿔도 읽을 수 없다.

주문이 남아 있다면 매출 앱의 그룹과 저장한 위치를 확인한다. 이미 집계한 주문까지 다시 처리하면 매출이 두 번 더해질 수 있다. **재처리 전에 주문 번호로 중복 집계를 막을 수 있는지 확인한다.**

<details markdown="1">
<summary>순서, 저장 방식, 접속 주소에 따른 제약</summary>

| 제약 | 영향 | 대처 |
| --- | --- | --- |
| 한 파티션 안에서만 순서를 보장한다 | 다른 파티션의 주문은 앞뒤가 바뀔 수 있다 | 같은 사용자의 주문에는 같은 키를 쓴다 |
| 파티션 수는 늘릴 수만 있다 | 수를 바꾸면 같은 키도 다른 파티션에 배정될 수 있다 | 늘리기 전에 순서가 중요한 처리부터 확인한다 |
| 이미 쓴 레코드는 그 자리에서 고칠 수 없다 | 잘못 보낸 금액도 그대로 남는다 | 정정 내용을 새 메시지로 보낸다 |
| 새 그룹은 기본적으로 새 메시지를 기다린다 | 기존 주문이 보이지 않는다 | 처음부터 읽을 새 그룹에는 `--from-beginning`을 붙인다 |
| 클라이언트는 브로커가 알려 준 주소로 다시 접속한다 | 첫 연결 뒤에 요청이 실패할 수 있다 | 컨테이너 안에서는 `kafka-1:19092`, PC에서는 `localhost:29092` 등 접속 위치에 맞는 주소를 쓴다 |

</details>

## 주문이 보이지 않을 때 { #7-문제-해결 }

1. **서버가 실행 중인가?** `lab_up`이 끝나지 않으면 `$KC logs kafka-1`의 마지막 50줄과 Docker 메모리 설정을 확인한다. 명령을 찾지 못하면 현재 터미널에서 `source streaming/kafka/labs/env.sh`를 실행한다.
2. **토픽과 주문이 있는가?** `UNKNOWN_TOPIC_OR_PARTITION`이 나오면 토픽 이름부터 확인한다. 이 실습에서는 토픽이 자동으로 생기지 않는다. 토픽이 없다면 실습 0-3에서 만들고, 있다면 `kafka-get-offsets.sh`로 끝 위치를 확인한다.
3. **어디부터 읽었는가?** 실습 0-4를 다시 실행한다. 주문 A가 보이면 메시지는 남아 있다. 운영 중인 그룹의 위치를 바꾸기 전에 [소비자 그룹별 위치](04-consumer-group.md)를 비교한다.

## 확인 문제

1. 파티션 3개를 각각 3벌씩 저장하면 복제본은 모두 몇 개인가?
2. 배송 앱이 주문 A를 읽은 뒤 매출 앱도 같은 주문을 읽으려면 어떤 조건이 필요한가?
3. 같은 사용자의 주문을 보낸 순서대로 읽으려면 생산자는 어떤 키를 써야 할까?

<details markdown="1">
<summary>답 보기</summary>

1. 리더를 포함해 3 × 3 = 9개다. 이 실습에서는 서버마다 3개씩 저장한다.
2. 주문 A가 남아 있어야 한다. 매출 그룹은 주문 A의 위치 또는 그보다 앞에서 읽기 시작해야 한다.
3. 사용자 ID를 키로 쓴다. 파티션 수와 배정 방식이 같으면 같은 사용자의 주문이 같은 파티션에 들어간다.

</details>

배송 앱과 매출 앱이 **같은 그룹**이라면 두 앱이 모두 주문 A를 받을까? [소비자 그룹과 파티션 배정](04-consumer-group.md)에서 확인할 수 있다.

### 참고 자료와 검증 기록

[용어 사전](../glossary.md) · [Kafka가 메시지를 저장하는 방식](https://kafka.apache.org/43/design/design/) · [소비자의 시작 위치 설정](https://kafka.apache.org/43/configuration/consumer-configs/#auto.offset.reset)

[실습 검증 기록](../labs/lab.yaml)에 따르면 2026년 12월 6일 Ubuntu 24.04, Docker 29.9, Kafka 4.3.1 환경에서 전체 실습을 확인했다. 실습을 다시 실행하면 리더 번호와 토픽 ID는 달라질 수 있다.

---

[학습 순서](../learning-path.md) · [다음 글 · 토픽과 파티션의 저장 구조 →](01-topic-partition-log.md)
