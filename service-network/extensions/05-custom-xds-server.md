# X05 — 직접 xDS 서버와 callback 만들기

Envoy가 새 설정을 요청하면 직접 만든 서버가 사용 가능한 경로와 목적지를 알려 주도록 구성합니다. 설정을 보낸 뒤에는 Envoy가 받아들인 버전을 확인합니다.

[이전: 외부 handler](04-external-handlers.md) · [다음: 검증·원복](06-validation.md)

## 여기서 custom handler의 의미

Lua는 프록시를 통과하는 HTTP 요청을 처리했습니다. 이번 handler는 **Envoy가 control plane에 보내는 DiscoveryRequest를 관찰·처리하는 서버 callback**입니다. 라우트 데이터를 어떤 서비스 목록에서 만들지는 별도 구현합니다.

**그림 X5-1. 논리 구조: 정책 저장소에서 Envoy까지**

```mermaid
flowchart TB
    SRC[("서비스 목록·정책 저장소")] -->|"translate + validate"| RES["Listener / Route / Cluster / Endpoint 리소스"]
    RES -->|"snapshot 또는 resource cache"| XDS["go-control-plane xDS server"]
    ENV["독립 Envoy"] -.->|"DiscoveryRequest · ACK/NACK"| XDS
    XDS -.->|"DiscoveryResponse"| ENV
    ENV -->|"실제 HTTP 요청"| BK["로컬 backend"]
    BK -->|"HTTP 응답"| ENV
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class SRC store
    class XDS ctrl
    class ENV,BK proc
```

먼저 독립 Envoy로 구현하고, 기존 Istio proxy의 istiod 연결을 임의로 바꾸지 않습니다. Istio에는 정책 번역·서비스 발견·workload identity·인증서 수명 관리 등 xDS 전송 이외의 책임도 있습니다. 이 실습이 istiod의 교체 절차를 제공하지는 않습니다.

## 공식 구현을 읽는 순서

기준 예제는 [envoyproxy/go-control-plane](https://github.com/envoyproxy/go-control-plane)의 commit **073e958de748517cc49c3ecfa0ed4f4ae4b6c230**입니다. 다음 링크는 이 commit에 고정했습니다. Go 요구 버전과 Envoy protobuf 의존성은 해당 소스의 go.mod를 따라갑니다.

| 파일 | 읽을 책임 |
| --- | --- |
| [example README](https://github.com/envoyproxy/go-control-plane/blob/073e958de748517cc49c3ecfa0ed4f4ae4b6c230/internal/example/README.md) | 전체 실행 방식과 bootstrap |
| [main.go](https://github.com/envoyproxy/go-control-plane/blob/073e958de748517cc49c3ecfa0ed4f4ae4b6c230/internal/example/main/main.go) | cache 생성, snapshot 검증/등록, 서버 시작 |
| [resource.go](https://github.com/envoyproxy/go-control-plane/blob/073e958de748517cc49c3ecfa0ed4f4ae4b6c230/internal/example/resource.go) | Listener/HCM·Route·Cluster 리소스 구성 |
| [server.go](https://github.com/envoyproxy/go-control-plane/blob/073e958de748517cc49c3ecfa0ed4f4ae4b6c230/internal/example/server.go) | gRPC 서비스 등록과 listen |
| [callback 정의](https://github.com/envoyproxy/go-control-plane/blob/073e958de748517cc49c3ecfa0ed4f4ae4b6c230/pkg/server/v3/server.go) | stream 요청/응답 hook의 실제 signature |

이 버전 예제의 기본 node ID는 test-id, 서버 포트는 18000입니다. 기본 backend는 외부 www.envoyproxy.io:80을 향하고 서버/프록시 listener는 넓게 바인딩할 수 있습니다. 실행 전 upstream을 자신의 로컬 fixture로 바꾸고 실습용 바인딩·TLS·노출 범위를 검토합니다. 예제의 make target을 읽지 않고 그대로 공용 환경에서 실행하지 않습니다.

또한 이 예제는 DNS cluster를 사용하므로 EDS를 따로 제공하는 구현이 아닙니다. xDS 서비스 등록에 ADS가 있다고 해서 bootstrap과 모든 ConfigSource가 ADS를 사용한다는 뜻도 아닙니다. ADS로 바꾸려면 bootstrap의 ads_config, resource별 ConfigSource와 cache의 ADS 모드를 함께 맞춥니다. 먼저 제공 예제의 모델 하나로 정상화합니다.

## 서버 callback 코드 예시

아래는 공식 예제의 기존 context/cache 설정에 넣을 **Go 코드 조각**입니다. standalone main 프로그램이나 Istio YAML이 아닙니다. 필요한 import는 context, log와 아래 두 패키지입니다.

~~~go
import (
    "context"
    "log"

    discovery "github.com/envoyproxy/go-control-plane/envoy/service/discovery/v3"
    server "github.com/envoyproxy/go-control-plane/pkg/server/v3"
)

// 공식 예제에서 ctx와 snapshotCache를 준비한 위치에서 사용한다.
callbacks := server.CallbackFuncs{
    StreamRequestFunc: func(
        _ context.Context,
        streamID int64,
        req *discovery.DiscoveryRequest,
    ) error {
        log.Printf(
            "stream=%d type=%s version=%s nonce=%s nack=%t",
            streamID,
            req.GetTypeUrl(),
            req.GetVersionInfo(),
            req.GetResponseNonce(),
            req.GetErrorDetail() != nil,
        )
        return nil
    },
}
srv := server.NewServer(ctx, snapshotCache, callbacks)
// srv를 공식 RunServer 흐름에 전달해 gRPC 서비스를 시작한다.
~~~

첫 subscription, ACK, NACK가 모두 요청 callback에 들어올 수 있습니다. callback마다 새 version을 publish하면 ACK가 다시 update를 유발하는 반복을 만들 수 있습니다. 실제 서비스/정책 데이터가 바뀔 때만 새 snapshot을 만들고 version을 바꿉니다. callback은 짧게 유지하며 resource 전체·인증서·token을 로그로 출력하지 않습니다. node ID는 라우팅 키일 수 있지만 인증 수단은 아닙니다.

Delta API는 별도의 callback과 resource별 version/subscription 모델을 사용합니다. 위 SotW callback 하나로 Delta handler를 구현했다고 표시하지 않습니다.

## 설정 생성과 publish

실제 구현 흐름을 다음처럼 분리합니다.

~~~text
on_catalog_change(catalog):
    resources = translate(catalog)
    snapshot = build_snapshot(next_version, resources)
    check_names_types_and_references(snapshot)
    snapshot.Consistent()
    cache.SetSnapshot(context, authorized_node_key, snapshot)

on_discovery_request(request):
    요청 metadata와 ACK/NACK 상태를 관측한다
    cache/server의 subscription 처리에 맡긴다
~~~

Consistent()가 통과했다고 Envoy가 모든 typed_config를 수락하거나 endpoint에 접속할 수 있다는 보장은 없습니다. 공개할 리소스의 node/tenant별 범위, xDS 연결 인증, TLS, version 수명, 재연결과 마지막 정상 설정 유지까지 별도로 설계합니다. [go-control-plane의 역할](https://github.com/envoyproxy/go-control-plane).

## 구현 과제와 완료 조건

1. 로컬 echo backend 하나를 가리키는 정상 설정 v1을 공급합니다.
2. HCM/route가 실제 active 상태인지 보고 정상 HTTP 요청 20건을 검산합니다.
3. v2에서 응답 header 표식 또는 route 하나를 바꿉니다. ACK와 실제 변화는 별도 증거로 남깁니다.
4. disposable 환경에서 Envoy validation을 확실히 위반하는 typed_config를 만들어 거절을 확인합니다. 단지 backend를 중지하거나 존재하지 않는 cluster 이름을 썼다는 이유만으로 NACK라고 단정하지 않습니다.
5. 실제 NACK의 type/version/nonce와 오류 이유를 기록하고 수정한 v3를 공급합니다.
6. control plane 연결을 끊었다 다시 연결해 재구독·활성 설정·요청 결과를 관찰합니다.
7. 마지막 정상 설정을 새 version으로 다시 공급해 원복합니다.

ACK/NACK의 세부 의미는 [X01](01-xds.md)을 따릅니다. 잘못된 설정을 조용히 무한 재전송하는 대신 실패한 버전과 재시도 조건을 관리합니다.

## 새로운 프로토콜까지 만들고 싶다면

기존 Envoy가 이해하지 못하는 type URL에 임의 메시지를 보내는 것만으로 새 기능이 생기지 않습니다. custom HTTP 처리는 Lua/Wasm/native HTTP filter, 독자적 TCP 메시지의 framing/parsing은 지원 network filter나 별도 protocol proxy를 검토합니다. native extension은 해당 코드가 포함된 Envoy 빌드·등록·호환성 작업도 필요합니다.

HTTP API handler, gRPC 외부 처리 서버, xDS callback, 새 wire protocol parser 중 무엇을 구현하는지 과제 제목과 입출력 계약에 명시합니다.
