# Bedrock 27a. 분당 주문 수만 보고 용량을 살 수 있을까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Provisioned Throughput** · 평소에는 짧은 질문이 대부분이지만 행사 날에는 긴 규정집을 함께 보냅니다. 요청 수가 같아도 필요한 입력 처리량은 늘어납니다.

## 1. 쉬운 말로 먼저

- **모델 단위** — 모델별로 정해지는 처리 용량 단위
- **온디맨드** — 실제 사용량에 맞춰 쓰는 추론 방식

## 2. 구조

**그림 27a-1. 물리 구조: 분당 수요에서 지원 모델까지**

```mermaid
flowchart TB
    A["분당 수요"] --> B["Provisioned Throughput"]
    B --> C["지원 모델"]
```

**그림 27a-2. 논리 구조: 입력과 출력 요구량을 모두 충족하나?**

```mermaid
flowchart LR
    R{"입력과 출력 요구량을 모두 충족하나?"} -->|예| Y["비용 비교"]
    R -->|아니요| N["용량 다시 산정"]
```

## 3. 동작 흐름

**그림 27a-3. 동작 흐름: 수요 측정 · 필요량 계산 · 예약 전 비교**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Provisioned Throughput
    A->>A: 수요 측정
    A->>B: 필요량 계산
    B-->>A: 처리 결과
    A->>A: 예약 전 비교
```

1. **수요 측정** — 혼잡한 분의 입력과 출력 토큰을 따로 집계합니다. 지원 모델의 모델 단위당 처리량과 구매 조건을 확인합니다.
2. **필요량 계산** — 각 방향의 수요를 단위당 처리량으로 나누고 올림한 뒤 큰 값을 취합니다. 실제 모델 계약의 기준 시간과 단위를 일치시킵니다.
3. **예약 전 비교** — 예상 사용 시간에 단위당 가격을 곱해 온디맨드 예상액과 비교합니다. 기존 자원은 GetProvisionedModelThroughput의 상태와 modelUnits를 보고 준비된 ARN으로 호출합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `GetProvisionedModelThroughput` |
| 판단 기준 | 입력과 출력 요구량을 모두 충족하나? |
| 조건을 충족하면 | 비용 비교 |
| 조건을 충족하지 않으면 | 용량 다시 산정 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　요청당 토큰과 분당 주문량 → 필요한 처리 용량

1. **Skydive에 요청** “이 실습에서 ‘요청당 토큰과 분당 주문량’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 27a-1. 예약 전 비교’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `2`인지 확인하세요. “**필요한 처리 용량**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 두 방향의 필요량을 더하나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 27a-1. 예약 전 비교

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
from math import ceil
for incoming, outgoing in [(6000,1000),(18000,1000)]:
    print(max(ceil(incoming / 5000), ceil(outgoing / 800)))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
2
4
```

가상 단위당 입력 5천, 출력 800일 때 처음에는 둘 다 2단위가 필요합니다. 긴 규정이 붙으면 입력 때문에 4단위가 됩니다.

</details>

### LAB 27a-2. 요청과 설정 읽기

여기서는 구매를 실행하지 않고 기존 처리량 식별자로 상태를 읽는 형식만 확인합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 27a
```

<details markdown="1">
<summary>예시 펼치기 · GetProvisionedModelThroughput</summary>

**1. bedrock · GetProvisionedModelThroughput**

```json
{
  "provisionedModelId": "arn:aws:bedrock:us-west-2:123456789012:provisioned-model/012345678901"
}
```

</details>

## 6. 제약사항과 주의점

가상 처리량은 견적에 쓸 수 없습니다. 모델별 약정 기간, 유휴 비용과 해지 조건을 확인하세요.

## 7. 문제 해결

**예약했는데 온디맨드로 집계됩니다.** 앱이 기반 모델 ID와 구매한 처리량 ARN 중 어디로 요청했는지 확인합니다.

## 확인 문제

<details markdown="1">
<summary>두 방향의 필요량을 더하나요?</summary>

예시처럼 동시에 제공되는 용량이라면 두 요구를 만족하는 큰 쪽을 택합니다.

</details>

[AWS 공식 문서 · Provisioned Throughput](https://docs.aws.amazon.com/bedrock/latest/userguide/prov-throughput.html) · [전체 지도](../README.md)

이전 글 [26c 서비스 등급](26c-tiers.md) · 다음 글 [27b 지연 최적화 추론 · 미리보기](27b-latency.md)
