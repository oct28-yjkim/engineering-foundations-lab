# X01 — xDS는 무엇을 주고받나

사용자는 주문 내역을 요청하고 Envoy는 그 요청을 보낼 경로를 알아야 합니다. Envoy가 실행 중에 경로와 서버 정보를 받아 오는 데 쓰는 API가 xDS입니다.

[이전: HttpConnectionManager](00-http-connection-manager.md) · [다음: Lua handler](02-lua-handlers.md)

## 데이터 요청과 설정 요청

사용자의 GET /orders와 Envoy의 DiscoveryRequest는 목적이 다릅니다. 전자는 앱 응답을 얻고, 후자는 프록시가 사용할 listener·route·cluster 같은 설정을 요청합니다. HTTP handler가 실행될 위치를 정하는 설정도 xDS로 전달될 수 있지만, xDS stream이 매번 사용자의 body를 처리하는 통로는 아닙니다.

**그림 1-1. 논리 구조: 데이터 요청 경로와 xDS 설정 경로**

```mermaid
flowchart LR
    K["Istio API와 서비스 정보"] --> I["istiod"]
    I -->|xDS 설정| E["Envoy"]
    E -->|구독 및 ACK/NACK| I
    C["Client"] -->|HTTP Request| E
    E --> H["Lua/Wasm 또는 외부 handler"]
    H --> A["Application"]
    A -->|HTTP Response| E
    E --> C
```

인증서 Secret 전달은 구성에 따라 별도 SDS 경로와 agent가 관여합니다. 모든 xDS 종류가 반드시 같은 istiod stream 하나로 공급된다고 가정하지 않습니다.

## 어떤 리소스인가

| 이름 | 배우는 설정 | 연결해서 볼 대상 |
| --- | --- | --- |
| LDS | Listener | 주소·포트·filter chain |
| RDS | RouteConfiguration | virtual host·match·목적지 |
| CDS | Cluster | upstream·연결 정책 |
| EDS | ClusterLoadAssignment | endpoint 주소·상태 |
| SDS | Secret | TLS 인증서·신뢰 정보 |
| ECDS | TypedExtensionConfig | 지원하는 extension의 동적 설정 |

각 resource의 실제 사용 여부는 bootstrap/config dump로 확인합니다. LDS/CDS를 받았다고 모든 route·endpoint·secret 준비가 끝난 것은 아닙니다. [공식 xDS 개요](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/operations/dynamic_configuration).

## SotW 메시지를 읽는 법

| 필드 | 질문 |
| --- | --- |
| node | 어느 proxy의 설정 요청인가? |
| type_url | 어떤 종류의 resource인가? |
| resource_names | 어떤 이름의 resource를 구독하는가? |
| version_info | 이 type의 어떤 설정 버전을 알고/수락하는가? |
| response nonce / request response_nonce | 어느 응답에 대한 회신인가? |
| error_detail | resource 검증 거절의 이유가 있는가? |

한 resource type만 보는 단순 예를 생각합니다. v1/n1 응답을 받은 뒤 ACK하고, v2/n2에 잘못된 필드가 있어 error_detail을 담은 NACK를 보낸 다음, 수정한 v3/n3를 받습니다. 이는 설명용 흐름입니다. 실제 NACK가 응답 안의 모든 resource를 전혀 반영하지 않았음을 뜻하지는 않습니다.

ACK는 개별 resource를 유효하다고 판단해 적용하려는 의사이지, 최종 적용·backend 연결·업무 성공의 증거가 아닙니다. NACK 여부는 단순 버전 불일치보다 error_detail로 판별합니다. nonce는 응답 상관관계용이며 workload 신원 증명이 아닙니다. [xDS 프로토콜](https://www.envoyproxy.io/docs/envoy/latest/api-docs/xds_protocol).

## ADS와 Delta를 구별한다

ADS는 여러 resource type을 하나의 gRPC stream에서 다루는 방식입니다. 여러 Envoy 전체가 같은 순간에 전환하는 전역 트랜잭션을 제공한다고 이해하지 않습니다.

SotW는 해당 응답 범위의 상태 집합을, Delta는 resource별 추가·변경·삭제와 구독 변경을 다룹니다. Delta의 ACK/NACK 상관관계와 resource version을 SotW의 version_info 규칙으로 억지로 설명하지 않습니다. 정확한 삭제·wildcard·재연결 의미는 구현한 variant의 명세로 검산합니다. [공식 protocol variants](https://www.envoyproxy.io/docs/envoy/latest/api-docs/xds_protocol).

## Istio에서 확인할 순서

1. istioctl analyze로 선언 문제를 조사합니다.
2. istioctl proxy-status에서 대상 Envoy의 동기화 상태를 봅니다. ztunnel 상태 조회를 이 명령으로 대신하지 않습니다.
3. proxy-config listeners/routes/clusters/endpoints와 실제 config dump에서 기대 설정을 찾습니다.
4. 실제 요청의 version·header·권한·오류를 확인합니다.
5. 원복 후 설정 제거와 원래 요청 결과를 함께 확인합니다.

[Lua LAB](02-lua-handlers.md)은 이 다섯 단계와 요청 handler의 실행을 연결하는 첫 실험입니다.
