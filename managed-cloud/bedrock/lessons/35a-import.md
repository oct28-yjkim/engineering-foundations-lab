# Bedrock 35a. 외부 학습 모델의 파일을 옮기면 바로 호출할 수 있을까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Custom Model Import** · 팀이 만든 상담 모델을 S3에 올렸지만 토크나이저가 다른 버전입니다. 작업 상태와 실제 추론 결과를 나눠 검사합니다.

## 1. 쉬운 말로 먼저

- **모델 아티팩트** — 가중치와 설정, 토크나이저 등 실행에 필요한 파일
- **가져오기 작업** — 지원 형식의 모델을 Bedrock 리소스로 등록하는 절차

## 2. 구조

**그림 35a-1. 물리 구조: S3 모델 폴더에서 가져온 모델까지**

```mermaid
flowchart TB
    A["S3 모델 폴더"] --> B["Custom Model Import"]
    B --> C["가져온 모델"]
```

**그림 35a-2. 논리 구조: 파일과 형식이 모두 맞나?**

```mermaid
flowchart LR
    R{"파일과 형식이 모두 맞나?"} -->|예| Y["등록 후 예제 비교"]
    R -->|아니요| N["원본 패키지 점검"]
```

## 3. 동작 흐름

**그림 35a-3. 동작 흐름: 호환 조건 확인 · 가져오기 추적 · 추론 확인**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Custom Model Import
    A->>A: 호환 조건 확인
    A->>B: 가져오기 추적
    B-->>A: 처리 결과
    A->>A: 추론 확인
```

1. **호환 조건 확인** — 지원 아키텍처와 크기, 파일 형식, 사용 권리를 확인합니다. 같은 학습 결과에서 나온 설정과 가중치 조각, 토크나이저를 전용 접두사에 둡니다.
2. **가져오기 추적** — CreateModelImportJob에 작업명, 모델명, S3 위치와 읽기 역할을 넣습니다. GetModelImportJob으로 상태와 failureMessage를 확인합니다.
3. **추론 확인** — 성공 시 importedModelArn으로 리소스를 확인합니다. 지원 호출 방식으로 짧은 한국어 입력을 보내 원본 환경의 토큰 처리와 종료 결과를 비교합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `CreateModelImportJob` · `GetModelImportJob` |
| 판단 기준 | 파일과 형식이 모두 맞나? |
| 조건을 충족하면 | 등록 후 예제 비교 |
| 조건을 충족하지 않으면 | 원본 패키지 점검 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　외부 모델의 파일 구성 → 호출에 필요한 누락 항목

1. **Skydive에 요청** “이 실습에서 ‘외부 모델의 파일 구성’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 35a-1. 추론 확인’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `['tokenizer']`인지 확인하세요. “**호출에 필요한 누락 항목**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 작업 ARN으로 추론하나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 35a-1. 추론 확인

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
manifest = {"config":"v2","weights":"v2","tokenizer":"v1"}
print([k for k,v in manifest.items() if v != "v2"])
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
['tokenizer']
```

파일이 모두 있어도 서로 다른 버전입니다. 실제 패키지에서는 배포 명세와 파일별 체크섬을 확인합니다.

</details>

### LAB 35a-2. 요청과 설정 읽기

가져올 파일의 접두사와 읽기 역할을 확인합니다. 추론 모델 ARN은 작업이 끝난 뒤 얻습니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 35a
```

<details markdown="1">
<summary>예시 펼치기 · CreateModelImportJob, GetModelImportJob</summary>

**1. bedrock · CreateModelImportJob**

```json
{
  "jobName": "shop-import",
  "importedModelName": "shop-model",
  "roleArn": "arn:aws:iam::123456789012:role/ShopImport",
  "modelDataSource": {
    "s3DataSource": {
      "s3Uri": "s3://example-shop/model/"
    }
  }
}
```

**2. bedrock · GetModelImportJob**

```json
{
  "jobIdentifier": "arn:aws:bedrock:us-west-2:123456789012:model-import-job/012345678901"
}
```

</details>

## 6. 제약사항과 주의점

모든 모델 형식을 지원하지는 않습니다. 입력 암호화 키와 서비스 역할의 읽기 권한, 추론 비용을 각각 점검합니다.

## 7. 문제 해결

**작업은 성공했지만 문장이 깨집니다.** 토크나이저, 채팅 템플릿과 특수 토큰 설정을 원본과 대조합니다.

## 확인 문제

<details markdown="1">
<summary>작업 ARN으로 추론하나요?</summary>

가져오기 결과의 모델 식별자를 확인합니다.

</details>

[AWS 공식 문서 · Custom Model Import](https://docs.aws.amazon.com/bedrock/latest/userguide/model-customization-import-model.html) · [전체 지도](../README.md)

이전 글 [34 모델 증류](34-distill.md) · 다음 글 [35b Bedrock Marketplace](35b-marketplace.md)
