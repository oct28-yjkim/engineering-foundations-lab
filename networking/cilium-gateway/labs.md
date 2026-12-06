# Cilium Gateway API 수동·직접 구현 LAB

[계획](curriculum.md) · [환경 관문](../environment.md) · [공통 입력](../lab-contract.md)

> 아래 과제 전에 딥다이브 강의의 LAB을 먼저 실행합니다: [C-01](lessons/01-gateway-api-first-route.md#5-lab) · [C-02](lessons/02-routing-tls.md#5-lab) · [C-03](lessons/03-policy-hubble-troubleshooting.md#5-lab)

공식 Gateway API 예제를 선택한 릴리스로 고정한 뒤 netlab의 v1/v2 fixture에 맞춰 수정합니다. Cilium, Gateway API CRD, 접근 가능한 Gateway 주소를 별도로 준비해야 합니다.

## C-L1 — 정상 진입과 연결 실패

1. [환경 관문](../environment.md)을 통과하고 cilium status 및 backend 직접/Service 요청을 남깁니다.
2. 실제 GatewayClass의 controllerName을 확인하고 Gateway listener 하나, HTTPRoute 하나를 작성합니다. hostname은 netlab.test, backend는 v1으로 정합니다.
3. 실제 주소·포트로 Host를 맞춰 20건을 보냅니다. Gateway/Route 상태와 version·ID 결과를 함께 저장합니다. 외부 진입을 시험할 클라이언트 위치를 명시합니다.
4. parentRefs의 listener sectionName 또는 Gateway 이름 중 하나만 틀리게 바꿉니다. API 저장 성공, Route 부착 상태, 실제 응답의 차이를 기록합니다. 변경을 되돌리고 정상 20건을 확인합니다.
5. 별도 사건에서는 정상 route를 유지하고 backend를 제거해 ready endpoint가 없어지게 합니다. condition만으로 검출되는지, endpoint·proxy 로그가 더 필요한지 확인하고 backend를 복구합니다.

**관측 시작 명령:**

```bash
cilium status
kubectl get gatewayclasses -o yaml
kubectl -n netlab get gateways,httproutes -o yaml
kubectl -n netlab get services,endpointslices,pods -o wide
kubectl -n netlab get events --sort-by=.metadata.creationTimestamp
```

Hubble 연결과 필터는 설치한 CLI 도움말로 확인해 netlab flow를 수집합니다. Cilium/Envoy 로그는 실제 Pod와 container 이름을 조회한 뒤 수집합니다. 로그가 없다는 사실만으로 요청이 없었다고 단정하지 않습니다.

**완료:** 부모 연결 오류와 backend 불능의 구분 증거, 각각의 원복 diff와 동일 입력 회복. port-forward만 시험했다면 외부 도달성은 미수행으로 남깁니다.

## C-L2 — 라우팅·가중치·TLS

정상표를 먼저 작성합니다: /version 기본 요청→v1, 지정 header→v2, 지정하지 않은 hostname/path→예상한 거부 또는 fallback. 경로 중첩을 만들고 우선순위를 해당 버전 API 문서와 실제 결과로 검산합니다. v1/v2 weight 실험은 두 응답을 구분해 건수를 집계합니다.

HTTPS listener와 실습 인증서를 구성하고, 실습 CA를 신뢰한 클라이언트에서 검증합니다. 이름이나 Secret 참조 하나를 잘못 바꿔 TLS/참조 실패를 만들고 되돌립니다. TLS termination과 passthrough는 서로 다른 실험으로 분리합니다. backend TLS는 선택한 구현의 BackendTLSPolicy 지원을 확인한 추가 과제입니다.

**완료:** 요청 표, version 건수·실패 건수, 인증서 검증과 종료 지점. client→gateway HTTPS 성공으로 gateway→backend도 암호화됐다고 보고하지 않습니다.

## C-L3 — namespace·정책·관측

1. Gateway와 Route namespace를 분리하고 allowedRoutes의 허용/거부를 먼저 시험합니다.
2. Route와 backend namespace도 분리하고 ReferenceGrant가 없는 경우와 최소 참조를 허용한 경우를 비교합니다. 두 변경은 동시에 하지 않습니다.
3. 정상 경로를 복구한 뒤 Cilium 정책으로 실습 backend의 특정 트래픽만 거부합니다. 먼저 DNS·제어 통신에 필요한 허용과 Gateway 경유의 실제 identity를 조사합니다.
4. 외부→Gateway와 Gateway→backend를 나누어 Hubble flow, proxy access log, 앱 로그를 수집합니다. 첫 클라이언트 신원과 프록시 이후의 신원이 같은지 관측합니다.
5. 정책만 원복한 후 정상 요청과 여전히 거부되어야 하는 cross-namespace 요청을 재검산합니다.

**완료:** 허용 행렬, policy/route/endpoint 중 원인 층을 가르는 증거, 최소 허용으로 회복한 결과. 분리 클러스터 기본 LAB에서는 Istio mTLS를 넣지 않습니다.

---

[이전: Cilium 계획](curriculum.md) · [전체 읽기 순서](../learning-path.md) · [다음: 책 연결](../istio/istio-in-action.md)
