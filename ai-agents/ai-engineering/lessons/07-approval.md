# 07. 재고를 조회할 권한으로 예약까지 할 수 있을까요?

[← 06강](06-agent-loop.md) · [과정 안내](../README.md) · [08강 →](08-recovery.md)

서울 창고에 7개가 남았습니다. 고객은 다섯 개를 예약하겠다고 했습니다. 그런데 승인 화면에서 ‘5개’를 확인한 직후 실행 요청이 **6개**로 바뀌었습니다. 재고는 충분합니다. 예약을 진행해도 될까요?

이 실습은 사람의 결정을 미리 만든 승인 기록으로 표현합니다. 먼저 승인 전에 장부가 그대로인지 확인하고, 승인 뒤에는 실제 요청과 대조합니다.

[용어 사전](../glossary.md) · [AI Engineering from Scratch 15단계 15강](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/15-autonomous-systems/15-propose-then-commit/docs/en.md) · [출처와 이용 조건](../sources.md)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 제안 | 작성 중인 예약표 | 실행하려는 요청 번호, 지점, 품목, 수량을 한데 모은 값입니다. |
| 승인 | 확인한 내용에 서명 | 사람이 확인한 특정 제안의 고정 기록입니다. |
| 트랜잭션 | 함께 확정하는 장부 두 칸 | 재고 차감과 예약 삽입을 함께 반영하거나 모두 취소합니다. |

## 2. 구조

**그림 07-1. 물리 구조: 한 번 실행하는 동안 장부를 유지**

```mermaid
flowchart TB
    subgraph PC["로컬 PC · Python 프로세스"]
    S["shop.py"] -->|"호출"| M["booking.py"]
    M -->|"저장과 조회"| D[("메모리 SQLite 두 표")]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class S,M proc
    class D store
```

**그림 07-2. 논리 구조: 승인이 있어도 다시 확인하는 조건**

```mermaid
flowchart LR
    P["예약 제안"] -->|"승인 내용 대조"| A["일치 여부"]
    A -->|"다르면 보류"| H["다시 확인"]
    A -->|"같으면 현재 재고 확인"| S["수량 차감"]
    S -->|"같은 트랜잭션에 기록"| D[("예약 장부")]
```

조회 단계의 7개는 과거에 읽은 값입니다. 예약 직전에 다른 주문이 들어올 수 있어 SQL의 `WHERE qty >= ?`로 부족한 경우를 걸러냅니다. 승인 일치와 재고 충분은 서로 다른 검사입니다.

## 3. 동작 흐름

**그림 07-3. 동작 흐름: 수량만 바뀐 제안 거절**

```mermaid
sequenceDiagram
    autonumber
    participant U as 승인 기록
    participant A as 실행기
    participant D as 장부
    U-->>A: 서울 5개 승인
    Note over A: 현재 요청은 서울 6개
    A-->>U: changed 반환
    Note over D: 예약 0건 재고 7개 유지
```

`Request`는 제안 당시 값을 보관하는 변경 불가능한 튜플입니다. `reserve`는 승인 기록이 없으면 `pending`, 요청이 달라지면 `changed`를 돌려줍니다. 두 경우 모두 쓰기 전에 종료합니다.

## 4. 기능 한눈에

| 실습 코드 | 확인할 내용 |
| --- | --- |
| `ORDER` | 요청 R42, 서울, widget-a, 다섯 개입니다. |
| `reserve` | 승인 기록을 대조한 뒤 DB에 수량 변경과 예약을 기록합니다. |
| `state` | 예약 행 수와 서울의 남은 재고를 다시 조회합니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　조회 권한과 예약 권한 → 실제로 저장된 예약 수

1. **Skydive에 요청** “이 실습에서 ‘조회 권한과 예약 권한’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 07-1. 승인 전후를 비교하기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `pending bookings=0 stock=7`인지 확인하세요. “**실제로 저장된 예약 수**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 같은 수량이면 부산으로 지점을 바꿔도 될까요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비](../README.md#실습-준비)를 마친 뒤 저장소 최상위 폴더에서 실행합니다. [명령을 처리하는 코드](../labs/shop.py) · [이번 강의의 함수](../labs/booking.py)

### LAB 07-1. 승인 전후를 비교하기

첫 줄과 둘째 줄은 같은 메모리 DB를 사용합니다. 두 줄에서 재고가 언제 바뀌는지 보세요.

```bash
python3 -B ai-agents/ai-engineering/labs/shop.py approval
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
pending bookings=0 stock=7
created-1 bookings=1 stock=2
```

승인을 기다리는 중에는 0건, 7개입니다. 승인 뒤 예약 1건이 생기고 재고는 2개가 됩니다. 예약 건수와 예약한 상품 수는 다릅니다.

### LAB 07-2. 승인 후 수량을 바꿔 보기

새 장부에서 똑같이 5개를 승인한 뒤 실행할 때만 6개로 바꿉니다.

```bash
python3 -B ai-agents/ai-engineering/labs/shop.py change
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
pending bookings=0 stock=7
changed bookings=0 stock=7
```

재고가 있어도 승인된 요청과 다르므로 `changed`로 끝납니다. `bookings=0 stock=7`이 실제로 바뀐 행이 없다는 증거입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 고정된 승인 기록 | 실제 사용자 인증과 권한 검사는 포함하지 않습니다. | 실서비스는 신뢰하는 서버에서 승인자, 대상, 만료와 권한을 판단합니다. |
| 프로세스가 닫히면 장부가 사라짐 | 이 강의는 메모리 DB를 씁니다. | 다음 강의에서는 같은 파일을 다시 엽니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 승인했는데 changed | 확인한 요청과 실행할 값이 달라짐 | 요청 번호, 지점, 품목과 수량을 차례로 비교합니다. |
| 승인 내용이 맞는데 unavailable | 실행 직전 재고가 부족함 | 차감 조건과 갱신된 행 수를 확인합니다. |

## 확인 문제

<details>
<summary>같은 수량이면 부산으로 지점을 바꿔도 될까요?</summary>
<p>지점도 승인에 포함됩니다. 새 제안으로 확인해야 합니다.</p>
</details>

<details>
<summary>승인만 있으면 재고는 항상 충분할까요?</summary>
<p>다른 주문이 먼저 처리될 수 있어 차감할 순간에 다시 검사합니다.</p>
</details>

<details>
<summary>수량을 차감한 뒤 예약 삽입이 실패하면요?</summary>
<p>같은 트랜잭션이므로 예외가 발생하면 재고 차감도 취소합니다.</p>
</details>

[도구의 권한과 신뢰](../../mcp/lessons/04-authorization-trust.md)를 더 살펴볼 수 있습니다. 이미 장부에 저장했지만 고객에게 답이 가지 않은 상황은 다음 강의에서 다룹니다.

---

[← 06강](06-agent-loop.md) · [과정 안내](../README.md) · [08강 →](08-recovery.md)
