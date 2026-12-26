# Bedrock 33. 모범 답안보다 채점 규칙을 만들기 쉬운 경우는요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**지도 미세 조정과 강화 미세 조정** · 하나의 주문에 자연스러운 답변은 여러 개입니다. 하지만 잘못된 기한을 안내하거나 금액을 바꾸면 즉시 걸러낼 수 있습니다.

## 1. 쉬운 말로 먼저

- **지도 미세 조정** — 입력과 바람직한 출력 쌍으로 학습
- **강화 미세 조정** — 생성 결과를 채점한 보상으로 학습

## 2. 구조

**그림 33-1. 물리 구조: 분리한 학습 자료에서 독립 평가 세트까지**

```mermaid
flowchart TB
    A["분리한 학습 자료"] --> B["Bedrock 모델 맞춤화"]
    B --> C["독립 평가 세트"]
```

**그림 33-2. 논리 구조: 채점 규칙이 오답을 가려내나?**

```mermaid
flowchart LR
    R{"채점 규칙이 오답을 가려내나?"} -->|예| Y["보상 기반 방식 검토"]
    R -->|아니요| N["모범 답변과 기준 보완"]
```

## 3. 동작 흐름

**그림 33-3. 동작 흐름: 자료 분리 · 작업 구성 · 실패 비교**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Bedrock 모델 맞춤화
    A->>A: 자료 분리
    A->>B: 작업 구성
    B-->>A: 처리 결과
    A->>A: 실패 비교
```

1. **자료 분리** — 기한과 예외 근거가 담긴 주문을 고객별로 나눕니다. 지도 방식은 검수한 입력과 답변 쌍을 대상 모델 양식으로 S3에 준비합니다.
2. **작업 구성** — 모델 맞춤화에서 지원 기반 모델과 방식을 선택합니다. 강화 방식은 질문과 채점에 필요한 기준을 준비하고 보상 함수가 빈 답·오답·무단 변경을 낮게 채점하는지 먼저 시험합니다.
3. **실패 비교** — 역할과 입력·출력 위치를 확인하고 작업 ID로 상태를 추적합니다. 새 주문으로 기존 모델, 지도 후보, 강화 후보의 기한 오류와 부당한 승인을 비교합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `ListModelCustomizationJobs` · `GetModelCustomizationJob` |
| 판단 기준 | 채점 규칙이 오답을 가려내나? |
| 조건을 충족하면 | 보상 기반 방식 검토 |
| 조건을 충족하지 않으면 | 모범 답변과 기준 보완 |

보상 함수의 실제 연결 방식은 [강화 미세 조정 가이드](https://docs.aws.amazon.com/bedrock/latest/userguide/reinforcement-fine-tuning.html)를 확인하세요.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　채점 규칙과 후보 답안 → 규칙이 잡아낸 오류

1. **Skydive에 요청** “이 실습에서 ‘채점 규칙과 후보 답안’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 33-1. 실패 비교’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `(3, False) 1`인지 확인하세요. “**규칙이 잡아낸 오류**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 모범 답변이 충분하고 표현도 통일하려면요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 33-1. 실패 비교

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
def reward(days, changed):
    return int(days == 3 and not changed)
for answer in [(3,False),(7,False),(3,True)]:
    print(answer, reward(*answer))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
(3, False) 1
(7, False) 0
(3, True) 0
```

기한만 검사하면 세 번째 답도 보상받습니다. 금액 변경은 모델의 자기 보고 대신 실제 실행 기록에서 검사하세요.

</details>

### LAB 33-2. 요청과 설정 읽기

작업 목록에서 실험 이름을 찾고 세부 상태를 읽습니다. 실제 작업이 반환한 jobArn을 두 번째 입력에 넣으세요.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 33
```

<details markdown="1">
<summary>예시 펼치기 · ListModelCustomizationJobs, GetModelCustomizationJob</summary>

**1. bedrock · ListModelCustomizationJobs**

```json
{
  "nameContains": "shop"
}
```

**2. bedrock · GetModelCustomizationJob**

```json
{
  "jobIdentifier": "arn:aws:bedrock:us-west-2:123456789012:model-customization-job/amazon.example-v1/012345678901"
}
```

</details>

## 6. 제약사항과 주의점

함수는 보상 설계 검산용입니다. 학습용 데이터 규격과 지원 모델은 방식별로 확인합니다. 최신 규정은 별도 검색으로 공급합니다.

## 7. 문제 해결

**보상은 오르는데 상담 품질이 낮아집니다.** 무조건 같은 숫자를 내는 답과 전부 거절하는 답을 반례에 추가하세요.

## 확인 문제

<details markdown="1">
<summary>모범 답변이 충분하고 표현도 통일하려면요?</summary>

지도 미세 조정을 먼저 비교할 수 있습니다.

</details>

[AWS 공식 문서 · 지도 미세 조정과 강화 미세 조정](https://docs.aws.amazon.com/bedrock/latest/userguide/custom-models.html) · [전체 지도](../README.md)

이전 글 [32 임베딩 모델 직접 호출](32-embeddings.md) · 다음 글 [34 모델 증류](34-distill.md)
