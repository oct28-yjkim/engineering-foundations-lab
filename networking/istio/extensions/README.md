# Istio 확장 — HttpConnectionManager·Lua·xDS와 custom handler

[Istio LAB](../labs.md) · [전체 읽기 순서](../../learning-path.md)

원하는 동작을 어느 층에 넣을지 먼저 결정합니다. **xDS는 프록시 설정의 전달·갱신**, **HTTP handler는 요청/응답의 처리**, **TCP/application protocol 확장은 바이트 스트림 해석**에 관한 문제입니다. HTTP 요청마다 호출할 코드를 추가하려는 경우에는 보통 Lua·Wasm·외부 서비스부터 검토합니다.

## 목적에 따른 선택

| 원하는 것 | 먼저 선택할 경로 | 직접 책임질 것 |
| --- | --- | --- |
| host/path·weight·header·timeout 변경 | 기존 Gateway API / Istio 트래픽 정책 | 지원 범위·정책 충돌·실제 요청 검산 |
| 작은 조건문으로 요청/응답 처리 | Lua; 지원 릴리스의 TrafficExtension 또는 EnvoyFilter | filter 순서·적용 대상·실행 오류 |
| 배포 가능한 재사용 플러그인 | Proxy-Wasm + TrafficExtension/WasmPlugin | SDK/ABI·artifact·config·실패 정책 |
| 별도 서비스에 접근 허용 판단 위임 | ext_authz + AuthorizationPolicy CUSTOM | 인증 입력·허용/거부·외부 서비스 장애 |
| 별도 서비스에서 headers/body/trailers 처리 | ext_proc와 지원하는 연결 방식 | streaming·지연·버퍼·mutation 계약 |
| 직접 서비스 발견·라우트 설정을 공급 | 독립 xDS 서버 + 독립 Envoy부터 | resource 생성·cache·subscription·ACK/NACK·인증 |
| 독자적인 TCP 기반 메시지를 해석 | 앱 proxy/지원 network filter/직접 구현 확장 검토 | framing·parser·backpressure·빌드·호환성 |

EnvoyFilter는 **istiod가 만드는 Envoy 설정을 조정하는 리소스**입니다. 이 YAML에 새 이름을 썼다고 Envoy 바이너리에 없는 native filter가 생기는 것은 아닙니다. 또한 go-control-plane callback 코드를 Istio YAML에 넣어 istiod의 실행 로직으로 등록하는 방식은 이 과정에서 제공하지 않습니다. [EnvoyFilter](https://istio.io/latest/docs/reference/config/networking/envoy-filter/), [go-control-plane 범위](https://github.com/envoyproxy/go-control-plane).

## 읽고 실습하는 순서

| 순서 | 문서 | 확인할 결과 |
| --- | --- | --- |
| X00 | [HttpConnectionManager 구조와 독립 Lua 실습](00-http-connection-manager.md) | network/HTTP filter 구별, 정상·차단·앱 오류 관측 |
| X01 | [xDS 요청·응답과 설정 수락](01-xds.md) | type/version/nonce·ACK/NACK와 사용자 요청 구별 |
| X02 | [Lua handler 구성](02-lua-handlers.md) | backend의 request 표식과 client의 response 표식 |
| X03 | [Wasm과 waypoint 확장](03-wasm-waypoint.md) | artifact·설정·target·filter 순서·실제 경유 |
| X04 | [외부 인증·처리 handler](04-external-handlers.md) | Check RPC와 Process stream·실패 정책 구분 |
| X05 | [직접 xDS 서버와 callback](05-custom-xds-server.md) | 설정 생성과 server callback의 책임 분리 |
| X06 | [검증·진단·원복](06-validation.md) | 배포 단계별 증거·실패 복구·실행 범위 |

X00–X02의 독서와 작은 예제 검토는 기존 E06/I07/I10에 연결합니다. Wasm 빌드, 외부 서버 구현, 독립 xDS 실습은 **추가 12–24시간의 선택 예산**이며 기존 기본 28주·336시간에 자동 합산하지 않습니다.

## 제공 범위와 버전

설명 7편과 [설정·코드 예시](examples/README.md)를 제공합니다. 독립 Envoy용 HCM 설정·Lua handler·로컬 echo 앱은 포함합니다. Kubernetes echo/client·인증 서버·processor·Wasm 바이너리·독립 xDS 실행 환경은 직접 준비합니다. 이번 작성에서 클러스터 설치·정책 적용·제품 실행은 하지 않았습니다.

2026-12-06에 확인한 Istio latest 문서는 1.32 계열이며 TrafficExtension의 Lua/Wasm과 waypoint 예제를 안내합니다. 이 기능은 공식 예제에서 Alpha로 표시됩니다. 설치한 CRD·control plane·proxy 버전에서 지원되는지 먼저 확인합니다. 기존 WasmPlugin 문서와 EnvoyFilter의 지원도 버전별로 구분합니다. [TrafficExtension](https://istio.io/latest/docs/reference/config/proxy_extensions/traffic_extension/), [waypoint 확장](https://istio.io/latest/docs/ambient/usage/extend-waypoint-wasm/).

[다음: HttpConnectionManager](00-http-connection-manager.md)
