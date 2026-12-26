# AWS 29. 마지막 한 권을 왜 두 명에게 팔았을까요?

[← 28강](28-fair-queues.md) · [과정 안내](../README.md) · [30강 →](30-saga.md)

서울 서점에 한 권 남은 책을 두 고객이 동시에 주문했습니다. 직원이 마지막에 확인한 재고는 0권입니다. 그런데 두 고객 모두 예약 완료 문자를 받았습니다. **재고가 음수가 된 적도 없는데 어떻게 초과 판매가 일어났을까요?**

[예약 재개 실습](../../../ai-agents/ai-engineering/lessons/08-recovery.md)에서는 같은 요청을 두 번 받았습니다. 이번에는 고객도 주문 번호도 다릅니다. 두 사람이 같은 시점의 재고를 읽었다는 게 단서입니다.

[용어 사전](../glossary.md) · [AWS Samples 원본](https://github.com/aws-samples/aws-dynamodb-examples/blob/32cd50ed84efa7655efc3efd2b8714c754455f33/examples/SDK/python/data_plane/WorkingWithItems/update_item_conditional.py) · [MIT-0](https://github.com/aws-samples/aws-dynamodb-examples/blob/32cd50ed84efa7655efc3efd2b8714c754455f33/LICENSE.txt) · [DynamoDB 조건식](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Expressions.ConditionExpressions.html)

## 1. 쉬운 말로 먼저

| 용어 | 이 사례에서의 뜻 |
| --- | --- |
| 버전 번호 | 수량을 바꿀 때마다 올리는 숫자입니다. 처음 값은 0입니다. |
| 조건부 쓰기 | 저장하는 순간에도 조건이 맞을 때만 값을 바꿉니다. |
| 낙관적 잠금 | 읽는 동안 다른 고객을 기다리게 하지 않고 쓸 때 버전이 달라졌는지 확인합니다. |

## 2. 구조

**그림 29-1. 물리 구조: 한 컴퓨터에서 두 고객의 요청 재현**

```mermaid
flowchart TB
    subgraph PC["독자 PC"]
    A["stock.py"] -->|"읽기 두 번 후 쓰기 두 번"| B[("메모리 SQLite · 재고 한 행")]
    end
```

**그림 29-2. 논리 구조: 예약을 허용할 조건**

```mermaid
flowchart LR
    R["내가 읽은 버전"] --> C{"현재 버전과 같고<br/>한 권 이상 남았나?"}
    C -->|"예"| W["수량 차감과 버전 증가"]
    C -->|"아니요"| S["변경 없이 종료"]
```

두 요청을 동시에 실행하면 매번 읽는 순서가 달라질 수 있습니다. 먼저 두 고객 모두 읽게 한 뒤 A, B 순으로 저장하면 문제가 생기는 순서를 매번 재현할 수 있습니다.

## 3. 동작 흐름

**그림 29-3. 동작 흐름: 둘 다 버전 0을 읽은 직후**

```mermaid
sequenceDiagram
    autonumber
    participant A as 고객 A
    participant D as 재고 장부
    participant B as 고객 B
    D-->>A: 1권, 버전 0
    D-->>B: 1권, 버전 0
    A->>D: 버전 0이면 1권 차감
    D-->>A: 성공, 버전 1
    B->>D: 버전 0이면 1권 차감
    D-->>B: 변경한 행 0개
```

각자 1에서 1을 빼면 둘 다 0을 얻습니다. 두 번째 쓰기가 0을 다시 써도 성공으로 세면 예약이 두 건 생깁니다. 조건을 하나의 UPDATE에 넣고 바뀐 행이 한 개일 때만 성공으로 셉니다.

## 4. 기능 한눈에

| 확인할 항목 | 읽는 방법 |
| --- | --- |
| `accepted`와 `left` | 성공한 예약 건수와 남은 책의 수입니다. 한 건이 한 권입니다. |
| `accounted` | 예약 건수와 잔량의 합입니다. 입고와 취소가 없으므로 시작 수량 1과 같아야 합니다. |
| `--guard` | 쓰기 조건에 `rev = ? AND units >= 1`을 추가합니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　마지막 한 권에 대한 두 구매 요청 → 성공한 주문 수와 남은 재고

1. **Skydive에 요청** “이 실습에서 ‘마지막 한 권에 대한 두 구매 요청’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 29-1. 마지막 숫자만 확인하면’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `accepted=2 left=0 version=2 accounted=2`인지 확인하세요. “**성공한 주문 수와 남은 재고**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 처음부터 두 권이라면 두 번째 요청은 통과할까요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 파일](../labs/stock.py)이 든 [저장소를 내려받아](../../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 최상위 폴더에서 Python 3.9 이상으로 실행합니다. 기본 실습에는 AWS 계정이 필요 없습니다. Windows에서는 `python3` 대신 `py -3`을 쓸 수 있습니다.

### LAB 29-1. 마지막 숫자만 확인하면

두 고객이 읽어 둔 숫자로 각각 계산해 덮어씁니다. 두 번째 쓰기까지 끝나면 버전은 얼마일까요?

```bash
python3 -B managed-cloud/aws-reliability/labs/stock.py
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
accepted=2 left=0 version=2 accounted=2
```

재고 0만 보면 자연스럽습니다. 하지만 버전이 두 번 바뀌었고 예약과 잔량의 합이 2입니다. 한 권이 부족합니다.

### LAB 29-2. 읽은 버전과 현재 버전 비교하기

입력과 실행 순서를 그대로 두고 쓰기 조건만 켭니다.

```bash
python3 -B managed-cloud/aws-reliability/labs/stock.py --guard
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
accepted=1 left=0 version=1 accounted=1
```

B가 보낸 버전 0은 이미 지난 버전입니다. B의 쓰기가 반영되지 않아 예약 1건과 남은 재고 0권의 합이 처음 수량과 일치합니다.

### DynamoDB Local에서도 확인하기

원본의 회원 정보 갱신을 서점 재고로 바꾼 [로컬 전용 코드](../labs/dynamo_local.py)는 `ConditionExpression`에 `#v = :seen AND #u >= :one`을 넣습니다. 성공하면 같은 요청에서 한 권을 빼고 버전을 올립니다. 두 번째 요청은 `ConditionalCheckFailedException`을 받습니다. [컨테이너 실행과 검증 결과](../labs/validation.md#dynamo-local)에서 직접 비교할 수 있습니다.

## 6. 제약사항과 주의점

| 제약 | 확인할 점 |
| --- | --- |
| 단일 품목 | 여러 품목 예약과 주문 생성까지 함께 확정하려면 쓰기 범위를 별도로 설계해야 합니다. |
| 충돌과 품절 | 두 권으로 시작해도 버전은 바뀝니다. 충돌이 났다면 현재 재고와 요청 처리 이력을 다시 확인합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 재고가 0인데 예약이 2건 | 마지막 기록만 확인함 | `accounted`가 최초 수량을 넘는지 봅니다. |
| 조건을 켜도 둘 다 성공 | 검사와 갱신을 분리함 | 조건이 저장문 안에 있고 행 개수로 성공을 판정하는지 봅니다. |

## 확인 문제

<details>
<summary>처음부터 두 권이라면 두 번째 요청은 통과할까요?</summary>
<p>같은 버전 0으로 쓰면 실패합니다. 새 버전을 읽으면 남은 한 권을 다시 신청할 수 있습니다.</p>
</details>

<details>
<summary>같은 주문을 다시 보낼 때도 버전만 보면 될까요?</summary>
<p>새 버전을 읽고 재전송하면 다시 차감될 수 있습니다. 별도의 주문별 처리 이력이 필요합니다.</p>
</details>

<details>
<summary>실습이 초과 판매를 발견하는 기준은 무엇인가요?</summary>
<p>예약 건수와 잔량을 더해 최초 재고와 비교합니다.</p>
</details>

예약까지 성공한 뒤 결제가 거절되면 어떤 기록을 바꿔야 할까요?

[실습 검증 기록](../labs/validation.md) · [← 28강](28-fair-queues.md) · [과정 안내](../README.md) · [30강 →](30-saga.md)
