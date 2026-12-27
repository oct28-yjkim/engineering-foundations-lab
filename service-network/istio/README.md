# Istio — 서비스 사이 통신에 신원·정책·관측을 붙이는 10주

<!-- reading:start -->

<a id="read"></a>

## 앱을 바꾸지 않았는데 요청을 처리하는 경로가 바뀌는 이유는?

**How can traffic change without a new app release?**

**해설 / Reading**　기초 / Basic

요청을 대신 전달하는 프록시가 새 목적지를 선택하면 앱을 다시 배포하지 않아도 트래픽이 바뀝니다.

A proxy can choose a new destination without an app rollout.

정책을 저장한 시각과 실제 요청 경로가 바뀐 시각을 비교해 보세요. 사이드카와 앰비언트 방식은 관찰할 프록시의 위치도 다릅니다.

Compare policy submission with the first changed request. Sidecar and ambient modes put the proxy at different points in the path.

<a id="practice"></a>

**선택 과제 / Optional exercise**　심화 / Advanced

같은 요청에서 사이드카와 ambient의 경로 및 정책 적용 지점을 비교한다.

Trace one request in each mode and locate policy enforcement.

[과제 자료 / Exercise material](lessons/04-ambient-ztunnel-waypoint.md) · [원리 더 읽기 / Further reading](lessons/01-sidecar-traffic.md)

<!-- reading:end -->

---

[전체 지도](../../STUDY_GUIDE.md) › [서비스 네트워킹](../README.md) › Istio

[통합 과정](../README.md) · [주차 계획](curriculum.md) · [심화 과제](labs/README.md) · [Istio in Action 연결](istio-in-action.md) · [운영 진단](../project/operations.md)

**한 줄 요약:** Istio는 **앱 코드를 고치지 않고, 서비스와 서비스 사이에 프록시를 끼워 넣어 "누가 부르는지(신원)·어떻게 보낼지(트래픽 정책)·허락할지(인가)"를 한곳(istiod)에서 정하는 서비스 메시**입니다.

## 1. 이 제품이 하는 일

| 하는 일 | 쉬운 말 | 실제로 쓰는 것 |
| --- | --- | --- |
| 프록시 끼워 넣기 | 파드 옆에 경비원 배치 | sidecar(`istio-proxy`) 또는 ambient의 노드 `ztunnel` |
| 설정 배포 | 본부가 경비원들에게 지침 전달 | istiod → 각 프록시로 xDS |
| 트래픽 정책 | 몇 %를 새 버전으로, 몇 초 기다리고 몇 번 재시도 | `VirtualService`, `DestinationRule`, `HTTPRoute` |
| 신원 | 서비스마다 신분증 발급 | ServiceAccount 기반 SPIFFE ID 인증서 |
| 통신 암호화 | 서비스 사이 대화를 자동으로 잠금 | mTLS, `PeerAuthentication` |
| 허락 | 신분증 보고 출입 허가 | `AuthorizationPolicy` (ALLOW·DENY·CUSTOM) |
| 관측 | 누가 누구를 얼마나 불렀는지 | access log, 메트릭, trace |

## 2. 구조

**그림 0-1. 논리 구조: sidecar 모드와 ambient 모드의 데이터 경로**

```mermaid
flowchart LR
    subgraph CP["control plane"]
      I["istiod<br/>설정 번역 · 인증서 발급"]
    end
    subgraph SC["sidecar 모드"]
      A1["앱 curl"] --> P1["istio-proxy<br/>Envoy"]
      P1 -- mTLS --> P2["istio-proxy<br/>Envoy"] --> A2["앱 helloworld"]
    end
    subgraph AM["ambient 모드"]
      A3["앱"] --> Z1["ztunnel<br/>노드 L4"]
      Z1 -- HBONE mTLS --> W["waypoint<br/>Envoy L7, 필요할 때만"]
      W --> Z2["ztunnel"] --> A4["앱"]
    end
    I -. xDS · 인증서 .-> P1 & P2 & Z1 & Z2 & W
    K[("Kubernetes API<br/>VirtualService · AuthorizationPolicy · Gateway")] --> I
```

sidecar 모드는 파드마다 Envoy를 붙이고, ambient 모드는 노드의 ztunnel이 L4(mTLS·L4 정책)를, 필요한 곳의 waypoint가 L7(HTTP 정책)을 맡습니다. 어느 쪽이든 istiod가 설정과 인증서를 내려 줍니다.

## 3. 딥다이브 강의

| 강의 | 배우는 것 | LAB 핵심 |
| --- | --- | --- |
| [I-01 Sidecar](lessons/01-sidecar-traffic.md) | istiod·sidecar 주입·xDS·Gateway API 진입 | 1/1→2/2 주입, `proxy-config`로 실제 Envoy 설정 읽기 |
| [I-02 트래픽 정책](lessons/02-traffic-policy.md) | VirtualService·DestinationRule, 가중치·timeout·retry·fault | 90:10 건수, retry로 upstream 3배, 장애 주입 |
| [I-03 mTLS·인가](lessons/03-security-mtls-authz.md) | SPIFFE 신원, PeerAuthentication, AuthorizationPolicy | STRICT 전후, 허용/거부 행렬, principal 오타 사건 |
| [I-04 Ambient](lessons/04-ambient-ztunnel-waypoint.md) | ztunnel(L4)·waypoint(L7)·HBONE | 재시작 없는 편입, L4 reset vs L7 403 |

강의마다 쉬운 말 → 구조 → 동작 흐름 → 기능 → 복사해 실행하는 LAB → 제약사항 → 문제 해결 → 확인 문제 순서입니다. 강의 YAML은 `istioctl analyze`(1.32.1)로 검사했습니다. 강의를 끝낸 뒤 [심화 과제](labs/README.md)에서 설정을 직접 바꿔 봅니다.

## 4. 실습 환경 준비

| 항목 | 고정 버전 |
| --- | --- |
| kind / node 이미지 | v0.31.0 / `kindest/node:v1.35.0` |
| Istio (istioctl·samples) | 1.32.1 |
| Gateway API CRD | v1.6.1 standard (Istio 1.32 문서 기준) |
| 자원 | 4 CPU · 8GiB · 디스크 30GiB 여유 |
| OS | Ubuntu·Amazon Linux, Windows는 WSL2 Ubuntu + Docker |

```bash
# 짧은 방법(저장소 루트): 도구 설치 + 클러스터 + Istio default profile을 한 번에
#   source service-network/istio/labs/env.sh && lab_up
#   lab_check   # sidecar 주입 + mesh 안 호출 확인,  lab_down  # 클러스터 삭제
# 아래는 같은 내용을 한 줄씩 실행하는 방법입니다.
mkdir -p ~/netlab/bin && cd ~/netlab
export PATH=$HOME/netlab/bin:$PATH
curl -sLo bin/kubectl https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl
curl -sLo bin/kind https://kind.sigs.k8s.io/dl/v0.31.0/kind-linux-amd64
chmod +x bin/kubectl bin/kind
curl -sL https://istio.io/downloadIstio | ISTIO_VERSION=1.32.1 sh -
export PATH=$HOME/netlab/istio-1.32.1/bin:$PATH
kubectl version --client; kind version; istioctl version --remote=false
```

예상 출력:

```text
Client Version: v1.35.0
kind v0.31.0 go1.25.x linux/amd64
client version: 1.32.1
```

| 준비 확인 | 명령 | 정상 |
| --- | --- | --- |
| Docker 동작 | `docker info --format '{{.ServerVersion}}'` | 버전 번호 |
| cgroup v2 | `stat -fc %T /sys/fs/cgroup` | `cgroup2fs` (아니면 I-01 문제 해결 표 참고) |
| 설치 전 점검 | `istioctl x precheck` | `No issues found when checking the cluster.` |
| 설치 후 상태 | `istioctl proxy-status` | 모든 프록시 `SYNCED` |

sidecar 실습(I-01~I-03)은 클러스터 `istio-lab`, ambient 실습(I-04)은 새 클러스터 `ambient-lab`에서 합니다. 같은 namespace에 sidecar 주입 label과 ambient label을 함께 붙이지 않습니다. 끝나면 `kind delete cluster --name istio-lab`.

환경이 제대로 뜨는지는 저장소 루트에서 `python3 scripts/lab_run.py service-network/istio --mode smoke`로 확인합니다. `lab_up` → `lab_check`(I-01 sidecar 정상 경로) → `lab_down`을 차례로 실행하며, GitHub Actions도 같은 명령을 돌립니다. 형식은 [LAB 표준](../../foundations/lab-standard.md)을 따릅니다.

## 5. 심화 과제

| 과제 | 내용 |
| --- | --- |
| [I-L1 mesh 전후와 진입](labs/README.md#i-l1--mesh-전후와-진입) | mesh 밖 vs 안 응답 비교, 진입 route 오타 사건 |
| [I-L2 분배와 실패 처리](labs/README.md#i-l2--분배와-실패-처리) | header 분기 + 가중치 조합, retry 예산 계산 후 실측 |
| [I-L3 보안](labs/README.md#i-l3--보안) | namespace 단위 기본 거부, 허용/거부 행렬 5칸 채우기 |
| [I-L4 ambient](labs/README.md#i-l4--ambient) | sidecar 앱과 ambient 앱 비교, waypoint 미경유 사건 |

[Istio in Action 연결](istio-in-action.md)에서 책의 장을 이 강의·과제에 맞춰 읽을 수 있습니다. 확장(Lua·Wasm·외부 인가)은 [프록시 확장 X02~X04](../extensions/README.md)로 이어집니다.

## 6. 다른 제품과의 관계

| 비교 | Istio | 관계 |
| --- | --- | --- |
| [Envoy](../envoy/README.md) | sidecar·waypoint가 Envoy | `istioctl proxy-config`는 Envoy의 `/config_dump`를 보기 좋게 보여 주는 것. E-01~E-05 지식이 그대로 쓰임 |
| [Cilium Gateway API](../cilium-gateway/README.md) | 서비스 사이(east-west)가 중심 | Cilium은 진입과 노드 네트워크가 중심. 둘 다 Gateway API를 구현 |
| [Kubeflow](../../ai-mlops/kubeflow/README.md) | Kubeflow의 인증 경로가 Istio | 그 코스의 403 문제는 I-03 인가 정책으로 읽음 |

---

[← Cilium 심화 과제](../cilium-gateway/labs/README.md) · [학습 순서](../learning-path.md) · [다음: I-01 Sidecar →](lessons/01-sidecar-traffic.md)
