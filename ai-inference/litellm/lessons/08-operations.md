# 08. 운영과 장애 훈련 — 게이트웨이가 아플 때

[← 07 백엔드 연결](07-vllm-backends.md) · [학습 순서](../learning-path.md) · [코스 개요 →](../README.md)

[용어 사전](../glossary.md#운영) · [운영 권장 설정](https://docs.litellm.ai/docs/proxy/prod) · [config 전체 항목](https://docs.litellm.ai/docs/proxy/config_settings) · [Proxy 신뢰성](https://docs.litellm.ai/docs/proxy/reliability) · [Health](https://docs.litellm.ai/docs/proxy/health)

여러 앱에서 동시에 답변이 멈췄다면 공통으로 거치는 게이트웨이부터 확인합니다. 모델 공급자가 느려졌을 때와 PostgreSQL이나 Redis 연결이 끊겼을 때를 나눠 보고, 재시도가 부하를 키우는 경우도 점검합니다.

이 강의를 마치면:

- 운영용 설정(`08-ops.yaml`)의 각 항목이 어떤 장애를 막는지 설명합니다.
- 장애 4가지(느린 공급자, 429 폭주, DB 중지, Redis 중지)를 직접 일으키고 결과를 기록합니다.
- `allow_requests_on_db_unavailable`이 **모르는 키까지 통과시키는** 트레이드오프를 실측으로 확인합니다.
- 운영 점검표로 배포 전 확인 항목을 정리합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 배포별 `timeout` | 한 회선 대기 한도 | 공급자 한 번 호출의 최대 시간(초) |
| `request_timeout` | 전체 통화 한도 | Proxy가 요청 하나에 쓸 전체 상한 |
| 429 폭주 | 통신사 회선 부족 | 공급자가 정한 호출 한도를 넘어 429 응답이 잇따르는 현상입니다. 즉시 재시도하면 요청이 더 몰릴 수 있습니다. |
| fail-open / fail-closed | 정전 시 문 열림 / 잠김 | 의존성 장애 때 요청을 통과시키나 막나 |
| `allow_requests_on_db_unavailable` | 정전 시 출입문 개방 | DB가 죽어도 요청 처리. 키 검증을 못 하므로 **모르는 키도 통과** |
| 회로 차단기(circuit breaker) | 누전 차단기 | Redis 등 의존성이 계속 실패하면 잠시 호출을 멈춤 |
| 롤링 재시작 | 한 대씩 교대 | 설정 변경 시 인스턴스를 하나씩 재시작해 무중단 |
| `LITELLM_SALT_KEY` | 금고 비밀번호 | DB 암호화 키. 바꾸면 저장된 공급자 키를 못 읽음 |

## 2. 구조: 운영 배치

**그림 8-1. 물리 구조: 운영 배치**

```mermaid
flowchart TB
    LB["로드 밸런서 / Ingress<br/>readiness: /health/readiness"] --> P1 & P2 & P3
    subgraph PX["LiteLLM Proxy × N (stateless)"]
        P1["Proxy 1"]
        P2["Proxy 2"]
        P3["Proxy 3"]
    end
    P1 & P2 & P3 --> RD[("Redis<br/>캐시 · rpm/tpm 카운터 · cooldown 공유")]
    P1 & P2 & P3 --> DB[("PostgreSQL<br/>키 · 팀 · SpendLogs")]
    P1 & P2 & P3 --> UP["공급자들<br/>상용 API · vLLM · llm-d"]
    PR["Prometheus · 경보"] -.-> P1 & P2 & P3
    SEC["비밀 저장소<br/>MASTER_KEY · SALT_KEY · 공급자 키"] -.-> PX
```

**그림 8-2. 논리 구조: 공유 상태가 어디에 있나**

```mermaid
flowchart LR
    PX["Proxy 인스턴스들<br/>상태 없음"] --> K["키 · 팀 · 사용액"]
    PX --> C["rpm/tpm 카운터 · cooldown · 캐시"]
    PX --> S["MASTER_KEY · SALT_KEY · 공급자 키"]
    PX --> CFG["모델 목록 · 라우팅 설정"]
    K --> PG[("PostgreSQL")]
    C --> RD[("Redis")]
    S --> SEC[("비밀 저장소")]
    CFG --> FILE[("config.yaml 또는 DB")]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class PX proc
    class PG,RD,SEC,FILE store
```

`08-ops.yaml`의 운영 항목:

| 항목 | 값 | 막는 장애 |
| --- | --- | --- |
| `litellm_params.timeout` | 3 | 느린 공급자에 묶여 있는 시간 |
| `litellm_settings.request_timeout` | 10 | 재시도·fallback까지 합친 전체 대기 |
| `num_retries` / `allowed_fails` / `cooldown_time` | 2 / 2 / 20 | 일시 오류 흡수, 고장 배포 격리 |
| `fallbacks` | `chat → backup` | 공급자 전체 장애 |
| `router_settings.redis_host` | Redis | 인스턴스별로 따로 노는 cooldown·rpm |
| `allow_requests_on_db_unavailable` | true | DB 장애 시 전면 중단 (대신 인증 약화) |
| `proxy_batch_write_at` | 10 | 요청마다 DB 쓰기로 인한 부하 |
| `callbacks: ["prometheus"]` | | 장애를 모르고 지나감 |

## 3. 동작 흐름: 의존성별 장애 시 동작 (이 LAB 실측)

**그림 8-3. 동작 흐름: 의존성별 장애 시 동작**

```mermaid
flowchart LR
    REQ["요청"] --> AUTH{"키 확인"}
    AUTH -->|"DB 정상"| OK1["DB/캐시로 검증"]
    AUTH -->|"DB 중지 +<br/>allow_requests_on_db_unavailable"| OPEN["검증 생략 → 통과<br/>(모르는 키도!)"]
    OK1 & OPEN --> CACHE{"캐시"}
    CACHE -->|"Redis 중지"| MEM["메모리 캐시만 사용<br/>오류 로그, 요청은 계속"]
    CACHE --> ROUTE{"공급자"}
    MEM --> ROUTE
    ROUTE -->|"느림"| TO["timeout → 재시도 → fallback"]
    ROUTE -->|"429"| CD["cooldown → fallback"]
```

## 4. 기능 한눈에: 운영 점검표

| 구분 | 확인 |
| --- | --- |
| 버전 | 고정 태그(`v1.112.2`) 또는 `-stable`/`-lts`. `main-latest`·`-dev` 금지 |
| 비밀 | `LITELLM_MASTER_KEY`·`LITELLM_SALT_KEY`·공급자 키를 비밀 저장소에서 주입, salt는 절대 변경 금지 |
| 인스턴스 | 2대 이상, Redis로 상태 공유, 인스턴스당 워커 수는 CPU에 맞춤 (`--num_workers`) |
| 시간 | 배포 `timeout` × (`num_retries`+1) + fallback < `request_timeout` < 클라이언트 timeout |
| DB | 연결 풀(`database_connection_pool_limit`), SpendLogs 보존 기간, 백업 |
| DB 장애 정책 | `allow_requests_on_db_unavailable`은 사설망 + 상위 인증이 있을 때만 |
| 관측 | `/metrics` 수집, `deployment_state == 2`·실패율·비용 경보 |
| 데이터 | 프롬프트 로깅 여부(`turn_off_message_logging`), 외부 콜백 목적지 |
| 업그레이드 | 스테이징에서 DB 마이그레이션 확인 후 롤링 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　백엔드 장애 시점 → 경로 전환과 정상 회복의 근거

1. **Skydive에 요청** “이 실습에서 ‘백엔드 장애 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요.
3. **결과 확인** **경로 전환과 정상 회복의 근거**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 배포 timeout 3초, num&#95;retries: 2일 때 훈련 1에서 약 6초가 걸린 요청이 생긴 이유를 계산으로 설명하세요. 최악은 몇 초인가요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

DB·Redis·Prometheus를 모두 켭니다.

```bash
source ai-inference/litellm/labs/env.sh
ll_up 08-ops.yaml db cache obs && mock_reset >/dev/null
TIMEFORMAT='  (%Rs)'
```

예상 출력:

<!-- lab: expect -->
```text
LiteLLM 준비됨 (config: 08-ops.yaml)
```

### 훈련 1. 느린 공급자: timeout × 재시도의 곱셈

mock-a가 5초씩 걸리게 합니다. 배포 timeout은 3초입니다. 캐시가 켜져 있으므로 요청마다 문장을 다르게 만듭니다(`$RANDOM`).

```bash
mock a '{"latency_ms":5000}'
for i in 1 2 3 4; do { time chat chat "느림 $i $RANDOM"; } 2>&1; done
mock_stats
mock a reset
```

출력 예시(무작위 선택·타이밍):

```text
{"backend":"mock-a","status":0,"latency_ms":5000,"fail_every":1,"context":4096}
[vllm-mock #1] 느림 1 18205 | http://vllm-mock:8000/v1 | retries=0 fallbacks=1
  (9.460s)
[mock-b #1] 느림 2 8620 | http://mock-b:8000/v1 | retries=0 fallbacks=0
  (0.060s)
[mock-b #2] 느림 3 2820 | http://mock-b:8000/v1 | retries=0 fallbacks=0
  (0.053s)
[mock-b #3] 느림 4 20344 | http://mock-b:8000/v1 | retries=0 fallbacks=0
  (0.056s)
{"backend":"mock-a","requests":3,"served":2,"failures":0,"status":0,"latency_ms":5000}
{"backend":"mock-b","requests":3,"served":3,"failures":0,"status":0,"latency_ms":0}
{"backend":"vllm-mock","requests":1,"served":1,"failures":0,"status":0,"latency_ms":0}
{"backend":"mock-a","status":0}
```

| 관찰 | 해석 |
| --- | --- |
| 0.3초, `retries=0` | 처음부터 mock-b가 뽑힘 |
| 약 3초, `retries=1` | mock-a에서 3초 timeout 1번 → 재시도에서 mock-b |
| 약 6초, `retries=2` | 재시도 때도 mock-a가 또 뽑혀 timeout 2번(3초 × 2) → 세 번째에 mock-b |
| 마지막은 0.05초 | mock-a가 timeout 누적으로 cooldown에 들어가 후보에서 빠짐 (훈련 2의 지표에 `status=408`로 남음) |
| mock-a `requests` 3, `served` 2 | 가짜 서버는 5초 뒤 응답을 완성했지만 Proxy는 이미 떠났음 → **실제 공급자라면 비용은 나가고 답은 버려짐** |

재시도 2번이 모두 느린 배포에 걸리면(또는 배포가 모두 느리면) 3초 × 3 = 9초 뒤 fallback으로 넘어갑니다. 실행할 때마다 무작위 선택이 달라 시간이 다르게 나옵니다.

`timeout`을 너무 작게 잡으면 긴 답변(출력 토큰이 많은 요청)이 매번 잘려 재시도되므로 오히려 비용과 부하가 커집니다. 스트리밍은 첫 조각까지의 시간(`stream_timeout`)을 따로 잡습니다.

### 훈련 2. 429 폭주: 공급자 두 곳 모두 rate limit

```bash
sleep 21   # 훈련 1의 cooldown 이 풀릴 때까지
mock a '{"status":429}'; mock b '{"status":429}'
for i in 1 2 3; do chat chat "429 $i $RANDOM"; done
mock_stats
curl -s --noproxy '*' "$LL_URL/metrics/" -H "Authorization: Bearer $LITELLM_MASTER_KEY" \
  | grep -E '^litellm_deployment_cooled_down_total\{' | sed -E 's/\{.*api_base="([^"]*)".*exception_status="([^"]*)".*\} (.*)/ \1 status=\2 count=\3/'
mock_reset >/dev/null
```

출력 예시(무작위 선택·타이밍):

```text
{"backend":"mock-a","status":429,"latency_ms":0,"fail_every":1,"context":4096}
{"backend":"mock-b","status":429,"latency_ms":0,"fail_every":1,"context":4096}
[vllm-mock #2] 429 1 17763 | http://vllm-mock:8000/v1 | retries=0 fallbacks=1
[vllm-mock #3] 429 2 13465 | http://vllm-mock:8000/v1 | retries=0 fallbacks=1
[vllm-mock #4] 429 3 32051 | http://vllm-mock:8000/v1 | retries=0 fallbacks=1
{"backend":"mock-a","requests":3,"served":1,"failures":3,"status":429,"latency_ms":0}
{"backend":"mock-b","requests":6,"served":3,"failures":3,"status":429,"latency_ms":0}
{"backend":"vllm-mock","requests":4,"served":4,"failures":0,"status":0,"latency_ms":0}
litellm_deployment_cooled_down_total http://mock-a:8000/v1 status=408 count=1.0
litellm_deployment_cooled_down_total http://mock-b:8000/v1 status=429 count=1.0
litellm_deployment_cooled_down_total http://mock-a:8000/v1 status=429 count=1.0
```

429는 재시도해도 곧 다시 429일 가능성이 큽니다. cooldown이 그 배포를 쉬게 하고 fallback이 요청을 살립니다. 공급자 429가 잦다면 재시도를 늘리기보다 **배포(계정·리전)를 늘리고** 배포마다 `rpm`·`tpm`을 적어 `usage-based-routing-v2`로 한도 안에서 나누는 것이 근본 대책입니다.

### 훈련 3. DB 중지: 열어 둘 것인가 막을 것인가

```bash
sleep 21
K=$(llapi POST /key/generate '{"key_alias":"app","models":["chat"]}' | jq -r .key)
LL_KEY=$K chat chat "DB 정상 $RANDOM"
docker compose -f "$LL_LAB/compose.yaml" stop postgres >/dev/null 2>&1; echo "== PostgreSQL 중지"
LL_KEY=$K chat chat "DB 다운, 발급된 키 $RANDOM"
LL_KEY=sk-never-issued chat chat "DB 다운, 발급한 적 없는 키 $RANDOM"
llapi POST /key/generate '{"key_alias":"new"}' | jq -c '{error: .error.message}' | cut -c1-120
curl -s --noproxy '*' "$LL_URL/health/readiness" | jq -c '{status, db}'
docker compose -f "$LL_LAB/compose.yaml" start postgres >/dev/null 2>&1; echo "== PostgreSQL 재시작"
for i in $(seq 12); do sleep 5; [ "$(curl -s --noproxy '*' "$LL_URL/health/readiness" | jq -r .db)" = connected ] && break; done
curl -s --noproxy '*' "$LL_URL/health/readiness" | jq -c '{status, db}'
llapi POST /key/generate '{"key_alias":"after"}' | jq -c '{key_alias}'
```

출력 예시(무작위 선택·타이밍):

```text
[mock-b #1] DB 정상 2403 | http://mock-b:8000/v1 | retries=0 fallbacks=0
== PostgreSQL 중지
[mock-a #1] DB 다운, 발급된 키 20086 | http://mock-a:8000/v1 | retries=0 fallbacks=0
[mock-b #2] DB 다운, 발급한 적 없는 키 7776 | http://mock-b:8000/v1 | retries=0 fallbacks=0
{"error":"Can't reach database server at `postgres`:`5432`\n\nPlease make sure your database server is running at `postg
{"status":"healthy","db":"disconnected"}
== PostgreSQL 재시작
{"status":"healthy","db":"connected"}
{"key_alias":"after"}
```

| 관찰 | 해석 |
| --- | --- |
| 발급된 키 요청 성공 | DB 없이도 처리 (`allow_requests_on_db_unavailable: true`) |
| **발급한 적 없는 키도 성공** | 키를 DB에서 확인할 수 없으니 통과시킴. 이 설정의 대가 |
| 키 발급 실패 | 관리 기능은 DB가 있어야 함 |
| readiness는 여전히 `healthy`, `db: disconnected` | 로드 밸런서가 Proxy를 빼지 않음 (이 설정에서 의도한 동작) |
| 재연결까지 수십 초 | DB 클라이언트가 다시 붙는 동안 관리 API 500 |

이 설정은 [공식 문서](https://docs.litellm.ai/docs/proxy/prod)에서도 "Proxy가 외부에 노출되지 않은 VPC 안에 있을 때"를 전제로 합니다. 인터넷에 노출된 게이트웨이라면 끄고(fail-closed), DB를 고가용성으로 운영하는 편이 맞습니다. 어느 쪽이든 **팀이 정하고 문서로 남길 결정**입니다.

### 훈련 4. Redis 중지: 캐시·카운터가 사라질 때

```bash
{ time chat chat "Redis 캐시 확인"; } 2>&1
{ time chat chat "Redis 캐시 확인"; } 2>&1
docker compose -f "$LL_LAB/compose.yaml" stop redis >/dev/null 2>&1; echo "== Redis 중지"
{ time chat chat "Redis 캐시 확인"; } 2>&1
{ time chat chat "Redis 다운 새 질문 $RANDOM"; } 2>&1
curl -s --noproxy '*' "$LL_URL/cache/ping" -H "Authorization: Bearer $LITELLM_MASTER_KEY" | jq -r '.error.message // .status' | cut -c1-60
ll_logs 60 | grep -ciE 'redis' | sed 's/^/Redis 관련 로그 줄 수: /'
docker compose -f "$LL_LAB/compose.yaml" start redis >/dev/null 2>&1; echo "== Redis 재시작"
sleep 3; { time chat chat "Redis 복구 $RANDOM"; } 2>&1
```

출력 예시(무작위 선택·타이밍):

```text
[mock-a #2] Redis 캐시 확인 | http://mock-a:8000/v1 | retries=0 fallbacks=0
  (0.052s)
[mock-a #2] Redis 캐시 확인 | http://mock-b:8000/v1 | retries=0 fallbacks=0
  (0.049s)
== Redis 중지
[mock-a #2] Redis 캐시 확인 | http://mock-a:8000/v1 | retries=0 fallbacks=0
  (0.039s)
[mock-b #3] Redis 다운 새 질문 24899 | http://mock-b:8000/v1 | retries=0 fallbacks=0
  (0.048s)
{"message": "Service Unhealthy", "litellm_cache_params": "{\
Redis 관련 로그 줄 수: 7
== Redis 재시작
[mock-b #4] Redis 복구 23972 | http://mock-b:8000/v1 | retries=0 fallbacks=0
  (0.040s)
```

| 관찰 | 해석 |
| --- | --- |
| Redis가 죽어도 캐시 답이 나옴 | 메모리 + Redis 2단 캐시(DualCache)의 메모리 쪽에 남아 있음. 다른 인스턴스에는 없음 |
| 캐시 답인데 api-base 헤더가 mock-b | 캐시 적중 응답의 `x-litellm-model-api-base`는 실제 생성한 백엔드가 아닐 수 있음. 내용의 `#번호`가 그대로인 것으로 캐시임을 판단 |
| 새 질문도 정상 처리 | Redis 장애는 fail-open: 캐시·공유 카운터만 잃고 요청은 계속 |
| `/cache/ping` 실패, 로그에 Redis 오류 | 관측으로만 알 수 있음. 경보 필요 |
| 숨은 영향 | 그동안 rpm/tpm·cooldown이 인스턴스별로 따로 계산됨 → 한도가 느슨해짐 |

### 정리

```bash
ll_reset
```

## 6. 제약사항

| 제약 | 무슨 일이 생기나 | 대비 |
| --- | --- | --- |
| 게이트웨이 = 단일 장애점 | Proxy 전체가 죽으면 모든 AI 기능 중단 | 다중 인스턴스·다중 AZ, 클라이언트에 직접 호출 비상 경로(선택) |
| timeout 뒤에도 공급자 과금 | 버린 응답도 공급자는 생성·과금 | timeout을 출력 길이에 맞춤, `max_tokens` 제한 |
| DB fail-open은 인증 약화 | 모르는 키 통과 | 사설망 전용, 상위 인증(mTLS·IAM)과 함께 |
| Redis fail-open은 한도 약화 | 장애 동안 rpm·예산 통제 느슨 | Redis 고가용성, 장애 경보 |
| 잦은 릴리스·DB 마이그레이션 | 업그레이드 때 스키마 변경 | 스테이징 검증, 롤백 시 DB 호환성 확인 |
| 설정 재시작 필요 | 설정 변경마다 재시작 | 롤링 재시작, DB 저장 모델 |

## 7. 문제 해결: 증상 → 첫 확인

| 증상 | 먼저 볼 것 | 이 코스 |
| --- | --- | --- |
| 모든 요청 429 `No deployments available` | 그룹 전체 cooldown → `litellm_deployment_state`, 공급자 상태 | 03, 06 |
| 응답이 수 초씩 느려짐 | `x-litellm-attempted-retries`, 배포 timeout, 공급자 지연 지표 | 훈련 1 |
| 비용이 갑자기 증가 | `litellm_spend_metric_total` by 키·모델, 캐시 적중 감소, fallback이 비싼 모델로 | 04, 05, 06 |
| 관리 API 500 | DB 연결 (`/health/readiness`의 `db`) | 훈련 3 |
| rpm 한도가 안 먹음 | Redis 연결, 인스턴스 수 | 훈련 4 |
| 업그레이드 후 시작 실패 | 로그의 Prisma 마이그레이션 오류, 버전 고정 | 02 |

## 8. 확인 문제

1. 배포 timeout 3초, `num_retries: 2`일 때 훈련 1에서 약 6초가 걸린 요청이 생긴 이유를 계산으로 설명하세요. 최악은 몇 초인가요?
2. 인터넷에 공개된 게이트웨이에서 `allow_requests_on_db_unavailable: true`가 위험한 이유는?
3. Redis가 30분 동안 죽어 있었습니다. 그동안 어떤 통제가 약해졌을지 두 가지를 말하세요.

<details>
<summary>답</summary>

1. 첫 시도와 재시도가 모두 mock-a(5초 지연)에 걸리면 3초 timeout이 2번(6초), 세 번째 시도가 mock-b면 즉시 성공. 세 번 모두 느린 배포였다면 3 × 3 = 9초 뒤 fallback. 몇 번 걸리는지는 그 순간의 무작위 선택과 cooldown 상태에 따라 다름.
2. DB를 못 보면 키가 진짜인지 확인할 수 없어 발급하지 않은 키도 통과함. 누구든 임의의 `sk-...`로 공급자 비용을 쓸 수 있음.
3. 여러 인스턴스 사이의 rpm/tpm 카운터 공유(한도가 인스턴스 수만큼 느슨), cooldown 공유(다른 인스턴스는 고장 배포를 계속 호출), 캐시 공유(적중률 하락 → 비용 증가).

</details>
