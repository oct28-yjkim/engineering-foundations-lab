# X03 — Wasm과 waypoint 확장

여러 서비스에서 같은 요청 처리 코드를 쓰려면 하나의 모듈로 묶어 버전별로 배포할 수 있습니다. Envoy에서 이 모듈을 실행하기 위한 조건을 확인합니다.

[이전: Lua handler](02-lua-handlers.md) · [다음: 외부 handler](04-external-handlers.md)

## Lua 다음에 Wasm을 선택하는 이유

같은 request/response 동작을 버전이 있는 모듈로 배포하고, 여러 서비스에서 재사용하려면 Proxy-Wasm을 검토합니다. 일반 웹 브라우저용 Wasm 파일이 곧바로 Envoy plugin이 되는 것은 아닙니다. 선택한 SDK의 Proxy-Wasm ABI, Envoy runtime, Istio proxy 버전이 맞아야 합니다.

아래는 SDK 공통 **의사 코드**입니다. 실제 callback 이름·반환 enum·header API는 선택한 SDK와 버전에서 가져옵니다.

~~~text
on_configure:
    pluginConfig에서 marker를 읽고 타입/길이를 검증한다
on_request_headers:
    x-netlab-request를 marker로 교체한다
    Continue를 반환한다
on_response_headers:
    x-netlab-response를 marker로 교체한다
    Continue를 반환한다
~~~

먼저 Lua와 같은 결과를 만들고, 그 뒤 body 처리나 외부 호출을 추가합니다. 전역 카운터를 모든 worker·파드가 공유한다고 가정하지 않습니다.

## 배포할 artifact와 적용 설정

1. SDK·compiler·target·ABI를 고정하고 최소 header plugin을 빌드합니다.
2. 모듈 검사와 단위 실험을 거쳐 OCI 등 지원 저장 위치에 게시하고 digest를 기록합니다.
3. 설치 버전에서 지원하는 TrafficExtension 또는 WasmPlugin을 선택합니다.
4. target/selector, URL, digest, pluginConfig, phase/priority, 실패 정책을 명시합니다.
5. artifact fetch, VM/plugin 초기화, 활성 filter 순서, 실제 요청을 각각 검사합니다.
6. v2 변경을 좁은 대상에 적용하고 v1 artifact+config로 돌아갑니다.

현재 공식 TrafficExtension은 Lua 또는 Wasm 중 하나를 지정하며, WasmPlugin 문서도 별도로 존재합니다. 두 리소스를 같은 대상에 중복 적용하지 않습니다. WasmPlugin의 AUTHN/AUTHZ phase와 failStrategy는 인증 실패 동작에 영향을 주므로 header 표식 plugin의 선택을 인증 plugin에 그대로 복사하지 않습니다. [TrafficExtension API](https://istio.io/latest/docs/reference/config/proxy_extensions/traffic_extension/), [WasmPlugin API](https://istio.io/latest/docs/reference/config/proxy_extensions/wasm-plugin/).

다음은 필드 위치를 읽기 위한 **템플릿**입니다. 실제 artifact를 제공하는 예시가 아니므로 그대로 적용하지 않습니다.

~~~yaml
apiVersion: extensions.istio.io/v1alpha1
kind: TrafficExtension
metadata:
  name: netlab-wasm-marker
  namespace: netlab
spec:
  targetRefs:
  - group: ""
    kind: Service
    name: echo
  wasm:
    url: oci://REGISTRY/TEAM/MODULE:VERSION
    sha256: REPLACE_WITH_64_HEX_DIGEST
    pluginConfig:
      marker: wasm-v1
~~~

이 target은 waypoint용 Service 대상입니다. sidecar를 대상으로 하는 경우 지원 API의 selector 방식과 대상 workload를 따로 결정합니다. 코드의 marker 입력 이름은 직접 구현한 pluginConfig 계약과 일치해야 합니다.

## waypoint에서는 경로 확인이 먼저다

ztunnel은 HCM/Lua가 실행되는 HTTP 프록시가 아닙니다. 이 실습의 L7 handler는 실제로 경유하는 waypoint Envoy에 구성합니다. waypoint 파드가 있다는 사실과 요청이 waypoint를 통과했다는 사실을 구별합니다.

2026-12-06에 열람한 latest 문서는 1.32 계열의 TrafficExtension Lua/Wasm waypoint 예제를 안내하며 **Alpha**로 표시합니다. 운영 환경의 설치 버전과 동일하다고 가정하지 않습니다. [waypoint Lua](https://istio.io/latest/docs/ambient/usage/extend-waypoint-lua/), [waypoint Wasm](https://istio.io/latest/docs/ambient/usage/extend-waypoint-wasm/).

~~~bash
[ -n "$NETLAB_CONTEXT" ] || { echo "실습 context를 지정하세요"; exit 1; }
istioctl --context "$NETLAB_CONTEXT" version
kubectl --context "$NETLAB_CONTEXT" api-resources --api-group=extensions.istio.io
kubectl --context "$NETLAB_CONTEXT" explain trafficextension.spec
~~~

TrafficExtension이 없거나 설치한 control plane/proxy가 지원하지 않으면 이 예제를 적용하지 않습니다. 해당 릴리스의 공식 확장 방식으로 별도 과제를 만들거나 sidecar Lua 실습까지만 수행합니다. 새 CRD 파일만 추가한다고 오래된 istiod에 구현이 생기는 것은 아닙니다.

## Lua로 waypoint 적용 위치를 먼저 확인한다

[waypoint Lua YAML](examples/lua-waypoint-trafficextension.yaml)은 netlab의 echo Service를 targetRefs로 지정합니다. 기존 [I-L4](../istio/labs/README.md)에서 ambient 등록과 waypoint 경유를 확인한 별도 환경을 사용합니다. selector를 복사하는 예제가 아닙니다.

1. sidecar Lua 예제가 적용되지 않은 환경에서 정상 요청을 기록합니다.
2. echo Service를 처리하는 waypoint와 실제 client 경로를 확인합니다.
3. server dry-run과 analyze 후 이 파일 하나만 적용합니다.
4. waypoint 활성 설정과 로그, backend의 request 표식, client의 response 표식을 비교합니다.
5. 적용한 파일 하나만 삭제하고 표식 소멸과 기존 정상 요청을 확인합니다.

~~~bash
kubectl --context "$NETLAB_CONTEXT" apply --dry-run=server -f service-network/extensions/examples/lua-waypoint-trafficextension.yaml
istioctl --context "$NETLAB_CONTEXT" analyze -n netlab -f service-network/extensions/examples/lua-waypoint-trafficextension.yaml
kubectl --context "$NETLAB_CONTEXT" apply -f service-network/extensions/examples/lua-waypoint-trafficextension.yaml
~~~

중간 검증에서 예상 표식은 waypoint-lua-v1입니다. 지원 여부, 경유 여부, handler 실행 여부를 각각 기록한 뒤 원복합니다.

~~~bash
kubectl --context "$NETLAB_CONTEXT" delete -f service-network/extensions/examples/lua-waypoint-trafficextension.yaml
~~~
