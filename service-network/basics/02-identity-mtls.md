# 02 — 신원·인증·mTLS·인가

[읽는 순서](../learning-path.md)

이 강의의 목표는 “frontend가 orders를 호출한다”는 상황에서 **누구인지 증명하는 일, 통신을 보호하는 일, 접근을 허용하는 일**을 나누어 설명하는 것입니다. F01–F02에서 처음 읽고 I05–I06 실습에서 다시 확인합니다. 기존 28주 안의 설명 자료이며 추가 주차는 없습니다.

## 1. 신원은 무엇을 가리키나

쇼핑몰의 로그인 사용자 Alice가 frontend를 통해 orders를 호출한다고 가정합니다. orders가 확인할 수 있는 “누구”에는 최소 두 층이 있습니다.

| 종류 | 예시 | 확인하려는 것 |
| --- | --- | --- |
| workload 신원 | netlab namespace의 frontend ServiceAccount | 어떤 서비스 workload가 연결했는가 |
| 최종 사용자 신원 | 검증한 JWT의 issuer·subject | 어떤 사용자/클라이언트의 요청인가 |
| Cilium security identity | 보안 관련 label 집합에 대응하는 identity | 네트워크 정책에서 어떤 workload 집단인가 |
| 주소·전달 정보 | Pod IP, source IP, Host, X-Forwarded-For | 어디로 연결했거나 어떤 경로를 거쳤는가 |

Kubernetes의 ServiceAccount와 Service는 다릅니다. Service는 backend 접근을 위한 네트워크 추상화이고, ServiceAccount는 workload에 사용하는 계정입니다. 같은 ServiceAccount를 쓰는 여러 Pod는 같은 서비스 신원을 공유할 수 있습니다. Kubernetes API RBAC도 orders의 HTTP API 접근 허용과는 별도입니다.

Istio의 peer principal은 인증서에서 확인한 신원입니다. 예를 들어 trust domain이 cluster.local이면 정책에는 **cluster.local/ns/netlab/sa/frontend** 같은 값을 사용합니다. JWT의 request principal은 별도 값입니다. 따라서 frontend의 인증서가 유효해도 최종 사용자 Alice의 주문 조회 권한까지 증명한 것은 아닙니다. [Istio principal과 requestPrincipal](https://istio.io/latest/docs/reference/config/security/authorization-policy/).

Cilium은 label에서 유도한 identity로 정책 대상을 표현합니다. 이 identity와 Istio 인증서 기반 principal을 같은 것으로 취급하지 않습니다. IP는 연결 위치를 찾는 데 필요하지만 신원·인증서·인가 정책을 대신하지 않습니다. [Cilium identity](https://docs.cilium.io/en/stable/security/network/identity/).

## 2. mTLS는 양쪽이 서로 증명하는 TLS다

일반적인 웹 HTTPS에서는 브라우저가 서버 인증서를 검증합니다. mTLS에서는 연결 양쪽이 인증서를 제시하고 상대를 검증합니다. 서명한 CA의 신뢰, 인증서 유효성, 기대한 상대 신원 등을 확인하고, 해당 연결의 데이터 기밀성과 무결성을 보호합니다.

Istio sidecar 예에서는 frontend 옆 Envoy와 orders 옆 Envoy 사이가 보호 구간입니다.

**그림 2-1. 동작 흐름: sidecar 사이 mTLS 요청 하나**

```mermaid
sequenceDiagram
    autonumber
    participant F as frontend 앱
    participant FP as frontend Envoy
    participant OP as orders Envoy
    participant O as orders 앱
    F->>FP: GET /orders/123
    FP->>OP: 상호 인증 후 mTLS 연결
    Note over FP,OP: 인증서 기반 workload 신원과 전송 보호
    FP->>OP: 보호된 HTTP 요청
    OP->>OP: principal과 HTTP 인가 정책 평가
    OP->>O: 허용한 요청 전달
    O-->>OP: HTTP 응답
    OP-->>FP: 보호된 응답
    FP-->>F: 응답 전달
```

그림은 sidecar 경로의 개념도입니다. 앱↔로컬 프록시 구간의 암호화와 최종 사용자↔gateway TLS는 따로 확인해야 합니다. mTLS를 켰다는 사실로 DB 저장 데이터·로그·모든 홉이 암호화됐다고 결론내리지 않습니다.

sidecar 인증서 준비에서는 agent가 자격 증명과 CSR을 보내고 CA가 확인·서명한 인증서를 프록시에 전달하는 흐름을 배웁니다. 인증서·키의 주기적 교체도 운영 항목입니다. 개인키를 상대에게 전달하는 과정이 아닙니다. [Istio 신원·인증서와 mTLS](https://istio.io/latest/docs/concepts/security/).

## 3. 인증 성공 뒤에도 인가가 남는다

- **인증 Authentication:** “연결한 상대가 frontend라는 증명이 유효한가?”
- **인가 Authorization:** “frontend에게 orders의 GET /orders/123을 허용할 것인가?”
- **라우팅 Routing:** “허용된 요청을 orders v1과 v2 중 어디로 보낼 것인가?”

Istio PeerAuthentication의 STRICT는 대상이 mTLS 연결을 요구하도록 하는 정책입니다. 누구에게 어떤 HTTP 동작을 허용하는지는 AuthorizationPolicy로 따로 정합니다. PERMISSIVE와 STRICT를 바꾸는 것은 허용 principal 목록을 만드는 것과 다릅니다. [PeerAuthentication](https://istio.io/latest/docs/reference/config/security/peer_authentication/).

다음은 **sidecar 실습 namespace에서 의미를 읽기 위한 예시**입니다. 실제 workload label·trust domain·기존 정책과 겹치는 범위를 확인한 후 직접 구성합니다. 첫 문서는 orders에 mTLS를 요구하고, 두 번째 문서는 frontend의 GET /orders/123만 허용하는 ALLOW 규칙입니다.

```yaml
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: orders-mtls
  namespace: netlab
spec:
  selector:
    matchLabels:
      app: orders
  mtls:
    mode: STRICT
---
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: orders-reader
  namespace: netlab
spec:
  selector:
    matchLabels:
      app: orders
  action: ALLOW
  rules:
  - from:
    - source:
        principals: ["cluster.local/ns/netlab/sa/frontend"]
    to:
    - operation:
        methods: ["GET"]
        paths: ["/orders/123"]
```

이 ALLOW 정책이 대상에 적용되면 다른 요청은 별도의 일치하는 허용 규칙이 없는 한 허용되지 않습니다. 기존 ALLOW/DENY/CUSTOM 정책도 함께 평가되므로 위 두 문서만 보고 전체 권한을 단정하지 않습니다. ambient의 L7 인가는 waypoint와 targetRefs 경로로 다시 설계합니다. [AuthorizationPolicy](https://istio.io/latest/docs/reference/config/security/authorization-policy/).

## 4. 세 가지 함정을 먼저 확인한다

**헤더는 증명이 아닙니다.** client가 보낸 X-User: admin이나 X-Service: frontend를 그대로 신뢰하면 누구나 이름을 주장할 수 있습니다. 검증한 token/certificate에서 신원을 얻고 전달 헤더의 생성 주체와 신뢰 경계를 정해야 합니다.

**gateway는 원래 caller와 다른 workload일 수 있습니다.** gateway가 backend에 새 mTLS 연결을 만들면 backend가 보는 peer는 gateway일 수 있습니다. 사용자 token을 어떻게 전달·검증할지와 gateway 자체 권한을 나눕니다.

**인증과 HTTP 오류는 일대일로 대응하지 않습니다.** mTLS 실패는 HTTP 응답 전 연결 단계에서 끝날 수 있고, 인가는 HTTP 403으로 관측될 수 있습니다. 상태 코드만으로 원인을 확정하지 않습니다.

## 5. 직접 예상해 보기

orders 앱은 허용된 요청에 200을 반환한다고 가정합니다. 다른 정책이 없는 실습 환경에서 아래 표의 예상과 실제를 비교합니다.

| caller·요청 | 조건 | 예상할 경계 |
| --- | --- | --- |
| frontend의 GET /orders/123 | 유효한 mesh 인증서 | 인증·인가 통과 |
| 다른 ServiceAccount의 같은 GET | 유효한 mesh 인증서 | 인증 후 인가 거부 |
| frontend의 POST /orders/123 | 유효한 mesh 인증서 | method 인가 거부 |
| mesh 밖 plaintext client | mTLS 증명 없음 | STRICT 연결 수락 조건 불충족 |
| frontend + 다른 사용자 JWT | workload 인증서는 동일 | 최종 사용자 권한은 별도 검증 필요 |

[I-L3 보안 LAB](../istio/labs/README.md)에서 principal·인증서 메타데이터·정책·앱 도착 여부를 증거로 남깁니다. 이 표는 기대 결과이며 실행 기록이 아닙니다.

---

[이전: 기초](01-kubernetes-gateway-api.md) · [전체 읽기 순서](../learning-path.md) · [다음: Request 제어](03-request-control.md)
