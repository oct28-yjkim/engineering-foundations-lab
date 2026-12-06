# 오늘 시작하는 순서

[시작](README.md) · [전체 계획](curriculum.md)

## 문서 순서대로 읽기

각 제품은 **딥다이브 강의(복사해 실행하는 LAB 포함) → 심화 과제(`labs/README.md`)** 순서입니다. 각 페이지 위아래의 이전·다음 링크로 이동합니다. 전체 28주·336시간은 그대로입니다.

| 순서 | 읽을 문서 | 읽은 뒤 할 일 |
| --- | --- | --- |
| 01 | [00 요청 한 번의 여행](basics/00-request-path.md) | curl 종료 코드로 DNS·TCP·TLS·HTTP 실패 구분 |
| 02 | [Kubernetes·Gateway API 기초](basics/01-kubernetes-gateway-api.md) | Service·EndpointSlice·Route 책임 구별 |
| 03 | [신원·mTLS·인가](basics/02-identity-mtls.md) | workload와 사용자 신원, 인증과 권한 구별 |
| 04 | [Request 제어](basics/03-request-control.md) · [Response 제어](basics/04-response-control.md) | 라우팅·rewrite·header·timeout/retry, 응답 처리 구별 |
| 05 | Envoy 강의 [E-01](envoy/lessons/01-static-proxy.md) → [E-02](envoy/lessons/02-routing.md) → [E-03](envoy/lessons/03-timeout-retry.md) → [E-04](envoy/lessons/04-protection.md) → [E-05](envoy/lessons/05-tls-xds.md) | Docker로 Envoy를 띄워 각 강의 LAB 실행 |
| 06 | [Envoy 심화 과제](envoy/labs/README.md) · [주차 계획](envoy/curriculum.md) | E-L1~E-L3를 자기 설정으로 다시 구성 |
| 07 | Cilium 강의 [C-01](cilium-gateway/lessons/01-gateway-api-first-route.md) → [C-02](cilium-gateway/lessons/02-routing-tls.md) → [C-03](cilium-gateway/lessons/03-policy-hubble-troubleshooting.md) | kind + Cilium으로 Gateway·HTTPRoute |
| 08 | [Cilium 심화 과제](cilium-gateway/labs/README.md) · [주차 계획](cilium-gateway/curriculum.md) | C-L1~C-L3 |
| 09 | [Istio in Action 독서 안내](istio/istio-in-action.md) | 책 주제와 현재 버전 차이 확인 |
| 10 | Istio 강의 [I-01](istio/lessons/01-sidecar-traffic.md) → [I-02](istio/lessons/02-traffic-policy.md) → [I-03](istio/lessons/03-security-mtls-authz.md) → [I-04](istio/lessons/04-ambient-ztunnel-waypoint.md) | sidecar → 정책 → 보안 → ambient |
| 11 | [Istio 심화 과제](istio/labs/README.md) · [주차 계획](istio/curriculum.md) | I-L1~I-L4 |
| 12 | [운영 진단](project/operations.md) | 다른 층의 사건 두 개 복구 |
| 13 | [평가](project/assessment.md) | 정상·거부·복구와 미수행 기록 |
| 14 | [비교 프로젝트](project/capstone.md) | 같은 요구·입력으로 구성 선택 설명 |

첫 실행 전에 [환경](environment.md)과 [공통 fixture 계약](reference/lab-contract.md)을 봅니다. Envoy 강의는 리포의 [`envoy/lab/`](envoy/labs/backend.py) 파일(backend.py, env.sh, 설정 YAML)을 그대로 복사해 씁니다.

## HCM·custom handler 선택 경로

E-01 뒤에 [X00 HttpConnectionManager와 독립 Lua](extensions/00-http-connection-manager.md)를 먼저 읽을 수 있습니다. Istio 과제 뒤에는 [확장 목차 X00–X06](extensions/README.md) 순서로 xDS·Lua/EnvoyFilter·Wasm·외부 handler·직접 xDS 서버를 연결하고 운영 진단으로 돌아옵니다. 확장 문서에도 이전·다음 링크가 있습니다. 별도 구현 과제의 선택 예산은 12–24시간이며 기본 28주·336시간에 자동 합산하지 않습니다.

## 1. 요청 경로를 종이에 그린다

[기초 F01](basics/01-kubernetes-gateway-api.md)에서 DNS → TCP → TLS → HTTP → backend를 읽습니다. 예를 들어 인증서 이름 오류는 HTTP 라우팅에 도달하기 전 실패할 수 있습니다. 상태 코드만으로 모든 네트워크 오류를 분류할 수 없는 이유를 적습니다.

## 2. 실행 환경과 비교 대상을 고른다

[환경](environment.md)의 버전 기록을 먼저 채웁니다. 독립 Envoy 실험은 컨테이너 환경으로, Cilium과 Istio 실험은 서로 다른 임시 클러스터로 설계합니다. 클러스터가 없다면 지금은 조사·설계 단계로 표시하고 설치 절차를 작성합니다.

## 3. 작은 정상 요청을 만든다

[공통 fixture 계약](reference/lab-contract.md)에 맞는 v1/v2 응답 서비스를 준비합니다. 처음에는 정상 GET 20건에서 상태·version·request ID를 확인합니다. 프록시를 넣기 전 backend에 직접 요청한 결과를 정답으로 남깁니다.

## 4. 설명 한 묶음과 LAB 하나를 함께 한다

| 목적 | 순서 |
| --- | --- |
| Envoy | [설명·주차별 계획](envoy/curriculum.md) → [E-L1 정상 라우팅](envoy/labs/README.md) → E-L2 보호 → E-L3 TLS·xDS |
| Cilium Gateway API | [설명·주차별 계획](cilium-gateway/curriculum.md) → [C-L1 설치·정상 경로](cilium-gateway/labs/README.md) → C-L2 라우팅·TLS → C-L3 경계·진단 |
| Istio | [책 연결](istio/istio-in-action.md) → [설명·주차별 계획](istio/curriculum.md) → [I-L1 sidecar](istio/labs/README.md) → I-L2 정책 → I-L3 보안 → I-L4 ambient |

각 LAB은 입력과 예상값부터 적습니다. 공식 예제의 출력은 기대값을 이해하기 위한 자료이며 자신의 실행 결과로 복사하지 않습니다.

## 5. 정상 기준선 이후 사건 두 개를 복구한다

[운영 진단](project/operations.md)에서 서로 다른 층의 사건을 고릅니다. route 오타와 route의 다른 오타 두 개보다, route 연결 오류와 endpoint 불능처럼 다른 가설을 구분하는 과제가 좋습니다. 조치 후 처음의 요청 묶음을 그대로 재실행합니다.

## 6. 결과를 평가하고 비교한다

[평가](project/assessment.md)로 기본 LAB을 마친 뒤 [최종 프로젝트](project/capstone.md)로 이동합니다. 같은 클러스터 결합은 공식 호환 조건을 확인한 추가 과제로 남길 수 있습니다.
