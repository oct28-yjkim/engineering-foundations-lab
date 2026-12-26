# Istio 심화 과제

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 설정 변경이 각 요청 경로에 언제 반영되는지 살펴봅니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 프록시 주입 여부와 라우팅 규칙, 버전별 실제 응답 수를 대조합니다. 격리된 클러스터가 필요합니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[시작](../README.md) · [주차 계획](../curriculum.md) · [Istio in Action 연결](../istio-in-action.md) · [운영 진단](../../project/operations.md)

강의 LAB을 따라 한 뒤, 이번에는 **설정을 직접 바꾸고 결과를 먼저 예측한 다음 확인**합니다. I-L1~I-L3는 [I-01](../lessons/01-sidecar-traffic.md#5-lab)~[I-03](../lessons/03-security-mtls-authz.md#5-lab) LAB이 끝난 클러스터 `istio-lab`의 namespace `netlab`(curl, other, nomesh, helloworld v1·v2, httpbin)에서, I-L4는 [I-04](../lessons/04-ambient-ztunnel-waypoint.md#5-lab)의 `ambient-lab`에서 시작합니다.

```bash
export PATH=$HOME/netlab/bin:$HOME/netlab/istio-1.32.1/bin:$PATH
cd ~/netlab
kubectl config use-context kind-istio-lab
CURL=$(kubectl -n netlab get pod -l app=curl -o jsonpath='{.items[0].metadata.name}')
k() { kubectl -n netlab exec "$CURL" -c curl -- "$@"; }
istioctl proxy-status | awk 'NR==1 || /netlab/'
```

예상 출력: `netlab`의 모든 프록시가 CDS·LDS·EDS·RDS 칸에 `SYNCED`.

| 과제 | 시작점 | 핵심 |
| --- | --- | --- |
| [I-L1](#i-l1--mesh-전후와-진입) | I-01 LAB 끝 | mesh 밖·안·진입 세 경로를 같은 요청으로 비교 |
| [I-L2](#i-l2--분배와-실패-처리) | I-02 LAB 끝 | header + 가중치 조합, retry 예산 예측 |
| [I-L3](#i-l3--보안) | I-03 LAB 끝 | namespace 기본 거부, 허용/거부 행렬 |
| [I-L4](#i-l4--ambient) | I-04 LAB 끝 | sidecar와 ambient 비교, waypoint 미경유 사건 |

## I-L1 — mesh 전후와 진입

**목표:** 같은 `/hello` 요청을 세 경로로 보내 응답이 같고, 거쳐 간 프록시만 다르다는 것을 증거로 남깁니다.

**먼저 예측:** 세 경로 각각 응답 header에 `x-envoy-upstream-service-time`이 있을까요?

```bash
row() { printf '%-10s %s\n' "$1" "$2"; }
row "mesh 밖"  "$(kubectl -n netlab exec nomesh -- curl -s -D- -o /dev/null helloworld:5000/hello | grep -ci x-envoy)"
row "mesh 안"  "$(k curl -s -D- -o /dev/null helloworld:5000/hello | grep -ci x-envoy)"
GW=$(kubectl -n netlab get svc hello-gw-istio -o jsonpath='{.spec.clusterIP}')
row "진입"     "$(k curl -s -D- -o /dev/null http://$GW/hello | grep -ci x-envoy)"
```

**통과 기준:**

```text
mesh 밖    1
mesh 안    1
진입       1
```

셋 다 받는 쪽 sidecar가 응답에 header를 붙여서 1입니다. 차이는 access log에 있습니다: `kubectl -n netlab logs deploy/helloworld-v1 -c istio-proxy --tail=3`에서 mesh 밖 요청은 `downstream_peer_principal`이 비어 있고(평문), 나머지는 `spiffe://...`가 찍힙니다.

**사건:** 진입 route의 backend 포트를 틀리게 바꿉니다.

```bash
kubectl -n netlab patch httproute hello --type=json -p='[{"op":"replace","path":"/spec/rules/0/backendRefs/0/port","value":5001}]'
sleep 3
k curl -s -o /dev/null -w '%{http_code}\n' http://$GW/hello
kubectl -n netlab get httproute hello -o json | jq -c '.status.parents[0].conditions[] | {type,status,reason}'
istioctl analyze -n netlab
```

**통과 기준:** 상태 코드 `500`, `ResolvedRefs`가 `False`(reason `BackendNotFound`), `analyze`가 포트 문제를 지적. 원인을 status에서 먼저 찾았는지 기록합니다.

**원복:**

```bash
kubectl -n netlab patch httproute hello --type=json -p='[{"op":"replace","path":"/spec/rules/0/backendRefs/0/port","value":5000}]'
for i in $(seq 1 20); do k curl -s http://$GW/hello; done | awk '{print $3}' | sort | uniq -c
```

## I-L2 — 분배와 실패 처리

### 과제 2-A. header 분기 + 가중치

**목표:** `x-tester: yes` header가 있으면 무조건 v2, 없으면 80:20으로 보내는 VirtualService를 직접 씁니다.

```bash
cat <<'EOF' | kubectl apply -f -
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata: {name: helloworld, namespace: netlab}
spec:
  hosts: [helloworld]
  http:
  - match: [{headers: {x-tester: {exact: "yes"}}}]
    route: [{destination: {host: helloworld, subset: v2}}]
  - route:
    - {destination: {host: helloworld, subset: v1}, weight: 80}
    - {destination: {host: helloworld, subset: v2}, weight: 20}
EOF
sleep 3
for i in $(seq 1 20); do k curl -s -H 'x-tester: yes' helloworld:5000/hello; done | awk '{print $3}' | sort | uniq -c
for i in $(seq 1 200); do k curl -s helloworld:5000/hello; done | awk '{print $3}' | sort | uniq -c
```

**통과 기준:** 첫 집계는 `20 v2,`, 두 번째는 v1 약 160건·v2 약 40건. 규칙 순서를 바꾸면(가중치 규칙을 위로) header 요청도 80:20이 되는 것을 확인해 봅니다.

**원복:** I-02 LAB 2-1의 90:10 VirtualService를 다시 적용합니다.

### 과제 2-B. retry 예산 예측과 실측

**목표:** `timeout`·`perTryTimeout`·`attempts`로 시도 수를 먼저 계산하고 access log로 셉니다.

| 설정 | 계산 | 예상 시도 수 |
| --- | --- | --- |
| `timeout: 2s`, `perTryTimeout: 500ms`, `attempts: 5`, `/delay/1` | 시도마다 0.5초에 끊김 → 2초 안에 | 3~4번, client는 504 |

```bash
cat <<'EOF' | kubectl apply -f -
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata: {name: httpbin, namespace: netlab}
spec:
  hosts: [httpbin]
  http:
  - timeout: 2s
    retries: {attempts: 5, perTryTimeout: 500ms, retryOn: 5xx,reset}
    route: [{destination: {host: httpbin, port: {number: 8000}}}]
EOF
sleep 3
HB=$(kubectl -n netlab get pod -l app=httpbin -o jsonpath='{.items[0].metadata.name}')
SINCE=$(date -u +%Y-%m-%dT%H:%M:%SZ)
k curl -s -o /dev/null -w 'client %{http_code} %{time_total}s\n' httpbin:8000/delay/1
sleep 2
echo "upstream 시도: $(kubectl -n netlab logs "$HB" -c istio-proxy --since-time="$SINCE" | grep -c '/delay/1')"
```

**통과 기준:** `client 504 2.0xs`, upstream 시도 3~4. 예측표와 다르면 backoff(기본 25ms부터)를 빼먹지 않았는지 다시 계산합니다.

**원복:** `kubectl -n netlab delete virtualservice httpbin`

## I-L3 — 보안

**목표:** namespace 전체를 기본 거부로 바꾸고, 필요한 호출만 하나씩 열면서 허용/거부 행렬 5칸을 채웁니다.

```bash
kubectl -n netlab delete authorizationpolicy --all
cat <<'EOF' | kubectl apply -f -
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata: {name: deny-all, namespace: netlab}
spec: {}
---
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata: {name: allow-curl-hello, namespace: netlab}
spec:
  selector: {matchLabels: {app: helloworld}}
  action: ALLOW
  rules:
  - from: [{source: {principals: ["cluster.local/ns/netlab/sa/curl"]}}]
    to: [{operation: {methods: ["GET"], paths: ["/hello"]}}]
EOF
sleep 5
code() { kubectl -n netlab exec "$1" -c "${3:-curl}" -- curl -s -o /dev/null -w '%{http_code}' "$2"; }
printf '%-26s %s\n' "curl → helloworld /hello" "$(code "$CURL" helloworld:5000/hello)"
printf '%-26s %s\n' "curl → httpbin /get"      "$(code "$CURL" httpbin:8000/get)"
printf '%-26s %s\n' "other → helloworld /hello" "$(code other helloworld:5000/hello other)"
printf '%-26s %s\n' "nomesh → helloworld /hello" "$(code nomesh helloworld:5000/hello nomesh)"
printf '%-26s %s\n' "curl → helloworld /health" "$(code "$CURL" helloworld:5000/health)"
```

**먼저 예측하고 실행:**

```text
curl → helloworld /hello   200
curl → httpbin /get        403
other → helloworld /hello  403
nomesh → helloworld /hello 000
curl → helloworld /health  403
```

- `httpbin /get` 403: `deny-all`(빈 spec = 아무것도 허용 안 함)에 걸림.
- `nomesh` 000: I-03에서 STRICT mTLS를 켰다면 평문 연결 자체가 끊김(PERMISSIVE로 되돌렸다면 403).
- `/health` 403: 경로가 허용 목록에 없음.

**추가 과제:** `other`가 `httpbin /headers`만 GET할 수 있게 정책 하나를 더 써서 행렬에 한 줄을 추가합니다.

**원복:**

```bash
kubectl -n netlab delete authorizationpolicy deny-all allow-curl-hello
```

## I-L4 — ambient

**시작점:** I-04 LAB이 끝난 `ambient-lab` 클러스터(`kubectl config use-context kind-ambient-lab`).

### 과제 4-A. 같은 앱, 다른 데이터 경로

```bash
CURL=$(kubectl -n ambient-lab get pod -l app=curl -o jsonpath='{.items[0].metadata.name}')
ka() { kubectl -n ambient-lab exec "$CURL" -- "$@"; }
kubectl -n ambient-lab get pods -o custom-columns=NAME:.metadata.name,CONTAINERS:.spec.containers[*].name,RESTARTS:.status.containerStatuses[0].restartCount
istioctl ztunnel-config workloads | grep -E 'NAMESPACE|ambient-lab'
ka curl -s -D- -o /dev/null httpbin:8000/get | grep -i -E '^HTTP|x-envoy|server'
```

**통과 기준:** 파드마다 컨테이너가 앱 하나뿐(`istio-proxy` 없음), RESTARTS 0, PROTOCOL `HBONE`, WAYPOINT `waypoint`. 응답 header의 `server`가 `istio-envoy`이면 waypoint(Envoy)를 거친 것입니다. I-L1의 sidecar 결과와 표로 비교합니다.

### 과제 4-B. 사건 — waypoint를 거치지 않는 L7 정책

```bash
kubectl label ns ambient-lab istio.io/use-waypoint-
sleep 5
istioctl ztunnel-config workloads | grep -E 'NAMESPACE|httpbin'
ka curl -s -o /dev/null -w '%{http_code}\n' -X POST httpbin:8000/post
kubectl -n ambient-lab get authorizationpolicy httpbin-l7 -o json | jq -c '.status.conditions'
```

**통과 기준:** WAYPOINT가 `None`으로 바뀌고, I-04 LAB 4-5에서 막았던 요청이 이제 통과(`200`)합니다. 정책 status에 waypoint에 붙지 않았다는 condition이 보입니다. "정책은 있는데 안 먹는다"의 원인이 **경유 경로**였다는 증거입니다.

**원복:**

```bash
kubectl label ns ambient-lab istio.io/use-waypoint=waypoint
sleep 5
ka curl -s -o /dev/null -w '%{http_code}\n' -X POST httpbin:8000/post     # 다시 403
```

## 정리

```bash
kind delete cluster --name istio-lab
kind delete cluster --name ambient-lab
```

---

[← 주차 계획](../curriculum.md) · [학습 순서](../../learning-path.md) · [다음: 운영 진단 →](../../project/operations.md)
