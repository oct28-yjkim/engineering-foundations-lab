# 서비스 네트워킹 — Envoy · Cilium Gateway API · Istio

[전체 지도](../STUDY_GUIDE.md) › 서비스 네트워킹

주문 버튼을 누르고 기다리다가 결국 “응답 없음”을 보았습니다. 앱이 늦게 답한 건지, 요청이 앱까지 가지도 못한 건지 이 화면만 봐서는 알 수 없습니다.

[요청 한 번의 여행](basics/00-request-path.md)에서 주소를 찾고 서버에 연결해 응답을 받기까지의 과정을 한 단계씩 끊어 봅니다. 그다음에는 요청을 대신 받아 다른 곳에 전달하는 프로그램인 **프록시**를 [Envoy로 직접 띄워 봅니다](envoy/lessons/01-static-proxy.md).

[전체 학습 지도](../STUDY_GUIDE.md) · [오늘 시작하기](learning-path.md) · [28주 계획](curriculum.md) · [환경](environment.md) · [평가](project/assessment.md)

**공통 2주 + Envoy 6주 + Cilium Gateway API 8주 + Istio 10주 + 비교 프로젝트 2주 = 28주·336시간**입니다.

## 딥다이브 강의 순서

| 순서 | 강의 | 배우는 것 | LAB 실행 환경 |
| --- | --- | --- | --- |
| 00 | [요청 한 번의 여행](basics/00-request-path.md) | DNS·TCP·TLS·HTTP 실패 구분, SNI와 Host | python3·openssl·curl |
| 01–03 | [신원·mTLS·인가](basics/02-identity-mtls.md) · [Request 제어](basics/03-request-control.md) · [Response 제어](basics/04-response-control.md) | 제품과 상관없는 요청·응답 제어 개념 | 읽기 중심 |
| E-01 | [정적 프록시](envoy/lessons/01-static-proxy.md) | listener·HCM·route·cluster, admin, response flag | Docker + Envoy 1.40.2 |
| E-02 | [라우팅](envoy/lessons/02-routing.md) | 가중치 90:10, header 분기, rewrite, 직접 응답 | 〃 |
| E-03 | [timeout·retry](envoy/lessons/03-timeout-retry.md) | 전체·시도별 예산, 호출 증폭 | 〃 |
| E-04 | [과부하 보호](envoy/lessons/04-protection.md) | circuit breaker vs outlier detection | 〃 |
| E-05 | [TLS·동적 설정](envoy/lessons/05-tls-xds.md) | 인증서, 파일 xDS, ACK/NACK | 〃 |
| C-01 | [첫 Gateway와 HTTPRoute](cilium-gateway/lessons/01-gateway-api-first-route.md) | Gateway API 자원과 status | kind + Cilium 1.20 |
| C-02 | [라우팅·TLS](cilium-gateway/lessons/02-routing-tls.md) | HTTPRoute 규칙, HTTPS, ReferenceGrant | 〃 |
| C-03 | [정책·Hubble·문제 해결](cilium-gateway/lessons/03-policy-hubble-troubleshooting.md) | CiliumNetworkPolicy, 흐름 관측 | 〃 |
| I-01 | [Sidecar](istio/lessons/01-sidecar-traffic.md) | istiod·주입·proxy-config | kind + Istio 1.32 |
| I-02 | [트래픽 정책](istio/lessons/02-traffic-policy.md) | VirtualService·DestinationRule, retry·fault | 〃 |
| I-03 | [mTLS·인가](istio/lessons/03-security-mtls-authz.md) | PeerAuthentication·AuthorizationPolicy | 〃 |
| I-04 | [Ambient](istio/lessons/04-ambient-ztunnel-waypoint.md) | ztunnel(L4)·waypoint(L7) | 〃 |
| X00–X06 | [프록시 확장](extensions/README.md) | HCM·Lua·xDS 서버(Envoy 단독) → EnvoyFilter·Wasm·ext_authz(Istio) | 선택 |
| P | [운영 진단](project/operations.md) → [평가](project/assessment.md) → [비교 프로젝트](project/capstone.md) | 세 제품 공통 사건 복구와 비교 | 앞 환경 재사용 |

각 제품 폴더의 `curriculum.md`(주차 계획)와 `labs/README.md`(심화 과제)는 딥다이브 강의를 마친 뒤 이어서 씁니다.

## 폴더 구조

```text
service-network/
├── README.md              코스 소개 (이 문서)
├── learning-path.md       읽는 순서
├── curriculum.md          28주 계획
├── environment.md         실습 환경 준비 (Envoy · Cilium · Istio 트랙)
├── basics/                공통 기초 00~04 — 제품 없이도 성립하는 개념
├── envoy/                 Envoy
│   ├── README.md · curriculum.md
│   ├── lessons/           E-01~E-05 딥다이브 강의
│   └── labs/              README.md(심화 과제) · backend.py · env.sh · 강의별 YAML · xds/
├── cilium-gateway/        Cilium Gateway API
│   ├── README.md · curriculum.md
│   ├── lessons/           C-01~C-03
│   └── labs/              README.md(심화 과제) · env.sh · kind-cilium.yaml
├── istio/                 Istio
│   ├── README.md · curriculum.md · istio-in-action.md
│   ├── lessons/           I-01~I-04
│   └── labs/              README.md(심화 과제) · env.sh · kind-istio.yaml · kind-ambient.yaml
├── extensions/            X00~X06 프록시 확장 (Envoy 단독 → Istio 적용) + examples/
├── project/               운영 진단 · 평가 · 비교 프로젝트
└── reference/             실습 규약 · 공식 출처 · 검증 기록
```

| 폴더 | 판단 기준 |
| --- | --- |
| `basics/` | 특정 제품 없이도 성립하는 개념 |
| `envoy/`, `cilium-gateway/`, `istio/` | 그 제품 하나로 끝나는 강의·과제. 세 폴더 모두 `README → curriculum → lessons/ → labs/`(심화 과제 `labs/README.md`와 실행 파일을 한 폴더에 둠, 다른 코스와 같은 `labs/` 규칙) |
| `extensions/` | Envoy 단독에서 시작해 Istio에 적용하는, 두 제품에 걸친 과정 |
| `project/` | 세 제품을 다 배운 뒤 쓰는 운영·평가·비교 |
| `reference/` | 모든 강의가 참고하는 규약·출처·기록 |

2026-12-06 정리: 공통 강의 `lessons/`·`foundations.md` → `basics/`(번호 00~04로 재정렬), `istio/extensions/` → `extensions/`, 루트에 흩어져 있던 `operations·assessment·capstone` → `project/`, `lab-contract·references·validation` → `reference/`. Istio·Cilium에도 Envoy처럼 실행 파일 폴더(클러스터 설정과 `env.sh`)를 추가했습니다. 이후 2단계 정합성 정리에서 `lab/`·`labs.md`를 다른 코스와 같은 `labs/`(README=심화 과제)로 합쳤습니다.

## 다른 코스와의 경계

서비스 메시·Gateway API·Envoy가 등장하지만 **그 코스의 주제를 위한 부품으로만 쓰는 곳**은 해당 코스에 남깁니다. 이 코스는 원리를 배우는 곳, 아래 코스는 그 원리를 쓰는 곳입니다.

| 코스 | 등장하는 것 | 이 코스에서 먼저 볼 강의 |
| --- | --- | --- |
| [Kubeflow](../ai-mlops/kubeflow/README.md) | Istio(인증 경로·AuthorizationPolicy), Dex | [I-03 mTLS·인가](istio/lessons/03-security-mtls-authz.md) |
| [llm-d](../ai-inference/llm-d/README.md) | Envoy ext_proc, Gateway API Inference Extension(InferencePool) | [E-01](envoy/lessons/01-static-proxy.md), [X04 외부 handler](extensions/04-external-handlers.md) |
| [Supabase 소스 읽기](../platforms/supabase/source-reading.md) | API gateway로 쓰는 Envoy 설정 | [E-02 라우팅](envoy/lessons/02-routing.md) |
| [OpenStack Neutron](../provisioning/openstack/lessons/05-neutron.md) | VM 네트워크(OVN), 보안 그룹 | 다른 층(L2/L3 SDN). 이 코스는 L7 요청 처리 |
| [eBPF](../observability/ebpf/README.md) | 커널 관측 도구 | Cilium 데이터 경로는 [C-03](cilium-gateway/lessons/03-policy-hubble-troubleshooting.md) |

## 기술의 역할

| 대상 | 배울 책임 | 이 과정의 경계 |
| --- | --- | --- |
| [Envoy](envoy/README.md) | listener → filter → route → cluster → endpoint, upstream 보호, xDS | 독립 프록시부터 학습. Envoy Gateway 컨트롤러 설치 과정은 아님 |
| [Cilium Gateway API](cilium-gateway/README.md) | Kubernetes Gateway API 선언을 Cilium의 네트워크·Envoy 처리 경로로 연결 | 고정 출발지 IP용 Egress Gateway는 선택 확장 |
| [Istio](istio/README.md) | 서비스 간 신원·mTLS·트래픽 정책·관측, sidecar와 ambient 운영 | 《Istio in Action》 주제와 현재 공식 문서를 함께 사용 |
| Kubernetes Gateway API | GatewayClass·Gateway·Route·참조 권한의 공통 계약 | 구현체별 지원 범위는 각 제품 강의에서 확인 |

Cilium Gateway 경로에서도 Envoy가 L7 처리를 담당합니다. Istio sidecar와 waypoint도 Envoy를 사용하지만 ambient의 ztunnel은 별도의 L4 프록시입니다. 그래서 Envoy 강의에서 배운 route·cluster·response flag·xDS 읽는 법이 뒤의 두 제품에서 그대로 쓰입니다. [Cilium 구조](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/gateway-api/), [Istio ambient 구조](https://istio.io/latest/docs/ambient/overview/).

**그림 0-1. 논리 구조: 학습 순서와 선택 확장**

```mermaid
flowchart LR
    B["basics 2주"] --> E["Envoy 6주"]
    E --> C["Cilium Gateway API 8주"]
    C --> I["Istio 10주"]
    I --> P["비교 프로젝트 2주"]
    E -.-> X["extensions 선택"]
    I -.-> X
```

## LAB 실행 상태

| 범위 | 상태 |
| --- | --- |
| basics 00, Envoy E-01~E-05 | 2026-12-06 Ubuntu 24.04 + Docker + Envoy 1.40.2에서 강의의 명령을 그대로 실행해 예상 출력을 실측값으로 채움 |
| Istio I-01~I-04 | 강의 YAML 22개를 `istioctl analyze`(1.32.1)로 검사. 클러스터 실행 출력은 공식 문서 형식 |
| Cilium C-01~C-03 | Cilium 1.20.5 / Gateway API v1.6.3 공식 문서 기준. TLS 인증서 LAB만 실측 |

자세한 내용은 [검증 기록](reference/validation.md)에 있습니다.

## 선택해서 공부하기

- Envoy 자체가 목적이면 basics → E-01~E-05 → [Envoy 과제](envoy/labs/README.md), 총 8주.
- Cilium Gateway 운영이 목적이면 basics 00·E-01을 확인한 뒤 C-01~C-03 → [Cilium 과제](cilium-gateway/labs/README.md).
- Istio와 책 스터디가 목적이면 basics 00·E-01·E-05를 확인한 뒤 I-01~I-04 → [Istio 과제](istio/labs/README.md).
- Cilium과 Istio를 같은 클러스터에 결합하는 것은 마지막 선택 확장입니다. 기본 비교는 분리된 클러스터에서 합니다.

## 다른 카테고리와의 연결

| 카테고리 | 연결되는 주제 |
| --- | --- |
| [프로비저닝](../provisioning/README.md) | 클러스터와 네트워크 자원 준비 |
| [비밀 관리](../secrets-management/README.md) | mTLS 인증서와 workload 신원 |
| [관측](../observability/README.md) | 요청 경로의 오류·trace |

[전체 카테고리 지도](../STUDY_GUIDE.md#카테고리-지도)
