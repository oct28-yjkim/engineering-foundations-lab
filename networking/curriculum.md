# 28주 통합 커리큘럼

[시작](README.md) · [진입 순서](learning-path.md) · [환경](environment.md) · [평가](assessment.md)

주당 **개념·자료 3h + 실습 6h + 진단·기록 3h = 12h**입니다. 도구 설치와 선수 지식 보충에 추가 시간이 들 수 있습니다. 단계별 제출물을 통과하면 기간을 단축할 수 있고, 미재현 사건은 성공으로 표시하지 않습니다.

| 전체 주차 | 모듈 | 핵심 질문 | 실습·제출물 |
| --- | --- | --- | --- |
| 01 | F01 TCP·HTTP·TLS | 연결 성공과 HTTP 성공은 어떻게 다른가? | [기초](basics/foundations.md): DNS/연결/TLS/HTTP 실패를 서로 다른 증거로 분류 |
| 02 | F02 Kubernetes·Gateway API | Service endpoint와 Route 연결은 누가 관리하나? | [기초](basics/foundations.md): API 관계도, Service/EndpointSlice 기준선 |
| 03–08 | E01–E06 Envoy | 요청을 처리하는 프록시를 어떻게 설명하고 보호하나? | [6주 세부 계획](envoy/curriculum.md), 정상 라우팅·시간 예산·xDS·사건 2개 |
| 09–16 | C01–C08 Cilium Gateway API | 선언한 경로가 실제 네트워크에서 동작하는가? | [8주 세부 계획](cilium-gateway/curriculum.md), route 상태·TLS·Hubble·사건 2개 |
| 17–26 | I01–I10 Istio | 서비스 신원과 트래픽 정책을 어디에서 집행하나? | [10주 세부 계획](istio/curriculum.md), sidecar·mTLS·ambient 비교·사건 2개 |
| 27 | P01 동등 조건 비교 | 같은 요구를 각 구성에서 어떻게 충족하나? | [프로젝트](capstone.md): 공통 입력·설정·결과·비용 표 |
| 28 | P02 복구·설계 발표 | 어떤 구성을 채택하고 무엇을 포기하나? | [프로젝트](capstone.md): 복구 재현, 의사결정 기록, 미검증 범위 |

## 단계별 진입 관문

| 다음 단계 | 확인할 능력 |
| --- | --- |
| Envoy | DNS/포트/Host/SNI 구별, curl로 상태 코드·응답 본문·지연 수집 |
| Cilium Gateway API | Envoy listener/route/cluster 연결, Kubernetes Pod·Service·EndpointSlice 설명 |
| Istio | proxy와 control plane 구별, 인증서 신뢰·라우팅·retry 예산 설명 |
| 비교 프로젝트 | 각 제품 정상 요청 묶음과 서로 다른 사건 두 개의 회복 증거 |

Cilium을 배우지 않고 Istio부터 시작해도 됩니다. 그때의 선수 조건은 Cilium 설치 경험이 아니라 위 네트워크·프록시 관문입니다. BGP·Cluster Mesh·VM 편입·다중 클러스터·Wasm·Envoy Gateway·Cilium Egress Gateway는 기본 28주에 포함하지 않는 선택 확장입니다.
