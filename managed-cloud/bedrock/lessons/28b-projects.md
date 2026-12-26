# Bedrock 28b. 실험용 앱의 호출을 운영과 분리하려면요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Projects** · 같은 계정에서 모델을 시험하지만 운영팀과 접근 권한, 보존 정책과 비용 내역을 다르게 관리해야 합니다.

## 1. 쉬운 말로 먼저

- **Project** — 한 AWS 계정 안에서 업무를 구분하는 관리 단위
- **프로젝트 식별자** — 요청에 어떤 업무 설정을 적용할지 지정하는 값

## 2. 구조

**그림 28b-1. 물리 구조: 실험 앱에서 사용량과 보존 설정까지**

```mermaid
flowchart TB
    A["실험 앱"] --> B["Bedrock Project"]
    B --> C["사용량과 보존 설정"]
```

**그림 28b-2. 논리 구조: 호출이 지정한 프로젝트에 속하나?**

```mermaid
flowchart LR
    R{"호출이 지정한 프로젝트에 속하나?"} -->|예| Y["업무별 집계"]
    R -->|아니요| N["잘못된 경로 확인"]
```

## 3. 동작 흐름

**그림 28b-3. 동작 흐름: 경계 선택 · 적용 설정 · 격리 시험**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Bedrock Project
    A->>A: 경계 선택
    A->>B: 적용 설정
    B-->>A: 처리 결과
    A->>A: 격리 시험
```

1. **경계 선택** — 같은 계정에서 환경별 접근과 보존을 나누려면 프로젝트를 검토합니다. 특정 모델 호출 비용을 추적하려면 애플리케이션 추론 프로필도 비교합니다.
2. **적용 설정** — 실험용 프로젝트를 생성하고 접근할 역할을 정합니다. GetProject로 상태와 dataRetention을 확인하고 지원되는 호출에 projectIdentifier를 넣습니다.
3. **격리 시험** — 실험 역할이 실험 프로젝트를 쓸 때와 운영 프로젝트를 지정할 때의 허용 결과를 기록합니다. 식별자를 누락한 요청도 별도로 집계합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `GetProject` · `Converse` |
| 판단 기준 | 호출이 지정한 프로젝트에 속하나? |
| 조건을 충족하면 | 업무별 집계 |
| 조건을 충족하지 않으면 | 잘못된 경로 확인 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　실험과 운영의 호출 경로 → 각 경로에서 가능한 요청

1. **Skydive에 요청** “이 실습에서 ‘실험과 운영의 호출 경로’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 28b-1. 격리 시험’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `test True`인지 확인하세요. “**각 경로에서 가능한 요청**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 식별자 하나가 권한도 부여하나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 28b-1. 격리 시험

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
expected = {"test":"dev","service":"prod"}
for app, project in [("test","dev"),("test","prod"),("service",None)]:
    print(app, expected[app] == project)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
test True
test False
service False
```

두 번째는 다른 환경으로 보낸 요청이고 마지막은 식별자가 없습니다. 둘 다 서점의 배포 전 검사에서 차단합니다.

</details>

### LAB 28b-2. 요청과 설정 읽기

설정 조회와 추론 요청에 같은 projectIdentifier가 들어 있는지 대조합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 28b
```

<details markdown="1">
<summary>예시 펼치기 · GetProject, Converse</summary>

**1. bedrock · GetProject**

```json
{
  "projectIdentifier": "012345678901"
}
```

**2. bedrock-runtime · Converse**

```json
{
  "modelId": "REPLACE_MODEL_ID",
  "projectIdentifier": "012345678901",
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

bedrock-runtime의 프로젝트 지원은 미리보기입니다. 계정 자체가 분리돼야 하는 요건은 별도로 검토합니다.

## 7. 문제 해결

**프로젝트별 비용 합계가 작습니다.** 식별자 없이 호출하는 경로와 대상 SDK의 projectIdentifier 지원을 확인합니다.

## 확인 문제

<details markdown="1">
<summary>식별자 하나가 권한도 부여하나요?</summary>

역할과 프로젝트에 적용한 접근 정책을 따로 검사합니다.

</details>

[AWS 공식 문서 · Projects](https://docs.aws.amazon.com/bedrock/latest/userguide/projects.html) · [전체 지도](../README.md)

이전 글 [28a 애플리케이션 추론 프로필](28a-profile.md) · 다음 글 [29a LiteLLM과 Bedrock 연결](29a-litellm.md)
