# Cilium Gateway API — Kubernetes 진입 트래픽 8주

[전체 지도](../../STUDY_GUIDE.md) › [서비스 네트워킹](../README.md) › Cilium Gateway API

[통합 과정](../README.md) · [계획](curriculum.md) · [LAB](labs.md) · [진단](../operations.md)

## 딥다이브 강의 (먼저 읽기)

| 강의 | 배우는 것 | LAB 핵심 |
| --- | --- | --- |
| [C-01 첫 Gateway와 HTTPRoute](lessons/01-gateway-api-first-route.md) | GatewayClass·Gateway·HTTPRoute, Cilium 구성 요소, status 읽기 | kind+Cilium 설치, route 미연결(404)과 backend 없음(503) 구별 |
| [C-02 라우팅·TLS](lessons/02-routing-tls.md) | 경로·header·가중치, 필터, HTTPS 종료, ReferenceGrant | curl exit 60/35 구별, RefNotPermitted 복구 |
| [C-03 정책·Hubble·장애 추적](lessons/03-policy-hubble-troubleshooting.md) | identity, CiliumNetworkPolicy L3/L4·L7, Hubble | Gateway 경유만 허용, DROPPED 흐름, 4단계 점검 |

강의 형식: 쉬운 말 표 → 구조 → 동작 흐름 → 기능 → 복사해 실행하는 LAB(예상 출력) → 제약사항 → 문제 해결 → 확인 문제. 기준 버전 Cilium 1.20.5, Gateway API v1.6.3, kind v0.31.0(Kubernetes 1.35).

Gateway API로 선언한 HTTP/TLS 경로가 Cilium의 네트워크와 Envoy를 통해 backend에 도달하는 과정을 학습합니다. **8주·96시간**이며 Linux·Kubernetes Service/EndpointSlice·Envoy 요청 흐름이 선수 지식입니다.

C01–C02와 C-L1에서 환경·외부 주소·첫 route를 확인한 뒤, C03–C05와 C-L2에서 분기·TLS·참조 경계를 다룹니다. C06–C08과 C-L3에서 정책·Hubble·구성 갱신·복구를 학습합니다. 구현체가 지원하는 기능과 Kubernetes에 CRD가 존재하는 사실을 구분합니다.

기본 수료물은 실제 진입 경로의 정상 요청, 부모/참조 연결과 backend 불능 두 종류의 회복, 관측 위치 지도입니다. Cilium Egress Gateway·BGP·Cluster Mesh·GAMMA 심화는 선택 확장입니다. BGP 또는 L2 광고를 기본 과정에서 모두 설치할 필요는 없고, 사용한 노출 방식의 도달성을 입증하면 됩니다.

[설치 조건](../environment.md)과 [공식 Gateway API 지원](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/gateway-api/)을 먼저 확인합니다. 설치 YAML과 자동 runner는 제공하지 않습니다.
