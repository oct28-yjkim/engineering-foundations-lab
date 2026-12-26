# 05. 로그 — Alloy로 모으고 Loki에 쌓기 (syslog·파일·journald)

[← 04 서비스 디스커버리](04-service-discovery.md) · [코스 개요](../README.md) · [다음: 06 트레이스 →](06-traces-otel-tempo.md)

[Grafana Loki 아키텍처](https://grafana.com/docs/loki/latest/get-started/architecture/) · [LogQL](https://grafana.com/docs/loki/latest/query/) · [라벨 설계 모범 사례](https://grafana.com/docs/loki/latest/get-started/labels/bp-labels/) · [Grafana Alloy 컴포넌트](https://grafana.com/docs/alloy/latest/reference/components/) · [RFC 5424 syslog](https://www.rfc-editor.org/rfc/rfc5424) · [RFC 3164 BSD syslog](https://www.rfc-editor.org/rfc/rfc3164)

여러 장비에서 같은 시간대에 발생한 오류를 찾으려면 로그를 한곳에서 검색할 수 있어야 합니다. Alloy가 로그를 모아 Loki에 보내면 서버와 서비스 이름으로 범위를 좁혀 내용을 검색할 수 있습니다.

이 강의를 마치면:

- Loki가 라벨(인덱스)과 청크(본문)를 나눠 저장하는 방식을 설명하고, 어떤 값을 라벨로 두면 안 되는지 판단합니다.
- Alloy 파이프라인(파일 감시 → JSON 파싱 → 라벨·structured metadata → 전송)과 syslog 수신기를 읽습니다.
- LogQL로 줄 찾기, JSON 필드 거르기, 로그를 숫자로 바꾸기(초당 줄 수, p99 지연)를 합니다.
- 로그 기반 알림을 만들고, **syslog UDP는 수집기가 죽은 동안 유실되지만 파일 로그는 따라잡는다**는 차이를 실제로 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 스트림 | 서랍 하나 | 같은 라벨 조합을 가진 로그의 묶음 |
| 라벨 | 서랍 이름표 | 서버나 서비스 이름처럼 로그를 찾는 데 쓰는 분류 기준. 값의 종류가 적은 항목이 적합합니다. |
| 청크 | 서랍 속 서류 뭉치 | 같은 스트림의 로그 본문을 모아 압축한 저장 단위 |
| structured metadata | 서류에 붙인 포스트잇 | 인덱싱하지 않지만 줄마다 붙는 키-값. `trace_id`처럼 값이 매번 다른 것 |
| LogQL | 서랍 검색 문법 | 라벨로 스트림을 고른 뒤 문자열·JSON 필드로 거르고, 숫자로 집계까지 하는 쿼리 언어 |
| Alloy | 우체부 | Grafana의 수집 에이전트(옛 Promtail·Grafana Agent 후속). 로그·지표·트레이스를 컴포넌트로 연결 |
| syslog | 장비의 공용 우편 | 장비·OS가 사건을 보내는 표준. RFC3164(옛 BSD 형식, 주로 UDP 514), RFC5424(구조화, TCP·TLS 가능) |
| journald | systemd의 일지 | 리눅스 서비스 로그 저장소. `journalctl -u nginx` |
| 위치 파일(positions) | 책갈피 | 파일을 어디까지 읽었는지 기록. 에이전트가 재시작해도 이어 읽음 |

## 2. 구조

**물리 구조: 해당 없음** — 이 강의의 구성 요소는 모두 [00 강의 그림 0-1](00-overview.md)의 LAB 호스트 컨테이너로 실행됩니다.

**그림 5-1a. 논리 구조: Alloy가 파일과 syslog를 받는 방법**

```mermaid
flowchart TB
    F["서버 4대<br/>app.log"] -->|"파일 탐색"| M["local.file_match"]
    M -->|"읽은 위치 저장"| S["loki.source.file"]
    S -->|"JSON 한 줄"| P["loki.process"]
    P -->|"라벨 추가"| W["loki.write"]
    N["서버 · 스위치"] -->|"syslog"| Y["loki.source.syslog"]
    Y -->|"전달"| W
```

서버의 `/var/log/app/app.log`는 `discovery.relabel`로 호스트를 구분합니다. `level`과 `service`는 라벨로, `trace_id`는 구조화된 메타데이터로 남깁니다. 이 실습에서는 journald를 쓰지 않습니다.

| 발신 장치 | syslog 형식 | Alloy 수신 포트 |
| --- | --- | --- |
| 서버 | RFC 5424 | TCP 1514 |
| 스위치 | RFC 3164 | UDP 514 |

**그림 5-1b. 논리 구조: Loki가 로그를 저장하고 조회하는 방법**

```mermaid
flowchart TB
    W["Alloy · loki.write"] -->|"HTTP push"| D["Loki · distributor"]
    D -->|"분배"| I["ingester"]
    I -->|"청크 기록"| S[("파일시스템<br/>TSDB 인덱스와 청크")]
    G["Grafana Explore · lq"] -->|"LogQL"| Q["querier"]
    Q -->|"조회"| S
```

Alloy의 상태는 12345번 포트에서 확인합니다. Loki는 3100번 포트로 받고, `ruler`가 LogQL 경보를 평가해 Alertmanager로 보냅니다.

| 구성 | LAB |
| --- | --- |
| Alloy v1.22.0 | [config.alloy](../labs/configs/alloy/config.alloy) — 서버 로그 볼륨을 `/hostlogs/<호스트>/`로 마운트해 한 대가 대신 읽음 |
| Loki 3.7.11 | [loki.yaml](../labs/configs/loki/loki.yaml): schema v13 + TSDB 인덱스, 보관 7일, ruler 켬 |
| 로그 알림 | [rules/fake/syslog.yml](../labs/configs/loki/rules/fake/syslog.yml): 링크 다운 syslog, 앱 error 폭증 |

## 3. 동작 흐름 — 앱 로그 한 줄

앱이 남긴 한 줄을 따라가 봅니다.

```json
{"level":"error","service":"shop-api","trace_id":"c311...","msg":"upstream db connection reset"}
```

**그림 5-2a. 동작 흐름: 앱 로그 한 줄에서 라벨 추출**

```mermaid
sequenceDiagram
    autonumber
    participant A as api-01 앱
    participant F as app.log
    participant Y as Alloy
    A->>F: DB 연결 오류 한 줄 기록
    Y->>F: 새 줄 감지(tail), positions 갱신
    Y->>Y: level과 service를 라벨로 추출
```

라벨은 `{host="api-01",level="error",service="shop-api",source="app"}`입니다. `trace_id`는 메타데이터로 남습니다.

**그림 5-2b. 동작 흐름: Loki에 저장하고 오류 횟수 확인**

```mermaid
sequenceDiagram
    autonumber
    participant Y as Alloy
    participant L as Loki
    Y->>L: POST /loki/api/v1/push
    L->>L: 스트림 인덱스 갱신, 청크에 본문 추가
    Note over L: 30초마다 최근 2분의 오류 집계
```

`ruler`가 평가하는 식은 `count_over_time({source="app",level="error"}[2m])`입니다.

## 4. 기능 한눈에 — LogQL

LogQL은 `{라벨 선택}` 뒤에 파이프(`|`)로 단계를 잇습니다(표 안에 파이프를 쓸 수 없어 코드 블록으로 정리).

```text
{source="syslog", host="sw-tor-b"}                                  스트림 고르기
{source="syslog"} |= "LINK-3"                                       문자열 포함 (!= 제외, |~ 정규식)
{source="app"} | json | status >= 500                               JSON 필드로 거르기
{source="app"} | json | line_format "{{.service}} {{.duration_ms}}ms"   출력 모양 바꾸기
sum by (host) (rate({source="app"}[1m]))                            초당 줄 수
quantile_over_time(0.99, {source="app"} | json | unwrap duration_ms [1m]) by (service)   필드 값 백분위
{source="app"} | trace_id="c311..."                                 structured metadata로 거르기
```

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　로그 라벨과 검색 시간대 → 대상 서버의 사건 순서

1. **Skydive에 요청** “이 실습에서 ‘로그 라벨과 검색 시간대’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 5-1. 어떤 라벨(서랍)이 있나’입니다.
3. **결과 확인** **대상 서버의 사건 순서**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 앱 로그의 user&#95;id를 라벨로 넣자는 제안이 왔다. 무엇이라고 답하고 대안은 무엇인가?

실행기 계획 · 실행 후 직접 확인 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 5-1. 어떤 라벨(서랍)이 있나

```bash
curl -s --noproxy '*' localhost:3100/loki/api/v1/labels | jq -c .data
curl -s --noproxy '*' localhost:3100/loki/api/v1/label/host/values | jq -c .data
curl -s --noproxy '*' --get localhost:3100/loki/api/v1/series --data-urlencode 'match[]={source="app"}' | jq -c '.data[]' | head -8
```

```text
["app","filename","host","level","service","service_name","severity","source","transport"]
["api-01","db-01","sw-tor-a","sw-tor-b","web-01","web-02","web-03"]
{"host":"web-01","level":"error","service":"shop-web","service_name":"shop-web","source":"app","filename":"/hostlogs/web-01/app.log"}
{"filename":"/hostlogs/web-02/app.log","host":"web-02","level":"error","service":"shop-web","service_name":"shop-web","source":"app"}
{"filename":"/hostlogs/web-01/app.log","host":"web-01","level":"info","service":"shop-web","service_name":"shop-web","source":"app"}
{"host":"api-01","level":"error","service":"shop-api","service_name":"shop-api","source":"app","filename":"/hostlogs/api-01/app.log"}
{"level":"info","service":"shop-web","service_name":"shop-web","source":"app","filename":"/hostlogs/web-02/app.log","host":"web-02"}
{"host":"api-01","level":"info","service":"shop-api","service_name":"shop-api","source":"app","filename":"/hostlogs/api-01/app.log"}
```

스트림 수 = 라벨 값 조합 수입니다. `host` 4개 × `level` 2개 × `service` 정도라 작습니다. 여기에 `trace_id`나 `path?user=...`를 라벨로 넣으면 요청마다 새 스트림이 생겨 Loki가 느려지고 한도(`max_streams_per_user`)에 걸립니다.

### LAB 5-2. 줄 찾기와 JSON 필드

`lq`는 Loki `query_range` API를 호출해 최근 로그를 시간 역순으로 보여 주는 도우미입니다(`lq '<LogQL>' [기간] [줄 수]`).

```bash
lq '{source="app", service="shop-api"}' 2m 2
lq '{source="app"} | json | duration_ms > 55 | line_format "{{.service}} {{.path}} {{.duration_ms}}ms trace={{.trace_id}}"' 2m 4
```

```text
08:05:50 api-01  {"ts": "2026-12-06T08:05:50", "level": "info", "service": "shop-api", "msg": "request done", "method": "GET", "path": "/items", "status": 200, "duration_ms": 23.9, "trace_id": "8dcc9bc2ec9302043ba85f5aa3e4918a"}
08:05:49 api-01  {"ts": "2026-12-06T08:05:49", "level": "info", "service": "shop-api", "msg": "request done", "method": "GET", "path": "/items", "status": 200, "duration_ms": 32.3, "trace_id": "119b9570dfc645351cce0eeaa0ce45ab"}
08:05:46 api-01  shop-api /items 60.2ms trace=6cfbee4381e1fb53a344212e2c155662
08:05:46 web-02  shop-web / 62.2ms trace=6cfbee4381e1fb53a344212e2c155662
08:05:35 api-01  shop-api /items 58.9ms trace=39d35388be05d7c60edb8711a91dfd77
08:05:35 web-02  shop-web / 60.9ms trace=39d35388be05d7c60edb8711a91dfd77
```

### LAB 5-3. 로그를 숫자로

```bash
lq 'sum by (host) (rate({source="app"}[1m]))' 5m
lq 'quantile_over_time(0.99, {source="app"} | json | unwrap duration_ms [1m]) by (service)' 5m
lq 'sum by (host, app) (count_over_time({source="syslog"}[30m]))' 30m
```

```text
host=api-01  =>  3.3333333333333335
host=web-01  =>  1.65
host=web-02  =>  1.6666666666666667
service=shop-api  =>  60.20100000000001
service=shop-web  =>  62.102000000000004
app=ETH host=sw-tor-a  =>  1
app=LINK host=sw-tor-b  =>  4
app=SEC host=sw-tor-a  =>  1
app=SYS host=sw-tor-a  =>  1
app=SYS host=sw-tor-b  =>  1
app=TEST host=sw-tor-b  =>  1
app=backup host=db-01  =>  1
app=systemd host=api-01  =>  1
app=systemd host=db-01  =>  1
app=systemd host=web-01  =>  1
app=systemd host=web-02  =>  1
app=systemd host=web-03  =>  2
```

로그로도 지표를 만들 수 있지만, 매번 청크를 풀어 계산하므로 **자주 보는 값은 앱 `/metrics`로 내보내는 것이 싸고 빠릅니다**. 로그 기반 지표는 "지표로 내보내지 않은 것을 사후에 셀 때" 씁니다.

### LAB 5-4. syslog 두 형식 보내 보기

서버(RFC5424, TCP)와 스위치(RFC3164, UDP)에서 직접 한 줄씩 보냅니다.

```bash
dc exec -T db-01 syslog-send --rfc5424 --app backup --severity 3 "nightly backup failed: /data/pg_dump exit 1"
dc exec -T sw-tor-a syslog-send --rfc3164 --app SEC --severity 4 "%SEC-4-LOGIN: Login failed for user admin from 10.0.9.9"
sleep 3
lq '{source="syslog"} |~ "backup|LOGIN"' 2m 2
curl -s --noproxy '*' --get localhost:3100/loki/api/v1/series --data-urlencode 'match[]={source="syslog", app=~"backup|SEC"}' | jq -c '.data[]'
```

```text
08:05:51 sw-tor-a  %SEC-4-LOGIN: Login failed for user admin from 10.0.9.9
08:05:50 db-01  nightly backup failed: /data/pg_dump exit 1
{"transport":"udp","app":"SEC","host":"sw-tor-a","service_name":"SEC","severity":"warning","source":"syslog"}
{"severity":"error","source":"syslog","transport":"tcp","app":"backup","host":"db-01","service_name":"backup"}
```

Alloy가 syslog 헤더의 호스트 이름·앱 이름·심각도를 `host`, `app`, `severity` 라벨로 옮겼습니다([config.alloy](../labs/configs/alloy/config.alloy)의 `loki.relabel "syslog"`). 장비가 보내는 시각이 틀리면(시간대 미설정, NTP 없음) 로그 순서가 뒤섞이므로 장비 NTP 설정이 로그 품쿼리 전제입니다.

### LAB 5-5. trace_id로 한 요청의 로그 모으기

trace_id는 라벨이 아니라 structured metadata입니다. 인덱스는 없지만 스트림을 고른 뒤 거를 수 있습니다.

```bash
TID=$(lq '{source="app", service="shop-web"}' 1m 1 | grep -o '"trace_id": "[0-9a-f]*"' | head -1 | cut -d'"' -f4)
echo "trace_id=$TID"
lq "{source=\"app\"} | trace_id=\"$TID\"" 5m 5
```

```text
trace_id=72adf983a9e613368a3b6163019112c7
08:05:53 api-01  {"ts": "2026-12-06T08:05:53", "level": "info", "service": "shop-api", "msg": "request done", "method": "GET", "path": "/items", "status": 200, "duration_ms": 54.6, "trace_id": "72adf983a9e613368a3b6163019112c7"}
08:05:53 web-01  {"ts": "2026-12-06T08:05:53", "level": "info", "service": "shop-web", "msg": "request done", "method": "GET", "path": "/", "status": 200, "duration_ms": 56.4, "trace_id": "72adf983a9e613368a3b6163019112c7"}
```

web과 api 두 서버의 로그가 같은 trace_id로 묶였습니다. 다음 강의에서 같은 ID로 Tempo의 트레이스를 엽니다.

### LAB 5-6. 로그 기반 알림 — 앱 error 폭증

api-01이 30% 확률로 500을 내게 만듭니다. Loki ruler의 `AppErrorLogBurst`(2분간 error 10줄 초과, 1분 유지)를 기다립니다.

```bash
fault api-01 app error
sleep 150
curl -s --noproxy '*' localhost:3100/prometheus/api/v1/alerts | jq -r '.data.alerts[] | "\(.state)  \(.labels.alertname)  host=\(.labels.host)  value=\(.value)"'
lq '{source="app", level="error"} | json | line_format "{{.service}} {{.msg}}"' 1m 3
fault api-01 app ok
```

```text
app fault = error
firing  AppErrorLogBurst  host=api-01  value=1.17e+02
firing  AppErrorLogBurst  host=web-01  value=5.1e+01
firing  AppErrorLogBurst  host=web-02  value=6.6e+01
08:08:22 web-02  shop-web api returned 500
08:08:22 api-01  shop-api upstream db connection reset
08:08:21 api-01  shop-api upstream db connection reset
app fault = ok
```

Loki ruler 알림은 Prometheus를 거치지 않고 Alertmanager로 바로 갑니다(`ruler.alertmanager_url`). 그래서 `alerts`(Prometheus) 대신 Loki API나 `amalerts`로 봅니다. 같은 사건을 Prometheus 규칙 `HighErrorRate`(앱 지표)도 잡습니다. 지표 기반 알림을 기본으로, 지표가 없는 사건(특정 오류 문구, 보안 로그)에 로그 알림을 씁니다.

### LAB 5-7. 수집기가 죽으면 — UDP syslog와 파일 로그의 차이

Alloy를 30초 멈춘 동안 스위치 syslog 3줄을 보내고, 그동안 앱 로그 파일에도 줄이 쌓이게 둡니다.

```bash
dc stop alloy 2>&1 | tail -1
for i in 1 2 3; do dc exec -T sw-tor-b syslog-send --rfc3164 --app TEST "while-collector-down #$i"; done
DOWN_FROM=$(date +%s); sleep 30; DOWN_TO=$(date +%s)
dc start alloy 2>&1 | tail -1
sleep 5
dc exec -T sw-tor-b syslog-send --rfc3164 --app TEST "after-collector-up"
sleep 10
lq '{source="syslog", app="TEST"}' 1m 10
curl -s --noproxy '*' --get localhost:3100/loki/api/v1/query \
  --data-urlencode "query=sum(count_over_time({source=\"app\"}[$((DOWN_TO - DOWN_FROM))s]))" --data-urlencode "time=${DOWN_TO}000000000" |
  jq -r '"Alloy가 멈춘 동안 쓰인 앱 로그: \(.data.result[0].value[1])줄 → 재시작 후 수집됨"'
```

```text
 Container onprem-lab-alloy-1 Stopped 
 Container onprem-lab-alloy-1 Started 
08:09:01 sw-tor-b  after-collector-up
Alloy가 멈춘 동안 쓰인 앱 로그: 204줄 → 재시작 후 수집됨
```

UDP syslog는 받는 쪽이 없으면 **그대로 사라집니다**(장비는 보낸 것으로 끝). 파일 로그는 Alloy가 위치(positions)를 기억하므로 재시작 후 **밀린 줄까지 따라잡습니다**. 그래서 중요한 장비 로그는 (1) 수집기를 이중화하거나 (2) 장비 → 로컬 rsyslog(디스크 큐) → Alloy처럼 중계 서버에 버퍼를 둡니다.

### LAB 5-8. 수집기 자신 감시

```bash
pq 'sum by (component_id) (rate(loki_source_file_read_lines_total[1m]))'
pq 'sum by (component_id) (increase(loki_source_syslog_entries_total[10m]))'
pq 'sum(rate(loki_write_dropped_entries_total[5m]))'
```

```text
component_id=loki.source.file.app  =>  4.755555555555555
component_id=loki.source.syslog.devices  =>  5.128205128205128
  =>  0
```

`loki_write_dropped_entries_total`이 늘면 Loki가 거부(한도 초과·형식 오류)하고 있다는 뜻입니다. `rate(loki_source_file_read_lines_total)`가 0으로 떨어지면 로그 파일 이름이 바뀌었거나(로그 로테이션 설정) 앱이 멈춘 것입니다.

### 실제 서버의 journald 수집

LAB 컨테이너에는 systemd가 없어 실행하지 않았습니다. 실제 서버의 Alloy 설정은 [config.alloy](../labs/configs/alloy/config.alloy) 아래쪽 주석 블록을 켭니다. 요점은 다음과 같습니다.

| 항목 | 설정 |
| --- | --- |
| 컴포넌트 | `loki.source.journal` (`max_age = "12h"`로 첫 기동 때 과거 12시간만) |
| 라벨 | `__journal__systemd_unit` → `unit`, `__journal_priority_keyword` → `level` |
| 권한 | Alloy 실행 계정을 `systemd-journal` 그룹에 추가, `/var/log/journal` 읽기 |
| 영속 | `/etc/systemd/journald.conf`의 `Storage=persistent` (아니면 재부팅 때 사라짐) |

## 6. Loki와 OpenSearch — 언제 무엇을

리포의 [OpenSearch 코스](../../../search/opensearch/README.md)도 로그 저장소로 많이 쓰입니다.

| 기준 | Loki | OpenSearch(+ Data Prepper·Fluent Bit) |
| --- | --- | --- |
| 인덱스 | 라벨만 | 본문 전체(역인덱스) |
| 저장 비용 | 낮음(압축 청크, 객체 저장소) | 높음(인덱스가 본문보다 커지기도 함) |
| 검색 | 라벨로 좁힌 뒤 훑기. 넓은 기간 전문 검색은 느림 | 임의 단어 검색·집계가 빠름 |
| 운영 | 단일 바이너리부터 시작, 스키마 거의 없음 | 샤드·매핑·힙 관리 필요 |
| 어울리는 곳 | 운영 로그, Grafana 중심 관측 | 보안 분석(SIEM), 감사 로그 장기 검색 |

## 7. 제약사항

| 제약 | 내용 |
| --- | --- |
| 라벨 카디널리티 | 값 종류가 많은 라벨 금지(요청 ID, 사용자, IP). 스트림 폭증 |
| 순서 | 한 스트림 안에서 시각이 크게 뒤로 가는 줄은 거부될 수 있음(`unordered_writes`는 기본 허용이지만 범위 제한) |
| 전문 검색 | 긴 기간에 걸친 문자열 검색은 모든 청크를 풀어야 해 느림 → 기간과 라벨로 먼저 좁힘 |
| UDP syslog | 유실·순서 보장 없음, 메시지 길이 제한(보통 1KB~64KB) |
| RFC3164 | 연도·시간대 정보 없음 → 장비 시간대·NTP 확인 |
| LAB | 한 Alloy가 모든 서버 로그를 마운트해 읽음. 실서버는 서버마다 Alloy |

## 8. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| 로그가 안 들어옴 | Alloy UI(:12345)의 컴포넌트 상태, `loki_write_dropped_entries_total` | 경로 패턴, 권한, Loki 주소 |
| syslog가 일부만 | `loki_source_syslog_parsing_errors_total` | 장비 형식과 `syslog_format`(rfc3164/rfc5424) 일치 |
| `entry too far behind` | 장비·서버 시각 | NTP, `stage.timestamp` 형식 |
| 쿼리 느림·타임아웃 | 라벨 없이 넓은 기간 | 라벨로 좁히기, 기간 축소, 자주 보는 값은 지표로 |
| `max streams` 오류 | 라벨 값 종류 | 고유값을 structured metadata로 이동 |

## 9. 확인 문제

1. 앱 로그의 `user_id`를 라벨로 넣자는 제안이 왔다. 무엇이라고 답하고 대안은 무엇인가?
2. 스위치 syslog를 UDP 514로 Alloy 한 대에 직접 보내는 구성의 약점 두 가지와 보완책은?
3. "5xx 비율" 알림을 로그(LogQL)로 만들 때와 앱 지표(PromQL)로 만들 때의 비용·지연 차이는?

## 참고 자료

- [Loki 단일 바이너리 설치·설정](https://grafana.com/docs/loki/latest/setup/install/docker/) · [Loki 보관(retention)](https://grafana.com/docs/loki/latest/operations/storage/retention/)
- [structured metadata](https://grafana.com/docs/loki/latest/get-started/labels/structured-metadata/) · [Loki ruler(로그 알림)](https://grafana.com/docs/loki/latest/alert/)
- [Alloy loki.source.syslog](https://grafana.com/docs/alloy/latest/reference/components/loki/loki.source.syslog/) · [loki.source.journal](https://grafana.com/docs/alloy/latest/reference/components/loki/loki.source.journal/) · [loki.source.file](https://grafana.com/docs/alloy/latest/reference/components/loki/loki.source.file/)
- [Promtail → Alloy 전환 안내](https://grafana.com/docs/alloy/latest/set-up/migrate/from-promtail/)
- [rsyslog 큐(디스크 버퍼)](https://www.rsyslog.com/doc/concepts/queues.html)
