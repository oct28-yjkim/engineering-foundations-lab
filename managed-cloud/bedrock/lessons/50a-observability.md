# Bedrock 50a. 1초 걸린 상담의 구간 합계가 왜 1.4초일까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Observability** · 주문 조회와 규정 검색을 동시에 실행합니다. 두 구간을 더해 보니 실제 응답 시간보다 깁니다. 모델이 느렸다고 결론 내리기 전에 시간축부터 맞춰 봅니다.

## 1. 쉬운 말로 먼저

- **Trace** — 하나의 요청에 연결된 실행 기록 전체
- **Span** — 시작과 종료 시각이 있는 개별 작업

## 2. 구조

**그림 50a-1. 물리 구조: 상담 앱과 Runtime에서 CloudWatch까지**

```mermaid
flowchart TB
    A["상담 앱과 Runtime"] --> B["OpenTelemetry 계측"]
    B --> C["CloudWatch"]
```

**그림 50a-2. 논리 구조: 두 구간이 겹치나?**

```mermaid
flowchart LR
    R{"두 구간이 겹치나?"} -->|예| Y["중복 시간 제외"]
    R -->|아니요| N["순차 시간 합산"]
```

## 3. 동작 흐름

**그림 50a-3. 동작 흐름: 추적 연결 · 시간축 읽기 · 오류 추적**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as OpenTelemetry 계측
    A->>A: 추적 연결
    A->>B: 시간축 읽기
    B-->>A: 처리 결과
    A->>A: 오류 추적
```

1. **추적 연결** — AgentCore의 관측 설정과 로그 전송 권한을 확인하고 앱에 OpenTelemetry 계측을 적용합니다. 상위 요청의 추적 문맥을 도구 호출에 전파합니다.
2. **시간축 읽기** — CloudWatch에서 같은 trace ID로 주문 조회와 검색 span을 모읍니다. 시작·끝과 부모 ID로 병렬 여부를 확인하고 재시도 구간을 따로 표시합니다.
3. **오류 추적** — 도구 오류가 난 구간을 선택해 앞뒤 상태를 대조합니다. 관리 작업의 호출자를 조사할 때는 CloudTrail 이벤트도 확인합니다. 원문 대신 합성 사례 ID를 씁니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `InvokeAgentRuntime` |
| 판단 기준 | 두 구간이 겹치나? |
| 조건을 충족하면 | 중복 시간 제외 |
| 조건을 충족하지 않으면 | 순차 시간 합산 |

`traceParent`는 추적 문맥을 전달하는 예시입니다. 운영에서는 계측 라이브러리가 실제 상위 구간에서 생성한 값을 사용합니다. 같은 값을 반복해서 보내면 서로 다른 요청이 섞입니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　구간별 작업이 겹친 시간 → 작업 시간 합과 실제 경과 시간의 차이

1. **Skydive에 요청** “이 실습에서 ‘구간별 작업이 겹친 시간’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 50a-1. 오류 추적’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `work 1400 elapsed 1000 overlap 400`인지 확인하세요. “**작업 시간 합과 실제 경과 시간의 차이**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** session ID 하나에 여러 trace가 있을 수 있나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 50a-1. 오류 추적

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
lookup, search, model = (0, 600), (100, 500), (600, 1000)
work = sum(b - a for a, b in [lookup, search, model])
elapsed = model[1] - lookup[0]
print("work", work, "elapsed", elapsed, "overlap", work - elapsed)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
work 1400 elapsed 1000 overlap 400
```

검색의 400ms가 모두 조회 구간 안에 있습니다. 모델이 두 작업을 기다린다면 검색만 100ms 줄여도 최종 완료 시각은 그대로입니다. 이 경우 조회가 먼저 끝나야 단축됩니다.

</details>

### LAB 50a-2. 요청과 설정 읽기

실제 계측 시 traceParent의 추적 식별자는 같은 요청에서 이어지고 상위 구간 식별자는 호출 위치에 맞게 달라집니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 50a
```

<details markdown="1">
<summary>예시 펼치기 · InvokeAgentRuntime</summary>

**1. bedrock-agentcore · InvokeAgentRuntime**

```json
{
  "agentRuntimeArn": "arn:aws:bedrock-agentcore:us-west-2:123456789012:runtime/shop-0123456789",
  "runtimeSessionId": "11111111-2222-4333-8444-555555555555",
  "traceParent": "00-0123456789abcdef0123456789abcdef-0123456789abcdef-01",
  "payload": "{\"case\":\"demo-7\"}",
  "contentType": "application/json"
}
```

</details>

## 6. 제약사항과 주의점

합에서 전체 시간을 뺀 값은 이 예시의 두 병렬 구간에 한해 겹친 시간입니다. 빈 구간이나 다중 중첩이 있으면 각 구간의 합집합을 구하세요.

## 7. 문제 해결

**모델 호출만 보이고 도구는 보이지 않습니다.** 계측 범위, 추적 헤더 전달, 샘플링과 로그 전송 상태를 확인합니다.

## 확인 문제

<details markdown="1">
<summary>session ID 하나에 여러 trace가 있을 수 있나요?</summary>

한 상담에서 여러 번 질문할 수 있으므로 개별 요청과 상담을 구분합니다.

</details>

[AWS 공식 문서 · Observability](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/observability.html) · [전체 지도](../README.md)

이전 글 [49 Payments](49-payments.md) · 다음 글 [50b Evaluations와 Optimization](50b-evaluations.md)
