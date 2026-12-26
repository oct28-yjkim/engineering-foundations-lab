# 00. LiteLLM 한눈에 보기 — SDK와 Proxy, 첫 요청

[학습 순서](../learning-path.md) · [다음: 01 SDK →](01-sdk.md)

[용어 사전](../glossary.md) · [LiteLLM 문서 홈](https://docs.litellm.ai/) · [AI Gateway(Proxy) 개요](https://docs.litellm.ai/docs/simple_proxy)

고객 문의를 분류할 때는 빠른 모델을 쓰고, 긴 문서를 요약할 때는 다른 회사의 모델을 쓰려 합니다. 공급자를 바꿀 때마다 앱 곳곳에 들어간 주소와 인증 방법을 고쳐야 한다면 다음 모델을 시험해 보기부터 망설여지겠죠.

그래서 앱에서는 모델을 `fast`와 `smart`라는 별명으로 부르고, 별명마다 어느 서버로 보낼지를 한곳에 적어 봅니다. 이 역할을 하는 **LiteLLM**을 파이썬 코드 안에서 함수로 쓸 수도 있고(SDK), 여러 앱이 함께 쓰는 서버로 띄울 수도 있습니다(Proxy).

첫 실습의 서버는 질문에 답하는 대신 자기 이름을 붙여서 그대로 돌려줍니다. 덕분에 답변 내용만 보고 어느 모델이 처리했을지 짐작할 필요가 없습니다. Docker로 띄운 가짜 공급자 세 곳을 쓰므로 유료 API 키도 필요 없습니다.

이 강의를 마치면:

- SDK와 Proxy가 각각 어디에 놓이고 무엇을 하는지 그림으로 설명합니다.
- Docker로 가짜 공급자 3개와 Proxy를 띄우고, `curl`로 첫 요청을 보냅니다.
- 응답 헤더 `x-litellm-*`에서 "어느 백엔드가 처리했나, 재시도·fallback이 있었나"를 읽습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 공급자(provider) | 통신사 | 요청을 받아 모델을 실행하는 서비스나 서버입니다. OpenAI, Anthropic, Bedrock, 자체 vLLM 등이 있습니다. |
| OpenAI 형식 | 공용 콘센트 규격 | `POST /v1/chat/completions` + `messages` 배열. LiteLLM은 입력·출력을 모두 이 모양으로 맞춤 |
| SDK | 멀티 어댑터 | 앱 안에서 `litellm.completion(...)`으로 호출하는 라이브러리입니다. 공급자마다 다른 요청 형식을 맞춰 줍니다. |
| Proxy (AI Gateway) | 회사 공용 교환기 | `litellm --config config.yaml`로 띄우는 HTTP 서버. 클라이언트는 OpenAI SDK 그대로 주소만 바꿔 씀 |
| 모델 이름(`model_name`) | 내선 번호 | 클라이언트가 부르는 별명(`fast`, `smart`). 실제 공급자·모델은 설정 파일이 결정 |
| 배포(deployment) | 내선에 연결된 실제 회선 | `model_name` 하나 아래 붙은 실제 공급자 설정 한 줄. 같은 이름에 여러 개를 붙이면 부하 분산 |
| 마스터 키 | 관리자 열쇠 | `sk-`로 시작하는 Proxy 관리자 키. 가상 키 발급 등 모든 권한 |
| 가짜 공급자(mock) | 연습용 교환기 | 이 코스의 `labs/mockllm.py`. OpenAI 호환 API를 흉내 내고, 오류·지연을 마음대로 일으킴 (무료, API 키 불필요) |

## 2. 구조

**그림 0-1. 논리 구조: SDK와 Proxy 두 가지 사용법과 Proxy 안 단계**

```mermaid
flowchart LR
    subgraph APP["내 애플리케이션"]
        A1["파이썬 코드<br/>litellm.completion()"]
        A2["아무 언어<br/>OpenAI SDK · curl"]
    end
    A1 -->|"SDK: 프로세스 안에서 번역"| P1
    A2 -->|"HTTP :4000<br/>Authorization: Bearer sk-..."| GW
    subgraph GW["LiteLLM Proxy (AI Gateway)"]
        AUTH["인증·가상 키<br/>예산·rate limit"]
        R["Router<br/>부하 분산·재시도·fallback"]
        C["캐시"]
        L["로그·지표 콜백"]
        AUTH --> C --> R --> L
    end
    R --> P1["공급자 A<br/>(LAB: mock-a)"]
    R --> P2["공급자 B<br/>(LAB: mock-b)"]
    R --> P3["자체 vLLM<br/>(LAB: vllm-mock)"]
    GW -.-> DB[("PostgreSQL<br/>키·사용량")]
    GW -.-> RD[("Redis<br/>캐시·공유 카운터")]
```

**그림 0-2. 물리 구조: 이 코스 LAB의 compose 배치**

```mermaid
flowchart TB
    CL["내 셸<br/>curl · OpenAI SDK"] -- "127.0.0.1:4000" --> LT
    subgraph NET["compose 네트워크"]
        LT["컨테이너 litellm<br/>litellm/litellm:v1.112.2"]
        MA["mock-a<br/>가짜 공급자 (8001)"]
        MB["mock-b (8002)"]
        MV["vllm-mock (8003)<br/>문맥 128"]
        PG[("postgres<br/>profile db")]
        RD[("redis<br/>profile cache")]
        PR["prometheus<br/>profile obs"]
    end
    LT --> MA
    LT --> MB
    LT --> MV
    LT -.-> PG
    LT -.-> RD
    PR -. "scrape" .-> LT
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class CL ext
    class LT,MA,MB,MV,PR proc
    class PG,RD store
```

| 구성 | 하는 일 | 이 코스에서 |
| --- | --- | --- |
| SDK (`litellm` 패키지) | 함수 호출 하나를 공급자별 HTTP 요청으로 번역, 응답을 OpenAI 모양으로 되돌림 | 01강. Proxy 컨테이너 안의 파이썬으로 실행(`llpy`) |
| Router | 같은 `model_name`의 배포 여러 개 중 하나를 고르고, 실패하면 재시도·fallback | 03강. SDK에서도 `litellm.Router`로 단독 사용 가능 |
| Proxy 서버 | SDK + Router 위에 FastAPI HTTP 서버, 인증, 관리 API를 얹은 것 | 02강부터 계속 |
| PostgreSQL | 가상 키·팀·사용자·사용 기록(`LiteLLM_SpendLogs`) 저장 | 04·06·08강 |
| Redis | 응답 캐시, 여러 Proxy 인스턴스 사이의 rate limit·cooldown 공유 | 05·08강 |
| 콜백 | 요청이 끝날 때 Prometheus·Langfuse·OpenTelemetry 등으로 기록 | 06강 |

LAB 컨테이너 (`labs/compose.yaml`):

| 컨테이너 | 역할 | 주소(내 PC에서) |
| --- | --- | --- |
| `mock-a` | 공급자 A 흉내, 모델 `gpt-lab` | `127.0.0.1:8001` (조작용) |
| `mock-b` | 공급자 B 흉내, 모델 `claude-lab` | `127.0.0.1:8002` |
| `vllm-mock` | vLLM 흉내, 모델 `lab-model`, 문맥 128 토큰 | `127.0.0.1:8003` |
| `litellm` | Proxy, 이미지 `litellm/litellm:v1.112.2` | `127.0.0.1:4000` |
| `postgres` · `redis` · `prometheus` | 필요한 강의에서만 켬 (`db` `cache` `obs`) | Redis `:6379`, Prometheus `:9090` |

## 3. 동작 흐름: Proxy가 요청 하나를 처리하는 순서

**그림 0-3. 동작 흐름: Proxy가 요청 하나를 처리하는 순서**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant P as LiteLLM Proxy
    participant R as Router
    participant M as mock-a (공급자)
    C->>P: POST /v1/chat/completions<br/>model=fast, Bearer sk-lab-master
    P->>P: 키 확인 (마스터 키 or 가상 키 → 허용 모델·예산·rpm)
    P->>P: 캐시 조회 (켜져 있으면)
    P->>R: model_name "fast" 의 배포 목록에서 하나 선택
    R->>M: POST http://mock-a:8000/v1/chat/completions<br/>model=gpt-lab, api_key=fake-key-a
    M-->>R: 200 + usage(토큰 수)
    R->>R: 비용 계산 (토큰 × 단가)
    R-->>P: OpenAI 형식 응답
    P-->>C: 200 + x-litellm-model-api-base, x-litellm-attempted-retries ...
    P--)P: 비동기: 사용 기록·지표 콜백
```

핵심은 **클라이언트가 실제 공급자·키를 전혀 모른다**는 점입니다. 클라이언트는 `fast`라는 별명과 Proxy 키만 알고, 실제 주소(`api_base`)와 공급자 키(`api_key`)는 Proxy 설정에만 있습니다.

## 4. 기능 한눈에

| 기능 | 어디서 | 대표 설정·명령 | 강의 |
| --- | --- | --- | --- |
| 공급자 통일 | SDK·Proxy | `model: openai/...`, `anthropic/...`, `hosted_vllm/...` | 01, 07 |
| 스트리밍 | SDK·Proxy | `stream: true` → SSE | 01, 02 |
| 예외 통일 | SDK·Proxy | `litellm.RateLimitError`, `ContextWindowExceededError` | 01 |
| 부하 분산 | Router | 같은 `model_name`에 배포 여러 개, `routing_strategy` | 03 |
| 재시도·fallback·cooldown | Router | `num_retries`, `fallbacks`, `allowed_fails`, `cooldown_time` | 03, 08 |
| 가상 키·팀·예산·rate limit | Proxy + DB | `/key/generate`, `max_budget`, `rpm_limit`, `tpm_limit` | 04 |
| 캐시 | Proxy + Redis | `litellm_settings.cache: true` | 05 |
| 지표·로그 | Proxy | `callbacks: ["prometheus"]`, `/spend/logs` | 06 |
| 자체 모델 연결 | Proxy | `hosted_vllm/<모델>`, `api_base` | 07 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　요청에 붙인 모델명 → 실제 요청을 받은 백엔드

1. **Skydive에 요청** “이 실습에서 ‘요청에 붙인 모델명’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 0-1. 첫 요청: 별명으로 부르면 Proxy가 실제 공급자를 고른다’입니다.
3. **결과 확인** **실제 요청을 받은 백엔드**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 팀원 5명이 각자 SDK로 공급자를 부를 때와 Proxy를 둘 때, 공급자 키는 각각 몇 곳에 있나요?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 준비

처음이라면 [LAB 환경 준비](../labs/README.md)에서 Docker를 설치합니다. 모든 명령은 **저장소 루트**에서 실행합니다.

```bash
source ai-inference/litellm/labs/env.sh
ll_up 01-basic.yaml          # 가짜 공급자 3개 + Proxy. 처음엔 이미지 받느라 1~3분
```

예상 출력:

<!-- lab: expect -->
```text
LiteLLM 준비됨 (config: 01-basic.yaml)
```

### LAB 0-1. 첫 요청: 별명으로 부르면 Proxy가 실제 공급자를 고른다

```bash
mock_reset >/dev/null
chat fast  "안녕, LiteLLM"
chat smart "반가워"
```

예상 출력:

<!-- lab: expect -->
```text
[mock-a #1] 안녕, LiteLLM | http://mock-a:8000/v1 | retries=0 fallbacks=0
[mock-b #1] 반가워 | http://mock-b:8000/v1 | retries=0 fallbacks=0
```

`chat`은 `env.sh`의 함수로 `응답 | 처리한 백엔드 주소 | 재시도·fallback 횟수`를 한 줄로 보여 줍니다. 가짜 공급자는 받은 질문을 `[백엔드이름 #요청번호]`와 함께 되돌립니다. `fast`는 mock-a로, `smart`는 mock-b로 갔습니다. 설정 파일 `labs/configs/01-basic.yaml`이 그렇게 정했기 때문입니다.

여기까지는 실습 도우미가 결과를 보기 좋게 골라 줬습니다. 이제 도우미를 거치지 않고 요청을 보내도 어느 서버가 처리했는지 알아낼 수 있을까요? 다음에는 응답에 함께 붙어 오는 정보인 헤더를 살펴봅니다.

### LAB 0-2. 같은 요청을 curl로 직접: 응답 헤더 읽기

```bash
curl -s --noproxy '*' -D - -o /tmp/ll-body.json "$LL_URL/v1/chat/completions" \
  -H "Authorization: Bearer $LITELLM_MASTER_KEY" -H 'Content-Type: application/json' \
  -d '{"model":"fast","messages":[{"role":"user","content":"헤더 보기"}]}' \
  | grep -iE '^x-litellm-(model-name|model-api-base|model-group|version|attempted|response-duration|overhead)'
jq -c '{model, content: .choices[0].message.content, usage}' /tmp/ll-body.json
```

예상 출력:

<!-- lab: expect -->
```text
x-litellm-model-name: openai/gpt-lab
x-litellm-model-api-base: http://mock-a:8000/v1
x-litellm-version: 1.112.2
x-litellm-response-duration-ms: 14.29605484008789
x-litellm-overhead-duration-ms: 12.4199
x-litellm-model-group: fast
x-litellm-attempted-retries: 0
x-litellm-attempted-fallbacks: 0
{"model":"fast","content":"[mock-a #2] 헤더 보기","usage":{"completion_tokens":4,"prompt_tokens":1,"total_tokens":5}}
```

| 헤더 | 뜻 |
| --- | --- |
| `x-litellm-model-group` | 클라이언트가 부른 별명(`model_name`) |
| `x-litellm-model-name` · `-api-base` | 실제로 호출한 공급자 모델과 주소 |
| `x-litellm-attempted-retries` · `-fallbacks` | 재시도·fallback 횟수 (03강에서 0이 아닌 값을 봄) |
| `x-litellm-response-duration-ms` · `-overhead-duration-ms` | 전체 시간과 그중 LiteLLM 자신이 쓴 시간 |

응답 본문의 `model`은 공급자 모델(`gpt-lab`)이 아니라 클라이언트가 부른 별명(`fast`)입니다. 클라이언트에게 내부 구성을 숨기는 동작입니다.

### LAB 0-3. 키가 없으면? 클라이언트가 볼 수 있는 모델은?

```bash
curl -s --noproxy '*' -o /dev/null -w 'no key -> HTTP %{http_code}\n' "$LL_URL/v1/models"
llapi GET /v1/models | jq -c '[.data[].id]'
```

예상 출력:

<!-- lab: expect -->
```text
no key -> HTTP 401
["fast","smart"]
```

Proxy는 마스터 키 또는 가상 키가 없으면 401을 돌려줍니다. `/v1/models`는 OpenAI와 같은 경로라서 OpenAI SDK의 `client.models.list()`가 그대로 동작합니다.

### LAB 0-4. 같은 일을 SDK로: 서버 없이 함수 하나로

Proxy 컨테이너 안에 이미 `litellm` 패키지가 있으므로, `llpy`로 그 파이썬을 빌려 씁니다(내 PC에 pip 설치 불필요).

```bash
llpy <<'PY'
import litellm
r = litellm.completion(
    model="openai/gpt-lab",                 # 공급자/모델
    api_base="http://mock-a:8000/v1",       # 공급자 주소
    api_key="fake-key-a",                   # 공급자 키 (SDK 를 쓰면 내 코드가 키를 들고 있어야 함)
    messages=[{"role": "user", "content": "SDK 로 직접"}],
)
print(r.choices[0].message.content, "| tokens:", r.usage.total_tokens)
PY
```

예상 출력:

<!-- lab: expect -->
```text
[mock-a #3] SDK 로 직접 | tokens: 7
```

SDK는 **공급자 키를 내 코드가 직접 가진다**는 점이 Proxy와 가장 크게 다릅니다. 팀원 10명이 SDK를 쓰면 공급자 키가 10곳에 퍼지고, 사용량도 10곳에서 따로 셉니다. 이것이 Proxy를 두는 가장 흔한 이유입니다.

### 정리

```bash
ll_down
```

## 6. 제약사항

| 제약 | 무슨 일이 생기나 | 대비 |
| --- | --- | --- |
| 번역은 "공통분모" 중심 | 공급자 고유 기능(예: 특정 캐시 제어, 새 파라미터)은 이름이 다르거나 늦게 지원됨 | 공급자 문서의 [지원 파라미터 표](https://docs.litellm.ai/docs/completion/input) 확인, 필요하면 공급자 전용 파라미터를 그대로 전달(pass-through) |
| Proxy가 한 홉 더 생김 | 지연이 수~수십 ms 늘고, Proxy가 죽으면 모든 LLM 호출이 멈춤 | 여러 인스턴스 + 로드 밸런서, `/health/readiness` 감시 (08강) |
| 릴리스가 매우 잦음 | 하루에도 여러 버전이 나옴(`-dev`, `-rc`, `-stable`, `-lts` 태그) | 운영은 `vX.Y.Z` 고정 태그 또는 `-stable`·`-lts`. 이 코스는 `v1.112.2` 고정 |
| 일부 기능은 Enterprise | SSO, 감사 로그 일부, 세밀한 가드레일 등은 유료 라이선스 | 이 코스는 오픈소스 기능만 사용. [Enterprise 기능 목록](https://docs.litellm.ai/docs/proxy/enterprise) |
| 비용 계산은 "추정" | LiteLLM의 가격표와 공급자 청구서가 다를 수 있음 | 청구서와 주기적으로 대조, 자체 단가는 `model_info`로 덮어씀 (04강) |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `ll_up`이 120초 안에 안 뜸 | `ll_logs` — 설정 파일 YAML 오류, DB 연결 실패가 가장 흔함 |
| `HTTP 401` | `Authorization: Bearer` 헤더, 키 앞의 `sk-` |
| `HTTP 400 ... Invalid model name` | 요청의 `model`이 설정의 `model_name`과 다름. `llapi GET /v1/models`로 확인 |
| 포트 4000 충돌 | `ss -ltnp`로 4000번을 쓰는 프로세스를 찾아 종료, 또는 compose의 포트 변경 |
| 시작 로그에 `Failed to fetch remote model cost map` | 인터넷 가격표를 못 받은 것. LAB은 `LITELLM_LOCAL_MODEL_COST_MAP=True`로 이미지 안의 사본을 씀 |

## 8. 확인 문제

1. 팀원 5명이 각자 SDK로 공급자를 부를 때와 Proxy를 둘 때, 공급자 키는 각각 몇 곳에 있나요?
2. 응답 본문의 `model`이 `fast`로 나오는 이유는?
3. `x-litellm-overhead-duration-ms`가 갑자기 커졌다면 어디를 의심하나요?

<details>
<summary>답</summary>

1. SDK: 5곳(각자의 코드·환경 변수). Proxy: 1곳(Proxy 설정). 클라이언트는 Proxy가 발급한 가상 키만 가짐.
2. Proxy는 클라이언트가 부른 별명(`model_name`)으로 응답을 돌려줘 내부 공급자 구성을 숨기기 때문. 실제 모델은 `x-litellm-model-name` 헤더에 있음.
3. 공급자가 아니라 LiteLLM 자신: DB·Redis 지연(키 확인·rate limit 카운터), 콜백, CPU 부족. 08강의 운영 점검표 참고.

</details>
