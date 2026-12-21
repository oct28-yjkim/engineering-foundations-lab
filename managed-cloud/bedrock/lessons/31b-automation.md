# Bedrock 31b. 영수증 100장을 같은 열로 정리하려면요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Bedrock Data Automation** · 매장마다 결제액 표기가 다릅니다. 한 파일에서 정답을 얻는 것과 매일 같은 필드로 모으는 작업을 구분합니다.

## 1. 쉬운 말로 먼저

- **Blueprint** — 추출할 항목의 이름과 자료형을 정한 규격
- **프로젝트** — 표준 처리와 사용자 지정 출력 설정을 묶는 단위

## 2. 구조

**그림 31b-1. 물리 구조: S3 문서에서 구조화 결과까지**

```mermaid
flowchart TB
    A["S3 문서"] --> B["Bedrock Data Automation"]
    B --> C["구조화 결과"]
```

**그림 31b-2. 논리 구조: 필수 필드가 있고 원장과 맞나?**

```mermaid
flowchart LR
    R{"필수 필드가 있고 원장과 맞나?"} -->|예| Y["정산표 후보"]
    R -->|아니요| N["검수 대기"]
```

## 3. 동작 흐름

**그림 31b-3. 동작 흐름: 출력 설계 · 비동기 실행 · 결과 검수**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Bedrock Data Automation
    A->>A: 출력 설계
    A->>B: 비동기 실행
    B-->>A: 처리 결과
    A->>A: 결과 검수
```

1. **출력 설계** — 표준 출력의 문서 내용과 사용자 지정 필드를 비교합니다. Blueprint에 주문 ID, 결제액, 통화를 정의하고 서로 다른 매장 양식으로 시험합니다.
2. **비동기 실행** — 프로젝트에 규격을 연결하고 InvokeDataAutomationAsync에 입력 파일, 별도 출력 경로, 프로젝트와 지원 프로필 ARN을 지정합니다. 반환된 invocationArn을 원본 키와 함께 기록합니다.
3. **결과 검수** — GetDataAutomationStatus에서 처리 상태를 확인하고 완료된 S3 결과만 읽습니다. 추출 실패, 필수값 누락과 금액 불일치를 다른 대기열로 보냅니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `InvokeDataAutomationAsync` · `GetDataAutomationStatus` |
| 판단 기준 | 필수 필드가 있고 원장과 맞나? |
| 조건을 충족하면 | 정산표 후보 |
| 조건을 충족하지 않으면 | 검수 대기 |

[Data Automation API 사용법](https://docs.aws.amazon.com/bedrock/latest/userguide/bda-using-api.html)에서 프로젝트와 프로필을 구분해 보세요. 예시 규격의 id와 won은 서점 앱에서 정규화한 이름입니다.

## 5. LAB

### LAB 31b-1. 결과 검수

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
ledger = {"B-102":16000}
for doc in [{"id":"B-102","won":16000},{"id":"B-102"},{"id":"B-102","won":20000}]:
    print("missing" if "won" not in doc else "ok" if ledger.get(doc["id"]) == doc["won"] else "review")
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
ok
missing
review
```

같은 주문에서 필드가 비어 있는 경우는 출력 규격을, 값이 다른 경우는 원문 위치와 할인 계산을 먼저 확인합니다.

</details>

### LAB 31b-2. 요청과 설정 읽기

원본과 출력 S3 주소, 프로젝트와 프로필의 ARN을 구분하고 처리 상태는 invocationArn으로 조회하세요.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 31b
```

<details markdown="1">
<summary>예시 펼치기 · InvokeDataAutomationAsync, GetDataAutomationStatus</summary>

**1. bedrock-data-automation-runtime · InvokeDataAutomationAsync**

```json
{
  "inputConfiguration": {
    "s3Uri": "s3://example-shop/input/receipt.pdf"
  },
  "outputConfiguration": {
    "s3Uri": "s3://example-shop/output/"
  },
  "dataAutomationConfiguration": {
    "dataAutomationProjectArn": "arn:aws:bedrock:us-west-2:123456789012:data-automation-project/012345678901",
    "stage": "LIVE"
  },
  "dataAutomationProfileArn": "arn:aws:bedrock:us-west-2:123456789012:data-automation-profile/us.data-automation-v1"
}
```

**2. bedrock-data-automation-runtime · GetDataAutomationStatus**

```json
{
  "invocationArn": "arn:aws:bedrock:us-west-2:123456789012:data-automation-invocation/012345678901"
}
```

</details>

## 6. 제약사항과 주의점

추출한 결과를 곧바로 정산에 쓰지 않습니다. 빈 양식과 손상 문서를 시험하고 S3 결과에 접근 기한을 둡니다.

## 7. 문제 해결

**작업은 끝났지만 원하는 열이 없습니다.** 프로젝트 단계와 적용한 Blueprint 버전, 읽고 있는 결과 파일을 대조합니다.

## 확인 문제

<details markdown="1">
<summary>정해진 필드가 필요 없으면요?</summary>

표준 출력으로 충분한지 먼저 확인합니다.

</details>

[AWS 공식 문서 · Bedrock Data Automation](https://docs.aws.amazon.com/bedrock/latest/userguide/bda.html) · [전체 지도](../README.md)

이전 글 [31a 멀티모달 입력](31a-multimodal.md) · 다음 글 [32 임베딩 모델 직접 호출](32-embeddings.md)
