# X02 — Lua로 요청·응답 callback 구성하기

요청과 응답에 서로 다른 헤더를 붙이면 각각의 함수가 실행됐는지 확인할 수 있습니다. 요청 헤더는 앱에서, 응답 헤더는 클라이언트에서 확인합니다.

[이전: xDS](01-xds.md) · [다음: Wasm·waypoint](03-wasm-waypoint.md)

## 이번에 만들 동작

요청이 들어오면 x-netlab-request를 lua-v1으로 설정하고, 응답이 나가면 x-netlab-response를 lua-v1으로 설정합니다. 두 함수가 실행되는 방향과 실제 관측 지점을 구별하는 과제입니다.

```lua
function envoy_on_request(handle)
  handle:headers():replace("x-netlab-request", "lua-v1")
end

function envoy_on_response(handle)
  handle:headers():replace("x-netlab-response", "lua-v1")
end
```

Envoy Lua HTTP filter가 이 callback을 실행합니다. 반환값으로 새 YAML을 만드는 함수가 아니며, request callback은 backend 수신 요청에, response callback은 client 수신 응답에 영향을 줍니다. [Lua callback API](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/lua_filter).

## 준비물

- 소유한 임시 sidecar 실습 클러스터, netlab namespace.
- app=echo label을 가진 서버 파드 한 개 이상. HTTP 8080에서 실제 받은 method/path와 x-netlab-request를 응답 body에 보여주는 직접 구현 fixture.
- echo라는 Service의 port 8080 → targetPort 8080, HTTP로 식별되는 port 이름.
- 같은 namespace에서 Service로 호출할 client 파드. 민감한 token/header는 echo하지 않도록 제한.
- istioctl과 control plane/proxy의 버전 기록, 정상 GET 20건, 기존 적용 정책 목록.

앱 포트로 직접 port-forward한 호출은 sidecar 경유 여부가 다를 수 있습니다. 이 과제는 **별도 client→Service→서버 sidecar→앱** 경로에서 확인합니다.

## 1. 대상과 현재 필터를 확인한다

명령은 repository root의 Linux/bash에서 실행합니다. 아래 환경변수는 자신의 실습 context와 실제 파드 이름으로 지정하며 빈 값이면 실행하지 않습니다.

```bash
: "${NETLAB_CONTEXT:?실습 context를 지정하세요}"
: "${ECHO_POD:?app=echo 서버 Pod를 지정하세요}"
: "${CLIENT_POD:?curl이 있는 client Pod를 지정하세요}"

kubectl --context "$NETLAB_CONTEXT" -n netlab get pods -l app=echo
istioctl --context "$NETLAB_CONTEXT" proxy-config listeners "$ECHO_POD" -n netlab -o json
kubectl --context "$NETLAB_CONTEXT" -n netlab exec "$CLIENT_POD" -- curl -sS -i http://echo:8080/inspect
```

서버에 istio-proxy가 실제로 있는지, HTTP listener와 router filter가 있는지 확인합니다. fixture의 /inspect 경로가 없으면 먼저 구현하고 정상값을 확보합니다.

## 2. 범위를 제한한 EnvoyFilter를 검토·적용한다

[예시 YAML](examples/lua-sidecar-envoyfilter.yaml)은 namespace·workload label·inbound context·8080 port를 제한하고 router 앞에 Lua filter를 삽입합니다. root namespace 전체에 적용하는 예시가 아닙니다.

```bash
kubectl --context "$NETLAB_CONTEXT" apply --dry-run=server -f service-network/extensions/examples/lua-sidecar-envoyfilter.yaml
istioctl --context "$NETLAB_CONTEXT" analyze -n netlab -f service-network/extensions/examples/lua-sidecar-envoyfilter.yaml
kubectl --context "$NETLAB_CONTEXT" apply -f service-network/extensions/examples/lua-sidecar-envoyfilter.yaml
istioctl --context "$NETLAB_CONTEXT" proxy-status
istioctl --context "$NETLAB_CONTEXT" proxy-config listeners "$ECHO_POD" -n netlab -o json
```

server dry-run도 API server/webhook을 호출하므로 선택한 실습 context에만 사용합니다. 분석 성공 뒤에도 활성 config에서 Lua 코드·삽입 위치를 확인합니다. 이미 있는 EnvoyFilter와 충돌하면 적용 순서와 소유자를 먼저 정리합니다. [EnvoyFilter의 match/patch](https://istio.io/latest/docs/reference/config/networking/envoy-filter/).

## 3. 방향별 기대값을 확인한다

```bash
kubectl --context "$NETLAB_CONTEXT" -n netlab exec "$CLIENT_POD" -- curl -sS -i -H 'x-netlab-request: client-value' http://echo:8080/inspect
```

| 위치 | 기대 결과 |
| --- | --- |
| backend가 받은 요청 | x-netlab-request: lua-v1 |
| client가 받은 응답 header | x-netlab-response: lua-v1 |
| 응답 status/body의 업무 의미 | 원래 fixture의 정상 결과 유지 |
| 다른 label의 서버 | 이번 patch가 적용되지 않음 |

요청 표식이 응답 body에 echo된 것과 response header를 구분합니다. 표식 header는 인증이나 권한 증명이 아닙니다. 예상은 이 표이고 실제 결과는 본인 로그로 남깁니다.

## 4. 실패를 한 번에 하나씩 만든다

먼저 selector를 존재하지 않는 label로 바꿔 API 저장 성공·실제 미적용을 관찰하고 복원합니다. 다음으로 disposable 환경에서 Lua 오타를 넣어 config 거절 또는 runtime 오류를 조사합니다. 설치 버전과 오류 시점에 따라 결과가 달라지므로 무조건 NACK나 500이라고 가정하지 않습니다.

Lua는 worker별 실행 환경이고 stream handle을 전역 상태로 저장하지 않습니다. 긴 blocking 작업을 넣지 않고 body()를 사용하면 buffering 비용과 크기 상한을 검토합니다. request route를 바꾸거나 route cache를 지우는 코드는 앞서 실행된 인증/인가와의 정합성부터 검토합니다. 이 입문 예시는 header 표식만 다루며 clear_route_cache: false로 header 수정에 따른 자동 route cache 삭제를 끕니다. 다른 경로로 재라우팅할 의도가 있으면 인증/인가 순서까지 다시 설계해야 합니다. [Lua filter 설정](https://www.envoyproxy.io/docs/envoy/latest/api-v3/extensions/filters/http/lua/v3/lua.proto). [Lua 실행 모델](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/lua_filter).

## 5. 이 예시만 제거하고 원복을 확인한다

```bash
kubectl --context "$NETLAB_CONTEXT" delete -f service-network/extensions/examples/lua-sidecar-envoyfilter.yaml
istioctl --context "$NETLAB_CONTEXT" proxy-config listeners "$ECHO_POD" -n netlab -o json
kubectl --context "$NETLAB_CONTEXT" -n netlab exec "$CLIENT_POD" -- curl -sS -i http://echo:8080/inspect
```

활성 설정에서 filter가 사라지고, 기존 정상 요청이 회복되며, Lua 응답 표식이 더 이상 추가되지 않아야 합니다. 다음 waypoint 예제와 동시에 적용해 어느 handler가 실행됐는지 혼동하지 않습니다.
