# Bedrock 23. 여러 계정에서 같은 규칙을 쓰는지 어디서 확인할까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**조직 단위 Guardrails 적용** · 테스트 계정은 이메일을 가렸는데 운영 계정에서는 주소가 그대로 보였습니다. 앱 설정과 조직에서 적용한 정책을 나눠 확인합니다.

## 1. 쉬운 말로 먼저

- **OU** — 계정을 묶는 조직 단위
- **유효 정책** — 대상 계정에 실제 적용되는 조직 정책

## 2. 구조

**그림 23-1. 물리 구조: 조직 관리 계정에서 멤버 계정의 Bedrock 호출까지**

```mermaid
flowchart TB
    A["조직 관리 계정"] --> B["AWS Organizations"]
    B --> C["멤버 계정의 Bedrock 호출"]
```

**그림 23-2. 논리 구조: 버전과 적용 결과가 모두 맞나?**

```mermaid
flowchart LR
    R{"버전과 적용 결과가 모두 맞나?"} -->|예| Y["단계적 확대"]
    R -->|아니요| N["확대 중지"]
```

## 3. 동작 흐름

**그림 23-3. 동작 흐름: 시험 범위 설정 · 권한 검증 · 적용 시험**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as AWS Organizations
    A->>A: 시험 범위 설정
    A->>B: 권한 검증
    B-->>A: 처리 결과
    A->>A: 적용 시험
```

1. **시험 범위 설정** — 관리 계정에서 가드레일 버전을 정합니다. 조직 전체에 적용하기 전에 테스트 OU를 대상으로 Bedrock 정책을 준비합니다. 계정 단독 강제 적용 설정도 별도로 확인합니다.
2. **권한 검증** — 가드레일의 리소스 정책으로 조직에 공유하고 멤버 역할에 `bedrock:ApplyGuardrail` 권한을 확인합니다. 대상 OU에 정책을 연결하고 유효 정책 오류를 조회합니다.
3. **적용 시험** — 멤버 계정에서 가드레일 사용 권한을 먼저 검사합니다. 이어 지원하는 모델 호출에 가상 주소를 넣어 앱이 직접 지정하지 않아도 기대 정책이 적용되는지 확인합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `ListEnforcedGuardrailsConfiguration` · `GetGuardrail` |
| 판단 기준 | 버전과 적용 결과가 모두 맞나? |
| 조건을 충족하면 | 단계적 확대 |
| 조건을 충족하지 않으면 | 확대 중지 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　계정별 정책 적용 상태 → 동일한 입력에 대한 판정 차이

1. **Skydive에 요청** “이 실습에서 ‘계정별 정책 적용 상태’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 23-1. 적용 시험’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `dev True`인지 확인하세요. “**동일한 입력에 대한 판정 차이**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** ApplyGuardrail 성공만으로 자동 적용을 증명하나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 23-1. 적용 시험

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
for account, version, masked in [("dev",2,True),("ops",1,True),("qa",2,False)]:
    print(account, version == 2 and masked)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
dev True
ops False
qa False
```

ops는 결과가 같아도 버전이 다르고 qa는 버전이 같아도 결과가 다릅니다. 결과와 설정을 둘 다 남겨야 원인을 좁힐 수 있습니다.

</details>

### LAB 23-2. 요청과 설정 읽기

첫 요청은 계정의 강제 적용 설정을 조회합니다. 두 번째의 가드레일 ID와 버전을 조직의 유효 정책과 별도로 비교합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 23
```

<details markdown="1">
<summary>예시 펼치기 · ListEnforcedGuardrailsConfiguration, GetGuardrail</summary>

**1. bedrock · ListEnforcedGuardrailsConfiguration**

```json
{}
```

**2. bedrock · GetGuardrail**

```json
{
  "guardrailIdentifier": "example123",
  "guardrailVersion": "2"
}
```

</details>

## 6. 제약사항과 주의점

리전과 호출 유형별 적용 범위를 확인합니다. 조직 수준 정책과 계정의 강제 적용 설정을 한 목록만 보고 단정하지 마세요.

## 7. 문제 해결

**RESOURCE_NOT_SHARED가 표시됩니다.** 조직 공유 정책과 명시적 거절을 점검하고 변경 후 Organizations 측 정책을 다시 검증합니다.

## 확인 문제

<details markdown="1">
<summary>ApplyGuardrail 성공만으로 자동 적용을 증명하나요?</summary>

모델 호출 경로에서도 정책 적용 결과를 확인합니다.

</details>

[AWS 공식 문서 · 조직 단위 Guardrails 적용](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-enforcements.html) · [전체 지도](../README.md)

이전 글 [22 Automated Reasoning checks](22-automated-reasoning.md) · 다음 글 [26a 배치 추론](26a-batch.md)
