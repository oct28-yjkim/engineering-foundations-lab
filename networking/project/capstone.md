# 27–28주 비교 프로젝트

[전체 과정](../curriculum.md) · [평가](assessment.md)

## 질문

작은 v1/v2 서비스에 외부 HTTP/TLS 진입, 점진 배포, 제한된 retry, 서비스 신원과 권한이 필요할 때 어떤 구성으로 요구를 충족할 것인가? 각 기술이 맡을 책임과 추가해야 할 구성요소를 설명합니다.

## P01 — 동등 조건 비교, 12시간

동일 앱·입력·버전 응답·request ID·지연/오류를 사용해 독립 Envoy, Cilium Gateway API, Istio ingress+sidecar, ambient+waypoint를 **순차로** 비교합니다. 모든 기능을 모든 구성에서 억지로 동일하게 구현하지 않습니다. 지원 여부와 추가 구성의 필요도 결과입니다.

| 요구 | 비교할 증거 |
| --- | --- |
| 기본 요청·라우팅 | 동일 입력의 status·version·body, 선언과 active config |
| TLS·신원·인가 | 암호화 구간·인증 주체·허용 행렬, 지원하지 않는 경계 |
| 실패 처리 | timeout·retry 시도 수·회복, 기능 지원표 |
| 운영 | proxy 배치 수·설정 소유권·관측 지점·업그레이드 책임 |
| 자원 | 같은 호스트/부하 조건의 CPU·메모리·지연, 반복 횟수·오차 |

호스트/클러스터/암호화/추가 proxy 수가 다르면 성능 우열의 근거로 삼지 않습니다. LB 주소 부여 방식이나 telemetry 수집 비용도 조건에 적습니다.

## P02 — 복구와 선택, 12시간

서로 다른 두 층의 사건을 선택해 재현·진단·회복하고, 다른 사람이 같은 입력을 실행할 수 있는 manifest/config·버전 기록·실습 절차를 제출합니다. 마지막으로 선택안, 이유, 운영 비용, 포기한 요구, 철회 조건을 한 페이지에 정리합니다.

**필수 제출:** 요청 경로도, 비교표, 허용/거부 행렬, 사건 보고서 2개, 설정 diff, 미수행 목록, 정리 목록.

## 선택 확장 — Cilium과 Istio 결합

Cilium CNI/L3–L4와 Istio mesh 정책을 결합할 수 있는지 별도 환경에서 검토합니다. [공식 통합 문서](https://docs.cilium.io/en/stable/network/servicemesh/istio/)에 맞춰 kube-proxy replacement·socketLB·CNI 설정과 traffic interception을 확인합니다. 같은 흐름의 L7 정책 집행 주체를 정하고 암호화로 보이지 않는 정보의 경계를 기록합니다.

Cilium Gateway→Istio workload 경로에서는 ingress caller identity와 workload identity를 구분합니다. STRICT mTLS에 진입할 수 있는 경로인지, waypoint 경유가 필요한지, 다른 ingress 구성이 필요한지부터 확인합니다. 이 결합의 호환성·보안·성능을 기본 28주 문서만으로 검증했다고 주장하지 않습니다.

---

[이전: 평가](assessment.md) · [전체 읽기 순서](../learning-path.md) · [다음: 전체 과정](../README.md)
