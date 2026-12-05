# 서비스 네트워킹 — Envoy · Cilium Gateway API · Istio

[전체 지도](../STUDY_GUIDE.md) › 서비스 네트워킹

[전체 학습 지도](../STUDY_GUIDE.md) · [오늘 시작하기](learning-path.md) · [28주 계획](curriculum.md) · [환경](environment.md) · [평가](assessment.md)

요청 하나가 클라이언트에서 애플리케이션까지 가는 경로를 설명하고, 라우팅·보안·실패 처리를 설정한 뒤 실제 요청과 관측으로 검산하는 과정입니다. **공통 2주 + Envoy 6주 + Cilium Gateway API 8주 + Istio 10주 + 비교 프로젝트 2주 = 28주·336시간**입니다. 주 12시간의 계획 예산이며 세 제품을 각각 28주 배우는 과정은 아닙니다. 기존 DB·AI·인프라 학습 기간에 자동 합산하지 않습니다.

## 처음 읽는 순서

[기초](foundations.md) → [01 신원·mTLS·인가](lessons/01-identity-mtls.md) → [02 Request 제어](lessons/02-request-control.md) → [03 Response 제어](lessons/03-response-control.md) → Envoy → Cilium Gateway API → Istio 순서로 읽습니다. [14단계 읽기 목록](learning-path.md)과 각 문서의 이전·다음 링크를 사용합니다. 새 설명은 기존 28주 안에 포함됩니다.

HCM에서 요청·응답 handler를 구성하고 싶다면 [확장 과정 X00–X06](istio/extensions/README.md)을 이어 읽습니다. **HttpConnectionManager → xDS → Lua/EnvoyFilter → Wasm·waypoint → 외부 handler → 직접 xDS 서버 → 검증** 순서입니다.

## 기술의 역할

| 대상 | 배울 책임 | 이 과정의 경계 |
| --- | --- | --- |
| [Envoy](envoy/README.md) | listener → filter → route → cluster → endpoint, upstream 보호, xDS | 독립 프록시부터 학습. Envoy Gateway라는 별도 컨트롤러의 설치 과정은 아님 |
| [Cilium Gateway API](cilium-gateway/README.md) | Kubernetes Gateway API 선언을 Cilium의 네트워크·Envoy 처리 경로로 연결 | 여기서 Cilium Gateway는 Gateway API 구현을 뜻함. 고정 출발지 IP를 위한 Egress Gateway는 선택 확장 |
| [Istio](istio/README.md) | 서비스 간 신원·mTLS·트래픽 정책·관측, sidecar와 ambient 운영 | 《Istio in Action》 주제와 현재 공식 문서를 함께 사용 |
| Kubernetes Gateway API | GatewayClass·Gateway·Route·참조 권한의 공통 계약 | API 명세와 구현체별 지원 범위를 따로 확인 |

Cilium Gateway 경로에서도 Envoy가 L7 처리를 담당합니다. Istio sidecar와 waypoint도 Envoy를 사용하지만 ambient의 ztunnel은 별도의 L4 프록시입니다. 같은 Envoy 기반이어도 배치·제어 주체·보안 신원·정책 API가 같지는 않습니다. [Cilium 구조](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/gateway-api/), [Istio ambient 구조](https://istio.io/latest/docs/ambient/overview/).

```mermaid
flowchart LR
    F[공통 기초 2주] --> E[Envoy 6주]
    E --> C[Cilium Gateway API 8주]
    C --> I[Istio 10주]
    I --> P[비교 프로젝트 2주]
```

## 제공 수준

이번 추가물은 **커리큘럼·개념 설명·공식 자료 읽기 순서·수동/직접 구현 실습 과제·진단 카드·평가표**입니다. 전체 환경을 설치하는 Compose·스크립트·Kubernetes manifest 묶음, 부하 생성기, dashboard는 포함하지 않습니다. 다만 [HCM·Lua 확장 실습](istio/extensions/README.md)에 독립 Envoy 설정·Lua handler·로컬 Python echo와 범위를 제한한 Istio YAML 예시를 제공합니다. 각 LAB에서 공식 예제를 선택한 버전으로 가져와 수정하거나 작은 fixture를 직접 작성합니다. [검증 기록](validation.md)에서 문서 점검과 실제 제품 실행을 구분합니다.

모든 LAB은 **정상 기능 → 원리 → 정상 관측 → 제약 → 사건 → 동일 입력 회복**을 따릅니다. [저장소 공통 규격](../foundations/lab-contract.md)과 [사건 기록 양식](../foundations/templates/incident-report.md)을 사용합니다. 각 제품의 첫 정상 LAB과 사건 두 개를 완료한 뒤 전체 심화 기간을 이어갈 수 있습니다.

## 선택해서 공부하기

- Envoy 자체가 목적이면 공통 F01–F02 → E01–E06, 총 8주.
- Cilium Gateway 운영이 목적이면 공통 기초와 Envoy 관문을 진단한 뒤 C01–C08, 제품 부분 8주.
- Istio와 책 스터디가 목적이면 공통 기초·Envoy 관문을 진단한 뒤 I01–I10, 제품 부분 10주.
- Cilium과 Istio를 같은 클러스터에 결합하는 것은 마지막 선택 확장입니다. 기본 비교는 분리된 클러스터에서 수행합니다.

학습 질문과 출력 계약은 직접 설계했습니다. 자료 기준일은 **2026-12-06**이며 [공식 출처](references.md)의 stable/latest 페이지와 실제 설치 버전을 같은 것으로 간주하지 않습니다.

## 다른 카테고리와의 연결

| 카테고리 | 연결되는 주제 |
| --- | --- |
| [인프라](../infrastructure/README.md) | 클러스터와 네트워크 자원 준비 |
| [비밀·신원 보안](../security/README.md) | mTLS 인증서와 workload 신원 |
| [관측·제품 분석](../observability/README.md) | 요청 경로의 오류·trace |

[전체 카테고리 지도](../STUDY_GUIDE.md#카테고리-지도)
