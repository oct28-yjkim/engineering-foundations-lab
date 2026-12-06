# GPT-2 실제 추론을 llm-d에 연결하기

[기본 코스](README.md) · [직접 학습·변환](../vllm/gpt2/README.md)

약 6시간의 연결 실습입니다. **modelserver가 실제 CUDA 연산을 하는 GPU Kubernetes**가 필요합니다. 로컬 kind simulator와 별도 context를 사용합니다. WSL에서 `nvidia-smi`가 성공한 것만으로 kind Pod에 GPU가 할당되지는 않습니다. Kubernetes GPU 준비는 해당 배포판의 NVIDIA driver·Container Toolkit·device plugin 구성을 완료한 뒤 진행합니다. [NVIDIA device plugin 공식 설치](https://github.com/NVIDIA/k8s-device-plugin#quick-start) · [Container Toolkit 설치](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)

## 1. 자원·runtime 관문

```bash
# 실제 전용 GPU 실습 context 이름으로 바꿉니다.
export LAB_KUBE_CONTEXT=your-gpu-lab-context
source ai-inference/llm-d/scripts/common.sh
k get nodes -o custom-columns='NAME:.metadata.name,GPU:.status.allocatable.nvidia\.com/gpu'
k get runtimeclass
```

최소 1 GPU allocatable과 해당 runtime을 확인합니다. NVIDIA runtime이 기본이 아닌 cluster에서는 manifest의 Pod spec에 실제 설치된 `runtimeClassName`을 추가합니다. **아래 smoke가 성공하기 전 GPT-2를 배포하지 않습니다.**

```bash
k create namespace llmd-lab --dry-run=client -o yaml | k apply -f -
k -n llmd-lab apply -f - <<'YAML'
apiVersion: v1
kind: Pod
metadata:
  name: cuda-smoke
spec:
  restartPolicy: Never
  containers:
  - name: cuda
    image: vllm/vllm-openai:v0.30.0
    command: [python, -c]
    args: ['import torch; x=torch.ones(8,device="cuda"); print(torch.cuda.get_device_name(),(x@x).item())']
    resources:
      limits:
        nvidia.com/gpu: 1
YAML
k -n llmd-lab logs -f pod/cuda-smoke --pod-running-timeout=180s
k -n llmd-lab get pod cuda-smoke
# Completed와 8.0 결과 확인 후
k -n llmd-lab delete pod cuda-smoke
```

Pending은 replica/TP 조정 전 device plugin·Node·quota·runtime부터 조사합니다. image pull과 CUDA 연산 실패도 분리합니다. cluster/driver provisioning은 이 코스가 자동 생성하지 않으며 사용 가능한 전용 장비의 관리 절차를 따릅니다.

## 2. 공개 GPT-2 backend 교체

GPU context에서 `01-install.sh`로 router+simulator 기준선을 먼저 만듭니다. 로컬 cluster를 이미 설치했어도 새 GPU context에 따로 설치해야 합니다.

```bash
bash ai-inference/llm-d/scripts/01-install.sh
k -n llmd-lab scale deployment/llmd-sim --replicas=0
k -n llmd-lab apply -f ai-inference/llm-d/manifests/gpt2-gpu.yaml
k -n llmd-lab rollout status deployment/llmd-gpt2 --timeout=1800s
k -n llmd-lab get pods -l app=llmd-lab-model -o wide
bash ai-inference/llm-d/scripts/03-port-forward.sh
```

[`gpt2-gpu.yaml`](manifests/gpt2-gpu.yaml)은 **vLLM 0.30.0**·GPT-2 revision `607a30d783dfa663caf39e06633721c8d4cfcd7e`·동일 tokenizer revision을 고정합니다. 1 GPU, TP=1, context128, KV256MiB로 시작합니다. image·driver 실제 호환과 VRAM은 smoke 및 startup에서 검증합니다. 시작은 모델 다운로드로 오래 걸릴 수 있어 startupProbe를 readiness와 분리했습니다. cache는 emptyDir여서 Pod 교체 시 다시 내려받습니다.

다른 터미널에서 실제 completion을 보냅니다:

```bash
python3 ai-inference/common/client.py --url http://127.0.0.1:8001 --stream \
  --out ai-inference/llm-d/runs/gpt2-routed.json
```

모델 Pod를 8002로 port-forward해 직접 호출한 결과도 비교합니다. simulator와 GPT-2가 같은 pool에 섞이면 echo와 생성 텍스트가 혼재할 수 있습니다. scale 0 이후 simulator Pod가 종료됐는지 반드시 확인합니다.

## 3. 직접 학습한 모델을 image로 전달

[GPT-2 G02–G04](../vllm/gpt2/README.md)의 export/CPU parity/vLLM 검사가 먼저 통과해야 합니다. 동일 `my-tiny-hf-001` 디렉터리를 image context로 사용합니다.

```bash
export MODEL_IMAGE=your-registry.example/your-user/gpt2-lab:run-001
docker build -f ai-inference/llm-d/Dockerfile.model -t "$MODEL_IMAGE" ai-inference/vllm/runs/my-tiny-hf-001
docker push "$MODEL_IMAGE"
docker image inspect "$MODEL_IMAGE" --format '{{json .RepoDigests}}'
cp ai-inference/llm-d/manifests/custom-model.patch.yaml ai-inference/llm-d/runs/custom-model.patch.yaml
```

`runs/custom-model.patch.yaml`의 `registry.invalid/...`를 실제 **digest**로 바꿉니다. private registry는 해당 cluster namespace의 imagePullSecret을 추가합니다. build image 안에는 export weight/tokenizer만 넣고 학습 venv·checkpoint·개인 데이터는 넣지 않습니다. 다른 architecture로 build했다면 cluster Node architecture도 맞춰야 합니다.

```bash
k -n llmd-lab patch deployment llmd-gpt2 --type=strategic \
  --patch-file ai-inference/llm-d/runs/custom-model.patch.yaml
k -n llmd-lab rollout status deployment/llmd-gpt2 --timeout=1800s
python3 ai-inference/common/client.py --url http://127.0.0.1:8001 --prompt 'The lab' --stream \
  --out ai-inference/llm-d/runs/custom-gpt2-routed.json
```

port-forward가 끊기면 다시 엽니다. custom patch는 `/model`을 사용하고 공개 모델의 `--revision` 인자를 제거합니다. cluster image 내 `config.json`·tokenizer·safetensors hash가 G03의 export와 같아야 합니다. 단독 vLLM 0.34와 cluster engine 0.30 사이 차이도 기록합니다. 순수 routing overhead 비교는 **같은 0.30 Pod의 직접/경유** 결과로 해야 합니다.

## 4. 2 replicas·prefix·운영 실험

2개 GPU가 실제 allocatable일 때만 `k -n llmd-lab scale deployment/llmd-gpt2 --replicas=2`로 확장합니다. 한 GPU를 2번 요청하면 두 번째 Pod는 Pending이며, time-slicing/MIG가 자동 제공되지 않습니다.

random baseline → prefix values로 변경 → 반복 prefix/서로 다른 prefix를 각각 전송합니다. backend별 request·prefix hit/query·queue와 client tail을 비교합니다. tiny/GPT-2의 짧은 입력에서는 성능 차이가 작거나 역전될 수 있습니다. cache hit를 높이는 것과 처리량/SLO를 개선하는 것은 별도 결과입니다.

정상 replica 하나를 종료한 뒤 새 요청의 회복·진행 중 stream 실패·재시작 cold cache를 기록합니다. 1 GPU 기본은 `Recreate`라 중단이 있습니다. GPU 여유가 있는 다중 replica에서는 별도 rolling strategy·readiness·drain 설계 후 시험합니다.

## 5. rollback과 완료

```bash
# 직전 deployment revision을 확인해서 선택하는 방법
k -n llmd-lab rollout history deployment/llmd-gpt2
# 또는 이 코스의 공개 baseline manifest로 명시적 복원
k -n llmd-lab apply -f ai-inference/llm-d/manifests/gpt2-gpu.yaml
k -n llmd-lab rollout status deployment/llmd-gpt2 --timeout=1800s
python3 ai-inference/common/client.py --url http://127.0.0.1:8001 \
  --out ai-inference/llm-d/runs/gpt2-rollback.json
```

**이수:** 공개 GPT-2 경로, custom artifact 경로, 동일 hash·model API 계약, 직접/경유 비교, 한 번의 교체·rollback 증거. 124M 사전학습 모델로 교체하면 같은 계약을 적용합니다. tiny 모델 배포 완료를 124M 사전학습 완료로 표시하지 않습니다.
