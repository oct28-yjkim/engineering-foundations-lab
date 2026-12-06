# 공식 자료와 읽기 순서

[시작](../README.md) · [버전 기록](../environment.md)

열람 기준일: **2026-12-06**. stable/latest 링크는 변경될 수 있습니다. 실행 전 해당 제품의 고정 릴리스 문서·지원표·예제 commit으로 대조합니다. 아래 자료는 개념·구현 동작의 출처이며 기간·평가·실험 입력은 이 과정에서 설계했습니다.

| 단계 | 자료 | 읽을 목적 |
| --- | --- | --- |
| F02·C01–C02 | [Cilium Gateway API 지원](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/gateway-api/) | API·CRD·설치 관문과 구현 지원 |
| C04·C07 | [Cilium GatewayClass 파라미터](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/parameterized-gatewayclass/) | 노출 방식·구현 전용 API 경계 |
| E01–E02 | [Envoy route matching](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/route_matching) | Host와 route 선택 |
| E04 | [Envoy circuit breaking](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/circuit_breaking) | 자원 한도와 관측 |
| E04 | [Envoy outlier detection](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/outlier) | 불량 endpoint 탐지·제외 |
| E06 | [Envoy xDS](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/operations/dynamic_configuration) | 동적 설정 종류·관리 서버 |
| I01–I07 | [Istio in Action 출판사](https://www.manning.com/books/istio-in-action) · [저자 예제](https://github.com/istioinaction/book-source-code) | 책의 주제와 별도 원본 예제 |
| I02 | [Istio Gateway 설치](https://istio.io/latest/docs/setup/additional-setup/gateway/) · [Gateway API](https://istio.io/latest/docs/tasks/traffic-management/ingress/gateway-api/) | 진입 gateway 배치와 API |
| I05–I06 | [Istio 인증 정책](https://istio.io/latest/docs/tasks/security/authentication/authn-policy/) | peer/request 인증과 검증 |
| I08 | [Istio ambient 개요](https://istio.io/latest/docs/ambient/overview/) | ztunnel과 waypoint의 역할 |
| I09 | [waypoint 사용](https://istio.io/latest/docs/ambient/usage/waypoint/) | 등록·L7 기능·경로 |
| I09–I10 | [sidecar→ambient 이동](https://istio.io/latest/docs/ambient/migrate/) | 정책·라우팅·관측의 차이 |
| 선택 결합 | [Cilium–Istio 통합](https://docs.cilium.io/en/stable/network/servicemesh/istio/) | CNI·socket LB·정책·암호화 경계 |

기능 조사 중 미확인 API나 접근할 수 없는 문서가 있으면 지원표에 미확인으로 적습니다. 문서에서 읽은 지원 사실, 설치 성공, 실제 정상 요청, 장애 복구, 성능 측정은 서로 다른 증거입니다.
