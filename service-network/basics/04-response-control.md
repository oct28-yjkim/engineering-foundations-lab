# 04 — Response: 돌려주는 내용과 실패 처리

[읽는 순서](../learning-path.md)

backend가 만든 응답은 proxy를 거쳐 client로 돌아옵니다. 이때 **header를 바꾸는 것, proxy가 직접 오류 응답을 만드는 것, body를 변환하는 것**을 구분해야 합니다.

## 1. 요청과 응답의 방향

**그림 4-1. 논리 구조: 요청과 응답의 방향**

```mermaid
flowchart LR
    C["Client"] -->|Request| P["Proxy"]
    P -->|변경된 Request| A["Application"]
    A -->|Response| P
    P -->|변경된 Response| C
```

Envoy의 decoder filter는 요청의 headers/body/trailers를, encoder filter는 응답을 처리합니다. 두 방향을 모두 처리하는 필터가 A→B→C로 설정됐다면 일반적인 요청 순서는 A→B→C이고 응답은 C→B→A입니다. 중간 차단과 local reply에서는 실제 실행된 경로도 확인해야 합니다. [Envoy HTTP filters](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/http/http_filters).

## 2. Response header 변경

backend가 반환한 응답에 실습용 X-Lab-Proxy를 설정하고 내부 디버그 header를 제거할 수 있습니다. 다음은 **HTTPRoute rules 안의 예시 조각**이며 전체 설정은 아닙니다.

```yaml
filters:
- type: ResponseHeaderModifier
  responseHeaderModifier:
    set:
    - name: X-Lab-Proxy
      value: netlab
    remove:
    - X-Internal-Debug
```

이 변경은 client가 받는 response header에 관한 것입니다. request body나 backend가 이미 받은 요청을 바꾸지 않습니다. 지원 여부와 다른 중간 proxy의 재추가 여부도 확인합니다. [Gateway API ResponseHeaderModifier](https://gateway-api.sigs.k8s.io/guides/user-guides/http-header-modifier/).

실무에서 검토할 대상에는 보안 header, 캐시 정책, CORS, cookie 등이 있지만 각각 의미가 다릅니다. 예를 들어 Access-Control-Allow-Origin을 넣는 것은 사용자 인증이 아니며, Cache-Control 문자열을 넣는 것만으로 proxy에 응답 캐시가 생기지 않습니다. 해당 HTTP 동작과 실제 client 반응을 함께 시험합니다. [Envoy CORS 동작](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/cors_filter).

## 3. 응답은 누가 만들었나

| 경우 | 생성 주체 | 조사할 증거 |
| --- | --- | --- |
| 앱의 정상 200·업무 오류 | backend 앱 | 앱 로그·body·업무 결과 |
| route 없음·정책 거부·proxy timeout | proxy일 수 있음 | response details·flags·선택 route·앱 도착 여부 |
| 외부 인증/처리 서비스가 거부 | filter 또는 연결된 서비스 | filter 설정·외부 서비스 결과·proxy 로그 |
| 이미 시작한 stream의 연결 오류 | 연결 중단·reset 형태일 수 있음 | headers 전송 시점·stream 종료·client 오류 |

Envoy의 local reply 설정은 **Envoy 자신이 만드는 응답**의 status/header/body 형식을 바꾸는 기능입니다. 모든 backend 500 응답을 자동으로 고치는 일반 body 변환기로 이해하지 않습니다. [Envoy local reply](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/local_reply).

업무 실패를 200으로 바꾸면 client와 관측 시스템이 성공으로 오해할 수 있습니다. 오류 응답을 표준 JSON으로 통일할 때도 원래 실패 의미, status, request ID, 관측 분류를 보존하도록 계약을 정합니다. 이미 client에 응답을 보내기 시작했다면 전체를 새 status/body로 되돌려 보낼 수 있다고 가정하지 않습니다.

## 4. JSON body도 제어할 수 있나

가능한 구성은 있지만 header modifier와는 다른 기능입니다. JSON field 삭제·변환 같은 요구는 애플리케이션이나 적절한 HTTP filter/외부 처리 서비스를 설계해야 합니다. 예를 들어 Envoy ext_proc는 별도 서비스와 통신하며 요청/응답 headers, body, trailers를 다루도록 설정할 수 있습니다. [Envoy external processing](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/ext_proc_filter).

body 처리에는 크기 제한, buffering 또는 streaming, 압축, 지연, processor 장애 시 동작, Content-Length 같은 메타데이터의 정합성을 검토해야 합니다. Cilium Gateway API나 Istio의 기본 route 설정만으로 임의 JSON 마스킹 기능이 자동 제공된다고 설명하지 않습니다.

SSE·gRPC·대용량 다운로드는 작은 JSON 응답과 다른 stream 계약이 있습니다. 특히 gRPC의 HTTP 200만으로 RPC 성공을 판단하지 않고 grpc-status 등 프로토콜 결과를 확인합니다. 이 심화는 별도 fixture를 준비합니다. [gRPC 응답 프로토콜](https://github.com/grpc/grpc/blob/master/doc/PROTOCOL-HTTP2.md).

## 5. 두 방향을 함께 검산한다

직접 만든 echo 앱이 X-Internal-Debug 응답 header와 작은 JSON body를 반환하게 합니다.

| 검사 위치 | 확인할 값 |
| --- | --- |
| client가 보내는 요청 | 원래 method·path·request header |
| backend가 받은 요청 | rewrite와 RequestHeaderModifier 적용값 |
| backend가 만든 응답 | 원래 status·header·body |
| client가 받은 응답 | ResponseHeaderModifier 적용값, status·body 보존 |

request 표식만 넣었을 때 response header에도 표식이 자동 생기는지, response 표식만 넣었을 때 backend 요청까지 바뀌는지 각각 예측합니다. 하나씩 적용·원복하고 네 위치의 차이를 남깁니다. 앱 404와 route 없는 proxy 응답도 따로 만들고 body/header만으로 생성 주체를 확정할 수 있는지 조사합니다.

## 6. 다음에 읽을 것

여기까지는 요청 경로의 공통 설명입니다. 다음 [Envoy E-01](../envoy/lessons/01-static-proxy.md)에서 listener·filter·route·cluster로 실제 구성을 분해하고, 이어서 Cilium Gateway API와 Istio가 이를 어떻게 관리하는지 배웁니다. 기본 개념을 먼저 읽고 해당 모듈에서 실제 결과로 다시 검산합니다.

---

[이전: Request 제어](03-request-control.md) · [전체 읽기 순서](../learning-path.md) · [다음: Envoy E-01 정적 프록시](../envoy/lessons/01-static-proxy.md)
