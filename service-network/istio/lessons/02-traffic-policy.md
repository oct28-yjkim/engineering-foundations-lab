# I-02. Istio 트래픽 정책 딥다이브 — 가중치·timeout·retry·장애 주입

[← I-01 Sidecar](01-sidecar-traffic.md) · [Istio 시작](../README.md) · [다음: I-03 mTLS·인가 →](03-security-mtls-authz.md)

[공식 문서: Traffic Management](https://istio.io/latest/docs/concepts/traffic-management/) · [VirtualService](https://istio.io/latest/docs/reference/config/networking/virtual-service/) · [DestinationRule](https://istio.io/latest/docs/reference/config/networking/destination-rule/) · [Fault Injection](https://istio.io/latest/docs/tasks/traffic-management/fault-injection/)

새 버전으로 요청의 10%를 보내려면 먼저 어느 파드가 새 버전인지 구분해야 합니다. Istio에서는 DestinationRule로 버전별 파드를 묶고 VirtualService로 각 묶음에 보낼 요청 비율을 정합니다.

이 강의를 마치면:

- subset과 weight로 v1:v2 = 90:10 분배를 만들고 실제 건수를 셉니다.
- timeout과 retry를 걸고, 클라이언트 요청 1건이 upstream 몇 번의 시도가 되는지 access log로 셉니다.
- delay·abort 장애 주입으로 앱 코드 수정 없이 느림·오류를 재현합니다.
- 같은 일을 Gateway API HTTPRoute로 쓰는 방법과 차이를 압니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| VirtualService | 교통 안내판 | 어떤 요청을 어디로 보낼지 정하는 규칙. 응답을 기다리는 시간과 재시도 조건도 설정합니다. |
| DestinationRule | 도착지 건물 안내도 | 대상 서비스의 파드를 라벨별로 묶고 각 묶음의 연결 방식과 한도를 정하는 규칙 |
| subset | 같은 건물의 동(棟) | `version: v1`처럼 같은 라벨을 기준으로 묶은 서비스의 일부 |
| weight | 차선 비율 | destination마다 받을 요청 비율 |
| timeout | 기다릴 최대 시간 | 클라이언트 쪽 sidecar가 응답을 기다리는 총 시간. 넘으면 504 |
| retry / perTryTimeout | 다시 걸기 / 한 통화 제한 시간 | 실패 조건에 맞으면 다시 보냄. 시도마다 제한 시간 |
| fault injection | 소방 훈련 | sidecar가 일부러 지연(delay)이나 오류(abort)를 만들어 앱의 대응을 시험 |

## 2. 구조

**그림 2-1. 논리 구조: VirtualService·DestinationRule이 Envoy 설정이 되는 곳**

```mermaid
flowchart LR
    C["curl 앱"] --> CP["curl 파드의 istio-proxy"]
    subgraph RULES["istiod가 읽는 설정"]
        VS["VirtualService<br/>match · weight · timeout · retry · fault"]
        DR["DestinationRule<br/>subset · LB · outlier · TLS"]
    end
    VS -. RDS(route) .-> CP
    DR -. CDS(cluster) .-> CP
    CP -->|90%| V1["helloworld v1 파드"]
    CP -->|10%| V2["helloworld v2 파드"]
```

**그림 2-2. 물리 구조: 설정이 밀려가는 곳과 트래픽이 흐르는 곳**

```mermaid
flowchart TB
    KCTL["kubectl apply"]
    subgraph KIND["kind 클러스터 istio-lab (노드 1대)"]
        API["kube-apiserver"]
        subgraph ISYS["istio-system"]
            ISTIOD["istiod 파드"]
        end
        subgraph NS["netlab"]
            CP["curl 파드<br/>istio-proxy가 정책 실행"]
            V1["helloworld-v1 파드"]
            V2["helloworld-v2 파드"]
        end
    end
    KCTL -->|"VirtualService · DestinationRule"| API
    ISTIOD -.->|"watch"| API
    ISTIOD -.->|"xDS 푸시 (gRPC)"| CP
    CP -->|"90%"| V1
    CP -->|"10%"| V2
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class API,ISTIOD ctrl
    class CP,V1,V2 proc
    class KCTL ext
```

| 설정 | Envoy에서 바뀌는 곳 | 확인 명령 |
| --- | --- | --- |
| VirtualService `http[].route[].weight` | route의 `weighted_clusters` | `istioctl pc routes <pod> --name 5000 -o json` |
| VirtualService `timeout`, `retries` | route의 `timeout`, `retry_policy` | 같은 명령에서 `timeout`, `retryPolicy` |
| VirtualService `fault` | HTTP filter `envoy.filters.http.fault` 설정 | 같은 명령에서 `typedPerFilterConfig` |
| DestinationRule `subsets` | cluster `outbound|5000|v1|helloworld...` 생성 | `istioctl pc clusters <pod> --fqdn helloworld...` |
| DestinationRule `trafficPolicy` | cluster의 LB·circuit breaker·outlier | `istioctl pc clusters ... -o json` |

**규칙이 적용되는 곳은 "부르는 쪽" sidecar**입니다. helloworld 파드에 sidecar가 없어도 curl 파드에 sidecar가 있으면 분배·timeout·retry는 동작합니다. 반대로 부르는 쪽에 sidecar가 없으면 아무것도 적용되지 않습니다.

## 3. 동작 흐름: timeout 1초 + retry 2회가 걸린 요청

**그림 2-3. 동작 흐름: timeout 1초 + retry**

```mermaid
sequenceDiagram
    autonumber
    participant C as curl 앱
    participant P as curl 쪽 istio-proxy
    participant H as httpbin (sidecar+앱)
    C->>P: GET /delay/3
    Note over P: 전체 제한 1s 시작
    P->>H: 시도 1 (perTryTimeout 400ms)
    H--xP: 400ms 안에 응답 없음
    P->>H: 시도 2 (짧은 backoff 후)
    H--xP: 400ms 초과
    P->>H: 시도 3
    Note over P: 1s 도달 → 시도 3 취소
    P-->>C: 504 upstream request timeout
```

- **클라이언트 1건 = upstream 최대 3건**(첫 시도 + retry 2회). 뒤쪽 서비스 부하는 몇 배로 늘 수 있습니다.
- 전체 `timeout`이 시도 횟수보다 우선합니다. 1s 안에 400ms짜리 시도는 2번 반, 그래서 3번째는 중간에 끊깁니다.

## 4. 기능 한눈에

| 기능 | VirtualService/DestinationRule | Gateway API HTTPRoute |
| --- | --- | --- |
| 가중치 분배 | `route[].weight` + DR subset | `backendRefs[].weight` (Service를 버전별로 따로 둠) |
| 경로·header 분기 | `http[].match[].uri/headers` | `rules[].matches[].path/headers` |
| timeout | `timeout: 1s` | `timeouts.request: 1s` |
| retry | `retries.attempts/perTryTimeout/retryOn` | `retry`(Gateway API 표준, 지원 확인 필요) |
| 장애 주입 | `fault.delay/abort` | 표준 없음 → VirtualService 사용 |
| header 추가·삭제 | `headers.request.set` | `filters: RequestHeaderModifier` |
| 미러링 | `mirror` | `filters: RequestMirror` |
| LB·연결 제한·이상 감지 | DR `trafficPolicy` | 표준 없음 → DestinationRule 사용 |

VirtualService와 HTTPRoute를 **같은 host에 동시에 걸지 않습니다.** 어느 쪽이 이겼는지 헷갈리는 원인 1순위입니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　트래픽 규칙과 가중치 → 버전별 분배 결과

1. **Skydive에 요청** “이 실습에서 ‘트래픽 규칙과 가중치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 클러스터의 현재 컨텍스트를 확인하세요. 변경 전 상태를 기록하고 아래 절차를 한 묶음씩 진행하세요. 첫 실습은 ‘LAB 2-1. 90:10 가중치 분배’입니다.
3. **결과 확인** **버전별 분배 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** httpbin 파드에만 sidecar가 있고 curl 파드에는 없습니다. VirtualService timeout 1s가 적용될까요?

실행기 계획 · 실행 후 직접 확인 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

I-01의 `istio-lab` 클러스터와 `netlab` namespace(주입 켜짐), curl·helloworld가 있다고 가정합니다.

```bash
export PATH=$HOME/netlab/bin:$HOME/netlab/istio-1.32.1/bin:$PATH
cd ~/netlab
kubectl -n netlab apply -f istio-1.32.1/samples/httpbin/httpbin.yaml
kubectl -n netlab rollout status deploy/httpbin
CURL=$(kubectl -n netlab get pod -l app=curl -o jsonpath='{.items[0].metadata.name}')
k() { kubectl -n netlab exec "$CURL" -c curl -- "$@"; }

# sidecar access log 켜기 (retry 시도 수를 세기 위해)
cat <<'EOF' | kubectl apply -f -
apiVersion: telemetry.istio.io/v1
kind: Telemetry
metadata:
  name: mesh-default
  namespace: istio-system
spec:
  accessLogging:
  - providers:
    - name: envoy
EOF
```

### LAB 2-1. 90:10 가중치 분배

```bash
cat <<'EOF' | kubectl apply -f -
apiVersion: networking.istio.io/v1
kind: DestinationRule
metadata:
  name: helloworld
  namespace: netlab
spec:
  host: helloworld
  subsets:
  - name: v1
    labels:
      version: v1
  - name: v2
    labels:
      version: v2
---
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata:
  name: helloworld
  namespace: netlab
spec:
  hosts:
  - helloworld
  http:
  - route:
    - destination:
        host: helloworld
        subset: v1
      weight: 90
    - destination:
        host: helloworld
        subset: v2
      weight: 10
EOF
sleep 3
for i in $(seq 1 100); do k curl -s helloworld:5000/hello; done | awk '{print $3}' | sort | uniq -c
istioctl pc clusters "$CURL.netlab" --fqdn helloworld.netlab.svc.cluster.local
```

출력 예시:
```text
     91 v1,
      9 v2,
SERVICE FQDN                          PORT SUBSET DIRECTION TYPE DESTINATION RULE
helloworld.netlab.svc.cluster.local   5000 -      outbound  EDS  helloworld.netlab
helloworld.netlab.svc.cluster.local   5000 v1     outbound  EDS  helloworld.netlab
helloworld.netlab.svc.cluster.local   5000 v2     outbound  EDS  helloworld.netlab
```

100건이라 90:10에서 몇 건 벗어나는 것이 정상입니다. subset마다 cluster가 하나씩 생긴 것을 확인합니다.

### LAB 2-2. 사건: subset 이름 오타

```bash
kubectl -n netlab patch virtualservice helloworld --type=json \
  -p='[{"op":"replace","path":"/spec/http/0/route/1/destination/subset","value":"v3"}]'
istioctl analyze -n netlab
for i in $(seq 1 30); do k curl -s -o /dev/null -w '%{http_code}\n' helloworld:5000/hello; done | sort | uniq -c
```

출력 예시:
```text
Error [IST0101] (VirtualService netlab/helloworld) Referenced host+subset in destinationrule not found: "helloworld+v3"
     27 200
      3 503
```

클러스터 없이 파일만으로도 같은 오류를 미리 잡을 수 있습니다. `istioctl analyze --use-kube=false -A svc.yaml vs-dr.yaml`처럼 Service와 VirtualService·DestinationRule 파일을 함께 넘깁니다(`-A`를 빼면 `default` namespace만 검사해서 netlab 오류를 놓칩니다). 이 리포 작성 시 istioctl 1.32.1로 실제 실행해 위와 같은 IST0101 메시지를 확인했습니다.

10%에 해당하는 요청이 **존재하지 않는 cluster**로 가서 503(response flag `NC`, no cluster)이 됩니다. Kubernetes는 오타를 거절하지 않으므로 `istioctl analyze`를 적용 전후로 돌리는 습관이 필요합니다. 원복:

```bash
kubectl -n netlab patch virtualservice helloworld --type=json \
  -p='[{"op":"replace","path":"/spec/http/0/route/1/destination/subset","value":"v2"}]'
```

### LAB 2-3. timeout

```bash
k curl -s -o /dev/null -w 'no-policy %{http_code} %{time_total}s\n' httpbin:8000/delay/3

cat <<'EOF' | kubectl apply -f -
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata:
  name: httpbin
  namespace: netlab
spec:
  hosts:
  - httpbin
  http:
  - timeout: 1s
    route:
    - destination:
        host: httpbin
        port:
          number: 8000
EOF
sleep 3
k curl -s -w '\ntimeout-1s %{http_code} %{time_total}s\n' httpbin:8000/delay/3
```

출력 예시:
```text
no-policy 200 3.01s
upstream request timeout
timeout-1s 504 1.00s
```

`upstream request timeout` 본문과 504는 **curl 쪽 sidecar가 만든 응답**입니다. httpbin 앱은 3초 뒤 응답을 끝까지 만들지만 받을 사람이 이미 떠났습니다.

### LAB 2-4. retry와 시도 수 세기

```bash
cat <<'EOF' | kubectl apply -f -
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata:
  name: httpbin
  namespace: netlab
spec:
  hosts:
  - httpbin
  http:
  - timeout: 1s
    retries:
      attempts: 2
      perTryTimeout: 400ms
      retryOn: 5xx,connect-failure,reset
    route:
    - destination:
        host: httpbin
        port:
          number: 8000
EOF
sleep 3
HB=$(kubectl -n netlab get pod -l app=httpbin -o jsonpath='{.items[0].metadata.name}')
SINCE=$(date -u +%Y-%m-%dT%H:%M:%SZ)

for i in $(seq 1 10); do k curl -s -o /dev/null -w '%{http_code}\n' httpbin:8000/status/503; done | sort | uniq -c
sleep 2
kubectl -n netlab logs "$HB" -c istio-proxy --since-time="$SINCE" | grep -c '"GET /status/503'
k curl -s -o /dev/null -w 'delay %{http_code} %{time_total}s\n' httpbin:8000/delay/3
```

출력 예시:
```text
     10 503
30
delay 504 1.00s
```

클라이언트는 10건 보냈지만 httpbin은 **30건**을 받았습니다(1 + retry 2). 성공하지 못하는 오류에 retry를 걸면 부하만 3배가 됩니다. `retryOn`에서 `5xx`를 빼고 다시 세어 보면 10이 됩니다.

> Istio는 VirtualService가 없어도 기본 retry(2회, 연결 실패·reset 계열)를 겁니다. 503 응답 자체는 기본값으로 다시 보내지 않습니다.

### LAB 2-5. 장애 주입 (header가 있는 요청만)

```bash
cat <<'EOF' | kubectl apply -f -
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata:
  name: httpbin
  namespace: netlab
spec:
  hosts:
  - httpbin
  http:
  - match:
    - headers:
        x-test:
          exact: fault
    fault:
      abort:
        httpStatus: 503
        percentage:
          value: 50
      delay:
        fixedDelay: 2s
        percentage:
          value: 100
    route:
    - destination:
        host: httpbin
        port:
          number: 8000
  - route:
    - destination:
        host: httpbin
        port:
          number: 8000
EOF
sleep 3
for i in $(seq 1 10); do
  k curl -s -o /dev/null -H 'x-test: fault' -w '%{http_code} %{time_total}\n' httpbin:8000/get
done | awk '{c[$1]++; t+=$2} END {for (s in c) print s, c[s]; printf "avg %.2fs\n", t/NR}'
k curl -s -o /dev/null -w 'normal %{http_code} %{time_total}s\n' httpbin:8000/get
k curl -s -H 'x-test: fault' httpbin:8000/get | head -1
```

출력 예시:
```text
200 5
503 5
avg 2.01s
normal 200 0.01s
fault filter abort
```

delay가 먼저 적용되고 그다음 abort가 적용됩니다. 503 응답도 2초 걸린 이유입니다. header가 없는 일반 요청은 영향이 없습니다. 이렇게 match로 범위를 좁혀야 실험이 다른 사람의 요청을 망치지 않습니다.

### LAB 2-6. 같은 분배를 Gateway API로

```bash
kubectl -n netlab delete virtualservice helloworld
kubectl -n netlab delete destinationrule helloworld
cat <<'EOF' | kubectl apply -f -
apiVersion: v1
kind: Service
metadata:
  name: helloworld-v1
  namespace: netlab
spec:
  selector: {app: helloworld, version: v1}
  ports: [{name: http, port: 5000}]
---
apiVersion: v1
kind: Service
metadata:
  name: helloworld-v2
  namespace: netlab
spec:
  selector: {app: helloworld, version: v2}
  ports: [{name: http, port: 5000}]
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: helloworld-mesh
  namespace: netlab
spec:
  parentRefs:
  - group: ""
    kind: Service
    name: helloworld
    port: 5000
  rules:
  - backendRefs:
    - name: helloworld-v1
      port: 5000
      weight: 90
    - name: helloworld-v2
      port: 5000
      weight: 10
    timeouts:
      request: 2s
EOF
sleep 3
for i in $(seq 1 100); do k curl -s helloworld:5000/hello; done | awk '{print $3}' | sort | uniq -c
```

출력 예시:
```text
     89 v1,
     11 v2,
```

`parentRefs`가 Gateway가 아니라 **Service**입니다. 이것이 mesh 내부(east-west) 라우팅을 Gateway API로 쓰는 GAMMA 방식입니다.

### 정리

```bash
kubectl -n netlab delete httproute helloworld-mesh
kubectl -n netlab delete svc helloworld-v1 helloworld-v2
kubectl -n netlab delete virtualservice httpbin
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 정책은 부르는 쪽 sidecar에서 적용 | sidecar 없는 클라이언트는 분배·timeout·retry 무시 | 클라이언트 쪽 주입 확인 |
| subset은 DR에 있어야 함 | 오타·누락 시 일부 요청 503(NC) | 적용 전후 `istioctl analyze` |
| retry는 부하를 곱함 | 계층마다 retry 3회면 3×3=9배 | retry는 한 계층에서만, 비멱등 요청(POST)은 끔 |
| timeout < perTryTimeout×시도 | 마지막 시도가 잘림 | 시도 횟수 × perTry ≤ timeout으로 계산 |
| 앱 자체 timeout과 중복 | 앱이 먼저 끊으면 sidecar 설정은 의미 없음 | 바깥쪽이 더 길게 |
| 가중치는 요청 단위 | 같은 사용자가 v1·v2를 오감 | 고정이 필요하면 header/cookie match 또는 consistentHash |
| VirtualService와 HTTPRoute 혼용 | 같은 host에 둘 다 걸면 결과 예측 어려움 | 한 host는 한 방식으로 |
| fault는 HTTP에서만 | TCP 서비스에는 delay/abort 불가 | 서비스 port를 HTTP로 인식시키기 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 분배 비율이 전혀 안 바뀜 | 클라이언트 sidecar 존재, VirtualService `hosts`가 호출 이름과 맞는지, `istioctl pc routes` |
| 일부 요청만 503, flag `NC` | 없는 subset. `istioctl analyze`의 IST0101 |
| 504 `upstream request timeout` | VirtualService timeout 값, 앱 실제 처리 시간 |
| 503 flag `URX` | retry 횟수 소진. 앱 로그에서 같은 요청의 시도 수 |
| 503 flag `UO` | DestinationRule 연결 제한(circuit breaker) 초과 |
| 503 `fault filter abort` | VirtualService fault가 남아 있음 |
| 설정 바꿨는데 반영 안 됨 | `istioctl proxy-status`에서 SYNCED인지, 리소스 namespace |

## 확인 문제

1. httpbin 파드에만 sidecar가 있고 curl 파드에는 없습니다. VirtualService timeout 1s가 적용될까요?
2. `timeout: 1s`, `attempts: 2`, `perTryTimeout: 400ms`일 때 `/delay/3`에서 httpbin이 받는 요청은 최대 몇 건일까요?
3. 장애 주입 실험에서 왜 header match를 썼나요?
4. 100건 중 v2가 11건이 나왔습니다. 설정이 틀린 걸까요?

<details><summary>답 보기</summary>

1. 적용되지 않습니다. route·timeout은 부르는 쪽 sidecar의 설정입니다.
2. 3건입니다. 400ms 시도 두 번과 세 번째 시도가 시작된 뒤 1s에서 끊깁니다.
3. 실험 대상 요청만 고장 나게 하려고입니다. match 없이 걸면 같은 서비스를 부르는 모든 요청이 느려지고 실패합니다.
4. 아닙니다. 요청마다 확률로 고르므로 작은 표본에서는 몇 건씩 차이가 납니다. 1,000건 이상에서 비율을 봅니다.

</details>

---

[← I-01 Sidecar](01-sidecar-traffic.md) · [Istio 시작](../README.md) · [다음: I-03 mTLS·인가 →](03-security-mtls-authz.md)
