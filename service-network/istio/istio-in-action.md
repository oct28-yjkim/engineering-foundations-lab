# 《Istio in Action》 읽기와 현재 실습 연결

[Istio 시작](README.md) · [10주 계획](curriculum.md) · [심화 과제](labs/README.md)

Christian E. Posta·Rinor Maloku, 《Istio in Action》(Manning, 2022). [출판사 소개](https://www.manning.com/books/istio-in-action) · [저자 예제 저장소](https://github.com/istioinaction/book-source-code). 책은 Istio 1.13 무렵 sidecar 모드를 기준으로 쓰였고, 이 과정은 Istio 1.32.1에서 실행합니다. 아래 장 번호와 제목은 영문판 기준입니다.

## 1. 책의 장 → 이 과정의 강의·과제

| 장 | 주제 | 같이 볼 강의·과제 | 주차 |
| --- | --- | --- | --- |
| 1 Introducing Istio service mesh | 서비스 메시가 푸는 문제 | [I-01](lessons/01-sidecar-traffic.md) 1~2절 | I01 |
| 2 First steps with Istio | 설치, sidecar 주입, 첫 라우팅 | [I-01 LAB 1-0~1-3](lessons/01-sidecar-traffic.md#5-lab) | I01 |
| 3 Istio's data plane: Envoy proxy | listener·route·cluster, admin | [Envoy E-01](../envoy/lessons/01-static-proxy.md), [I-01 LAB 1-4](lessons/01-sidecar-traffic.md#5-lab) | I02 |
| 4 Istio gateways | 클러스터 밖에서 들어오기 | [I-01 LAB 1-5](lessons/01-sidecar-traffic.md#5-lab)(Gateway API), [I-L1](labs/README.md#i-l1--mesh-전후와-진입) | I02 |
| 5 Traffic control | 가중치·header 라우팅, 미러링 | [I-02 LAB 2-1·2-6](lessons/02-traffic-policy.md#5-lab), [I-L2 2-A](labs/README.md#i-l2--분배와-실패-처리) | I03 |
| 6 Resilience | timeout·retry·circuit breaking·outlier | [I-02 LAB 2-3~2-5](lessons/02-traffic-policy.md#5-lab), [Envoy E-03·E-04](../envoy/lessons/03-timeout-retry.md) | I04 |
| 7 Observability: metrics | 표준 메트릭, Telemetry | [I-02](lessons/02-traffic-policy.md) access log 설정 | I04 |
| 8 Observability: Grafana·Jaeger·Kiali | 시각화 도구 | 선택(이 과정은 access log와 `istioctl` 중심) | — |
| 9 Securing microservice communication | mTLS, 인증, 인가 | [I-03](lessons/03-security-mtls-authz.md), [I-L3](labs/README.md#i-l3--보안) | I06~I07 |
| 10 Troubleshooting the data plane | proxy-status, proxy-config, 로그 | [운영 진단](../project/operations.md) Istio 행, 각 강의 7절 | I10 |
| 11 Performance-tuning the control plane | Sidecar 리소스, discovery 범위 | 선택 | — |
| 12 Scaling Istio in your organization | 다중 클러스터 | 선택 확장 | — |
| 13 Virtual machine workloads | VM 편입 | 선택 확장 | — |
| 14 Extending Istio on the request path | EnvoyFilter·Lua·Wasm | [프록시 확장 X02~X04](../extensions/README.md) | 선택 |

## 2. 책 이후 바뀐 점

| 책의 내용 | 지금(1.32) | 실습에서 할 일 |
| --- | --- | --- |
| sidecar 모드만 있음 | **ambient 모드**(ztunnel L4 + waypoint L7)가 정식 기능 | [I-04](lessons/04-ambient-ztunnel-waypoint.md)에서 따로 실습 |
| 진입은 Istio `Gateway` + `VirtualService` | Kubernetes **Gateway API**(`Gateway`·`HTTPRoute`)가 권장 경로 | I-01 LAB 1-5, I-02 LAB 2-6에서 Gateway API로 작성 |
| `networking.istio.io/v1beta1`, `security.istio.io/v1beta1` | `v1` API | 책 YAML의 apiVersion을 `v1`로 바꿔서 적용 |
| `istio-ingressgateway` 설치가 기본 | Gateway API를 쓰면 Gateway마다 배포가 자동 생성 | `kubectl get deploy -n netlab`으로 `hello-gw-istio` 확인 |
| sidecar는 일반 컨테이너 | Kubernetes native sidecar(initContainer)로 들어갈 수 있음 | I-01 LAB 1-2에서 컨테이너 목록 확인 |
| Lua·Wasm은 EnvoyFilter·WasmPlugin | `TrafficExtension`(Alpha)도 추가 | [X02·X03](../extensions/README.md) |
| Kiali·Jaeger 함께 설치 예제 | addon은 samples에 남아 있음 | 필요하면 `istio-1.32.1/samples/addons/`에서 설치 |

## 3. 읽는 방법

| 순서 | 할 일 |
| --- | --- |
| 1 | 장을 읽고 "이 장이 푸는 문제"를 한 문장으로 적기 |
| 2 | 같은 주차의 강의 LAB을 1.32.1에서 실행 |
| 3 | 책 예제를 쓰고 싶으면 위 2절 표대로 apiVersion·진입 방식을 바꿔 적용하고 `istioctl analyze -A`로 검사 |
| 4 | 책의 설명, 지금 결과, 차이를 표 세 칸으로 기록 |

---

[← Cilium 심화 과제](../cilium-gateway/labs/README.md) · [학습 순서](../learning-path.md) · [다음: I-01 Sidecar →](lessons/01-sidecar-traffic.md)
