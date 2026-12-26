# Bedrock 26c. 낮 상담과 밤 요약에 같은 등급을 써야 할까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**서비스 등급** · 사람이 기다리는 상담과 다음 날까지 끝내면 되는 정리 작업이 같은 호출 한도를 사용하고 있습니다.

## 1. 쉬운 말로 먼저

- **Standard와 Priority** — 기본 처리와 우선 처리 선택지
- **Flex와 Reserved** — 여유 있는 작업용 등급과 별도 예약 용량

## 2. 구조

**그림 26c-1. 물리 구조: 상담과 야간 작업에서 모델 처리 용량까지**

```mermaid
flowchart TB
    A["상담과 야간 작업"] --> B["Bedrock Runtime"]
    B --> C["모델 처리 용량"]
```

**그림 26c-2. 논리 구조: 일반 호출 여유가 충분한가?**

```mermaid
flowchart LR
    R{"일반 호출 여유가 충분한가?"} -->|예| Y["계획대로 전송"]
    R -->|아니요| N["야간 요청 지연"]
```

## 3. 동작 흐름

**그림 26c-3. 동작 흐름: 시간 목표 지정 · 등급 비교 · 실제 사용 집계**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Bedrock Runtime
    A->>A: 시간 목표 지정
    A->>B: 등급 비교
    B-->>A: 처리 결과
    A->>A: 실제 사용 집계
```

1. **시간 목표 지정** — 상담은 상위 지연 시간과 오류율을, 야간 작업은 마감 전 성공 건수를 기준으로 둡니다. 모델과 리전의 등급 지원을 확인합니다.
2. **등급 비교** — Converse의 `serviceTier.type`에서 기본 등급은 default로 보냅니다. priority와 flex도 같은 표본으로 비교합니다. reserved는 별도 예약 조건을 먼저 확인합니다.
3. **실제 사용 집계** — 응답의 적용 등급과 사용량을 기록합니다. priority, default, flex가 공유하는 온디맨드 한도에 야간 작업도 포함합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `Converse` |
| 판단 기준 | 일반 호출 여유가 충분한가? |
| 조건을 충족하면 | 계획대로 전송 |
| 조건을 충족하지 않으면 | 야간 요청 지연 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　요청한 등급과 실제 사용 등급 → 요금 계산에 포함할 호출 수

1. **Skydive에 요청** “이 실습에서 ‘요청한 등급과 실제 사용 등급’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 26c-1. 실제 사용 집계’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `10 0`인지 확인하세요. “**요금 계산에 포함할 호출 수**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** Flex가 배치 파일을 만들어 주나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 26c-1. 실제 사용 집계

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
limit, interactive = 100, 78
for night in [10, 30]:
    print(night, max(0, interactive + night - limit))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
10 0
30 8
```

가상 한도에서 밤 작업 30단위를 한꺼번에 넣으면 8단위가 넘칩니다. 등급을 바꿔도 공유 한도가 늘어나지는 않습니다.

</details>

### LAB 26c-2. 요청과 설정 읽기

네 요청의 serviceTier.type을 비교하세요. 콘솔에서 Standard로 부르는 등급을 이 SDK에서는 default로 지정합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 26c
```

<details markdown="1">
<summary>예시 펼치기 · Converse</summary>

**1. bedrock-runtime · Converse**

```json
{
  "modelId": "REPLACE_MODEL_ID",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "text": "행사 도서 반품 기한을 확인해 주세요."
        }
      ]
    }
  ],
  "serviceTier": {
    "type": "default"
  }
}
```

**2. bedrock-runtime · Converse**

```json
{
  "modelId": "REPLACE_MODEL_ID",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "text": "행사 도서 반품 기한을 확인해 주세요."
        }
      ]
    }
  ],
  "serviceTier": {
    "type": "priority"
  }
}
```

**3. bedrock-runtime · Converse**

```json
{
  "modelId": "REPLACE_MODEL_ID",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "text": "행사 도서 반품 기한을 확인해 주세요."
        }
      ]
    }
  ],
  "serviceTier": {
    "type": "flex"
  }
}
```

**4. bedrock-runtime · Converse**

```json
{
  "modelId": "REPLACE_MODEL_ID",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "text": "행사 도서 반품 기한을 확인해 주세요."
        }
      ]
    }
  ],
  "serviceTier": {
    "type": "reserved"
  }
}
```

</details>

## 6. 제약사항과 주의점

예약 용량은 별도의 약정과 비용이 따릅니다. 실제 한도는 대상 모델과 리전의 단위로 환산해야 합니다.

## 7. 문제 해결

**우선 등급인데 제한 오류가 납니다.** 다른 등급을 합친 토큰 사용량과 호출 횟수를 봅니다.

## 확인 문제

<details markdown="1">
<summary>Flex가 배치 파일을 만들어 주나요?</summary>

서비스 등급 지정과 S3 기반 배치 제출은 별도 절차입니다.

</details>

[AWS 공식 문서 · 서비스 등급](https://docs.aws.amazon.com/bedrock/latest/userguide/service-tiers-inference.html) · [전체 지도](../README.md)

이전 글 [26b 비동기 단건 추론](26b-async.md) · 다음 글 [27a Provisioned Throughput](27a-throughput.md)
