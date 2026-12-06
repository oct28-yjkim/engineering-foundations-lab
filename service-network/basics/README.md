# 공통 기초 — 제품 없이도 성립하는 요청 경로 개념

[전체 지도](../../STUDY_GUIDE.md) › [서비스 네트워킹](../README.md) › 공통 기초

Envoy·Cilium·Istio 어느 것을 쓰든 똑같이 필요한 개념입니다. 00은 직접 실행하는 LAB이고, 01~04는 뒤의 제품 강의에서 다시 확인할 개념을 정리합니다. **2주.**

| 강의 | 배우는 것 | 실행 |
| --- | --- | --- |
| [00 요청 한 번의 여행](00-request-path.md) | DNS·TCP·TLS·HTTP 단계별 실패, SNI와 Host | python3·openssl·curl LAB (실측) |
| [01 Kubernetes와 Gateway API](01-kubernetes-gateway-api.md) | Pod·Service·EndpointSlice, GatewayClass·Gateway·Route 책임 | 조회 명령 |
| [02 신원·mTLS·인가](02-identity-mtls.md) | 사용자 신원과 workload 신원, 인증과 인가 | 개념 |
| [03 Request 제어](03-request-control.md) | 라우팅·rewrite·header·timeout·retry | 개념 |
| [04 Response 제어](04-response-control.md) | 응답 header·직접 응답·body 처리 | 개념 |

다음: [Envoy](../envoy/README.md)
