# Bedrock 30b. 저장 옵션을 껐는데 왜 로그에 주문이 남아 있을까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**데이터 보존 정책** · 상담팀은 응답을 저장하지 않기로 했습니다. 그런데 자체 애플리케이션이 고객 메모를 로그에 남기고 있었습니다. 어느 저장 위치를 확인해야 할까요?

## 1. 쉬운 말로 먼저

- **보존 모드** — 리전과 업무 설정에 따라 모델 데이터 처리 조건을 정하는 값
- **호출 로깅** — 별도 설정으로 입력과 출력을 기록하는 기능

## 2. 구조

**그림 30b-1. 물리 구조: 프로젝트에서 서비스 설정과 앱 로그까지**

```mermaid
flowchart TB
    A["프로젝트"] --> B["모델 호출"]
    B --> C["서비스 설정과 앱 로그"]
```

**그림 30b-2. 논리 구조: 원문 저장 경로를 모두 점검했나?**

```mermaid
flowchart LR
    R{"원문 저장 경로를 모두 점검했나?"} -->|예| Y["정책 준수 검토"]
    R -->|아니요| N["저장 경로 조사"]
```

## 3. 동작 흐름

**그림 30b-3. 동작 흐름: 설정 조회 · 저장 위치 분리 · 수명 대조**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as 모델 호출
    A->>A: 설정 조회
    A->>B: 저장 위치 분리
    B-->>A: 처리 결과
    A->>A: 수명 대조
```

1. **설정 조회** — 계정과 프로젝트의 대상 리전 설정을 확인합니다. default는 모델별 기본 정책을 따릅니다. none에서 보존이 필요한 모델은 호출이 거절될 수 있습니다.
2. **저장 위치 분리** — 응답 API의 store 옵션과 모델의 보존 조건을 각각 확인합니다. GetModelInvocationLoggingConfiguration에서 CloudWatch Logs와 S3를 확인하고 프록시와 앱 로그도 목록에 넣습니다.
3. **수명 대조** — 가상의 식별자 하나로 어느 저장소에 원문이 남는지 조사합니다. 보존 기한, 삭제 담당자와 암호화 설정을 위치별로 기록합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `GetAccountDataRetention` · `GetProject` · `GetModelInvocationLoggingConfiguration` |
| 판단 기준 | 원문 저장 경로를 모두 점검했나? |
| 조건을 충족하면 | 정책 준수 검토 |
| 조건을 충족하지 않으면 | 저장 경로 조사 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　각 저장소의 기록 수명 → 설정을 바꾼 뒤에도 남는 주문 정보

1. **Skydive에 요청** “이 실습에서 ‘각 저장소의 기록 수명’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 30b-1. 수명 대조’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `app`인지 확인하세요. “**설정을 바꾼 뒤에도 남는 주문 정보**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 자체 로그에는 어떤 값을 남길까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 30b-1. 수명 대조

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
days = {"app":30, "trace":7, "export":None}
for name, ttl in days.items():
    if ttl is None or ttl > 7:
        print(name)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
app
export
```

서점의 자체 로그 기준을 7일로 정한 예시입니다. app은 기준을 초과하고 export는 확인되지 않았습니다.

</details>

### LAB 30b-2. 요청과 설정 읽기

첫 번째 조회는 계정 보존 모드, 두 번째는 프로젝트 설정, 세 번째는 호출 로그 대상에 관한 입력입니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 30b
```

<details markdown="1">
<summary>예시 펼치기 · GetAccountDataRetention, GetProject, GetModelInvocationLoggingConfiguration</summary>

**1. bedrock · GetAccountDataRetention**

```json
{}
```

**2. bedrock · GetProject**

```json
{
  "projectIdentifier": "012345678901"
}
```

**3. bedrock · GetModelInvocationLoggingConfiguration**

```json
{}
```

</details>

## 6. 제약사항과 주의점

store=false 하나로 모든 보존이 해제된다고 가정할 수 없습니다. 기록을 지우기 전에 조직의 감사와 보존 요건을 확인합니다.

## 7. 문제 해결

**none을 적용하자 특정 모델만 거절됩니다.** 그 모델이 요구하는 보존 조건과 허용 모델 목록을 확인합니다.

## 확인 문제

<details markdown="1">
<summary>자체 로그에는 어떤 값을 남길까요?</summary>

재현에 필요한 사례 ID와 사용량부터 남기고 원문 수집은 별도로 심사합니다.

</details>

[AWS 공식 문서 · 데이터 보존 정책](https://docs.aws.amazon.com/bedrock/latest/userguide/data-retention.html) · [전체 지도](../README.md)

이전 글 [30a AWS PrivateLink](30a-privatelink.md) · 다음 글 [31a 멀티모달 입력](31a-multimodal.md)
