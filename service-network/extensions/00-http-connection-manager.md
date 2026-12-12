# X00 — HttpConnectionManager 안에 handler 연결하기

Envoy에서 요청을 받아 처리하는 함수를 어디에 연결해야 할까요? 먼저 들어온 데이터를 HTTP 요청으로 해석하는 부분과 해석한 요청을 처리하는 부분을 구분합니다.

[확장 과정](README.md) · [다음: xDS](01-xds.md)

## HttpConnectionManager가 있는 위치

HttpConnectionManager(HCM)는 Envoy의 **network filter**입니다. 수신 바이트를 HTTP headers/body/trailers 이벤트로 해석하고, 내부의 **HTTP filter chain**에 전달합니다. Lua는 이 안에 넣는 HTTP filter이고, 사용자 함수는 Lua filter가 호출합니다. HCM 자체를 Lua로 다시 만드는 과정이 아닙니다. [공식 HCM 구조](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/http/http_connection_management).

**그림 X0-1. 논리 구조: Listener 설정 트리**

```mermaid
flowchart TB
    L["Listener :10000"] -->|"포함"| FC["filter_chains[]<br/>연결에 적용할 network filter chain"]
    FC -->|"포함"| TS["transport_socket<br/>TLS 설정 시 연결 암호화·peer 인증"]
    FC -->|"포함"| NF["filters[] (network filter)"]
    NF -->|"포함"| HCM["HttpConnectionManager<br/>HTTP codec·routes·HTTP filter 관리"]
    HCM -->|"포함"| RC["route_config<br/>host/path → cluster 선택 규칙"]
    HCM -->|"포함"| HF["http_filters[]"]
    HF -->|"1번째"| LUA["lua<br/>envoy_on_request / envoy_on_response"]
    HF -->|"마지막"| RT["router<br/>선택한 route로 upstream 전달"]
    RT -->|"cluster echo"| EP["Endpoint 127.0.0.1:18080"]
    EP -->|"HTTP"| APP["application"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class HCM,LUA,RT,APP proc
```

여기서 두 filters 목록을 혼동하면 안 됩니다. network filters 아래 HCM을 배치하고 **HCM의 http_filters** 아래 Lua와 router를 배치합니다. route_config는 라우팅 규칙이고 router는 그 규칙을 사용해 전달하는 필터입니다. 같은 역할의 두 표현이 아닙니다. [Router](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/router_filter).

## 요청·응답 실행 순서

**그림 X0-2. 동작 흐름: 요청과 응답이 필터를 지나는 순서**

```mermaid
sequenceDiagram
    autonumber
    participant C as client
    participant H as HCM
    participant LU as Lua 필터
    participant R as router
    participant B as backend
    C->>H: 요청
    H->>LU: envoy_on_request
    LU->>R: 다음 HTTP 필터
    R->>B: upstream 전달
    B-->>R: 응답
    R-->>LU: envoy_on_response
    LU-->>H: 응답 헤더·본문
    H-->>C: 응답
```

HTTP filter를 A, B, router 순서로 넣으면 일반적인 요청 decoder 순서는 A→B→router, 응답 encoder 순서는 반대입니다. 중간 필터가 local reply를 만들거나 처리를 중단하면 backend까지 도달하지 않을 수 있습니다. 특히 같은 필터가 만든 local reply가 그 필터 자신의 response hook을 반드시 다시 통과한다고 가정하지 않습니다. [필터 종류·순서](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/http/http_filters).

요청 callback에서 header를 바꾸면 backend가 그 값을 봅니다. 응답 callback에서 header를 바꾸면 client가 그 값을 봅니다. 응답 body에 request header가 echo된 것은 별도의 관측 결과입니다.

## 1. 독립 Envoy에서 구조를 먼저 확인한다

[envoy.yaml](examples/standalone/envoy.yaml), [handler.lua](examples/standalone/handler.lua), [echo.py](examples/standalone/echo.py)를 한 디렉터리에서 사용합니다. Linux/WSL에 준비한 Envoy 바이너리와 Python 3로 실행하는 **로컬 프로세스 예제**입니다. Envoy·앱이 같은 네트워크 공간을 쓰는 전제이므로 YAML을 그대로 서로 다른 컨테이너에 넣으면 loopback 주소가 맞지 않습니다.

예제의 핵심 부분은 다음입니다. 전체 설정은 위 파일에 있습니다.

~~~yaml
# HCM typed_config 아래의 일부
http_filters:
- name: envoy.filters.http.lua
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.filters.http.lua.v3.Lua
    clear_route_cache: false
    default_source_code:
      filename: ./handler.lua
- name: envoy.filters.http.router
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.filters.http.router.v3.Router
~~~

세 터미널 모두 repository root에서 시작합니다. 이미 해당 포트를 사용하는 프로세스가 있으면 먼저 실습 포트 계획을 바꿉니다.

~~~bash
# 터미널 A: fixture. 인증 토큰이나 전체 header를 반사하지 않는다.
cd service-network/extensions/examples/standalone
python3 echo.py
~~~

~~~bash
# 터미널 B: 작업 디렉터리가 handler.lua 경로의 기준이다.
cd service-network/extensions/examples/standalone
envoy --version
envoy --mode validate -c envoy.yaml
# validation이 성공한 경우에만 다음 명령 실행
envoy -c envoy.yaml
~~~

~~~bash
# 터미널 C: 정상값 → 프록시 변환 → local reply
curl -sS -i http://127.0.0.1:18080/inspect
curl -sS -i -H 'x-netlab-request: client-value' http://127.0.0.1:10000/inspect
curl -sS -i http://127.0.0.1:18080/blocked
curl -sS -i 'http://127.0.0.1:10000/blocked?demo=1'
curl -sS -i http://127.0.0.1:10000/missing
~~~

| 호출 | 예상 status | 확인할 값 |
| --- | --- | --- |
| backend /inspect 직접 호출 | 200 | JSON의 x-netlab-request가 null |
| Envoy /inspect | 200 | JSON의 request 표식 lua-v1, response header lua-v1 |
| backend /blocked 직접 호출 | 200 | 앱 자체는 허용하는 경로 |
| Envoy /blocked?demo=1 | 403 | Lua local reply body, 해당 호출의 앱 access log가 없음 |
| Envoy /missing | 404 | 앱 404가 전달되고 response 표식이 추가됨 |

Lua의 /blocked 분기는 경로의 query 부분을 제거한 뒤 정확히 비교합니다. 입문용 분기이므로 인가 정책으로 사용하지 않습니다. local reply의 header는 respond()에 직접 넣었고, 정상 backend 응답의 header는 envoy_on_response()가 넣습니다. 코드와 실제 결과를 비교하되 local reply의 response hook 재진입에 의존하지 않습니다.

## 2. 활성 HCM과 실패 위치를 관찰한다

~~~bash
curl -sS http://127.0.0.1:9901/config_dump
curl -sS http://127.0.0.1:9901/clusters
curl -sS 'http://127.0.0.1:9901/stats?filter=lua'
~~~

admin은 loopback에만 바인딩했습니다. config_dump에서 HCM type URL, Lua→router 순서, route의 echo와 cluster 이름 연결을 찾습니다. backend를 터미널 A에서 멈추고 /inspect를 호출하면 upstream 실패가 나지만, /blocked는 backend를 호출하지 않는 분기인지 따로 확인할 수 있습니다. 코드 변경 후 이 static 예제는 Envoy를 재시작해 다시 읽습니다. 파일 저장만으로 xDS 업데이트가 발생하지 않습니다.

원복은 해당 실습의 A/B 프로세스를 Ctrl+C로 종료하는 것입니다. 전체 Docker/클러스터 리소스를 지우는 절차는 없습니다. 실제 실행 여부와 결과는 [검증 기록](../reference/validation.md)을 따릅니다.

## 3. 같은 구조를 Istio로 옮긴다

독립 Envoy에서는 HCM 전체를 직접 작성했습니다. Istio에서는 istiod가 listener·HCM·route·cluster를 생성하므로, [다음 Lua 실습](02-lua-handlers.md)의 EnvoyFilter로 **기존 HCM 안의 router 바로 앞에 Lua를 삽입**합니다.

| EnvoyFilter 요소 | 연결되는 위치·의미 |
| --- | --- |
| applyTo: HTTP_FILTER | HCM 내부 http_filters의 항목을 조정 |
| context: SIDECAR_INBOUND | 서버 sidecar의 inbound 경로 |
| listener.portNumber: 8080 | 이 실습의 앱 수신 포트 |
| filter.name: envoy.filters.network.http_connection_manager | 해당 network filter를 찾음 |
| subFilter.name: envoy.filters.http.router | 삽입 위치의 기준 HTTP filter |
| operation: INSERT_BEFORE | 기준 router 앞에 새 Lua HTTP filter 추가 |
| value.typed_config | Envoy Lua filter가 이해하는 protobuf 설정 |

사용자가 흔히 말하는 “custom handler 등록”은 이 경우 **필터 삽입 + Lua callback 구현**입니다. 그 결과를 프록시에 배포하는 과정이 [xDS](01-xds.md)이며, xDS 서버의 callback은 HTTP request callback과 다릅니다.

## mTLS 신원과 HTTP header의 연결

TLS/mTLS를 설정한 연결에서는 인증된 peer 정보와 HTTP 내용이 서로 다른 층에서 생깁니다. x-user, x-role 같은 임의 header를 Lua가 읽었다고 인증된 신원이 되지 않습니다. Istio에서는 인증된 workload principal과 AuthorizationPolicy를 함께 다루고, 필요할 때 신뢰 경계를 명확히 한 외부 인증 handler로 넘깁니다.

이 독립 예제는 HTTP loopback 통신으로, mTLS를 구성하지 않았습니다. 보안 실습은 [신원·mTLS](../basics/02-identity-mtls.md)와 [외부 handler](04-external-handlers.md)에서 별도로 연결합니다.
