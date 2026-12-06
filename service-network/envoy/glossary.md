# Envoy 용어 사전

[코스 개요](README.md)

강의 첫머리 "쉬운 말로 먼저" 표의 용어를 강의 순서로 모았습니다. 영문이 `—`인 칸은 원래 이름이 영문(제품·설정 이름)인 용어입니다.

## E-01. Envoy 딥다이브 — listener · route · cluster로 요청 한 번 보내기

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Listener | — | IP:포트에서 연결을 받음. 여기선 `127.0.0.1:10000` | [01](lessons/01-static-proxy.md) |
| Filter chain | — | 연결에 차례로 적용하는 처리기 목록 | [01](lessons/01-static-proxy.md) |
| HTTP connection manager (HCM) | — | 바이트를 HTTP 요청으로 해석하고 route를 찾음 | [01](lessons/01-static-proxy.md) |
| Virtual host | — | Host 이름(`shop.local`)별 규칙 묶음 | [01](lessons/01-static-proxy.md) |
| Route | — | "경로 `/`로 오면 `app_v1`로" 같은 규칙 | [01](lessons/01-static-proxy.md) |
| Cluster | — | 이름 하나 + 연결 설정 + endpoint 목록 | [01](lessons/01-static-proxy.md) |
| Endpoint | — | 실제 IP:포트. 여기선 `127.0.0.1:18081` | [01](lessons/01-static-proxy.md) |
| Admin | — | `127.0.0.1:9901`. 설정·상태·통계 조회 | [01](lessons/01-static-proxy.md) |
| Response flag | — | `NR` 맞는 route 없음, `UF` upstream 연결 실패, `-` 정상 | [01](lessons/01-static-proxy.md) |

## E-02. 라우팅 딥다이브 — 가중치 · header 분기 · 경로 바꾸기 · 직접 응답

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| match | — | `prefix`(앞부분), `path`(정확히), `headers`(header 값), `query_parameters` | [02](lessons/02-routing.md) |
| weighted_clusters | — | 요청마다 가중치 비율로 cluster를 뽑음. 카나리 배포에 사용 | [02](lessons/02-routing.md) |
| 헤더 분기 | header-based routing | `x-canary: true`처럼 특정 header가 있는 요청만 다른 곳으로 | [02](lessons/02-routing.md) |
| prefix_rewrite | — | `/api/headers` → `/headers`로 바꿔 backend에 전달 | [02](lessons/02-routing.md) |
| direct_response | — | backend에 안 보내고 Envoy가 바로 응답 | [02](lessons/02-routing.md) |
| request_headers_to_add | — | backend가 받는 요청에 header 추가 | [02](lessons/02-routing.md) |
| response_headers_to_add | — | client가 받는 응답에 header 추가 | [02](lessons/02-routing.md) |

## E-03. timeout · retry 딥다이브 — 기다릴 시간과 다시 시도할 횟수

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| connect_timeout | — | upstream TCP 연결이 맺어질 때까지 (cluster 설정) | [03](lessons/03-timeout-retry.md) |
| route timeout | — | 요청 시작부터 응답 끝까지 전체 예산. 기본 15초, 재시도 포함 | [03](lessons/03-timeout-retry.md) |
| per_try_timeout | — | 한 번 시도에 쓸 시간. 넘으면 그 시도를 끊고 retry | [03](lessons/03-timeout-retry.md) |
| retry_on | — | `5xx`, `gateway-error`(502·503·504), `reset`, `connect-failure` 등 | [03](lessons/03-timeout-retry.md) |
| num_retries | — | 2면 최대 3번(첫 시도 + 2번) | [03](lessons/03-timeout-retry.md) |
| UT | — | upstream 응답 timeout (route timeout) | [03](lessons/03-timeout-retry.md) |
| URX | — | retry를 다 썼는데도 실패 | [03](lessons/03-timeout-retry.md) |
| 호출 증폭 | retry amplification | client 1번 → backend 여러 번. 장애 때 부하를 키움 | [03](lessons/03-timeout-retry.md) |

## E-04. 과부하 보호 딥다이브 — circuit breaker와 outlier detection

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Circuit breaker | — | cluster 전체에 동시 연결·대기·요청·재시도 수 상한 | [04](lessons/04-protection.md) |
| max_connections | — | upstream TCP 연결 최대 수 (HTTP/1.1) | [04](lessons/04-protection.md) |
| max_pending_requests | — | 연결을 기다리는 요청 최대 수 | [04](lessons/04-protection.md) |
| max_requests | — | 진행 중 요청 최대 수 (주로 HTTP/2) | [04](lessons/04-protection.md) |
| max_retries | — | 진행 중인 retry 최대 수. 호출 증폭 방지 | [04](lessons/04-protection.md) |
| UO | — | overflow로 Envoy가 바로 503 | [04](lessons/04-protection.md) |
| Outlier detection | — | 연속 5xx 등으로 특정 endpoint를 일정 시간 분배에서 제외 | [04](lessons/04-protection.md) |
| ejection | — | 제외. `base_ejection_time × 제외 횟수` 동안 | [04](lessons/04-protection.md) |
| max_ejection_percent | — | 전체 중 이 비율 넘게는 빼지 않음 | [04](lessons/04-protection.md) |

## E-05. TLS와 동적 설정(xDS) 딥다이브 — 인증서로 문 잠그고, 재시작 없이 규칙 바꾸기

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Downstream TLS | — | client ↔ Envoy 구간 암호화. `DownstreamTlsContext` | [05](lessons/05-tls-xds.md) |
| Upstream TLS | — | Envoy ↔ backend 구간 암호화. `UpstreamTlsContext` | [05](lessons/05-tls-xds.md) |
| mTLS | — | client도 인증서를 내고 Envoy가 검사 | [05](lessons/05-tls-xds.md) |
| xDS | — | Envoy가 설정을 받는 API 묶음 | [05](lessons/05-tls-xds.md) |
| LDS / RDS / CDS / EDS / SDS | — | Listener / Route / Cluster / Endpoint / Secret(인증서) | [05](lessons/05-tls-xds.md) |
| version_info | — | 어떤 버전을 받아들였는지 표시 | [05](lessons/05-tls-xds.md) |
| ACK / NACK | — | 업데이트 수락 / 거절. 거절해도 이전 설정 유지 | [05](lessons/05-tls-xds.md) |
| 파일 기반 xDS | filesystem-based xDS | 관리 서버 없이 파일 변경을 감시해 반영 | [05](lessons/05-tls-xds.md) |
