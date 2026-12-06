# 03 — Request: 받아들이고, 바꾸고, 전달하기

[읽는 순서](../learning-path.md)

요청 제어는 client가 보낸 요청을 **받아도 되는지 판단하고, 필요한 속성을 바꾸고, 어느 backend에 어떤 실행 예산으로 보낼지 정하는 것**입니다. HTTP method, hostname, path, header, body는 서로 다른 제어 대상입니다.

## 1. 한 요청에서 물어볼 질문

사용자가 GET https://shop.test/api/orders/123을 보낸다고 가정합니다.

| 질문 | 제어 예시 | 기대할 관측 |
| --- | --- | --- |
| 누가 요청했나? | 인증서/JWT 검증 | 검증한 principal·오류 |
| 이 행동을 허용하나? | caller·method·path 인가 | 허용/거부, backend 도착 여부 |
| 어디로 보낼까? | host/path/header 기반 route, v1/v2 weight | 선택 route·upstream·version |
| backend에 어떻게 보일까? | /api/orders/123 → /orders/123 rewrite | backend가 받은 path |
| 어떤 정보를 전달할까? | request header 추가·설정·삭제 | backend 수신 header |
| 얼마나 기다릴까? | 연결/요청/per-try timeout | client 시간·upstream attempt |
| 얼마나 받아들일까? | rate limit·동시 요청/연결 제한 | 처리·거부·대기·overflow |
| 실패 시 다시 보낼까? | 조건과 횟수가 제한된 retry | 같은 ID의 upstream 시도 수 |

이것은 학습 질문의 순서입니다. 실제 필터·인증·route 평가 순서는 구현과 구성에 따라 확인합니다. Envoy에서는 필터 순서가 결과에 영향을 주며 뒤의 필터가 경로를 바꿀 때 앞의 인가 판정과 일치하는지도 검토합니다. [Envoy HTTP filter](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/http/http_filters).

## 2. Rewrite와 Redirect를 구별한다

**Rewrite**는 proxy가 backend로 보내는 요청의 path/host를 바꿉니다. 브라우저는 원래 URL을 유지할 수 있습니다. 예를 들어 client는 /api/orders/123을 요청하고 backend는 /orders/123을 받습니다.

**Redirect**는 client에게 다른 주소로 가라는 3xx 응답을 보냅니다. client가 따르기로 하면 새 요청이 발생합니다. 301/302/303/307/308 등은 method 보존과 사용 목적이 다르므로 원하는 동작을 고릅니다. Gateway API에서는 같은 rule에 redirect와 rewrite를 함께 넣지 않습니다. [공식 redirect/rewrite 안내](https://gateway-api.sigs.k8s.io/guides/user-guides/http-redirect-rewrite/).

## 3. Request header 제어의 의미

add는 값을 추가하고, set은 원하는 값으로 설정하며, remove는 해당 header를 지웁니다. 다음은 **HTTPRoute rules 항목 안에 들어가는 예시 조각**입니다. 전체 Gateway/Route/backend는 별도로 준비하고 구현 지원을 확인합니다.

```yaml
filters:
- type: RequestHeaderModifier
  requestHeaderModifier:
    set:
    - name: X-Lab-Route
      value: orders
    remove:
    - X-Untrusted-Role
```

이 변경은 backend가 받는 요청에 적용합니다. client가 받는 response header를 바꾸려면 별도 response 동작이 필요합니다. X-Lab-Route는 실습 관측용 표식이며 인증된 사용자 신원으로 사용하지 않습니다. Host, Authorization, X-Forwarded-For 같은 header는 라우팅·인증·주소 신뢰에 영향을 줄 수 있으므로 일반 추적용 header와 구분합니다. [Gateway API header 변경](https://gateway-api.sigs.k8s.io/guides/user-guides/http-header-modifier/).

## 4. Timeout·Retry·Rate limit은 다른 제어다

timeout은 기다리는 시간, retry는 다시 시도할 조건과 횟수, rate limit은 시간당 허용량을 다룹니다. 동시 처리량 한도도 요청률과 다른 자원 경계입니다.

예를 들어 총 요청 예산이 1초라면 각 시도에 800ms를 주고 두 번 모두 끝날 것으로 기대할 수 없습니다. 연결·대기·재시도 backoff도 시간을 사용합니다. 실제 동작은 선택한 API의 의미에 맞춰 확인합니다. client 요청 20건과 backend 실행 40회가 다를 수 있으므로 두 수를 함께 셉니다.

결제 POST처럼 부작용이 있는 요청은 응답을 못 받았어도 서버에서 이미 처리됐을 수 있습니다. 네트워크 retry 설정과 업무 중복 방지 설계를 함께 정해야 합니다. 기본 LAB은 GET으로 시도 수를 먼저 관찰합니다. Istio의 timeout/retry·fault·route 설정은 [VirtualService 문서](https://istio.io/latest/docs/reference/config/networking/virtual-service/)와 실행 모드를 대조합니다.

## 5. 세 제품에서는 어디에 쓰나

| 환경 | 기본 표현 | 별도 준비·지원 확인 |
| --- | --- | --- |
| 독립 Envoy | route, HTTP filter, cluster 설정 | JWT/ext_authz/rate-limit 등 filter와 외부 서비스 |
| Cilium Gateway API | HTTPRoute match·backendRefs·지원 filter | 해당 Cilium·Gateway API 버전의 기능 지원 |
| Istio sidecar | VirtualService·DestinationRule·보안 정책 | 정책 소유권, 적용 workload, 추가 확장 |
| Istio ambient | 지원하는 Gateway API·waypoint·보안 정책 | 실제 waypoint 경유와 targetRefs |

Envoy가 어떤 기능을 제공한다는 사실만으로 Cilium HTTPRoute에서 모든 Envoy 필드를 설정할 수 있는 것은 아닙니다. Istio에서는 controller가 관리하는 proxy를 직접 수정하기보다 소유 API로 설정합니다.

## 6. 직접 확인할 작은 과제

echo 앱에 실제 받은 method/path/X-Lab-Route를 보여주는 /inspect 동작을 직접 준비합니다. 민감한 header·token은 출력하지 않습니다.

1. 수정 없는 요청을 보내 client 입력과 backend 수신값을 기록합니다.
2. header 변경만 적용하고 backend 수신값을 확인합니다.
3. path rewrite만 적용하고 client URL과 backend path를 비교합니다.
4. redirect는 자동 추적을 끄고 첫 3xx·Location을 확인한 뒤 별도로 따라갑니다.
5. 한 설정씩 되돌리고 최초 입력으로 결과를 재검산합니다.

응답 body에 보이는 echo 값과 실제 response header를 같은 것으로 읽지 않습니다. 결과는 [E-L1](../envoy/labs/README.md), [C-L2](../cilium-gateway/labs/README.md), [I-L2](../istio/labs/README.md)의 입력 표에 연결합니다.

---

[이전: 신원·mTLS·인가](02-identity-mtls.md) · [전체 읽기 순서](../learning-path.md) · [다음: Response 제어](04-response-control.md)
