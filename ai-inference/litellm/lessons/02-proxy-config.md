# 02. Proxy 구조와 config.yaml — 게이트웨이 하나 세우기

[← 01 SDK](01-sdk.md) · [학습 순서](../learning-path.md) · [다음: 03 라우팅·재시도·fallback →](03-routing-fallback.md)

[용어 사전](../glossary.md#proxy) · [Proxy 빠른 시작](https://docs.litellm.ai/docs/proxy/quick_start) · [Docker 배포](https://docs.litellm.ai/docs/proxy/docker_quick_start) · [config.yaml 전체 항목](https://docs.litellm.ai/docs/proxy/config_settings) · [Health 엔드포인트](https://docs.litellm.ai/docs/proxy/health)

여러 앱이 `fast`라는 같은 이름으로 모델을 부른다면 실제 서버를 바꿀 때 어디를 고치면 될까요? LiteLLM Proxy의 `config.yaml`에서 `model_list`로 별명과 서버를 연결합니다. 비밀 키는 파일에 적지 않고 환경 변수에서 읽습니다.

이 강의를 마치면:

- `config.yaml`의 네 구역이 각각 Proxy의 어느 부분을 움직이는지 말합니다.
- 별명 하나를 추가하고 Proxy를 다시 띄워 반영합니다.
- 스트리밍·모델 목록·모델 정보·health 엔드포인트를 직접 호출합니다.
- 설정 실수(없는 별명, 잘못된 YAML, 죽은 백엔드)를 어디서 알아채는지 압니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| `model_list` | 내선 번호표 | 앱이 호출하는 별명(`model_name`)에 실제 공급자 설정(`litellm_params`)과 단가 등의 정보(`model_info`)를 연결합니다. |
| `litellm_params` | 회선 설정 | SDK `completion()`에 그대로 넘어가는 인자. `model`, `api_base`, `api_key`, `timeout`, `weight` 등 |
| `model_info` | 회선 메모 | 단가(`input_cost_per_token`), 문맥 길이(`max_input_tokens`) 등. 비용 계산·사전 점검에 사용 |
| `litellm_settings` | 교환기 공통 규칙 | `litellm.xxx` 전역 변수. `cache`, `callbacks`, `drop_params`, `request_timeout` |
| `router_settings` | 분배 규칙 | `routing_strategy`, `num_retries`, `fallbacks`, `cooldown_time` |
| `general_settings` | 건물 관리 규칙 | `master_key`, `database_url`, DB 장애 시 동작 등 서버 설정 |
| `os.environ/X` | "금고 X번 칸 참조" | 설정 파일에 값 대신 환경 변수 이름을 적는 문법. 키를 Git에 올리지 않음 |
| liveliness / readiness | 맥박 / 출근 여부 | 프로세스가 살아 있나(`/health/liveliness`), 요청을 받을 준비가 됐나(`/health/readiness`, DB 연결 포함) |
| `/health` | 회선 점검 | 설정된 **모든 백엔드에 실제 요청**을 보내 상태 확인. 유료 API면 비용이 듦 |

## 2. 구조: 설정 파일의 네 구역과 Proxy 내부

**그림 2-1. 논리 구조: config.yaml 네 구역과 Proxy 모듈**

```mermaid
flowchart TB
    subgraph CFG["config.yaml"]
        ML["model_list"]
        LS["litellm_settings"]
        RS["router_settings"]
        GS["general_settings"]
    end
    subgraph PX["LiteLLM Proxy 프로세스 (uvicorn + FastAPI)"]
        API["HTTP 라우트<br/>/v1/chat/completions · /v1/models<br/>/key/* · /team/* · /health*"]
        AUTH["user_api_key_auth<br/>키·권한·예산 확인"]
        ROUTER["litellm.Router<br/>배포 선택·재시도"]
        SDK["litellm SDK<br/>공급자 번역"]
        API --> AUTH --> ROUTER --> SDK
    end
    ML --> ROUTER
    RS --> ROUTER
    LS --> SDK
    GS --> AUTH
    ENV["환경 변수<br/>LITELLM_MASTER_KEY · DATABASE_URL<br/>공급자 키"] -.->|"os.environ/..."| CFG
```

**그림 2-2. 물리 구조: Proxy 컨테이너와 설정·비밀이 들어오는 경로**

```mermaid
flowchart TB
    subgraph HOST["내 PC"]
        CF[("labs/configs/*.yaml")]
        EF[("labs/.lab.env<br/>DATABASE_URL · REDIS_HOST")]
    end
    subgraph C["컨테이너 litellm"]
        UV["uvicorn + FastAPI<br/>:4000"]
        MNT[("/configs (읽기 전용 마운트)")]
    end
    CF -- "볼륨 마운트" --> MNT
    EF -- "env_file" --> UV
    MNT -- "--config /configs/01-basic.yaml" --> UV
    CLI["curl"] -- "127.0.0.1:4000" --> UV
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class UV proc
    class CF,EF,MNT store
    class CLI ext
```

| 구역 | 대표 항목 | 바꾸면 영향 받는 곳 |
| --- | --- | --- |
| `model_list` | `model_name`, `litellm_params.model/api_base/api_key/timeout/weight`, `model_info` | 클라이언트가 부를 수 있는 별명, 실제 호출 대상 |
| `litellm_settings` | `cache`, `cache_params`, `callbacks`, `json_logs`, `drop_params`, `request_timeout` | 모든 요청의 SDK 동작 |
| `router_settings` | `routing_strategy`, `num_retries`, `fallbacks`, `allowed_fails`, `cooldown_time`, `redis_host` | 배포 선택·실패 처리 |
| `general_settings` | `master_key`, `database_url`, `allow_requests_on_db_unavailable` | 인증·저장소·서버 동작 |

## 3. 동작 흐름: Proxy가 시작될 때

**그림 2-3. 동작 흐름: Proxy가 시작될 때**

```mermaid
sequenceDiagram
    autonumber
    participant D as docker compose
    participant P as litellm 컨테이너
    participant DB as PostgreSQL (있으면)
    D->>P: litellm --config /configs/01-basic.yaml --port 4000
    P->>P: YAML 읽기, os.environ/... 치환
    P->>P: 가격표 로드 (LITELLM_LOCAL_MODEL_COST_MAP=True → 이미지 안 사본)
    P->>P: model_list → Router 생성 (배포마다 model_id 해시)
    opt database_url 이 있으면
        P->>DB: 연결, 스키마 마이그레이션 (LiteLLM_* 테이블)
    end
    P->>P: uvicorn 시작 → /health/liveliness 200
    Note over P: DB까지 준비되면 /health/readiness 200
```

설정 파일은 **시작할 때 한 번** 읽습니다. 파일을 고친 뒤에는 Proxy를 다시 띄워야 반영됩니다(`ll_config`). DB를 쓰면 `/model/new` API로 재시작 없이 모델을 추가할 수도 있습니다(`store_model_in_db: true`).

## 4. 기능 한눈에

| 엔드포인트 | 하는 일 |
| --- | --- |
| `POST /v1/chat/completions` | 채팅. OpenAI와 같은 경로·형식 (`/chat/completions`도 됨) |
| `POST /v1/embeddings` · `/v1/completions` · `/v1/images/generations` | 임베딩·텍스트 완성·이미지 등 OpenAI 호환 경로 |
| `POST /v1/messages` | Anthropic 형식 입구 (Claude Code 등 Anthropic SDK 클라이언트용) |
| `GET /v1/models` | 이 키로 쓸 수 있는 별명 목록 |
| `GET /model/info` | 별명별 실제 공급자·단가·문맥 길이 (키 값은 가려짐) |
| `GET /health/liveliness` · `/health/readiness` | 쿠버네티스 probe용 |
| `GET /health` | 모든 백엔드에 실제 호출해 건강 상태 확인 |
| `/key/*` · `/team/*` · `/user/*` · `/spend/*` | 관리 API (04강) |
| `GET /ui` | 관리 웹 화면 (DB 필요) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　별칭과 프록시 설정 → 별칭이 연결된 배포 대상

1. **Skydive에 요청** “이 실습에서 ‘별칭과 프록시 설정’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 2-1. 모델 목록과 모델 정보: 클라이언트가 보는 것 vs 관리자가 보는 것’입니다.
3. **결과 확인** **별칭이 연결된 배포 대상**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 공급자 키를 config.yaml에 직접 적지 않고 os.environ/로 적는 이유 두 가지는?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-inference/litellm/labs/env.sh
ll_up 01-basic.yaml && mock_reset >/dev/null
cat "$LL_LAB/configs/01-basic.yaml"
```

예상 출력:

<!-- lab: expect -->
```text
LiteLLM 준비됨 (config: 01-basic.yaml)
# 02강: 가장 작은 Proxy 설정. 사용자가 부르는 이름(model_name) → 실제 공급자(litellm_params)
model_list:
  - model_name: fast                     # 클라이언트가 보내는 "model" 값
    litellm_params:
      model: openai/gpt-lab              # 공급자/모델. openai/ = OpenAI 호환 API로 호출
      api_base: http://mock-a:8000/v1
      api_key: fake-key-a                # 가짜 서버라 아무 값이나 됨
  - model_name: smart
    litellm_params:
      model: openai/claude-lab
      api_base: http://mock-b:8000/v1
      api_key: fake-key-b

general_settings:
  master_key: os.environ/LITELLM_MASTER_KEY   # 값 대신 환경 변수 이름을 적는 LiteLLM 문법
```

### LAB 2-1. 모델 목록과 모델 정보: 클라이언트가 보는 것 vs 관리자가 보는 것

```bash
llapi GET /v1/models | jq -c '[.data[].id]'
llapi GET /model/info | jq -c '.data[] | {model_name, model: .litellm_params.model, api_base: .litellm_params.api_base, api_key: .litellm_params.api_key, id: .model_info.id[0:12]}'
```

예상 출력:

<!-- lab: expect -->
```text
["fast","smart"]
{"model_name":"fast","model":"openai/gpt-lab","api_base":"http://mock-a:8000/v1","api_key":null,"id":"150fe07b940d"}
{"model_name":"smart","model":"openai/claude-lab","api_base":"http://mock-b:8000/v1","api_key":null,"id":"74c7d0e22f6c"}
```

`/model/info`에서도 `api_key`는 `null`로 가려집니다. `id`는 배포마다 붙는 해시로, 03강에서 "어느 배포가 cooldown 됐나"를 구분할 때 씁니다.

### LAB 2-2. 스트리밍을 Proxy로: SSE 그대로 전달

```bash
curl -sN --noproxy '*' "$LL_URL/v1/chat/completions" \
  -H "Authorization: Bearer $LITELLM_MASTER_KEY" -H 'Content-Type: application/json' \
  -d '{"model":"fast","stream":true,"stream_options":{"include_usage":true},
       "messages":[{"role":"user","content":"하나 둘 셋"}]}' \
  | grep '^data:' | cut -c1-150
```

예상 출력:

<!-- lab: expect -->
```text
data: {"id":"chatcmpl-mock-a-1","created":1796545592,"model":"fast","object":"chat.completion.chunk","choices":[{"index":0,"delta":{"role":"assistant"
data: {"id":"chatcmpl-mock-a-1","created":1796545592,"model":"fast","object":"chat.completion.chunk","choices":[{"index":0,"delta":{"content":"[mock-a
data: {"id":"chatcmpl-mock-a-1","created":1796545592,"model":"fast","object":"chat.completion.chunk","choices":[{"index":0,"delta":{"content":" #1]"}}
data: {"id":"chatcmpl-mock-a-1","created":1796545592,"model":"fast","object":"chat.completion.chunk","choices":[{"index":0,"delta":{"content":" 하나
data: {"id":"chatcmpl-mock-a-1","created":1796545592,"model":"fast","object":"chat.completion.chunk","choices":[{"index":0,"delta":{"content":" 둘"}}
data: {"id":"chatcmpl-mock-a-1","created":1796545592,"model":"fast","object":"chat.completion.chunk","choices":[{"index":0,"delta":{"content":" 셋"}}
data: {"id":"chatcmpl-mock-a-1","created":1796545592,"model":"fast","object":"chat.completion.chunk","choices":[{"finish_reason":"stop","index":0,"del
data: {"id":"chatcmpl-mock-a-1","created":1796545592,"model":"fast","object":"chat.completion.chunk","choices":[],"usage":{"completion_tokens":4,"prom
data: [DONE]
```

`stream_options.include_usage`를 켜면 마지막에 `choices`가 빈 조각으로 토큰 수가 옵니다. 스트리밍에서도 비용·rate limit(tpm)을 정확히 세려면 이 값이 필요합니다.

### LAB 2-3. 별명 추가하고 다시 띄우기: 같은 백엔드에 다른 이름

`fast`와 같은 백엔드를 `cheap`이라는 이름으로도 쓰고, 이 별명은 출력 길이를 3단어로 제한합니다. 원본 파일은 두고 사본을 만듭니다.

```bash
cp "$LL_LAB/configs/01-basic.yaml" "$LL_LAB/configs/my-02.yaml"
python3 - "$LL_LAB/configs/my-02.yaml" <<'PY'
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
extra = """  - model_name: cheap                     # 새 별명. 같은 mock-a 를 쓰되 출력 3단어 제한
    litellm_params:
      model: openai/gpt-lab
      api_base: http://mock-a:8000/v1
      api_key: fake-key-a
      max_tokens: 3                      # litellm_params 에 적으면 모든 요청에 기본값으로 들어감
"""
s = s.replace("\ngeneral_settings:", extra + "\ngeneral_settings:")
open(p, "w", encoding="utf-8").write(s)
PY
ll_config my-02.yaml
chat cheap "다섯 단어로 된 아주 긴 문장입니다"
chat fast  "다섯 단어로 된 아주 긴 문장입니다"
```

예상 출력:

<!-- lab: expect -->
```text
LiteLLM 준비됨 (config: my-02.yaml)
[mock-a #2] 다섯 | http://mock-a:8000/v1 | retries=0 fallbacks=0
[mock-a #3] 다섯 단어로 된 아주 긴 문장입니다 | http://mock-a:8000/v1 | retries=0 fallbacks=0
```

같은 백엔드라도 별명마다 기본 파라미터를 다르게 줄 수 있습니다. 실제로는 "요약용은 `max_tokens` 작게, 코드용은 크게"처럼 씁니다.

### LAB 2-4. 설정 실수 세 가지

```bash
chat nothing "없는 별명"
mock b '{"status":503}'
llapi GET /health | jq -c '{healthy_count, unhealthy_count, unhealthy: [.unhealthy_endpoints[] | {model, api_base, err: (.error | tostring | .[0:60])}]}'
mock b reset
curl -s --noproxy '*' "$LL_URL/health/readiness" | jq -c '{status, db, litellm_version}'
```

예상 출력:

<!-- lab: expect -->
```text
HTTP 400 | /chat/completions: Invalid model name passed in model=nothing. Call `/v1/models` to view available models for your key.
{"backend":"mock-b","status":503,"latency_ms":0,"fail_every":1,"context":4096}
{"healthy_count":2,"unhealthy_count":1,"unhealthy":[{"model":"openai/claude-lab","api_base":"http://mock-b:8000/v1","err":"litellm.ServiceUnavailableError: ServiceUnavailableError: Op"}]}
{"backend":"mock-b","status":0}
{"status":"healthy","db":"Not connected","litellm_version":null}
```

| 실수 | 어디서 드러나나 |
| --- | --- |
| 없는 별명 요청 | 요청 시점에 400. 시작할 때는 모름 |
| 백엔드 고장 | `/health`가 실제로 불러 봐야 앎. readiness는 Proxy 자신만 봄 |
| YAML 문법 오류 | 시작 실패. `ll_logs`에 파싱 오류 |

`/health`는 백엔드마다 실제 요청을 보냅니다. 유료 API가 많으면 호출 비용이 생기므로 자주 부르지 말고, `background_health_checks: true` + `health_check_interval`로 주기를 정해 둡니다.

```bash
rm -f "$LL_LAB/configs/my-02.yaml"
ll_down
```

## 6. 제약사항

| 제약 | 무슨 일이 생기나 | 대비 |
| --- | --- | --- |
| 설정은 시작할 때만 읽음 | 파일을 고쳐도 반영 안 됨 | 재시작(롤링), 또는 DB 저장 모델 + `/model/new` |
| `os.environ/`가 없는 값 | 빈 값으로 들어가 런타임에 인증 실패 | 시작 전 환경 변수 점검, `/health`로 확인 |
| `litellm_params`에 적은 값은 기본값 | 클라이언트 요청 값과 겹치면 규칙을 알아야 함 | 강제하려면 가상 키·팀 설정 또는 가드레일 사용 |
| readiness는 백엔드를 안 봄 | 백엔드가 모두 죽어도 Proxy는 "healthy" | 백엔드 상태는 `/health` 또는 06강 `litellm_deployment_state` 지표 |
| 관리 UI·키 관리는 DB 필수 | DB 없으면 `/key/generate` 불가 | 04강처럼 PostgreSQL 연결 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 시작 직후 컨테이너 종료 | `ll_logs 50`, YAML 들여쓰기, `DATABASE_URL` 형식(`postgresql://`) |
| `Invalid model name passed in model=...` | `/v1/models` 목록, 별명 오타, 가상 키의 허용 모델 |
| 스트림이 끝에서 끊김 | 중간 프록시(Nginx 등)의 버퍼링·타임아웃, `stream_timeout` |
| `/health`가 느림 | 백엔드 수 × 응답 시간. `health_check_timeout` 조정 |

## 8. 확인 문제

1. 공급자 키를 `config.yaml`에 직접 적지 않고 `os.environ/`로 적는 이유 두 가지는?
2. 백엔드가 모두 죽었는데 쿠버네티스 readiness probe는 통과했습니다. 왜일까요?
3. `cheap` 별명의 `max_tokens: 3`을 클라이언트가 `max_tokens: 100`으로 보내면 어떻게 될지 확인하려면 어떤 명령을 쓰나요?

<details>
<summary>답</summary>

1. 설정 파일을 Git에 올려도 키가 새지 않음. 키 회전 시 파일 수정 없이 환경 변수(비밀 저장소)만 바꾸면 됨.
2. `/health/readiness`는 Proxy 자신과 DB만 확인하고 백엔드는 부르지 않음.
3. `chat cheap "..." '{"max_tokens":100}'` — `chat`의 세 번째 인자는 요청 본문에 합쳐짐. 결과로 클라이언트 값이 우선하는지 직접 확인.

</details>
