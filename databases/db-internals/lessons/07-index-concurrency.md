# 07. 인덱스 동시성 — 여러 스레드가 같은 B+트리를 만질 때

[학습 순서](../learning-path.md) · [← 06 B+트리와 인덱스](06-indexes.md) · [다음: 08 정렬과 집계 →](08-sorting-aggregation.md)

[용어 사전](../glossary.md#07-인덱스-동시성) · 원 강의 [#10 Index Concurrency Control](https://www.youtube.com/watch?v=YgOvfXl6pss) · 노트 [10-indexconcurrency.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/10-indexconcurrency.pdf)

한 작업이 인덱스 페이지를 둘로 나누는 동안 다른 작업이 그 페이지를 읽으려 합니다. **래치**는 구조를 바꾸는 짧은 동안 다른 작업의 접근을 조절합니다. 자식 페이지로 내려가면서 언제 부모 페이지의 래치를 풀어도 되는지 확인합니다.

이 강의를 마치면:

- lock과 latch의 차이를 다시 정리하고 latch 구현 세 가지를 비교합니다.
- "안전한 노드"의 정의와 크래빙에서 latch를 놓는 시점을 추적합니다.
- 낙관적 크래빙(Bayer-Schkolnick)이 루트 병목을 푸는 원리를 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 물리적 정확성 | 지도가 실제 길과 맞나 | 여러 작업이 동시에 구조를 바꿔도 각 연결이 올바른 페이지를 가리키는 상태 |
| 논리적 정확성 | 보여야 할 손님이 보이나 | 여러 트랜잭션을 함께 실행해도 데이터가 정해진 규칙을 지키는 상태(12~13강) |
| 스핀락 | 문 앞에서 계속 손잡이 돌리기 | test-and-set으로 반복 시도. CPU 낭비 |
| mutex | 대기 번호표 | 사용자 공간에서 실패하면 커널 대기열(futex)로. 비쌈 |
| 읽기-쓰기 latch | 열람실 규칙 | 읽기끼리는 같이, 쓰기는 혼자. 쓰기 대기 중이면 새 읽기도 대기(기아 방지) |
| 래치 크래빙 | 게 걸음 | 부모를 잡은 채 자식을 잡고, 자식이 안전하면 부모를 놓음 |
| 안전한 노드 | 넘치지도 모자라지도 않는 서랍 | 삽입해도 분할 안 됨(가득 차지 않음), 삭제해도 병합 안 됨(절반 초과) |
| no-wait | 막히면 처음부터 다시 | latch를 못 잡으면 기다리지 않고 자기 작업을 포기 후 재시도 |

| 구분 | lock | latch |
| --- | --- | --- |
| 누가 | 트랜잭션 | 워커 스레드 |
| 무엇을 | 논리 객체(행, 테이블) | 내부 자료구조(노드, 페이지) |
| 얼마나 | 트랜잭션 끝까지 | 임계 구역 동안(ns~μs) |
| 모드 | S, X, 의도 잠금 등 | 읽기, 쓰기 |
| 교착 | DBMS가 탐지·해결 | 코딩 규율로 피함 |
| 롤백 | DBMS가 함 | 없음 |

## 2. 구조: 크래빙에서 잡는 latch

**그림 7-1. 논리 구조: 크래빙에서 잡는 latch**

```mermaid
flowchart TB
    A["A 루트 (W)"] --> B["B 내부 (W)"]
    B --> D["D 리프 (W)"]
    B -. "D가 안전하면 A, B 해제" .-> REL["보유: D만"]
    B -. "D가 가득 차면 B 유지(분할이 B까지 번질 수 있음)" .-> KEEP["보유: B, D"]
```

**그림 7-2. 물리 구조: latch가 놓이는 곳**

```mermaid
flowchart TB
    subgraph PROC["DBMS 프로세스"]
        T1["워커 스레드 1<br/>insert 45"]
        T2["워커 스레드 2<br/>find 30"]
        subgraph BP["버퍼 풀"]
            FA["frame A (루트)<br/>reader-writer latch"]
            FB["frame B (내부)<br/>latch"]
            FD["frame D (리프)<br/>latch"]
        end
    end
    T1 -- "W latch" --> FD
    T2 -- "R latch" --> FA
    LM["잠금 관리자 (12강)<br/>트랜잭션 잠금은 별도"] -.-> PROC
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class T1,T2 proc
    class FA,FB,FD store
    class LM ext
```

## 3. 동작 흐름: insert 45, 그리고 낙관적 버전

**그림 7-3. 동작 흐름: insert 45, 그리고 낙관적 버전**

```mermaid
sequenceDiagram
    autonumber
    participant T as 스레드(insert 45)
    participant A as 루트 A
    participant B as 내부 B
    participant D as 리프 D
    T->>A: W latch
    T->>B: W latch
    Note over B: B는 가득 차지 않음 → 안전
    T->>A: A 해제(위에서부터 해제하는 게 성능에 유리)
    T->>D: W latch
    Note over D: D가 가득 참 → 분할 필요, B는 계속 보유
    T->>D: 분할, B에 구분 키 삽입
    T->>B: 해제
    T->>D: 해제
```

모든 쓰기가 루트에 W latch를 잡으면 루트가 병목입니다. 낙관적 크래빙(Bayer-Schkolnick 1977)은 대부분의 삽입이 분할을 일으키지 않는다고 가정하고 **리프 직전까지 R latch**로 내려가 리프만 W로 잡습니다. 리프가 안전하지 않으면 처음부터 비관적(W)으로 다시 내려갑니다.

## 4. 기능 한눈에

| 주제 | 강의 포인트 |
| --- | --- |
| latch 목표 | 메모리 작게(페이지마다), 경합 없을 때 빠른 경로, 중앙 관리자 없음, 시스템 콜 피하기 |
| 구현 | test-and-set 스핀락(std::atomic_flag), CAS, std::mutex(=pthread_mutex=futex), std::shared_mutex(읽기-쓰기) |
| Linus 2020 메일 | "사용자 공간에서 스핀락 쓰지 마라" ↔ DB 쪽은 제어권 때문에 직접 구현 선호 |
| 고급 | WebKit parking lot, MCS lock, 낙관적 lock coupling, Google nsync |
| 해시 테이블 | 페이지 latch 또는 슬롯 latch. 모두 위→아래 한 방향이라 교착 없음 |
| B+트리 문제 | 삭제로 병합 중일 때 다른 스레드가 옛 포인터를 따라가면 키를 못 찾거나 최악은 segfault |
| latch 업그레이드 | R→W 업그레이드는 다른 읽기 스레드를 알 수 없어 보통 제공 안 함 |
| 잎 스캔 교착 | 형제 포인터를 양방향으로 쓰면 교착 가능. 상대를 죽일 수 없으니(누가 잡았는지 모름) 자기가 포기 |
| 롤백 대비 | 스레드 로컬 쓰기 집합. 분할은 되돌리기 비싸서 약간의 불균형 허용 |

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　두 작업이 노드를 잠그는 순서 → 대기 지점과 재시도 조건

1. **Skydive에 요청** “이 실습에서 ‘두 작업이 노드를 잠그는 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요.
3. **결과 확인** **대기 지점과 재시도 조건**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 삽입 기준 "안전한 노드"와 삭제 기준 "안전한 노드"의 정의는?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/db-internals/labs/env.sh
dbi crab --order 4 --keys "10 20 30 40 50 60 70" --find 60 --insert 45
```

예상 출력:

<!-- lab: expect -->
```text
  깊이 0: N3[30, 50]
  깊이 1: N1[10, 20]  N2[30, 40]  N4[50, 60, 70]

[find 60]
  N3[30, 50]에 R 래치 획득 (보유: ['N3'])
  N4[50, 60, 70]에 R 래치 획득 (보유: ['N3', 'N4'])
    N4는 안전(읽기) -> 조상 ['N3'] 래치 해제
  리프 도달, 끝까지 쥔 래치 ['N4']

[insert 45]
  N3[30, 50]에 W 래치 획득 (보유: ['N3'])
  N2[30, 40]에 W 래치 획득 (보유: ['N3', 'N2'])
    N2는 안전(키 2개 < 최대 3) -> 조상 ['N3'] 래치 해제
  리프 도달, 끝까지 쥔 래치 ['N2']

낙관적 변형(Bayer-Schkolnick): 쓰기도 처음엔 R 래치로 내려가고 리프만 W. 리프가 안전하지 않으면 처음부터 W로 다시
```

같은 트리에서 가득 찬 리프 N4에 삽입하면 어떻게 되는지 보세요. 부모 N3를 놓지 못합니다.

```bash
source databases/db-internals/labs/env.sh
dbi crab --order 4 --keys "10 20 30 40 50 60 70" --find 10 --insert 65
```

예상 출력:

<!-- lab: expect -->
```text
  깊이 0: N3[30, 50]
  깊이 1: N1[10, 20]  N2[30, 40]  N4[50, 60, 70]

[find 10]
  N3[30, 50]에 R 래치 획득 (보유: ['N3'])
  N1[10, 20]에 R 래치 획득 (보유: ['N3', 'N1'])
    N1는 안전(읽기) -> 조상 ['N3'] 래치 해제
  리프 도달, 끝까지 쥔 래치 ['N1']

[insert 65]
  N3[30, 50]에 W 래치 획득 (보유: ['N3'])
  N4[50, 60, 70]에 W 래치 획득 (보유: ['N3', 'N4'])
    N4는 가득 참 -> 분할이 위로 번질 수 있어 조상 래치 유지
  리프 도달, 끝까지 쥔 래치 ['N3', 'N4']

낙관적 변형(Bayer-Schkolnick): 쓰기도 처음엔 R 래치로 내려가고 리프만 W. 리프가 안전하지 않으면 처음부터 W로 다시
```

## 6. 제약사항

| 항목 | 내용 |
| --- | --- |
| 루트 병목 | 비관적 크래빙은 모든 쓰기가 루트 W latch → 낙관적 방식 필요 |
| 재시작 비용 | 낙관적 방식은 분할이 잦으면(순차 키 삽입) 재시작이 많아짐 |
| 일부만 재시도 불가 | 내려간 경로를 다른 스레드가 바꿨을 수 있어 처음부터 다시 |
| 단일 스레드 엔진 | Redis처럼 실행을 한 스레드로 하면 latch가 필요 없지만 코어를 못 씀 |

## 7. 문제 해결 (자주 헷갈리는 것)

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| 자동 증가 키 삽입에서 경합 | 모든 삽입이 가장 오른쪽 리프로 | 리프 분할 최적화, 해시 분산 키, 오른쪽 경로 캐시 |
| PostgreSQL에서 LWLock 대기가 보임 | 내부 latch 경합(버퍼 매핑, WAL 등) | pg_stat_activity의 wait_event로 종류 확인 |
| 교착 탐지가 latch에는 왜 없나 | latch는 너무 짧고 많아 탐지 비용이 큼 | 획득 순서 규칙과 no-wait로 회피 |

## 8. 확인 문제

1. 삽입 기준 "안전한 노드"와 삭제 기준 "안전한 노드"의 정의는?

<details><summary>답</summary>
삽입: 키를 하나 더 넣어도 넘치지 않는 노드(가득 차지 않음). 삭제: 키를 하나 빼도 절반 아래로 떨어지지 않는 노드(절반 초과).
</details>

2. 크래빙에서 조상 latch를 여러 개 놓을 때 위에서부터 놓는 이유는?

<details><summary>답</summary>
정확성과는 무관하고 성능 때문입니다. 위쪽 노드일수록 더 넓은 범위를 막고 있으므로 먼저 풀어야 다른 스레드가 빨리 진행합니다.
</details>

3. 잎 스캔 중 상대 스레드가 다음 리프를 W로 잡고 있으면 왜 "상대를 죽이기"를 고를 수 없나요?

<details><summary>답</summary>
latch에는 누가 잡고 있는지 기록이 없고, 상대가 한 작업을 되돌릴 롤백 수단도 없기 때문입니다. 그래서 자기 작업을 포기하고 다시 시도합니다.
</details>
