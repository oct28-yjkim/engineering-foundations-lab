# Istio 10주 커리큘럼

[시작](README.md) · [책 연결](istio-in-action.md) · [LAB](labs.md)

> 딥다이브 강의: [I-01 Sidecar](lessons/01-sidecar-traffic.md) · [I-02 트래픽 정책](lessons/02-traffic-policy.md) · [I-03 mTLS·인가](lessons/03-security-mtls-authz.md) · [I-04 Ambient](lessons/04-ambient-ztunnel-waypoint.md) — 개념과 복사해 실행하는 LAB은 여기서 먼저 익힙니다.

## 먼저 이해할 구조

istiod가 서비스·정책을 보고 프록시에 구성을 전달합니다. sidecar에서는 workload 옆의 Envoy를, ambient에서는 노드의 ztunnel과 선택한 waypoint를 관측합니다. 외부 진입 gateway와 서비스 간 mesh 경로도 별도로 그립니다. 같은 HTTP 403이어도 어떤 정책과 프록시가 거부했는지 찾아야 합니다.

| 모듈·주차 | 목표·개념 | 실습·장애 과제 | 완료 증거 |
| --- | --- | --- | --- |
| I01 / 1 | mesh 목적·istiod·Envoy·injection·서비스 발견 | I-L1: mesh 전/후 요청, container·proxy 확인 | 배치도, 실제 sidecar 유무, 동일 응답 |
| I02 / 2 | ingress/egress, 두 Gateway API 그룹, VirtualService | 외부 진입 route; egress와 ServiceEntry는 별도 조사 | GVK·관리 주체·진입 경로·외부 서비스 모델 |
| I03 / 3 | version·subset·weight·header, DestinationRule | I-L2: v1/v2 분기·canary·원복 | 요청별 version 표·표본·실패 건수 |
| I04 / 4 | timeout/retry·connection pool·outlier·fault injection | I-L2: backend 지연/오류와 프록시 fault를 별도 시험 | 시도 수·예산·분배 변화·복구 |
| I05 / 5 | workload identity·인증서·mTLS·PeerAuthentication | I-L3: mesh/비mesh 호출과 STRICT 정책 | 신원·인증서 메타데이터·연결 허용 행렬 |
| I06 / 6 | AuthorizationPolicy·JWT 인증/인가 구별 | I-L3: 허용/거부 ServiceAccount와 method/path | 정상 거부와 설정 실수 구분, 최소 권한 복구 |
| I07 / 7 | metrics·access log·trace·proxy config | request ID와 요청 경로 조사, 상태/설정 불일치 진단 | 단위·관측 창·누락·sampling을 포함한 증거 |
| I08 / 8 | ambient·CNI·ztunnel·HBONE·L4 보안 | I-L4: 별도 ambient 환경에서 신원·L4 호출 검증 | sidecar 없는 배치·등록 상태·보안 결과 |
| I09 / 9 | waypoint·L7 라우팅·targetRefs·정책 귀속 | I-L4: waypoint 전/후 HTTP 정책·관측 비교 | 실제 waypoint 경유 증거와 우회 경로 조사 |
| I10 / 10 | revision·호환성·drain·업그레이드/rollback | disposable 환경에서 revision 전환 또는 상세 리허설 설계 | 변경 전후 API/프록시 버전·복구 계획·수행 여부 |

각 행은 12시간입니다. I10의 설계만 수행했다면 업그레이드 실행 완료로 표시하지 않습니다. tracing backend와 JWT issuer/토큰 fixture는 별도 준비 과제이며 기본 mTLS/ServiceAccount 실습의 선수 조건은 아닙니다.

## 정책 경계

PeerAuthentication의 mTLS 수락 정책과 AuthorizationPolicy의 접근 허용은 따로 검산합니다. JWT 검증 기능을 설정했다는 사실만으로 토큰 없는 요청까지 모두 거부된다고 가정하지 않고, 누락/잘못된/정상 토큰의 기대 결과를 정책과 함께 설계합니다. [인증 정책](https://istio.io/latest/docs/tasks/security/authentication/authn-policy/).

책의 Istio Gateway는 networking.istio.io 그룹이며 Kubernetes Gateway는 gateway.networking.k8s.io 그룹입니다. YAML의 kind 이름만 보고 혼용하지 않습니다. [Gateway API 사용](https://istio.io/latest/docs/tasks/traffic-management/ingress/gateway-api/).

ambient에서 ztunnel은 L4 보안을, waypoint는 선택한 L7 기능을 다룹니다. sidecar 정책을 옮길 때 selector/targetRefs, Service별 backend, inbound 경유 방식, 관측 label 차이를 검토합니다. [ambient 개요](https://istio.io/latest/docs/ambient/overview/), [waypoint](https://istio.io/latest/docs/ambient/usage/waypoint/), [마이그레이션](https://istio.io/latest/docs/ambient/migrate/).

## HCM·xDS·custom handler 연결

[확장 과정 X00–X06](../extensions/README.md)을 I07의 proxy config, I09의 waypoint, I10의 호환성·원복과 연결합니다. X00은 HCM 내부 HTTP filter와 독립 Lua 실습, X02는 같은 동작을 Istio EnvoyFilter로 구성하는 실습입니다. xDS callback과 HTTP callback을 구분하고 외부 인증/처리까지 선택합니다. 상세 구현 12–24시간은 기본 10주에 자동 합산하지 않는 선택 과제입니다.

## 선택 심화

멀티클러스터·멀티네트워크, 외부 CA·인증서 회전, VM 편입, egress 통제, Wasm·EnvoyFilter, 성능 측정을 추가할 수 있습니다. EnvoyFilter는 구현 세부사항과 업그레이드에 민감하므로 기본 정책 학습 후 별도 환경에서 다룹니다. sidecar에서 동작한 확장이 ambient에도 그대로 적용된다고 보지 않습니다.

---

[이전: 책 연결](istio-in-action.md) · [전체 읽기 순서](../learning-path.md) · [다음: Istio LAB](labs.md)
