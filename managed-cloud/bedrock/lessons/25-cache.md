# Bedrock 25. 반복 질문이 몇 번 있어야 캐시 비용이 줄까요?

[21강](./21-grounding.md) ← [서점 상담 실습](../README.md#practice) → [37강](./37-tools.md)

매번 4,000토큰짜리 규정집을 읽고 마지막 한 줄의 질문만 바뀝니다. 캐시를 썼는데 첫 요청 비용이 더 커졌습니다. 같은 규정으로 한 번 더 물으면 손해를 만회할 수 있을까요?

**로컬 실습** · [결과 바로 보기](#result) · [기본 문제](../labs/basics.md#local-25) · [실습 환경](../environment.md)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 이번 주문에서 확인할 것 |
| --- | --- | --- |
| 공통 접두부 | 같은 책의 같은 쪽까지 | 본문과 순서가 같은 입력 앞부분 |
| 체크포인트 | 다시 펼칠 책갈피 | 어디까지 재사용할지 표시 |
| 캐시 적중 | 아직 펼쳐 둔 책 | 실제 읽기 토큰으로 확인 |

## 2. 구조

**그림 25-1. 물리 구조: 토큰을 세는 요청과 답을 얻는 요청**

```mermaid
flowchart TB
    A["서점 앱"] --> B["Bedrock Runtime · CountTokens"]
    A --> C["Converse · 지원 모델"]
    C --> D["응답의 usage"]
```

**그림 25-2. 논리 구조: 같은 규정에 다른 질문을 붙이는 순서**

```mermaid
flowchart LR
    R["공통 지침과 규정"] --> P["cachePoint"]
    P --> A["질문 1 · 반품 기한"]
    P --> B["질문 2 · 포장 조건"]
```

입력의 앞부분을 재사용해도 새 질문에 대한 답변은 다시 생성합니다. 주문 번호나 현재 시각이 지침 첫 줄에서 매번 바뀌면 그 뒤의 긴 규정까지 재사용하기 어렵습니다. 공통 부분과 고객별 부분을 나누되, 접근할 수 있는 규정의 범위는 먼저 정하세요.

## 3. 동작 흐름

**그림 25-3. 동작 흐름: 일반 입력과 캐시 사용량 비교**

```mermaid
sequenceDiagram
    autonumber
    participant A as 서점 앱
    participant M as 지원 모델
    A->>M: 규정집과 질문 1
    M-->>A: 첫 답변과 쓰기 토큰
    A->>M: 같은 규정집과 질문 2
    M-->>A: 새 답변과 읽기 토큰 확인
```

가상 단가로 1,000토큰당 일반 입력 10, 캐시 쓰기 15, 읽기 2를 가정합니다. 첫 요청 후 같은 4,000토큰을 n회 읽는다면 일반 입력은 `40 × (1 + n)`, 캐시는 `60 + 8 × n`입니다. 캐시를 쓰면 처음에 20을 더 내고, 한 번 읽을 때마다 32를 아낍니다. 두 방식에서 같다고 가정한 질문과 출력 비용은 뺐습니다.

## 4. 기능 한눈에

| 확인할 대상 | 필드 또는 함수 | 해석 |
| --- | --- | --- |
| 사전 계산 | `CountTokens` → `inputTokens` | 해당 모델에 보낼 입력의 길이 |
| 실제 쓰기 | `usage.cacheWriteInputTokens` | 캐시에 새로 쓴 토큰 |
| 실제 읽기 | `usage.cacheReadInputTokens` | 재사용한 토큰 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　캐시를 다시 읽은 횟수 → 저장 비용을 회수하는 시점

1. **Skydive에 요청** “이 실습에서 ‘캐시를 다시 읽은 횟수’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 25-1. 쓰고 끝난 날과 세 번 더 읽은 날’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `reads=0 plain=40 cached=60 saved=-20`인지 확인하세요. “**저장 비용을 회수하는 시점**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 한 번만 호출하면 얼마나 손해인가요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 25-1. 쓰고 끝난 날과 세 번 더 읽은 날

짧은 간격으로 같은 규정을 읽었다고 가정합니다. saved가 처음 양수가 되는 줄을 찾아보세요.

```bash
python3 -B managed-cloud/bedrock/labs/shop.py 25
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 Python 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
reads=0 plain=40 cached=60 saved=-20
reads=1 plain=80 cached=68 saved=12
reads=3 plain=160 cached=84 saved=76
```

두 번째 요청이 적중하면 누적 비용은 80에서 68로 내려갑니다. 마지막 줄의 reads=3은 최초 쓰기를 포함해 요청 네 건입니다. 캐시를 다시 써야 하면 그때마다 쓰기 비용을 더해야 합니다.

</details>

### LAB 25-2. CountTokens 요청 읽기

출력의 `input.converse.messages`에는 짧은 예제 질문만 있습니다. 앞선 4,000토큰은 계산을 위한 가정입니다. 실제 길이를 조사할 때는 대상 모델과 운영 요청에 넣을 메시지·시스템 지침·도구 정의를 맞추세요.

```bash
python3 -B managed-cloud/bedrock/labs/shop.py 25 --request
```

지원 모델에서 다음처럼 공통 지침 뒤에 체크포인트를 둘 수 있습니다. 이 조각은 추론용 Converse의 `system` 값입니다. CountTokens 결과만으로는 캐시 적중을 판별할 수 없습니다.

```python
def system_blocks(policy_book):
    return [{"text": policy_book}, {"cachePoint": {"type": "default"}}]
```

모델별 최소 길이와 유효 시간을 [캐싱 가이드](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html)에서 확인하세요. 두 번 호출했다면 [응답의 사용량](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_TokenUsage.html)과 [선택한 리전의 단가](https://aws.amazon.com/bedrock/pricing/)로 다시 계산합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 가상 단가 | 모델과 리전에 따라 요금이 다름 | 계산식에 실제 단가와 단위를 적용 |
| 전부 적중 가정 | 시간이 지나거나 접두부가 바뀔 수 있음 | 쓰기·읽기·캐시 밖의 입력과 출력을 따로 합산 |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
| --- | --- | --- |
| 읽기 토큰이 0 | 최소 길이 미달 또는 앞부분 변경 | 모델 요건, 두 요청의 순서, 만료 여부 대조 |
| 첫 호출부터 손해 | 쓰기 단가가 더 높은 예시 | 재사용이 얼마나 자주 일어나는지 집계 |

## 확인 문제

<details>
<summary>한 번만 호출하면 얼마나 손해인가요?</summary>
<p>가상 단위로 20입니다.</p>
</details>

<details>
<summary>읽기 세 번이면 총 몇 번 호출했나요?</summary>
<p>처음 쓰기 한 번까지 네 번입니다.</p>
</details>

<details>
<summary>CountTokens에서 적중 여부를 알 수 있나요?</summary>
<p>추론 응답의 사용량에서 실제 읽기 토큰을 확인합니다.</p>
</details>

[입력 토큰 계산](https://docs.aws.amazon.com/bedrock/latest/userguide/count-tokens.html)과 [완성된 답변의 재사용](../../../ai-agents/rag/lessons/50-cache.md)은 적용하는 단계가 다릅니다.

[용어 사전](../glossary.md) · [실습 코드](../labs/shop.py) · [검증 범위](../labs/validation.md) · [AWS 공식 문서](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html) · [37강](./37-tools.md)
