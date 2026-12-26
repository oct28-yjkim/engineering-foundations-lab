# 04. 가상 키·팀·예산·rate limit — 누가 얼마나 쓰는지 통제하기

[← 03 라우팅·재시도·fallback](03-routing-fallback.md) · [학습 순서](../learning-path.md) · [다음: 05 캐싱 →](05-caching.md)

[용어 사전](../glossary.md#키와-예산) · [Virtual Keys](https://docs.litellm.ai/docs/proxy/virtual_keys) · [예산·한도](https://docs.litellm.ai/docs/proxy/budgets) · [Rate limits](https://docs.litellm.ai/docs/proxy/rate_limits) · [팀 예산](https://docs.litellm.ai/docs/proxy/team_budgets) · [비용 추적](https://docs.litellm.ai/docs/proxy/cost_tracking)

두 팀이 모델을 함께 쓰면서 예산은 따로 관리하려면 팀마다 **가상 키**를 발급합니다. Proxy는 키별로 사용할 수 있는 모델과 비용, 분당 요청 수를 제한합니다. 공급자 키는 Proxy에만 둡니다.

이 강의를 마치면:

- 허용 모델·예산·rpm을 가진 가상 키를 만들고, 403·429·예산 초과 오류를 차례로 일으킵니다.
- 팀을 만들어 팀 단위 tpm 한도와 예산을 걸고, 팀 키로 요청합니다.
- 요청별 비용이 어떻게 계산되고 어디에 쌓이는지(`/key/info`, `/spend/logs`, `LiteLLM_SpendLogs`) 확인합니다.
- 예산 검사가 "요청 전"에 일어나 한 번은 초과할 수 있다는 점을 실측으로 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 가상 키 | 사원증 | Proxy가 발급한 키. DB에는 해시만 저장. 클라이언트는 이것만 가짐 |
| `models` | 출입 가능 층 | 이 키로 부를 수 있는 별명 목록. 비우면 전부 허용 |
| `max_budget` | 법인카드 한도 | 달러 상한. `budget_duration`(예: `30d`)을 주면 주기마다 초기화 |
| `rpm_limit` · `tpm_limit` | 분당 출입 횟수 | 분당 요청 수·토큰 수 상한. 넘으면 429 |
| 팀(team) | 부서 | 키 여러 개를 묶고 팀 예산·한도·허용 모델을 줌 |
| 내부 사용자(user) | 직원 | 사람 단위 예산. UI 로그인과 연결 |
| spend | 사용액 | 요청마다 (입력 토큰 × 입력 단가 + 출력 토큰 × 출력 단가)를 더한 값 |
| SpendLogs | 카드 명세서 | 요청 한 건마다 남는 기록 테이블 `LiteLLM_SpendLogs` |
| `LITELLM_SALT_KEY` | 금고 열쇠 | DB에 저장하는 공급자 키 등을 암호화하는 키. **한 번 정하면 바꾸면 안 됨** |

## 2. 구조: 키·팀·사용자와 저장소

**그림 4-1. 논리 구조: 키·팀·사용자와 한도 검사**

```mermaid
flowchart TB
    ORG["조직 (Enterprise)"] -.-> T1
    T1["팀 search-team<br/>max_budget 0.05 · tpm 40 · models [fast]"] --> K1["키 search-bot"]
    U1["사용자 intern"] --> K2["키 intern<br/>models [fast] · max_budget 0.01 · rpm 3"]
    K3["키 tiny<br/>max_budget 0.005"]
    subgraph PX["LiteLLM Proxy"]
        AUTH["키 확인 (캐시 → DB)"]
        LIM["한도 검사<br/>모델 · 예산 · rpm/tpm"]
        COST["비용 계산 (model_info 단가)"]
        Q["사용액 큐<br/>모아서 DB에 씀"]
    end
    K1 & K2 & K3 -->|"Bearer sk-..."| AUTH --> LIM
    LIM --> COST --> Q
    Q --> DB[("PostgreSQL<br/>LiteLLM_VerificationToken<br/>LiteLLM_TeamTable<br/>LiteLLM_SpendLogs")]
```

**그림 4-2. 물리 구조: 키와 사용액이 저장·캐시되는 곳**

```mermaid
flowchart TB
    CL["클라이언트<br/>Bearer sk-..."] --> P
    subgraph P["컨테이너 litellm"]
        KC[("메모리 키 캐시")]
        SQ["사용액 큐<br/>모아서 씀"]
    end
    subgraph DB["컨테이너 postgres (profile db)"]
        T1[("LiteLLM_VerificationToken")]
        T2[("LiteLLM_TeamTable")]
        T3[("LiteLLM_SpendLogs")]
    end
    KC -- "캐시에 없으면 조회" --> T1
    KC -.-> T2
    SQ -- "주기적으로 기록" --> T3
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class CL ext
    class SQ proc
    class KC,T1,T2,T3 store
```

| 테이블 | 저장하는 것 |
| --- | --- |
| `LiteLLM_VerificationToken` | 가상 키(해시), 허용 모델, 예산, 사용액, 한도 |
| `LiteLLM_TeamTable` · `LiteLLM_UserTable` | 팀·사용자와 그 예산·사용액 |
| `LiteLLM_SpendLogs` | 요청 한 건마다: 모델, 백엔드, 토큰, 비용, 성공/실패 |
| `LiteLLM_ProxyModelTable` | DB에 저장한 모델(설정 파일 대신 API로 추가한 것) |

## 3. 동작 흐름: 가상 키 요청 하나

**그림 4-3. 동작 흐름: 가상 키 요청 하나**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant P as Proxy
    participant DB as PostgreSQL
    participant M as 공급자
    C->>P: Bearer sk-가상키, model=fast
    P->>P: 메모리 캐시에서 키 찾기
    alt 캐시에 없음
        P->>DB: 해시로 키 조회 → 캐시에 저장
    end
    P->>P: models 에 fast 있나? (없으면 403)
    P->>P: 현재 사용액 ≥ max_budget? (넘었으면 거절)
    P->>P: 이번 분 요청 수 ≥ rpm_limit? (넘었으면 429)
    P->>M: 요청
    M-->>P: 200 + usage
    P->>P: 비용 = 토큰 × 단가, 메모리 사용액 증가
    P-->>C: 200 (x-litellm-key-spend 헤더)
    P--)DB: 주기적으로 SpendLogs·사용액 일괄 기록
```

예산은 **요청 전에** "이미 쓴 금액"으로 검사합니다. 그래서 한도 직전에 비싼 요청 하나가 들어오면 한도를 넘겨서 끝납니다(LAB 4-4).

## 4. 기능 한눈에

| 관리 API | 하는 일 |
| --- | --- |
| `POST /key/generate` | 키 발급: `models`, `max_budget`, `budget_duration`, `rpm_limit`, `tpm_limit`, `duration`(만료), `team_id`, `metadata` |
| `GET /key/info?key=` | 키 설정과 사용액 |
| `POST /key/update` · `/key/delete` · `/key/block` | 수정·삭제·일시 차단 |
| `POST /key/regenerate` | 같은 설정으로 새 키 값 발급(회전) |
| `POST /team/new` · `GET /team/info` | 팀 생성·조회 |
| `POST /user/new` | 내부 사용자 생성 |
| `GET /spend/logs` | 요청별 사용 기록 |
| `GET /global/spend/report` | 기간별 사용 보고 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　키에 연결한 팀과 한도 → 허용 또는 거절된 요청

1. **Skydive에 요청** “이 실습에서 ‘키에 연결한 팀과 한도’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 4-1. 키 발급: 허용 모델 1개, 예산 0.01달러, 분당 3회’입니다.
3. **결과 확인** **허용 또는 거절된 요청**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 앱에 마스터 키 대신 가상 키를 줘야 하는 이유 세 가지는?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

이 강의부터 PostgreSQL이 필요합니다(`db`). 가짜 모델의 단가는 `04-keys.yaml`의 `model_info`에 일부러 비싸게 적어 두었습니다(토큰당 0.0001달러, smart는 0.001달러). 실제 돈은 들지 않습니다.

```bash
source ai-inference/litellm/labs/env.sh
ll_up 04-keys.yaml db && mock_reset >/dev/null
curl -s --noproxy '*' "$LL_URL/health/readiness" | jq -c '{status, db}'
```

예상 출력:

<!-- lab: expect -->
```text
LiteLLM 준비됨 (config: 04-keys.yaml)
{"status":"healthy","db":"connected"}
```

### LAB 4-1. 키 발급: 허용 모델 1개, 예산 0.01달러, 분당 3회

```bash
llapi POST /key/generate '{"key_alias":"intern","models":["fast"],"max_budget":0.01,"rpm_limit":3,"metadata":{"owner":"lab"}}' > /tmp/ll-key.json
jq -c '{key_alias, models, max_budget, rpm_limit, key_prefix: .key[0:6]}' /tmp/ll-key.json
K=$(jq -r .key /tmp/ll-key.json)
```

예상 출력:

<!-- lab: expect -->
```text
{"key_alias":"intern","models":["fast"],"max_budget":0.01,"rpm_limit":3,"key_prefix":"sk-yVf"}
```

키 원문은 이 응답에서 **한 번만** 보입니다. DB에는 해시만 저장되므로 잃어버리면 새로 발급(`/key/regenerate`)해야 합니다.

### LAB 4-2. 허용 모델·rpm·잘못된 키

```bash
LL_KEY=$K chat fast  "가상 키로 첫 요청"
LL_KEY=$K chat smart "허용 안 된 모델"
for i in 2 3 4; do LL_KEY=$K chat fast "rpm $i"; done
LL_KEY=sk-wrong chat fast "틀린 키"
```

예상 출력:

<!-- lab: expect -->
```text
[mock-a #1] 가상 키로 첫 요청 | http://mock-a:8000/v1 | retries=0 fallbacks=0
HTTP 403 | The requested model 'smart' is not available for this API key, or the model name is invalid. Check the models available to you and try again.
[mock-a #2] rpm 2 | http://mock-a:8000/v1 | retries=0 fallbacks=0
[mock-a #3] rpm 3 | http://mock-a:8000/v1 | retries=0 fallbacks=0
HTTP 429 | Rate limit exceeded for api_key: db68bdfd425365dec3436fff0338edad58263242fc6271ca06f18670232efb2c. Limit type: requests. Current limit: 3, Remaining: 0. Limit resets at: 2026-12-06 08:30:16 UTC
HTTP 401 | Authentication Error, Invalid API key provided.
```

| 결과 | 원인 |
| --- | --- |
| 403 | `models`에 smart가 없음 |
| 429 | 이번 분에 성공한 요청이 이미 3회 (거절된 403은 세지 않음) |
| 401 | DB에 없는 키 |

429 메시지의 `Limit resets at`이 다음 분 경계입니다. rpm 카운터는 Proxy 메모리(또는 Redis)에 있어서 DB를 거치지 않습니다.

### LAB 4-3. 팀 한도: 키 하나가 아니라 부서 전체를 묶기

```bash
llapi POST /team/new '{"team_alias":"search-team","max_budget":0.05,"models":["fast"],"tpm_limit":40}' > /tmp/ll-team.json
jq -c '{team_alias, max_budget, tpm_limit, models}' /tmp/ll-team.json
T=$(jq -r .team_id /tmp/ll-team.json)
TK=$(llapi POST /key/generate "{\"team_id\":\"$T\",\"key_alias\":\"search-bot\"}" | jq -r .key)
for i in 1 2 3 4; do LL_KEY=$TK chat fast "팀 키로 보내는 문장 번호 $i 입니다"; done
```

예상 출력:

<!-- lab: expect -->
```text
{"team_alias":"search-team","max_budget":0.05,"tpm_limit":40,"models":["fast"]}
[mock-a #4] 팀 키로 보내는 문장 번호 1 입니다 | http://mock-a:8000/v1 | retries=0 fallbacks=0
[mock-a #5] 팀 키로 보내는 문장 번호 2 입니다 | http://mock-a:8000/v1 | retries=0 fallbacks=0
HTTP 429 | Rate limit exceeded for team: 6a0ffc29-5a17-4da3-823c-fc8aecc8a616. Limit type: tokens. Current limit: 40, Remaining: 14. Limit resets at: 2026-12-06 08:30:17 UTC
HTTP 429 | Rate limit exceeded for team: 6a0ffc29-5a17-4da3-823c-fc8aecc8a616. Limit type: tokens. Current limit: 40, Remaining: 14. Limit resets at: 2026-12-06 08:30:17 UTC
```

키에는 한도를 주지 않았지만 팀의 `tpm_limit: 40`(분당 40토큰)에 걸려 429가 납니다. 가짜 공급자는 글자 4개를 토큰 1개로 셉니다. 키 한도와 팀 한도는 **둘 다** 검사되고, 먼저 걸리는 쪽이 이깁니다.

### LAB 4-4. 예산 초과: 검사는 요청 "전"에

```bash
B=$(llapi POST /key/generate '{"key_alias":"tiny","models":["smart"],"max_budget":0.005}' | jq -r .key)
for i in 1 2 3; do LL_KEY=$B chat smart "예산 테스트 $i 조금 긴 문장을 보내 봅니다"; done
llapi GET "/key/info?key=$B" | jq -c '.info | {key_alias, spend, max_budget}'
```

예상 출력:

<!-- lab: expect -->
```text
[mock-b #1] 예산 테스트 1 조금 긴 문장을 보내 봅니다 | http://mock-b:8000/v1 | retries=0 fallbacks=0
HTTP 422 | Budget has been exceeded! Key=tiny (sk-...ZsYg) Current cost: 0.02400000000000078, Max budget: 0.005
HTTP 422 | Budget has been exceeded! Key=tiny (sk-...ZsYg) Current cost: 0.02400000000000078, Max budget: 0.005
{"key_alias":"tiny","spend":0.0,"max_budget":0.005}
```

첫 요청 전에는 사용액이 0이라 통과했고, 그 한 번에 0.005달러 한도를 크게 넘겼습니다(0.024달러). 그다음부터 HTTP 422 `Budget has been exceeded`로 거절됩니다. 그런데 `/key/info`의 `spend`는 아직 `0.0`입니다. 거절 판단은 Proxy 메모리의 사용액으로 하고, DB 기록은 몇 초 뒤에 모아서 하기 때문입니다(LAB 4-5에서 확인). 예산은 "절대 넘지 않는 선"이 아니라 "넘으면 그 뒤를 막는 선"입니다. 한 번의 초과 폭을 줄이려면 키에 `max_tokens`가 작은 별명만 허용하거나 `tpm_limit`을 함께 겁니다.

### LAB 4-5. 사용 기록 보기: API와 SQL

사용 기록은 모아서 DB에 쓰므로(기본 10초 주기) 잠깐 기다립니다.

```bash
sleep 15
llapi GET "/key/info?key=$K" | jq -c '.info | {key_alias, spend}'
docker compose -f "$LL_LAB/compose.yaml" exec -T postgres psql -U litellm -c \
  'SELECT model_group, status, count(*) AS n, sum(total_tokens) AS tokens, round(sum(spend)::numeric, 4) AS usd
     FROM "LiteLLM_SpendLogs" GROUP BY 1, 2 ORDER BY 1, 2;'
```

예상 출력:

<!-- lab: expect -->
```text
{"key_alias":"intern","spend":0.0}
 model_group | status  | n | tokens |  usd
-------------+---------+---+--------+--------
 fast        | failure | 3 |      0 | 0.0000
 fast        | success | 5 |     43 | 0.0072
 smart       | failure | 3 |      0 | 0.0000
 smart       | success | 1 |     15 | 0.0240
(4 rows)
```

실패한 요청(403·429·예산 초과)도 `failure`로 남습니다. 비용은 0이지만 "누가 막혔나"를 추적할 수 있습니다. 대시보드는 `GET /ui`(관리 화면)에서도 볼 수 있습니다.

```bash
ll_down
```

## 6. 제약사항

| 제약 | 무슨 일이 생기나 | 대비 |
| --- | --- | --- |
| 예산은 사후 차단 | 마지막 요청 한 번은 한도를 넘김 | 작은 `max_tokens`, `tpm_limit` 병행, 여유 있게 설정 |
| 사용액 DB 기록은 지연 | 수 초~수십 초 동안 `/key/info`가 실제보다 작음 | 실시간 판단은 메모리 값, 보고는 지연 감안 |
| rpm/tpm은 인스턴스별 | Proxy 3대면 한도가 사실상 3배 | `redis_host` 설정으로 카운터 공유 (08강) |
| tpm은 응답 후 집계 | 큰 요청 하나는 한도를 넘어도 통과 | 요청 크기 제한은 별도로 |
| 비용은 가격표 기준 | 자체 모델·할인 계약은 실제와 다름 | `model_info` 단가를 계약에 맞춤 |
| `LITELLM_SALT_KEY` 변경 불가 | 바꾸면 DB에 암호화 저장된 공급자 키를 못 읽음 | 처음 정한 값을 비밀 저장소에 보관 |
| 마스터 키 유출 = 전체 장악 | 모든 키 발급·삭제 가능 | 마스터 키는 운영자만, 앱에는 가상 키 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `/key/generate`가 500 | DB 연결(`/health/readiness`의 `db`), `DATABASE_URL` |
| 401인데 키는 맞음 | 키가 만료(`duration`)·차단(`blocked`)됐는지, 다른 DB를 보는 Proxy인지 |
| 403 `not available for this API key` | 키·팀의 `models` 목록 |
| 429 `Limit type: requests/tokens` | 키·팀·사용자 중 어느 단계 한도인지 메시지의 주체 확인 |
| 사용액이 0으로 남음 | 기록 주기 대기, 모델 단가(`model_info`)가 0인지 |

## 8. 확인 문제

1. 앱에 마스터 키 대신 가상 키를 줘야 하는 이유 세 가지는?
2. LAB 4-4에서 0.005달러 한도인데 0.02달러 넘게 쓴 이유는?
3. Proxy 2대가 Redis 없이 떠 있고 키의 `rpm_limit`이 10입니다. 실제로는 분당 최대 몇 번까지 통과할 수 있나요?

<details>
<summary>답</summary>

1. 허용 모델·예산·속도를 앱마다 제한, 유출 시 그 키만 차단·회전, 사용액을 앱별로 추적. 마스터 키는 키 발급·삭제까지 가능함.
2. 예산은 요청 전 "이미 쓴 금액"으로 검사하므로 사용액 0일 때 들어온 첫 요청이 통과했고, 그 요청 하나의 비용이 한도를 넘었음.
3. 20번. 각 Proxy가 자기 메모리에서 따로 셈.

</details>
