# 네트워킹 운영 진단 카드

[학습 순서](learning-path.md) · [공통 입력](lab-contract.md) · [사건 보고서](../foundations/templates/incident-report.md)

정상 기준선을 확보한 뒤 아래 사건을 하나씩 만듭니다. 상태 코드나 dashboard 색상은 원인의 증거 하나일 뿐입니다. 최소 두 가설을 세우고 실제 설정·경로·로그로 가릅니다.

| 사건 | 구분할 가설 | 먼저 수집할 증거 | 제한된 조치와 회복 확인 |
| --- | --- | --- | --- |
| Envoy 404/route 불일치 | 앱 404 / Host·path 불일치 | route config, response details, backend 로그 | Host/route 원복, 정상 20건·없는 경로 재검산 |
| Envoy upstream 실패 | backend 미기동 / 잘못된 endpoint·TLS | cluster 상태·연결 오류·앱 readiness | endpoint 또는 backend 하나 복구, 같은 요청 |
| 지연·retry 증가 | 느린 앱 / 예산·중첩 retry | client 지연·attempt·request ID·timeout 설정 | retry/예산 diff 원복, 정상·실패 분리 측정 |
| Gateway 미연결 | 잘못된 parent / allowedRoutes 제한 | 부모별 condition·reason·observedGeneration | 참조/허용 범위 하나 수정, 허용·거부 모두 확인 |
| Gateway 주소 접근 불가 | 주소 경로 없음 / backend 불능 | 노출 방식·라우팅·Service·EndpointSlice·proxy 로그 | 실제 클라이언트 경로 복구, 내부/외부 각각 검사 |
| cross-namespace 거부 | Route 부착 제한 / backend 참조 제한 | allowedRoutes·ReferenceGrant·ResolvedRefs | 필요한 참조만 허용, 다른 namespace 거부 유지 |
| TLS 오류 | 이름·CA 오류 / Secret·종료 위치 오류 | curl TLS 결과·인증서 메타데이터·listener | 올바른 CA/이름/참조 복구, 검증 유지 |
| Istio 정상 사용자의 거부 | mTLS 실패 / 잘못된 principal·정책 | identity·인증서 상태·AuthorizationPolicy·proxy 로그 | 잘못된 한 값 수정, deny-client는 계속 거부 |
| ambient L7 정책 미적용 | waypoint 미경유 / 잘못된 target | 등록 상태·route·targetRefs·waypoint 로그 | 등록/참조 복구, 경유 증거와 실제 결과 |
| 설정 변경 뒤 효과 없음 | controller 동기화 지연 / 다른 경로 요청 | 리소스 generation·xDS/active config·호출 주소 | 소유 설정 수정, 수락과 요청을 별도 검산 |

HCM/Lua·Wasm·외부 handler의 미적용·실행 오류·NACK를 구분하는 절차는 [확장 검증·진단 카드](istio/extensions/06-validation.md)를 참고합니다.

## 관측 도구의 범위

| 도구 | 답할 질문 | 이것만으로 답할 수 없는 것 |
| --- | --- | --- |
| kubectl 상태·events | 어떤 선언·참조·endpoint가 존재하나? | 외부 client의 실제 도달성 |
| Envoy admin·access log | 활성 설정·upstream·응답 처리가 무엇인가? | 앱 내부 업무 성공 |
| Cilium/Hubble | 어떤 네트워크 flow·판정이 관측되나? | 암호화 내부의 모든 HTTP 의미 |
| istioctl analyze·proxy-status/config | 선언 문제·proxy 동기화·구성이 어떠한가? | 모든 ambient workload 상태와 실제 요청 성공 |
| ztunnel/waypoint 상태·로그 | ambient 경로·신원·L7 집행이 어디에 있나? | 로그 미수집 구간의 성공/실패 |
| 앱 로그 | 실제 도착과 실행 횟수·version은 무엇인가? | 도착 전 차단된 요청의 원인 |

구체적인 명령과 필드 이름은 설치한 버전의 도움말·문서로 확정합니다. 복구 전 증거와 원복 diff를 남기고 [평가](assessment.md)에서 정상/거부/미수행을 함께 판정합니다.

---

[이전: Istio LAB](istio/labs.md) · [전체 읽기 순서](learning-path.md) · [다음: 평가](assessment.md)
