# Bedrock 29c. 경로를 바꾸기 전에 예상 비용을 비교할 수 있을까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Bedrock Gateway 및 Smart Routing · 제한 미리보기** · 서점이 쓰는 여러 모델 공급자의 지출을 관리하려 합니다. 기존 답변을 고객에게 계속 보내면서 새 경로의 선택만 먼저 비교합니다.

## 1. 쉬운 말로 먼저

- **Bedrock Gateway** — 모델 접근과 지출을 관리하는 진입점
- **Shadow mode** — 기존 처리 경로를 유지하며 라우터의 선택을 관찰하는 방식

## 2. 구조

**그림 29c-1. 물리 구조: 인증한 앱에서 허용 모델 목록까지**

```mermaid
flowchart TB
    A["인증한 앱"] --> B["Bedrock Gateway"]
    B --> C["허용 모델 목록"]
```

**그림 29c-2. 논리 구조: 예산과 검증 기준을 충족하나?**

```mermaid
flowchart LR
    R{"예산과 검증 기준을 충족하나?"} -->|예| Y["제한적 적용 검토"]
    R -->|아니요| N["관찰 유지"]
```

## 3. 동작 흐름

**그림 29c-3. 동작 흐름: 참여 조건 확인 · 관찰 구성 · 전환 검토**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Bedrock Gateway
    A->>A: 참여 조건 확인
    A->>B: 관찰 구성
    B-->>A: 처리 결과
    A->>A: 전환 검토
```

1. **참여 조건 확인** — 제한 미리보기 참여 승인과 지원 리전을 확인합니다. 승인된 환경에서 IAM 또는 지원 신원 공급자를 연결하고 팀별 허용 모델과 지출 한도를 설정합니다.
2. **관찰 구성** — 라우터의 후보 모델과 목표를 정하고 shadow mode에서 기존 요청과 추천 경로를 비교합니다. 요청별 실측 비용과 제안 경로의 예상 비용을 다른 열에 저장합니다.
3. **전환 검토** — 권한 조건과 예상 비용을 먼저 확인한 뒤 허용한 테스트 데이터로 후보의 품질을 따로 측정합니다. 품질이 기준 미달이면 기존 경로를 유지합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `shadow-comparison` |
| 판단 기준 | 예산과 검증 기준을 충족하나? |
| 조건을 충족하면 | 제한적 적용 검토 |
| 조건을 충족하지 않으면 | 관찰 유지 |

모델 지출 관리는 이 글에서, 주문 도구 연결은 [AgentCore Gateway](37b-gateway.md)에서 실습합니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　대체 경로의 호출 비율 → 비용과 전환 조건

1. **Skydive에 요청** “이 실습에서 ‘대체 경로의 호출 비율’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 29c-1. 전환 검토’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `5 False`인지 확인하세요. “**비용과 전환 조건**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 주문 Lambda를 MCP 도구로 공개하는 기능도 여기에 있나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 29c-1. 전환 검토

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
rows = [(4,1,True), (4,2,False), (4,4,True)]
print(sum(a-b for a,b,ok in rows), all(ok for a,b,ok in rows))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
5 False
```

가상 절감 예상치는 5단위입니다. 한 사례가 품질 기준에 미달해서 전체 전환을 멈춥니다.

</details>

### LAB 29c-2. 요청과 설정 읽기

현재 비용과 예상 비용의 차이는 2단위입니다. 품질 기준 미달이면 절감 예상치와 무관하게 전환을 보류합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 29c
```

<details markdown="1">
<summary>예시 펼치기 · shadow-comparison</summary>

**1. 예시 · shadow-comparison**

```json
{
  "baselineUnits": 4,
  "projectedUnits": 2,
  "qualityPassed": false
}
```

</details>

## 6. 제약사항과 주의점

관찰만으로 실제 절감액이나 생성 품질을 확정하지 않습니다. 미리보기 구성은 바뀔 수 있습니다.

## 7. 문제 해결

**설정 메뉴가 보이지 않습니다.** 계정의 참여 승인과 지원 범위를 확인합니다. 아래 표는 서점 분석용이며 AWS API 필드가 아닙니다.

## 확인 문제

<details markdown="1">
<summary>주문 Lambda를 MCP 도구로 공개하는 기능도 여기에 있나요?</summary>

그 연결 절차는 37b강의 AgentCore Gateway를 참고하세요.

</details>

[AWS 공식 문서 · Bedrock Gateway 및 Smart Routing · 제한 미리보기](https://aws.amazon.com/about-aws/whats-new/2026/12/amazon-bedrock-gateway-smart-routing-gated-preview/) · [전체 지도](../README.md)

이전 글 [29b Intelligent Prompt Routing](29b-prompt-routing.md) · 다음 글 [30a AWS PrivateLink](30a-privatelink.md)
