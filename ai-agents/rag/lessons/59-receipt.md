# RAG 59. 영수증과 반품 규정을 함께 읽고 환불액을 설명할 수 있을까요?

[← 58편](58-code.md) · [RAG 60편 목차](../README.md) · [60편 →](60-finale.md)

주문 B17의 환불을 묻자 검색기가 다른 주문 B71의 영수증을 가져왔습니다. 두 주문 모두 같은 책이고 금액도 맞습니다. 어디에서 멈춰야 할까요?

A customer asks about order B17. Retrieval returns a valid receipt for B71. Both orders contain the same book and amount. Where should the answer stop?

**12부 · 영수증과 규정 결합 / Linking receipts to policy** · [실습 결과 바로 보기](#rag-results) · [Results](#rag-results)

## 1. 검산과 근거 연결 / Arithmetic and attribution { #1-쉬운-말로-먼저 }

[AI 엔지니어링 09강](../../ai-engineering/lessons/09-receipt.md)에서 영수증의 수량과 단가를 검산합니다. 여기서는 검산을 마친 영수증만 입력으로 받습니다. 반품 가능 여부를 뒷받침하는 규정과 환불액을 뒷받침하는 주문을 구분합니다.

[AI Engineering 09](../../ai-engineering/lessons/09-receipt.md) covers receipt arithmetic. Here, each receipt has already passed that check. The policy supports eligibility. The order supports the amount.

## 2. 구조 / Evidence

**그림 59-1. 물리 구조: 대조에 필요한 입력 / Components**

```mermaid
flowchart LR
    A["주문 / Order"] --> B["대조 / Match"]
    C["영수증 / Receipt"] --> B
    D["규정 / Policy"] --> B
```

**그림 59-2. 논리 구조: 주문과 조항의 일치 여부 / Decision**

```mermaid
flowchart LR
    A["같은 주문? / Same ID?"] -->|Yes| B["조항 적용? / Eligible?"]
    A -->|No| C["보류 / Hold"]
    B -->|No| C
    B -->|Yes| D["금액과 조항 / Amount and clause"]
```

## 3. 동작 흐름 / Flow

이 예제의 가상 조항 R7은 구매 후 7일까지 전액 환불을 허용합니다. 날짜는 주문 기록에서 읽습니다. 주문이 다르면 조항을 평가하기 전에 멈춥니다.

The fictional R7 clause allows a full refund through day seven. The order provides its age. A mismatched receipt stops the check before any policy decision.

**그림 59-3. 동작 흐름: 근거가 없는 경우 보류 / Request sequence**

```mermaid
sequenceDiagram
    participant A as 상담 / Agent
    participant B as 확인 / Check
    A->>B: 주문과 영수증 / Order and receipt
    B->>B: 주문 번호와 기한 / ID and age
    B->>A: 근거 또는 보류 사유 / Evidence or reason
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 실습하기 / Guided exercise</summary>

**실습 목표**　어느 근거가 빠졌는지 설명합니다.

**Goal**　Identify the missing evidence.

1. **Skydive에 요청** “두 주문의 합계가 같을 때 확인할 필드를 물어봐 줘.”<br>**Ask Skydive** “Which field should I check if the totals match?”
2. **직접 실습** 첫 입력의 주문 번호만 바꾸세요.<br>**Try it** Change only the receipt ID in the first example.
3. **결과 확인** 8일째인 주문은 왜 그대로 보류되는지 설명하세요.<br>**Check** Explain why the eight-day-old order still fails the check.

[Skydive 사용법 / Guide](../../../foundations/preparation.md#skydive)

</details>

[실행 방법 / Run](../README.md#run) · Python 3.9+

```bash
python3 - <<'PY'
def explain(order_id, age_days, receipt, policy):
    receipt_order, verified_amount = receipt
    if order_id != receipt_order:
        return "hold/order"
    if not policy or not 0 <= age_days <= policy["days"]:
        return "hold/policy"
    return f"{order_id} {verified_amount:,} KRW ({policy['id']})"

rule = {"id": "R7", "days": 7}
for age, receipt_id in [(7, "B71"), (8, "B17"), (7, "B17")]:
    print(explain("B17", age, (receipt_id, 24000), rule))
assert explain("B17", 7, ("B17", 24000), None) == "hold/policy"
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과 / Output</summary>

<!-- lab: expect match=exact -->
```text
hold/order
hold/policy
B17 24,000 KRW (R7)
```

</details>

## 5. 제약과 점검 방법 / Limits

전액 환불 설명만 다룹니다. 부분 환불이나 쿠폰 배분은 별도 근거가 필요합니다. 이 코드는 결제를 취소하지 않습니다.

This exercise explains a full refund. Partial returns and coupons require more evidence. The code issues no payment.

## 확인 문제 / Check

<details markdown="1">
<summary>R7을 찾지 못하면 0원을 안내해도 될까요? / Does a missing rule mean zero?</summary>

근거를 찾지 못했다는 사실만 확인했습니다. 다른 조항이 적용되는지 확인할 때까지 금액 안내를 보류합니다.

We only know that the rule is missing. Hold the amount until you can check for another applicable clause.

</details>

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>세 답변의 근거 / Evidence for each response</summary>

| 조건 / Case | 결과 / Output | 근거 / Evidence |
| --- | --- | --- |
| B71 | `hold/order` | 다른 주문 / Wrong order |
| B17 · 8일 / Day 8 | `hold/policy` | R7 기한 경과 / Outside R7 |
| B17 · 7일 / Day 7 | `B17 24,000 KRW (R7)` | 같은 주문과 유효한 조항 / Matching order and valid rule |

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 58편](58-code.md) · [RAG 60편 목차](../README.md) · [60편 →](60-finale.md)
