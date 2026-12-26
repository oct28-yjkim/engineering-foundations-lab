# 07. 백엔드 연결 — 자체 vLLM과 상용 API를 한 게이트웨이 뒤에

[← 06 관측](06-observability.md) · [학습 순서](../learning-path.md) · [다음: 08 운영·장애 훈련 →](08-operations.md)

[용어 사전](../glossary.md#백엔드) · [vLLM 공급자](https://docs.litellm.ai/docs/providers/vllm) · [OpenAI 호환 엔드포인트](https://docs.litellm.ai/docs/providers/openai_compatible) · [Anthropic 공급자](https://docs.litellm.ai/docs/providers/anthropic) · [vLLM OpenAI 호환 서버](https://docs.vllm.ai/en/latest/serving/openai_compatible_server.html)

사내 [vLLM](../../vllm/README.md) 서버와 상용 API를 같은 앱에서 쓰려면 두 곳을 LiteLLM Proxy에 등록합니다. 사내 서버는 모델 이름과 `api_base`로 연결하고, 상용 API 키는 환경 변수에서 읽습니다. 그러면 장애 때 요청을 넘길 곳도 Proxy에서 정할 수 있습니다.

이 강의를 마치면:

- `hosted_vllm/`과 `openai/` 접두어의 차이를 알고 vLLM 배포를 연결합니다.
- `model_info.max_input_tokens`·단가 0으로 자체 모델의 문맥·비용을 Proxy에 알려 줍니다.
- `/health`로 자체 모델과 상용 API의 상태를 함께 보고, 키가 없는 백엔드를 찾아냅니다.
- (선택, 유료) 실제 Claude를 fallback으로 붙여 긴 입력을 넘깁니다. 1회 비용을 계산합니다.
- [vLLM 코스](../../vllm/README.md)의 GPU 서버, [llm-d](../../llm-d/README.md) 라우터를 LiteLLM 뒤에 두는 위치를 이해합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| `hosted_vllm/` | vLLM 전용 어댑터 | vLLM 서버용 공급자. vLLM 전용 파라미터(예: `guided_json`)를 전달하고 키 없이도 동작 |
| `openai/` + `api_base` | 범용 어댑터 | 아무 OpenAI 호환 서버(vLLM, SGLang, TGI, Ollama의 `/v1`)에 쓸 수 있는 일반 방식 |
| served-model-name | 서버가 부르는 모델 이름 | vLLM `--served-model-name`. `hosted_vllm/` 뒤에 그대로 씀 |
| `max_input_tokens` | 회의실 정원 | 모델 문맥 길이. vLLM `--max-model-len`과 맞춰 적음 |
| 단가 0 | 사내 식당 | 자체 GPU는 토큰 단가가 없음. GPU 시간 비용은 따로 계산 |
| 상용 API | 외부 식당 | Anthropic·OpenAI 등. 토큰당 과금, 키 필요 |
| llm-d | 여러 vLLM 앞의 KV-aware 라우터 | LiteLLM은 "어느 모델·공급자로", llm-d는 "같은 모델의 어느 vLLM 파드로"를 결정 |

## 2. 구조: 게이트웨이 → 모델 서버 계층

**그림 7-1. 물리 구조: 게이트웨이와 상용 API·자체 GPU·쿠버네티스 모델 서버**

```mermaid
flowchart TB
    C["앱 · 에이전트<br/>OpenAI SDK"] --> L["LiteLLM Proxy<br/>키 · 예산 · fallback · 지표"]
    L -->|"model=local<br/>hosted_vllm/lab-model"| V
    L -->|"model=claude<br/>anthropic/claude-haiku-5-5"| A["Anthropic API<br/>(유료)"]
    subgraph SELF["자체 GPU (vLLM 코스)"]
        V["vLLM :8000<br/>--served-model-name lab-model<br/>--max-model-len 128"]
    end
    subgraph K8S["쿠버네티스 (llm-d 코스)"]
        GW["llm-d Gateway<br/>KV·prefix 인지 라우팅"] --> P1["vLLM 파드 1"] & P2["vLLM 파드 2"]
    end
    L -.->|"model=cluster<br/>hosted_vllm/... api_base=Gateway"| GW
```

**그림 7-2. 논리 구조: 모델 이름이 공급자 경로로 바뀌는 규칙**

```mermaid
flowchart LR
    M1["model=local"] --> D1["hosted_vllm/lab-model<br/>api_base = vLLM 주소"]
    M2["model=claude"] --> D2["anthropic/claude-haiku-5-5"]
    M3["model=cluster"] --> D3["hosted_vllm/…<br/>api_base = llm-d Gateway"]
    D1 --> T["접두어가 번역기를 정함<br/>hosted_vllm · anthropic"]
    D2 --> T
    D3 --> T
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class M1,M2,M3 ext
    class D1,D2,D3 ctrl
    class T proc
```

| 계층 | 결정하는 것 | 코스 |
| --- | --- | --- |
| LiteLLM | 누구에게 허용, 어느 모델·공급자, 실패 시 어디로, 비용 기록 | 이 코스 |
| llm-d / Gateway API Inference Extension | 같은 모델의 여러 복제본 중 KV 캐시가 맞는 파드 | [llm-d](../../llm-d/README.md) |
| vLLM | 배치·KV 캐시·토큰 생성 | [vLLM](../../vllm/README.md) |

이 강의 설정 `labs/configs/07-backends.yaml`:

| 별명 | 실제 | 비고 |
| --- | --- | --- |
| `local` | `hosted_vllm/lab-model` @ `$VLLM_API_BASE` | 기본은 가짜 vLLM(`vllm-mock`, 문맥 128). 단가 0 |
| `claude` | `anthropic/claude-haiku-5-5` | `ANTHROPIC_API_KEY`가 있을 때만 동작 |
| fallback | `local → claude` | 문맥 초과·장애 모두 |

## 3. 동작 흐름: 긴 입력이 자체 모델에서 상용 모델로

**그림 7-3. 동작 흐름: 긴 입력이 자체 모델에서 상용 모델로**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant L as LiteLLM
    participant V as vLLM (문맥 128)
    participant A as Anthropic
    C->>L: model=local, 긴 문서 (200 토큰)
    L->>V: POST /v1/chat/completions
    V-->>L: 400 maximum context length is 128 tokens
    L->>L: ContextWindowExceededError → context_window_fallbacks: local → claude
    alt ANTHROPIC_API_KEY 있음
        L->>A: POST /v1/messages (Anthropic 형식으로 번역)
        A-->>L: 200
        L-->>C: 200 (OpenAI 형식), fallbacks=1, 비용 기록
    else 키 없음
        L-->>C: 원래 오류(400 ContextWindowExceeded) 그대로
    end
```

## 4. 기능 한눈에

| 하고 싶은 일 | 설정 |
| --- | --- |
| vLLM 연결 | `model: hosted_vllm/<이름>`, `api_base: http://<호스트>:8000/v1` |
| vLLM에 키를 켰다면 | `api_key: os.environ/VLLM_API_KEY` (vLLM `--api-key`와 같은 값) |
| vLLM 여러 대 분산 | 같은 `model_name`에 `api_base`만 다른 배포 여러 개 (03강) |
| 문맥 길이 사전 점검 | `model_info.max_input_tokens` + `router_settings.enable_pre_call_checks: true` |
| 자체 모델 비용 | `input_cost_per_token: 0` 또는 GPU 시간을 토큰으로 환산한 값 |
| 상용 API | `anthropic/claude-haiku-5-5` + `ANTHROPIC_API_KEY` |
| 같은 서버의 모델 전부 노출 | `model_name: "vllm/*"`, `model: "hosted_vllm/*"` (와일드카드) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　백엔드 주소와 모델명 → 연결 결과와 응답 출처

1. **Skydive에 요청** “이 실습에서 ‘백엔드 주소와 모델명’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 7-1. 자체 모델(vLLM 흉내) 부르기와 모델 정보’입니다.
3. **결과 확인** **연결 결과와 응답 출처**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** hosted&#95;vllm/lab-model 대신 openai/lab-model로 적어도 동작하나요? 무엇이 다른가요?

실행기 계획 · 출력 대조 3 / 실행 후 직접 확인 2 / 기본 제외 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-inference/litellm/labs/env.sh
ll_up 07-backends.yaml && mock_reset >/dev/null
```

### LAB 7-1. 자체 모델(vLLM 흉내) 부르기와 모델 정보

```bash
chat local "vLLM 에게 짧은 질문"
curl -s --noproxy '*' 127.0.0.1:8003/v1/models | jq -c '.data[] | {id, max_model_len}'
llapi GET /model/info | jq -c '.data[] | {model_name, provider: .litellm_params.model, max_input_tokens: .model_info.max_input_tokens, usd_per_1M_in: (.model_info.input_cost_per_token * 1000000)}'
```

예상 출력:

<!-- lab: expect -->
```text
[vllm-mock #1] vLLM 에게 짧은 질문 | http://vllm-mock:8000/v1 | retries=0 fallbacks=0
{"id":"lab-model","max_model_len":128}
{"model_name":"local","provider":"hosted_vllm/lab-model","max_input_tokens":128,"usd_per_1M_in":0}
{"model_name":"claude","provider":"anthropic/claude-haiku-5-5","max_input_tokens":1000000,"usd_per_1M_in":0.09999999999999999}
```

vLLM의 `/v1/models`가 돌려주는 `id`(`lab-model`)가 `hosted_vllm/` 뒤의 이름과 같아야 합니다. `claude`의 문맥(100만)·단가는 LiteLLM 가격표에서 자동으로 채워졌고, `local`은 설정에 적은 값(128, 0달러)입니다.

### LAB 7-2. /health로 두 백엔드 함께 점검

```bash
llapi GET /health | jq -c '{healthy: [.healthy_endpoints[].model], unhealthy: [.unhealthy_endpoints[] | {model, error: (.error | tostring | .[0:90])}]}'
```

예상 출력:

<!-- lab: expect -->
```text
{"healthy":["hosted_vllm/lab-model"],"unhealthy":[{"model":"anthropic/claude-haiku-5-5","error":"litellm.AuthenticationError: Missing Anthropic API Key - A call is being made to anthropic"}]}
```

키가 없는 `claude` 배포가 unhealthy로 나옵니다. 배포 전에 `/health`를 한 번 불러 "설정은 됐지만 키·주소가 틀린 백엔드"를 찾는 습관을 들입니다(유료 API는 이 점검도 아주 적은 비용이 듭니다).

### LAB 7-3. 긴 입력: fallback할 곳이 없으면 원래 오류

```bash
chat local "$(printf '아주 긴 문서 %.0s' $(seq 100))" | cut -c1-170
```

예상 출력:

<!-- lab: expect -->
```text
HTTP 400 | litellm.ContextWindowExceededError: litellm.BadRequestError: ContextWindowExceededError: Hosted_vllmException - This model's maximum context length is 128 toke

LiteLLM:
```

`local → claude` fallback이 설정돼 있지만 claude도 실패(키 없음)하므로 원래 오류가 그대로 나갑니다. fallback 대상이 건강한지는 LAB 7-2처럼 따로 확인해야 합니다.

### LAB 7-4. (선택, 유료) 실제 Claude를 fallback으로

**비용:** 아래 명령 1회 실행 = 짧은 요청 1번 + 긴 요청 1번(약 300 입력 토큰, 최대 200 출력 토큰)을 Claude Haiku 5.5로 보냅니다. 가격(100만 토큰당 입력 0.10달러, 출력 0.50달러, [Anthropic 요금](https://platform.claude.com/docs/en/about-claude/pricing)) 기준 **약 0.0003달러(0.5원 이하)** 입니다. `/health`를 부르면 점검 요청 1번이 더해집니다. 모델을 `claude-opus-5-5`로 바꾸면 같은 실행이 약 0.01달러입니다. 키 발급은 [Claude Console](https://platform.claude.com/)에서 합니다.

<!-- lab: paid tier=api -->
```bash
export ANTHROPIC_API_KEY=sk-ant-...        # 내 키 (Git·문서에 남기지 말 것)
ll_up 07-backends.yaml
chat claude "한 문장으로 LiteLLM 을 설명해 줘"
chat local "$(printf '아주 긴 문서 %.0s' $(seq 100)) 위 문장이 몇 번 반복됐는지 숫자만 답해" | cut -c1-200
unset ANTHROPIC_API_KEY; ll_up 07-backends.yaml   # 키 없는 상태로 되돌림
```

확인할 것: 두 번째 줄(긴 요청)은 local의 문맥 초과로 claude로 넘어가므로 끝에 `api.anthropic.com` 계열 주소와 `fallbacks=1`이 보입니다.

### LAB 7-5. 진짜 vLLM으로 바꾸기 (GPU가 있을 때)

[vLLM 코스](../../vllm/README.md)의 `scripts/serve.sh`는 내 PC의 `127.0.0.1:8000`에 `lab-model`을 띄웁니다. LiteLLM 컨테이너에서 내 PC로 가는 주소는 `host.docker.internal`입니다(compose에 `host-gateway`로 등록).

<!-- lab: paid tier=gpu skip reason="다른 터미널에서 진짜 vLLM 서버 실행" -->
```bash
# 터미널 1: bash ai-inference/vllm/scripts/serve.sh /path/to/gpt2-export on
VLLM_API_BASE=http://host.docker.internal:8000/v1 ll_up 07-backends.yaml
chat local "The capital of France is"
```

GPT-2는 채팅 템플릿이 없어 `/v1/chat/completions`가 400을 낼 수 있습니다. 그때는 `labs/configs/07-backends.yaml`의 `local`을 `/v1/completions`로 부르거나(`text_completion`), 채팅 템플릿이 있는 작은 instruct 모델로 바꿉니다. 문맥은 `--max-model-len 128`이라 LAB 7-3과 같은 fallback을 실제로 재현할 수 있습니다.

```bash
ll_down
```

## 6. 제약사항

| 제약 | 무슨 일이 생기나 | 대비 |
| --- | --- | --- |
| 모델마다 답 품질·형식이 다름 | fallback 후 답 스타일·도구 호출 형식이 달라짐 | fallback 모델도 같은 평가 세트로 검증 |
| 문맥 초과는 vLLM이 계산 | LiteLLM은 실제 토크나이저를 모르면 사전 점검이 부정확 | `max_input_tokens` + `enable_pre_call_checks`, 여유를 둠 |
| vLLM은 기본 인증 없음 | 같은 네트워크 누구나 직접 호출 가능 | vLLM `--api-key`, 네트워크 정책으로 LiteLLM만 접근 |
| 자체 모델 비용 0 기록 | 대시보드에서 GPU 비용이 안 보임 | GPU 시간당 비용 ÷ 처리 토큰으로 단가를 환산해 기록 |
| 상용 API 데이터 정책 | 사내 데이터가 외부로 나감 | 민감 데이터용 별명은 자체 모델만 허용(가상 키 `models`) |
| GPT-2 같은 base 모델 | chat 형식 미지원 | completion 경로 사용 또는 instruct 모델 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `Connection refused` (vLLM) | 컨테이너에서 `localhost`를 쓴 것. `host.docker.internal` 또는 서비스 이름 |
| `404 model does not exist` | `hosted_vllm/` 뒤 이름 vs vLLM `/v1/models`의 `id` |
| `Missing Anthropic API Key` | `ANTHROPIC_API_KEY`를 export한 뒤 Proxy를 다시 띄웠는지 |
| vLLM 응답이 아주 느림 | vLLM 쪽 지표(대기열·KV 사용률), [vLLM 운영](../../vllm/operations.md) |

## 8. 확인 문제

1. `hosted_vllm/lab-model` 대신 `openai/lab-model`로 적어도 동작하나요? 무엇이 다른가요?
2. 민감한 고객 데이터를 다루는 앱이 실수로 상용 API로 fallback되지 않게 하려면?
3. LiteLLM과 llm-d가 둘 다 "라우터"인데, 각각 무엇을 고르나요?

<details>
<summary>답</summary>

1. 대부분 동작함(둘 다 OpenAI 호환 호출). `hosted_vllm/`은 vLLM 전용 파라미터 전달·키 생략 등 vLLM에 맞춘 처리를 함.
2. 그 앱의 가상 키 `models`에 자체 모델 별명만 넣고, 그 별명의 fallback에 상용 모델을 넣지 않음. 별명을 분리(`local-private`)하는 것이 안전.
3. LiteLLM은 모델·공급자 수준(어느 별명→어느 공급자, 실패 시 대체)을, llm-d는 같은 모델의 여러 vLLM 복제본 중 KV 캐시·부하가 맞는 파드를 고름.

</details>
