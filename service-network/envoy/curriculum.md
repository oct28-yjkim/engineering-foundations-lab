# Envoy 6주 커리큘럼

[시작](README.md) · [실습](labs/README.md) · [공통 계약](../reference/lab-contract.md)

> 딥다이브 강의: [E-01 정적 프록시](lessons/01-static-proxy.md) · [E-02 라우팅](lessons/02-routing.md) · [E-03 timeout·retry](lessons/03-timeout-retry.md) · [E-04 과부하 보호](lessons/04-protection.md) · [E-05 TLS·동적 설정](lessons/05-tls-xds.md) — 아래 주차 표의 E01~E06은 이 강의들을 순서대로 묶은 계획입니다.

## 먼저 이해할 구조

listener가 연결을 받고 filter chain이 프로토콜을 처리합니다. HTTP connection manager는 HTTP 요청을 해석하고 virtual host와 route를 찾습니다. 선택된 route는 upstream cluster를 가리키고 cluster의 endpoint로 요청합니다. 이 연결을 설정 파일과 실제 응답으로 함께 설명합니다. host/:authority와 route 매칭 순서는 [공식 라우팅 문서](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/route_matching)를 읽습니다.

| 모듈·주차 | 학습 목표 | 읽기·핵심 개념 | 실습·장애 과제 | 완료 증거 |
| --- | --- | --- | --- | --- |
| E01 / 1 | 정적 프록시를 구성한다 | listener, HCM, virtual host, route, cluster, endpoint | E-L1: v1로 정상 라우팅 후 Host/path 불일치 | 설정 관계도, 정상/불일치 응답과 로그 |
| E02 / 2 | 분배와 연결을 구별한다 | weighted cluster, endpoint LB, HTTP/1.1·HTTP/2 연결 재사용 | v1/v2 90:10 요청 분배, endpoint 하나 중지 | 표본 수·version 건수·실패, 연결/요청 차이 |
| E03 / 3 | 시간·retry 예산을 설계한다 | connect timeout, request/per-try timeout, retry 조건·횟수 | E-L2: /delay/2000, /fail, retry 껐을 때와 비교 | client 요청 수·upstream attempts·총 지연 |
| E04 / 4 | 과부하와 불량 endpoint를 나눈다 | circuit breaking, outlier detection, active health, panic 경계 | 작은 동시성 제한과 한 backend의 503을 별도 실험 | overflow와 ejection의 다른 증거·회복 |
| E05 / 5 | TLS와 관측을 연결한다 | downstream/upstream TLS, SNI·SAN·CA, access log·stats | E-L3: 정상 CA와 잘못된 이름/CA 비교 | TLS 신뢰 표, request ID 상관관계, 로그·지표 사전 |
| E06 / 6 | 동적 설정의 수락을 검산한다 | LDS/RDS/CDS/EDS/SDS, version·nonce, ACK/NACK | 고정 관리 서버 예제로 route 교체 후 유효하지 않은 update | 수락/거절·active config·실제 응답, 원복 |

각 행은 12시간입니다. E04는 [circuit breaking](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/circuit_breaking)과 [outlier detection](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/outlier)을 나누어 읽고, E06은 [xDS 개요](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/operations/dynamic_configuration)를 읽습니다.

## 반드시 구분할 것

connection/request/pending/retry 제한은 각기 다른 자원 경계입니다. outlier detection은 응답이나 연결 실패로 불량 endpoint를 탐지해 분배 대상에서 제외하는 동작입니다. 두 기능을 모두 circuit breaker라는 한 단어로 기록하지 않습니다. active health, 최소 healthy 비율, panic 동작 등은 선택한 버전 설정에 따라 결과를 바꾸므로 작은 클러스터의 예상도 함께 씁니다.

xDS의 설정 수락과 애플리케이션 정상 응답도 다릅니다. ACK가 있어도 backend가 없거나 잘못된 주소를 사용할 수 있습니다. NACK 실험은 정적 파일 오타를 실행해 보는 것과 구별합니다.

## HCM과 handler를 코드로 읽기

E01에서는 [X00 HttpConnectionManager·Lua 실습](../extensions/00-http-connection-manager.md)의 listener → network HCM → HTTP Lua/router 구조를 따라갑니다. E06에서는 [X01 xDS](../extensions/01-xds.md)와 [X05 직접 xDS callback](../extensions/05-custom-xds-server.md)을 연결합니다. Istio로 옮기는 방법은 [X02 EnvoyFilter](../extensions/02-lua-handlers.md)에서 비교합니다.

## 선택 심화

HTTP/2·gRPC stream timeout, ext_authz, local/global rate limit, overload manager, hot restart/drain, Lua/Wasm을 각각 별도 연구로 확장합니다. 외부 rate-limit/auth 서버가 필요한 과제는 서버 구현·실패 시 정책을 추가 준비하며 6주에 자동 포함하지 않습니다.

---

[이전: Response 제어](../basics/04-response-control.md) · [전체 읽기 순서](../learning-path.md) · [다음: Envoy LAB](labs/README.md)
