# Bedrock 47b. 고객이 말을 끊고 주문을 정정하면 어떤 소리를 멈춰야 할까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**양방향 음성 스트리밍** · 상담봇이 첫 주문의 기한을 읽는 도중 고객이 다른 주문이라고 정정합니다. 새 답변을 생성해도 이전 음성이 재생 대기열에 남아 있으면 두 안내가 섞입니다.

## 1. 쉬운 말로 먼저

- **양방향 스트림** — 입력을 보내는 동안 출력도 동시에 받는 연결
- **재생 대기열** — 도착했지만 아직 들려주지 않은 음성 조각

## 2. 구조

**그림 47b-1. 물리 구조: 음성 상담 앱에서 로컬 재생기까지**

```mermaid
flowchart TB
    A["음성 상담 앱"] --> B["Nova Sonic 양방향 연결"]
    B --> C["로컬 재생기"]
```

**그림 47b-2. 논리 구조: 현재 답변에 속한 음성인가?**

```mermaid
flowchart LR
    R{"현재 답변에 속한 음성인가?"} -->|예| Y["재생 대기"]
    R -->|아니요| N["이전 조각 폐기"]
```

## 3. 동작 흐름

**그림 47b-3. 동작 흐름: 연결 준비 · 송수신 분리 · 세션 종료**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Nova Sonic 양방향 연결
    A->>A: 연결 준비
    A->>B: 송수신 분리
    B-->>A: 처리 결과
    A->>A: 세션 종료
```

1. **연결 준비** — 지원하는 SDK와 모델을 확인하고 InvokeModelWithBidirectionalStream으로 연결합니다. Nova Sonic에서는 sessionStart와 promptStart를 보내고 contentStart에서 음성 입력 형식과 역할을 지정합니다.
2. **송수신 분리** — audioInput을 보내는 동안 수신 루프에서 audioOutput을 처리합니다. 중단 통지를 받으면 기존 재생을 멈추고 대기열을 비웁니다. 앱이 부여한 답변 번호로 늦게 온 조각도 걸러냅니다.
3. **세션 종료** — 새 주문을 확인하고 조회 권한을 다시 검사합니다. 상담을 끝낼 때 열린 음성 입력을 contentEnd로 닫고 promptEnd와 sessionEnd 순서로 정리합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `voice-lifecycle` |
| 판단 기준 | 현재 답변에 속한 음성인가? |
| 조건을 충족하면 | 재생 대기 |
| 조건을 충족하지 않으면 | 이전 조각 폐기 |

[Nova Sonic 입력 이벤트](https://docs.aws.amazon.com/nova/latest/userguide/input-events.html)와 [출력 이벤트](https://docs.aws.amazon.com/nova/latest/userguide/output-events.html)를 구분해 읽으세요. 아래 순서표는 설계 참고용으로 각 이벤트의 전체 전송 본문은 모델 문서에서 확인해야 합니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　고객이 정정한 시점 → 취소한 응답과 새로 재생할 응답

1. **Skydive에 요청** “이 실습에서 ‘고객이 정정한 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 47b-1. 세션 종료’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `['new']`인지 확인하세요. “**취소한 응답과 새로 재생할 응답**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 중단하면 이미 실행한 환불도 취소될까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 47b-1. 세션 종료

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
queue = []
current = 1
for turn, piece in [(1,"old"),(2,"interrupt"),(1,"late"),(2,"new")]:
    if piece == "interrupt":
        current = turn
        queue.clear()
    elif turn == current:
        queue.append(piece)
print(queue)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
['new']
```

기존 old는 대기열을 비울 때 사라지고 늦게 온 late는 답변 번호 검사에서 제외됩니다. 이미 재생된 소리는 지울 수 없으므로 중요한 주문은 읽기 전에 확인합니다.

</details>

### LAB 47b-2. 요청과 설정 읽기

send와 receive는 동시에 동작할 수 있습니다. close 목록에서 열어 둔 입력을 먼저 닫는 이유를 생각해 보세요.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 47b
```

<details markdown="1">
<summary>예시 펼치기 · voice-lifecycle</summary>

**1. 예시 · voice-lifecycle**

```json
{
  "open": [
    "sessionStart",
    "promptStart",
    "contentStart"
  ],
  "send": "audioInput",
  "receive": "audioOutput",
  "close": [
    "contentEnd",
    "promptEnd",
    "sessionEnd"
  ]
}
```

</details>

## 6. 제약사항과 주의점

이 예제는 이벤트 순서만 시험합니다. 실제 오디오 인코딩, 표본 주파수, 언어와 음성 지원은 대상 모델 문서에서 확인합니다.

## 7. 문제 해결

**사용자가 말했는데 이전 음성이 계속 나옵니다.** 스트림 수신과 로컬 재생이 서로 기다리는지, 장치 버퍼까지 정지하는지 확인합니다.

## 확인 문제

<details markdown="1">
<summary>중단하면 이미 실행한 환불도 취소될까요?</summary>

음성 재생과 도구 실행 상태를 따로 확인해야 합니다.

</details>

[AWS 공식 문서 · 양방향 음성 스트리밍](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_InvokeModelWithBidirectionalStream.html) · [전체 지도](../README.md)

이전 글 [47a 웹 검색 도구](47a-web-search.md) · 다음 글 [학습 지도](../README.md)
