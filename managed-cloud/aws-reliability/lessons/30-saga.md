# AWS 30. 결제가 거절됐는데 재고가 왜 돌아오지 않을까요?

[← 29강](29-stock.md) · [과정 안내](../README.md) · [31강 →](31-contract.md)

주문 42번에 마지막 한 권을 배정했습니다. 결제사가 거절을 알려 와서 책을 다시 진열했습니다. 잠시 뒤 같은 거절 알림이 또 왔습니다. 이번에도 한 권을 더하면 전산에는 두 권이 생깁니다.

[26강](26-outbox.md)은 사건을 빠뜨리지 않고 전달하는 문제를 다룹니다. 여기서는 이미 끝난 단계의 효과를 취소할 때 **복구를 한 번만 적용하는 조건**을 찾습니다.

[용어 사전](../glossary.md) · [AWS Samples 원본](https://github.com/aws-samples/saga-orchestration-netcore-blog/blob/2945d626eb17bbb2703a53e9cfd08e6bc344e228/README.md) · [MIT-0](https://github.com/aws-samples/saga-orchestration-netcore-blog/blob/2945d626eb17bbb2703a53e9cfd08e6bc344e228/LICENSE) · [AWS의 Saga 설계 지침](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/saga-orchestration.html)

## 1. 쉬운 말로 먼저

| 용어 | 이 사례에서의 뜻 |
| --- | --- |
| 사가(Saga) | 각 서비스가 작업을 따로 확정하고 이후 단계가 실패하면 앞 단계의 효과를 되돌리는 절차입니다. |
| 보상 작업 | 확보한 책을 판매 가능 재고로 돌려놓는 새 작업입니다. |
| 오케스트레이터 | 결과를 받아 다음 작업을 정하는 조정자입니다. 원본에서는 Step Functions가 맡습니다. |

## 2. 구조

**그림 30-1. 물리 구조: 한 장부에 기록하는 주문과 재고**

```mermaid
flowchart TB
    subgraph PC["독자 PC"]
    A["saga.py"] -->|"상태와 수량 기록"| B[("SQLite · orders와 inventory")]
    end
```

**그림 30-2. 논리 구조: 예약 상태를 벗어나는 두 경로**

```mermaid
flowchart LR
    H["held · 재고 확보"] -->|"승인"| P["paid · 판매 확정"]
    H -->|"거절"| R["released · 한 권 복원"]
    R -->|"동일 거절"| N["변경 없음"]
```

원본은 재고 갱신 단계에서 실패를 주입하고 보상 과정을 보여 줍니다. 이 실습에서는 결제 거절이 확정된 상황을 입력합니다. 로컬 SQLite 한 곳에 두 표를 두어 상태와 수량을 대조할 수 있습니다.

## 3. 동작 흐름

**그림 30-3. 동작 흐름: 거절 알림을 두 번 처리할 때**

```mermaid
sequenceDiagram
    autonumber
    participant O as 조정자
    participant D as 주문과 재고
    O->>D: 42번 예약
    D-->>O: held, 재고 0
    O->>D: 거절 확정 후 예약 해제
    D-->>O: released, 재고 1
    O->>D: 같은 주문의 예약 해제
    D-->>O: 바뀐 주문 0건, 재고 1
```

예약을 먼저 커밋합니다. 그다음 별도 트랜잭션에서 `id=42 AND state='held'`인 행만 바꿉니다. 거절로 바꾼 행이 있을 때만 같은 트랜잭션에서 재고를 올립니다. 재고 갱신 도중 오류가 나면 상태 변경도 취소해야 다음 실행에서 다시 시도할 수 있습니다.

## 4. 기능 한눈에

| 확인할 항목 | 읽는 방법 |
| --- | --- |
| `stock` | 처음 → 예약 직후 → 첫 결과 반영 후 → 중복 결과 반영 후 순서입니다. |
| `changed` | 각 알림에서 실제로 상태가 바뀐 주문 수입니다. |
| `state` | 판매 확정 또는 예약 해제로 마친 상태입니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　결제 거절 이후의 보상 처리 → 예약과 재고의 최종 상태

1. **Skydive에 요청** “이 실습에서 ‘결제 거절 이후의 보상 처리’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 30-1. 승인 결과가 두 번 왔을 때’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `stock 1 0 0 0`인지 확인하세요. “**예약과 재고의 최종 상태**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 왜 최초 예약을 롤백하지 않나요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 파일](../labs/saga.py)이 든 [저장소를 내려받아](../../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 최상위 폴더에서 Python 3.9 이상으로 실행합니다. 기본 실습에는 AWS 계정이 필요 없습니다. Windows에서는 `python3` 대신 `py -3`을 쓸 수 있습니다.

### LAB 30-1. 승인 결과가 두 번 왔을 때

승인 알림을 처리할 때 한 권을 또 빼야 할까요?

```bash
python3 -B managed-cloud/aws-reliability/labs/saga.py paid
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
stock 1 0 0 0
changed 1 0 state paid
```

예약 시점에 이미 재고를 차감했습니다. 승인 시에는 상태만 바뀌고 두 번째 승인에서는 바뀐 주문도 없습니다.

### LAB 30-2. 거절 결과가 두 번 왔을 때

첫 거절에서 복구한 수량과 두 번째 거절에서 바뀐 행 수를 읽어 보세요.

```bash
python3 -B managed-cloud/aws-reliability/labs/saga.py declined
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
stock 1 0 1 1
changed 1 0 state released
```

마지막 두 수량이 모두 1입니다. 두 번째 호출에서 `held` 상태의 42번 주문이 없기 때문에 추가로 복원하지 않습니다.

### 결제 응답이 아예 오지 않았다면

거절은 확정된 결과입니다. 응답이 끊기면 승인이 끝났을 가능성도 있습니다. 주문 42번을 확인 대기로 남기고 결제사의 거래 기록과 대조한 뒤 다음 단계를 결정합니다. 실제 환불 처리와 예약 해제도 서로 다른 작업입니다.

## 6. 제약사항과 주의점

| 제약 | 확인할 점 |
| --- | --- |
| 한 장부에 두 표 | 서로 다른 서비스의 커밋을 하나의 SQLite 트랜잭션으로 묶을 수는 없습니다. 각 서비스에서 작업 ID와 처리 결과를 보존해야 합니다. |
| 확정된 입력 두 종류 | 보상 작업 자체의 지연과 실패도 기록하고 재시도와 수동 확인 경로를 마련합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 마지막 재고가 2 | 중복 거절마다 수량 증가 | 두 번째 `changed`가 0인지 확인합니다. |
| 예약은 풀렸는데 재고가 0 | 상태만 먼저 확정함 | [실패 주입 테스트](../labs/test_samples.py)의 `test_compensation_rolls_back_together`를 봅니다. |

## 확인 문제

<details>
<summary>왜 최초 예약을 롤백하지 않나요?</summary>
<p>이미 확정한 작업이라 별도의 해제 작업을 기록합니다.</p>
</details>

<details>
<summary>결제 응답 시간 초과는 거절과 같을까요?</summary>
<p>결과가 불명확합니다. 결제 내역을 확인해야 합니다.</p>
</details>

<details>
<summary>다른 주문의 거절 알림은 어떻게 막나요?</summary>
<p>주문 번호와 현재 상태가 둘 다 일치할 때만 행을 바꿉니다.</p>
</details>

이번에는 주문 두 권 중 한 권만 취소한 사실을 배송팀에 전달해 봅니다.

[실습 검증 기록](../labs/validation.md) · [← 29강](29-stock.md) · [과정 안내](../README.md) · [31강 →](31-contract.md)
