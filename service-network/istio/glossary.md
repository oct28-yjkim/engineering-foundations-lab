# Istio 용어 사전

[코스 개요](README.md)

강의 첫머리 "쉬운 말로 먼저" 표의 용어를 강의 순서로 모았습니다. 영문이 `—`인 칸은 원래 이름이 영문(제품·설정 이름)인 용어입니다.

## I-01. Istio Sidecar 딥다이브 — 내 파드 옆에 Envoy가 붙는 순간

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Service mesh | — | 서비스 간 요청을 프록시가 대신 주고받으며 보안·라우팅·관측을 붙이는 구조 | [01](lessons/01-sidecar-traffic.md) |
| istiod | — | Kubernetes의 Service·파드·정책을 읽어 각 Envoy에 xDS로 설정을 보내고, 인증서(신원)도 발급 | [01](lessons/01-sidecar-traffic.md) |
| Sidecar (istio-proxy) | — | 앱 파드 안에 추가되는 Envoy 컨테이너. 들어오고 나가는 요청을 모두 대신 처리 | [01](lessons/01-sidecar-traffic.md) |
| istio-init / istio-cni | — | 파드의 iptables 규칙을 바꿔 앱 트래픽을 15001(나가는)·15006(들어오는) 포트로 돌림 | [01](lessons/01-sidecar-traffic.md) |
| Injection | — | namespace에 `istio-injection=enabled`가 있으면 새 파드에 sidecar를 자동 추가 | [01](lessons/01-sidecar-traffic.md) |
| Gateway (Gateway API) | — | 클러스터 밖 요청을 받는 Envoy. `gatewayClassName: istio`면 Istio가 Deployment·Service를 자동 생성 | [01](lessons/01-sidecar-traffic.md) |
| HTTPRoute | — | "`/hello`로 오면 helloworld Service로" 같은 연결 규칙 | [01](lessons/01-sidecar-traffic.md) |
| xDS | — | LDS(listener)·RDS(route)·CDS(cluster)·EDS(endpoint) 설정을 gRPC 스트림으로 전달 | [01](lessons/01-sidecar-traffic.md) |

## I-02. Istio 트래픽 정책 딥다이브 — 가중치·timeout·retry·장애 주입

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| VirtualService | — | host로 들어온 요청을 match 조건(경로·header)에 따라 어느 destination으로 보낼지, timeout·retry·fault를 정함 | [02](lessons/02-traffic-policy.md) |
| DestinationRule | — | `host`의 파드를 label로 subset(v1, v2)으로 나누고 LB 방식·연결 제한·이상 감지·TLS를 정함 | [02](lessons/02-traffic-policy.md) |
| subset | — | `version: v1` 같은 label로 묶은 endpoint 그룹 | [02](lessons/02-traffic-policy.md) |
| weight | — | destination마다 받을 요청 비율 | [02](lessons/02-traffic-policy.md) |
| timeout | — | 클라이언트 쪽 sidecar가 응답을 기다리는 총 시간. 넘으면 504 | [02](lessons/02-traffic-policy.md) |
| retry / perTryTimeout | — | 실패 조건에 맞으면 다시 보냄. 시도마다 제한 시간 | [02](lessons/02-traffic-policy.md) |
| fault injection | — | sidecar가 일부러 지연(delay)이나 오류(abort)를 만들어 앱의 대응을 시험 | [02](lessons/02-traffic-policy.md) |

## I-03. Istio 보안 딥다이브 — mTLS로 "누가" 부르는지 알고, 인가로 "허용할지" 정한다

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| mTLS | — | 서버만이 아니라 클라이언트도 인증서를 내는 TLS | [03](lessons/03-security-mtls-authz.md) |
| SPIFFE ID | — | `spiffe://cluster.local/ns/<ns>/sa/<serviceaccount>`. 인증서 SAN(URI)에 들어감 | [03](lessons/03-security-mtls-authz.md) |
| istiod CA | — | 워크로드 인증서를 발급·자동 갱신(기본 24시간 유효) | [03](lessons/03-security-mtls-authz.md) |
| PeerAuthentication | — | `PERMISSIVE`: 평문·mTLS 둘 다 받음 / `STRICT`: mTLS만 / `DISABLE`: 평문만 | [03](lessons/03-security-mtls-authz.md) |
| AuthorizationPolicy | — | source(신원·namespace·IP)·operation(메서드·경로·포트)·when(조건)으로 ALLOW/DENY/CUSTOM/AUDIT | [03](lessons/03-security-mtls-authz.md) |
| principal | — | SPIFFE ID에서 `spiffe://`를 뺀 값, 예: `cluster.local/ns/netlab/sa/curl` | [03](lessons/03-security-mtls-authz.md) |
| RequestAuthentication | — | 최종 사용자 토큰 검증. 워크로드 신원(mTLS)과 다른 층 | [03](lessons/03-security-mtls-authz.md) |

## I-04. Istio Ambient 딥다이브 — sidecar 없이 노드의 ztunnel과 waypoint로

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Ambient mode | — | sidecar 없이 노드 단위 프록시로 mesh 기능 제공 | [04](lessons/04-ambient-ztunnel-waypoint.md) |
| ztunnel | — | Rust로 만든 L4 프록시 DaemonSet. 파드 대신 mTLS 연결을 맺고 신원 기반 L4 인가 | [04](lessons/04-ambient-ztunnel-waypoint.md) |
| HBONE | — | mTLS 위의 HTTP CONNECT 터널(포트 15008)로 원래 TCP 연결을 실어 나름 | [04](lessons/04-ambient-ztunnel-waypoint.md) |
| waypoint | — | namespace나 Service 단위로 배치하는 Envoy 파드. HTTP 라우팅·L7 인가·retry 처리 | [04](lessons/04-ambient-ztunnel-waypoint.md) |
| istio-cni (ambient) | — | 파드 네트워크 namespace 안에 리다이렉트 규칙을 넣어 트래픽을 ztunnel로 보냄 | [04](lessons/04-ambient-ztunnel-waypoint.md) |
| `istio.io/dataplane-mode=ambient` | — | namespace/파드 label. 붙이는 즉시 적용(재시작 불필요) | [04](lessons/04-ambient-ztunnel-waypoint.md) |
| `istio.io/use-waypoint` | — | 이 namespace/Service로 가는 트래픽은 지정한 waypoint를 거치게 함 | [04](lessons/04-ambient-ztunnel-waypoint.md) |
