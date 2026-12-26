# Cilium Gateway API 심화 과제

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 클러스터 내부 접근과 외부에 공개한 경로가 어떤 조건에서 연결되는지 봅니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 내부 서비스 응답과 게이트웨이 주소의 응답을 비교합니다. Gateway와 Route의 수락 상태도 확인하세요. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[시작](../README.md) · [주차 계획](../curriculum.md) · [운영 진단](../../project/operations.md)

강의 LAB을 따라 한 뒤, 이번에는 **설정을 직접 바꾸고 결과를 예측한 다음 확인**합니다. 모든 과제는 [C-01](../lessons/01-gateway-api-first-route.md#5-lab)~[C-03](../lessons/03-policy-hubble-troubleshooting.md#5-lab) LAB이 끝난 클러스터(`cilium-lab`, namespace `netlab`, Gateway `web-gw`)에서 시작합니다.

```bash
export PATH=$HOME/netlab/bin:$PATH
cd ~/netlab
kubectl config current-context        # kind-cilium-lab 이어야 함
kubectl -n netlab get gateway,httproute
```

예상 출력:

```text
kind-cilium-lab
NAME                                       CLASS    ADDRESS      PROGRAMMED   AGE
gateway.gateway.networking.k8s.io/web-gw   cilium   172.18.0.3   True         1h
NAME                                         HOSTNAMES              AGE
httproute.gateway.networking.k8s.io/web                             1h
httproute.gateway.networking.k8s.io/http-redirect  ["web.netlab.local"]   40m
```

| 과제 | 시작점 | 핵심 |
| --- | --- | --- |
| [C-L1](#c-l1--설치와-정상-경로) | C-01 LAB 끝 | 같은 포트에 hostname이 다른 listener 추가 |
| [C-L2](#c-l2--라우팅과-tls) | C-02 LAB 끝 | 카나리 비율 변경, 인증서 교체, 참조 허락 회수 |
| [C-L3](#c-l3--경계와-진단) | C-03 LAB 끝 | 정책으로 막고 Hubble로 찾기, 사건 두 개 복구 |

## C-L1 — 설치와 정상 경로

**목표:** listener 하나에 route 하나였던 구성을 "hostname별 listener + route"로 늘리고, 다른 hostname 요청이 섞이지 않는지 확인합니다.

**바꿀 것:** `web-gw`에 `admin.netlab.local` 전용 listener를 같은 8080 포트로 추가하고, 그 listener에만 붙는 route를 만듭니다.

```bash
kubectl -n netlab patch gateway web-gw --type=json -p='[
  {"op":"add","path":"/spec/listeners/-","value":
    {"name":"http-admin","port":8080,"protocol":"HTTP","hostname":"admin.netlab.local",
     "allowedRoutes":{"namespaces":{"from":"Same"}}}}]'
cat <<'EOF' | kubectl apply -f -
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata: {name: admin, namespace: netlab}
spec:
  parentRefs: [{name: web-gw, sectionName: http-admin}]
  rules:
  - backendRefs: [{name: echo-v2, port: 8080}]
EOF
kubectl -n netlab wait --for=condition=Programmed gateway/web-gw --timeout=60s
```

**먼저 예측:** `Host: admin.netlab.local`은 어디로? Host 없이 `localhost`는 어디로?

**확인 명령:**

```bash
kubectl -n netlab get gateway web-gw -o json | jq -c '.status.listeners[] | {name, attachedRoutes}'
for i in $(seq 1 20); do curl -s -H 'Host: admin.netlab.local' localhost:8080/; done | sort | uniq -c
for i in $(seq 1 20); do curl -s localhost:8080/; done | sort | uniq -c
```

**통과 기준:**

```text
{"name":"http","attachedRoutes":1}
{"name":"https","attachedRoutes":1}
{"name":"http-admin","attachedRoutes":1}
     20 echo-v2
     18 echo-v1
      2 echo-v2
```

`admin.netlab.local`은 20건 모두 `echo-v2`, `localhost`는 기존 `web` route의 90:10 분배를 그대로 따릅니다(v2 건수는 매번 조금씩 다름). hostname이 있는 listener가 그 이름의 요청을 먼저 가져갑니다.

**재현성 확인:** `kind delete cluster --name cilium-lab` 후 C-01 LAB 1-1~1-4와 이 과제를 다시 실행해 같은 결과가 나오는지 봅니다. 기록에 남긴 명령만으로 다시 만들어지면 통과입니다.

**원복:**

```bash
kubectl -n netlab delete httproute admin
kubectl -n netlab patch gateway web-gw --type=json -p='[{"op":"remove","path":"/spec/listeners/2"}]'
```

## C-L2 — 라우팅과 TLS

### 과제 2-A. 카나리 비율 바꾸기

**목표:** 90:10을 50:50 → 0:100으로 옮기며 실제 건수를 표로 남깁니다.

```bash
canary() {   # canary <v1 weight> <v2 weight>
  kubectl -n netlab get httproute web -o json \
  | jq --argjson a "$1" --argjson b "$2" '
      (.spec.rules[] | select(.backendRefs|length==2) | .backendRefs) =
      [{"name":"echo-v1","port":8080,"weight":$a},{"name":"echo-v2","port":8080,"weight":$b}]' \
  | kubectl apply -f - >/dev/null
  sleep 3
  printf '%3s:%-3s ' "$1" "$2"
  for i in $(seq 1 200); do curl -s localhost:8080/; done | sort | uniq -c | tr '\n' ' '; echo
}
canary 90 10; canary 50 50; canary 0 100; canary 90 10
```

**통과 기준(건수는 대략):**

```text
 90:10   180 echo-v1    20 echo-v2
 50:50   100 echo-v1   100 echo-v2
  0:100  200 echo-v2
 90:10   181 echo-v1    19 echo-v2
```

`0:100`에서 v1이 한 건이라도 나오면 다른 규칙(`/v2`, header 분기)과 순서를 확인합니다. 마지막 줄이 원복입니다.

### 과제 2-B. 인증서 교체

**목표:** 만료일이 다른 새 인증서로 Secret만 바꾸고, Gateway를 다시 만들지 않아도 새 인증서가 나가는지 확인합니다.

```bash
openssl req -newkey rsa:2048 -nodes -keyout web2.key -out web2.csr -subj "/CN=web.netlab.local" 2>/dev/null
printf 'subjectAltName=DNS:web.netlab.local\n' > web2.ext
openssl x509 -req -in web2.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out web2.crt -days 7 -extfile web2.ext 2>/dev/null
before=$(openssl s_client -connect 127.0.0.1:8443 -servername web.netlab.local </dev/null 2>/dev/null | openssl x509 -noout -enddate)
kubectl -n netlab create secret tls web-tls --cert=web2.crt --key=web2.key --dry-run=client -o yaml | kubectl apply -f -
sleep 10
after=$(openssl s_client -connect 127.0.0.1:8443 -servername web.netlab.local </dev/null 2>/dev/null | openssl x509 -noout -enddate)
echo "before $before"; echo "after  $after"
curl -s -o /dev/null -w '%{http_code}\n' --cacert ca.crt --resolve web.netlab.local:8443:127.0.0.1 https://web.netlab.local:8443/v2
```

**통과 기준:** `after`의 `notAfter`가 오늘부터 7일 뒤로 바뀌고, 마지막 요청은 `200`. 같은 CA로 서명했으니 클라이언트는 아무것도 바꿀 필요가 없습니다.

**원복:** C-02 LAB 2-4에서 만든 원래 `web.crt`·`web.key`로 같은 `kubectl create secret ... | kubectl apply -f -`를 실행합니다.

### 과제 2-C. 다른 namespace 참조 허락 회수

**목표:** ReferenceGrant를 지우면 즉시 끊기는지, status에 무엇이 남는지 봅니다.

```bash
kubectl -n shared delete referencegrant allow-netlab-routes
sleep 5
curl -s -w ' %{http_code}\n' localhost:8080/shared
kubectl -n netlab get httproute web -o json | jq -c '.status.parents[0].conditions[] | select(.type=="ResolvedRefs") | {status,reason}'
```

**통과 기준:**

```text
 500
{"status":"False","reason":"RefNotPermitted"}
```

`/shared`만 실패하고 다른 경로는 계속 정상입니다(`curl -s localhost:8080/v2`로 확인).

**원복:** C-02 LAB 2-6의 ReferenceGrant YAML을 다시 적용하고 `curl -s localhost:8080/shared`가 정상 응답인지 확인합니다.

## C-L3 — 경계와 진단

### 과제 3-A. 막고 찾기

**목표:** 정책 하나를 일부러 잘못 넣고, Hubble만 보고 어떤 정책이 무엇을 막았는지 찾습니다.

```bash
cat <<'EOF' | kubectl apply -f -
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata: {name: lab-wrong-port, namespace: netlab}
spec:
  endpointSelector: {matchLabels: {app: echo}}
  ingress:
  - fromEntities: [ingress]
    toPorts: [{ports: [{port: "9090", protocol: TCP}]}]
EOF
sleep 3
curl -s -m 5 -o /dev/null -w '%{http_code}\n' localhost:8080/
hubble observe -n netlab --verdict DROPPED --last 5
```

**통과 기준:** curl이 `503` 또는 timeout(`000`)이고, Hubble에 `(ingress) -> netlab/echo-v1-...:8080 ... Policy denied DROPPED` 줄이 보입니다. 포트 8080이 허용 목록(9090)에 없어서입니다.

**원복:** `kubectl -n netlab delete cnp lab-wrong-port` 후 20건이 다시 정상인지 확인합니다.

### 과제 3-B. 사건 두 개를 4단계로

아래 두 사건을 **하나씩** 만들고, C-03 LAB 3-5의 4단계(선언 → Envoy 설정 → 노드 LB → 흐름)로 원인을 찾습니다.

| 사건 | 만드는 명령 | 4단계 중 처음 이상이 보이는 곳 |
| --- | --- | --- |
| backend 파드 0개 | `kubectl -n netlab scale deploy echo-v1 --replicas=0` | 3단계: 노드 LB에 backend 없음 |
| route가 없는 Service를 가리킴 | 아래 `break_ref` 실행 (가중치 규칙의 `echo-v1`을 `echo-v9`로) | 1단계: `ResolvedRefs False BackendNotFound` |

```bash
break_ref() {
  kubectl -n netlab get httproute web -o json \
  | jq '(.spec.rules[].backendRefs[] | select(.name=="echo-v1")).name = "echo-v9"' \
  | kubectl apply -f -
}
```

```bash
kubectl -n netlab get httproute web -o json | jq -c '.status.parents[0].conditions[] | {type,status,reason}'
kubectl -n netlab get ciliumenvoyconfig cilium-gateway-web-gw -o json | jq -r '.spec.resources[] | select(."@type"|test("Cluster")) | .name'
kubectl -n kube-system exec ds/cilium -- cilium-dbg service list | grep -A3 8080
hubble observe -n netlab --last 10
```

**통과 기준:** 사건마다 "처음 이상이 보인 단계, 그 출력 한 줄, 원복 명령, 원복 후 20건 결과"를 기록합니다.

**원복:** `kubectl -n netlab scale deploy echo-v1 --replicas=2`, route는 같은 jq 식에서 `echo-v9`를 `echo-v1`로 바꿔 다시 적용합니다.

## 정리

```bash
kind delete cluster --name cilium-lab
```

---

[← 주차 계획](../curriculum.md) · [학습 순서](../../learning-path.md) · [다음: Istio I-01 Sidecar →](../../istio/lessons/01-sidecar-traffic.md)
