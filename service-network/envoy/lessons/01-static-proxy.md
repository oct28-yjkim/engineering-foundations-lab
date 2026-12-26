# E-01. Envoy 딥다이브 — listener · route · cluster로 요청 한 번 보내기

[← 공통 기초 03 Response](../../basics/04-response-control.md) · [학습 순서](../../learning-path.md) · [다음: E-02 라우팅 →](02-routing.md)

앱에 버전을 물었더니 `v1`이라고 답했습니다. 이번에는 요청을 중간에서 전달하는 프로그램인 **Envoy**를 거쳐 같은 질문을 보냅니다. 답은 여전히 `v1`인데 비어 있던 `request_id` 자리에 긴 번호가 하나 생깁니다.

이 번호를 들고 앱의 로그를 열어 보면 방금 보낸 요청을 찾을 수 있습니다. 요청 하나가 Envoy와 앱 두 곳을 거쳤다는 걸 직접 확인할 수 있죠. 그런데 같은 주소에 요청을 보내도 `Host` 값만 바꾸면 앱에 기록조차 남지 않을 수 있습니다.

첫 설정 파일에서 요청을 받는 포트, 이름과 경로를 확인하는 규칙, 마지막으로 요청을 넘겨줄 서버를 차례로 찾아보겠습니다. 그다음 `404`가 돌아왔을 때 어느 단계에서 요청이 멈췄는지 로그와 맞춰 봅시다.

[Envoy 1.40 구조 개요](https://www.envoyproxy.io/docs/envoy/v1.40.2/intro/life_of_a_request) · [route 매칭](https://www.envoyproxy.io/docs/envoy/v1.40.2/configuration/http/http_conn_man/route_matching) · [admin API](https://www.envoyproxy.io/docs/envoy/v1.40.2/operations/admin) · [access log 형식](https://www.envoyproxy.io/docs/envoy/v1.40.2/configuration/observability/access_log/usage)

이 강의를 마치면:

- 설정 파일의 listener → HTTP connection manager → route → cluster → endpoint 연결을 손으로 그립니다.
- `/config_dump`, `/clusters`, `/stats`, access log로 Envoy가 실제로 한 일을 읽습니다.
- 같은 404·503이라도 **Envoy가 만든 것인지 앱이 만든 것인지** response flag로 구분합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Listener | 건물 출입문 | Envoy가 연결을 받을 IP 주소와 포트를 지정하는 설정. 여기서는 `127.0.0.1:10000`에서 기다립니다. |
| Filter chain | 출입문 뒤 검색대 줄 | 연결에 차례로 적용하는 처리기 목록 |
| HTTP connection manager (HCM) | HTTP 통역사 | 바이트를 HTTP 요청으로 해석하고 route를 찾음 |
| Virtual host | 층 안내판 | Host 이름(`shop.local`)별 규칙 묶음 |
| Route | 안내판의 한 줄 | "경로 `/`로 오면 `app_v1`로" 같은 규칙 |
| Cluster | 같은 일을 하는 서버 묶음 | 이름 하나 + 연결 설정 + endpoint 목록 |
| Endpoint | 묶음 안의 서버 한 대 | 실제 IP:포트. 여기선 `127.0.0.1:18081` |
| Admin | 관리자 창구 | `127.0.0.1:9901`. 설정·상태·통계 조회 |
| Response flag | Envoy가 남기는 사유 코드 | `NR` 맞는 route 없음, `UF` upstream 연결 실패, `-` 정상 |

## 2. 구조

**그림 1-1. 논리 구조: Listener → HCM → route → cluster → endpoint**

```mermaid
flowchart LR
    C["curl<br/>Host: shop.local"] --> L["Listener :10000"]
    subgraph Envoy
      L --> H["HCM<br/>stat_prefix web"]
      H --> V{"virtual host<br/>domains: shop.local"}
      V -->|prefix /| R["route → app_v1"]
      H --> F["router filter"]
      R --> CL["cluster app_v1"]
      A["admin :9901"]
    end
    CL --> E["endpoint 127.0.0.1:18081<br/>backend.py v1"]
```

**그림 1-2. 물리 구조: LAB 호스트의 Envoy 컨테이너와 backend 프로세스**

```mermaid
flowchart TB
    CURL["curl (같은 호스트)"]
    subgraph HOST["LAB 호스트 (Ubuntu · Amazon Linux)"]
        subgraph CT["Docker 컨테이너 envoy-lab (--network host)"]
            ENV["envoy 프로세스<br/>listener :10000"]
            ADMIN["admin :9901"]
        end
        CFG[("01-static.yaml<br/>-v $PWD:/lab")]
        V1["backend.py v1<br/>:18081"]
        V2["backend.py v2<br/>:18082"]
    end
    CURL -->|"HTTP :10000 Host: shop.local"| ENV
    ENV -->|"읽기"| CFG
    ENV -->|"HTTP 127.0.0.1:18081"| V1
    ENV -->|"HTTP 127.0.0.1:18082"| V2
    CURL -.->|"stats · clusters 조회"| ADMIN
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class ENV,ADMIN,V1,V2 proc
    class CFG store
    class CURL ext
```

| 설정 위치 (`01-static.yaml`) | 하는 일 |
| --- | --- |
| `admin.address` | 관리자 창구 주소. loopback에만 엽니다 |
| `listeners[].address` | 요청을 받을 포트 |
| `filter_chains[].filters[]` | network filter. 여기선 HCM 하나 |
| `HCM.route_config.virtual_hosts[]` | Host 이름별 규칙 묶음 |
| `HCM.http_filters[]` | HTTP filter 목록. 마지막은 항상 `router` |
| `HCM.access_log` | 요청마다 한 줄 기록 형식 |
| `clusters[].load_assignment` | cluster에 속한 endpoint 목록 |

```yaml
# service-network/envoy/labs/01-static.yaml 핵심 부분
route_config:
  virtual_hosts:
  - name: shop
    domains: ["shop.local", "shop.local:*"]
    routes:
    - match: { prefix: "/" }
      route: { cluster: app_v1 }
clusters:
- name: app_v1
  type: STATIC
  connect_timeout: 1s
  load_assignment: { ... 127.0.0.1:18081 ... }
```

## 3. 동작 흐름

**그림 1-3a. 동작 흐름: 요청을 보낼 경로 찾기**

```mermaid
sequenceDiagram
    autonumber
    participant C as curl
    participant L as Listener
    participant H as HCM
    C->>L: TCP 연결 :10000
    C->>H: GET /version, Host: shop.local
    H->>H: x-request-id 없으면 생성
    H->>H: virtual host 고르기 (Host) → route 고르기 (path)
```

일치하는 경로가 있는지, 대상 서버에 연결할 수 있는지에 따라 응답이 달라집니다.

**그림 1-3b. 동작 흐름: 경로와 연결 상태에 따른 응답**

```mermaid
sequenceDiagram
    autonumber
    participant C as curl
    participant H as HCM
    participant R as router
    participant B as backend v1
    alt 맞는 route 없음
        H-->>C: 404 (flag NR, 앱에 안 감)
    else route → cluster app_v1
        H->>R: 요청 전달
        R->>B: endpoint 연결 + 요청
        alt 연결 실패
            R-->>C: 503 (flag UF)
        else 응답
            B-->>R: 200 / 404 / 503 (앱이 만든 값)
            R-->>C: 그대로 전달 (flag -)
        end
    end
    H->>H: access log 한 줄 기록
```

- **virtual host는 Host로, route는 path로** 고릅니다. Host가 어느 domains에도 안 맞으면 route를 볼 기회도 없이 404입니다.
- route는 **위에서부터 처음 맞는 것 하나**만 씁니다. 순서가 중요합니다.
- `x-request-id`는 Envoy가 자동으로 만들어 backend에 넘깁니다. backend 로그와 access log를 이 값으로 맞춰 봅니다.

## 4. 기능 한눈에

| 기능 | 방법 |
| --- | --- |
| 설정 문법 검사(실행 안 함) | `envoy --mode validate -c 파일` |
| 실제 적용된 전체 설정 | `curl localhost:9901/config_dump` |
| endpoint 상태·요청 수 | `curl localhost:9901/clusters` |
| 통계 | `curl 'localhost:9901/stats?filter=정규식'` |
| 준비 상태 | `curl localhost:9901/ready` → `LIVE` |
| 요청별 기록 | access log의 `%RESPONSE_FLAGS%`, `%RESPONSE_CODE_DETAILS%`, `%UPSTREAM_HOST%` |
| 로그 레벨 바꾸기 | `curl -X POST 'localhost:9901/logging?level=debug'` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　리스너와 업스트림 경로 → 프록시를 거친 접근 로그와 응답

1. **Skydive에 요청** “이 실습에서 ‘리스너와 업스트림 경로’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 1-1. 설정 검사 후 실행’입니다.
3. **결과 확인** **프록시를 거친 접근 로그와 응답**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 404 응답의 access log에 upstream=-가 찍혔습니다. 앱 팀에 먼저 연락해야 할까요?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

준비물: Docker, curl, jq, python3. Docker가 `sudo` 없이 되도록 `sudo usermod -aG docker $USER` 후 다시 로그인합니다. Windows는 WSL2 Ubuntu 안에서 실행합니다. 리포 루트에서 시작합니다.

```bash
mkdir -p ~/netlab && cp -r service-network/envoy/labs/* ~/netlab/ && cd ~/netlab
source env.sh
docker pull -q "$ENVOY_IMAGE"
backends_up
curl -s localhost:18081/version; curl -s localhost:18082/version
```

예상 출력:

<!-- lab: expect -->
```text
docker.io/envoyproxy/envoy:v1.40.2
{"version": "v1", "request_id": "-", "host": "localhost:18081"}
{"version": "v2", "request_id": "-", "host": "localhost:18082"}
```

`--network host`로 Envoy 컨테이너가 호스트의 `127.0.0.1`을 같이 씁니다. 그래서 설정의 `127.0.0.1:18081`이 호스트에서 뜬 backend를 가리킵니다.

### LAB 1-1. 설정 검사 후 실행

```bash
envoy_check 01-static.yaml
envoy_up 01-static.yaml
```

예상 출력:

<!-- lab: expect -->
```text
configuration '/lab/01-static.yaml' OK
LIVE
```

### LAB 1-2. 직접 요청과 프록시 요청 비교

```bash
curl -s -H 'Host: shop.local' localhost:10000/version
for i in $(seq 20); do curl -s -H 'Host: shop.local' localhost:10000/version | jq -r .version; done | sort | uniq -c
access_log 1
```

예상 출력(Envoy 1.40.2):

<!-- lab: expect -->
```text
{"version": "v1", "request_id": "0e91b427-699c-4881-8c53-12ec1da6906d", "host": "shop.local"}
     20 v1
shop.local /version code=200 flags=- details=via_upstream upstream=127.0.0.1:18081 rid=35d7617f-a1cf-4577-8746-f4e4abb29774 ms=0
```

직접 요청 때는 `request_id`가 `-`였는데, Envoy를 거치니 UUID가 붙었습니다. Envoy가 만든 값입니다. `grep <그 UUID> v1.log`로 backend 로그에서 같은 요청을 찾을 수 있습니다.

### LAB 1-3. admin으로 실제 상태 읽기

```bash
curl -s localhost:9901/clusters | grep -E 'app_v1::127.0.0.1:18081::(health_flags|rq_total|cx_active)'
curl -s localhost:9901/config_dump | jq -r '.configs[]."@type"'
curl -s localhost:9901/config_dump | jq -c '.configs[] | select(."@type"|test("ListenersConfigDump")) | .static_listeners[0].listener.filter_chains[0].filters[0].typed_config.route_config.virtual_hosts[0] | {domains, routes: [.routes[] | {match, cluster: .route.cluster}]}'
stat '^http.web.downstream_rq_[0-9]xx'
```

예상 출력:

<!-- lab: expect -->
```text
app_v1::127.0.0.1:18081::cx_active::4
app_v1::127.0.0.1:18081::rq_total::21
app_v1::127.0.0.1:18081::health_flags::healthy
type.googleapis.com/envoy.admin.v3.BootstrapConfigDump
type.googleapis.com/envoy.admin.v3.ClustersConfigDump
type.googleapis.com/envoy.admin.v3.ListenersConfigDump
type.googleapis.com/envoy.admin.v3.ScopedRoutesConfigDump
type.googleapis.com/envoy.admin.v3.RoutesConfigDump
type.googleapis.com/envoy.admin.v3.SecretsConfigDump
{"domains":["shop.local","shop.local:*"],"routes":[{"match":{"prefix":"/"},"cluster":"app_v1"}]}
http.web.downstream_rq_1xx: 0
http.web.downstream_rq_2xx: 21
http.web.downstream_rq_3xx: 0
http.web.downstream_rq_4xx: 0
http.web.downstream_rq_5xx: 0
```

`cx_active::4`는 Envoy가 backend와 연결을 열어 두고 재사용한다는 뜻입니다. 요청 21번에 연결은 몇 개뿐입니다. `http.web.`의 `web`은 HCM의 `stat_prefix`입니다. 정적 설정의 route는 listener 안에 들어 있어서 `ListenersConfigDump`에서 찾습니다.

### LAB 1-4. 사건 A — Host가 틀리면 (Envoy의 404)

```bash
curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: wrong.local' localhost:10000/version
curl -s -w '%{http_code}\n' -H 'Host: shop.local' localhost:10000/missing
access_log 2
```

예상 출력:

<!-- lab: expect -->
```text
404
{"version": "v1", "request_id": "276c5c52-dfe9-49d9-82ac-15e1931d50e3", "host": "shop.local", "error": "not found"}
404
wrong.local /version code=404 flags=NR details=route_not_found upstream=- rid=ec47b255-acd6-47c6-a16c-5d83f3bd23f6 ms=0
shop.local /missing code=404 flags=- details=via_upstream upstream=127.0.0.1:18081 rid=276c5c52-dfe9-49d9-82ac-15e1931d50e3 ms=0
```

둘 다 404지만 완전히 다릅니다.

| | `wrong.local` | `/missing` |
| --- | --- | --- |
| 만든 곳 | Envoy | 앱 |
| flag / details | `NR` / `route_not_found` | `-` / `via_upstream` |
| upstream | `-` (안 감) | `127.0.0.1:18081` |
| backend 로그 | 없음 | 있음 |
| 고칠 곳 | Envoy `domains` 또는 클라이언트 Host | 앱 경로 |

### LAB 1-5. 사건 B — backend가 죽으면 (Envoy의 503)

```bash
pkill -f 'backend.py --name v1'
curl -s -w '\n%{http_code}\n' -H 'Host: shop.local' localhost:10000/version
access_log 1
curl -s localhost:9901/clusters | grep -E 'app_v1::.*(health_flags|cx_connect_fail)'
backends_up
curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: shop.local' localhost:10000/version
```

예상 출력:

<!-- lab: expect -->
```text
upstream connect error or disconnect/reset before headers. reset reason: remote connection failure
503
shop.local /version code=503 flags=UF details=upstream_reset_before_response_started{remote_connection_failure|delayed_connect_error:_Connection_refused} upstream=127.0.0.1:18081 rid=d38533d8-c52a-44e5-ba63-845b05e85590 ms=0
app_v1::127.0.0.1:18081::cx_connect_fail::1
app_v1::127.0.0.1:18081::health_flags::healthy
200
```

- 본문 `upstream connect error ...`는 **Envoy가 직접 만든 응답**입니다. 앱의 503은 JSON이었습니다.
- `health_flags::healthy`인데도 실패했습니다. 상태 검사(health check)를 설정하지 않았으니 Envoy는 endpoint가 죽은 줄 모릅니다. E-03에서 outlier detection으로 이 문제를 다룹니다.
- route 설정은 그대로이므로 route 누락이 아닙니다. 차이는 `flags=UF`와 `cx_connect_fail` 증가입니다.

### 정리

```bash
envoy_down     # backend는 다음 강의에서 계속 씁니다. 끝낼 때는 backends_down
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 정적 설정은 재시작해야 바뀜 | 파일을 고쳐도 실행 중인 Envoy는 그대로 | `envoy_up`으로 재기동, 운영은 xDS(E-05) |
| route는 첫 매치만 사용 | 넓은 `prefix: /`를 위에 두면 아래 규칙이 안 먹음 | 좁은 규칙을 위로 |
| Host에 포트가 붙으면 | `shop.local:10000`은 `shop.local`과 다른 문자열 | `domains`에 `shop.local:*`도 등록 |
| health check 없이는 죽은 endpoint를 모름 | 계속 보내고 503 UF | active health check 또는 outlier detection |
| admin을 외부에 열면 | 누구나 설정 조회·종료(`/quitquitquit`) 가능 | loopback 바인드 유지 |
| `--network host` | Linux·WSL2 Docker Engine에서 동작. Docker Desktop은 설정에서 host networking을 켜야 함 | WSL2 안에 Docker Engine 설치 권장 |
| access log 지연 | 로그 파일 flush 기본 주기가 10초라 늦게 보임 | `envoy_up`이 `--file-flush-interval-msec 200`으로 실행 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `curl: (7)` :10000 | `docker ps`에 envoy-lab이 있나, `docker logs envoy-lab`의 설정 오류 |
| 404, flag `NR` | Host가 `domains`에 있나, route 순서와 match |
| 503, flag `UF` | backend 프로세스, endpoint 주소·포트, `cx_connect_fail` |
| 503, flag `UH` | cluster에 healthy endpoint가 없음 (`/clusters`의 health_flags) |
| 응답은 오는데 다른 버전 | `config_dump`의 실제 route, 다른 Envoy를 보고 있지 않은지 |
| validate는 OK인데 기동 실패 | 포트 충돌(`ss -ltnp | grep 10000`), 파일 경로 |

## 확인 문제

1. 404 응답의 access log에 `upstream=-`가 찍혔습니다. 앱 팀에 먼저 연락해야 할까요?
2. `prefix: /` route를 `prefix: /api/` route보다 위에 두면 어떻게 되나요?
3. backend가 죽었을 때 Envoy가 `healthy`라고 표시한 이유는?

<details><summary>답 보기</summary>

1. 아닙니다. 요청이 upstream에 가지 않았습니다. flag `NR`이면 Envoy route 설정이나 클라이언트 Host 문제입니다.
2. `/api/...` 요청도 첫 번째인 `/` route에 걸려서 `/api/` 규칙은 영영 쓰이지 않습니다.
3. health check나 outlier detection을 설정하지 않았기 때문입니다. Envoy는 연결 실패를 통계에 셀 뿐 endpoint를 빼지 않습니다.

</details>

---

[← 공통 기초 03 Response](../../basics/04-response-control.md) · [학습 순서](../../learning-path.md) · [다음: E-02 라우팅 →](02-routing.md)
