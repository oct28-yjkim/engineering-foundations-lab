# Cilium Gateway API — Kubernetes 클러스터의 정문 8주

<!-- reading:start -->

<a id="read"></a>

## 클러스터 안에서 열리는 앱이 밖에서는 왜 막힐까?

**Why can an app work inside the cluster but fail outside?**

**해설 / Reading**　기초 / Basic

내부 요청이 성공해도 외부 주소의 경로가 그 서비스에 연결됐다는 증거는 없습니다. 요청이 어느 게이트웨이에 도착했는지부터 확인합니다.

An internal request can succeed even if the public route is missing. First identify which gateway received the request.

경로가 수락된 뒤에도 네트워크 정책이 통신을 막을 수 있습니다. 경로 상태와 Hubble의 전달 기록이 서로 다른 단서를 줍니다.

A network policy can still block an accepted route. Check route status and Hubble flow records together.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

경로 설정과 Hubble 기록을 대조해 라우팅 누락과 정책 거절을 구분한다.

Distinguish a missing route from a policy denial.

[과제 자료 / Exercise material](lessons/03-policy-hubble-troubleshooting.md) · [원리 더 읽기 / Further reading](lessons/01-gateway-api-first-route.md)

<!-- reading:end -->

---

[전체 지도](../../STUDY_GUIDE.md) › [서비스 네트워킹](../README.md) › Cilium Gateway API

[통합 과정](../README.md) · [주차 계획](curriculum.md) · [심화 과제](labs/README.md) · [운영 진단](../project/operations.md)

**한 줄 요약:** Cilium Gateway API는 **"이 주소로 오는 요청은 이 Service로" 라는 Kubernetes 선언(Gateway·HTTPRoute)을 받아서, Cilium이 노드마다 띄운 Envoy와 eBPF 네트워크로 실제 길을 만들어 주는 것**입니다.

## 1. 이 제품이 하는 일

| 하는 일 | 쉬운 말 | 실제로 쓰는 것 |
| --- | --- | --- |
| 클러스터 정문 열기 | 밖에서 들어오는 문과 포트를 정함 | `Gateway`의 listener (port·protocol·hostname) |
| 길 안내 | 경로·header별로 어느 Service로 보낼지 | `HTTPRoute`의 rules (matches → backendRefs) |
| 정문 담당 지정 | 어떤 구현체가 이 Gateway를 맡을지 | `GatewayClass` `cilium` (controller `io.cilium/gateway-controller`) |
| HTTPS 종료 | 인증서로 TLS를 풀고 안쪽은 평문 | listener `tls.certificateRefs` → Secret |
| 다른 namespace 허락 | 남의 집 Service를 쓰려면 허락서 | `ReferenceGrant` |
| 통신 허용·차단 | 누가 누구에게 갈 수 있는지 | `CiliumNetworkPolicy` (L3/L4, L7) |
| 흐름 보기 | 패킷이 어디서 통과·차단됐는지 | Hubble (`hubble observe`) |

## 2. 구조

**그림 0-1. 물리 구조: 노드 안 cilium-envoy와 eBPF 데이터 경로**

```mermaid
flowchart LR
    U["밖의 curl<br/>localhost:8080"] --> N["노드 포트<br/>hostNetwork listener"]
    subgraph Node["각 노드"]
      N --> E["cilium-envoy<br/>L7 처리"]
      E --> B["eBPF 데이터 경로<br/>Service 부하분산·정책"]
      A["cilium agent"] -. 설정 .-> B
    end
    O["cilium-operator"] -->|Gateway·HTTPRoute 읽고<br/>CiliumEnvoyConfig 생성| E
    K[("Kubernetes API<br/>Gateway · HTTPRoute")] --> O
    B --> P1["파드 echo-v1"]
    B --> P2["파드 echo-v2"]
    H["Hubble"] -. 흐름 수집 .-> B
```

선언(Gateway·HTTPRoute) → operator가 Envoy 설정(`CiliumEnvoyConfig`)으로 번역 → 노드의 Envoy와 eBPF가 실제 요청을 처리합니다. 문제가 생기면 이 세 칸 중 어디서 끊겼는지를 찾습니다.

## 3. 딥다이브 강의

| 강의 | 배우는 것 | LAB 핵심 |
| --- | --- | --- |
| [C-01 첫 Gateway와 HTTPRoute](lessons/01-gateway-api-first-route.md) | GatewayClass·Gateway·HTTPRoute, Cilium 구성 요소, status 읽기 | kind+Cilium 설치, route 미연결(404)과 backend 없음(503) 구별 |
| [C-02 라우팅·TLS](lessons/02-routing-tls.md) | 경로·header·가중치, 필터, HTTPS 종료, ReferenceGrant | curl exit 60/35 구별, RefNotPermitted 복구 |
| [C-03 정책·Hubble·장애 추적](lessons/03-policy-hubble-troubleshooting.md) | CiliumNetworkPolicy L3/L4·L7, Hubble 흐름, 4단계 추적 | Gateway 경유만 허용, L7 403과 L4 DROPPED 구별 |

강의마다 쉬운 말 → 구조 → 동작 흐름 → 기능 → 복사해 실행하는 LAB → 제약사항 → 문제 해결 → 확인 문제 순서입니다. 강의를 끝낸 뒤 [심화 과제](labs/README.md)에서 설정을 직접 바꿔 봅니다.

## 4. 실습 환경 준비

| 항목 | 고정 버전 |
| --- | --- |
| kind / node 이미지 | v0.31.0 / `kindest/node:v1.35.0` |
| Cilium | 1.20.5 (cilium CLI v0.20.3) |
| Gateway API CRD | v1.6.3 standard |
| 자원 | 4 CPU · 8GiB · 디스크 30GiB 여유 |
| OS | Ubuntu·Amazon Linux, Windows는 WSL2 Ubuntu + Docker |

```bash
# 짧은 방법(저장소 루트): 도구 설치 + 클러스터 + Cilium을 한 번에
#   source service-network/cilium-gateway/labs/env.sh && lab_up
#   lab_check   # Gateway → HTTPRoute → echo 앱 정상 경로 확인,  lab_down  # 클러스터 삭제
# 아래는 같은 내용을 한 줄씩 실행하는 방법입니다.
mkdir -p ~/netlab/bin && cd ~/netlab
export PATH=$HOME/netlab/bin:$PATH
curl -sLo bin/kubectl https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl
curl -sLo bin/kind https://kind.sigs.k8s.io/dl/v0.31.0/kind-linux-amd64
curl -sL https://github.com/cilium/cilium-cli/releases/download/v0.20.3/cilium-linux-amd64.tar.gz | tar xz -C bin
chmod +x bin/*
kubectl version --client; kind version; cilium version --client
```

예상 출력:

```text
Client Version: v1.35.0
kind v0.31.0 go1.25.x linux/amd64
cilium-cli: v0.19.x compiled with go1.25.x on linux/amd64
```

클러스터 생성(기본 CNI·kube-proxy 없이), Gateway API CRD, `cilium install`은 [C-01 LAB 1-1~1-2](lessons/01-gateway-api-first-route.md#5-lab)에 그대로 있습니다. 실습이 끝나면 `kind delete cluster --name cilium-lab`으로 지웁니다.

| 준비 확인 | 명령 | 정상 |
| --- | --- | --- |
| Docker 동작 | `docker info --format '{{.ServerVersion}}'` | 버전 번호 |
| cgroup v2 | `stat -fc %T /sys/fs/cgroup` | `cgroup2fs` |
| 노드 Ready | `kubectl get nodes` | 모두 `Ready` (Cilium 설치 후) |
| Gateway 기능 | `kubectl get gatewayclass cilium` | `ACCEPTED True` |

환경이 제대로 뜨는지는 저장소 루트에서 `python3 scripts/lab_run.py service-network/cilium-gateway --mode smoke`로 확인합니다. `lab_up` → `lab_check`(C-01 정상 경로) → `lab_down`을 차례로 실행하며, GitHub Actions도 같은 명령을 돌립니다. 형식은 [LAB 표준](../../foundations/lab-standard.md)을 따릅니다.

## 5. 심화 과제

| 과제 | 내용 |
| --- | --- |
| [C-L1 설치·정상 경로](labs/README.md#c-l1--설치와-정상-경로) | 두 번째 listener·hostname 추가, 20건 검산, 클러스터 재생성으로 재현 |
| [C-L2 라우팅·TLS](labs/README.md#c-l2--라우팅과-tls) | 카나리 비율 변경, 인증서 교체, 다른 namespace 참조 허락·회수 |
| [C-L3 경계·진단](labs/README.md#c-l3--경계와-진단) | 정책으로 막고 Hubble로 찾기, 사건 두 개를 4단계 추적으로 복구 |

## 6. 다른 제품과의 관계

| 비교 | Cilium Gateway API | 관계 |
| --- | --- | --- |
| [Envoy](../envoy/README.md) | L7 처리를 cilium-envoy가 맡음 | Envoy 강의의 route·cluster·response flag 읽는 법이 그대로 쓰임 |
| [Istio](../istio/README.md) | 진입(north-south)과 노드 네트워크가 중심 | Istio는 서비스 사이(east-west) 신원·mTLS가 중심. 같은 Gateway API를 둘 다 구현 |
| eBPF | 데이터 경로 자체가 eBPF | 커널 관측 도구 사용법은 [eBPF 코스](../../observability/ebpf/README.md) |

Cilium과 Istio를 한 클러스터에 같이 올리는 것은 [비교 프로젝트](../project/capstone.md) 이후의 선택 과제입니다. 기본 과정은 클러스터를 따로 만듭니다.

---

[← Envoy E-05 TLS·xDS](../envoy/lessons/05-tls-xds.md) · [학습 순서](../learning-path.md) · [다음: C-01 첫 Gateway →](lessons/01-gateway-api-first-route.md)
