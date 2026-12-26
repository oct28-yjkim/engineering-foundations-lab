# Bedrock 26a. 야간 요약을 돌렸는데 주문 한 건만 빠졌습니다

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**배치 추론** · 야간에 상담 메모를 묶어 요약합니다. 완료된 작업의 출력 순서가 입력과 다를 때 실패한 주문만 다시 찾습니다.

## 1. 쉬운 말로 먼저

- **JSONL** — 한 줄에 한 요청 객체를 넣는 파일
- **recordId** — 입력과 출력을 다시 연결하는 고유 키

## 2. 구조

**그림 26a-1. 물리 구조: S3 입력에서 S3 결과까지**

```mermaid
flowchart TB
    A["S3 입력"] --> B["배치 추론 작업"]
    B --> C["S3 결과"]
```

**그림 26a-2. 논리 구조: 모든 ID에 성공 결과가 있나?**

```mermaid
flowchart LR
    R{"모든 ID에 성공 결과가 있나?"} -->|예| Y["요약 게시"]
    R -->|아니요| N["실패와 누락 분리"]
```

## 3. 동작 흐름

**그림 26a-3. 동작 흐름: 입력 검증 · 작업 제출 · 결과 결합**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as 배치 추론 작업
    A->>A: 입력 검증
    A->>B: 작업 제출
    B-->>A: 처리 결과
    A->>A: 결과 결합
```

1. **입력 검증** — 지원 배치 모델과 레코드 수 제한을 확인하고 각 줄에 고유 recordId와 모델에 맞춘 modelInput을 넣습니다. S3 입력과 출력 접두사를 분리합니다.
2. **작업 제출** — `CreateModelInvocationJob`에 모델, S3 경로, 입력 읽기와 결과 쓰기 권한이 있는 서비스 역할을 넣습니다. 응답 jobArn으로 GetModelInvocationJob을 조회합니다.
3. **결과 결합** — 완료 후 출력의 modelOutput과 error를 나누고 원본 키와 대조합니다. 누락과 실패의 원인을 확인한 후 해당 건만 새 작업에 넣습니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `JSONL` · `CreateModelInvocationJob` · `GetModelInvocationJob` |
| 판단 기준 | 모든 ID에 성공 결과가 있나? |
| 조건을 충족하면 | 요약 게시 |
| 조건을 충족하지 않으면 | 실패와 누락 분리 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　입력과 출력의 주문 ID → 처리에서 누락된 주문

1. **Skydive에 요청** “이 실습에서 ‘입력과 출력의 주문 ID’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 26a-1. 결과 결합’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `missing ['B']`인지 확인하세요. “**처리에서 누락된 주문**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 입력 줄 번호를 연결 키로 써도 될까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 26a-1. 결과 결합

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
sent = {"A","B","C"}
result = {"C":"error", "A":"ok"}
print("missing", sorted(sent - result.keys()))
print("failed", [i for i, v in result.items() if v == "error"])
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
missing ['B']
failed ['C']
```

B는 출력에서 찾지 못했고 C는 오류가 돌아왔습니다. A까지 재처리하면 같은 요약을 두 번 저장할 수 있습니다.

</details>

### LAB 26a-2. 요청과 설정 읽기

첫 객체가 JSONL 한 줄입니다. 두 번째 요청의 입력과 출력 S3 경로가 서로 겹치지 않는지 확인합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 26a
```

<details markdown="1">
<summary>예시 펼치기 · JSONL, CreateModelInvocationJob, GetModelInvocationJob</summary>

**1. 예시 · JSONL**

```json
{
  "recordId": "B102",
  "modelInput": {
    "anthropic_version": "bedrock-2023-05-31",
    "max_tokens": 128,
    "messages": [
      {
        "role": "user",
        "content": "행사 도서 반품 기한은?"
      }
    ]
  }
}
```

**2. bedrock · CreateModelInvocationJob**

```json
{
  "jobName": "shop-batch",
  "roleArn": "arn:aws:iam::123456789012:role/ShopJob",
  "modelId": "REPLACE_MODEL_ID",
  "inputDataConfig": {
    "s3InputDataConfig": {
      "s3Uri": "s3://example-shop/input/"
    }
  },
  "outputDataConfig": {
    "s3OutputDataConfig": {
      "s3Uri": "s3://example-shop/outputs/"
    }
  }
}
```

**3. bedrock · GetModelInvocationJob**

```json
{
  "jobIdentifier": "arn:aws:bedrock:us-west-2:123456789012:model-invocation-job/012345678901"
}
```

</details>

## 6. 제약사항과 주의점

예시 세 건은 대사 연습용입니다. 실제 제출 최소 건수, 모델별 입력 형식과 암호화 권한을 확인하세요.

## 7. 문제 해결

**결과 디렉터리가 비어 있습니다.** 작업 상태와 실패 메시지, 역할의 S3 쓰기 권한을 확인합니다.

## 확인 문제

<details markdown="1">
<summary>입력 줄 번호를 연결 키로 써도 될까요?</summary>

출력 정렬을 가정하지 않고 고유 ID를 사용합니다.

</details>

[AWS 공식 문서 · 배치 추론](https://docs.aws.amazon.com/bedrock/latest/userguide/batch-inference.html) · [전체 지도](../README.md)

이전 글 [23 조직 단위 Guardrails 적용](23-org-guardrails.md) · 다음 글 [26b 비동기 단건 추론](26b-async.md)
