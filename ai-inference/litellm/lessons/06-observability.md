# 06. 관측 — 로그, 사용 기록, Prometheus 지표

[← 05 캐싱](05-caching.md) · [학습 순서](../learning-path.md) · [다음: 07 vLLM·상용 API 백엔드 →](07-vllm-backends.md)

[용어 사전](../glossary.md#관측) · [Prometheus 지표](https://docs.litellm.ai/docs/proxy/prometheus) · [로깅 콜백](https://docs.litellm.ai/docs/proxy/logging) · [비용 추적](https://docs.litellm.ai/docs/proxy/cost_tracking) · [운영 권장 설정](https://docs.litellm.ai/docs/proxy/prod)

모델 호출 한 건이 실패했다면 컨테이너 로그에서 오류를 찾습니다. 비용은 데이터베이스의 사용 기록에서, 같은 시간에 다른 요청도 느려졌는지는 Prometheus 지표에서 확인합니다.

이 강의를 마치면:

- `callbacks: ["prometheus"]`로 `/metrics`를 열고, 키가 있어야 읽힌다는 점을 확인합니다.
- Prometheus를 붙여 요청 수·실패·지연·비용·배포 상태를 PromQL로 조회합니다.
- 배포 하나를 고장 내 `litellm_deployment_state`와 `litellm_deployment_cooled_down`이 바뀌는 것을 봅니다.
- SpendLogs를 SQL로 묶어 "어느 백엔드가 얼마나 처리·실패했나"를 표로 만듭니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 콜백(callback) | 통화 끝나면 남기는 메모 | 요청이 끝나면 성공 여부와 지연 시간 등을 Prometheus 같은 도구에 기록하는 함수입니다. |
| `/metrics` | 계기판 | Prometheus 형식 지표. v1.85.0부터 API 키 필요 |
| counter | 누적 주행거리 | 계속 커지는 값(`_total`). 보통 `rate()`·`increase()`로 봄 |
| histogram | 구간별 개수 | 지연 분포(`_bucket`). `histogram_quantile`로 p95 계산 |
| `litellm_deployment_state` | 회선 신호등 | 0 정상, 1 부분 장애, 2 완전 장애 |
| SpendLogs | 통화 명세서 | 요청 한 건마다 모델·백엔드·토큰·비용·상태가 DB에 남음 |
| `json_logs` | 기계가 읽는 로그 | 로그를 한 줄 JSON으로. Loki·CloudWatch 등에서 필드로 검색 |
| 라벨 폭발 | 너무 잘게 나눈 장부 | 키·사용자·IP별 라벨이 많으면 시계열 수가 급증. 필요한 라벨만 남기기 |

## 2. 구조

**그림 6-1. 논리 구조: 콜백에서 지표·로그·DB로 가는 길**

```mermaid
flowchart LR
    C["클라이언트"] --> P
    subgraph P["LiteLLM Proxy"]
        H["요청 처리"]
        CB["콜백 매니저"]
        H --> CB
    end
    CB -->|"메모리 카운터"| M["/metrics/"]
    CB -->|"10초마다 일괄"| DB[("PostgreSQL<br/>LiteLLM_SpendLogs")]
    CB -.->|"선택"| EXT["Langfuse · OTel · Datadog"]
    H -->|"stdout JSON"| LOG["docker logs<br/>→ Loki/CloudWatch"]
    PR["Prometheus :9090"] -->|"5초마다 scrape<br/>Bearer sk-lab-master"| M
    PR --> G["Grafana (선택)"]
```

**그림 6-2. 물리 구조: 관측 구성 요소가 도는 컨테이너**

```mermaid
flowchart TB
    subgraph NET["compose 네트워크"]
        LT["litellm<br/>/metrics/ · stdout 로그"]
        PR["prometheus (profile obs)<br/>127.0.0.1:9090"]
        PG[("postgres<br/>LiteLLM_SpendLogs")]
    end
    PR -- "scrape" --> LT
    LT -- "일괄 기록" --> PG
    LT -- "stdout" --> DL[("docker 로그 드라이버")]
    BR["브라우저"] --> PR
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class LT,PR proc
    class PG,DL store
    class BR ext
```

| 갈래 | 답하는 질문 | 보존 |
| --- | --- | --- |
| 로그 | 이 요청이 왜 실패했나 (스택, 공급자 메시지) | 로그 저장소 정책 |
| SpendLogs | 누가 언제 어느 모델로 얼마 썼나 (건별 감사) | DB. 오래되면 `maximum_spend_logs_retention_period`로 정리 |
| 지표 | 지금 실패율·지연·비용 추세가 어떤가, 경보 | Prometheus 보존 기간 |

## 3. 동작 흐름: 지표 하나가 그래프가 되기까지

**그림 6-3. 동작 흐름: 지표 하나가 그래프가 되기까지**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant P as Proxy
    participant A as mock-a
    participant PR as Prometheus
    C->>P: model=chat
    P->>A: 요청
    A-->>P: 500
    P->>P: litellm_deployment_failure_responses_total{api_base=mock-a} +1
    P->>P: allowed_fails 초과 → cooldown, deployment_state{mock-a}=2
    P->>P: 재시도 성공 → proxy_total_requests_metric_total{status_code=200} +1
    PR->>P: GET /metrics/ (Bearer 키)
    P-->>PR: 텍스트 지표
    PR->>PR: 시계열 저장 → PromQL 조회·경보
```

## 4. 기능 한눈에: 꼭 볼 지표

| 지표 | 뜻 | 쓰는 질문 |
| --- | --- | --- |
| `litellm_proxy_total_requests_metric_total` | Proxy가 받은 요청 (라벨 `status_code`, `requested_model`, `route`) | 클라이언트가 본 성공률 |
| `litellm_proxy_failed_requests_metric_total` | 클라이언트에게 실패로 나간 요청 | 사용자 영향 |
| `litellm_deployment_failure_responses_total` | 백엔드 호출 실패 (재시도로 살린 것 포함) | 공급자 장애 감지 |
| `litellm_deployment_state` | 배포 상태 0/1/2 | 경보: `== 2` |
| `litellm_deployment_cooled_down_total` | cooldown 횟수 | 불안정한 배포 찾기 |
| `litellm_request_total_latency_metric` | 전체 지연 histogram | p95 SLO |
| `litellm_llm_api_latency_metric` | 공급자 호출 지연 histogram | Proxy 오버헤드 = 전체 − 공급자 |
| `litellm_spend_metric_total` | 누적 비용(달러) | 시간당 비용 추세 |
| `litellm_remaining_api_key_budget_metric` · `..._team_budget_metric` | 남은 예산 | 예산 소진 전 경보 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　요청 식별자 → 로그에서 연결되는 지연과 비용

1. **Skydive에 요청** “이 실습에서 ‘요청 식별자’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 6-1. /metrics는 키가 있어야 열린다’입니다.
3. **결과 확인** **로그에서 연결되는 지연과 비용**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** LAB 6-2에서 클라이언트는 모두 성공했는데 어떤 지표로 장애를 알 수 있었나요?

실행기 계획 · 출력 대조 2 / 실행 후 직접 확인 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

DB(`db`)와 Prometheus(`obs`)를 함께 띄웁니다.

```bash
source ai-inference/litellm/labs/env.sh
ll_reset >/dev/null                  # 04강의 DB 기록을 지우고 깨끗하게 시작
ll_up 06-obs.yaml db obs && mock_reset >/dev/null
cat "$LL_LAB/prometheus.yml"
```

예상 출력:

<!-- lab: expect -->
```text
LiteLLM 준비됨 (config: 06-obs.yaml)
# 06강: Prometheus 가 LiteLLM /metrics 를 5초마다 긁어 감
global:
  scrape_interval: 5s
scrape_configs:
  - job_name: litellm
    metrics_path: /metrics/
    authorization:                   # v1.85.0 부터 /metrics 도 키가 필요
      credentials: sk-lab-master
    static_configs:
      - targets: ["litellm:4000"]
```

### LAB 6-1. /metrics는 키가 있어야 열린다

```bash
curl -s --noproxy '*' -o /dev/null -w 'no key -> HTTP %{http_code}\n' "$LL_URL/metrics/"
for i in $(seq 10); do chat chat "관측 $i" >/dev/null; done
curl -s --noproxy '*' "$LL_URL/metrics/" -H "Authorization: Bearer $LITELLM_MASTER_KEY" \
  | grep -E '^litellm_proxy_total_requests_metric_total' \
  | sed -E 's/.*model_id="([^"]{0,8})[^"]*".*requested_model="([^"]*)".*status_code="([^"]*)".* ([0-9.]+)$/deployment=\1 model=\2 status=\3 count=\4/'
```

출력 예시(무작위 분배):

```text
no key -> HTTP 401
deployment=None model= status=401 count=1.0
deployment=853de0f1 model=chat status=200 count=7.0
deployment=843e7e81 model=chat status=200 count=3.0
```

`/metrics/` 끝의 `/`에 주의합니다(없으면 리다이렉트). Prometheus 설정의 `authorization.credentials`에 키를 넣은 이유가 이것입니다. 운영에서는 마스터 키 대신 지표 전용 가상 키를 씁니다.

### LAB 6-2. 배포 고장을 지표로 보기

```bash
mock a '{"status":500}'
for i in $(seq 8); do chat chat "A 장애 $i"; done
curl -s --noproxy '*' "$LL_URL/metrics/" -H "Authorization: Bearer $LITELLM_MASTER_KEY" \
  | grep -E '^litellm_(deployment_state|deployment_cooled_down_total|deployment_failure_responses_total)\{' \
  | sed -E 's/\{.*api_base="([^"]*)".*\}/{\1}/'
mock a reset
```

출력 예시(무작위 분배):

```text
{"backend":"mock-a","status":500,"latency_ms":0,"fail_every":1,"context":4096}
[mock-b #8] A 장애 1 | http://mock-b:8000/v1 | retries=0 fallbacks=0
[mock-b #9] A 장애 2 | http://mock-b:8000/v1 | retries=1 fallbacks=0
[mock-b #10] A 장애 3 | http://mock-b:8000/v1 | retries=1 fallbacks=0
[mock-b #11] A 장애 4 | http://mock-b:8000/v1 | retries=0 fallbacks=0
[mock-b #12] A 장애 5 | http://mock-b:8000/v1 | retries=0 fallbacks=0
[mock-b #13] A 장애 6 | http://mock-b:8000/v1 | retries=0 fallbacks=0
[mock-b #14] A 장애 7 | http://mock-b:8000/v1 | retries=0 fallbacks=0
[mock-b #15] A 장애 8 | http://mock-b:8000/v1 | retries=0 fallbacks=0
litellm_deployment_state{http://mock-b:8000/v1} 0.0
litellm_deployment_state{http://mock-a:8000/v1} 1.0
litellm_deployment_state{http://mock-a:8000/v1} 2.0
litellm_deployment_cooled_down_total{http://mock-a:8000/v1} 1.0
litellm_deployment_failure_responses_total{http://mock-a:8000/v1} 2.0
{"backend":"mock-a","status":0}
```

클라이언트는 모두 200을 받았지만(3번째 요청은 mock-a 실패 후 재시도에서도 후보가 없어 backup으로 fallback, 나머지는 mock-b), 지표에는 mock-a의 실패·cooldown·상태 2가 남았습니다. 무작위 선택이라 실행할 때마다 mock-a가 뽑히는 횟수는 다릅니다. **사용자에게 안 보이는 장애를 먼저 아는 것**이 게이트웨이 지표의 가치입니다. 같은 배포가 `litellm_model_name` 값(`gpt-lab`, `chat`)에 따라 두 줄로 보일 수 있으니 PromQL에서는 `max by (api_base)`로 묶습니다.

### LAB 6-3. Prometheus에서 PromQL로

```bash
for i in $(seq 20); do chat chat "부하 $i" >/dev/null; done; sleep 12
curl -s --noproxy '*' localhost:9090/api/v1/targets | jq -c '.data.activeTargets[] | {job: .labels.job, health, lastError}'
for q in \
  'sum by (requested_model, status_code) (litellm_proxy_total_requests_metric_total{route="/v1/chat/completions"})' \
  'max by (api_base) (litellm_deployment_state)' \
  'sum by (model) (litellm_spend_metric_total)' \
  'histogram_quantile(0.95, sum by (le, model_group) (rate(litellm_request_total_latency_metric_bucket[1m])))'; do
  echo "# $q"
  curl -s --noproxy '*' localhost:9090/api/v1/query --data-urlencode "query=$q" | jq -c '.data.result[] | [.metric, .value[1]]'
done
```

출력 예시(무작위 분배):

```text
{"job":"litellm","health":"up","lastError":""}
# sum by (requested_model, status_code) (litellm_proxy_total_requests_metric_total{route="/v1/chat/completions"})
[{"requested_model":"chat","status_code":"200"},"38"]
# max by (api_base) (litellm_deployment_state)
[{"api_base":"http://mock-b:8000/v1"},"0"]
[{"api_base":"http://mock-a:8000/v1"},"2"]
# sum by (model) (litellm_spend_metric_total)
[{"model":"claude-lab"},"0.03150000000000002"]
[{"model":"gpt-lab"},"0.0027"]
# histogram_quantile(0.95, sum by (le, model_group) (rate(litellm_request_total_latency_metric_bucket[1m])))
[{"model_group":"chat"},"0.02425"]
```

브라우저에서 `http://127.0.0.1:9090`을 열어 같은 식을 Graph 탭에 넣어도 됩니다. 경보 규칙 예시:

| 경보 | PromQL |
| --- | --- |
| 배포 완전 장애 | `max by (api_base) (litellm_deployment_state) == 2` |
| 클라이언트 실패율 5% 초과 | `sum(rate(litellm_proxy_failed_requests_metric_total[5m])) / sum(rate(litellm_proxy_total_requests_metric_total[5m])) > 0.05` |
| 시간당 비용 급증 | `sum(increase(litellm_spend_metric_total[1h])) > 10` |
| p95 지연 10초 초과 | `histogram_quantile(0.95, sum by (le) (rate(litellm_request_total_latency_metric_bucket[5m]))) > 10` |

### LAB 6-4. SpendLogs를 SQL로: 건별 기록 묶기

```bash
sleep 12
docker compose -f "$LL_LAB/compose.yaml" exec -T postgres psql -U litellm -c \
  'SELECT model_group, api_base, status, count(*) AS n, round(sum(spend)::numeric, 4) AS usd,
          round(avg(EXTRACT(EPOCH FROM ("endTime" - "startTime")) * 1000)) AS avg_ms
     FROM "LiteLLM_SpendLogs" GROUP BY 1, 2, 3 ORDER BY 1, 2, 3;'
```

출력 예시(무작위 분배):

```text
 model_group |        api_base        | status  | n  |  usd   | avg_ms
-------------+------------------------+---------+----+--------+--------
 chat        | http://mock-a:8000/v1/ | success |  3 | 0.0027 |     16
 chat        | http://mock-b:8000/v1/ | success | 35 | 0.0315 |     10
(2 rows)
```

지표는 "지금 얼마나"를, SpendLogs는 "정확히 누가·무엇을"을 답합니다. 실패 행은 재시도 끝에 성공한 요청에는 남지 않고, 클라이언트에게 최종 실패로 나간 요청에 남습니다.

### LAB 6-5. JSON 로그 한 줄

```bash
ll_logs 400 | grep -m1 'InternalServerError' | jq -c '{level, timestamp, component, message: .message[0:140]}'
```

예상 출력:

<!-- lab: expect -->
```text
{"level":"INFO","timestamp":"2026-12-06T08:30:58.684301","component":"LiteLLM Router","message":"litellm.acompletion(model=openai/gpt-lab) Exception litellm.InternalServerError: InternalServerError: OpenAIException - [mock-a] internal se"}
```

```bash
ll_down
```

## 6. 제약사항

| 제약 | 무슨 일이 생기나 | 대비 |
| --- | --- | --- |
| 지표는 인스턴스별 메모리 | 재시작하면 counter가 0부터. 인스턴스마다 따로 | Prometheus `rate()`가 리셋을 처리, `sum()`으로 합침 |
| 라벨이 매우 많음 | 키·사용자·IP·user_agent별 시계열 폭증 | [문서](https://docs.litellm.ai/docs/proxy/prometheus)의 라벨 제한 설정, `metric_relabel_configs`로 버림 |
| SpendLogs가 계속 쌓임 | DB 용량·쿼리 느려짐 | 보존 기간 설정, 오래된 건 S3 등으로 |
| 메시지 본문 기록 | 콜백에 따라 프롬프트·응답 원문이 외부로 나감 | `turn_off_message_logging: true`, 개인정보 마스킹 |
| `/health/readiness`만으로는 부족 | 백엔드 장애를 모름 | `litellm_deployment_state` 경보 병행 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| Prometheus target `down`, 401 | `prometheus.yml`의 `authorization.credentials` |
| `/metrics`가 404 | `callbacks`에 `prometheus`가 있는지 |
| p95가 `NaN` | 조회 구간(`[1m]`)에 새 요청이 없음. 트래픽을 보낸 뒤 조회 |
| SpendLogs가 비어 있음 | DB 연결, 기록 주기(`proxy_batch_write_at`), `disable_spend_logs` |

## 8. 확인 문제

1. LAB 6-2에서 클라이언트는 모두 성공했는데 어떤 지표로 장애를 알 수 있었나요?
2. Proxy 오버헤드를 지표로 구하려면 어떤 두 지표를 비교하나요?
3. 지표, SpendLogs, 로그 중 "어제 14시에 마케팅팀 키가 왜 403을 받았나"에 답하기 좋은 것은?

<details>
<summary>답</summary>

1. `litellm_deployment_failure_responses_total`, `litellm_deployment_cooled_down_total`, `litellm_deployment_state`(mock-a = 2).
2. `litellm_request_total_latency_metric`(전체)과 `litellm_llm_api_latency_metric`(공급자 호출). 차이가 Proxy 자신의 시간.
3. SpendLogs(키·시간으로 건 찾기, status=failure) + 같은 시각의 로그(거절 사유 메시지).

</details>
