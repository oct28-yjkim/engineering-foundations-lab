# E-03. timeout · retry 딥다이브 — 기다릴 시간과 다시 시도할 횟수

[← E-02 라우팅](02-routing.md) · [학습 순서](../../learning-path.md) · [다음: E-04 과부하 보호 →](04-protection.md)

[route timeout](https://www.envoyproxy.io/docs/envoy/v1.40.2/faq/configuration/timeouts) · [retry 정책](https://www.envoyproxy.io/docs/envoy/v1.40.2/api-v3/config/route/v3/route_components.proto#envoy-v3-api-msg-config-route-v3-retrypolicy) · [x-envoy-retry-on](https://www.envoyproxy.io/docs/envoy/v1.40.2/configuration/http/http_filters/router_filter#x-envoy-retry-on)

사용자는 한 번 요청했는데 서버에는 같은 요청이 여러 번 기록됐습니다. Envoy가 응답을 얼마나 기다리고 어떤 실패에서 다시 시도했는지 요청 기록으로 확인합니다.

이 강의를 마치면:

- route `timeout`(전체 예산)과 `per_try_timeout`(시도 1번 예산)을 구분하고, 예산 안에서 몇 번 시도 가능한지 계산합니다.
- retry 1회 요청이 backend에 몇 번 도착했는지 request ID로 셉니다.
- 504 `UT`와 503 `URX`가 무엇을 뜻하는지 access log로 읽습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| connect_timeout | 전화 신호 대기 | Envoy가 대상 서버와 TCP 연결을 맺을 때까지 기다리는 최대 시간 |
| route timeout | 주문 후 총 대기 시간 | 재시도를 포함해 응답을 기다리는 전체 시간 한도. 기본값은 15초입니다. |
| per_try_timeout | 시도 1번 대기 시간 | 개별 시도에 허용한 시간. 초과하면 재시도 설정에 따라 다시 요청할 수 있습니다. |
| retry_on | 재시도할 실패 종류 | `5xx`, `gateway-error`(502·503·504), `reset`, `connect-failure` 등 |
| num_retries | 추가 시도 횟수 | 2면 최대 3번(첫 시도 + 2번) |
| UT | 시간 초과 표시 | upstream 응답 timeout (route timeout) |
| URX | 재시도 한도 초과 표시 | retry를 다 썼는데도 실패 |
| 호출 증폭 | 메아리 | client 1번 → backend 여러 번. 장애 때 부하를 키움 |

## 2. 구조

**그림 3-1. 논리 구조: 전체 예산 안의 재시도**

```mermaid
flowchart LR
    C["client 요청 1번"] --> R["router filter"]
    subgraph 전체 예산 route timeout
      R --> T1["시도 1<br/>per_try_timeout"]
      T1 -->|5xx 또는 per-try 초과| BO1["backoff 25ms~"]
      BO1 --> T2["시도 2"]
      T2 -->|실패| BO2["backoff"]
      BO2 --> T3["시도 3"]
    end
    T1 & T2 & T3 --> B[("backend")]
    R -->|예산 소진| X["504 UT"]
    R -->|횟수 소진| Y["마지막 응답 + URX"]
```

**그림 3-2. 물리 구조: 재시도가 오가는 연결**

```mermaid
flowchart TB
    CURL["curl"]
    subgraph HOST["LAB 호스트"]
        subgraph CT["컨테이너 envoy-lab"]
            ENV["envoy<br/>router filter · 타이머"]
            POOL["upstream 연결 풀<br/>app_v1"]
        end
        V1["backend.py v1 :18081<br/>/delay/ms · /fail 로 일부러 느림·오류"]
        LOG[("access log<br/>%RESPONSE_FLAGS% UT · URX")]
    end
    CURL -->|"요청 1번"| ENV
    ENV -->|"시도마다 연결 사용"| POOL
    POOL -->|"HTTP 시도 1·2·3"| V1
    ENV -.->|"200ms마다 기록"| LOG
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class ENV,POOL,V1 proc
    class LOG store
    class CURL ext
```

`03-timeout-retry.yaml`의 route 4개:

| 경로 | 설정 | 확인할 것 |
| --- | --- | --- |
| `/delay/<ms>` | `timeout: 1s` | 2초 걸리는 요청이 1초에 504 |
| `/fail` | `retry_on: 5xx, num_retries: 2` | backend에 3번 도착 |
| `/slow-retry/<ms>` → `/delay/<ms>` | `timeout: 2s`, `per_try_timeout: 0.5s`, `num_retries: 5` | 전체 예산이 횟수보다 먼저 끝남 |
| `/` | 기본값 | 비교 기준 |

```yaml
- match: { prefix: "/delay/" }
  route: { cluster: app_v1, timeout: 1s }
- match: { path: "/fail" }
  route:
    cluster: app_v1
    retry_policy: { retry_on: "5xx", num_retries: 2 }
- match: { prefix: "/slow-retry/" }
  route:
    cluster: app_v1
    prefix_rewrite: "/delay/"
    timeout: 2s
    retry_policy: { retry_on: "5xx", num_retries: 5, per_try_timeout: 0.5s }
```

## 3. 동작 흐름

**그림 3-3. 동작 흐름: /fail 요청의 재시도 3번**

```mermaid
sequenceDiagram
    autonumber
    participant C as client
    participant E as Envoy
    participant B as backend
    C->>E: GET /fail (rid=retry-test-a)
    E->>B: 시도 1
    B-->>E: 503
    Note over E: retry_on 5xx 해당 → backoff
    E->>B: 시도 2 (같은 rid)
    B-->>E: 503
    E->>B: 시도 3
    B-->>E: 503
    Note over E: num_retries 2 소진
    E-->>C: 503 (flag URX)
```

- 재시도는 **같은 `x-request-id`** 를 씁니다. backend 로그에서 그 ID를 세면 시도 횟수가 나옵니다.
- 재시도 사이에는 backoff(기본 25ms부터 지수 증가, 지터 포함)가 있습니다.
- route timeout은 재시도를 **모두 합친** 시간입니다. 예산이 끝나면 남은 횟수와 상관없이 504입니다.

## 4. 기능 한눈에

| 기능 | 설정 |
| --- | --- |
| 전체 예산 | route `timeout` (0이면 무제한) |
| 시도별 예산 | `retry_policy.per_try_timeout` |
| 재시도 조건 | `retry_on: "5xx,reset,connect-failure"` |
| 특정 상태만 | `retry_on: retriable-status-codes` + `retriable_status_codes: [503]` |
| 재시도 간격 | `retry_back_off: { base_interval, max_interval }` |
| 다른 endpoint로 재시도 | `retry_host_predicate: previous_hosts` |
| 재시도 총량 제한 | cluster `circuit_breakers.max_retries`, `retry_budget` |
| 요청별 덮어쓰기 | client header `x-envoy-max-retries`, `x-envoy-upstream-rq-timeout-ms` (내부 client만 허용 권장) |
| idle 연결 끊기 | HCM `stream_idle_timeout`, route `idle_timeout` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　전체 시간 제한과 시도별 제한 → 실제 시도 횟수와 최종 응답

1. **Skydive에 요청** “이 실습에서 ‘전체 시간 제한과 시도별 제한’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 3-1. timeout — 직접 2초, 프록시 1초’입니다.
3. **결과 확인** **실제 시도 횟수와 최종 응답**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** route timeout: 3s, per&#95;try&#95;timeout: 1s, num&#95;retries: 5, backend는 항상 1.5초 걸립니다. client는 언제 무엇을 받나요?

실행기 계획 · 출력 대조 4 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
cd ~/netlab && source env.sh && backends_up
envoy_check 03-timeout-retry.yaml && envoy_up 03-timeout-retry.yaml
```

### LAB 3-1. timeout — 직접 2초, 프록시 1초

```bash
curl -s -o /dev/null -w 'direct %{http_code} %{time_total}s\n' localhost:18081/delay/2000
curl -s -w '\nproxy %{http_code} %{time_total}s\n' -H 'Host: shop.local' localhost:10000/delay/2000
access_log 1
```

예상 출력:

<!-- lab: expect -->
```text
direct 200 2.001177s
upstream request timeout
proxy 504 1.000940s
shop.local /delay/2000 code=504 flags=UT details=response_timeout upstream=127.0.0.1:18081 rid=a186f9ba-672d-4311-8951-0365f8d5fe54 ms=999
```

client는 1초에 504를 받았지만 **backend는 2초 동안 일을 끝까지 했습니다**(`tail -1 v1.log`에 요청이 있음). timeout은 기다림을 멈출 뿐 backend 작업을 취소하지 않습니다.

### LAB 3-2. retry — 1번 요청, 3번 도착

```bash
curl -s -w '\n%{http_code}\n' -H 'Host: shop.local' -H 'x-request-id: retry-test-a' localhost:10000/fail
grep -c 'rid=retry-test-a' v1.log
stat 'cluster.app_v1.upstream_rq_(retry|retry_success|retry_limit_exceeded|timeout|per_try_timeout)$'
access_log 1
```

예상 출력:

<!-- lab: expect -->
```text
{"version": "v1", "request_id": "retry-test-a", "host": "shop.local", "error": "fail"}

503
3
cluster.app_v1.upstream_rq_per_try_timeout: 0
cluster.app_v1.upstream_rq_retry: 2
cluster.app_v1.upstream_rq_retry_limit_exceeded: 1
cluster.app_v1.upstream_rq_retry_success: 0
cluster.app_v1.upstream_rq_timeout: 1
shop.local /fail code=503 flags=URX details=via_upstream upstream=127.0.0.1:18081 rid=retry-test-a ms=38
```

- backend 로그에 같은 ID가 **3번**: 첫 시도 + retry 2번.
- 본문은 앱의 JSON(`details=via_upstream`)입니다. 마지막 시도의 응답을 그대로 돌려준 것이고, `URX`가 "재시도를 다 썼다"는 표시입니다.
- `upstream_rq_timeout: 1`은 LAB 3-1의 결과입니다. 통계는 누적값이라 실험 전후 차이로 읽습니다.

### LAB 3-3. 예산 계산 — 시도 몇 번이 들어가나

먼저 계산합니다: 전체 2초, 시도당 0.5초, backend는 0.7초 걸림 → 시도마다 0.5초에 끊김 → backoff를 더하면 2초 안에 **3~4번**.

```bash
curl -s -o /dev/null -w 'slow-retry %{http_code} %{time_total}s\n' -H 'Host: shop.local' -H 'x-request-id: slow-a' localhost:10000/slow-retry/700
grep -c 'rid=slow-a' v1.log
curl -s -o /dev/null -w 'slow-retry-ok %{http_code} %{time_total}s\n' -H 'Host: shop.local' localhost:10000/slow-retry/100
access_log 2
```

예상 출력:

<!-- lab: expect -->
```text
slow-retry 504 2.000206s
4
slow-retry-ok 200 0.101969s
shop.local /delay/700 code=504 flags=UT details=response_timeout upstream=127.0.0.1:18081 rid=slow-a ms=1999
shop.local /delay/100 code=200 flags=- details=via_upstream upstream=127.0.0.1:18081 rid=05a24974-3a5f-4c25-8295-6da0391bcea0 ms=101
```

- `num_retries: 5`로 최대 6번이지만 실제로는 4번 만에 **전체 예산 2초가 먼저** 끝났습니다.
- access log 경로가 `/delay/700`인 이유: `%REQ(:PATH)%`는 rewrite 후 값을 찍습니다. 원래 경로가 필요하면 `%REQ(X-ENVOY-ORIGINAL-PATH?:PATH)%`를 씁니다.
- 0.1초짜리 요청은 첫 시도에 성공해 재시도가 없습니다.

### LAB 3-4. 사건 — retry가 장애를 키우는 모습

```bash
for i in $(seq 20); do curl -s -o /dev/null -H 'Host: shop.local' -H "x-request-id: amp-$i" localhost:10000/fail; done
echo "client 20건 → backend $(grep -c 'rid=amp-' v1.log)건"
```

예상 출력:

<!-- lab: expect -->
```text
client 20건 → backend 60건
```

backend가 이미 아픈데 부하가 3배가 됩니다. 앞단과 뒷단에 모두 retry 3을 걸면 4 × 4 = 16배까지 커집니다. 대비책은 E-04의 `max_retries`와 retry를 한 층에서만 거는 것입니다.

### 정리

```bash
envoy_down
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| timeout은 backend 작업을 취소하지 않음 | client는 실패로 알지만 서버는 처리 완료 가능 | 쓰기 요청은 멱등 키, backend 자체 timeout |
| route timeout 기본 15초 | 느린 backend 때문에 연결이 오래 묶임 | 서비스별 예산을 명시 |
| retry는 같은 요청을 다시 보냄 | POST 같은 쓰기 요청이 중복 실행 | GET·멱등 요청에만, 또는 `retriable_request_headers`로 제한 |
| 층마다 retry | 호출 증폭이 곱셈으로 늘어남 | retry는 한 층에서만, `max_retries`·retry budget |
| `per_try_timeout` > `timeout` | 재시도 기회가 없음 | 예산 = per_try × 시도 수 + backoff 로 계산 |
| 스트리밍·긴 응답 | 전체 timeout이 정상 스트림을 끊음 | 스트림 route는 `timeout: 0s` + `idle_timeout` |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 504 `UT` | route `timeout`, backend 처리 시간, `x-envoy-expected-rq-timeout-ms` header |
| 504인데 시도마다 짧게 끊김 | `per_try_timeout`, `upstream_rq_per_try_timeout` 통계 |
| 503 `URX` | retry 다 씀. backend 로그에서 같은 rid 개수 |
| retry가 안 일어남 | `retry_on` 조건이 실제 실패와 맞나 (404는 5xx 아님) |
| backend 부하가 갑자기 증가 | `upstream_rq_retry` 증가량, 여러 층 retry |
| 503 `UO` + retry | `max_retries` 초과 → E-04 |

## 확인 문제

1. route `timeout: 3s`, `per_try_timeout: 1s`, `num_retries: 5`, backend는 항상 1.5초 걸립니다. client는 언제 무엇을 받나요?
2. client가 504를 받았습니다. backend 데이터는 바뀌지 않았다고 말할 수 있나요?
3. 앞단 Envoy와 뒷단 sidecar에 모두 `num_retries: 2`가 있으면 최악의 경우 backend는 몇 번 호출되나요?

<details><summary>답 보기</summary>

1. 시도마다 1초에 끊기고 backoff 후 재시도, 약 3초에 504 `UT`. backend에는 3번 정도 도착합니다.
2. 아닙니다. timeout은 기다림만 멈춥니다. backend는 요청을 끝까지 처리했을 수 있습니다.
3. 앞단 3번 × 뒷단 3번 = 9번입니다.

</details>

---

[← E-02 라우팅](02-routing.md) · [학습 순서](../../learning-path.md) · [다음: E-04 과부하 보호 →](04-protection.md)
