# Istio — 책·Sidecar·Ambient를 잇는 10주

[전체 지도](../../STUDY_GUIDE.md) › [서비스 네트워킹](../README.md) › Istio

[통합 과정](../README.md) · [계획](curriculum.md) · [Istio in Action 연결](istio-in-action.md) · [LAB](labs.md)

서비스 간 요청에 신원·트래픽 정책·관측을 부여하고, 어떤 프록시에서 집행되는지 설명합니다. **10주·120시간**이며 Kubernetes Service/ServiceAccount, Envoy 요청 처리, TLS 신뢰가 선수 조건입니다. Cilium 과정 수료나 Cilium 설치는 필수가 아닙니다.

I01–I07은 책의 개념과 sidecar 경로를 연결하고, I08–I09는 현재 ambient·ztunnel·waypoint를 별도로 학습합니다. I10은 업그레이드·복구·인계입니다. 각 모듈에서 책이나 공식 문서를 읽고 작은 LAB을 수행한 뒤 결과를 설명합니다.

기본 수료물은 sidecar 정상 호출, 라우팅/권한의 두 사건 복구, mTLS와 authorization의 별도 검증입니다. 10주 전체 수료에는 ambient L4와 waypoint L7 비교도 포함합니다. 전체 설치 스크립트·완성 환경 manifest·모니터링 스택은 제공하지 않습니다. [HCM·Lua·xDS 확장 과정](extensions/README.md)은 설명 7편과 작은 코드·설정 예시를 별도로 제공합니다.

확장은 **HCM 구조 → xDS의 역할 → Lua request/response hook과 EnvoyFilter → Wasm·waypoint → ext_authz/ext_proc → 직접 xDS callback → 검증·원복** 순서입니다. 직접 구현 과제의 추가 12–24시간은 선택 예산입니다.
