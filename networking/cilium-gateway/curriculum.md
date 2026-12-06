# Cilium Gateway API 8주 커리큘럼

[시작](README.md) · [실습](labs.md) · [공식 자료](../references.md)

> 딥다이브 강의: [C-01 첫 Gateway](lessons/01-gateway-api-first-route.md) · [C-02 라우팅·TLS](lessons/02-routing-tls.md) · [C-03 정책·Hubble](lessons/03-policy-hubble-troubleshooting.md) — 개념과 복사해 실행하는 LAB은 여기서 먼저 익힙니다.

## 먼저 이해할 구조

GatewayClass는 구현 컨트롤러를 선택하고 Gateway는 listener와 진입 구성을, HTTPRoute는 요청과 backend의 연결을 표현합니다. Cilium에서는 Kubernetes 선언, 제어 주체, 노드의 트래픽 전달, Envoy의 L7 처리, Service backend를 이어서 봅니다. Cilium이 사용하는 Envoy의 배치 형태와 리소스 소유권은 실제 Helm values와 Pod를 확인합니다.

| 모듈·주차 | 목표·개념 | 실습·장애 과제 | 완료 증거 |
| --- | --- | --- | --- |
| C01 / 1 | CNI·eBPF 개념, Service, kube-proxy replacement, Hubble | C-L1 준비: 버전·kernel·agent·기본 통신 관문 | 환경 지문, backend/Service 요청, 패킷 경로 |
| C02 / 2 | GatewayClass·Gateway·HTTPRoute·condition | C-L1: 첫 HTTP 경로, 잘못된 parent/listener | 상태와 실제 요청, 원복 후 정상 20건 |
| C03 / 3 | hostname·path/header match·weight·redirect/rewrite | C-L2: v1/v2 분기·가중치, 경로/헤더 표 | 입력별 독립 기대값, 표본과 실패 포함 분배 |
| C04 / 4 | HTTPS termination·SNI·Secret·TLS passthrough 구별 | C-L2: 실습 CA와 HTTPS, 잘못된 인증서 이름 | TLS 종료 지점, 인증서 검증·정상 복구 |
| C05 / 5 | namespace 경계·allowedRoutes·ReferenceGrant | C-L3: cross-namespace route/backend를 각각 허용·거부 | 허용 행렬과 부모별 condition, 최소 권한 원복 |
| C06 / 6 | 네트워크 정책·identity·Hubble 관측 한계 | C-L3: backend 경로에 제한 정책, 허용/거부 비교 | flow·proxy·앱 로그, 어느 지점의 신원인지 설명 |
| C07 / 7 | IP 할당·광고·도달성, endpoint 변화·controller 재조정 | 외부 주소 경로 조사, backend endpoint 하나 제거·복원 | 외부/내부 접근 분리, 갱신 시간과 사용자 영향 |
| C08 / 8 | 지원표·업그레이드 계획·운영 인계 | 대표 사건 두 개를 설정부터 재현하고 원복 | runbook, 버전별 기능표, 같은 workload 회복 |

각 행은 12시간입니다. C03의 필터, C04의 TLSRoute, C05의 참조, retry/timeout·GRPCRoute 등은 **선택 릴리스의 구현 지원과 CRD 채널**을 먼저 확인합니다. 지원되지 않는 기능을 YAML의 필드가 존재한다는 이유로 실행 완료 처리하지 않습니다.

## 입문 실습의 핵심 경계

Gateway 외부 주소를 배정받는 것과 그 주소로 라우팅되는 것은 다릅니다. LoadBalancer 방식이라면 IP 할당 담당과 클라이언트까지의 도달 경로를 함께 적습니다. kind/WSL의 내부 노드 주소가 Windows에서 바로 접근된다고 가정하지 않습니다.

allowedRoutes는 Gateway에 어떤 Route가 붙을지 정하는 경계입니다. cross-namespace backend 참조는 대상 namespace의 ReferenceGrant와 별도로 검토합니다. 하나를 허용했다고 다른 하나도 자동 허용되는 것으로 설명하지 않습니다.

Hubble의 flow 판정, Envoy의 HTTP 처리, 앱 로그는 관측 범위가 다릅니다. 암호화한 트래픽에서 HTTP path가 보인다고 가정하지 말고, 어느 구간에서 TLS를 종료했는지 먼저 확인합니다.

Cilium의 설치·경로는 [Gateway API 지원](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/gateway-api/), 노출 변경은 [GatewayClass 파라미터](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/parameterized-gatewayclass/)에서 확인합니다.

---

[이전: Envoy LAB](../envoy/labs.md) · [전체 읽기 순서](../learning-path.md) · [다음: Cilium LAB](labs.md)
