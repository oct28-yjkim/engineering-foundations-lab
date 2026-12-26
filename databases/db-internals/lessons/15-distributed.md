# 15. 분산 데이터베이스 — 같은 일을 하드 모드로

[학습 순서](../learning-path.md) · [← 14 로깅과 복구](14-logging-recovery.md) · [대응표: PostgreSQL·MySQL →](../mapping.md)

[용어 사전](../glossary.md#15-분산-데이터베이스) · 원 강의 [#23 Distributed Databases Pt. 1](https://www.youtube.com/watch?v=IFLQBWY6dlE) · [#24 Distributed Databases Pt. 2](https://www.youtube.com/watch?v=pQh5fka3FC0) · 노트 [24-distributed1.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/24-distributed1.pdf)

한 주문의 결제와 재고 변경을 서로 다른 서버가 맡는데 한쪽의 응답이 끊겼습니다. 두 변경을 함께 확정하는 **2단계 커밋**과 여러 복제본이 같은 결정을 공유하는 합의 절차는 각각 어떤 문제를 풀까요? 데이터를 나눠 저장하거나 복사할 때 필요한 통신을 살펴봅니다.

이 강의를 마치면:

- shared nothing과 shared disk의 차이와 대표 시스템을 말합니다.
- hash mod N, 일관 해싱, 랑데부 해싱의 노드 증설 시 이동량을 비교합니다.
- 2PC와 Paxos·Raft의 차이, CAP·PACELC, 분산 조인 4가지 전략을 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| shared nothing | 각자 자기 창고 | 노드마다 CPU·메모리·디스크, 통신은 네트워크 |
| shared disk | 공용 창고 + 각자 작업대 | 데이터는 S3 같은 공유 저장소, 노드는 무상태 + 캐시 |
| 분할(샤딩) | 지역별 지점 | 테이블을 행 단위로 나눠 노드에 배치 |
| 복제 | 사본 금고 | 한 서버에 문제가 생겨도 같은 데이터를 다른 곳에서 읽을 수 있도록 여러 서버에 사본을 두는 방식 |
| 일관 해싱 | 원형 테이블 좌석 | 0~1 원 위에서 시계 방향 다음 노드가 담당 |
| 랑데부 해싱 | 지원자별 점수 경쟁 | hash(키, 노드)가 가장 큰 노드가 담당 |
| 2PC | 전원 서명 계약 | 준비(투표) → 커밋. 한 명이라도 반대·무응답이면 중단 |
| Paxos·Raft | 과반수 표결 | 과반만 동의하면 진행 |
| CAP | 셋 중 둘 | 네트워크 분할 시 일관성(C)과 가용성(A) 중 하나 |
| 셔플 | 카드 다시 나눠 주기 | 조인 키 기준으로 데이터를 노드 간 재분배 |

## 2. 구조

**그림 15-1. 물리 구조: shared nothing과 shared disk**

```mermaid
flowchart TB
    subgraph SN["shared nothing"]
        N1["노드1<br/>CPU·메모리·디스크<br/>id 1~100"] --- N2["노드2<br/>id 101~200"] --- N3["노드3<br/>id 201~300"]
    end
    subgraph SD["shared disk"]
        W1["무상태 노드 + 캐시"] --> S3[("객체 저장소<br/>S3, GCS<br/>Parquet 파일")]
        W2["무상태 노드 + 캐시"] --> S3
    end
```

**그림 15-2. 논리 구조: 테이블 분할과 노드 배치**

```mermaid
flowchart LR
    T["테이블 accounts"] --> H{"분할 방식"}
    H -- "해시(id)" --> P1["파티션 1"]
    H -- "범위(id)" --> P2["파티션 2"]
    H --> P3["파티션 3"]
    P1 --> N1["노드 1 (리더)<br/>+ 복제본"]
    P2 --> N2["노드 2"]
    P3 --> N3["노드 3"]
    Q["쿼리"] -- "키로 파티션 찾기<br/>여러 파티션이면 2PC" --> N1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class T store
    class P1,P2,P3 store
    class N1,N2,N3 proc
```

| 아키텍처 | 장점 | 단점 | 예 |
| --- | --- | --- | --- |
| shared nothing | 성능 최고(데이터가 로컬) | 노드 추가 시 데이터 이동·카탈로그 갱신 | 1980~2000년대 표준, Spanner(Colossus 위) |
| shared disk | 노드 추가가 카탈로그 재배정뿐, 저장소 무한 | 캐시 사본 갱신 전파, 객체 저장소 지연 | Snowflake, Databricks, Firebolt, Yellowbrick |

강사가 꼽은 Snowflake의 결정: 분산 저장소를 직접 만들지 않고 S3 앞에 캐시를 두어 엔지니어링을 실행 엔진에 집중했고, S3가 좋아질수록 공짜로 이득을 봤습니다. OLAP에는 맞지만 지연에 민감한 OLTP에는 덜 맞습니다.

## 3. 동작 흐름: 2PC와 과반 합의

**그림 15-3. 동작 흐름: 2PC와 과반 합의**

```mermaid
sequenceDiagram
    autonumber
    participant App as 앱
    participant C as 코디네이터 N0
    participant P1 as 참여자 N1
    participant P2 as 참여자 N2
    App->>C: COMMIT
    C->>P1: PREPARE (각자 WAL에 기록 후 투표)
    C->>P2: PREPARE
    P1-->>C: OK
    P2-->>C: OK
    C->>P1: COMMIT
    C->>P2: COMMIT
    P1-->>C: ACK
    P2-->>C: ACK
    C-->>App: 커밋 성공(early ack 최적화면 1단계 직후 응답)
    Note over C,P2: 반대나 타임아웃이 하나라도 있으면 즉시 ABORT
```

Paxos(Lamport 1989 작성, 1998 게재)와 Raft는 **과반**만 동의하면 진행하므로 노드 일부가 죽어도 멈추지 않습니다. Gray·Lamport의 2006년 논문 [Consensus on Transaction Commit](https://lamport.azurewebsites.net/pubs/paxos-commit.pdf)은 2PC가 Paxos의 특수한 경우임을 보였습니다. 이해하기 쉬운 자료로 강사는 Google의 "Paxos Made Live"(Chubby 구현기)를 추천했습니다.

## 4. 기능 한눈에

| 주제 | 강의 포인트 |
| --- | --- |
| 분할 방식 | 테이블 단위, 수평(hash, range, predicate, round-robin). 작은 테이블(우편번호 3.5만 행)은 모든 노드에 복제 |
| hash mod N 문제 | 파티션 키 없는 쿼리·범위 쿼리는 전체 브로드캐스트, 노드 추가 시 대부분 재배치 |
| 일관 해싱 | Chord(MIT), Dynamo 논문. Cassandra, Riak, Snowflake(파일→워커). 가상 노드로 쏠림 완화, 링 다음 노드에 복제 |
| 랑데부 해싱 | 일관 해싱보다 먼저 나옴. 일관 해싱은 그 특수형 |
| 복제 구성 | primary-replica(대부분, 리더 선출) vs multi-primary(충돌 해결 필요) |
| K-safety | 살아 있는 사본이 K개 미만이면 쓰기 중단 |
| 전파 | 동기(사본 flush ACK 후 응답, 강한 일관성) vs 비동기(즉시 응답, 유실 창) |
| 조정 | 중앙(TP 모니터, X/Open XA), 미들웨어(Facebook MySQL), 탈중앙(리더 선출) |
| 2PC 약점 | 참여자 하나가 응답 없으면 타임아웃까지 멈춤. JVM GC 30초 멈춤은 ping으로는 살아 보임 |
| 3PC | Stonebraker가 제안, 너무 복잡해 아무도 안 씀 |
| Multi-Paxos 리스 | 리더만 제안. 리스 길이는 시스템마다(강의: Spanner 약 10초) |
| BFT | 노드를 못 믿을 때(블록체인). 5~10배 느림. "실제 시스템은 블록체인을 쓰지 않는다" |
| CAP(Brewer) | 네트워크가 분할된 동안 각 읽기·쓰기의 선형화 가능성과 모든 정상 노드의 응답 가능성을 함께 보장할 수 없습니다. 과반이 끊긴 쪽에서 쓰기를 거절하는지, 이전 값을 읽을 수 있는지 요청별로 따집니다. |
| PACELC(Abadi) | 분할이 없을 때도 지연과 일관성의 균형 |
| 분산 조인 | 이미 같이 분할 → 이동 없음 / 한쪽 복제 / 브로드캐스트 / 셔플. 세미 조인·블룸 필터로 전송량 줄이기 |
| 셔플 | BigQuery는 파이프라인 브레이커마다 셔플(전용 하드웨어). Celeborn·Uniffle 같은 오픈소스 셔플 서비스. 결국 exchange(repartition) 연산자 |

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　분산 트랜잭션의 중단 시점 → 참여자별 결정과 대기 상태

1. **Skydive에 요청** “이 실습에서 ‘분산 트랜잭션의 중단 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘5-1. 노드 증설 시 키 이동량’입니다.
3. **결과 확인** **참여자별 결정과 대기 상태**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 복제본 5개로 Raft를 돌리면 몇 개가 죽어도 쓰기가 가능하고, 2PC라면?

실행기 계획 · 출력 대조 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 5-1. 노드 증설 시 키 이동량

```bash
source databases/db-internals/labs/env.sh
dbi partition --keys 10000 --nodes 4 --vnodes 64
```

예상 출력:

<!-- lab: expect -->
```text
키 10000개를 노드 4개 -> 5개로 늘릴 때 옮겨야 하는 키 비율
  hash mod N        :  80.5% (이론 N/(N+1) = 80.0%)
  일관 해싱(가상노드   1):  10.8%, 증설 후 노드별 키 수 [737, 2535, 1375, 4278, 1075]
  일관 해싱(가상노드  64):  18.3%, 증설 후 노드별 키 수 [1888, 2201, 2070, 2007, 1834]
  랑데부(HRW)       :  19.6% (이론 1/(N+1) = 20.0%)
일관 해싱·HRW는 새 노드로 가는 키만 움직임. 가상 노드가 적으면 구간 크기가 들쭉날쭉해 부하가 쏠림
```

hash mod N은 키의 80%를 옮깁니다. 일관 해싱과 랑데부는 새 노드 몫(약 20%)만 옮깁니다. 가상 노드가 1개면 이동량은 작아 보여도 노드별 키 수가 737~4278로 크게 쏠립니다.

### 5-2. 2PC 시나리오

```bash
source databases/db-internals/labs/env.sh
dbi 2pc --votes "N1=ok,N2=ok,N3=ok"
dbi 2pc --votes "N1=ok,N2=timeout,N3=ok"
```

예상 출력:

<!-- lab: expect -->
```text
코디네이터 N0, 참여자 ['N1', 'N2', 'N3']
[1단계 준비] N0 -> 모두: PREPARE T7  (각자 WAL에 기록 후 투표)
  N1: 찬성(OK)
  N2: 찬성(OK)
  N3: 찬성(OK)
[2단계] N0 -> 모두: COMMIT T7, 모두 ACK할 때까지 로그 유지
  (early ack 최적화: 1단계 찬성이 모이면 2단계 전에 앱에 '커밋' 응답)
2PC 약점: 참여자 하나라도 응답이 없으면 결정이 멈춤(전원 동의 필요)
코디네이터 N0, 참여자 ['N1', 'N2', 'N3']
[1단계 준비] N0 -> 모두: PREPARE T7  (각자 WAL에 기록 후 투표)
  N1: 찬성(OK)
  N2: 응답 없음 -> 타임아웃 = 반대표로 간주
  반대 하나로 충분 -> 나머지 투표를 기다리지 않고 앱에 즉시 '중단' 응답
[2단계] N0 -> 모두: ABORT T7, 모두 ACK할 때까지 로그 유지
2PC 약점: 참여자 하나라도 응답이 없으면 결정이 멈춤(전원 동의 필요)
```

### 5-3. 과반과 장애 허용

```bash
source databases/db-internals/labs/env.sh
dbi quorum --n 5 --alive 3
dbi quorum --n 5 --alive 2
```

예상 출력:

<!-- lab: expect -->
```text
| 복제본 수 | 과반 | 견디는 장애 | 2PC(전원)로 견디는 장애 |
| 1 | 1 | 0 | 0 |
| 3 | 2 | 1 | 0 |
| 5 | 3 | 2 | 0 |
| 7 | 4 | 3 | 0 |

복제본 5개 중 3개 살아 있음 -> 커밋 가능(과반)
| 복제본 수 | 과반 | 견디는 장애 | 2PC(전원)로 견디는 장애 |
| 1 | 1 | 0 | 0 |
| 3 | 2 | 1 | 0 |
| 5 | 3 | 2 | 0 |
| 7 | 4 | 3 | 0 |

복제본 5개 중 2개 살아 있음 -> 쓰기 중단(과반 없음, CAP의 C 선택)
```

### 5-4. 분산 조인 전송량

```bash
source databases/db-internals/labs/env.sh
dbi djoin --r 10000000 --s 50000 --nodes 8
```

예상 출력:

<!-- lab: expect -->
```text
R 10,000,000행, S 50,000행, 노드 8개 (둘 다 조인 키가 아닌 컬럼으로 분할된 상태)
  이미 조인 키로 같이 분할됨                전송            0행
  S 브로드캐스트(모든 노드에 복사)            전송      350,000행
  R·S 둘 다 셔플(재분할)                전송    8,793,750행
  전부 한 노드로 모으기                   전송    8,793,750행
작은 쪽이 충분히 작으면 브로드캐스트, 둘 다 크면 셔플. 셔플이 분산 OLAP의 가장 비싼 단계
```

## 6. 제약사항

| 항목 | 내용 |
| --- | --- |
| 네트워크 | 느리고 불안정. 메시지 지연·유실·순서 바뀜 |
| 무결성 검사 시점 | 커밋 투표 때 하면 늦음. 실행 중에 검사해야 과반 합의와 맞물림 |
| 분할 키 선택 | 쿼리가 분할 키를 안 쓰면 모든 노드로 브로드캐스트 |
| 연합(federated) DB | Trino·PostgreSQL FDW. 술어 push-down이 안 되면 `SELECT *`로 다 끌어옴 |
| 쏠림 | 셔플 후 한 노드에 데이터가 몰리면 나머지는 놂 |

## 7. 문제 해결 (자주 헷갈리는 것)

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| 읽기 복제본에서 방금 쓴 글이 안 보임 | 비동기 복제 지연 | 자기 쓰기는 primary에서 읽기, 또는 앱에서 가림(강의의 Facebook 쿠키 사례) |
| 네트워크 분할 후 primary가 둘 | split brain | 과반 기반 리더 선출, 펜싱 |
| 노드 추가하니 거의 모든 데이터가 이동 | hash mod N 분할 | 일관 해싱·랑데부 또는 range 분할 + 분할 이동 |
| 분산 조인이 느림 | 셔플 전송량 | 같은 키로 co-partition, 작은 쪽 브로드캐스트 |

## 8. 확인 문제

1. 복제본 5개로 Raft를 돌리면 몇 개가 죽어도 쓰기가 가능하고, 2PC라면?

<details><summary>답</summary>
Raft는 과반 3개만 있으면 되므로 2개까지 죽어도 됩니다. 2PC는 참여자 전원의 동의가 필요하므로 하나만 죽어도 커밋이 멈춥니다.
</details>

2. 노드 4개에서 5개로 늘릴 때 hash mod N이 약 80%를 옮기는 이유는?

<details><summary>답</summary>
h mod 4와 h mod 5가 같은 경우는 h mod 20이 0~3인 경우뿐이라 4/20 = 20%만 제자리입니다. 나머지 약 80%가 다른 노드로 갑니다.
</details>

3. 큰 사실 테이블과 작은 차원 테이블을 조인할 때 셔플보다 브로드캐스트가 나은 이유는?

<details><summary>답</summary>
작은 테이블만 모든 노드로 복사하면 되어 전송량이 작은 테이블 × (노드 수−1)입니다. 셔플은 큰 테이블까지 재분배해야 해서 전송량이 훨씬 큽니다.
</details>

다음 강의는 [사본이 네 개씩인데 왜 두 서버만 가득 찰까?](16-placement-and-failure.md)입니다.
