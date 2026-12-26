# 06. 트레이스 — OpenTelemetry Collector와 Tempo로 요청 경로 보기

[← 05 로그](05-logs-loki-alloy.md) · [코스 개요](../README.md) · [다음: 07 Grafana·Alertmanager →](07-grafana-alertmanager.md)

[OpenTelemetry 개념](https://opentelemetry.io/docs/concepts/) · [Collector 구성](https://opentelemetry.io/docs/collector/configuration/) · [spanmetrics connector](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/connector/spanmetricsconnector) · [Grafana Tempo](https://grafana.com/docs/tempo/latest/) · [TraceQL](https://grafana.com/docs/tempo/latest/traceql/) · [W3C Trace Context](https://www.w3.org/TR/trace-context/)

요청 하나가 여러 서버를 거쳤을 때 어느 작업에서 시간이 오래 걸렸을까요? 앱에서 각 작업의 시작과 끝을 기록하고, OpenTelemetry Collector를 거쳐 Tempo에 저장한 기록을 요청별로 이어 봅니다.

이 강의를 마치면:

- trace·span·context 전파(`traceparent` 헤더)를 설명하고, web → api → db 세 구간의 트레이스를 직접 펼쳐 봅니다.
- Collector 파이프라인(receivers → processors → exporters, connectors)을 읽고 수집기 자신의 지표로 유실을 확인합니다.
- TraceQL로 "api가 500ms 넘게 걸린 요청", "오류 span"을 찾습니다.
- 지표의 exemplar → 트레이스 → 같은 trace_id 로그로 이어지는 진단 흐름을 따라갑니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| trace | 택배 한 건의 배송 기록 | 요청 하나가 여러 서비스를 거치면서 수행한 작업을 같은 `trace_id`로 연결한 기록 |
| span | 배송 구간 하나 | 요청 중 한 작업의 시작과 끝, 상태를 담은 기록. 부모 작업의 ID로 앞뒤 관계를 표시합니다. |
| context 전파 | 송장 번호 붙이기 | 다른 서비스를 호출할 때 `traceparent` 헤더로 요청과 작업의 식별자를 넘기는 일 |
| SDK·계측 | 바코드 찍는 직원 | 앱 안에서 span을 만드는 라이브러리(수동 또는 자동 계측) |
| OTLP | 표준 택배 상자 | OpenTelemetry 전송 규격. gRPC 4317, HTTP 4318 |
| Collector | 물류 센터 | 받아서(receiver) 가공하고(processor) 내보내는(exporter) 중간 서버 |
| connector | 센터 안의 분류 라인 | 한 파이프라인의 출력을 다른 파이프라인 입력으로. spanmetrics: trace → metric |
| exemplar | 대표 견본 | 지표 한 점에 붙인 trace_id. "이 p99 값의 실제 요청은 이것" |
| 샘플링 | 표본 조사 | 모든 trace를 저장하지 않고 일부만. head(시작 시 결정) / tail(끝난 뒤 오류·지연 위주로) |

## 2. 구조

**물리 구조: 해당 없음** — 이 강의의 구성 요소는 모두 [00 강의 그림 0-1](00-overview.md)의 LAB 호스트 컨테이너로 실행됩니다.

**그림 6-1a. 논리 구조: 요청 하나가 두 서비스를 지나는 경로**

```mermaid
flowchart TB
    L["loadgen"] -->|"초당 4건"| W["shop-web<br/>web-01 · web-02"]
    W -->|"HTTP · traceparent"| A["shop-api<br/>api-01"]
    W -->|"OTLP/HTTP"| R["OTel Collector<br/>포트 4318"]
    A -->|"OTLP/HTTP"| R
```

웹 서버가 `traceparent`를 API 서버로 넘깁니다. 두 서버가 각각 보낸 작업 기록을 같은 요청으로 묶을 수 있는 이유입니다.

**그림 6-1b. 논리 구조: 같은 작업 기록에서 트레이스와 지표 만들기**

```mermaid
flowchart TB
    R["OTLP 수신"] -->|"메모리 제한 · dc1 표시 · 묶음 처리"| P["처리한 스팬"]
    P -->|"OTLP gRPC"| T[("Tempo 3.1<br/>로컬 블록")]
    P -->|"spanmetrics"| E["지표 노출<br/>포트 8889"]
    M["Prometheus"] -->|"지표 수집"| E
```

Collector(contrib 0.166)는 HTTP 4318 또는 gRPC 4317로 받습니다. `memory_limiter`, `resource(dc=dc1)`, `batch`를 거친 스팬은 `otlp/tempo`로 전송됩니다.

**그림 6-1c. 논리 구조: 느린 요청의 로그까지 찾아가기**

```mermaid
flowchart LR
    P["Prometheus 지표"] -->|"exemplar 선택"| T["Tempo 트레이스"]
    T -->|"trace_id로 검색"| L["Loki 로그"]
```

웹과 API 서버가 `/metrics`에 남긴 exemplar에서 시작합니다. Grafana에서 트레이스를 연 뒤 같은 `trace_id`를 가진 `app.log`를 찾습니다.

| 구성 | LAB |
| --- | --- |
| 앱 계측 | [app.py](../labs/sim/app.py): OpenTelemetry Python SDK 1.46.1, span 3단(서버 → 클라이언트 → db.query), `propagate.inject/extract` |
| Collector | [otelcol/config.yaml](../labs/configs/otelcol/config.yaml) |
| Tempo | [tempo.yaml](../labs/configs/tempo/tempo.yaml): 단일 바이너리, 로컬 디스크 |
| 도우미 | `trace <id>`: span 트리 출력, `vcurl`: 내부 주소 호출 |

## 3. 동작 흐름 — 요청 하나

**그림 6-2. 동작 흐름: 요청 하나**

```mermaid
sequenceDiagram
    autonumber
    participant L as loadgen
    participant W as web-02
    participant A as api-01
    participant C as Collector
    participant T as Tempo
    L->>W: GET /
    W->>W: span "GET /" (SERVER) 시작, trace_id=6ad3...
    W->>A: GET /items  traceparent: 00-6ad3...-b1f0...-01
    A->>A: 헤더에서 context 복원 → span "GET /items" (부모 = web의 CLIENT span)
    A->>A: span "db.query" 0.04초
    A-->>W: 200
    W-->>L: 200
    W-)C: span 2개 (배치로 비동기 전송)
    A-)C: span 2개
    C->>T: 같은 trace_id로 저장
    C->>C: spanmetrics: traces_span_metrics_calls_total{service_name="shop-api",span_name="GET /items"} +1
```

## 4. 기능 한눈에 — TraceQL

TraceQL은 span 속성으로 트레이스를 찾습니다.

```text
{ resource.service.name = "shop-api" }                         서비스로
{ resource.service.name = "shop-api" && duration > 500ms }     느린 span
{ status = error }                                             오류 span
{ span.db.system = "postgresql" } | avg(duration) > 100ms      집계 조건
{ name = "GET /" } >> { name = "db.query" && duration > 1s }   하위 span 조건(구조 질의)
```

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　한 요청의 추적 정보 → 서비스별 지연 구간

1. **Skydive에 요청** “이 실습에서 ‘한 요청의 추적 정보’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 6-1. 요청 하나 보내고 그 트레이스 펼치기’입니다.
3. **결과 확인** **서비스별 지연 구간**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** LAB 6-1에서 web의 CLIENT span 길이와 api의 SERVER span 길이의 차이는 무엇을 뜻하는가?

실행기 계획 · 실행 후 직접 확인 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 6-1. 요청 하나 보내고 그 트레이스 펼치기

```bash
vcurl http://web-01:8080/; echo
sleep 8
TID=$(curl -s --noproxy '*' -G localhost:3200/api/search --data-urlencode 'q={ resource.service.name = "shop-web" && resource.host.name = "web-01" }' --data-urlencode limit=1 | jq -r '.traces[0].traceID')
echo "trace_id=$TID"
trace "$TID"
```

```text
{"from": "web-01", "items": [{"id": 0, "name": "item-0"}, {"id": 1, "name": "item-1"}, {"id": 2, "name": "item-2"}]}
trace_id=1c32bcb639970045ed669a8e15748c44
  시작     길이    span
    0.0ms    52.2ms  shop-web@web-01  GET /
    0.0ms    52.1ms    shop-web@web-01  GET api /items
    1.1ms    50.4ms      shop-api@api-01  GET /items
    1.4ms    50.1ms        shop-api@api-01  db.query
```

web의 `GET api /items`(CLIENT)와 api의 `GET /items`(SERVER)의 차이가 네트워크·큐잉 시간입니다. 대부분의 시간이 `db.query`에 있습니다. 서로 다른 서버의 span이 한 트리로 묶인 것은 `traceparent` 헤더 덕분입니다.

### LAB 6-2. Collector 파이프라인과 유실 확인

```bash
pq 'sum by (receiver) (rate(otelcol_receiver_accepted_spans[1m]))'
pq 'sum by (exporter) (rate(otelcol_exporter_sent_spans[1m]))'
pq 'sum(rate(otelcol_receiver_refused_spans[5m])) or vector(0)'
pq 'sum(rate(otelcol_exporter_send_failed_spans[5m])) or vector(0)'
```

```text
receiver=otlp  =>  10.622222222222222
exporter=otlp/tempo  =>  10.622222222222222
  =>  0
  =>  0
```

받은 수 ≈ 보낸 수, 거부·실패 0이면 정상입니다. (Collector 내부 지표는 OpenTelemetry 이름 규칙을 따라 `_total` 접미사가 없고, `send_failed` 지표는 실패가 처음 생길 때 나타나서 `or vector(0)`을 붙였습니다.) Tempo가 내려가면 `send_failed`가 늘고, 재시도 큐가 차면 Collector가 버립니다. `memory_limiter`는 Collector가 메모리를 다 쓰기 전에 받기를 거부(refused)해 Collector 자체가 죽는 것을 막습니다.

### LAB 6-3. 트레이스에서 만든 RED 지표

```bash
pq 'sum by (service_name, span_name) (rate(traces_span_metrics_calls_total{span_kind="SPAN_KIND_SERVER"}[1m]))'
pq 'histogram_quantile(0.99, sum by (service_name, le) (rate(traces_span_metrics_duration_milliseconds_bucket{span_kind="SPAN_KIND_SERVER"}[1m])))'
```

```text
service_name=shop-web span_name=GET /  =>  2.7111111111111112
service_name=shop-api span_name=GET /items  =>  2.7333333333333334
service_name=shop-web  =>  2369.2857142857147
service_name=shop-api  =>  2368.2142857142853
```

앱이 `/metrics`를 직접 내놓지 않아도, 트레이스만 보내면 Collector가 요청 수(Rate)·오류(Errors)·지연(Duration)을 만들어 줍니다. 단, **샘플링을 하면 이 지표도 표본 기준**이 되므로 샘플링 전에 spanmetrics를 계산하도록 파이프라인 순서를 둡니다.

### LAB 6-4. 느린 요청 찾기 — TraceQL

api의 DB 쿼리를 느리게 만듭니다(0.6~1.5초).

```bash
fault api-01 app slow
sleep 30
curl -s --noproxy '*' -G localhost:3200/api/search --data-urlencode 'q={ resource.service.name = "shop-api" && name = "db.query" && duration > 500ms }' --data-urlencode limit=3 --data-urlencode start=$(( $(date +%s) - 300 )) --data-urlencode end=$(date +%s) |
  jq -c '.traces[] | {traceID, rootServiceName, durationMs}'
SLOW=$(curl -s --noproxy '*' -G localhost:3200/api/search --data-urlencode 'q={ name = "db.query" && duration > 500ms }' --data-urlencode limit=1 --data-urlencode start=$(( $(date +%s) - 300 )) --data-urlencode end=$(date +%s) | jq -r '.traces[0].traceID')
trace "$SLOW"
```

```text
app fault = slow
{"traceID":"2ceacb98522fb9e890882be01969b00e","rootServiceName":"shop-web","durationMs":662}
{"traceID":"397f47880d09da1eaab961b8027ad6f","rootServiceName":"shop-web","durationMs":1471}
{"traceID":"3172078b770020f3872643de8187d3bd","rootServiceName":"shop-web","durationMs":1287}
  시작     길이    span
    0.0ms  1356.8ms  shop-web@web-02  GET /
    0.0ms  1356.7ms    shop-web@web-02  GET api /items
    1.2ms  1354.9ms      shop-api@api-01  GET /items
    1.4ms  1354.6ms        shop-api@api-01  db.query
```

### LAB 6-5. 지표 → exemplar → 트레이스 → 로그

느린 상태가 계속되는 동안, p99 지표 점에 붙은 exemplar(trace_id)를 꺼냅니다. Grafana에서는 그래프 위의 점을 누르면 Tempo로 넘어가는 동작입니다.

```bash
pq 'service:http_latency_seconds:p99_1m'
END=$(date +%s)
EX=$(curl -s --noproxy '*' -G localhost:9090/api/v1/query_exemplars \
  --data-urlencode 'query=http_request_duration_seconds_bucket{service="shop-web", le="+Inf"} or http_request_duration_seconds_bucket{service="shop-web", le="2.5"} or http_request_duration_seconds_bucket{service="shop-web", le="1.0"}' \
  --data-urlencode start=$((END - 60)) --data-urlencode end=$END | jq -r '[.data[].exemplars[]] | sort_by(.value) | last | "\(.labels.trace_id) \(.value)"')
echo "가장 느린 exemplar: $EX (trace_id, 초)"
trace "${EX%% *}"
lq "{source=\"app\"} | trace_id=\"${EX%% *}\" | json | line_format \"{{.service}} {{.status}} {{.duration_ms}}ms\"" 5m 5
fault api-01 app ok
```

```text
service=shop-api  =>  2.295624999999999
service=shop-web  =>  2.333333333333334
가장 느린 exemplar: c7d8701212bf547514b4cca4b2c683cf 1.4201 (trace_id, 초)
  시작     길이    span
    0.0ms  1420.0ms  shop-web@web-02  GET /
    0.1ms  1419.9ms    shop-web@web-02  GET api /items
    1.1ms  1418.1ms      shop-api@api-01  GET /items
    1.2ms  1417.9ms        shop-api@api-01  db.query
08:12:35 web-02  shop-web 200 1420.1ms
08:12:35 api-01  shop-api 200 1418.2ms
app fault = ok
```

세 신호가 같은 trace_id 하나로 이어졌습니다: **지표**(p99가 1초를 넘음) → **트레이스**(시간은 api-01의 db.query에서 씀) → **로그**(그 요청의 서버별 기록). 이 연결이 Grafana 데이터 소스 설정([datasources.yaml](../labs/configs/grafana/provisioning/datasources/datasources.yaml)의 `exemplarTraceIdDestinations`, `tracesToLogsV2`, `derivedFields`)입니다.

### LAB 6-6. 오류 span

```bash
fault api-01 app error
sleep 20
curl -s --noproxy '*' -G localhost:3200/api/search --data-urlencode 'q={ status = error }' --data-urlencode limit=2 --data-urlencode start=$(( $(date +%s) - 300 )) --data-urlencode end=$(date +%s) | jq -c '.traces[] | {traceID, rootServiceName, rootTraceName}'
ERR=$(curl -s --noproxy '*' -G localhost:3200/api/search --data-urlencode 'q={ status = error && resource.service.name = "shop-api" }' --data-urlencode limit=1 --data-urlencode start=$(( $(date +%s) - 300 )) --data-urlencode end=$(date +%s) | jq -r '.traces[0].traceID')
trace "$ERR"
pq 'sum by (service_name, status_code) (rate(traces_span_metrics_calls_total{span_kind="SPAN_KIND_SERVER"}[1m]))'
fault api-01 app ok
```

```text
app fault = error
{"traceID":"22b11e28054a63fa3651507e7aadf61d","rootServiceName":"shop-web","rootTraceName":"GET /"}
{"traceID":"dc0b78bcb2a9c1c37eb7af14df25c4f","rootServiceName":"shop-web","rootTraceName":"GET /"}
  시작     길이    span
    0.0ms    47.5ms  shop-web@web-02  GET / [ERROR api returned 500]
    0.0ms    47.3ms    shop-web@web-02  GET api /items [ERROR RuntimeError: api returned 500]
    1.1ms    45.3ms      shop-api@api-01  GET /items [ERROR upstream db connection reset]
    1.2ms    44.7ms        shop-api@api-01  db.query
service_name=shop-web status_code=STATUS_CODE_UNSET  =>  2.6888888888888887
service_name=shop-api status_code=STATUS_CODE_UNSET  =>  2.711111111111111
service_name=shop-web status_code=STATUS_CODE_ERROR  =>  0.2444444444444444
service_name=shop-api status_code=STATUS_CODE_ERROR  =>  0.2444444444444444
app fault = ok
```

## 6. Tempo와 Jaeger, 샘플링

| 기준 | Tempo | Jaeger v2 |
| --- | --- | --- |
| 저장 | 객체 저장소(로컬·S3 호환)만, 인덱스 최소 | Cassandra·Elasticsearch/OpenSearch·Badger·메모리 |
| 검색 | TraceQL(속성·구조·집계) | 서비스·연산·태그 검색 UI |
| 구조 | Grafana 생태계와 통합(exemplar·로그 연결) | v2부터 OpenTelemetry Collector 기반 단일 바이너리 |
| 어울리는 곳 | Grafana·Loki를 쓰는 조직, 대용량 저비용 | 이미 OpenSearch 운영 중, Jaeger UI 선호 |

| 샘플링 | 어디서 | 장점 | 단점 |
| --- | --- | --- | --- |
| head(비율) | SDK `TraceIdRatioBased` | 간단, 비용 예측 쉬움 | 드문 오류·느린 요청을 놓침 |
| tail | Collector `tail_sampling` processor | 오류·지연 trace는 100% 저장 | 한 trace의 span이 같은 Collector에 모여야 함(load-balancing exporter), 메모리 |
| 없음(LAB) | — | 전부 보임 | 트래픽이 크면 저장 비용 |

## 7. 제약사항

| 제약 | 내용 |
| --- | --- |
| 계측 필요 | 앱이 span을 만들어야 함. 레거시 앱·상용 패키지는 eBPF 기반 자동 계측([OpenTelemetry eBPF Instrumentation](https://opentelemetry.io/docs/zero-code/obi/)) 검토 |
| 전파 끊김 | 메시지 큐·배치·스레드 풀에서 context를 넘기지 않으면 트리가 끊김 |
| 시계 | 서버 간 시각 차이가 있으면 span 순서가 어긋나 보임 → NTP |
| 저장 | 전수 저장은 비쌈. 보관 기간을 지표·로그보다 짧게(수일) |
| LAB | 앱이 두 단계뿐인 단순 서비스. db.query는 실제 DB가 아닌 sleep |

## 8. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| 트레이스가 안 보임 | `otelcol_receiver_accepted_spans`이 느는가 | 앱 OTLP 주소·포트(4318/HTTP는 `/v1/traces` 경로) |
| 서비스마다 trace가 따로 생김 | 하위 서비스 span의 parent | 호출 쪽 `inject`, 받는 쪽 `extract` 누락 |
| `send_failed` 증가 | Collector 로그 | Tempo 주소·TLS 설정(`tls.insecure`) |
| exemplar가 없음 | Prometheus `--enable-feature=exemplar-storage`, 앱이 OpenMetrics 형식인가 | 기능 플래그, scrape 형식 |

## 9. 확인 문제

1. LAB 6-1에서 web의 CLIENT span 길이와 api의 SERVER span 길이의 차이는 무엇을 뜻하는가?
2. head 샘플링 10%를 적용하면 spanmetrics의 요청 수는 어떻게 되는가? 해결책은?
3. 사용자가 "가끔 느리다"고 할 때 지표·트레이스·로그를 어떤 순서로 보겠는가?

## 참고 자료

- [OpenTelemetry Python 수동 계측](https://opentelemetry.io/docs/languages/python/instrumentation/) · [context 전파](https://opentelemetry.io/docs/concepts/context-propagation/)
- [Collector 내부 지표](https://opentelemetry.io/docs/collector/internal-telemetry/) · [tail_sampling processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/tailsamplingprocessor)
- [Tempo API](https://grafana.com/docs/tempo/latest/api_docs/) · [Jaeger v2 문서](https://www.jaegertracing.io/docs/latest/)
- [Prometheus exemplar 저장](https://prometheus.io/docs/prometheus/latest/feature_flags/#exemplars-storage) · [OpenMetrics exemplar](https://prometheus.io/docs/specs/om/open_metrics_spec/#exemplars)
