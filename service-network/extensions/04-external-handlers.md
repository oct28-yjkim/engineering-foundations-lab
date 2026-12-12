# X04 — 외부 서비스에 인증·요청/응답 처리를 맡기기

요청을 허용할지 외부 서비스에 물어보는 경우와 요청 본문을 외부에서 가공하는 경우에는 주고받을 내용이 다릅니다. 어떤 정보를 보내고 어떤 답을 받아야 하는지 비교합니다.

[이전: Wasm·waypoint](03-wasm-waypoint.md) · [다음: 직접 xDS 서버](05-custom-xds-server.md)

## 같은 gRPC라도 세 계약은 다르다

| 경로 | Envoy가 보내는 것 | 서버가 돌려주는 것 |
| --- | --- | --- |
| xDS | DiscoveryRequest / DeltaDiscoveryRequest | 설정 리소스 |
| ext_authz | Authorization.Check의 CheckRequest | 허용/거부와 허용된 mutation |
| ext_proc | ExternalProcessor.Process의 ProcessingRequest stream | 이벤트에 대응하는 ProcessingResponse |

xDS callback으로 들어온 요청은 사용자의 GET /private가 아닙니다. HTTP handler를 외부로 분리하려는 경우에는 ext_authz/ext_proc 중 요구에 맞는 프로토콜을 구현합니다.

## A. ext_authz — 접근 허용 여부

**그림 X4-1. 동작 흐름: ext_authz 허용·거부**

```mermaid
sequenceDiagram
    autonumber
    participant C as client
    participant H as HCM
    participant A as ext_authz 필터
    participant S as authorization service
    participant R as router
    participant B as backend
    C->>H: 요청
    H->>A: HTTP 필터 실행
    A->>S: Check
    S-->>A: allow / deny / 오류
    alt allow
        A->>R: 다음 필터로 진행
        R->>B: upstream 전달
        B-->>C: 응답 (필터를 거꾸로 통과)
    else deny 또는 오류
        A-->>C: local reply (backend 미도착)
    end
```

Istio에서는 meshConfig.extensionProviders에 외부 서버를 등록하고 AuthorizationPolicy의 CUSTOM이 provider 이름을 참조합니다. [공식 CUSTOM 실습](https://istio.io/latest/docs/tasks/security/authorization/authz-custom/).

[provider values 조각](examples/ext-authz-provider-values.yaml)은 기존 istiod 설치 설정에 병합할 입력입니다. Kubernetes 리소스가 아니므로 kubectl apply하지 않습니다. 기존 provider 목록·revision을 보존하고, 사용 중인 Helm/설치 관리 방식으로 변경을 검토·반영합니다. 이 조각만으로 서버 Deployment·Service가 생기지는 않습니다.

[정책 YAML](examples/ext-authz-custom-policy.yaml)은 netlab/app=echo sidecar의 GET /private에서 netlab-authz provider를 사용합니다. 먼저 다음 준비를 마칩니다.

- ext-authz.netlab.svc.cluster.local:9000으로 도달 가능한 실제 gRPC Check 서버.
- /private 경로를 제공하는 별도 backend fixture. X00의 로컬 echo.py는 이 경로를 제공하지 않습니다.
- proxy→authz service의 cluster/endpoint·protocol·TLS 연결 확인.
- 원래 적용된 DENY/ALLOW 정책과 CUSTOM의 관계를 기록한 기대표.

CUSTOM에서 allow를 받아도 다른 정책의 거부를 무효화하지 않습니다. 이 예시의 rule은 /private의 GET만 대상으로 합니다. 다른 경로·method를 모두 차단하는 정책을 뜻하지 않으므로 최소 권한이 목적이면 ALLOW/DENY 설계를 함께 작성합니다.

### handler 내부에서 구현할 것

아래는 처리 계약의 의사 코드이며, 일반 HTTP API 서버를 이 주소에 두는 것으로 gRPC Check 구현을 대체할 수 없습니다.

~~~text
Check(request):
    필요한 method/path와 검증된 호출자 정보를 읽는다
    호출자 정보가 없거나 신뢰할 수 없으면 deny
    정책상 허용한 principal + GET /private 조합이면 allow
    그 외에는 deny
~~~

호출자가 보낸 x-user/x-role을 검증된 principal로 취급하지 않습니다. 어떤 peer identity/JWT 검증 결과가 CheckRequest에 전달되는지 실제 필드와 필터 설정으로 확인합니다. 누락 시 허용하지 않는 계약을 먼저 정합니다. 전송되는 token·body·metadata는 필요한 범위로 제한하고 로그에 원문을 남기지 않습니다.

### 장애 시험

| 입력·상황 | 기대 |
| --- | --- |
| 검증된 허용 caller, GET /private | authz allow와 backend 도착 |
| 검증된 거부 caller, GET /private | authz deny, backend 미도착 |
| caller header 위조 | 검증된 신원을 대체하지 못함 |
| authz 서버 중지 | failOpen: false에 따라 허용하지 않음 |
| authz 응답이 0.5초 초과 | 설정한 오류 처리, backend 미도착 |
| CUSTOM 범위 밖 요청 | 다른 적용 정책에 따라 판단, CUSTOM 호출 여부 별도 확인 |

제공한 provider 조각은 오류 status를 503으로 지정합니다. 명시적 deny와 연결 오류를 같은 원인으로 기록하지 않습니다. failOpen·timeout·statusOnError 지원을 설치 버전의 [MeshConfig API](https://istio.io/latest/docs/reference/config/istio.mesh.v1alpha1/)에서 확인합니다. 인증 후 route cache를 지워 다른 권한 영역으로 라우트를 바꾸는 후속 필터는 보안 검토가 필요합니다. [ext_authz 동작과 route cache 주의점](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/ext_authz_filter).

원복은 이 과제의 CUSTOM 정책을 제거하고, 다른 정책이 보장하던 원래 접근 행렬을 재검산한 뒤, 더 이상 참조되지 않는 provider만 기존 설치 설정에서 제거하는 순서입니다.

## B. ext_proc — 요청과 응답을 외부에서 처리

ext_proc는 요청·응답의 headers/body/trailers 이벤트를 양방향 gRPC stream으로 보냅니다. 모든 이벤트가 항상 전송되는 것은 아니며 processing_mode가 지정한 범위를 처리합니다. [ext_proc filter](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/ext_proc_filter).

**그림 X4-2. 동작 흐름: ext_proc 양방향 스트림**

```mermaid
sequenceDiagram
    autonumber
    participant E as Envoy
    participant P as processor
    participant APP as application
    E->>P: request_headers
    P-->>E: request_headers 응답 (header mutation)
    E->>P: request_body (mode에 따라 buffered·chunk)
    P-->>E: request_body 응답
    E->>APP: router가 upstream 전달
    APP-->>E: 응답
    E->>P: response_headers
    P-->>E: response_headers 응답
    E->>P: response_body
    P-->>E: response_body 응답
```

입문 handler는 request/response header 이벤트만 처리하고 body 전송은 끕니다. 받은 이벤트에 해당하는 응답 타입으로 승인하거나 정해진 header를 변경합니다. 다음 단계에서 body 처리 모드, 크기 제한, gRPC deadline/message timeout, 취소·stream 종료, 처리 서비스 장애 동작을 명시합니다. streaming chunk 하나가 JSON 문서 전체나 UTF-8 문자 경계라고 가정하지 않습니다.

Istio CUSTOM은 ext_authz용이며 ext_proc 서버를 연결하는 API가 아닙니다. 현재 확인한 TrafficExtension도 lua/wasm 설정으로, extProc라는 필드를 임의로 추가하지 않습니다. ext_proc를 Istio에 연결하려면 선택한 릴리스의 지원 통합을 확인하고, 필요하면 좁은 EnvoyFilter HTTP_FILTER patch와 processor용 실제 upstream cluster를 함께 검토합니다. cluster 이름을 추측해서 복사하지 말고 proxy-config에서 확인합니다.

이번 과정은 ext_proc 서버·배포 YAML을 제공하지 않습니다. 확장 과제의 완료 기준은 같은 요청에서 원본/변환 header, 앱 도착, 처리 지연, processor 중지 시 결과, 원복 결과를 기록하는 것입니다. header 수정만 필요하면 먼저 X02의 Lua와 표준 트래픽 정책의 복잡도·운영 비용을 비교합니다.
