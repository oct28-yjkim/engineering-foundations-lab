# 오늘 시작하는 순서

[시작](README.md) · [전체 계획](curriculum.md)

## 문서 순서대로 읽기

처음에는 아래 번호대로 읽고 각 페이지 아래의 **이전·다음** 링크로 이동합니다. 02–04는 새 개념 설명이며 공통 기초와 기존 제품 모듈 안에서 다시 읽습니다. 전체 28주·336시간은 그대로입니다.

| 순서 | 읽을 문서 | 읽은 뒤 할 일 |
| --- | --- | --- |
| 01 | [네트워크·Kubernetes 기초](foundations.md) | DNS·TCP·TLS·HTTP·Service·Route 구별 |
| 02 | [신원·mTLS·인가](lessons/01-identity-mtls.md) | workload와 사용자 신원, 인증과 권한 구별 |
| 03 | [Request 제어](lessons/02-request-control.md) | 라우팅·rewrite·header·timeout/retry 입력표 |
| 04 | [Response 제어](lessons/03-response-control.md) | 응답 header·local reply·body 처리 구별 |
| 05 | [Envoy 설명과 계획](envoy/curriculum.md) | E01 설명부터 시작 |
| 06 | [Envoy LAB](envoy/labs.md) | E01→E-L1, 다음 모듈→연결 LAB을 반복 |
| 07 | [Cilium 설명과 계획](cilium-gateway/curriculum.md) | C01 환경·C02 첫 route 이해 |
| 08 | [Cilium LAB](cilium-gateway/labs.md) | C-L1→C-L2→C-L3, 관련 모듈을 함께 읽기 |
| 09 | [Istio in Action 독서 안내](istio/istio-in-action.md) | 책 주제와 현재 보완 범위 확인 |
| 10 | [Istio 설명과 계획](istio/curriculum.md) | I01부터 sidecar→보안→ambient 순서 |
| 11 | [Istio LAB](istio/labs.md) | I-L1→I-L2→I-L3→I-L4 |
| 12 | [운영 진단](operations.md) | 다른 층의 사건 두 개 복구 |
| 13 | [평가](assessment.md) | 정상·거부·복구와 미수행 기록 |
| 14 | [비교 프로젝트](capstone.md) | 같은 요구·입력으로 구성 선택 설명 |

첫 실행 전에는 [환경](environment.md)과 [공통 fixture 계약](lab-contract.md)을 준비합니다. 05–11에서는 계획 전체를 외운 뒤 실행하지 말고 **모듈 설명 하나 → 연결 LAB → 결과 설명**을 반복합니다. 전용 환경이 없으면 설명을 읽고 예상 표를 작성한 조사 단계로 진행할 수 있습니다.

## HCM·custom handler 선택 경로

05의 E01에서 [X00 HttpConnectionManager와 독립 Lua](istio/extensions/00-http-connection-manager.md)를 먼저 읽을 수 있습니다. 11의 Istio LAB 뒤에는 [확장 목차 X00–X06](istio/extensions/README.md) 순서로 xDS·Lua/EnvoyFilter·Wasm·외부 handler·직접 xDS 서버를 연결하고 12 운영 진단으로 돌아옵니다. 확장 문서에도 이전·다음 링크가 있습니다. 별도 구현 과제의 선택 예산은 12–24시간이며 기본 28주·336시간에 자동 합산하지 않습니다.

## 1. 요청 경로를 종이에 그린다

[기초 F01](foundations.md)에서 DNS → TCP → TLS → HTTP → backend를 읽습니다. 예를 들어 인증서 이름 오류는 HTTP 라우팅에 도달하기 전 실패할 수 있습니다. 상태 코드만으로 모든 네트워크 오류를 분류할 수 없는 이유를 적습니다.

## 2. 실행 환경과 비교 대상을 고른다

[환경](environment.md)의 버전 기록을 먼저 채웁니다. 독립 Envoy 실험은 컨테이너 환경으로, Cilium과 Istio 실험은 서로 다른 임시 클러스터로 설계합니다. 클러스터가 없다면 지금은 조사·설계 단계로 표시하고 설치 절차를 작성합니다.

## 3. 작은 정상 요청을 만든다

[공통 fixture 계약](lab-contract.md)에 맞는 v1/v2 응답 서비스를 준비합니다. 처음에는 정상 GET 20건에서 상태·version·request ID를 확인합니다. 프록시를 넣기 전 backend에 직접 요청한 결과를 정답으로 남깁니다.

## 4. 설명 한 묶음과 LAB 하나를 함께 한다

| 목적 | 순서 |
| --- | --- |
| Envoy | [설명·주차별 계획](envoy/curriculum.md) → [E-L1 정상 라우팅](envoy/labs.md) → E-L2 보호 → E-L3 TLS·xDS |
| Cilium Gateway API | [설명·주차별 계획](cilium-gateway/curriculum.md) → [C-L1 설치·정상 경로](cilium-gateway/labs.md) → C-L2 라우팅·TLS → C-L3 경계·진단 |
| Istio | [책 연결](istio/istio-in-action.md) → [설명·주차별 계획](istio/curriculum.md) → [I-L1 sidecar](istio/labs.md) → I-L2 정책 → I-L3 보안 → I-L4 ambient |

각 LAB은 입력과 예상값부터 적습니다. 공식 예제의 출력은 기대값을 이해하기 위한 자료이며 자신의 실행 결과로 복사하지 않습니다.

## 5. 정상 기준선 이후 사건 두 개를 복구한다

[운영 진단](operations.md)에서 서로 다른 층의 사건을 고릅니다. route 오타와 route의 다른 오타 두 개보다, route 연결 오류와 endpoint 불능처럼 다른 가설을 구분하는 과제가 좋습니다. 조치 후 처음의 요청 묶음을 그대로 재실행합니다.

## 6. 결과를 평가하고 비교한다

[평가](assessment.md)로 기본 LAB을 마친 뒤 [최종 프로젝트](capstone.md)로 이동합니다. 같은 클러스터 결합은 공식 호환 조건을 확인한 추가 과제로 남길 수 있습니다.
