# 01. Kubernetes와 Gateway API — 누가 무엇을 관리하나

앱이 실행 중인데 외부에서 접속할 수 없다면 요청이 멈춘 구간부터 찾습니다. Kubernetes에서 외부 연결과 앱까지의 경로를 각각 누가 설정하는지 확인합니다.

[학습 순서](../learning-path.md) · [실습 계약](../reference/lab-contract.md)

## F01 — 요청 실패를 층별로 읽기

> 실습은 [00 요청 한 번의 여행](00-request-path.md)의 LAB으로 바로 할 수 있습니다(로컬 HTTP/HTTPS 서버, 실습 CA, curl 종료 코드 표 포함).

클라이언트는 이름을 IP로 찾고 연결을 맺은 뒤, HTTPS이면 TLS 협상을 하고 HTTP 요청을 보냅니다. SNI는 TLS 단계의 서버 이름이고 Host 또는 :authority는 HTTP 라우팅 입력입니다. DNS 해석을 우회하더라도 인증서 검증용 이름과 HTTP 호스트가 저절로 원하는 값이 되지는 않습니다.

**수동/직접 구현 과제:** 소유한 로컬 HTTP/HTTPS 서버를 하나 준비합니다. 정상 요청을 저장한 뒤 잘못된 이름, 닫힌 포트, 신뢰하지 않는 인증서, 없는 HTTP 경로를 한 번에 하나씩 시험합니다. 각 결과에 DNS 오류·연결 거절/timeout·TLS 오류·HTTP 응답 중 무엇이 존재하는지 표시합니다. HTTPS는 실습 CA를 지정하고 검증을 유지합니다.

제출물: 요청 URL/Host/SNI/주소/포트 표, curl 종료 코드와 HTTP 상태의 차이, 정상 요청 20건, 오류별 관측 하나씩. 연결 timeout과 upstream 처리 timeout을 구별해 설명하면 통과입니다.

## F02 — Kubernetes와 Gateway API의 책임

파드는 요청을 처리하는 workload이고 Service는 선택된 backend에 접근할 이름과 주소를 제공합니다. EndpointSlice에서 실제 대상으로 사용할 주소·포트·ready 상태를 확인합니다. Gateway API에서는 인프라 담당자가 GatewayClass와 Gateway를, 앱 담당자가 Route를 관리하는 식으로 책임을 나눕니다. 컨트롤러는 선언을 읽고 실제 프록시/네트워크 설정을 조정합니다.

**수동 과제:** 아래 조회 결과에서 앱의 Service와 EndpointSlice를 연결하고, GatewayClass → Gateway → HTTPRoute → Service의 참조를 도식화합니다. 조회 명령은 현재 선택한 실습 context에만 사용합니다.

```bash
kubectl config current-context
kubectl get nodes -o wide
kubectl -n netlab get pods,services,endpointslices
kubectl get gatewayclasses
kubectl -n netlab get gateways,httproutes -o yaml
```

Gateway 리소스를 저장했다는 것은 외부에서 요청이 성공한다는 뜻이 아닙니다. 부모 연결, 참조 해석, listener와 실제 주소를 각각 확인합니다. condition의 type/status/reason과 observedGeneration을 metadata.generation과 함께 읽습니다. Route 상태는 부모별로 볼 필요가 있습니다.

제출물: 정상 backend 직접 요청, Service 요청, Gateway 요청 세 결과; 각 경로에 필요한 구성요소; API 상태와 요청 결과가 어긋나는 가설 두 개. API 개념은 [Istio의 Gateway API 안내](https://istio.io/latest/docs/tasks/traffic-management/ingress/gateway-api/)와 [Cilium 구현 안내](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/gateway-api/)를 교차 확인합니다.

---

[이전: 00 요청 한 번의 여행](00-request-path.md) · [전체 읽기 순서](../learning-path.md) · [다음: 신원·mTLS·인가](02-identity-mtls.md)
