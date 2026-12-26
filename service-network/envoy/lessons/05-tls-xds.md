# E-05. TLS와 동적 설정(xDS) 딥다이브 — 인증서로 문 잠그고, 재시작 없이 규칙 바꾸기

[← E-04 과부하 보호](04-protection.md) · [학습 순서](../../learning-path.md) · [다음: Envoy LAB 과제 →](../labs/README.md)

[TLS 설정](https://www.envoyproxy.io/docs/envoy/v1.40.2/start/quick-start/securing) · [동적 설정 개요](https://www.envoyproxy.io/docs/envoy/v1.40.2/intro/arch_overview/operations/dynamic_configuration) · [파일 기반 동적 설정](https://www.envoyproxy.io/docs/envoy/v1.40.2/start/quick-start/configuration-dynamic-filesystem) · [xDS 프로토콜](https://www.envoyproxy.io/docs/envoy/v1.40.2/api-docs/xds_protocol)

`shop.local`에 접속할 때는 인증서로 서버의 신원을 확인합니다. 접속한 뒤 요청을 어느 서버에 보낼지는 Envoy의 설정에 달려 있습니다. 실행 중에 xDS로 설정을 바꾸고 잘못된 설정을 보냈을 때의 응답도 확인합니다.

이 강의를 마치면:

- Envoy listener에 TLS를 붙이고, CA·이름이 틀린 경우를 curl 종료 코드로 구분합니다.
- 파일로 LDS·CDS를 공급해 재시작 없이 route를 바꾸고, 잘못된 업데이트가 **거절(NACK)** 되는 것을 통계와 `config_dump`로 확인합니다.
- Istio·Cilium이 Envoy에 설정을 넣는 방식(xDS)을 같은 개념으로 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Downstream TLS | 손님 쪽 문 잠금 | 클라이언트와 Envoy 사이의 통신을 암호화하는 설정(`DownstreamTlsContext`) |
| Upstream TLS | 직원 통로 잠금 | Envoy와 대상 서버 사이의 통신을 암호화하는 설정(`UpstreamTlsContext`) |
| mTLS | 서로 신분증 확인 | 연결 양쪽이 서로의 인증서를 검사하는 방식 |
| xDS | 본사에서 내려오는 지침서 | Envoy가 설정을 받는 API 묶음 |
| LDS / RDS / CDS / EDS / SDS | 지침서 종류 | Listener / Route / Cluster / Endpoint / Secret(인증서) |
| version_info | 지침서 판 번호 | 어떤 버전을 받아들였는지 표시 |
| ACK / NACK | "받았습니다" / "이건 못 씁니다" | 업데이트 수락 / 거절. 거절해도 이전 설정 유지 |
| 파일 기반 xDS | 지침서를 게시판에 붙여 두기 | 관리 서버 없이 파일 변경을 감시해 반영 |

## 2. 구조

**그림 5-1. 논리 구조: TLS 구간과 동적 설정 출처**

```mermaid
flowchart LR
    subgraph TLS 구간
      C["curl<br/>--cacert ca.crt"] -->|TLS, SNI shop.local| L["Listener :10443<br/>server.crt + server.key"]
    end
    L --> H["HCM"] --> B["backend v1<br/>평문 HTTP"]
    subgraph 동적 설정
      F1["xds/lds.yaml"] -.파일 감시.-> E2["Envoy :10000"]
      F2["xds/cds.yaml"] -.파일 감시.-> E2
      CP["Istio istiod / Cilium operator<br/>= gRPC 관리 서버"] -.같은 xDS 형식.-> E2
    end
```

**그림 5-2. 물리 구조: 인증서·xDS 파일과 관리 서버의 위치**

```mermaid
flowchart TB
    CURL["curl --cacert ca.crt"]
    subgraph HOST["LAB 호스트"]
        subgraph CT["컨테이너 envoy-lab"]
            ENV["envoy<br/>:10443 TLS · :10000"]
        end
        CERTS[("tls/<br/>ca.crt · server.crt · server.key")]
        XDS[("xds/lds.yaml · cds.yaml<br/>파일 감시")]
        V1["backend.py v1 :18081"]
    end
    subgraph K8S["운영 예: Kubernetes"]
        CP["istiod · cilium-operator<br/>gRPC xDS :15010 등"]
    end
    CURL -->|"TLS SNI shop.local"| ENV
    ENV -->|"읽기"| CERTS
    ENV -.->|"inotify로 다시 읽기"| XDS
    ENV -->|"평문 HTTP"| V1
    CP -.->|"같은 xDS 형식 (스트림)"| ENV
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class ENV,V1 proc
    class CERTS,XDS store
    class CP ctrl
    class CURL ext
```

| 파일 | 내용 |
| --- | --- |
| `05-tls.yaml` | E-01 설정에 TLS(`transport_socket`)만 추가, 포트 10443 |
| `05-xds-bootstrap.yaml` | 정적 설정 없이 `dynamic_resources`로 lds·cds 파일 위치만 지정 |
| `xds/cds.yaml` | cluster `app_v1`, `app_v2` |
| `xds/make-lds.sh` | 버전과 route를 받아 `xds/lds.yaml`을 원자적으로 교체 |

```yaml
# 05-tls.yaml 의 추가 부분
filter_chains:
- transport_socket:
    name: envoy.transport_sockets.tls
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.DownstreamTlsContext
      common_tls_context:
        tls_certificates:
        - certificate_chain: { filename: /lab/tls/server.crt }
          private_key: { filename: /lab/tls/server.key }

# 05-xds-bootstrap.yaml
dynamic_resources:
  lds_config:
    path_config_source: { path: /lab/xds/lds.yaml, watched_directory: { path: /lab/xds } }
  cds_config:
    path_config_source: { path: /lab/xds/cds.yaml, watched_directory: { path: /lab/xds } }
```

## 3. 동작 흐름

**그림 5-3a. 동작 흐름: 올바른 설정 적용**

```mermaid
sequenceDiagram
    autonumber
    participant U as 운영자
    participant F as xds/lds.yaml
    participant E as Envoy
    participant C as client
    U->>F: version l2 (route → app_v2)
    F-->>E: 파일 변경 감지
    E->>E: 검증 OK → 새 listener 적용 (ACK)
    C->>E: GET /version → v2
```

새 설정에 오류가 있을 때 이전 설정이 유지되는지 확인합니다.

**그림 5-3b. 동작 흐름: 잘못된 설정 거부 후 응답 확인**

```mermaid
sequenceDiagram
    autonumber
    participant U as 운영자
    participant F as xds/lds.yaml
    participant E as Envoy
    participant C as client
    U->>F: version l3 (timeout: -5s, 잘못됨)
    F-->>E: 파일 변경 감지
    E->>E: 검증 실패 → 거절 (NACK), update_rejected +1
    C->>E: GET /version → 여전히 v2
```

오류를 고친 뒤에는 새 버전을 받아들였는지 확인합니다.

**그림 5-3c. 동작 흐름: 수정한 설정을 다시 적용**

```mermaid
sequenceDiagram
    autonumber
    participant U as 운영자
    participant F as xds/lds.yaml
    participant E as Envoy
    participant C as client
    U->>F: version l4 (route → app_v1)
    E->>E: ACK
    C->>E: GET /version → v1
```

- gRPC 관리 서버(Istio의 istiod 등)를 쓰면 NACK가 관리 서버로 돌아가고 `istioctl proxy-status`에 표시됩니다. 파일 방식은 Envoy 통계와 로그에만 남습니다.
- 파일을 그 자리에서 고쳐 쓰면 Envoy가 반쯤 쓴 파일을 읽을 수 있습니다. 그래서 `make-lds.sh`는 임시 파일에 쓰고 `mv`로 바꿉니다.

## 4. 기능 한눈에

| 기능 | 방법 |
| --- | --- |
| 서버 인증서 | `DownstreamTlsContext.common_tls_context.tls_certificates` |
| client 인증서 요구(mTLS) | `require_client_certificate: true` + `validation_context.trusted_ca` |
| 이름별 인증서 | filter chain `filter_chain_match.server_names` (SNI) |
| backend로 TLS | cluster `transport_socket` + `UpstreamTlsContext`(`sni`, `trusted_ca`) |
| 인증서 자동 교체 | SDS (파일 감시 또는 관리 서버) |
| 파일 기반 동적 설정 | `path_config_source` + `watched_directory` |
| gRPC 관리 서버 | `api_config_source: { api_type: GRPC }` 또는 ADS |
| 수락/거절 확인 | `listener_manager.lds.update_success/update_rejected/version_text`, `config_dump`의 `error_state` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　설정 갱신 시점과 인증서 정보 → 실제 연결에 적용된 설정

1. **Skydive에 요청** “이 실습에서 ‘설정 갱신 시점과 인증서 정보’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 5-1. Envoy에 TLS 붙이기’입니다.
3. **결과 확인** **실제 연결에 적용된 설정**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** curl은 exit 0이고 상태 404입니다. TLS 설정을 고쳐야 하나요?

실행기 계획 · 출력 대조 4 / 실행 후 직접 확인 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[공통 기초 00](../../basics/00-request-path.md#lab-0-1-실습-ca와-서버-인증서-만들기)에서 만든 `~/netlab/tls/`를 씁니다. 없으면 `tls_up`이 같은 명령으로 만들어 줍니다.

```bash
cd ~/netlab && source env.sh && backends_up && tls_up
ls tls/ca.crt tls/server.crt tls/server.key tls/other-ca.crt
```

### LAB 5-1. Envoy에 TLS 붙이기

```bash
envoy_check 05-tls.yaml && envoy_up 05-tls.yaml
t(){ curl -sS "$@"; echo " exit=$?"; }
t --cacert tls/ca.crt --resolve shop.local:10443:127.0.0.1 https://shop.local:10443/version
t --resolve shop.local:10443:127.0.0.1 https://shop.local:10443/version 2>&1 | head -1
t --cacert tls/other-ca.crt --resolve shop.local:10443:127.0.0.1 https://shop.local:10443/version 2>&1 | head -1
t --cacert tls/ca.crt https://127.0.0.1:10443/version 2>&1 | head -1
t --cacert tls/ca.crt --resolve shop.local:10443:127.0.0.1 -H 'Host: wrong.local' -o /dev/null -w '%{http_code}' https://shop.local:10443/version
```

예상 출력:

<!-- lab: expect -->
```text
configuration '/lab/05-tls.yaml' OK
LIVE
{"version": "v1", "request_id": "11131e7f-c7fd-478e-bd0c-a12efa0c91bc", "host": "shop.local:10443"}
 exit=0
curl: (60) SSL certificate
curl: (60) SSL certificate
curl: (60) SSL: no alternative certificate subject name matches target
404 exit=0
```

- 2~4번째 줄 뒷부분 문구는 curl 버전에 따라 다릅니다. curl 8.5는 `SSL certificate problem: unable to get local issuer certificate`, curl 8.18은 `SSL certificate OpenSSL verify result: unable to get local issuer certificate (20)`이고, 셋째 줄은 `... matches target host name '127.0.0.1'`(8.5) 또는 `... target ipv4 address '127.0.0.1'`(8.18)입니다. 종료 코드 60(인증서 검증 실패)은 같습니다.
- 정상 요청의 Host가 `shop.local:10443`입니다. 설정의 `domains`에 `shop.local:*`를 넣어 둔 이유입니다.
- 마지막 줄: TLS는 성공(exit 0)했고 HTTP 단계에서 Envoy route 불일치 404. TLS 이름(SNI)과 HTTP 이름(Host)은 따로 검사됩니다.
- Envoy → backend 구간은 여전히 평문입니다. 이 구간까지 암호화하는 것이 Istio mTLS가 자동으로 해 주는 일입니다([I-03](../../istio/lessons/03-security-mtls-authz.md)).

```bash
envoy_down
```

### LAB 5-2. 파일로 설정 공급하고 재시작 없이 바꾸기

```bash
bash xds/make-lds.sh l1 'cluster: app_v1'
envoy_up 05-xds-bootstrap.yaml
curl -s localhost:10000/version | jq -r .version
stat 'listener_manager.lds.(update_success|update_rejected|version_text)$'

bash xds/make-lds.sh l2 'cluster: app_v2'; sleep 2
curl -s localhost:10000/version | jq -r .version
stat 'listener_manager.lds.(update_success|update_rejected|version_text)$'
```

예상 출력:

<!-- lab: expect -->
```text
lds.yaml version=l1 route={ cluster: app_v1 }
LIVE
v1
listener_manager.lds.version_text: "l1"
listener_manager.lds.update_rejected: 0
listener_manager.lds.update_success: 1
lds.yaml version=l2 route={ cluster: app_v2 }
v2
listener_manager.lds.version_text: "l2"
listener_manager.lds.update_rejected: 0
listener_manager.lds.update_success: 2
```

컨테이너를 재시작하지 않았는데 응답이 v2로 바뀌었습니다. `version_text`가 지금 Envoy가 받아들인 판 번호입니다.

### LAB 5-3. 사건 — 잘못된 업데이트(NACK)

```bash
bash xds/make-lds.sh l3 'cluster: app_v2, timeout: -5s'; sleep 2
curl -s localhost:10000/version | jq -r .version
stat 'listener_manager.lds.(update_success|update_rejected|version_text)$'
curl -s 'localhost:9901/config_dump?resource=dynamic_listeners' | jq '.configs[0] | {name, error: .error_state.details}'
docker logs envoy-lab 2>&1 | grep -m1 'config rejected' | cut -c1-170
```

예상 출력:

<!-- lab: expect -->
```text
lds.yaml version=l3 route={ cluster: app_v2, timeout: -5s }
v2
listener_manager.lds.version_text: "l2"
listener_manager.lds.update_rejected: 1
listener_manager.lds.update_success: 2
{
  "name": "web",
  "error": "Invalid duration: Expected positive duration: goo.gle/debugstr   \nseconds: -5\n"
}
[2026-12-06 08:26:47.464][1][warning][upstream] [source/common/listener_manager/lds_api.cc:89] lds: listener 'web' config rejected: Invalid duration: Expected positive du
```

- 파일은 l3인데 `version_text`는 **l2 그대로**, `update_rejected`가 1 늘었습니다.
- 서비스는 멈추지 않고 이전 설정(v2)으로 계속 응답합니다.
- "파일을 바꿨는데 반영이 안 된다" → 가장 먼저 `update_rejected`와 `error_state`를 봅니다.

### LAB 5-4. 회복

```bash
bash xds/make-lds.sh l4 'cluster: app_v1'; sleep 2
curl -s localhost:10000/version | jq -r .version
stat 'listener_manager.lds.(update_success|update_rejected|version_text)$'
```

예상 출력:

<!-- lab: expect -->
```text
lds.yaml version=l4 route={ cluster: app_v1 }
v1
listener_manager.lds.version_text: "l4"
listener_manager.lds.update_rejected: 1
listener_manager.lds.update_success: 3
```

### 정리

```bash
envoy_down; backends_down
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 인증서 파일 권한 | Envoy 컨테이너(사용자 envoy)가 키를 못 읽어 기동 실패 | 실습은 `chmod 644`, 운영은 SDS나 전용 그룹 |
| 인증서 만료 | 정적 파일은 교체해도 재시작 전엔 그대로 | SDS(파일 감시)로 자동 교체 |
| 파일 xDS는 그 자리 수정에 약함 | 반쯤 쓴 파일을 읽어 NACK | 임시 파일 + `mv` |
| NACK는 조용함 | 서비스는 정상이라 아무도 모름 | `update_rejected` 경보, 관리 서버의 NACK 로그 |
| listener 교체 | 주소·포트가 바뀌면 기존 연결은 drain 후 종료 | 배포 시 drain 시간 고려 |
| `config_dump`에 비밀 포함 가능 | 키·토큰이 노출될 수 있음 | admin은 loopback, 공유 시 `?mask=` 사용 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| curl exit 60 `local issuer` | `--cacert`가 서버 인증서 발급 CA인가 |
| curl exit 60 `subject name` | 접속 이름이 인증서 SAN에 있나, `--resolve` 사용 |
| curl exit 35 | 평문 포트에 https로 접속, Envoy 기동 전, 프록시 경유(`NO_PROXY`) |
| TLS는 되는데 404 | Host가 `domains`에 있나 (`:포트` 포함 여부) |
| 파일을 바꿔도 반영 안 됨 | `update_rejected`, `config_dump`의 `error_state`, `watched_directory` 경로 |
| CDS는 바뀌었는데 요청 실패 | listener가 가리키는 cluster 이름, `/clusters`의 endpoint |

## 확인 문제

1. curl은 exit 0이고 상태 404입니다. TLS 설정을 고쳐야 하나요?
2. 업데이트 후 `update_rejected`가 1 늘었습니다. 지금 트래픽은 어떤 설정으로 처리되고 있나요?
3. Istio에서 "VirtualService를 바꿨는데 반영이 안 된다"면 이 강의의 무엇과 같은 상황일 수 있나요?

<details><summary>답 보기</summary>

1. 아닙니다. TLS는 성공했습니다. HTTP Host와 route를 봅니다.
2. 마지막으로 수락된 이전 버전(`version_text`)의 설정입니다.
3. istiod가 보낸 xDS 업데이트를 Envoy가 거절(NACK)했거나 아직 전달되지 않은 상황입니다. `istioctl proxy-status`에서 SYNCED/STALE과 NACK를 확인합니다.

</details>

---

[← E-04 과부하 보호](04-protection.md) · [학습 순서](../../learning-path.md) · [다음: Envoy LAB 과제 →](../labs/README.md)
