# 실습 환경 준비

[전체 지도](../STUDY_GUIDE.md) › [서비스 네트워킹](README.md) › 환경 준비

[28주 계획](curriculum.md) · [운영 진단](project/operations.md) · [검증 기록](reference/validation.md)

**한 줄 요약:** 실습 환경은 3개 트랙입니다. **Envoy는 Docker 하나**, **Cilium과 Istio는 kind(Docker 안의 Kubernetes)** 위에서 합니다. 각 제품 폴더의 `labs/env.sh`가 도구 설치와 클러스터 생성을 함수 하나로 해 줍니다. 모든 명령은 리포 루트에서 시작합니다.

## 1. 버전과 자원

| 항목 | 버전 |
| --- | --- |
| Envoy | `envoyproxy/envoy:v1.40.2` |
| Cilium | 1.20.5 (Gateway API CRD v1.6.3) |
| Istio | 1.32.1 (Gateway API CRD v1.6.1) |
| kind / node 이미지 | v0.31.0 / `kindest/node:v1.35.0` |
| kubectl | v1.35.0 |

| 트랙 | CPU · 메모리 · 디스크 여유 | 필요한 것 |
| --- | --- | --- |
| Envoy | 2 CPU · 4GiB · 10GiB | Docker, curl, jq, python3, openssl |
| Cilium | 4 CPU · 8GiB · 30GiB | 위 + kind, kubectl, cilium CLI |
| Istio | 4 CPU · 8GiB · 30GiB | 위 + kind, kubectl, istioctl |

클러스터는 한 번에 하나만 띄웁니다. 트랙을 바꿀 때는 이전 트랙의 `lab_down`을 먼저 실행합니다.

## 2. 공통 준비 (한 번만)

```bash
# Ubuntu 22.04/24.04
sudo apt-get update && sudo apt-get install -y docker.io curl jq python3 openssl
# Amazon Linux 2023
# sudo dnf install -y docker jq python3 openssl && sudo systemctl enable --now docker

sudo usermod -aG docker "$USER"     # 로그아웃 후 다시 로그인
docker info --format '{{.ServerVersion}}'
stat -fc %T /sys/fs/cgroup
```

예상 출력:

```text
28.x.x            (Docker Engine 버전)
cgroup2fs
```

`cgroup2fs`가 아니라 `tmpfs`가 나오면 cgroup v1 호스트입니다. kind 클러스터의 kubelet이 시작하지 않으므로 Envoy 트랙만 진행하고, Kubernetes 트랙은 cgroup v2 호스트(Ubuntu 22.04 이상, Amazon Linux 2023, 최신 WSL2)에서 합니다.

| 환경 | 준비 |
| --- | --- |
| Windows | WSL2 Ubuntu 24.04 설치(`wsl --install -d Ubuntu-24.04`, PowerShell 관리자) → WSL 안에서 위 명령으로 Docker Engine 설치 |
| 회사·클라우드처럼 `HTTPS_PROXY`가 있는 셸 | `export NO_PROXY=localhost,127.0.0.1,shop.local no_proxy=$NO_PROXY` (각 `env.sh`가 자동 설정) |
| macOS | Docker Desktop은 `--network host` 설정을 켜야 Envoy 트랙이 동작. Linux VM 사용을 권장 |

## 3. Envoy 트랙 (Docker)

```bash
mkdir -p ~/netlab && cp -r service-network/envoy/labs/* ~/netlab/ && cd ~/netlab
source env.sh
docker pull "$ENVOY_IMAGE"
backends_up
envoy_check 01-static.yaml && envoy_up 01-static.yaml
curl -s -H 'Host: shop.local' localhost:10000/version
```

예상 출력:

```text
configuration '/lab/01-static.yaml' OK
LIVE
{"version": "v1", "request_id": "...", "host": "shop.local"}
```

| 함수 | 하는 일 |
| --- | --- |
| `backends_up` / `backends_down` | v1(18081)·v2(18082) 응답 서버 실행·종료 |
| `envoy_check <yaml>` | 설정 문법 검사 |
| `envoy_up <yaml>` / `envoy_down` | Envoy 컨테이너 `envoy-lab` 실행(교체)·삭제 |
| `access_log [N]` | access log 마지막 N줄 |
| `stat <정규식>` | admin 통계 조회 |

사용 포트: 10000(HTTP), 10443(HTTPS), 9901(admin, loopback), 18081~18083(backend).

## 4. Cilium 트랙 (kind + Cilium)

```bash
mkdir -p ~/netlab && cp -r service-network/cilium-gateway/labs/* ~/netlab/ && cd ~/netlab
source env.sh
tools_install
lab_up
```

예상 출력(마지막 부분):

```text
    /¯¯\
 /¯¯\__/¯¯\    Cilium:             OK
 \__/¯¯\__/    Operator:           OK
 /¯¯\__/¯¯\    Envoy DaemonSet:    OK
NAME     CONTROLLER                     ACCEPTED   AGE
cilium   io.cilium/gateway-controller   True       1m
```

| 함수 | 하는 일 |
| --- | --- |
| `tools_install` | kubectl·kind·cilium CLI를 `~/netlab/bin`에 설치 |
| `lab_up` | `kind-cilium.yaml`로 클러스터(기본 CNI·kube-proxy 없음) → Gateway API CRD → `cilium install` |
| `hubble_up` | Hubble 켜기(C-03) |
| `lab_down` | 클러스터 `cilium-lab` 삭제 |

호스트 포트 8080·8443이 Gateway로 연결됩니다. 이미 쓰는 프로그램이 있으면 `kind-cilium.yaml`의 `hostPort`를 바꿉니다.

## 5. Istio 트랙 (kind + Istio)

```bash
mkdir -p ~/netlab && cp -r service-network/istio/labs/* ~/netlab/ && cd ~/netlab
source env.sh
tools_install
sidecar_up            # I-01~I-03
istioctl proxy-status
```

예상 출력:

```text
✔ Istio core installed ⛵️
✔ Istiod installed 🧠
✔ Ingress gateways installed 🛬
✔ Installation complete
NAME                                    READY   STATUS    RESTARTS   AGE
istio-ingressgateway-...                1/1     Running   0          40s
istiod-...                              1/1     Running   0          60s
```

| 함수 | 하는 일 |
| --- | --- |
| `tools_install` | kubectl·kind·istioctl(+`istio-1.32.1/samples`) 설치 |
| `sidecar_up` | 클러스터 `istio-lab` + Gateway API CRD + `profile=default` |
| `ambient_up` | 클러스터 `ambient-lab`(2노드) + `profile=ambient` (I-04) |
| `lab_down` | 두 클러스터 모두 삭제 |

I-04로 넘어갈 때는 `lab_down && ambient_up`으로 새 클러스터에서 시작합니다. 같은 namespace에 sidecar 주입 label과 ambient label을 함께 붙이지 않습니다.

## 6. 정리

```bash
cd ~/netlab && source env.sh
envoy_down 2>/dev/null; backends_down 2>/dev/null   # Envoy 트랙
lab_down 2>/dev/null                                 # Cilium·Istio 트랙
docker ps -a --format '{{.Names}}' | grep -E 'envoy-lab|-control-plane|-worker' || echo "남은 컨테이너 없음"
```

`~/netlab/tls/`(실습 CA)와 `~/netlab/bin/`(도구)은 다음 실습에서 다시 쓰므로 남겨 둡니다. 완전히 지우려면 `rm -rf ~/netlab`.

## 7. 설치 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| `permission denied ... docker.sock` | `groups`에 docker가 있나 | `sudo usermod -aG docker $USER` 후 재로그인 |
| kind 노드가 `NotReady`에서 멈춤 (Istio) | `kubectl describe node`, `stat -fc %T /sys/fs/cgroup` | cgroup v2 호스트 사용 |
| kind 노드 `NotReady` (Cilium, 설치 전) | CNI를 끈 상태라 정상 | `lab_up`이 Cilium 설치까지 진행 |
| `cilium status`에 Gateway API가 꺼짐 | CRD가 Cilium보다 늦게 설치됨 | `kubectl -n kube-system rollout restart deploy/cilium-operator` |
| `istioctl x precheck` 경고 | 출력 메시지 | 경고 항목 해결 후 `sidecar_up` 다시 |
| 이미지 받기 429 | Docker Hub 요청 한도 | `docker login` 후 재시도 |
| `curl`이 403·exit 35 (로컬 주소) | `env | grep -i proxy` | `NO_PROXY` 설정 |

---

[← 28주 계획](curriculum.md) · [서비스 네트워킹](README.md) · [다음: 00 요청 한 번의 여행 →](basics/00-request-path.md)
