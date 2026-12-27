# C-02. Cilium Gateway 라우팅·TLS 딥다이브 — 경로·header·가중치, HTTPS, namespace 경계

[← C-01 첫 route](01-gateway-api-first-route.md) · [Cilium 시작](../README.md) · [다음: C-03 정책·Hubble →](03-policy-hubble-troubleshooting.md)

[공식 문서: HTTP 예제](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/http/) · [HTTPS 예제](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/https/) · [Traffic splitting](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/splitting/) · [HTTPRoute 명세](https://gateway-api.sigs.k8s.io/api-types/httproute/) · [ReferenceGrant](https://gateway-api.sigs.k8s.io/api-types/referencegrant/)

같은 HTTPS 주소로 들어온 요청도 경로나 헤더에 따라 서로 다른 서비스로 보낼 수 있습니다. Gateway에 인증서를 연결하고 HTTPRoute에 요청 조건과 목적지를 지정합니다. 다른 네임스페이스의 자원을 참조하려면 그쪽의 허용 여부도 확인해야 합니다.

이 강의를 마치면:

- 경로·header·가중치로 v1/v2를 나누고 실제 건수를 셉니다.
- header 추가, 경로 rewrite, HTTP→HTTPS redirect 필터를 씁니다.
- 직접 만든 CA로 HTTPS listener를 열고, CA 없음·이름 불일치 실패를 curl 종료 코드로 구별합니다.
- ReferenceGrant 없이 다른 namespace를 참조했을 때의 `RefNotPermitted`를 보고 고칩니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| match | 안내 조건 | 경로, 헤더, 요청 매개변수, HTTP 메서드 중 어떤 조건에 맞는 요청을 고를지 정하는 항목 |
| 규칙 우선순위 | 더 구체적인 안내가 먼저 | Exact > 긴 PathPrefix > 짧은 PathPrefix, 그다음 header 개수가 많은 쪽 |
| filter | 우편물 가공 | 선택한 요청의 헤더나 경로를 바꾸거나 다른 주소로 안내하는 처리 규칙 |
| weight | 차선 비율 | backendRefs마다 비율. 0이면 받지 않음 |
| TLS 종료(Terminate) | 정문에서 봉투 개봉 | Gateway가 인증서로 HTTPS를 풀고 backend에는 HTTP로 |
| TLS 통과(Passthrough) | 봉투째 전달 | TLSRoute로 SNI만 보고 backend까지 암호화 유지 |
| SNI | 봉투 겉면의 받는 사람 | TLS 시작 때 클라이언트가 보내는 서버 이름. listener `hostname`과 맞춤 |
| ReferenceGrant | 다른 부서의 사용 허가서 | "netlab의 HTTPRoute/Gateway가 우리 namespace의 Service/Secret을 써도 됨" |

## 2. 구조

**그림 2-1. 논리 구조: listener·HTTPRoute 규칙·ReferenceGrant**

```mermaid
flowchart LR
    U["curl"] -->|HTTP :8080| L1["listener http"]
    U -->|HTTPS :8443<br/>SNI web.netlab.local| L2["listener https<br/>Secret web-tls"]
    subgraph GW["Gateway web-gw · netlab"]
        L1
        L2
    end
    L1 --> R["HTTPRoute web"]
    L2 --> R
    R -->|"/v2 또는 x-version: v2"| V2["Service echo-v2"]
    R -->|"/ 90%"| V1["Service echo-v1"]
    R -->|"/ 10%"| V2
    R -->|"/shared"| S["Service shared-echo<br/>namespace shared"]
    RG["ReferenceGrant<br/>namespace shared"] -. 허락 .-> R
```

**그림 2-2. 물리 구조: TLS가 끝나는 곳과 namespace별 파드**

```mermaid
flowchart TB
    CURL["호스트 curl<br/>:8080 · :8443"]
    subgraph KIND["kind 클러스터 cilium-lab (Docker 컨테이너 2대)"]
        subgraph CPN["control-plane 노드 (hostPort 8080·8443)"]
            CE["cilium-envoy<br/>TLS 종료"]
            SEC[("Secret web-tls<br/>netlab namespace")]
        end
        subgraph WK["worker 노드"]
            P1["echo-v1 · echo-v2 파드<br/>netlab"]
            P2["shared-echo 파드<br/>shared"]
        end
    end
    CURL -->|"HTTP · HTTPS"| CE
    CE -->|"인증서 읽기 (agent 경유)"| SEC
    CE -->|"평문 HTTP"| P1
    CE -->|"평문 HTTP"| P2
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class CE,P1,P2 proc
    class SEC store
    class CURL ext
```

| 리소스 | 이 강의에서 하는 일 |
| --- | --- |
| Gateway listener `http` (8080) | 평문 요청, 나중에 HTTPS로 redirect |
| Gateway listener `https` (8443) | `web.netlab.local` 인증서로 TLS 종료 |
| HTTPRoute 규칙 | header·경로·가중치 분기, header 추가, rewrite |
| Secret `web-tls` | `kubernetes.io/tls` 타입 인증서·키 |
| ReferenceGrant | `shared` namespace의 Service를 `netlab` route가 참조하도록 허락 |

## 3. 동작 흐름: HTTPS 요청 한 건

**그림 2-3. 동작 흐름: HTTPS 요청 한 건**

```mermaid
sequenceDiagram
    autonumber
    participant C as curl
    participant E as cilium-envoy (listener :8443)
    participant B as echo-v2 Pod
    C->>E: TLS ClientHello (SNI=web.netlab.local)
    E->>E: SNI로 filter chain 선택 → Secret web-tls 인증서
    E-->>C: 서버 인증서 (SAN=web.netlab.local, netlab-ca 서명)
    Note over C: --cacert ca.crt로 서명·이름 검증
    C->>E: GET /v2 (암호화됨)
    E->>E: route 매칭: /v2 규칙 → echo-v2, header 추가
    E->>B: 평문 HTTP (클러스터 내부)
    B-->>C: echo-v2
```

- 1~4단계 실패는 **HTTP 응답이 없습니다**(curl 종료 코드 35·60). 5단계 이후 실패는 404·503 같은 HTTP 상태가 있습니다.

## 4. 기능 한눈에

| 하고 싶은 일 | HTTPRoute 설정 |
| --- | --- |
| 경로 분기 | `matches: [{path: {type: PathPrefix, value: /v2}}]` |
| header 분기 | `matches: [{headers: [{name: x-version, value: v2}]}]` |
| 가중치 | `backendRefs: [{name: echo-v1, weight: 90}, {name: echo-v2, weight: 10}]` |
| 요청 header 추가 | `filters: [{type: RequestHeaderModifier, requestHeaderModifier: {set: [...]}}]` |
| 경로 앞부분 바꾸기 | `filters: [{type: URLRewrite, urlRewrite: {path: {type: ReplacePrefixMatch, ...}}}]` |
| HTTP→HTTPS | `filters: [{type: RequestRedirect, requestRedirect: {scheme: https, port: 8443}}]` |
| 호스트 이름 제한 | HTTPRoute `hostnames: [web.netlab.local]` |
| 다른 namespace 참조 | 상대 namespace에 `ReferenceGrant` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　경로 조건과 서비스 연결 → 요청이 도달한 백엔드

1. **Skydive에 요청** “이 실습에서 ‘경로 조건과 서비스 연결’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 클러스터의 현재 컨텍스트를 확인하세요. 변경 전 상태를 기록하고 아래 절차를 한 묶음씩 진행하세요.
3. **결과 확인** 실제 응답 본문을 기준으로 v1·v2 건수의 합과 요청 헤더, 변경된 경로를 확인하세요. Skydive에 “내 결과와 아래 재검증 기록을 비교하고, 차이가 있으면 처음 달라진 단계에서 멈춰 줘.”라고 요청하세요.

**마무리 질문** /headers 규칙을 / 규칙보다 아래에 써도 /headers 요청이 httpbin으로 가는 이유는?

실행기 계획 · 실행 후 직접 확인 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[C-01](01-gateway-api-first-route.md)의 LAB 1-1~1-4를 마치고 정리 단계는 건너뜁니다. `cilium-lab`에 Gateway `web-gw`와 Service `echo-v1`을 남겨 둔 채 아래 명령을 같은 실습 환경에서 실행하세요.

```bash
export PATH=$HOME/netlab/bin:$PATH
cd ~/netlab
```

### LAB 2-1. v2 backend와 header 확인용 httpbin

```bash
cat <<'EOF' | kubectl apply -f -
apiVersion: apps/v1
kind: Deployment
metadata: {name: echo-v2, namespace: netlab}
spec:
  replicas: 1
  selector: {matchLabels: {app: echo, version: v2}}
  template:
    metadata: {labels: {app: echo, version: v2}}
    spec:
      containers:
      - name: echo
        image: hashicorp/http-echo:1.0.0
        args: ["-listen=:8080", "-text=echo-v2"]
---
apiVersion: v1
kind: Service
metadata: {name: echo-v2, namespace: netlab}
spec:
  selector: {app: echo, version: v2}
  ports: [{name: http, port: 8080}]
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: httpbin, namespace: netlab}
spec:
  selector: {matchLabels: {app: httpbin}}
  template:
    metadata: {labels: {app: httpbin}}
    spec:
      containers:
      - name: httpbin
        image: mccutchen/go-httpbin:2.26.0
---
apiVersion: v1
kind: Service
metadata: {name: httpbin, namespace: netlab}
spec:
  selector: {app: httpbin}
  ports: [{name: http, port: 8080}]
EOF
kubectl -n netlab rollout status deploy/echo-v2
kubectl -n netlab rollout status deploy/httpbin
```

<a id="lab-recheck"></a>

### LAB 2-2. 경로·header·가중치를 한 route에

> **재검증 통과 · 2026-12-27**　경로와 헤더로 지정한 요청은 모두 v2에 도착했습니다. 가중치 요청은 v1 179건, v2 21건으로 합계 200건이었습니다. 헤더 `cilium`과 변경된 경로 `/anything/users`도 확인했습니다. [Ubuntu 실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043659479/job/160918039176)

```bash
cat <<'EOF' | kubectl apply -f -
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: web
  namespace: netlab
spec:
  parentRefs:
  - name: web-gw
    sectionName: http
  rules:
  - matches:
    - path: {type: PathPrefix, value: /v2}
    - headers:
      - {name: x-version, value: v2}
    backendRefs:
    - {name: echo-v2, port: 8080}
  - matches:
    - path: {type: PathPrefix, value: /headers}
    filters:
    - type: RequestHeaderModifier
      requestHeaderModifier:
        set:
        - {name: x-gateway, value: cilium}
    backendRefs:
    - {name: httpbin, port: 8080}
  - matches:
    - path: {type: PathPrefix, value: /api}
    filters:
    - type: URLRewrite
      urlRewrite:
        path: {type: ReplacePrefixMatch, replacePrefixMatch: /anything}
    backendRefs:
    - {name: httpbin, port: 8080}
  - matches:
    - path: {type: PathPrefix, value: /}
    backendRefs:
    - {name: echo-v1, port: 8080, weight: 90}
    - {name: echo-v2, port: 8080, weight: 10}
EOF
# Programmed 이후에도 Envoy가 새 규칙을 적용할 때까지 걸립니다.
(
  set -e -o pipefail
  get() { curl -fsS --noproxy '*' --max-time 4 "$@"; }
  for i in {1..30}; do
    if [ "$(get localhost:8080/v2)" = echo-v2 ] &&
       [ "$(get localhost:8080/headers | jq -r '.headers["X-Gateway"][0]')" = cilium ]; then break; fi
    sleep 1
  done
  echo "--- /v2"; get localhost:8080/v2 | grep -x echo-v2
  echo "--- header"; get -H 'x-version: v2' localhost:8080/ | grep -x echo-v2
  echo "--- 가중치 200건"
  for i in {1..200}; do get localhost:8080/ || exit 1; done |
    sort | uniq -c | awk '{print; count[$2]+=$1}
      END {exit !(count["echo-v1"] > 0 && count["echo-v2"] > 0 &&
                  count["echo-v1"] + count["echo-v2"] == 200)}'
  echo "--- header 추가"; get localhost:8080/headers | jq -er '.headers["X-Gateway"][0] | select(. == "cilium")'
  echo "--- rewrite"; get localhost:8080/api/users | jq -er '.url | select(endswith("/anything/users"))'
)
```

출력 예시:
```text
--- /v2
echo-v2
--- header
echo-v2
--- 가중치 200건
    181 echo-v1
     19 echo-v2
--- header 추가
cilium
--- rewrite
http://localhost:8080/anything/users
```

- 한 규칙 안의 `matches` 여러 개는 **OR**입니다(`/v2` 또는 header). 한 match 안의 path와 headers는 AND입니다.
- `/headers`가 `/` 규칙보다 먼저 선택된 이유는 **더 긴 PathPrefix가 우선**이기 때문입니다. YAML 순서가 아닙니다.
- 가중치는 요청마다 확률로 고릅니다. 두 버전이 모두 관측되며 합이 200이어야 합니다. 180:20은 평균적인 예상치입니다. 두 버전의 비율도 직접 비교하세요. 연결이 만료되면 `kubectl -n kube-system logs ds/cilium -c cilium-agent`에서 `--transparent` 오류를 확인하세요. `xt_socket`·`TPROXY` 지원이 빠진 WSL 커널에서는 일반 Linux 실습 VM으로 옮깁니다.

### LAB 2-3. TLS 실패 종류부터 손으로 확인 (클러스터 없이)

Gateway에 붙이기 전에 인증서를 만들고 로컬 python HTTPS 서버로 curl 결과를 먼저 봅니다.

```bash
mkdir -p ~/netlab/tls && cd ~/netlab/tls
openssl req -x509 -newkey rsa:2048 -nodes -days 30 -subj "/CN=netlab-ca" \
  -keyout ca.key -out ca.crt 2>/dev/null
openssl req -newkey rsa:2048 -nodes -subj "/CN=web.netlab.local" \
  -keyout web.key -out web.csr 2>/dev/null
printf 'subjectAltName=DNS:web.netlab.local\n' > san.ext
openssl x509 -req -in web.csr -CA ca.crt -CAkey ca.key -CAcreateserial \
  -days 30 -extfile san.ext -out web.crt 2>/dev/null
openssl x509 -in web.crt -noout -subject -issuer -ext subjectAltName

cat > srv.py <<'EOF'
import http.server, ssl, sys
s = http.server.HTTPServer(("127.0.0.1", 9443), http.server.SimpleHTTPRequestHandler)
c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain(sys.argv[1], sys.argv[2])
s.socket = c.wrap_socket(s.socket, server_side=True); s.serve_forever()
EOF
python3 srv.py web.crt web.key >/dev/null 2>&1 &
sleep 1
curl -s -o /dev/null -w 'ok %{http_code}\n' --cacert ca.crt \
  --resolve web.netlab.local:9443:127.0.0.1 https://web.netlab.local:9443/
curl -sS -o /dev/null --resolve web.netlab.local:9443:127.0.0.1 https://web.netlab.local:9443/ 2>&1 | head -1; 
curl -sS -o /dev/null --cacert ca.crt --resolve other.netlab.local:9443:127.0.0.1 https://other.netlab.local:9443/ 2>&1 | head -1
kill %1
```

출력 예시 (OpenSSL 3 + curl 8):
```text
subject=CN = web.netlab.local
issuer=CN = netlab-ca
X509v3 Subject Alternative Name: 
    DNS:web.netlab.local
ok 200
curl: (60) SSL certificate problem: unable to get local issuer certificate
curl: (60) SSL: no alternative certificate subject name matches target host name 'other.netlab.local'
```

| 결과 | 원인 | 고치는 법 |
| --- | --- | --- |
| 200 | CA 신뢰 + 이름 일치 | |
| exit 60 `unable to get local issuer` | curl이 서명한 CA를 모름 | `--cacert ca.crt` (검증을 끄는 `-k`는 쓰지 않음) |
| exit 60 `no alternative ... name matches` | 인증서 SAN에 그 이름이 없음 | 요청 이름 또는 인증서 SAN 수정 |

### LAB 2-4. Gateway에 HTTPS listener 붙이기

```bash
cd ~/netlab/tls
kubectl -n netlab create secret tls web-tls --cert=web.crt --key=web.key

cat <<'EOF' | kubectl apply -f -
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: web-gw
  namespace: netlab
spec:
  gatewayClassName: cilium
  listeners:
  - name: http
    port: 8080
    protocol: HTTP
    allowedRoutes: {namespaces: {from: Same}}
  - name: https
    port: 8443
    protocol: HTTPS
    hostname: web.netlab.local
    tls:
      mode: Terminate
      certificateRefs:
      - {kind: Secret, name: web-tls}
    allowedRoutes: {namespaces: {from: Same}}
EOF
kubectl -n netlab patch httproute web --type=json \
  -p='[{"op":"add","path":"/spec/parentRefs/-","value":{"name":"web-gw","sectionName":"https"}}]'
sleep 5
kubectl -n netlab get gateway web-gw -o json | jq -c '.status.listeners[] | {name, attachedRoutes, ok: ([.conditions[] | select(.status=="True") | .type])}'

curl -s --cacert ca.crt --resolve web.netlab.local:8443:127.0.0.1 https://web.netlab.local:8443/v2
curl -sS -o /dev/null --resolve web.netlab.local:8443:127.0.0.1 https://web.netlab.local:8443/v2 2>&1 | head -1
curl -sS -o /dev/null --cacert ca.crt --resolve other.netlab.local:8443:127.0.0.1 https://other.netlab.local:8443/ 2>&1 | head -1
```

출력 예시:
```text
{"name":"http","attachedRoutes":1,"ok":["Accepted","Programmed","ResolvedRefs"]}
{"name":"https","attachedRoutes":1,"ok":["Accepted","Programmed","ResolvedRefs"]}
echo-v2
curl: (60) SSL certificate problem: unable to get local issuer certificate
curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to other.netlab.local:8443
```

로컬 python 서버와 달리 **잘못된 이름은 35**입니다. listener에 `hostname: web.netlab.local`이 있어 Envoy가 SNI가 다른 연결에 줄 인증서(filter chain) 자체가 없어서 handshake를 끊기 때문입니다.

### LAB 2-5. HTTP를 HTTPS로 보내기

```bash
cat <<'EOF' | kubectl apply -f -
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: http-redirect
  namespace: netlab
spec:
  parentRefs:
  - {name: web-gw, sectionName: http}
  hostnames: [web.netlab.local]
  rules:
  - filters:
    - type: RequestRedirect
      requestRedirect: {scheme: https, port: 8443, statusCode: 301}
EOF
sleep 3
curl -sI -H 'Host: web.netlab.local' localhost:8080/v2 | grep -iE '^HTTP|^location'
curl -s localhost:8080/v2
```

출력 예시:
```text
HTTP/1.1 301 Moved Permanently
location: https://web.netlab.local:8443/v2
echo-v2
```

`hostnames`가 붙은 route가 Host `web.netlab.local` 요청을 가져가고, Host가 `localhost`인 요청은 기존 `web` route가 처리합니다. **hostnames가 더 구체적인 route가 이깁니다.**

### LAB 2-6. 사건: 다른 namespace의 Service 참조

```bash
kubectl create ns shared
kubectl -n shared create deployment shared-echo --image=hashicorp/http-echo:1.0.0 -- /http-echo -listen=:8080 -text=shared
kubectl -n shared expose deployment shared-echo --port=8080
kubectl -n shared rollout status deploy/shared-echo

kubectl -n netlab patch httproute web --type=json -p='[{"op":"add","path":"/spec/rules/0","value":
  {"matches":[{"path":{"type":"PathPrefix","value":"/shared"}}],
   "backendRefs":[{"name":"shared-echo","namespace":"shared","port":8080}]}}]'
sleep 3
kubectl -n netlab get httproute web -o json | jq -c '.status.parents[0].conditions[] | select(.type=="ResolvedRefs") | {status,reason}'
curl -s -w ' %{http_code}\n' localhost:8080/shared
```

출력 예시:
```text
{"status":"False","reason":"RefNotPermitted"}
 500
```

`shared` namespace가 허락하지 않았으므로 이 backend는 무효가 되고 Envoy가 오류(500)를 냅니다. 상대 namespace에 허가서를 둡니다.

```bash
cat <<'EOF' | kubectl apply -f -
apiVersion: gateway.networking.k8s.io/v1beta1
kind: ReferenceGrant
metadata:
  name: allow-netlab-routes
  namespace: shared
spec:
  from:
  - {group: gateway.networking.k8s.io, kind: HTTPRoute, namespace: netlab}
  to:
  - {group: "", kind: Service, name: shared-echo}
EOF
sleep 3
kubectl -n netlab get httproute web -o json | jq -c '.status.parents[0].conditions[] | select(.type=="ResolvedRefs") | {status,reason}'
curl -s localhost:8080/shared
```

```text
{"status":"True","reason":"ResolvedRefs"}
shared
```

ReferenceGrant는 **참조받는 쪽(shared)**에 둡니다. 참조하는 쪽(netlab)이 스스로 권한을 만들 수 없게 하려는 설계입니다. Secret을 다른 namespace에 두고 Gateway가 참조할 때도 같은 방식(`kind: Gateway`, `to: Secret`)입니다.

### 정리 (다음 강의로 이어서 할 경우 건너뜀)

```bash
kubectl delete ns shared
kubectl -n netlab delete httproute http-redirect
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 우선순위는 YAML 순서가 아님 | 넓은 `/` 규칙을 위에 써도 긴 prefix가 이김, 반대 기대 시 혼란 | 우선순위 규칙(Exact > 긴 Prefix > header 수)으로 설계 |
| 가중치는 요청 단위 확률 | 같은 사용자가 v1·v2 왕복 | 고정이 필요하면 header/cookie match로 분리 |
| 인증서 Secret은 같은 namespace 기본 | 다른 namespace Secret은 ReferenceGrant 필요 | 인증서 전용 namespace + ReferenceGrant |
| listener hostname과 SNI | 다른 이름은 handshake 단계에서 끊김(exit 35) | 필요한 이름마다 listener 또는 와일드카드 인증서 |
| 인증서 갱신 | Secret을 바꾸면 반영되지만 만료 감시는 직접 | cert-manager로 자동 발급·갱신 |
| backend까지 TLS | 기본은 Gateway→파드 평문 | BackendTLSPolicy(지원 범위 확인) 또는 mesh mTLS |
| RegularExpression 경로 | 구현체마다 문법·지원 차이 | 가능하면 Exact/PathPrefix |
| 필터 지원 범위 | Extended 기능은 구현체별 지원 다름 | Cilium 문서의 conformance·지원 기능 표 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 기대와 다른 backend로 감 | 규칙 우선순위, `hostnames`가 있는 다른 route, `kubectl get httproute -A` |
| 가중치가 전혀 안 맞음 | weight 0 오타, 표본 수(200건 이상), 다른 규칙에 먼저 매칭 |
| curl exit 60 | CA 지정(`--cacert`), 인증서 SAN |
| curl exit 35 | SNI가 listener hostname과 다름, Secret 없음/형식 오류 |
| listener ResolvedRefs False `InvalidCertificateRef` | Secret 이름·타입(`kubernetes.io/tls`)·키 이름(tls.crt/tls.key) |
| Route ResolvedRefs False `RefNotPermitted` | 참조받는 namespace의 ReferenceGrant |
| redirect가 무한 반복 | https listener에도 redirect route가 붙었는지 (`sectionName` 확인) |
| 500 + 특정 경로 | 무효 backend(RefNotPermitted, BackendNotFound) |

## 확인 문제

1. `/headers` 규칙을 `/` 규칙보다 아래에 써도 `/headers` 요청이 httpbin으로 가는 이유는?
2. curl 종료 코드 60과 35는 각각 어떤 단계의 실패인가요?
3. netlab의 HTTPRoute가 shared의 Service를 쓰려면 ReferenceGrant를 어느 namespace에 만들어야 하나요?
4. 한 규칙의 `matches`에 path 조건과 header 조건을 별도 항목으로 쓰면 AND인가요 OR인가요?

<details><summary>답 보기</summary>

1. Gateway API는 YAML 순서가 아니라 구체성으로 우선순위를 정합니다. `/headers`가 `/`보다 긴 PathPrefix입니다.
2. 60은 서버 인증서를 받았지만 검증(CA·이름)에 실패한 경우입니다. 35는 TLS handshake 자체가 끊긴 경우로, 이번 LAB에서는 SNI에 맞는 listener가 없어서였습니다.
3. 참조받는 쪽인 shared입니다.
4. OR입니다. `matches` 배열의 항목끼리는 OR, 한 항목 안의 path·headers·method는 AND입니다.

</details>

---

[← C-01 첫 route](01-gateway-api-first-route.md) · [Cilium 시작](../README.md) · [다음: C-03 정책·Hubble →](03-policy-hubble-troubleshooting.md)
