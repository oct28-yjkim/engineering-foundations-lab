# llm-d 로컬 설치

[코스](README.md) · [실행 LAB](labs/README.md)

**WSL2 Ubuntu/Linux Bash**, repository root에서 진행합니다. CPU simulator는 GPU 없이 시작하며 Docker engine에 4 CPU·8GiB RAM·여유 disk 20GB를 출발 예산으로 잡습니다. Kubeflow와 동시에 켜면 메모리를 합산해야 하므로 순차 실습을 권합니다. Vagrant Ubuntu도 Docker/kind 조건을 만족하면 CPU 경로를 수행할 수 있습니다.

## 1. 도구 준비

Docker engine은 먼저 실행합니다. 이 코스는 kind **0.33.0**, node **1.37.0**, Helm **3.19.0**을 사용합니다. kubectl은 server와 호환되는 버전(여기서는 1.37.0)으로 설치합니다. 아래는 x86_64 Linux 예시이며 ARM은 해당 architecture asset을 선택해야 합니다.

```bash
mkdir -p "$HOME/.local/bin" ai-inference/llm-d/runs/tools
export PATH="$HOME/.local/bin:$PATH"
cd ai-inference/llm-d/runs/tools
curl -fsSLO https://kind.sigs.k8s.io/dl/v0.33.0/kind-linux-amd64
curl -fsSLO https://kind.sigs.k8s.io/dl/v0.33.0/kind-linux-amd64.sha256sum
sha256sum -c kind-linux-amd64.sha256sum
install -m 0755 kind-linux-amd64 "$HOME/.local/bin/kind"
curl -fsSLO https://dl.k8s.io/release/v1.37.0/bin/linux/amd64/kubectl
curl -fsSLO https://dl.k8s.io/release/v1.37.0/bin/linux/amd64/kubectl.sha256
printf '%s  kubectl\n' "$(cat kubectl.sha256)" | sha256sum -c
install -m 0755 kubectl "$HOME/.local/bin/kubectl"
curl -fsSLO https://get.helm.sh/helm-v3.19.0-linux-amd64.tar.gz
curl -fsSLO https://get.helm.sh/helm-v3.19.0-linux-amd64.tar.gz.sha256sum
sha256sum -c helm-v3.19.0-linux-amd64.tar.gz.sha256sum
tar -xzf helm-v3.19.0-linux-amd64.tar.gz
install -m 0755 linux-amd64/helm "$HOME/.local/bin/helm"
cd ../../../..
kind version
helm version --short
kubectl version --client
docker info
```

checksum 실패 시 실행하지 않고 다운로드/버전을 확인합니다. 실제 image digest와 도구 버전은 보고서에 남깁니다. [kind 공식 설치](https://kind.sigs.k8s.io/docs/user/quick-start/) · [Helm 설치](https://helm.sh/docs/intro/install/)

## 2. 별도 cluster와 kubeconfig

```bash
bash ai-inference/llm-d/scripts/00-cluster.sh
export KUBECONFIG="$PWD/ai-inference/llm-d/runs/kubeconfig"
export LAB_KUBE_CONTEXT=kind-llmd-lab
kubectl --context "$LAB_KUBE_CONTEXT" get nodes
bash ai-inference/llm-d/scripts/01-install.sh
```

cluster 이름은 `llmd-lab`, namespace도 `llmd-lab`, release는 `llmd-lab`입니다. 기존 cluster가 있으면 script는 덮어 만들지 않고 멈춥니다. 모든 관리 script가 `LAB_KUBE_CONTEXT`를 요구합니다. CRD는 cluster scope이므로 다른 교육/운영 cluster에 설치하지 않습니다.

순서는 namespace·InferencePool CRD → simulator 2 replicas → router chart입니다. modelserver가 먼저 Ready가 된 뒤 router가 이를 발견하게 합니다. chart는 `router.yaml`의 작은 자원 요청과 random picker를 사용합니다. `--wait` 실패 시 [운영 문서](operations.md)대로 events·pod log를 읽습니다.

## 3. 첫 요청과 관측

```bash
bash ai-inference/llm-d/scripts/03-port-forward.sh
```

다른 WSL 터미널에서 저장소 루트:

```bash
python3 ai-inference/common/client.py --url http://127.0.0.1:8001 --prompt 'routing lab' \
  --stream --out ai-inference/llm-d/runs/first.json
curl -fsS http://127.0.0.1:9091/metrics > ai-inference/llm-d/runs/router.metrics
export KUBECONFIG="$PWD/ai-inference/llm-d/runs/kubeconfig"
export LAB_KUBE_CONTEXT=kind-llmd-lab
bash ai-inference/llm-d/scripts/02-check.sh
```

echo simulator는 입력을 반사하는 응답을 기대합니다. 이는 model 품질 검사가 아니라 경로 검사입니다. 직접 simulator Pod port-forward와 router 경유를 비교해 요청이 backend에 도달하는지 확인합니다. `03-port-forward.sh`는 localhost 8001/9091을 사용하므로 vLLM 8000과 충돌하지 않습니다.

기본은 라우터 metrics 인증을 꺼 **전용 로컬 실습**에 한정하고 port-forward로 접근합니다. 운영 공개 endpoint로 복사하지 않습니다. Prometheus Operator는 설치하지 않으며 raw `/metrics`를 저장합니다. 지속 수집을 원하면 [GPU 관측 코스](../gpu-observability/environment.md) 또는 upstream observability guide와 연결합니다.

## 4. 증거 보존과 정리

```bash
bash ai-inference/llm-d/scripts/02-check.sh
CONFIRM_LAB_CLEANUP=llmd-lab bash ai-inference/llm-d/scripts/04-cleanup.sh
# 이 이름의 cluster가 실습용인지 확인한 뒤 선택 실행
kind delete cluster --name llmd-lab
```

cleanup script는 namespace와 Helm release만 삭제합니다. CRD는 남기며 kind cluster 삭제는 별도입니다. `runs/`의 로그·결과·kubeconfig도 자동 삭제하지 않습니다. image/model cache도 별도 수명입니다.
