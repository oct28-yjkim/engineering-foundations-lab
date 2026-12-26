# 01. LiteLLM SDK — 함수 하나로 모든 공급자 부르기

[← 00 개요](00-overview-first-request.md) · [학습 순서](../learning-path.md) · [다음: 02 Proxy 구조와 설정 →](02-proxy-config.md)

[용어 사전](../glossary.md#sdk) · [SDK 빠른 시작](https://docs.litellm.ai/docs/learn/sdk_quickstart) · [입력 파라미터](https://docs.litellm.ai/docs/completion/input) · [예외 통일](https://docs.litellm.ai/docs/exception_mapping) · [Mock 응답](https://docs.litellm.ai/docs/completion/mock_requests) · [Router](https://docs.litellm.ai/docs/routing)

앱에서 `openai/gpt-lab`을 호출하면 LiteLLM은 앞의 `openai/`를 보고 요청을 보낼 방식을 고릅니다. 공급자를 바꿔도 같은 `litellm.completion()` 함수로 호출하고 응답 내용과 사용량을 같은 위치에서 읽을 수 있습니다.

이 강의를 마치면:

- 공급자 접두어가 요청을 어디로 보내는지, `api_base`·`api_key`가 언제 필요한지 압니다.
- 스트리밍 응답을 조각(chunk) 단위로 읽습니다.
- 공급자마다 다른 오류가 `RateLimitError`·`ContextWindowExceededError` 같은 같은 예외로 바뀌는 것을 확인합니다.
- `mock_response`로 돈 안 들이고 테스트하고, `completion_cost`로 요청 비용을 계산합니다.
- SDK의 `Router`로 Proxy 없이도 재시도·부하 분산을 씁니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 공급자 접두어 | 국제전화 국가 번호 | `openai/gpt-lab`에서 `openai/`에 해당합니다. 어떤 공급자의 요청 형식을 쓸지 정합니다. |
| `api_base` | 전화번호 | 공급자 HTTP 주소. 공식 API는 생략 가능, 자체 서버(vLLM)·호환 API는 필수 |
| `ModelResponse` | 표준 영수증 | 어느 공급자든 같은 모양의 응답 객체 (`choices`, `usage`) |
| 스트리밍 chunk | 택배 분할 배송 | `stream=True`일 때 조금씩 오는 응답 조각. `delta.content`에 글자가 담김 |
| 예외 통일(exception mapping) | 고장 코드 표준화 | 공급자별 오류 응답을 `litellm.RateLimitError` 등 OpenAI 예외 계층으로 바꿈 |
| `mock_response` | 연습용 모형 | 네트워크 호출 없이 지정한 문자열을 응답처럼 돌려줌. 테스트용 |
| `completion_cost` | 계산기 | 응답의 토큰 수 × 가격표(model cost map) = 달러 |
| `Router` | 작은 교환기 | 같은 별명 아래 여러 배포를 두고 재시도·분산하는 SDK 클래스. Proxy 내부도 이것을 씀 |

## 2. 구조: SDK 호출 한 번의 내부

**그림 1-1. 논리 구조: SDK 호출 한 번의 내부 단계**

```mermaid
flowchart LR
    U["litellm.completion(<br/>model='openai/gpt-lab', messages=...)"] --> G["get_llm_provider()<br/>접두어 → 공급자 결정"]
    G --> T["공급자 변환기<br/>OpenAI / Anthropic / vLLM ..."]
    T -->|"공급자 고유 형식의 HTTP"| API["공급자 API"]
    API -->|"공급자 고유 응답"| T
    T --> N["정규화<br/>ModelResponse · 예외 매핑"]
    N --> CB["콜백·비용 계산<br/>(model cost map)"]
    CB --> U2["호출한 코드로 반환"]
```

**그림 1-2. 물리 구조: SDK는 내 프로세스 안에서 돈다**

```mermaid
flowchart TB
    subgraph APP["내 Python 프로세스"]
        CODE["내 코드"]
        LIB["litellm 라이브러리<br/>번역 · 예외 매핑 · 비용 계산"]
        HTTP["HTTP 클라이언트"]
        CODE --> LIB --> HTTP
        ENV["환경 변수<br/>공급자 API 키"] -.-> LIB
    end
    HTTP -- "HTTPS" --> P1["공급자 A 엔드포인트"]
    HTTP -- "HTTPS" --> P2["공급자 B 엔드포인트"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class CODE,LIB,HTTP proc
    class ENV store
    class P1,P2 ext
```

| 부분 | 하는 일 |
| --- | --- |
| 공급자 결정 | `anthropic/claude-haiku-5-5` → Anthropic 변환기, `hosted_vllm/lab-model` → vLLM 변환기 |
| 요청 변환 | OpenAI의 `messages`·`max_tokens`·`tools`를 공급자 형식으로 바꿈 (예: Anthropic은 `system`을 따로 뺌) |
| 응답 정규화 | 공급자 응답을 `choices[0].message.content`, `usage.prompt_tokens` 모양으로 맞춤 |
| 예외 매핑 | HTTP 429 → `RateLimitError`, 문맥 초과 메시지 → `ContextWindowExceededError` |
| 가격표 | `litellm.model_cost` 사전. 이미지에 든 JSON(`model_prices_and_context_window.json`)을 읽음 |

## 3. 동작 흐름: 오류가 예외로 바뀌기까지

**그림 1-3. 동작 흐름: 오류가 예외로 바뀌기까지**

```mermaid
sequenceDiagram
    autonumber
    participant C as 내 코드
    participant L as litellm SDK
    participant P as 공급자 (mock-a)
    C->>L: completion(model="openai/gpt-lab", api_base=..., num_retries=0)
    L->>P: POST /v1/chat/completions
    P-->>L: 429 {"error":{"message":"Rate limit reached"}} + Retry-After
    L->>L: 상태 코드·메시지로 예외 종류 결정
    L-->>C: raise litellm.RateLimitError (status_code=429)
    Note over C: except litellm.RateLimitError 하나로<br/>OpenAI·Anthropic·vLLM 모두 처리
```

## 4. 기능 한눈에

| 하고 싶은 일 | SDK 코드 |
| --- | --- |
| 기본 호출 | `litellm.completion(model="anthropic/claude-haiku-5-5", messages=m)` |
| OpenAI 호환 서버 | `completion(model="openai/<모델>", api_base="http://.../v1", api_key="...")` |
| vLLM 서버 | `completion(model="hosted_vllm/<served-model-name>", api_base="http://.../v1")` |
| 스트리밍 | `for chunk in completion(..., stream=True): chunk.choices[0].delta.content` |
| 비동기 | `await litellm.acompletion(...)` |
| 재시도 | `completion(..., num_retries=2)` |
| 테스트 | `completion(..., mock_response="가짜 응답")` |
| 비용 | `litellm.completion_cost(completion_response=r)` |
| 임베딩 | `litellm.embedding(model=..., input=[...])` |
| 부하 분산·fallback | `litellm.Router(model_list=[...], num_retries=2, fallbacks=[...])` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　공급자가 다른 요청 → SDK가 돌려준 공통 응답 필드

1. **Skydive에 요청** “이 실습에서 ‘공급자가 다른 요청’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 1-1. 공급자 접두어와 응답 객체’입니다.
3. **결과 확인** **SDK가 돌려준 공통 응답 필드**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** hosted&#95;vllm/lab-model에서 lab-model은 어디서 정해지는 이름인가요?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

SDK만 쓰더라도 공급자(가짜 서버)가 필요하므로 00강과 같은 스택을 띄웁니다. 파이썬은 Proxy 컨테이너 안의 것을 `llpy`로 빌려 씁니다. 내 PC에서 직접 하려면 `python3 -m venv ~/.venvs/litellm && ~/.venvs/litellm/bin/pip install litellm==1.112.2` 후 주소를 `http://127.0.0.1:8001/v1`로 바꾸면 됩니다.

```bash
source ai-inference/litellm/labs/env.sh
ll_up 01-basic.yaml && mock_reset >/dev/null
```

### LAB 1-1. 공급자 접두어와 응답 객체

```bash
llpy <<'PY'
import litellm
litellm.suppress_debug_info = True
m = [{"role": "user", "content": "접두어 실험"}]
r = litellm.completion(model="openai/gpt-lab", api_base="http://mock-a:8000/v1", api_key="x", messages=m)
print(type(r).__name__, "|", r.choices[0].message.content, "|", r.usage)
r = litellm.completion(model="hosted_vllm/lab-model", api_base="http://vllm-mock:8000/v1", messages=m)
print(type(r).__name__, "|", r.choices[0].message.content, "| finish:", r.choices[0].finish_reason)
print(litellm.get_llm_provider("anthropic/claude-haiku-5-5")[:2])
print(litellm.get_llm_provider("hosted_vllm/lab-model")[:2])
PY
```

예상 출력:

<!-- lab: expect -->
```text
ModelResponse | [mock-a #1] 접두어 실험 | Usage(completion_tokens=4, prompt_tokens=1, total_tokens=5, completion_tokens_details=None, prompt_tokens_details=None)
ModelResponse | [vllm-mock #1] 접두어 실험 | finish: stop
('claude-haiku-5-5', 'anthropic')
('lab-model', 'hosted_vllm')
```

두 번째 호출은 `api_key`가 없어도 됩니다. vLLM은 기본적으로 키를 검사하지 않기 때문입니다(`--api-key`로 켤 수 있음). `get_llm_provider`는 "접두어를 떼고 남은 모델 이름, 공급자"를 돌려줍니다.

### LAB 1-2. 스트리밍: 조각이 어떻게 오나

```bash
llpy <<'PY'
import litellm
litellm.suppress_debug_info = True
stream = litellm.completion(model="openai/gpt-lab", api_base="http://mock-a:8000/v1", api_key="x",
                            stream=True, messages=[{"role": "user", "content": "하나 둘 셋"}])
for chunk in stream:
    print(repr(chunk.choices[0].delta.content), chunk.choices[0].finish_reason)
PY
```

예상 출력:

<!-- lab: expect -->
```text
None None
'[mock-a' None
' #2]' None
' 하나' None
' 둘' None
' 셋' None
None stop
```

첫 조각은 역할(`assistant`)만 있고 글자가 없어 `None`, 마지막 조각은 `finish_reason="stop"`만 있습니다. 화면에 이어 붙일 때는 `None`을 건너뜁니다.

### LAB 1-3. 예외 통일: 공급자 오류를 같은 예외로

가짜 공급자 mock-a를 "429만 돌려주는" 상태로 바꾸고, 문맥이 128 토큰뿐인 vllm-mock에 긴 글을 보냅니다.

```bash
mock a '{"status":429}'
llpy <<'PY'
import litellm
litellm.suppress_debug_info = True
cases = [("openai/gpt-lab", "http://mock-a:8000/v1", "안녕"),
         ("hosted_vllm/lab-model", "http://vllm-mock:8000/v1", "긴 문장 " * 200)]
for model, base, text in cases:
    try:
        litellm.completion(model=model, api_base=base, api_key="x", num_retries=0,
                           messages=[{"role": "user", "content": text}])
    except litellm.ContextWindowExceededError as e:
        print("문맥 초과 →", type(e).__name__, e.status_code, "| 부모:", [c.__name__ for c in type(e).__mro__[1:3]])
    except litellm.RateLimitError as e:
        print("속도 제한 →", type(e).__name__, e.status_code, "| 부모:", [c.__name__ for c in type(e).__mro__[1:3]])
PY
mock a reset
```

예상 출력:

<!-- lab: expect -->
```text
{"backend":"mock-a","status":429,"latency_ms":0,"fail_every":1,"context":4096}
속도 제한 → RateLimitError 429 | 부모: ['RateLimitError', 'APIStatusError']
문맥 초과 → ContextWindowExceededError 400 | 부모: ['BadRequestError', 'BadRequestError']
{"backend":"mock-a","status":0}
```

부모 목록의 `RateLimitError`·`BadRequestError`는 **OpenAI 파이썬 SDK의 예외 클래스**입니다. LiteLLM 예외가 OpenAI 예외를 상속하므로, OpenAI SDK용으로 짠 오류 처리 코드를 그대로 재사용할 수 있습니다. `ContextWindowExceededError`는 `BadRequestError`(400)의 자식이므로 **반드시 먼저** 잡아야 합니다. 이 구분이 03강의 `context_window_fallbacks`(긴 입력만 큰 모델로 보내기)의 바탕입니다.

### LAB 1-4. 돈 안 드는 테스트와 비용 계산

```bash
llpy <<'PY'
import litellm
litellm.suppress_debug_info = True
r = litellm.completion(model="anthropic/claude-haiku-5-5", mock_response="테스트용 가짜 답",
                       messages=[{"role": "user", "content": "실제로는 호출되지 않음"}])
print(r.choices[0].message.content, "|", r.usage.prompt_tokens, "+", r.usage.completion_tokens, "tokens")
for name in ["claude-haiku-5-5", "claude-opus-5-5"]:
    c = litellm.model_cost[name]
    print(f"{name}: 입력 ${c['input_cost_per_token']*1e6:.2f}/1M, 출력 ${c['output_cost_per_token']*1e6:.2f}/1M")
print("이 요청을 haiku 로 실제 보냈다면: $%.8f" % litellm.completion_cost(completion_response=r))
PY
```

예상 출력:

<!-- lab: expect -->
```text
테스트용 가짜 답 | 10 + 20 tokens
claude-haiku-5-5: 입력 $0.10/1M, 출력 $0.50/1M
claude-opus-5-5: 입력 $4.00/1M, 출력 $20.00/1M
이 요청을 haiku 로 실제 보냈다면: $0.00001100
```

`mock_response`는 네트워크를 전혀 쓰지 않으므로 API 키 없이도 동작합니다. 단위 테스트에서 LLM 호출부를 검사할 때 씁니다. 가격표는 [Anthropic 요금](https://platform.claude.com/docs/en/about-claude/pricing)과 같은 값(Haiku 5.5 입력 0.10달러·출력 0.50달러, Opus 5.5 입력 4달러·출력 20달러, 100만 토큰당)입니다.

### LAB 1-5. SDK Router: Proxy 없이 재시도·분산

mock-a를 고장 내고, 같은 별명 `chat` 아래 mock-a·mock-b를 둔 Router로 4번 부릅니다.

```bash
mock a '{"status":500}'
llpy <<'PY'
import litellm
from litellm import Router
litellm.suppress_debug_info = True
router = Router(model_list=[
    {"model_name": "chat", "litellm_params": {"model": "openai/gpt-lab",    "api_base": "http://mock-a:8000/v1", "api_key": "x"}},
    {"model_name": "chat", "litellm_params": {"model": "openai/claude-lab", "api_base": "http://mock-b:8000/v1", "api_key": "x"}},
], num_retries=2, allowed_fails=0)   # 한 번 실패한 배포는 바로 cooldown(기본 5초)
for i in range(4):
    r = router.completion(model="chat", messages=[{"role": "user", "content": f"Router {i}"}])
    print(r.choices[0].message.content, "<-", r._hidden_params["api_base"])
PY
mock a; mock a reset
```

예상 출력:

<!-- lab: expect -->
```text
{"backend":"mock-a","status":500,"latency_ms":0,"fail_every":1,"context":4096}
[mock-b #1] Router 0 <- http://mock-b:8000/v1
[mock-b #2] Router 1 <- http://mock-b:8000/v1
[mock-b #3] Router 2 <- http://mock-b:8000/v1
[mock-b #4] Router 3 <- http://mock-b:8000/v1
{"backend":"mock-a","requests":1,"served":0,"failures":1,"status":500,"latency_ms":0}
{"backend":"mock-a","status":0}
```

사용자 코드에는 오류가 한 번도 보이지 않았습니다. Router가 실패한 mock-a 대신 mock-b로 다시 보냈고, mock-a는 잠시 후보에서 빠졌습니다(cooldown, 03강). 애플리케이션 하나라면 SDK Router로 충분하고, 여러 애플리케이션·팀이 공유하려면 Proxy가 필요합니다.

```bash
ll_down
```

## 6. 제약사항

| 제약 | 무슨 일이 생기나 | 대비 |
| --- | --- | --- |
| 공급자 키를 코드가 가짐 | 키 유출·회전 부담이 애플리케이션마다 생김 | 여러 앱이 쓰면 Proxy로 옮기고 앱에는 가상 키만 |
| Router 상태가 프로세스 메모리 | 프로세스가 여러 개면 cooldown·사용량을 따로 셈 | `Router(redis_host=...)`로 공유하거나 Proxy 사용 |
| 접두어를 빼먹으면 추측 | `model="gpt-lab"`만 쓰면 공급자를 못 찾거나 엉뚱한 공급자로 감 | 항상 `공급자/모델`로 명시 |
| 공급자 고유 파라미터 | 지원하지 않는 파라미터는 오류 또는 무시 | `litellm.drop_params=True`(조용히 버림) 또는 공급자 문서 확인 |
| 가격표 지연 | 새 모델이 가격표에 없으면 비용이 0 또는 오류 | `litellm.register_model({...})`로 직접 등록 |
| 패키지가 큼 | 의존성이 많아 설치·콜드 스타트가 느림 | 서버리스에서는 Proxy를 따로 두고 OpenAI SDK만 쓰는 편이 가벼움 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `LLM Provider NOT provided` | 모델 이름에 `공급자/` 접두어가 있는지 |
| `AuthenticationError` | 공급자 키 환경 변수(`ANTHROPIC_API_KEY` 등) 또는 `api_key` 인자 |
| `APIConnectionError` | `api_base` 주소·포트, 컨테이너 안이면 `localhost`가 아니라 서비스 이름 |
| 스트림 출력에 `None`이 섞임 | 첫·마지막 조각은 내용이 없음. `if delta.content:`로 거름 |
| 비용이 0으로 나옴 | `litellm.model_cost`에 모델이 있는지, 자체 모델이면 단가 등록 |

## 8. 확인 문제

1. `hosted_vllm/lab-model`에서 `lab-model`은 어디서 정해지는 이름인가요?
2. `except litellm.BadRequestError`를 `except litellm.ContextWindowExceededError`보다 위에 쓰면 무슨 문제가 생기나요?
3. 웹 서버 프로세스 4개가 각각 SDK Router를 쓰면 cooldown은 어떻게 동작하나요?

<details>
<summary>답</summary>

1. vLLM을 띄울 때의 `--served-model-name`(없으면 `--model` 경로). `/v1/models`가 돌려주는 `id`와 같아야 함. [vLLM 코스](../../vllm/README.md)의 `serve.sh`는 `lab-model`.
2. 문맥 초과도 BadRequest의 자식이라 위의 블록에 먼저 잡혀, 큰 모델로 다시 보내는 처리가 실행되지 않음.
3. 프로세스마다 따로 셈. 한 프로세스가 고장 배포를 빼도 다른 3개는 계속 보냄. `redis_host`로 공유하거나 Proxy로 모아야 함.

</details>
