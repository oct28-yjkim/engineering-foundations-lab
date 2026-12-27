# I-04. Istio Ambient 딥다이브 — sidecar 없이 노드의 ztunnel과 waypoint로

[← I-03 mTLS·인가](03-security-mtls-authz.md) · [Istio 시작](../README.md) · [다음: Istio LAB 과제 →](../labs/README.md)

[공식 문서: Ambient 개요](https://istio.io/latest/docs/ambient/overview/) · [Getting Started](https://istio.io/latest/docs/ambient/getting-started/) · [waypoint 사용](https://istio.io/latest/docs/ambient/usage/waypoint/) · [ztunnel 트래픽 확인](https://istio.io/latest/docs/ambient/usage/troubleshoot-ztunnel/)

Istio의 Ambient 모드에서는 같은 노드의 파드들이 ztunnel을 통해 암호화된 연결을 맺습니다. HTTP 경로에 따라 요청을 나누거나 접근을 제한하려면 해당 서비스에 waypoint를 추가합니다.

이 강의를 마치면:

- ztunnel, waypoint, istio-cni, HBONE이 각각 무엇인지 설명합니다.
- namespace label 하나로 파드 재시작 없이 mesh에 넣고, 파드가 1/1 그대로인 것을 확인합니다.
- L4 정책(ztunnel)과 L7 정책(waypoint)의 차이를 거부 방식(연결 reset vs 403)으로 확인합니다.
- sidecar와 ambient 중 무엇을 고를지 기준을 말할 수 있습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Ambient mode | 집마다 비서 대신 동네 공용 경비실 | 파드마다 별도 프록시를 붙이지 않고 노드의 프록시를 함께 쓰는 방식 |
| ztunnel | 동네 경비실(노드당 1개) | 각 노드에서 파드의 통신을 암호화하고 상대의 신원을 기준으로 연결을 허용하거나 거부하는 프로그램 |
| HBONE | 경비실끼리 쓰는 봉인된 배달 상자 | mTLS 위의 HTTP CONNECT 터널(포트 15008)로 원래 TCP 연결을 실어 나름 |
| waypoint | 특정 건물 전용 안내 데스크 | namespace나 Service 단위로 배치하는 Envoy 파드. HTTP 라우팅·L7 인가·retry 처리 |
| istio-cni (ambient) | 경비실로 가는 배선 | 파드 네트워크 namespace 안에 리다이렉트 규칙을 넣어 트래픽을 ztunnel로 보냄 |
| `istio.io/dataplane-mode=ambient` | 경비 서비스 가입 | namespace/파드 label. 붙이는 즉시 적용(재시작 불필요) |
| `istio.io/use-waypoint` | 안내 데스크 경유 신청 | 이 namespace/Service로 가는 트래픽은 지정한 waypoint를 거치게 함 |

## 2. 구조

**그림 4-1. 물리 구조: 노드별 ztunnel과 waypoint 파드**

```mermaid
flowchart LR
    subgraph N1["노드 A"]
        C["curl 파드<br/>1/1, sidecar 없음"] --> Z1["ztunnel<br/>L4 · mTLS"]
    end
    subgraph N2["노드 B"]
        Z2["ztunnel"] --> H["httpbin 파드<br/>1/1"]
        W["waypoint 파드<br/>Envoy · L7"]
    end
    Z1 -->|HBONE :15008<br/>waypoint 없음| Z2
    Z1 -->|HBONE| W
    W -->|HBONE| Z2
    ISTIOD["istiod"] -. 워크로드 정보·인증서 .-> Z1
    ISTIOD -. 워크로드 정보·인증서 .-> Z2
    ISTIOD -. xDS .-> W
```

**그림 4-2. 논리 구조: ambient 표식과 L4·L7 정책 위치**

```mermaid
flowchart LR
    NSL["namespace 라벨<br/>istio.io/dataplane-mode=ambient"] -->|"트래픽 가로채기"| ZT["ztunnel<br/>L4: mTLS · 신원 · 포트"]
    WPL["라벨 istio.io/use-waypoint"] -->|"이 서비스는 waypoint 경유"| WP["waypoint (Gateway 리소스)<br/>L7: 경로 · 메서드 · retry"]
    L4P["AuthorizationPolicy<br/>L4 조건만"] -->|"집행"| ZT
    L7P["AuthorizationPolicy<br/>targetRefs: waypoint"] -->|"집행"| WP
    ZT -->|"HBONE"| WP
```

| 구성 | 배치 | 하는 일 | 못 하는 일 |
| --- | --- | --- | --- |
| ztunnel | DaemonSet(노드당 1) | mTLS, SPIFFE 신원, L4 인가(신원·포트·IP), TCP 지표 | HTTP 경로·메서드 판단, retry, header 조작 |
| waypoint | Deployment(namespace/서비스 단위) | sidecar Envoy가 하던 L7 기능 거의 전부 | 없으면 L7 기능 자체가 없음 |
| istio-cni | DaemonSet | 파드 트래픽을 같은 노드 ztunnel로 돌리는 규칙 설치 | |
| istiod | Deployment | ztunnel에 워크로드 정보(WDS)와 인증서, waypoint에 xDS 전달 | |

sidecar와 비교:

| 항목 | Sidecar (I-01) | Ambient L4만 | Ambient + waypoint |
| --- | --- | --- | --- |
| 파드 안 Envoy | 있음(2/2) | 없음(1/1) | 없음(1/1) |
| 적용·해제 | 파드 재시작 필요 | label만, 재시작 불필요 | label만 |
| mTLS·신원 | O | O | O |
| L4 인가 | O | O (ztunnel) | O |
| L7 인가·라우팅·retry·fault | O | X | O (waypoint) |
| 리소스 | 파드 수에 비례 | 노드 수에 비례 | 노드 수 + waypoint 수 |
| L7 홉 | 클라이언트·서버 양쪽 Envoy | 없음 | waypoint 1번 |

## 3. 동작 흐름: curl → httpbin (waypoint 있음)

**그림 4-3. 동작 흐름: curl → httpbin, waypoint 전후**

```mermaid
sequenceDiagram
    autonumber
    participant C as curl 앱
    participant ZA as 노드 A ztunnel
    participant W as waypoint (Envoy)
    participant ZB as 노드 B ztunnel
    participant H as httpbin 앱
    C->>ZA: TCP 연결 httpbin:8000 (istio-cni가 ztunnel로 돌림)
    Note over ZA: 목적지 Service에 use-waypoint 있음 → waypoint로
    ZA->>W: HBONE(mTLS, 신원 sa/curl) 터널 안에 원래 연결
    Note over W: HTTP 해석 → L7 AuthorizationPolicy · HTTPRoute · retry
    W->>ZB: HBONE(mTLS, 신원 sa/waypoint)
    Note over ZB: L4 정책 검사(보낸 쪽 = waypoint)
    ZB->>H: 평문 TCP로 Pod에 전달
    H-->>C: 응답(역순)
```

- waypoint가 없으면 2단계에서 노드 B ztunnel로 바로 갑니다(HTTP는 해석하지 않음).
- waypoint를 쓰면 **서버 쪽 ztunnel이 보는 상대 신원은 waypoint**입니다. "curl만 허용"은 waypoint에 걸어야 합니다.

## 4. 기능 한눈에

| 기능 | 명령·설정 |
| --- | --- |
| 설치 | `istioctl install --set profile=ambient --skip-confirmation` |
| namespace 편입 | `kubectl label ns ambient-lab istio.io/dataplane-mode=ambient` |
| 파드 하나 제외 | 파드 label `istio.io/dataplane-mode=none` |
| 편입 상태 보기 | `istioctl ztunnel-config workloads` |
| ztunnel 인증서 | `istioctl ztunnel-config certificate` |
| waypoint 만들기+연결 | `istioctl waypoint apply -n ambient-lab --enroll-namespace --wait` |
| waypoint 목록·상태 | `istioctl waypoint list -n ambient-lab`, `istioctl waypoint status` |
| L4 정책 | AuthorizationPolicy `selector` + source/port 조건만 |
| L7 정책 | AuthorizationPolicy `targetRefs: Service` (waypoint가 집행) |
| L7 라우팅 | HTTPRoute `parentRefs: Service` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　메시 참여 범위와 경유 지점 → 요청 경로에서 적용된 정책

1. **Skydive에 요청** “이 실습에서 ‘메시 참여 범위와 경유 지점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 클러스터의 현재 컨텍스트를 확인하세요. 변경 전 상태를 기록하고 아래 절차를 한 묶음씩 진행하세요. 첫 실습은 ‘LAB 4-1. ambient 설치’입니다.
3. **결과 확인** 파드 UID를 편입 전후로 비교하고, 두 HBONE 표시와 실제 요청의 송수신 신원을 함께 확인하세요. Skydive에 “내 결과와 아래 재검증 기록을 비교하고, 차이가 있으면 처음 달라진 단계에서 멈춰 줘.”라고 요청하세요.

**마무리 질문** 이미 실행 중인 파드가 있는 namespace에 ambient label을 붙였습니다. 파드를 재시작해야 하나요?

실행기 계획 · 실행 후 직접 확인 10 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

처음이라면 [I-01의 도구 설치](01-sidecar-traffic.md)까지 진행해 `~/netlab`에 kind·kubectl과 Istio 샘플을 준비합니다. I-01~03과 **다른 새 클러스터**에서 합니다.

### LAB 4-1. ambient 설치

```bash
export PATH=$HOME/netlab/bin:$HOME/netlab/istio-1.32.1/bin:$PATH
cd ~/netlab
cat > kind-ambient.yaml <<'EOF'
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
name: ambient-lab
nodes:
- role: control-plane
- role: worker
EOF
kind create cluster --config kind-ambient.yaml --image kindest/node:v1.35.0

kubectl get crd gateways.gateway.networking.k8s.io >/dev/null 2>&1 || \
  kubectl apply --server-side -f https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.6.1/standard-install.yaml
istioctl install --set profile=ambient --skip-confirmation
kubectl -n istio-system get ds,deploy
kubectl -n istio-system rollout status ds/istio-cni-node --timeout=180s &&
kubectl -n istio-system rollout status ds/ztunnel --timeout=180s
```

출력 예시:
```text
✔ Istio core installed ⛵️
✔ Istiod installed 🧠
✔ CNI installed 🪢
✔ Ztunnel installed 🔒
✔ Installation complete
NAME                            DESIRED   CURRENT   READY   ...
daemonset.apps/istio-cni-node   2         2         2
daemonset.apps/ztunnel          2         2         2
NAME                     READY   UP-TO-DATE   AVAILABLE
deployment.apps/istiod   1/1     1            1
```

노드 2개라 ztunnel·istio-cni가 2개씩입니다. ingress gateway는 ambient profile에 없습니다.

<a id="lab-recheck"></a>

### LAB 4-2. 재시작 없이 mesh에 넣기

> **재검증 통과 · 2026-12-27**　curl과 httpbin 파드의 UID가 유지됐고 두 파드 모두 HBONE으로 바뀌었습니다. HTTP 200 요청의 로그에 `sa/curl`과 `sa/httpbin`이 함께 찍혔습니다. [Ubuntu 실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043369228/job/160917101707)

```bash
kubectl create ns ambient-lab
kubectl -n ambient-lab apply -f istio-1.32.1/samples/httpbin/httpbin.yaml
kubectl -n ambient-lab apply -f istio-1.32.1/samples/curl/curl.yaml
kubectl -n ambient-lab wait --for=condition=Ready pod --all --timeout=180s

pod_ids() { kubectl -n ambient-lab get pods -o custom-columns=UID:.metadata.uid --no-headers | sort; }
before=$(pod_ids)
kubectl label ns ambient-lab istio.io/dataplane-mode=ambient
kubectl -n ambient-lab get pods
for i in {1..30}; do
  mesh=$(istioctl ztunnel-config workloads)
  if grep -Eq '^ambient-lab +curl-.*HBONE' <<< "$mesh" &&
     grep -Eq '^ambient-lab +httpbin-.*HBONE' <<< "$mesh"; then break; fi
  sleep 2
done
grep -E 'NAMESPACE|ambient-lab' <<< "$mesh"
[ -n "$before" ] && [ "$before" = "$(pod_ids)" ] &&
grep -Eq '^ambient-lab +curl-.*HBONE' <<< "$mesh" &&
grep -Eq '^ambient-lab +httpbin-.*HBONE' <<< "$mesh"
```

출력 예시:
```text
namespace/ambient-lab labeled
NAME                       READY   STATUS    RESTARTS   AGE
curl-6b9c8d7f8d-abcde      1/1     Running   0          60s
httpbin-6f8c9d7b5c-fghij   1/1     Running   0          60s
NAMESPACE    POD NAME                   ADDRESS      NODE                    WAYPOINT PROTOCOL
ambient-lab  curl-6b9c8d7f8d-abcde      10.244.1.5   ambient-lab-worker      None     HBONE
ambient-lab  httpbin-6f8c9d7b5c-fghij   10.244.1.6   ambient-lab-worker      None     HBONE
```

RESTARTS 0, READY 1/1인데 PROTOCOL이 **HBONE**입니다. 이미 mTLS로 통신합니다.

```bash
CURL=$(kubectl -n ambient-lab get pod -l app=curl -o jsonpath='{.items[0].metadata.name}')
k() { kubectl -n ambient-lab exec "$CURL" -- "$@"; }
(
  set -e -o pipefail
  k curl -sS -o /dev/null -w '%{http_code}\n' httpbin:8000/get | grep -x 200
  for i in {1..20}; do
    logs=$(kubectl -n istio-system logs -l app=ztunnel --all-containers --since=1m --tail=-1)
    pair=$(grep 'src.identity=.*ambient-lab/sa/curl' <<< "$logs" |
           grep 'dst.identity=.*ambient-lab/sa/httpbin' | tail -1) && break
    sleep 1
  done
  tr ' ' '\n' <<< "$pair" | grep -E 'src.identity|dst.identity|direction'
)
```

```text
200
direction="inbound"
src.identity="spiffe://cluster.local/ns/ambient-lab/sa/curl"
dst.identity="spiffe://cluster.local/ns/ambient-lab/sa/httpbin"
```

두 파드 UID가 그대로이고 둘 다 HBONE으로 바뀌었는지 확인합니다. 요청을 처리한 노드의 ztunnel 로그 한 줄에서 양쪽 SPIFFE 신원을 함께 찾아야 합니다. WSL에서 CNI 로그에 `--set-xmark` 오류가 뜨면 해당 커널에서 실습을 중단하고 일반 Linux 실습 VM에서 다시 시도합니다.

### LAB 4-3. L4 정책 (ztunnel이 집행)

```bash
kubectl -n ambient-lab create sa other
kubectl -n ambient-lab run other --image=curlimages/curl:8.23.0 \
  --overrides='{"spec":{"serviceAccountName":"other"}}' --command -- sleep 3600
kubectl -n ambient-lab wait --for=condition=Ready pod/other --timeout=120s

cat <<'EOF' | kubectl apply -f -
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: httpbin-l4
  namespace: ambient-lab
spec:
  selector:
    matchLabels:
      app: httpbin
  action: ALLOW
  rules:
  - from:
    - source:
        principals:
        - cluster.local/ns/ambient-lab/sa/curl
EOF
sleep 5
k curl -s -o /dev/null -w 'curl  %{http_code}\n' httpbin:8000/get
kubectl -n ambient-lab exec other -- curl -s -o /dev/null -w 'other %{http_code}\n' httpbin:8000/get; echo "exit=$?"
```

출력 예시:
```text
curl  200
other 000
command terminated with exit code 56
exit=56
```

ztunnel은 HTTP를 모르므로 403을 만들 수 없습니다. **연결을 끊는 것**이 L4 거부입니다.

### LAB 4-4. 사건: waypoint 없이 L7 규칙을 걸면

```bash
kubectl -n ambient-lab patch authorizationpolicy httpbin-l4 --type=merge \
  -p '{"spec":{"rules":[{"from":[{"source":{"principals":["cluster.local/ns/ambient-lab/sa/curl"]}}],"to":[{"operation":{"methods":["GET"]}}]}]}}'
sleep 5
k curl -s -o /dev/null -w 'curl GET %{http_code}\n' httpbin:8000/get; echo "exit=$?"
kubectl -n istio-system logs ds/ztunnel --all-containers --since=1m | grep -m1 -E 'policy rejection|RBAC'
```

출력 예시:
```text
curl GET 000
command terminated with exit code 56
exit=56
... error="connection closed due to policy rejection: allow policies exist, but none allowed" ...
```

ztunnel은 `methods: GET` 같은 L7 조건을 판단할 수 없어 **그 규칙을 버립니다.** ALLOW 규칙이 사라지니 허용 대상이 없어져 정상 요청까지 끊깁니다. L7 조건이 필요하면 waypoint가 있어야 합니다. 정책을 지우고 다음으로 갑니다.

```bash
kubectl -n ambient-lab delete authorizationpolicy httpbin-l4
```

### LAB 4-5. waypoint 추가와 L7 정책

```bash
istioctl waypoint apply -n ambient-lab --enroll-namespace --wait
kubectl -n ambient-lab get gateway,pods
istioctl ztunnel-config workloads | grep -E 'NAMESPACE|httpbin'
```

출력 예시:
```text
✅ waypoint ambient-lab/waypoint applied
✅ namespace ambient-lab labeled with "istio.io/use-waypoint: waypoint"
NAME                                         CLASS            ADDRESS        PROGRAMMED
gateway.gateway.networking.k8s.io/waypoint   istio-waypoint   10.96.180.12   True
NAME                        READY   STATUS
curl-6b9c8d7f8d-abcde       1/1     Running
httpbin-6f8c9d7b5c-fghij    1/1     Running
other                       1/1     Running
waypoint-7d8c9b6f5d-qrstu   1/1     Running
NAMESPACE    POD NAME                   ADDRESS      NODE                 WAYPOINT  PROTOCOL
ambient-lab  httpbin-6f8c9d7b5c-fghij   10.244.1.6   ambient-lab-worker   waypoint  HBONE
```

waypoint도 Gateway API의 Gateway(`istio-waypoint` 클래스)입니다. 이제 L7 정책을 **Service 대상(targetRefs)**으로 겁니다.

```bash
cat <<'EOF' | kubectl apply -f -
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: httpbin-l7
  namespace: ambient-lab
spec:
  targetRefs:
  - kind: Service
    group: ""
    name: httpbin
  action: ALLOW
  rules:
  - from:
    - source:
        principals:
        - cluster.local/ns/ambient-lab/sa/curl
    to:
    - operation:
        methods:
        - GET
EOF
sleep 5
k curl -s -o /dev/null -w 'curl GET   %{http_code}\n' httpbin:8000/get
k curl -s -o /dev/null -w 'curl POST  %{http_code}\n' -X POST httpbin:8000/post
kubectl -n ambient-lab exec other -- curl -s -o /dev/null -w 'other GET  %{http_code}\n' httpbin:8000/get
k curl -s -X POST httpbin:8000/post; echo
```

출력 예시:
```text
curl GET   200
curl POST  403
other GET  403
RBAC: access denied
```

이번에는 거부가 **403**입니다. waypoint(Envoy)가 HTTP를 읽고 거절했기 때문입니다. sidecar(I-03)와 같은 결과를 파드 안 Envoy 없이 얻었습니다.

### LAB 4-6. waypoint로 L7 라우팅

```bash
kubectl -n ambient-lab apply -f istio-1.32.1/samples/helloworld/helloworld.yaml
kubectl -n ambient-lab rollout status deploy/helloworld-v2
cat <<'EOF' | kubectl apply -f -
apiVersion: v1
kind: Service
metadata: {name: helloworld-v1, namespace: ambient-lab}
spec: {selector: {app: helloworld, version: v1}, ports: [{name: http, port: 5000}]}
---
apiVersion: v1
kind: Service
metadata: {name: helloworld-v2, namespace: ambient-lab}
spec: {selector: {app: helloworld, version: v2}, ports: [{name: http, port: 5000}]}
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata: {name: helloworld, namespace: ambient-lab}
spec:
  parentRefs:
  - {group: "", kind: Service, name: helloworld, port: 5000}
  rules:
  - backendRefs:
    - {name: helloworld-v1, port: 5000, weight: 90}
    - {name: helloworld-v2, port: 5000, weight: 10}
EOF
sleep 5
for i in $(seq 1 100); do k curl -s helloworld:5000/hello; done | awk '{print $3}' | sort | uniq -c
```

출력 예시:
```text
     92 v1,
      8 v2,
```

waypoint를 지우면(`istioctl waypoint delete -n ambient-lab waypoint`) 이 분배는 사라지고 Service 기본 분배(약 50:50)로 돌아갑니다. L4 mTLS는 그대로 유지됩니다.

### 정리

```bash
kind delete cluster --name ambient-lab
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| ztunnel은 L7을 모름 | L7 조건 정책은 규칙이 버려져 거부로 바뀜 | L7 정책은 waypoint + `targetRefs` |
| L4 거부는 연결 끊김 | 클라이언트는 403 대신 reset/timeout을 봄 | 클라이언트 오류 처리·로그에서 ztunnel 확인 |
| waypoint 뒤 신원이 바뀜 | 서버 쪽 ztunnel은 상대를 waypoint SA로 봄 | 클라이언트 기준 정책은 waypoint에 |
| waypoint는 별도 파드 | 단일 waypoint 장애 시 그 namespace L7 트래픽 실패 | replica 2개 이상, HPA |
| CNI 호환 | 일부 CNI·정책 엔진과 리다이렉트 충돌 | 공식 플랫폼 문서 확인(Cilium은 별도 설정 필요) |
| sidecar와 같은 파드 혼용 | 둘 다 붙으면 동작이 섞여 원인 추적 어려움 | namespace 단위로 한쪽만 |
| 클러스터 간·VM | 기능 지원 범위가 sidecar보다 좁은 영역이 있음 | 해당 버전 기능 표 확인 |
| 노드 커널 요구 | 리다이렉트에 필요한 커널 기능 | kind·WSL2는 대체로 동작, 오래된 커널은 확인 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `ztunnel-config workloads`에 PROTOCOL `TCP` | namespace label 오타, 파드의 `istio.io/dataplane-mode=none`, istio-cni 로그 |
| exit 56 (reset) | L4 정책 거부 또는 L7 규칙이 waypoint 없이 걸림. ztunnel 로그의 `policy rejection` |
| 403 `RBAC: access denied` | waypoint의 L7 정책. `kubectl -n ambient-lab logs deploy/waypoint` |
| L7 정책이 전혀 안 먹음 | `targetRefs` 대신 `selector`를 씀, `use-waypoint` label 없음 |
| HTTPRoute 분배가 안 됨 | waypoint 존재, HTTPRoute `parentRefs`가 Service인지, `istioctl waypoint status` |
| ztunnel 로그 확인 | `kubectl -n istio-system logs ds/ztunnel` 의 `src.identity`/`dst.identity`/`error` |

## 확인 문제

1. 이미 실행 중인 파드가 있는 namespace에 ambient label을 붙였습니다. 파드를 재시작해야 하나요?
2. ambient에서 "curl의 GET만 허용" 정책을 걸었더니 GET까지 끊겼습니다. 이유는?
3. waypoint를 쓸 때 httpbin 쪽 ztunnel에 "curl SA만 허용" L4 정책을 걸면 어떻게 될까요?
4. 서비스 1,000개 중 30개만 HTTP 라우팅이 필요합니다. sidecar와 ambient 중 무엇이 자원을 덜 쓸까요?

<details><summary>답 보기</summary>

1. 아닙니다. istio-cni가 실행 중인 파드의 트래픽도 ztunnel로 돌립니다. READY는 1/1 그대로입니다.
2. waypoint가 없어서 ztunnel이 L7 조건(`methods`)이 든 규칙을 버렸고, 허용 규칙이 없어져 전부 거부됐습니다.
3. 정상 요청도 끊깁니다. waypoint를 거친 요청의 상대 신원은 waypoint SA라서 curl 명단에 맞지 않습니다.
4. ambient입니다. ztunnel은 노드 수만큼, waypoint는 L7이 필요한 30개 서비스(또는 그 namespace)에만 둡니다. sidecar는 1,000개 서비스의 모든 파드에 Envoy가 붙습니다.

</details>

---

[← I-03 mTLS·인가](03-security-mtls-authz.md) · [Istio 시작](../README.md) · [다음: Istio LAB 과제 →](../labs/README.md)
