# Bedrock 03c. 실습용 키는 언제 교체해야 할까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Bedrock API 키** · 90분짜리 수업을 준비했는데 담당자의 로그인 세션은 40분 뒤 끝납니다. 키를 새로 만들면 90분 내내 쓸 수 있을까요?

## 1. 쉬운 말로 먼저

- **단기 키** — 기존 IAM 주체의 권한과 세션을 이용하는 임시 키
- **장기 키** — 별도 수명과 권한 관리가 필요한 서비스 전용 자격 증명

## 2. 구조

**그림 03c-1. 물리 구조: 실습용 프로세스에서 허용한 모델까지**

```mermaid
flowchart TB
    A["실습용 프로세스"] --> B["Bedrock 인증"]
    B --> C["허용한 모델"]
```

**그림 03c-2. 논리 구조: 세션과 키가 모두 유효한가?**

```mermaid
flowchart LR
    R{"세션과 키가 모두 유효한가?"} -->|예| Y["권한 확인"]
    R -->|아니요| N["자격 갱신"]
```

## 3. 동작 흐름

**그림 03c-3. 동작 흐름: 범위 정하기 · 안전하게 주입 · 수업 종료**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Bedrock 인증
    A->>A: 범위 정하기
    A->>B: 안전하게 주입
    B-->>A: 처리 결과
    A->>A: 수업 종료
```

1. **범위 정하기** — Bedrock 콘솔 API 키 화면에서 단기 키를 선택합니다. 원래 세션의 남은 시간과 권한을 확인하세요. 단기 키의 최대 수명은 12시간이며 기반 세션보다 오래 유지되지 않습니다.
2. **안전하게 주입** — 지원하는 SDK 프로세스에만 `AWS_BEARER_TOKEN_BEDROCK`을 전달합니다. 장기 키가 필요하다면 전용 IAM 사용자의 허용 모델과 만료일을 확인하고 교체 일정을 잡습니다.
3. **수업 종료** — 임시 환경 변수를 지우고 발급한 장기 키라면 사용 현황을 확인한 뒤 비활성화·삭제합니다. 새 권한이 필요하면 키 문자열을 바꾸기 전에 IAM 설정을 검토합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `process` |
| 판단 기준 | 세션과 키가 모두 유효한가? |
| 조건을 충족하면 | 권한 확인 |
| 조건을 충족하지 않으면 | 자격 갱신 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　키 사용 기간 → 교체가 필요한 시점

1. **Skydive에 요청** “이 실습에서 ‘키 사용 기간’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 03c-1. 수업 종료’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `40 renew`인지 확인하세요. “**교체가 필요한 시점**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 환경 변수를 지우면 장기 키도 폐기되나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 03c-1. 수업 종료

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
lesson, session, maximum = 90, 40, 12 * 60
available = min(session, maximum)
print(available, "renew" if available < lesson else "ok")
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
40 renew
```

최대 수명보다 남은 세션 시간이 짧아 40분이 기준입니다. 실습 중단 전에 새 로그인과 재발급 시간을 잡습니다.

</details>

### LAB 03c-2. 요청과 설정 읽기

예시에는 변수 이름만 있습니다. sessionMinutes가 0이면 새 자격을 준비해야 합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 03c
```

<details markdown="1">
<summary>예시 펼치기 · process</summary>

**1. 예시 · process**

```json
{
  "variable": "AWS_BEARER_TOKEN_BEDROCK",
  "secretPrinted": false,
  "sessionMinutes": 40
}
```

</details>

## 6. 제약사항과 주의점

실제 키를 브라우저 코드, Git, 출력 기록에 넣지 않습니다. 서비스별 API 키 인증 지원 여부를 확인하고 장기 운영에는 역할 기반 자격도 검토합니다.

## 7. 문제 해결

**키를 넣었는데 접근이 거절됩니다.** 만료, 호출 대상 리전과 모델 권한, SDK가 읽은 자격 공급자를 순서대로 점검합니다.

## 확인 문제

<details markdown="1">
<summary>환경 변수를 지우면 장기 키도 폐기되나요?</summary>

로컬 참조만 사라집니다. 발급한 자격 증명도 별도로 비활성화해야 합니다.

</details>

[AWS 공식 문서 · Bedrock API 키](https://docs.aws.amazon.com/bedrock/latest/userguide/api-keys-reference.html) · [전체 지도](../README.md)

이전 글 [03b OpenAI 및 Anthropic 호환 API](03b-compat.md) · 다음 글 [04a 응답 스트리밍](04a-stream.md)
