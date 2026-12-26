# C-03. Cilium 정책·Hubble·장애 추적 딥다이브 — 누가 막았는지 흐름으로 본다

[← C-02 라우팅·TLS](02-routing-tls.md) · [Cilium 시작](../README.md) · [다음: Istio I-01 Sidecar →](../../istio/lessons/01-sidecar-traffic.md)

[공식 문서: Network Policy](https://docs.cilium.io/en/stable/security/policy/) · [L7 HTTP 정책](https://docs.cilium.io/en/stable/security/policy/language/#layer-7-examples) · [Hubble 설정](https://docs.cilium.io/en/stable/observability/hubble/setup/) · [Hubble CLI](https://docs.cilium.io/en/stable/observability/hubble/hubble-cli/) · [Troubleshooting](https://docs.cilium.io/en/stable/operations/troubleshooting/)

Gateway에 경로를 등록했는데도 앱에 요청이 도착하지 않습니다. 설정이 적용됐는지 먼저 확인하고, Hubble에서 실제로 어떤 연결이 허용되거나 차단됐는지 찾습니다.

이 강의를 마치면:

- identity, `fromEntities: ingress`, L3/L4 정책, L7 HTTP 정책의 차이를 설명합니다.
- "Gateway로 오는 요청만 허용, 클러스터 내부 직접 호출은 차단"을 만들고 Hubble에서 DROPPED를 봅니다.
- L7 정책으로 `GET /headers`만 허용하고 403과 연결 차단을 구별합니다.
- Gateway 요청 실패를 4단계 점검표로 찾습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Identity | 사원증 번호 | 파드에 붙은 보안 관련 라벨을 바탕으로 Cilium이 부여하는 번호. 정책을 적용할 대상을 구분합니다. |
| Reserved identity | 외부인·특수 출입증 | 클러스터 외부(`world`), 노드(`host`), 게이트웨이 프록시(`ingress`) 등에 미리 지정한 신원 |
| CiliumNetworkPolicy (CNP) | 출입 규칙 | 어떤 파드의 연결을 허용할지 정하는 Cilium 정책. 요청 방향과 HTTP 경로 등으로 조건을 지정할 수 있습니다. |
| Default deny | 명단 없으면 출입 금지 | 어떤 파드에 ingress 규칙이 하나라도 생기면 나머지 ingress는 차단 |
| L7 정책 | 들어온 뒤 할 수 있는 일 제한 | HTTP 메서드·경로 단위 허용. Cilium의 Envoy가 집행, 위반 시 403 |
| Hubble | 출입 기록 CCTV | eBPF가 본 흐름(flow)을 수집. `hubble observe`로 조회 |
| Verdict | 판정 | `FORWARDED`(통과), `DROPPED`(차단), `AUDIT` 등 |

## 2. 구조

**그림 3-1. 물리 구조: 노드 eBPF 판정과 Hubble 수집 경로**

```mermaid
flowchart LR
    U["밖 curl"] --> GW["cilium-envoy<br/>Gateway<br/>identity: ingress"]
    T["tmp 파드<br/>identity: 12345"] -. 직접 호출 .-> EP
    GW --> EP["echo-v1 파드<br/>identity: 23456"]
    subgraph NODE["각 노드"]
        BPF["eBPF datapath<br/>정책 판정"] --> HB["Hubble 서버<br/>flow 기록"]
    end
    EP --- BPF
    HB --> RELAY["hubble-relay"] --> CLI["hubble observe"]
    CNP["CiliumNetworkPolicy<br/>fromEntities: ingress"] -. agent가 eBPF map에 반영 .-> BPF
```

**그림 3-2. 논리 구조: 라벨·identity·정책의 관계**

```mermaid
flowchart LR
    LBL["파드 라벨<br/>app=echo-v1"] -->|"묶음마다 번호"| ID["Cilium identity"]
    CNP["CiliumNetworkPolicy"] -->|"endpointSelector"| ID
    CNP -->|"fromEntities: ingress"| ING["예약 identity ingress<br/>(Gateway Envoy)"]
    CNP -->|"허용 목록에 없음"| TMP["tmp 파드 identity"]
    ID -->|"판정 결과"| FLOW["Hubble flow<br/>FORWARDED · DROPPED"]
```

| 구성 | 하는 일 | 확인 명령 |
| --- | --- | --- |
| cilium-agent | 정책을 identity 기준 eBPF map으로 변환 | `kubectl -n kube-system exec ds/cilium -- cilium-dbg policy get` |
| Endpoint | Cilium이 관리하는 파드 네트워크 단위 | `kubectl -n netlab get ciliumendpoints` |
| Hubble(agent 안) | 노드별 flow 링 버퍼 | `cilium hubble enable` |
| hubble-relay | 모든 노드 flow를 모아 CLI에 전달 | `kubectl -n kube-system get deploy hubble-relay` |
| hubble CLI | flow 조회·필터 | `hubble observe --namespace netlab` |

## 3. 동작 흐름: 정책에 막힌 요청이 Hubble에 남기까지

**그림 3-3. 동작 흐름: 정책에 막힌 요청이 Hubble에 보이기까지**

```mermaid
sequenceDiagram
    autonumber
    participant T as tmp Pod (id 12345)
    participant B as 노드 eBPF
    participant P as echo-v1 Pod (id 23456)
    participant H as Hubble
    participant U as 사용자 (hubble observe)
    T->>B: TCP SYN → echo-v1:8080
    B->>B: 정책 map 조회: 23456 ingress에 12345 허용? → 없음
    B--xT: 패킷 버림 (응답 없음 → curl timeout)
    B->>H: flow 기록: DROPPED, reason "Policy denied"
    U->>H: hubble observe --verdict DROPPED
    H-->>U: netlab/tmp → netlab/echo-v1 Policy denied DROPPED
```

- L3/L4 차단은 **응답이 없어 timeout**입니다. L7 차단은 Envoy가 **403**을 돌려줍니다. 클라이언트가 보는 증상이 다릅니다.

## 4. 기능 한눈에

| 기능 | 설정·명령 |
| --- | --- |
| Gateway에서 오는 트래픽만 허용 | `ingress: [{fromEntities: [ingress]}]` |
| 특정 label 파드만 허용 | `fromEndpoints: [{matchLabels: {role: client}}]` |
| 포트 제한 | `toPorts: [{ports: [{port: "8080", protocol: TCP}]}]` |
| HTTP 경로·메서드 제한 | `toPorts[].rules.http: [{method: GET, path: "/headers"}]` |
| 차단 흐름 보기 | `hubble observe -n netlab --verdict DROPPED` |
| HTTP 흐름 보기 | `hubble observe -n netlab --protocol http` |
| 정책 판정만 보기 | `hubble observe --type policy-verdict` |
| Service LB 상태 | `kubectl -n kube-system exec ds/cilium -- cilium-dbg service list` |
| Gateway 번역 결과 | `kubectl -n netlab get ciliumenvoyconfig -o yaml` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　트래픽 정책과 관측 위치 → 전달 또는 차단을 보여 주는 흐름 기록

1. **Skydive에 요청** “이 실습에서 ‘트래픽 정책과 관측 위치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 클러스터의 현재 컨텍스트를 확인하세요. 변경 전 상태를 기록하고 아래 절차를 한 묶음씩 진행하세요. 첫 실습은 ‘LAB 3-1. Hubble 켜기’입니다.
3. **결과 확인** **전달 또는 차단을 보여 주는 흐름 기록**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** echo-v1에 fromEndpoints: role=client 규칙만 넣었더니 Gateway 요청이 실패했습니다. 이유와 해결은?

실행기 계획 · 실행 후 직접 확인 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

C-01·C-02의 `cilium-lab` 클러스터를 이어서 씁니다.

### LAB 3-1. Hubble 켜기

```bash
export PATH=$HOME/netlab/bin:$PATH
cilium hubble enable
cilium status --wait | grep -E 'Hubble'

HUBBLE_VERSION=$(curl -s https://raw.githubusercontent.com/cilium/hubble/master/stable.txt)
curl -sL https://github.com/cilium/hubble/releases/download/${HUBBLE_VERSION}/hubble-linux-amd64.tar.gz \
  | tar xz -C ~/netlab/bin
cilium hubble port-forward >/dev/null 2>&1 &
sleep 3
hubble status
```

출력 예시:
```text
 \__/¯¯\__/    Hubble Relay:       OK
Healthcheck (via localhost:4245): Ok
Current/Max Flows: 4,095/8,190 (50.00%)
Flows/s: 12.34
Connected Nodes: 2/2
```

### LAB 3-2. 정책 전 기준선

```bash
kubectl -n netlab run tmp --image=curlimages/curl:8.23.0 --labels=role=tester --command -- sleep 3600
kubectl -n netlab wait --for=condition=Ready pod/tmp --timeout=60s
curl -s localhost:8080/
kubectl -n netlab exec tmp -- curl -s -m 3 echo-v1:8080/
hubble observe -n netlab --to-label app=echo --last 4
```

출력 예시:
```text
echo-v1
echo-v1
Dec  6 03:20:01.120: 10.244.0.15:39522 (ingress) -> netlab/echo-v1-6d8f9c7b5d-abcde:8080 (ID:23456) to-endpoint FORWARDED (TCP Flags: SYN)
Dec  6 03:20:01.121: 10.244.0.15:39522 (ingress) -> netlab/echo-v1-6d8f9c7b5d-abcde:8080 (ID:23456) to-endpoint FORWARDED (TCP Flags: ACK, PSH)
Dec  6 03:20:02.310: netlab/tmp:51234 (ID:12345) -> netlab/echo-v1-6d8f9c7b5d-fghij:8080 (ID:23456) to-endpoint FORWARDED (TCP Flags: SYN)
Dec  6 03:20:02.311: netlab/tmp:51234 (ID:12345) -> netlab/echo-v1-6d8f9c7b5d-fghij:8080 (ID:23456) to-endpoint FORWARDED (TCP Flags: ACK, PSH)
```

Gateway를 거친 요청의 출발지는 사용자 IP가 아니라 **`(ingress)` identity**입니다. Envoy가 새 연결을 맺기 때문입니다.

### LAB 3-3. Gateway 경유만 허용 (L3/L4)

```bash
cat <<'EOF' | kubectl apply -f -
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: echo-from-gateway-only
  namespace: netlab
spec:
  endpointSelector:
    matchLabels:
      app: echo
  ingress:
  - fromEntities:
    - ingress
    toPorts:
    - ports:
      - port: "8080"
        protocol: TCP
EOF
sleep 3
curl -s -w ' %{http_code}\n' localhost:8080/
kubectl -n netlab exec tmp -- curl -s -m 3 echo-v1:8080/; echo "exit=$?"
hubble observe -n netlab --verdict DROPPED --last 2
```

출력 예시:
```text
echo-v1 200
command terminated with exit code 28
exit=28
Dec  6 03:21:10.500: netlab/tmp:52344 (ID:12345) <> netlab/echo-v1-6d8f9c7b5d-abcde:8080 (ID:23456) policy-verdict:none INGRESS DENIED (TCP Flags: SYN)
Dec  6 03:21:10.500: netlab/tmp:52344 (ID:12345) <> netlab/echo-v1-6d8f9c7b5d-abcde:8080 (ID:23456) Policy denied DROPPED (TCP Flags: SYN)
```

내부 직접 호출은 **curl exit 28(timeout)**입니다. 패킷이 버려져 아무 응답도 없기 때문입니다. Hubble이 출발지·목적지 identity와 `Policy denied`를 정확히 보여 줍니다.

### LAB 3-4. L7 정책: GET /headers만 허용

```bash
kubectl -n netlab label pod tmp role=client --overwrite
cat <<'EOF' | kubectl apply -f -
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: httpbin-l7
  namespace: netlab
spec:
  endpointSelector:
    matchLabels:
      app: httpbin
  ingress:
  - fromEndpoints:
    - matchLabels:
        role: client
    toPorts:
    - ports:
      - port: "8080"
        protocol: TCP
      rules:
        http:
        - method: GET
          path: "/headers"
EOF
sleep 5
kubectl -n netlab exec tmp -- curl -s -o /dev/null -w 'GET /headers %{http_code}\n' httpbin:8080/headers
kubectl -n netlab exec tmp -- curl -s -w '\nGET /get %{http_code}\n' httpbin:8080/get
kubectl -n netlab exec tmp -- curl -s -o /dev/null -w 'POST /headers %{http_code}\n' -X POST httpbin:8080/headers
hubble observe -n netlab --protocol http --last 4
```

출력 예시:
```text
GET /headers 200
Access denied
GET /get 403
POST /headers 403
Dec  6 03:22:01.010: netlab/tmp:40000 (ID:12345) -> netlab/httpbin-7c9d8b6f5d-klmno:8080 (ID:34567) http-request FORWARDED (HTTP/1.1 GET http://httpbin:8080/headers)
Dec  6 03:22:01.012: netlab/tmp:40000 (ID:12345) <- netlab/httpbin-7c9d8b6f5d-klmno:8080 (ID:34567) http-response FORWARDED (HTTP/1.1 200 2ms (GET http://httpbin:8080/headers))
Dec  6 03:22:01.120: netlab/tmp:40002 (ID:12345) -> netlab/httpbin-7c9d8b6f5d-klmno:8080 (ID:34567) http-request DROPPED (HTTP/1.1 GET http://httpbin:8080/get)
Dec  6 03:22:01.230: netlab/tmp:40004 (ID:12345) -> netlab/httpbin-7c9d8b6f5d-klmno:8080 (ID:34567) http-request DROPPED (HTTP/1.1 POST http://httpbin:8080/headers)
```

L7 정책이 붙으면 그 포트 트래픽이 노드의 Envoy를 거칩니다. 위반 요청은 **403 `Access denied`**(Cilium Envoy가 만든 응답)이고, Hubble에 HTTP 메서드·URL·상태 코드까지 남습니다.

> 이제 Gateway → httpbin(`/headers` route)도 막힙니다. httpbin 정책에 `fromEntities: [ingress]` 규칙이 없기 때문입니다. `curl -s -o /dev/null -w '%{http_code}\n' localhost:8080/headers`로 확인하고, 필요하면 ingress 규칙을 추가합니다.

### LAB 3-5. 장애 추적 4단계 연습

일부러 Service 포트를 바꿔 Gateway 경로를 망가뜨립니다.

```bash
kubectl -n netlab patch svc echo-v1 --type=json -p='[{"op":"replace","path":"/spec/ports/0/port","value":9090}]'
sleep 3
curl -s -w ' %{http_code}\n' localhost:8080/
```

```text
 500
```

이제 아래 순서로 원인을 좁힙니다.

```bash
# 1) 선언 상태
kubectl -n netlab get httproute web -o json | jq -c '.status.parents[] | {gw: .parentRef.sectionName, c: [.conditions[] | {type,status,reason}]}'

# 2) 번역된 Envoy 설정에 backend가 있나
kubectl -n netlab get ciliumenvoyconfig cilium-gateway-web-gw -o json \
  | jq -r '.spec.services[]? | "\(.namespace)/\(.name)"' | sort -u

# 3) 노드 LB에 Service와 backend가 있나
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg service list | grep -E 'Frontend|:9090|:8080' | head -6

# 4) 실제 흐름
hubble observe -n netlab --last 5 --to-label app=echo
```

출력 예시:
```text
{"gw":"http","c":[{"type":"Accepted","status":"True","reason":"Accepted"},{"type":"ResolvedRefs","status":"False","reason":"BackendNotFound"}]}
netlab/echo-v2
netlab/httpbin
...
```

1단계에서 `BackendNotFound`가 바로 나옵니다(route는 8080을 참조하는데 Service는 9090만 있음). 1단계가 정상인데 실패하면 2→3→4로 내려갑니다.

| 단계 | 정상이면 | 이상하면 의심할 것 |
| --- | --- | --- |
| 1 status | Accepted·ResolvedRefs True | parentRefs, backend 이름·포트, ReferenceGrant |
| 2 CiliumEnvoyConfig | backend Service가 목록에 있음 | operator 로그, Gateway API 기능 설정 |
| 3 service list | Frontend와 backend IP·포트 존재 | EndpointSlice, 파드 Ready, agent 상태 |
| 4 hubble | to-endpoint FORWARDED | DROPPED면 정책, 흐름 없음이면 노드 포트·라우팅 |

원복:

```bash
kubectl -n netlab patch svc echo-v1 --type=json -p='[{"op":"replace","path":"/spec/ports/0/port","value":8080}]'
curl -s localhost:8080/
```

### 정리

```bash
kind delete cluster --name cilium-lab
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 정책 하나로 default deny 전환 | 그 파드의 나머지 ingress 모두 차단(Gateway 포함) | Gateway가 필요하면 `fromEntities: [ingress]` 함께 |
| Gateway 경유 출발지는 `ingress` | 원래 클라이언트 IP로 정책을 쓸 수 없음 | Gateway 앞 단계 또는 L7(X-Forwarded-For)에서 처리 |
| L7 정책은 Envoy 경유 | 해당 포트에 지연·자원 추가 | 필요한 포트에만 L7 규칙 |
| L3/L4 차단은 timeout | 앱은 403이 아니라 연결 지연으로 느낌 | 클라이언트 timeout 짧게, Hubble로 확인 |
| Hubble 버퍼 크기 | 노드별 링 버퍼(기본 수천 flow)라 오래된 흐름은 사라짐 | 재현 직후 조회, 장기 보관은 export 설정 |
| identity는 label 기반 | label 바꾸면 identity와 정책 결과가 바뀜 | 정책에 쓰는 label은 배포 템플릿에 고정 |
| DNS 기반 egress | `toFQDNs`는 DNS 프록시 경유가 필요 | DNS 규칙(`rules.dns`) 함께 설정 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| curl exit 28 (timeout) | `hubble observe --verdict DROPPED`, Policy denied 여부 |
| 403 `Access denied` | L7 CNP의 method·path, `hubble observe --protocol http` |
| Gateway만 실패, 내부 호출은 성공 | 정책에 `fromEntities: ingress` 누락 |
| `hubble observe` 연결 실패 | `cilium hubble port-forward` 실행, hubble-relay 파드 |
| 정책을 바꿨는데 그대로 | `kubectl -n kube-system exec ds/cilium -- cilium-dbg policy get`, endpoint의 정책 revision |
| 500 + 특정 route | HTTPRoute ResolvedRefs (BackendNotFound/RefNotPermitted) |
| 503 `no healthy upstream` | EndpointSlice, `cilium-dbg service list`의 backend |

## 확인 문제

1. echo-v1에 `fromEndpoints: role=client` 규칙만 넣었더니 Gateway 요청이 실패했습니다. 이유와 해결은?
2. L3/L4 정책 차단과 L7 정책 차단을 클라이언트 쪽에서 어떻게 구별하나요?
3. Gateway를 거친 요청이 Hubble에서 `(ingress)`로 보이는 이유는?
4. Gateway 요청이 실패할 때 4단계 점검 순서는?

<details><summary>답 보기</summary>

1. ingress 규칙이 생기면서 그 파드가 default deny가 됐고, Gateway Envoy의 identity(`ingress`)가 허용 목록에 없습니다. `fromEntities: [ingress]` 규칙을 추가합니다.
2. L3/L4는 패킷이 버려져 응답이 없습니다(timeout, exit 28). L7은 Envoy가 403 `Access denied`를 돌려줍니다.
3. Gateway Envoy가 클라이언트 연결을 받아서 backend로 새 연결을 맺기 때문입니다. backend 입장에서 상대는 Envoy이고, Cilium은 이를 reserved identity `ingress`로 표시합니다.
4. HTTPRoute/Gateway status → CiliumEnvoyConfig의 backend → `cilium-dbg service list`의 Service·backend → `hubble observe`의 실제 흐름 순서입니다.

</details>

---

[← C-02 라우팅·TLS](02-routing-tls.md) · [Cilium 시작](../README.md) · [다음: Istio I-01 Sidecar →](../../istio/lessons/01-sidecar-traffic.md)
