# Bedrock 29a. 상담 앱의 별칭은 어떤 Bedrock 모델로 이어질까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**LiteLLM과 Bedrock 연결** · 앱은 shop-help라고 요청합니다. 운영자는 프록시에서 실제 모델을 교체했습니다. 장애 시 고객에게 보낸 응답이 어느 모델에서 왔는지 추적합니다.

## 1. 쉬운 말로 먼저

- **별칭** — 앱이 고정해 호출하는 이름
- **공급자 경로** — LiteLLM이 요청을 전송할 백엔드와 모델

## 2. 구조

**그림 29a-1. 물리 구조: 서점 앱에서 Bedrock Runtime까지**

```mermaid
flowchart TB
    A["서점 앱"] --> B["LiteLLM Proxy"]
    B --> C["Bedrock Runtime"]
```

**그림 29a-2. 논리 구조: 승인된 경로이고 예산 안인가?**

```mermaid
flowchart LR
    R{"승인된 경로이고 예산 안인가?"} -->|예| Y["테스트 호출"]
    R -->|아니요| N["경로 점검"]
```

## 3. 동작 흐름

**그림 29a-3. 동작 흐름: 매핑 설정 · 호출 추적 · 실패 시험**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as LiteLLM Proxy
    A->>A: 매핑 설정
    A->>B: 호출 추적
    B-->>A: 처리 결과
    A->>A: 실패 시험
```

1. **매핑 설정** — LiteLLM의 model_list에서 model_name을 shop-help로 두고 litellm_params.model에 bedrock/ 접두사와 실제 모델 또는 프로필 ID를 지정합니다. 실행 역할과 리전을 확인합니다.
2. **호출 추적** — 프록시를 지정한 앱에서 같은 별칭으로 가상 질문을 보냅니다. 프록시 요청 ID와 대상 리전의 호출 지표, 입력·출력 사용량을 함께 봅니다.
3. **실패 시험** — 시험용 주 경로를 사용할 수 없을 때 허용한 대체 대상만 선택하는지 검사합니다. 재시도 횟수와 비용 한도를 제한하고 자격 오류를 무조건 재시도하지 않습니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `LiteLLM` |
| 판단 기준 | 승인된 경로이고 예산 안인가? |
| 조건을 충족하면 | 테스트 호출 |
| 조건을 충족하지 않으면 | 경로 점검 |

JSON 예시의 키를 [LiteLLM Bedrock 설정](https://docs.litellm.ai/docs/providers/bedrock)에 맞춰 YAML로 옮길 수 있습니다. [AWS 20강](../../aws/lessons/20-bedrock-sagemaker.md)에서 직접 호출이 되는지 먼저 확인하면 프록시와 AWS 중 어느 단계에서 실패했는지 좁힐 수 있습니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　모델 별칭과 연결 대상 → 실패가 발생하는 경로

1. **Skydive에 요청** “이 실습에서 ‘모델 별칭과 연결 대상’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 29a-1. 실패 시험’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `bedrock/main True`인지 확인하세요. “**실패가 발생하는 경로**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 프록시 접근 성공이 모델 접근 성공을 뜻하나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 29a-1. 실패 시험

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
allowed = {"bedrock/main","bedrock/backup"}
for route, units in [("bedrock/main",2),("bedrock/backup",6),("other",1)]:
    print(route, route in allowed and units <= 5)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
bedrock/main True
bedrock/backup False
other False
```

백업은 허용 대상이어도 가상 한도 5를 넘습니다. 세 번째는 저렴하지만 승인한 경로가 아닙니다.

</details>

### LAB 29a-2. 요청과 설정 읽기

앱은 model_name만 지정합니다. 실제 대상과 리전은 litellm_params에서 찾아보세요.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 29a
```

<details markdown="1">
<summary>예시 펼치기 · LiteLLM</summary>

**1. 예시 · LiteLLM**

```json
{
  "model_list": [
    {
      "model_name": "shop-help",
      "litellm_params": {
        "model": "bedrock/REPLACE_MODEL_ID",
        "aws_region_name": "us-west-2"
      }
    }
  ]
}
```

</details>

## 6. 제약사항과 주의점

프록시 자체 인증과 AWS 역할 권한을 분리합니다. 구성 파일에 실제 키를 적지 말고 추적 로그에서 고객 원문을 제외합니다.

## 7. 문제 해결

**모델을 찾지 못했다는 오류가 납니다.** 앱 별칭, 공급자 접두사, 모델이나 프로필 ID와 리전을 차례로 대조합니다.

## 확인 문제

<details markdown="1">
<summary>프록시 접근 성공이 모델 접근 성공을 뜻하나요?</summary>

프록시가 사용하는 역할에 모델과 관련 리전의 호출 권한이 필요합니다.

</details>

[AWS 공식 문서 · LiteLLM과 Bedrock 연결](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles.html) · [전체 지도](../README.md)

이전 글 [28b Projects](28b-projects.md) · 다음 글 [29b Intelligent Prompt Routing](29b-prompt-routing.md)
