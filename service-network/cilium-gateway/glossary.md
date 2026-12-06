# Cilium Gateway 용어 사전

[코스 개요](README.md)

강의 첫머리 "쉬운 말로 먼저" 표의 용어를 강의 순서로 모았습니다. 영문이 `—`인 칸은 원래 이름이 영문(제품·설정 이름)인 용어입니다.

## C-01. Cilium Gateway API 딥다이브 — 첫 Gateway와 HTTPRoute

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Gateway API | — | Ingress 후속 Kubernetes 표준. 역할별로 리소스를 나눔 | [01](lessons/01-gateway-api-first-route.md) |
| GatewayClass | — | 어떤 구현체가 Gateway를 처리할지. Cilium은 이름 `cilium`, controller `io.cilium/gateway-controller` | [01](lessons/01-gateway-api-first-route.md) |
| Gateway | — | 포트·프로토콜·호스트 이름·TLS를 가진 listener 목록. 보통 인프라 담당자가 관리 | [01](lessons/01-gateway-api-first-route.md) |
| HTTPRoute | — | 경로·header 조건과 backend Service. 보통 앱 담당자가 관리 | [01](lessons/01-gateway-api-first-route.md) |
| parentRefs | — | HTTPRoute가 연결될 Gateway(와 listener 이름) | [01](lessons/01-gateway-api-first-route.md) |
| backendRefs | — | Service 이름·포트·가중치 | [01](lessons/01-gateway-api-first-route.md) |
| kube-proxy replacement | — | Service 로드밸런싱을 iptables 대신 Cilium eBPF로 처리. Gateway API 기능의 전제 | [01](lessons/01-gateway-api-first-route.md) |
| cilium-envoy | — | 노드마다 뜨는 Envoy DaemonSet. Gateway의 HTTP 라우팅을 실제로 수행 | [01](lessons/01-gateway-api-first-route.md) |

## C-02. Cilium Gateway 라우팅·TLS 딥다이브 — 경로·header·가중치, HTTPS, namespace 경계

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| match | — | `path`(Exact/PathPrefix/RegularExpression), `headers`, `queryParams`, `method` | [02](lessons/02-routing-tls.md) |
| 규칙 우선순위 | rule precedence | Exact > 긴 PathPrefix > 짧은 PathPrefix, 그다음 header 개수가 많은 쪽 | [02](lessons/02-routing-tls.md) |
| filter | — | `RequestHeaderModifier`, `URLRewrite`, `RequestRedirect`, `RequestMirror` 등 | [02](lessons/02-routing-tls.md) |
| weight | — | backendRefs마다 비율. 0이면 받지 않음 | [02](lessons/02-routing-tls.md) |
| TLS 종료 | Terminate | Gateway가 인증서로 HTTPS를 풀고 backend에는 HTTP로 | [02](lessons/02-routing-tls.md) |
| TLS 통과 | Passthrough | TLSRoute로 SNI만 보고 backend까지 암호화 유지 | [02](lessons/02-routing-tls.md) |
| SNI | — | TLS 시작 때 클라이언트가 보내는 서버 이름. listener `hostname`과 맞춤 | [02](lessons/02-routing-tls.md) |
| ReferenceGrant | — | "netlab의 HTTPRoute/Gateway가 우리 namespace의 Service/Secret을 써도 됨" | [02](lessons/02-routing-tls.md) |

## C-03. Cilium 정책·Hubble·장애 추적 딥다이브 — 누가 막았는지 흐름으로 본다

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Identity | — | 같은 label 집합의 파드에 붙는 숫자 ID. 정책은 이 번호로 비교 | [03](lessons/03-policy-hubble-troubleshooting.md) |
| Reserved identity | — | `world`(클러스터 밖), `host`(노드), `ingress`(Gateway/Ingress의 Envoy) 등 | [03](lessons/03-policy-hubble-troubleshooting.md) |
| CiliumNetworkPolicy (CNP) | — | Kubernetes NetworkPolicy 확장. endpointSelector, ingress/egress, entities, L7 규칙 | [03](lessons/03-policy-hubble-troubleshooting.md) |
| Default deny | — | 어떤 파드에 ingress 규칙이 하나라도 생기면 나머지 ingress는 차단 | [03](lessons/03-policy-hubble-troubleshooting.md) |
| L7 정책 | Layer 7 policy | HTTP 메서드·경로 단위 허용. Cilium의 Envoy가 집행, 위반 시 403 | [03](lessons/03-policy-hubble-troubleshooting.md) |
| Hubble | — | eBPF가 본 흐름(flow)을 수집. `hubble observe`로 조회 | [03](lessons/03-policy-hubble-troubleshooting.md) |
| Verdict | — | `FORWARDED`(통과), `DROPPED`(차단), `AUDIT` 등 | [03](lessons/03-policy-hubble-troubleshooting.md) |
