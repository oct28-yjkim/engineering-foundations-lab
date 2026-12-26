# Bedrock 28a. 같은 모델을 써도 어느 팀 비용인지 알 수 있을까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**애플리케이션 추론 프로필** · 검색팀과 상담팀이 모델을 공유합니다. 모델 ID 하나로 사용량을 합치면 두 팀 중 누가 긴 규정을 반복 전송했는지 알 수 없습니다.

## 1. 쉬운 말로 먼저

- **애플리케이션 추론 프로필** — 특정 업무에 연결할 추론 리소스
- **비용 배분 태그** — 청구 내역에서 비용을 묶어 볼 표식

## 2. 구조

**그림 28a-1. 물리 구조: 팀별 서비스에서 공통 모델까지**

```mermaid
flowchart TB
    A["팀별 서비스"] --> B["애플리케이션 추론 프로필"]
    B --> C["공통 모델"]
```

**그림 28a-2. 논리 구조: 프로필이 팀과 일치하나?**

```mermaid
flowchart LR
    R{"프로필이 팀과 일치하나?"} -->|예| Y["팀별 사용량 합산"]
    R -->|아니요| N["미분류로 조사"]
```

## 3. 동작 흐름

**그림 28a-3. 동작 흐름: 원본 선택 · 프로필 생성 · 호출 대조**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as 애플리케이션 추론 프로필
    A->>A: 원본 선택
    A->>B: 프로필 생성
    B-->>A: 처리 결과
    A->>A: 호출 대조
```

1. **원본 선택** — 지원 기반 모델이나 시스템 정의 추론 프로필의 ARN을 확인합니다. 두 팀이 같은 원본을 가리키도록 합니다.
2. **프로필 생성** — CreateInferenceProfile의 modelSource.copyFrom에 원본을 넣고 팀별로 이름과 태그를 다르게 줍니다. 청구 화면에서 비용 배분 태그 활성화도 확인합니다.
3. **호출 대조** — 각 앱이 발급된 프로필 ARN을 modelId로 보내도록 설정합니다. 팀별 합과 총량을 맞추고 원본 모델로 직접 호출한 건을 찾습니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `CreateInferenceProfile` · `Converse` |
| 판단 기준 | 프로필이 팀과 일치하나? |
| 조건을 충족하면 | 팀별 사용량 합산 |
| 조건을 충족하지 않으면 | 미분류로 조사 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　호출에 붙인 팀 식별 정보 → 팀별 비용과 전체 합계

1. **Skydive에 요청** “이 실습에서 ‘호출에 붙인 팀 식별 정보’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 28a-1. 호출 대조’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `11 5 20`인지 확인하세요. “**팀별 비용과 전체 합계**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 프로필만 만들면 기존 호출도 자동 분류될까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 28a-1. 호출 대조

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
from collections import Counter
usage = Counter()
for name, tokens in [("help",8),("search",5),("help",3),("direct",4)]:
    usage[name] += tokens
print(usage["help"], usage["search"], sum(usage.values()))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
11 5 20
```

두 팀 합계는 16인데 전체는 20입니다. 차이 4는 프로필을 거치지 않은 호출입니다.

</details>

### LAB 28a-2. 요청과 설정 읽기

copyFrom의 ARN은 원본입니다. 앱이 사용하는 두 번째 ARN은 새 프로필의 ARN입니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 28a
```

<details markdown="1">
<summary>예시 펼치기 · CreateInferenceProfile, Converse</summary>

**1. bedrock · CreateInferenceProfile**

```json
{
  "inferenceProfileName": "shop-help",
  "modelSource": {
    "copyFrom": "arn:aws:bedrock:us-west-2::foundation-model/example.replace-model-id"
  },
  "tags": [
    {
      "key": "team",
      "value": "help"
    }
  ]
}
```

**2. bedrock-runtime · Converse**

```json
{
  "modelId": "arn:aws:bedrock:us-west-2:123456789012:application-inference-profile/012345678901",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "text": "행사 도서 반품 기한을 확인해 주세요."
        }
      ]
    }
  ]
}
```

</details>

## 6. 제약사항과 주의점

토큰 수는 청구액과 다릅니다. 입력·출력 단가와 태그 활성화 시점, 비용 데이터 지연을 함께 확인하세요.

## 7. 문제 해결

**새 태그가 보이지 않습니다.** 실제 호출한 프로필 ARN과 청구 계정에서 태그가 활성화된 시점을 확인합니다.

## 확인 문제

<details markdown="1">
<summary>프로필만 만들면 기존 호출도 자동 분류될까요?</summary>

앱이 사용하는 모델 식별자도 변경해야 합니다.

</details>

[AWS 공식 문서 · 애플리케이션 추론 프로필](https://docs.aws.amazon.com/bedrock/latest/userguide/cost-mgmt-application-inference-profiles.html) · [전체 지도](../README.md)

이전 글 [27b 지연 최적화 추론 · 미리보기](27b-latency.md) · 다음 글 [28b Projects](28b-projects.md)
