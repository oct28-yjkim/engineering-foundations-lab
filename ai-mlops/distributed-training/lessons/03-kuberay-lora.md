# 03. KubeRay 위 LoRA 미세 조정 — 잡이 GPU 노드를 띄우고 사라지기까지

[← 02 집합 통신](02-collectives.md) · [코스 홈](../README.md) · [다음: 04 대규모 학습 스택 →](04-large-scale-stack.md)

[용어 사전](../glossary.md) · [튜토리얼: Megatron Bridge on KubeRay](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/orchestration/megatron-kuberay/) · [KubeRay RayJob](https://docs.ray.io/en/latest/cluster/kubernetes/getting-started/rayjob-quick-start.html) · [Megatron Bridge](https://docs.nvidia.com/nemo/megatron-bridge/latest/)

> **실습비:** g6e.12xlarge(L40S × 4) 1대 + EKS Auto Mode 관리비 + EKS 클러스터 = **약 $11.41/h** (us-east-2). 튜토리얼에 학습 시간이 적혀 있지 않아, 노드 기동·18GiB 이미지 pull·16GB 모델 다운로드·100스텝 학습을 합쳐 1~2시간으로 잡으면 **1회 약 $15~25**입니다. GPU 노드는 잡이 끝나고 10분 뒤 자동으로 사라지지만 클러스터($0.10/h)와 EBS는 정리 단계에서 지워야 합니다.

학습 작업을 제출하면 KubeRay가 Ray 클러스터를 만들고 EKS Auto Mode가 GPU 노드를 준비합니다. GPU 4장으로 LoRA를 학습한 뒤 결과를 저장하고, 자동으로 사라지는 자원과 직접 지워야 하는 자원을 구별합니다.

이 강의를 마치면:

- RayJob, KubeRay operator, Auto Mode NodePool, Megatron Bridge가 각각 어떤 일을 하는지 설명합니다.
- L40S 4장(NVLink 없음)에서 TP=1, DP=4를 고르는 이유를 00 강의의 계산으로 설명합니다.
- 튜토리얼 원본 매니페스트로 Qwen3-8B LoRA를 학습하고 PEFT 어댑터를 받아 옵니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| EKS Auto Mode | 노드 관리까지 맡기는 쿠버네티스 | AWS가 Karpenter·드라이버·디바이스 플러그인을 관리하는 EKS 모드 |
| NodePool | 노드 주문서 | 사용할 서버 종류와 GPU 수의 상한, 서버를 반납할 시점을 정합니다. |
| NodeClass | 노드 사양서 | 서브넷·보안 그룹·루트 볼륨 크기 등 |
| KubeRay operator | Ray 관리자 | RayCluster·RayJob CRD를 보고 파드를 만들고 지움 |
| RayJob | 일회용 Ray 클러스터 | 클러스터 생성 → 잡 제출 → 종료 후 삭제 |
| Megatron Bridge | 미세 조정용 Megatron | Megatron Core 엔진 + HF 체크포인트 변환 + 레시피 |
| LoRA 어댑터 | 덧붙이는 작은 파일 | `adapter_config.json` + `adapter_model.safetensors` |

## 2. 구조

**그림 3-1. 물리 구조: KubeRay 잡이 놓이는 NodePool·파드·PVC**

```mermaid
flowchart TB
    U["kubectl apply<br/>finetune-rayjob.yaml"] --> OP
    subgraph GP["general-purpose NodePool (Auto Mode 기본)"]
        OP["KubeRay operator"]
    end
    subgraph GPU["gpu-g6e NodePool → g6e.12xlarge 1대 (잡 동안만)"]
        HEAD["Ray head 파드 (CPU 4, 16GiB)<br/>+ ray-job-submitter 사이드카<br/>launch_bridge_finetune.py"]
        WK["Ray GPU worker 파드 (GPU 4, CPU 40, 320GiB)<br/>① Qwen3-8B 다운로드 → /data/hf<br/>② torchrun ×4 run_recipe.py --mode lora<br/>③ 어댑터 export"]
        HEAD -- "Ray actor" --> WK
    end
    OP -- "RayCluster 생성" --> HEAD
    OP --> WK
    PVC[("EBS gp3 PVC 200Gi /data<br/>모델 캐시 · 체크포인트 · 어댑터")] --- WK
    NP["NodePool 규칙<br/>g6e.12xlarge, on-demand<br/>limits nvidia.com/gpu: 4 (=1대)<br/>taint nvidia.com/gpu:NoSchedule<br/>consolidateAfter: 10m"] -.-> GPU
```

**그림 3-2. 논리 구조: RayJob에서 LoRA 어댑터까지**

```mermaid
flowchart LR
    RJ["RayJob<br/>finetune-rayjob.yaml"] --> RC["RayCluster<br/>잡 동안만 존재"]
    RC --> H["head<br/>잡 제출 · 조율"]
    RC --> W["GPU worker"]
    W --> TR["torchrun × GPU 4<br/>LoRA 학습"]
    TR --> AD[("어댑터 · 체크포인트<br/>PVC /data")]
    RJ -. "잡 끝나면 RayCluster 삭제<br/>GPU 노드도 빠짐" .-> RC
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class RJ,RC ctrl
    class H,W,TR proc
    class AD store
```

| 구성 요소 | 파일 (튜토리얼 원본) | 이 LAB에서 하는 일 |
| --- | --- | --- |
| EKS Auto Mode 클러스터 | `manifests/eksctl-cluster.yaml` | 약 15분 생성 |
| GPU NodeClass | `manifests/gpu-nodeclass.yaml` | 루트 볼륨 80Gi → 300Gi (18GiB 이미지 + 압축 해제본) |
| GPU NodePool | `manifests/gpu-nodepool.yaml` | g6e.12xlarge만, 최대 1대, 비면 10분 후 삭제 |
| 저장소 | `manifests/storage.yaml` | gp3 StorageClass + 200Gi PVC |
| 이미지 | `Dockerfile.bridge` | NeMo 26.08 + `ray[default]==2.56.1` + wget, Megatron Bridge 0.6 이상인지 빌드 시 검사 |
| 잡 | `manifests/finetune-rayjob.yaml` | SidecarMode, 끝나고 600초 뒤 삭제, 실패 시 재시도 없음, 3시간 상한 |
| 런처 | `scripts/launch_bridge_finetune.py` | 다운로드 → torchrun → 어댑터 export |

## 3. 동작 흐름

**그림 3-3a. 동작 흐름: RayJob에 필요한 워커 확보**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant K as KubeRay operator
    participant A as Auto Mode (Karpenter)
    participant H as Ray head
    participant W as Ray GPU worker
    U->>K: RayJob 생성
    K->>H: head Pod 생성 (Pending: GPU NodePool의 taint만 허용)
    K->>W: worker Pod 생성 (nvidia.com/gpu: 4 요청, Pending)
    A->>A: Pending Pod를 보고 NodeClaim → g6e.12xlarge 기동 (수 분)
    Note over H,W: 이미지 18GiB pull (첫 실행에 가장 오래 걸림)
```

워커가 준비되면 런처가 학습을 시작합니다.

**그림 3-3b. 동작 흐름: 학습 실행과 체크포인트 저장**

```mermaid
sequenceDiagram
    autonumber
    participant H as Ray head
    participant W as Ray GPU worker
    H->>H: 사이드카가 ray job submit
    H->>W: 런처의 Ray actor를 GPU worker에 배치
    W->>W: Qwen3-8B 다운로드 (PVC에 캐시, 두 번째부터 생략)
    W->>W: torchrun --nproc_per_node 4 → TP=1, DP=4, 100 iteration
    W->>W: iter_0000100 → PEFT 어댑터 export
```

체크포인트를 저장한 뒤에는 클러스터와 빈 노드가 언제 사라지는지 확인합니다.

**그림 3-3c. 동작 흐름: 작업 종료와 GPU 노드 정리**

```mermaid
sequenceDiagram
    autonumber
    participant K as KubeRay operator
    participant A as Auto Mode (Karpenter)
    participant H as Ray head
    H-->>K: 잡 SUCCEEDED
    K->>K: 600초 뒤 RayCluster 삭제
    A->>A: 빈 노드 10분 뒤 종료 → 과금 끝
```

## 4. 기능 — 설정 하나하나의 이유

| 설정 | 값 | 이유 |
| --- | --- | --- |
| 병렬화 | TP=1, DP=4 | L40S 사이는 PCIe뿐. TP는 층마다 all-reduce 2회라 느림. bf16 Qwen3-8B 약 16GB가 48GB 한 장에 들어감 |
| 배치 | global 32 = micro 1 × DP 4 × 누적 8 | 메모리에 맞춰 micro batch 1, 나머지는 gradient 누적 |
| LoRA | rank 8, alpha 16, `linear_qkv`·`linear_proj` | 레시피 기본값. 학습 파라미터 약 530만 개 → all-reduce 1ms 미만 (00 강의) |
| `NCCL_NET_PLUGIN=none` | 노드 1대 | NeMo 이미지의 InfiniBand 기본값을 끔. 노드 안은 P2P 또는 SHM |
| `submissionMode: SidecarMode` | head 파드 안에서 제출 | 기본 K8sJobMode는 별도 파드가 18GiB 이미지를 다시 받음 |
| `shutdownAfterJobFinishes` + `ttlSecondsAfterFinished: 600` | 10분 뒤 삭제 | 결과를 확인·복사할 시간 |
| `backoffLimit: 0`, `activeDeadlineSeconds: 10800` | 재시도 없음, 3시간 상한 | 실패한 잡이 몰래 GPU 요금을 쓰지 않게 |

학습 설정을 바꾸려면 RayJob `entrypoint` 뒤에 `run_recipe.py` 인자를 붙입니다. 예: `--max-steps 500`, `--lr 2e-4`, `peft.dim=16 peft.alpha=32`, `--dataset gsm8k`.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　워커와 어댑터 설정 → 학습 진행 상태와 저장한 결과

1. **Skydive에 요청** “이 실습에서 ‘워커와 어댑터 설정’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘5-1. 준비와 클러스터 (약 15분, $0.10/h)’입니다.
3. **결과 확인** **학습 진행 상태와 저장한 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** limits: nvidia.com/gpu: "4"를 지우면 어떤 사고가 날 수 있나요?

실행기 계획 · 기본 제외 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[aws-lab.sh](../labs/aws-lab.sh)와 [run.sh](../labs/kuberay/run.sh)를 저장소 루트에서 불러옵니다. 모든 단계는 튜토리얼 원본(커밋 `f7ac3b2`)의 `megatron-kuberay` 폴더에서 실행됩니다.

### 5-1. 준비와 클러스터 (약 15분, $0.10/h)

<!-- lab: paid tier=gpu -->
```bash
export AWS_REGION=us-east-2
source ai-mlops/distributed-training/labs/kuberay/run.sh
step0_get           # 원본 받기, G·VT 쿼터(48 이상), g6e.12xlarge 판매 AZ
step1_cluster       # eksctl create cluster (약 15분)
step2_nodes         # GPU NodeClass·NodePool·PVC
```

확인할 것: `kubectl get nodeclass gpu-g6e`의 READY가 True, `kubectl get pvc megatron-data`는 Pending(정상).

### 5-2. 이미지와 operator

<!-- lab: paid tier=gpu -->
```bash
step3_image         # NeMo 26.08 기반 빌드·ECR push (빌드 머신 디스크 100GB)
step4_operator      # KubeRay operator 1.7.0
```

빌드 로그에 `megatron-bridge 0.6.x | ray 2.56.1` 줄이 나오면 기록해 둡니다. 실제로 실행된 Megatron Bridge 버전입니다.

### 5-3. 잡 제출과 관찰 (여기부터 $11.41/h)

<!-- lab: paid tier=gpu skip reason="다른 터미널에서 watch 명령 병행" -->
```bash
step5_submit
kubectl get rayjob qwen3-lora -w          # Initializing → Running → Complete
# 다른 터미널에서
kubectl get nodeclaims -w                 # g6e.12xlarge 하나
watch_job                                 # RC, HEAD, WORKER 변수 설정 + 경과 요금
kubectl logs -f $HEAD -c ray-job-submitter
```

로그에서 순서대로 볼 것:

1. `[launcher] qwen3_8b: 4 GPUs | TP=1 DP=4 | global batch 32 = micro 1 x DP 4 x 8 accumulation steps`
2. `[launcher] model ready at /data/hf/hub/models--Qwen--Qwen3-8B/snapshots/...`
3. `iteration N/100`, `lm loss`, `elapsed time per iteration`, 30스텝마다 validation loss
4. `[launcher] adapter export exited with 0; adapter in /data/adapters/qwen3-8b-lora`

### 5-4. 확인과 어댑터 받기 (잡 종료 후 10분 안에)

<!-- lab: paid tier=gpu -->
```bash
verify              # L40S 4장·드라이버 580+, ray status의 GPU 4.0, NCCL 채널 via P2P 또는 SHM, 어댑터 파일
fetch_adapter       # lab-workspaces/aws-gpu/out/qwen3-8b-lora
```

NCCL 로그에서 각 rank가 `nranks 4`이고 채널이 `via P2P/...` 또는 `via SHM/...`이면 네트워크를 안 쓰는 노드 안 통신입니다. 받은 어댑터는 vLLM에서 `--enable-lora --lora-modules qwen3-lora=<경로>`로 서빙할 수 있습니다([vLLM 코스](../../../ai-inference/vllm/README.md)).

### 5-5. 정리 (꼭 끝까지)

<!-- lab: paid tier=gpu -->
```bash
cleanup             # RayJob·operator·PVC(EBS)·NodePool·클러스터·ECR 삭제, 요금 합계, 남은 GPU·클러스터 확인
```

`gpu_left`와 `cluster_left`가 비어 있어야 끝입니다.

## 6. 제약사항

| 제약 | 영향 | 대응 |
| --- | --- | --- |
| NeMo 26.08 이미지는 CUDA 13 → 호스트 드라이버 580 이상 필요 | 낮으면 `CUDA driver version is insufficient` | Auto Mode GPU 노드 드라이버 확인 (`verify`) |
| 이미지 18GiB, 새 노드마다 다시 pull | 첫 실행이 가장 김 | 같은 노드를 재사용하거나 SOCI·사전 캐시 |
| 노드 1대라 EFA 없음 | 노드 간 학습은 못 해 봄 | 04 강의 Ray + EFA (읽기) |
| 런처는 매 실행 HF 가중치에서 새로 시작 (`--load_dir` 미설정) | 이어서 학습 불가 | 실행마다 다른 `--save-dir`·`--export-dir` |
| Megatron Bridge 0.6.x 어댑터 exporter는 `iter_*` 디렉터리만 받음 | 부모 디렉터리를 주면 `is not a distributed checkpoint` | 런처가 마지막 `iter_*`를 찾아 넘김 |
| 이 저장소에서 실제 AWS 실행은 못 해 봄 | 명령은 튜토리얼 원본과 같지만 미실측 | [validation.md](../labs/validation.md) |

## 7. 문제 해결

| 증상 | 원인 | 확인·조치 |
| --- | --- | --- |
| 파드 `Pending`, NodeClaim 없음 | NodePool·NodeClass 미준비, G·VT 쿼터 부족 | `kubectl describe nodepool gpu-g6e`, 남은 `REPLACE_WITH_...`, `quota_check` |
| NodeClaim이 Ready가 안 됨 | 서브넷·보안 그룹 선택자 불일치, AZ에 g6e 용량 없음 | `kubectl describe nodeclaim`, `kubectl get nodeclass default -o yaml`과 비교 |
| `ContainerCreating`이 오래 감 | 18GiB pull | `kubectl describe pod`에 `Pulling image`면 기다림 |
| `ephemeral-storage`·`DiskPressure`로 축출 | 루트 볼륨 부족 | NodeClass `ephemeralStorage.size: 300Gi` 확인 |
| `CUDA out of memory` | micro batch를 키움 | `--micro-batch-size 1`, `model.recompute_granularity=selective` |
| 모델·데이터 다운로드 실패 | 노드에 인터넷 없음, HF 익명 한도 | NAT 확인, `hf-token` secret |
| 잡은 끝났는데 노드가 남음 | `consolidateAfter: 10m` | 10분 기다린 뒤 `kubectl get nodeclaims` |

## 8. 확인 문제

1. 같은 LoRA를 g5.12xlarge(A10G 24GB × 4)에서 하면 TP=1이 가능할까요? bf16 가중치 크기로 판단하세요.
2. `limits: nvidia.com/gpu: "4"`를 지우면 어떤 사고가 날 수 있나요?
3. SidecarMode 대신 K8sJobMode를 쓰면 비용과 시간이 어떻게 달라지나요?
4. 이 잡을 Slurm(01 강의)으로 옮긴다면 RayJob의 어떤 기능을 무엇으로 대신해야 하나요?
