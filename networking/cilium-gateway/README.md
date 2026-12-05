# Cilium Gateway API — Kubernetes 진입 트래픽 8주

[전체 지도](../../STUDY_GUIDE.md) › [서비스 네트워킹](../README.md) › Cilium Gateway API

[통합 과정](../README.md) · [계획](curriculum.md) · [LAB](labs.md) · [진단](../operations.md)

Gateway API로 선언한 HTTP/TLS 경로가 Cilium의 네트워크와 Envoy를 통해 backend에 도달하는 과정을 학습합니다. **8주·96시간**이며 Linux·Kubernetes Service/EndpointSlice·Envoy 요청 흐름이 선수 지식입니다.

C01–C02와 C-L1에서 환경·외부 주소·첫 route를 확인한 뒤, C03–C05와 C-L2에서 분기·TLS·참조 경계를 다룹니다. C06–C08과 C-L3에서 정책·Hubble·구성 갱신·복구를 학습합니다. 구현체가 지원하는 기능과 Kubernetes에 CRD가 존재하는 사실을 구분합니다.

기본 수료물은 실제 진입 경로의 정상 요청, 부모/참조 연결과 backend 불능 두 종류의 회복, 관측 위치 지도입니다. Cilium Egress Gateway·BGP·Cluster Mesh·GAMMA 심화는 선택 확장입니다. BGP 또는 L2 광고를 기본 과정에서 모두 설치할 필요는 없고, 사용한 노출 방식의 도달성을 입증하면 됩니다.

[설치 조건](../environment.md)과 [공식 Gateway API 지원](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/gateway-api/)을 먼저 확인합니다. 설치 YAML과 자동 runner는 제공하지 않습니다.
