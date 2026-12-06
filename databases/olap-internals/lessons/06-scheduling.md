# 06. 스케줄링 — 코어 여러 개에 일을 나누는 법

[학습 순서](../learning-path.md) · [← 05 컴파일](05-compilation.md) · [다음: 07 병렬 해시 조인 →](07-hash-joins.md)

[용어 사전](../glossary.md#06-스케줄링) · 원 강의 [#08 Scheduling & Coordination](https://www.youtube.com/watch?v=VZjzKVfU46k) · 필수 논문 [Morsel-Driven Parallelism (HyPer, SIGMOD 2014)](https://15721.courses.cs.cmu.edu/spring2024/papers/08-scheduling/p743-leis.pdf)

**한 줄 요약:** 일을 미리 코어 수만큼 똑같이 나누면 가장 느린 코어가 끝날 때까지 모두 기다린다. 데이터를 작은 덩어리(morsel, 약 10만 행)로 쪼개 놓고 **놀고 있는 워커가 직접 가져가게(pull)** 하면 느린 구간이 있어도 끝나는 시간이 고르게 된다. 덩어리가 너무 크면 이 효과가 사라진다.

이 강의를 마치면:

- 스케줄러가 정하는 세 가지(쿼리당 태스크 수, 코어 수, 결과를 어디에 둘지)를 말합니다.
- 정적 분할과 morsel 방식의 차이, morsel 크기의 영향을 시뮬레이션으로 보여 줍니다.
- Umbra·SAP HANA·SQL Server SQLOS가 morsel 방식을 어떻게 고쳤는지 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 워커 | 주방 요리사 | 태스크를 실행하는 스레드(PostgreSQL만 프로세스) |
| 태스크 | 주문서 한 장 | 파이프라인 하나를 데이터 일부에 대해 실행하는 일 |
| 정적 분할 | 주문을 미리 4등분해 나눠 줌 | 실행 전에 코어마다 데이터 범위를 고정 배정 |
| Morsel | 한입 크기 | 약 10만 행 단위 데이터 조각. 워커가 하나씩 가져감 |
| Pull 방식 큐 | 끝난 요리사가 다음 주문서를 집어 감 | 전역 태스크 큐. 디스패처는 별도 스레드가 아니라 워커가 호출하는 코드 |
| Work stealing | 옆 사람 일 가져오기 | 내 NUMA 노드의 morsel이 없으면 다른 노드 것을 가져옴 |
| Straggler | 늦게 끝나는 한 명 | 데이터 쏠림·느린 디스크·느린 노드 때문에 혼자 늦는 태스크 |
| NUMA | 내 냉장고와 남의 냉장고 | 소켓마다 가까운 메모리가 있어, 먼 메모리 접근이 더 느린 구조 |
| 우선순위 감쇠 | 오래 걸린 손님은 순서를 뒤로 | 오래 실행된 쿼리의 우선순위를 점점 낮춰 짧은 쿼리를 먼저 끝냄(Umbra) |

## 2. 구조: morsel 기반 실행

**그림 6-1. 물리 구조: 소켓·코어에 고정된 워커와 morsel**

```mermaid
flowchart LR
    subgraph DATA["테이블 (morsel로 쪼갬)"]
        m1["m1"] --- m2["m2"] --- m3["m3"] --- m4["m4"] --- m5["..."]
    end
    Q["전역 태스크 큐<br/>(파이프라인 + morsel 범위)"]
    DATA --> Q
    subgraph S0["소켓 0"]
        W0["워커 0<br/>(코어 고정)"]
        W1["워커 1"]
    end
    subgraph S1["소켓 1"]
        W2["워커 2"]
        W3["워커 3"]
    end
    Q -- "로컬 morsel 우선" --> W0 & W1 & W2 & W3
    W0 & W1 & W2 & W3 --> HT["공유 해시 테이블 / 결과 버퍼"]
```

**그림 6-2. 논리 구조: 태스크 = 파이프라인 × morsel 범위**

```mermaid
flowchart LR
    P1["파이프라인 1<br/>scan A → build"] --> T11["태스크 (P1, m1)"]
    P1 --> T12["태스크 (P1, m2)"]
    P2["파이프라인 2<br/>scan B → probe → 집계"] --> T21["태스크 (P2, m1)"]
    P2 --> T22["태스크 (P2, m2)"]
    T11 -. "P1이 모두 끝나야" .-> T21
    T12 -.-> T21
    Q["태스크 큐"] --> W["빈 워커가 꺼내 실행"]
    T11 --> Q
    T21 --> Q
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class P1,P2 ctrl
    class T11,T12,T21,T22 proc
```

| 결정 | 선택지 | 강의 포인트 |
| --- | --- | --- |
| 워커 수 | 코어당 1개(고정, pinned) | 하이퍼스레딩은 캐시를 나눠 써서 DB에 손해일 수 있음 |
| 데이터 위치 | OS에 맡김 vs DB가 NUMA 노드 지정 | CMU 실험에서 DB가 직접 정하는 쪽이 빠름 |
| 태스크 배정 | push(코디네이터가 나눠 줌) vs pull(워커가 가져감) | HyPer는 pull. 느린 워커는 덜 가져가서 자연스럽게 균형 |
| 결과 위치 | 로컬 버퍼 vs 다음 태스크로 바로 push | 다음 파이프라인이 같은 소켓에서 읽도록 배치 |

## 3. 동작 흐름: 워커 하나의 생활

**그림 6-3. 동작 흐름: 워커 하나의 생활**

```mermaid
sequenceDiagram
    autonumber
    participant W as 워커 2 (소켓 1)
    participant Q as 태스크 큐
    participant M as 메모리
    W->>Q: 할 일 주세요 (내 소켓 우선)
    Q-->>W: 파이프라인 P1, 소켓 1의 morsel 17
    W->>M: morsel 17 처리 → 결과를 소켓 1 버퍼에
    W->>Q: 다음
    Q-->>W: 소켓 1 morsel 소진 → 소켓 0의 morsel 31 (훔쳐 옴)
    W->>Q: 다음
    Q-->>W: P1 끝. 다음 파이프라인 P2(해시 probe)의 morsel 0
```

- 쿼리 하나의 파이프라인이 다 끝나야 다음 파이프라인이 시작합니다(파이프라인 경계 = 블로킹 연산자).
- 쿼리 여러 개가 동시에 오면 큐에 섞여 있다가 우선순위대로 꺼냅니다. morsel이 작아서 긴 쿼리가 짧은 쿼리를 오래 막지 않습니다.

## 4. 기능 한눈에

| 시스템 | 방식 | 강의 포인트 |
| --- | --- | --- |
| HyPer(2014) | morsel 약 10만 행, 전역 큐, NUMA 우선, work stealing | 전역 해시 테이블 동기화 부분은 논문이 대충 넘어갔다는 비판 |
| Umbra(2021) | Self-regulating stride scheduling | 전역 큐 대신 워커별 슬롯 + 비트마스크. morsel 크기를 실행 시간이 1ms를 넘을 때까지 두 배씩 키움. 오래 걸린 쿼리 우선순위를 낮춤 |
| SAP HANA | 소켓별 워커 그룹, soft/hard 우선순위 | 워치독 스레드가 그룹 사이 균형을 맞춤. 수백 소켓 규모 |
| SQL Server SQLOS | 비선점(협력적) 스케줄링 | 연산자 코드에 yield 지점이 있고 4ms 쓰면 스스로 양보. 하드웨어가 바뀌어도 연산자를 다시 안 짜게 하는 추상 계층 |
| Snowflake | work stealing을 노드 사이로 | 느린 노드의 파일을 다른 노드가 원격 저장소에서 직접 읽음([12강](12-cloud-warehouses.md)) |
| DuckDB / ClickHouse | morsel식 병렬 파이프라인 | 스레드 수 설정: DuckDB `SET threads`, ClickHouse `max_threads` |

비용 추정은 거의 늘 틀리므로, Umbra처럼 **실제로 걸린 시간을 보고** 조정하는 방식이 최근 흐름입니다.

## 5. LAB

```bash
source databases/olap-internals/labs/env.sh
```

### LAB 6-1. 정적 분할 vs morsel pull

데이터 100만 행 중 10%가 10배 느린 구간(예: 문자열이 긴 행, 느린 디스크)이라고 하고, 워커 4개가 처리합니다.

```bash
olap morsel
```

예상 출력:

<!-- lab: expect -->
```text
1,000,000행, 워커 4개, 느린 구간 10%(10배), morsel 10,000행
정적 분할   워커별 일: [250000, 480814, 919186, 250000] → 끝나는 시간 919,186
morsel pull 워커별 일: [480000, 479186, 470000, 470814] → 끝나는 시간 480,000
이상적(총합/워커) 475,000
```

정적 분할은 느린 구간을 맡은 워커 하나가 다른 워커의 3.7배 일을 합니다. morsel 방식은 이상값의 1% 안으로 들어옵니다.

### LAB 6-2. morsel 크기를 바꾸면

```bash
for m in 1000 10000 100000 250000; do
  echo -n "morsel $m행: "; olap morsel --morsel $m | sed -n 3p
done
```

예상 출력:

<!-- lab: expect -->
```text
morsel 1000행: morsel pull 워커별 일: [475000, 475000, 475000, 475000] → 끝나는 시간 475,000
morsel 10000행: morsel pull 워커별 일: [480000, 479186, 470000, 470814] → 끝나는 시간 480,000
morsel 100000행: morsel pull 워커별 일: [430814, 869186, 300000, 300000] → 끝나는 시간 869,186
morsel 250000행: morsel pull 워커별 일: [250000, 480814, 919186, 250000] → 끝나는 시간 919,186
```

morsel이 전체/워커 수(25만)와 같아지면 정적 분할과 똑같아집니다. 반대로 너무 작으면 시뮬레이션에는 안 보이지만 실제로는 큐 접근·태스크 시작 비용이 늘어납니다. 그래서 HyPer는 약 10만 행, Umbra는 "1ms 넘을 때까지 키우기"로 타협했습니다.

### LAB 6-3. 실제 엔진에서 스레드 수 바꾸기

```bash
for t in 1 2 4; do
  echo -n "DuckDB threads=$t: "
  dqt "SET threads = $t; SELECT store_id, sum(qty * price) FROM sales GROUP BY store_id ORDER BY 2 DESC LIMIT 1" | tail -1
done
for t in 1 2 4; do
  echo -n "ClickHouse max_threads=$t: "
  cht "SELECT r, sum(v) FROM rnd GROUP BY r ORDER BY r FORMAT Null" max_threads=$t | sed -n 2p
done
```

예상 출력(4 vCPU):

| 스레드 | DuckDB sales 500만 행 real(초) | ClickHouse rnd 2,000만 행(ms) |
| --- | --- | --- |
| 1 | 약 0.045~0.053 | 약 195~235 |
| 2 | 약 0.024~0.033 | 약 100~120 |
| 4 | 약 0.016 | 약 55~80 |

- ClickHouse는 2스레드에서 거의 2배, 4스레드에서 3~3.5배입니다(실행마다 편차가 있어 3번쯤 돌려 보세요). 4배가 안 되는 것은 마지막에 스레드별 부분 집계를 합치는 단계와 결과 정렬은 병렬화되지 않기 때문입니다(Amdahl의 법칙, [08강](08-multiway-joins.md) LAB 8-4). 클라우드 VM이라면 `lscpu`의 `Thread(s) per core`도 보세요. 2라면 vCPU 절반이 하이퍼스레드라서 4배는 더 어렵습니다(검증 머신은 1).
- 메모리 사용량(`mem` 열)은 스레드 수에 따라 늘어납니다. 스레드마다 부분 집계 해시 테이블을 따로 만들고 마지막에 합치기 때문입니다.
- DuckDB의 `user` 시간은 스레드가 늘어도 거의 같습니다. 일의 총량은 같고 나눠서 했을 뿐이라는 뜻입니다.

## 6. 제약사항

| 제약 | 왜 | 대응 |
| --- | --- | --- |
| morsel 크기 고정값 | 연산 비용이 쿼리마다 달라 최적값이 다름 | Umbra식 적응형 크기 |
| 공유 자료구조 경합 | 모든 워커가 같은 해시 테이블에 쓰면 래치 경합 | 스레드별 부분 결과 후 병합, 파티셔닝([07강](07-hash-joins.md)) |
| 하이퍼스레딩 | 한 코어의 캐시를 두 스레드가 나눔 | 물리 코어 수 기준으로 워커 수 설정 검토 |
| 비용 추정 오류 | 태스크 수·우선순위를 추정값으로 정하면 틀림 | 실행 시간 관찰 기반 조정 |
| 여러 쿼리 공정성 | 긴 분석 쿼리가 대시보드 쿼리를 막음 | 우선순위 감쇠, 리소스 그룹(Snowflake 웨어하우스 분리) |

## 7. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| 스레드를 늘려도 안 빨라짐 | `lscpu`로 물리 코어 수, 쿼리가 I/O 대기인지 | 물리 코어 이상은 효과 작음. 데이터가 디스크면 I/O가 병목 |
| 메모리 부족 오류(스레드 많을 때) | `cht` 결과의 mem 열 | 스레드 수를 줄이거나 ClickHouse `max_bytes_before_external_group_by` 설정 |
| 같은 쿼리 시간이 편차가 큼 | 다른 쿼리 동시 실행 여부 | 측정할 때는 혼자 실행, 2~3번 반복 |

## 확인 문제

1. 정적 분할에서 끝나는 시간이 "가장 느린 워커"로 정해지는 이유는?
2. morsel 방식에서 디스패처가 별도 스레드가 아닌 이유는 무엇이고, 어떤 이점이 있나?
3. LAB 6-2에서 morsel이 25만 행일 때 정적 분할과 결과가 같아진 이유는?
4. Umbra가 morsel 크기를 고정하지 않고 키워 가는 이유는?
5. SQL Server SQLOS의 "4ms quantum" 협력적 스케줄링은 어떤 문제를 피하려는 설계인가?

<details><summary>답</summary>

1. 쿼리 결과는 모든 워커가 끝나야 완성되는데, 정적 분할은 일이 끝난 워커가 남의 일을 도울 수 없기 때문입니다.
2. 워커가 큐에서 다음 일을 꺼내는 코드를 직접 호출합니다. 별도 스레드가 코어를 차지하지 않고, 일을 나눠 주는 쪽이 병목이 되지 않습니다.
3. 100만 행 / 워커 4개 = 25만 행이라 morsel이 딱 4개뿐입니다. 처음 한 번씩 나눠 가지면 더 가져갈 morsel이 없어서 정적 분할과 똑같습니다.
4. 연산마다 행당 비용이 달라서 같은 행 수라도 걸리는 시간이 다릅니다. 실제 시간이 1ms 정도가 되도록 맞추면 스케줄링 오버헤드와 균형 조절 능력을 둘 다 챙길 수 있습니다.
5. OS 선점형 스케줄링에서 생기는 문맥 교환 비용, 그리고 래치를 잡은 채 쫓겨나는 문제를 피합니다. 연산자가 안전한 지점에서 스스로 양보합니다.

</details>
