# I-03. Istio 보안 딥다이브 — mTLS로 "누가" 부르는지 알고, 인가로 "허용할지" 정한다

[← I-02 트래픽 정책](02-traffic-policy.md) · [Istio 시작](../README.md) · [다음: I-04 Ambient →](04-ambient-ztunnel-waypoint.md)

[공식 문서: Security 개념](https://istio.io/latest/docs/concepts/security/) · [PeerAuthentication](https://istio.io/latest/docs/reference/config/security/peer_authentication/) · [AuthorizationPolicy](https://istio.io/latest/docs/reference/config/security/authorization-policy/) · [Mutual TLS Migration](https://istio.io/latest/docs/tasks/security/authentication/mtls-migration/)

서비스가 상대방의 인증서를 확인해도 특정 경로로 보낸 요청이 거부될 수 있습니다. Istio에서는 mTLS로 호출한 서비스의 신원을 확인하고 인가 정책으로 그 서비스에 허용할 요청을 정합니다.

이 강의를 마치면:

- 워크로드 인증서를 꺼내 SPIFFE ID와 유효 기간을 직접 읽습니다.
- PERMISSIVE와 STRICT의 차이를 mesh 밖 파드의 요청 성공/실패로 확인합니다.
- ALLOW·DENY 정책으로 "curl ServiceAccount의 GET만 허용"을 만들고 허용/거부 행렬을 채웁니다.
- 403 `RBAC: access denied`와 연결 reset을 구별합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| mTLS | 서로 신분증 보여주기 | 서로 통신하는 양쪽이 각각 인증서를 제시하고 상대의 신원을 확인하는 방식 |
| SPIFFE ID | 신분증의 이름 칸 | 인증서에 담긴 서비스의 식별자. `spiffe://cluster.local/ns/<ns>/sa/<serviceaccount>`에서 네임스페이스와 계정을 읽을 수 있습니다. |
| istiod CA | 신분증 발급처 | 워크로드 인증서를 발급·자동 갱신(기본 24시간 유효) |
| PeerAuthentication | 출입문 규칙 | `PERMISSIVE`: 평문·mTLS 둘 다 받음 / `STRICT`: mTLS만 / `DISABLE`: 평문만 |
| AuthorizationPolicy | 출입 명단 | source(신원·namespace·IP)·operation(메서드·경로·포트)·when(조건)으로 ALLOW/DENY/CUSTOM/AUDIT |
| principal | 명단에 쓰는 이름 | SPIFFE ID에서 `spiffe://`를 뺀 값, 예: `cluster.local/ns/netlab/sa/curl` |
| RequestAuthentication | 사용자 신분증(JWT) 검사 | 최종 사용자 토큰 검증. 워크로드 신원(mTLS)과 다른 층 |

**인증(누구냐)과 인가(해도 되냐)는 따로**입니다. STRICT만 걸면 "mesh 안 아무나"가 다 들어올 수 있고, AuthorizationPolicy만 걸면 평문 요청은 신원이 없어서 principal 규칙에 걸리지 않습니다. 둘을 같이 씁니다.

## 2. 구조

**그림 3-1. 물리 구조: 인증서를 받는 파드와 검사하는 sidecar**

```mermaid
flowchart LR
    subgraph CP["istio-system"]
        CA["istiod CA<br/>루트 인증서"]
    end
    subgraph NS["netlab"]
        C["curl 파드<br/>SA: curl"] -->|mTLS<br/>SAN=sa/curl| HP
        O["other 파드<br/>SA: other"] -->|mTLS<br/>SAN=sa/other| HP
        N["nomesh 파드<br/>sidecar 없음"] -->|평문| HP
        subgraph HB["httpbin 파드"]
            HP["istio-proxy<br/>① PeerAuthentication<br/>② AuthorizationPolicy"] --> APP["httpbin 앱"]
        end
    end
    CA -. 인증서 발급·갱신 .-> C
    CA -. 인증서 발급·갱신 .-> O
    CA -. 인증서 발급·갱신 .-> HP
```

**그림 3-2. 논리 구조: 신원·인증서·정책의 관계**

```mermaid
flowchart LR
    SA["ServiceAccount curl"] -->|"SPIFFE ID"| SID["spiffe://cluster.local/<br/>ns/netlab/sa/curl"]
    SID -->|"인증서 SAN"| CERT["워크로드 인증서<br/>istiod CA 서명"]
    PA["PeerAuthentication<br/>STRICT · PERMISSIVE"] -->|"평문 허용 여부"| CHK["httpbin istio-proxy 검사"]
    AP["AuthorizationPolicy<br/>from principals · to methods"] -->|"DENY 먼저, 다음 ALLOW"| CHK
    CERT -->|"mTLS로 제시"| CHK
```

| 검사 | 어디서 | 실패하면 |
| --- | --- | --- |
| PeerAuthentication STRICT | **받는 쪽** sidecar의 inbound listener(TLS 단계) | 연결 reset (HTTP 응답 없음, curl 종료 코드 56) |
| AuthorizationPolicy | **받는 쪽** sidecar의 RBAC HTTP filter | `403 RBAC: access denied` |
| 인증서 신뢰 | 양쪽 sidecar | TLS handshake 실패, 503 + flag `UF`/`URX` |

정책 평가 순서: **CUSTOM → DENY → ALLOW**. DENY에 걸리면 ALLOW와 무관하게 거부. 어떤 ALLOW 정책이 하나라도 그 워크로드에 있으면, ALLOW에 맞지 않는 요청은 모두 거부됩니다.

## 3. 동작 흐름: curl이 httpbin을 부를 때 보안 검사

**그림 3-3. 동작 흐름: curl이 httpbin을 부를 때 검사 순서**

```mermaid
sequenceDiagram
    autonumber
    participant C as curl 쪽 proxy (sa/curl)
    participant H as httpbin 쪽 proxy
    participant A as httpbin 앱
    C->>H: TLS ClientHello (ALPN istio)
    H-->>C: 서버 인증서 (sa/httpbin)
    C->>H: 클라이언트 인증서 (sa/curl)
    Note over H: ① STRICT: 인증서 없으면 여기서 끊음
    C->>H: GET /headers
    Note over H: ② DENY 정책 검사 → ③ ALLOW 정책 검사<br/>principal = cluster.local/ns/netlab/sa/curl
    alt 허용
        H->>A: GET /headers + X-Forwarded-Client-Cert
        A-->>C: 200
    else 거부
        H-->>C: 403 RBAC: access denied (앱은 요청을 못 봄)
    end
```

## 4. 기능 한눈에

| 기능 | 설정 |
| --- | --- |
| 전체 mesh STRICT | `istio-system`에 `PeerAuthentication` (`mtls.mode: STRICT`) |
| namespace만 STRICT | 해당 namespace에 이름 `default`로 |
| 특정 포트만 예외 | `selector` + `portLevelMtls` |
| 전부 막기(기본 거부) | `AuthorizationPolicy` spec `{}` |
| 특정 SA만 허용 | `from.source.principals` |
| namespace 단위 허용 | `from.source.namespaces` |
| 메서드·경로 제한 | `to.operation.methods/paths` |
| 무조건 거부 규칙 | `action: DENY` |
| 외부 인가 서버 | `action: CUSTOM` + meshConfig `extensionProviders` |
| 인증서 보기 | `istioctl proxy-config secret <pod>.<ns>` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　호출 주체와 연결 정책 → 연결 거절과 권한 거절의 차이

1. **Skydive에 요청** “이 실습에서 ‘호출 주체와 연결 정책’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 클러스터의 현재 컨텍스트를 확인하세요. 변경 전 상태를 기록하고 아래 절차를 한 묶음씩 진행하세요. 첫 실습은 ‘LAB 3-1. 내 인증서 꺼내 보기’입니다.
3. **결과 확인** 호출자의 실제 신원과 정책을 대조하고, 같은 경로에서 거부 로그가 찍힌 403이 원복 후 200으로 바뀌는지 확인하세요. Skydive에 “내 결과와 아래 재검증 기록을 비교하고, 차이가 있으면 처음 달라진 단계에서 멈춰 줘.”라고 요청하세요.

**마무리 질문** STRICT 뒤 mesh 밖 파드의 요청은 403이 아니라 연결 reset이 됩니다. 왜일까요?

실행기 계획 · 실행 후 직접 확인 10 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[I-01](01-sidecar-traffic.md)에서 클러스터를 삭제하지 않고 [I-02](02-traffic-policy.md)까지 마칩니다. `netlab`의 curl·httpbin·nomesh를 유지한 채 진행하세요. LAB 3-5는 3-4에서 만든 `wait_http` 함수를 같은 Bash에서 사용합니다.

```bash
export PATH=$HOME/netlab/bin:$HOME/netlab/istio-1.32.1/bin:$PATH
CURL=$(kubectl -n netlab get pod -l app=curl -o jsonpath='{.items[0].metadata.name}')
k() { kubectl -n netlab exec "$CURL" -c curl -- "$@"; }

# 다른 신원을 가진 클라이언트 하나 더 (sidecar 있음, SA=other)
kubectl -n netlab create sa other
kubectl -n netlab run other --image=curlimages/curl:8.23.0 \
  --overrides='{"spec":{"serviceAccountName":"other"}}' --command -- sleep 3600
kubectl -n netlab wait --for=condition=Ready pod/other --timeout=120s
```

### LAB 3-1. 내 인증서 꺼내 보기

```bash
istioctl proxy-config secret "$CURL.netlab" -o json \
  | jq -r '.dynamicActiveSecrets[] | select(.name=="default") | .secret.tlsCertificate.certificateChain.inlineBytes' \
  | base64 -d | openssl x509 -noout -subject -issuer -ext subjectAltName -dates
```

출력 예시:
```text
subject=
issuer=O=cluster.local
X509v3 Subject Alternative Name: critical
    URI:spiffe://cluster.local/ns/netlab/sa/curl
notBefore=Dec  6 03:10:00 2026 GMT
notAfter=Dec  7 03:12:00 2026 GMT
```

이름(subject)은 비어 있고 **SAN의 URI가 신원**입니다. 유효 기간은 24시간이며 sidecar가 만료 전에 자동으로 다시 받습니다.

받는 쪽에서 보는 클라이언트 신원:

```bash
k curl -s httpbin:8000/headers | jq -r '.headers["X-Forwarded-Client-Cert"][0]' | tr ';' '\n'
```

```text
By=spiffe://cluster.local/ns/netlab/sa/httpbin
Hash=3f1c...
Subject=""
URI=spiffe://cluster.local/ns/netlab/sa/curl
```

### LAB 3-2. PERMISSIVE → STRICT

```bash
# 지금은 PERMISSIVE(기본): 평문도 통과
kubectl -n netlab exec nomesh -- curl -s -o /dev/null -w 'nomesh %{http_code}\n' httpbin:8000/get

cat <<'EOF' | kubectl apply -f -
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: netlab
spec:
  mtls:
    mode: STRICT
EOF
sleep 5
kubectl -n netlab exec nomesh -- curl -s -o /dev/null -w 'nomesh %{http_code}\n' httpbin:8000/get; echo "exit=$?"
k curl -s -o /dev/null -w 'curl(mesh) %{http_code}\n' httpbin:8000/get
```

출력 예시:
```text
nomesh 200
nomesh 000
command terminated with exit code 56
exit=56
curl(mesh) 200
```

STRICT 뒤 mesh 밖 파드는 **HTTP 응답 자체를 못 받습니다**(000, 종료 코드 56 = 연결 reset). 403이 아닌 이유는 TLS 단계에서 끊겼기 때문입니다. 앞 강의의 L7 정책까지 도달하지 못합니다.

> 운영 전환 순서: 모든 클라이언트에 sidecar가 붙었는지 확인(`istioctl x describe`, Kiali의 자물쇠 표시) → namespace별 STRICT → mesh 전체 STRICT.

### LAB 3-3. 기본 거부 + 필요한 것만 허용

```bash
cat <<'EOF' | kubectl apply -f -
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: httpbin-allow-curl-get
  namespace: netlab
spec:
  selector:
    matchLabels:
      app: httpbin
  action: ALLOW
  rules:
  - from:
    - source:
        principals:
        - cluster.local/ns/netlab/sa/curl
    to:
    - operation:
        methods:
        - GET
        paths:
        - /headers
        - /status/*
EOF
sleep 5
row() { printf '%-28s %s\n' "$1" "$2"; }
row "curl GET /headers"   "$(k curl -s -o /dev/null -w '%{http_code}' httpbin:8000/headers)"
row "curl GET /status/200" "$(k curl -s -o /dev/null -w '%{http_code}' httpbin:8000/status/200)"
row "curl GET /get"       "$(k curl -s -o /dev/null -w '%{http_code}' httpbin:8000/get)"
row "curl POST /status/200" "$(k curl -s -o /dev/null -w '%{http_code}' -X POST httpbin:8000/status/200)"
row "other GET /headers"  "$(kubectl -n netlab exec other -- curl -s -o /dev/null -w '%{http_code}' httpbin:8000/headers)"
k curl -s httpbin:8000/get; echo
```

출력 예시:
```text
curl GET /headers            200
curl GET /status/200         200
curl GET /get                403
curl POST /status/200        403
other GET /headers           403
RBAC: access denied
```

같은 mesh 안이고 mTLS도 성공했지만 `other`는 명단에 없어서 403입니다. httpbin 앱 로그에는 403 요청이 남지 않습니다. **sidecar가 앱 앞에서 거절**했기 때문입니다.

### LAB 3-4. DENY가 ALLOW보다 먼저

```bash
cat <<'EOF' | kubectl apply -f -
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: httpbin-deny-admin
  namespace: netlab
spec:
  selector:
    matchLabels:
      app: httpbin
  action: DENY
  rules:
  - to:
    - operation:
        ports:
        - "8080"
        paths:
        - /status/418
EOF
# 정책을 저장한 뒤 각 프록시에 전파되기까지 기다립니다.
wait_http() {
  local path=$1 expected=$2 actual attempt
  for attempt in {1..30}; do
    actual=$(k curl -sS -o /dev/null -w '%{http_code}' "httpbin:8000$path")
    [ "$actual" = "$expected" ] && break
    sleep 1
  done
  echo "$path $actual"
  [ "$actual" = "$expected" ]
}
wait_http /status/418 403 && wait_http /status/200 200
```

출력 예시:
```text
/status/418 403
/status/200 200
```

`/status/418`은 ALLOW의 `/status/*`에도 맞지만 DENY가 먼저 평가되어 거부됩니다. (418을 앱이 낸 것이면 418이 보였을 것입니다.)

`ports: ["8080"]`(httpbin 컨테이너 포트)을 꼭 넣습니다. 빼면 DENY 규칙이 HTTP 속성(paths)만 가지게 되어, 이 워크로드에서 **TCP로 인식된 포트 전체를 막아 버립니다.** 적용 전 `istioctl analyze`가 이렇게 경고합니다(이 리포 작성 시 istioctl 1.32.1로 파일 검사해 실측):

```text
Warning [IST0133] (AuthorizationPolicy netlab/httpbin-deny-admin) Schema validation warning: configured AuthorizationPolicy will deny all traffic to TCP ports under its scope due to the use of only HTTP attributes in a DENY rule; it is recommended to explicitly specify the port
```

<a id="lab-recheck"></a>

### LAB 3-5. 사건: principal 오타

> **재검증 통과 · 2026-12-27**　정책에 `curll`을 넣자 `/headers`가 403을 반환하고 Envoy가 `enforced denied`를 기록했습니다. `curl`로 원복한 뒤 같은 요청은 200이었습니다. [Ubuntu 실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043919945/job/160918885815)

```bash
kubectl -n netlab patch authorizationpolicy httpbin-allow-curl-get --type=json \
  -p='[{"op":"replace","path":"/spec/rules/0/from/0/source/principals/0","value":"cluster.local/ns/netlab/sa/curll"}]'
HB=$(kubectl -n netlab get pod -l app=httpbin -o jsonpath='{.items[0].metadata.name}')
wait_http /headers 403 &&
istioctl x authz check "$HB.netlab" | head -8
```

출력 예시:
```text
/headers 403
ACTION   AuthorizationPolicy                RULES
ALLOW    httpbin-allow-curl-get.netlab      1
DENY     httpbin-deny-admin.netlab          1
```

오타 하나로 정상 클라이언트까지 막혔습니다. Kubernetes는 존재하지 않는 SA 이름을 거절하지 않습니다. 디버깅은 httpbin sidecar의 RBAC 로그로 합니다.

```bash
(
  set -e -o pipefail
  istioctl proxy-config log "$HB.netlab" --level rbac:debug >/dev/null
  trap 'istioctl proxy-config log "$HB.netlab" --level rbac:warning >/dev/null' EXIT
  kubectl -n netlab get authorizationpolicy httpbin-allow-curl-get \
    -o jsonpath='{.spec.rules[0].from[0].source.principals[0]}{"\n"}' | grep '/sa/curll$'
  for i in {1..20}; do
    code=$(k curl -sS -o /dev/null -w '%{http_code}' httpbin:8000/headers)
    if [ "$code" = 403 ]; then
      logs=$(kubectl -n netlab logs "$HB" -c istio-proxy --since=30s)
      if grep -qiE 'enforced denied|rbac.*denied' <<< "$logs"; then break; fi
    fi
    sleep 1
  done
  echo "오타 적용 HTTP $code"
  [ "$code" = 403 ]
  grep -iE 'enforced denied|rbac.*denied' <<< "$logs" | tail -1
)
```

```text
cluster.local/ns/netlab/sa/curll
오타 적용 HTTP 403
... enforced denied, matched policy none
```

3-1에서 확인한 인증서의 `sa/curl`과 정책의 `sa/curll`을 비교하세요. 최근 로그에서 실제 거부를 찾고 정책을 원복한 뒤 같은 경로로 200을 확인합니다.

```bash
kubectl -n netlab patch authorizationpolicy httpbin-allow-curl-get --type=json \
  -p='[{"op":"replace","path":"/spec/rules/0/from/0/source/principals/0","value":"cluster.local/ns/netlab/sa/curl"}]'
wait_http /headers 200
```

### 정리

```bash
kubectl -n netlab delete authorizationpolicy httpbin-allow-curl-get httpbin-deny-admin
kubectl -n netlab delete peerauthentication default
kubectl -n netlab delete pod other nomesh
# Ambient(I-04)는 새 클러스터에서 합니다.
kind delete cluster --name istio-lab
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| STRICT는 평문 클라이언트를 끊음 | mesh 밖 파드·kubelet probe(옛 설정)·외부 모니터링 실패 | 전환 전 클라이언트 목록, probe rewrite(기본 켜짐) 확인 |
| ALLOW 정책 하나가 기본 거부로 바꿈 | 명단에 없는 모든 요청 403 | 정책을 추가할 때 허용 행렬부터 작성 |
| principal 규칙은 mTLS 요청에서만 | 평문(PERMISSIVE) 요청은 principal이 없어 맞지 않음 | STRICT와 함께 사용 |
| 경로 비교는 정규화 이후 문자열 | `/status/*`처럼 접두/접미 `*`만 지원, 정규식 없음 | 경로 설계 단순화, 필요 시 CUSTOM |
| L7 조건(경로·메서드)은 HTTP로 인식된 포트에만 | TCP로 보이는 포트는 L7 규칙이 무시되고 정책 거부 | Service port 이름·appProtocol 지정 |
| 인증서 24시간 | istiod 장시간 장애 시 갱신 불가 → 만료 후 통신 실패 | istiod 이중화, 만료 경보 |
| 신원 = ServiceAccount | 여러 앱이 `default` SA를 공유하면 구별 불가 | 앱마다 SA 분리 |
| 외부 요청 | Gateway를 거친 요청의 principal은 Gateway의 SA | 사용자 구분은 RequestAuthentication(JWT) |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| HTTP 000, curl exit 56, `connection reset` | STRICT인데 클라이언트에 sidecar 없음. `kubectl get pa -A` |
| `403 RBAC: access denied` | AuthorizationPolicy. `istioctl x authz check <pod>`, rbac debug 로그 |
| 503 `upstream connect error ... TLS error` | DestinationRule `tls.mode`가 mTLS와 충돌(DISABLE/SIMPLE), 루트 CA 불일치 |
| 정상 클라이언트도 403 | principal·namespace 오타, ALLOW 정책 selector가 넓음 |
| probe 실패로 파드 재시작 | probe rewrite 꺼짐 여부(`sidecar.istio.io/rewriteAppHTTPProbers`) |
| 인증서 만료 | `istioctl pc secret`의 notAfter, istiod 상태 |

## 확인 문제

1. STRICT 뒤 mesh 밖 파드의 요청은 403이 아니라 연결 reset이 됩니다. 왜일까요?
2. ALLOW 정책 없이 DENY 정책 하나만 있으면, DENY에 맞지 않는 요청은 어떻게 될까요?
3. 두 앱이 같은 `default` ServiceAccount를 쓰면 인가에서 어떤 문제가 생기나요?
4. 403이 sidecar에서 났는지 앱에서 났는지 어떻게 구별하나요?

<details><summary>답 보기</summary>

1. STRICT는 TLS handshake 단계(받는 쪽 inbound listener)에서 클라이언트 인증서를 요구합니다. HTTP 요청을 읽기 전에 끊기므로 상태 코드가 없습니다.
2. 허용됩니다. ALLOW 정책이 하나도 없으면 기본은 허용이고, DENY는 맞는 요청만 막습니다.
3. 두 앱의 SPIFFE ID가 같아서 principal로 구별할 수 없습니다. 하나를 허용하면 다른 하나도 허용됩니다.
4. 본문이 `RBAC: access denied`이고, 앱 로그에 요청이 없고, sidecar access log의 response flag가 `RBAC`입니다.

</details>

---

[← I-02 트래픽 정책](02-traffic-policy.md) · [Istio 시작](../README.md) · [다음: I-04 Ambient →](04-ambient-ztunnel-waypoint.md)
