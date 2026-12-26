# 05. 캐싱 — 같은 질문에 두 번 돈 내지 않기

[← 04 가상 키·예산·rate limit](04-virtual-keys-budgets.md) · [학습 순서](../learning-path.md) · [다음: 06 관측 →](06-observability.md)

[용어 사전](../glossary.md#캐시) · [Proxy 캐싱](https://docs.litellm.ai/docs/proxy/caching) · [SDK 캐싱](https://docs.litellm.ai/docs/caching/all_caches)

질문이 들어오면 Proxy는 모델 이름, 메시지, 설정값으로 **캐시 키**를 만듭니다. 이 키에 해당하는 응답이 아직 유효하면 저장된 답을 돌려줍니다. 답을 얼마나 오래 쓸지, 언제 새로 받아야 할지도 정할 수 있습니다.

이 강의를 마치면:

- 같은 요청 3번에 공급자 호출이 1번뿐인 것을 백엔드 통계로 확인합니다.
- 캐시 키 헤더와 Redis 안의 키·TTL을 직접 봅니다.
- 요청 하나만 캐시를 건너뛰게(`no-cache`) 합니다.
- 언제 캐시가 위험한지(개인화 답, 온도 높은 생성) 판단합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 응답 캐시 | 자주 묻는 질문 답안지 | 같은 요청에 다시 쓸 수 있도록 보관한 응답입니다. 재사용하면 공급자를 새로 호출하는 비용과 대기 시간이 줄어듭니다. |
| 캐시 키 | 답안지 인덱스 | 모델·messages·temperature 등으로 만든 해시. 헤더 `x-litellm-cache-key` |
| `ttl` | 유통기한 | 저장 후 몇 초 동안 유효한지 |
| `local` 캐시 | 개인 수첩 | Proxy 프로세스 메모리. 인스턴스끼리 공유 안 됨 |
| `redis` 캐시 | 공용 게시판 | 여러 Proxy가 같이 씀. 운영 기본 |
| 의미 캐시(semantic) | 비슷한 질문도 같은 답 | 질문을 임베딩해 유사도가 기준 이상이면 재사용. 임베딩 비용·오답 위험 |
| `no-cache` / `no-store` | 이번만 답안지 무시 / 이번 답은 적지 않기 | 요청 본문 `"cache": {"no-cache": true}` |
| 공급자 프롬프트 캐시 | 공급자 쪽 할인 | Anthropic·OpenAI의 입력 토큰 캐시 할인. LiteLLM 응답 캐시와 별개 |

## 2. 구조

**그림 5-1. 논리 구조: 메모리·Redis 캐시 조회 순서**

```mermaid
flowchart LR
    C["요청"] --> K["캐시 키 계산<br/>model + messages + 파라미터"]
    K --> L1{"메모리(DualCache)<br/>에 있나?"}
    L1 -->|"있음"| HIT["저장된 응답 반환<br/>공급자 호출 없음"]
    L1 -->|"없음"| L2{"Redis 에 있나?"}
    L2 -->|"있음"| HIT
    L2 -->|"없음"| P["공급자 호출"]
    P --> S["응답을 Redis·메모리에 ttl 과 함께 저장"]
    S --> R["응답 반환"]
```

**그림 5-2. 물리 구조: 메모리 캐시와 Redis 컨테이너**

```mermaid
flowchart TB
    subgraph P1["Proxy 인스턴스 1"]
        M1[("메모리 캐시<br/>이 프로세스 안에서만")]
    end
    subgraph P2["Proxy 인스턴스 2"]
        M2[("메모리 캐시")]
    end
    RD[("컨테이너 redis (profile cache)<br/>127.0.0.1:6379 · 인스턴스끼리 공유")]
    M1 -- "없으면" --> RD
    M2 -- "없으면" --> RD
    RD -- "없으면 공급자 호출" --> UP["공급자"]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class M1,M2,RD store
    class UP ext
```

| 저장소 (`cache_params.type`) | 공유 | 쓰는 곳 |
| --- | --- | --- |
| `local` | 안 됨 (프로세스별) | 개발, 인스턴스 1대 |
| `redis` | 됨 | 운영 기본. rate limit 카운터·cooldown도 같은 Redis 사용 가능 |
| `redis-semantic` · `qdrant-semantic` | 됨 | FAQ처럼 표현만 다른 같은 질문이 많을 때. 임베딩 모델 필요 ([Qdrant 코스](../../../search/qdrant/README.md)) |
| `s3` · `gcs` · `disk` | 됨 | 오래 보관, 큰 응답 |

LiteLLM 내부는 메모리 + Redis 2단(DualCache)입니다. 그래서 Redis가 잠깐 죽어도 이 인스턴스가 최근에 본 응답은 메모리에서 나갑니다(08강 훈련 4).

## 3. 동작 흐름

**그림 5-3a. 동작 흐름: 첫 질문의 응답을 캐시에 저장**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant P as Proxy
    participant R as Redis
    participant M as mock-a
    C->>P: "캐시 질문" (1번째)
    P->>R: GET 캐시키
    R-->>P: 없음
    P->>M: 요청
    M-->>P: "[mock-a #1] 캐시 질문"
    P->>R: SET 캐시키 응답 EX 60
    P-->>C: 응답
```

첫 응답이 캐시에 남았습니다. 이제 똑같은 질문을 다시 보냅니다.

**그림 5-3b. 동작 흐름: 같은 질문에 저장된 응답 반환**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant P as Proxy
    participant R as Redis
    C->>P: "캐시 질문" (2번째)
    P->>R: GET 캐시키
    R-->>P: 있음
    P-->>C: 같은 응답 (#1 그대로, mock-a 호출 없음)
```

## 4. 기능 한눈에

| 하고 싶은 일 | 방법 |
| --- | --- |
| 캐시 켜기 | `litellm_settings.cache: true` + `cache_params` |
| 유효 시간 | `cache_params.ttl` (초), 요청마다 `"cache": {"ttl": 30}` |
| 이번 요청만 캐시 무시 | `"cache": {"no-cache": true}` |
| 이번 응답은 저장 안 함 | `"cache": {"no-store": true}` |
| 오래된 캐시 거부 | `"cache": {"s-maxage": 10}` (10초보다 오래된 건 무시) |
| 기본은 끄고 요청마다 켜기 | `cache_params.mode: default_off` + 요청 `"cache": {"use-cache": true}` |
| 대상 호출 종류 | `supported_call_types: ["acompletion", "aembedding", ...]` |
| 상태 확인 | `GET /cache/ping` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 입력의 반복 → 캐시 적중과 실제 호출 수

1. **Skydive에 요청** “이 실습에서 ‘같은 입력의 반복’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 5-1. 세 번 물어도 공급자는 한 번’입니다.
3. **결과 확인** **캐시 적중과 실제 호출 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 사내 챗봇에서 "오늘 내 휴가 남은 날짜는?"을 캐시하면 무슨 일이 생기나요?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-inference/litellm/labs/env.sh
ll_up 05-cache.yaml cache && mock_reset >/dev/null
curl -s --noproxy '*' "$LL_URL/cache/ping" -H "Authorization: Bearer $LITELLM_MASTER_KEY" | jq -c '{status, cache_type}'
```

예상 출력:

<!-- lab: expect -->
```text
LiteLLM 준비됨 (config: 05-cache.yaml)
{"status":"healthy","cache_type":"redis"}
```

### LAB 5-1. 세 번 물어도 공급자는 한 번

```bash
for i in 1 2 3; do chat fast "캐시 질문"; done
chat fast "다른 질문"
mock a
```

예상 출력:

<!-- lab: expect -->
```text
[mock-a #1] 캐시 질문 | http://mock-a:8000/v1 | retries=0 fallbacks=0
[mock-a #1] 캐시 질문 | http://mock-a:8000/v1 | retries=0 fallbacks=0
[mock-a #1] 캐시 질문 | http://mock-a:8000/v1 | retries=0 fallbacks=0
[mock-a #2] 다른 질문 | http://mock-a:8000/v1 | retries=0 fallbacks=0
{"backend":"mock-a","requests":2,"served":2,"failures":0,"status":0,"latency_ms":0}
```

세 번 모두 `#1`입니다. 2·3번째는 mock-a까지 가지 않았고, mock-a의 `requests`는 "캐시 질문" 1번 + "다른 질문" 1번 = 2입니다.

### LAB 5-2. 캐시 키와 Redis 안 들여다보기

```bash
curl -s --noproxy '*' -D - -o /dev/null "$LL_URL/v1/chat/completions" \
  -H "Authorization: Bearer $LITELLM_MASTER_KEY" -H 'Content-Type: application/json' \
  -d '{"model":"fast","messages":[{"role":"user","content":"캐시 질문"}]}' | grep -i '^x-litellm-cache-key'
docker compose -f "$LL_LAB/compose.yaml" exec -T redis redis-cli --scan | sort
KEY=$(curl -s --noproxy '*' -D - -o /dev/null "$LL_URL/v1/chat/completions" \
  -H "Authorization: Bearer $LITELLM_MASTER_KEY" -H 'Content-Type: application/json' \
  -d '{"model":"fast","messages":[{"role":"user","content":"캐시 질문"}]}' | grep -i '^x-litellm-cache-key' | awk '{print $2}' | tr -d '\r')
docker compose -f "$LL_LAB/compose.yaml" exec -T redis redis-cli ttl "$KEY"
```

예상 출력:

<!-- lab: expect -->
```text
x-litellm-cache-key: 60e977e5933c0abae9c823e19b4eda5c584823baf46fe3cda88aee54d2c18647
54c0be4d12eebc92afd7ac504edb9fa4327a7fb497a8344ca0b06ce2ae1d61d1
60e977e5933c0abae9c823e19b4eda5c584823baf46fe3cda88aee54d2c18647
86d4ac816220d30f86882fe349625d1b1a9a2b7b4821e2ae1c9e5ee050c5896a
{api_key:litellm_proxy_master_key}:tokens
{model_per_key:litellm_proxy_master_key:fast}:tokens
{user:default_user_id}:tokens
59
```

Redis에는 응답 캐시 키(긴 해시) 말고도 `{api_key:...}:tokens` 같은 키가 보입니다. rate limit·사용량 카운터입니다. 캐시와 카운터가 같은 Redis를 쓰므로 Redis 장애는 둘 다에 영향을 줍니다.

### LAB 5-3. 이번만 새로: no-cache

```bash
chat fast "캐시 질문" '{"cache":{"no-cache":true}}'
chat fast "캐시 질문"
mock a
```

예상 출력:

<!-- lab: expect -->
```text
[mock-a #3] 캐시 질문 | http://mock-a:8000/v1 | retries=0 fallbacks=0
[mock-a #3] 캐시 질문 | http://mock-a:8000/v1 | retries=0 fallbacks=0
{"backend":"mock-a","requests":3,"served":3,"failures":0,"status":0,"latency_ms":0}
```

`no-cache`는 캐시를 읽지 않고 공급자를 불러 새 응답(`#3`)을 받습니다. 새 응답이 캐시에 다시 저장되므로 다음 일반 요청도 `#3`을 받습니다. 저장까지 막으려면 `no-store`도 함께 줍니다.

### LAB 5-4. 글자 하나 다르면 다른 키, 파라미터가 다르면 다른 키

```bash
chat fast "캐시 질문 "
chat fast "캐시 질문" '{"temperature":0.9}'
mock a
```

예상 출력:

<!-- lab: expect -->
```text
[mock-a #4] 캐시 질문  | http://mock-a:8000/v1 | retries=0 fallbacks=0
[mock-a #5] 캐시 질문 | http://mock-a:8000/v1 | retries=0 fallbacks=0
{"backend":"mock-a","requests":5,"served":5,"failures":0,"status":0,"latency_ms":0}
```

끝에 공백 하나, `temperature` 하나만 달라도 캐시 키가 달라져 공급자를 다시 부릅니다. 정확 일치(exact match) 캐시의 적중률은 "사용자가 같은 문장을 그대로 보내는" 경우에만 높습니다. 시스템 프롬프트 + 정해진 버튼 질문, 배치 재실행, 테스트 반복이 대표적입니다.

```bash
ll_down
```

## 6. 제약사항

| 제약 | 무슨 일이 생기나 | 대비 |
| --- | --- | --- |
| 사용자별 답이 섞일 위험 | 메시지가 같으면 다른 사용자에게 같은 답 | 개인화 정보가 메시지에 없으면 캐시 끄기(`mode: default_off`) |
| 생성 다양성이 사라짐 | temperature를 줘도 같은 키면 같은 답 | 창작·다양성 필요한 별명은 캐시 제외 |
| 정확 일치만 | 공백·순서 차이로 적중률 낮음 | 입력 정규화, 또는 의미 캐시 |
| 의미 캐시 오답 | "환불 가능?"과 "환불 불가?"가 비슷하다고 판단될 수 있음 | 유사도 기준을 높게, 중요한 답은 쓰지 않음 |
| 캐시 적중도 비용 0으로 기록 | 사용액 보고에서 절감액이 잘 안 보임 | 06강 지표로 적중 수를 따로 셈 |
| Redis 메모리 | 큰 응답 × 많은 키 = 메모리 부족 | `ttl`, Redis `maxmemory-policy allkeys-lru` |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 같은 질문인데 매번 공급자 호출 | `supported_call_types`, 파라미터 차이, `mode: default_off` 여부 |
| `/cache/ping` 실패 | `REDIS_HOST`·포트, Redis 컨테이너 상태 |
| 오래된 답이 나옴 | `ttl`이 너무 김. 요청에 `s-maxage` |
| 스트리밍 응답 캐시 | 스트림도 캐시되지만 적중 시 조각이 한꺼번에 올 수 있음 |

## 8. 확인 문제

1. 사내 챗봇에서 "오늘 내 휴가 남은 날짜는?"을 캐시하면 무슨 일이 생기나요?
2. LAB 5-3 다음에 일반 요청이 `#1`이 아니라 `#3`을 받은 이유는?
3. 인스턴스 3대인 Proxy에 `local` 캐시를 쓰면 같은 질문을 몇 번까지 공급자에 보낼 수 있나요?

<details>
<summary>답</summary>

1. 메시지 문장이 같으므로 처음 물은 사람의 답이 다른 사람에게도 나감. 사용자 정보가 메시지에 들어가지 않는다면 캐시를 꺼야 함.
2. `no-cache`는 읽기만 건너뛰고, 새 응답을 같은 키로 덮어써 저장했기 때문.
3. 최대 3번(인스턴스마다 한 번). 공유하려면 Redis.

</details>
