# Bedrock 26b. 영상 생성 요청이 접수되면 파일도 준비된 걸까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**비동기 단건 추론** · 서점 공지용 영상을 한 건 생성합니다. 접수 직후 내려받기 버튼을 열면 아직 결과가 없을 수 있습니다.

## 1. 쉬운 말로 먼저

- **비동기 호출** — 작업 식별자를 먼저 받고 나중에 결과를 읽는 방식
- **invocationArn** — 한 번 제출한 작업의 조회 키

## 2. 구조

**그림 26b-1. 물리 구조: 서점 앱에서 결과 버킷까지**

```mermaid
flowchart TB
    A["서점 앱"] --> B["StartAsyncInvoke"]
    B --> C["결과 버킷"]
```

**그림 26b-2. 논리 구조: 완료했고 결과도 있나?**

```mermaid
flowchart LR
    R{"완료했고 결과도 있나?"} -->|예| Y["다운로드 허용"]
    R -->|아니요| N["상태 확인"]
```

## 3. 동작 흐름

**그림 26b-3. 동작 흐름: 지원 모델 검토 · 접수 기록 · 완료 확인**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as StartAsyncInvoke
    A->>A: 지원 모델 검토
    A->>B: 접수 기록
    B-->>A: 처리 결과
    A->>A: 완료 확인
```

1. **지원 모델 검토** — 비동기 생성을 지원하는 모델과 리전을 고릅니다. Nova Reel 형식의 예시는 입력 문구와 영상 길이, 해상도, S3 출력 위치를 지정합니다.
2. **접수 기록** — StartAsyncInvoke 응답의 invocationArn을 게시물 키에 연결합니다. 응답을 받지 못하면 기존 요청의 멱등 키를 유지합니다.
3. **완료 확인** — GetAsyncInvoke를 제한된 간격으로 조회합니다. 완료 시 S3 위치를 확인하고 실패하면 failureMessage를 남깁니다. 실패 후 무한 재제출을 막습니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `StartAsyncInvoke` · `GetAsyncInvoke` |
| 판단 기준 | 완료했고 결과도 있나? |
| 조건을 충족하면 | 다운로드 허용 |
| 조건을 충족하지 않으면 | 상태 확인 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　비동기 작업 상태 → 결과 파일을 사용할 수 있는 시점

1. **Skydive에 요청** “이 실습에서 ‘비동기 작업 상태’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 26b-1. 완료 확인’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `InProgress False`인지 확인하세요. “**결과 파일을 사용할 수 있는 시점**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 동시에 여러 레코드를 제출하는 작업도 같은 API인가요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 26b-1. 완료 확인

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
for state, exists in [("InProgress",False), ("Completed",False), ("Completed",True)]:
    print(state, state == "Completed" and exists)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
InProgress False
Completed False
Completed True
```

마지막 경우에만 다운로드를 허용합니다. 완료인데 파일이 없다면 생성 작업을 다시 내기 전에 권한과 실제 접두사를 조사합니다.

</details>

### LAB 26b-2. 요청과 설정 읽기

첫 요청의 clientRequestToken은 재시도용이고 두 번째 요청의 invocationArn은 상태 조회용입니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 26b
```

<details markdown="1">
<summary>예시 펼치기 · StartAsyncInvoke, GetAsyncInvoke</summary>

**1. bedrock-runtime · StartAsyncInvoke**

```json
{
  "clientRequestToken": "11111111-2222-4333-8444-555555555555",
  "modelId": "amazon.nova-reel-v1:0",
  "modelInput": {
    "taskType": "TEXT_VIDEO",
    "textToVideoParams": {
      "text": "A quiet bookshop in soft morning light"
    },
    "videoGenerationConfig": {
      "durationSeconds": 6,
      "fps": 24,
      "dimension": "1280x720",
      "seed": 17
    }
  },
  "outputDataConfig": {
    "s3OutputDataConfig": {
      "s3Uri": "s3://example-shop/outputs/"
    }
  }
}
```

**2. bedrock-runtime · GetAsyncInvoke**

```json
{
  "invocationArn": "arn:aws:bedrock:us-west-2:123456789012:async-invoke/012345678901"
}
```

</details>

## 6. 제약사항과 주의점

예제는 영상 생성과 비용이 발생하지 않는 상태 검사입니다. 실제 출력 버킷에 보존 기한과 접근 제한을 둡니다.

## 7. 문제 해결

**작업이 중복 생성됐습니다.** 화면 재시도 시 원래의 clientRequestToken과 접수 ARN을 재사용했는지 확인합니다.

## 확인 문제

<details markdown="1">
<summary>동시에 여러 레코드를 제출하는 작업도 같은 API인가요?</summary>

여러 입력을 묶는 경우 배치 작업의 지원 모델을 따로 살펴봅니다.

</details>

[AWS 공식 문서 · 비동기 단건 추론](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_StartAsyncInvoke.html) · [전체 지도](../README.md)

이전 글 [26a 배치 추론](26a-batch.md) · 다음 글 [26c 서비스 등급](26c-tiers.md)
