# 01. EKS에 GPU 노드 붙이기 — Auto Mode NodePool과 GPU Operator

[← 00 개요](00-overview.md) · [코스 홈](../README.md) · [다음: 02 오토스케일 →](02-autoscaling.md)

[용어 사전](../glossary.md) · [튜토리얼: GPU Operator (Private EKS)](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/orchestration/private-eks-gpu-operator/) · [EKS Auto Mode 가속 워크로드](https://docs.aws.amazon.com/eks/latest/userguide/auto-accelerated.html) · [NVIDIA GPU Operator](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/index.html)

> **실습비:** EKS 클러스터 $0.10/h + g6.xlarge(L4 24GB) $0.805/h(Auto Mode 관리비 별도). 클러스터 생성 15분 + GPU 테스트 15분 + 삭제 10분이면 **1회 약 $1~2**입니다.

GPU가 달린 서버를 추가해도 컨테이너가 곧바로 GPU를 쓸 수 있는 건 아닙니다. 드라이버가 장치를 제어하고, 컨테이너 툴킷이 접근을 열고, 디바이스 플러그인이 쓸 수 있는 GPU 수를 쿠버네티스에 알립니다. EKS Auto Mode와 GPU Operator가 이 구성을 어떻게 준비하는지 비교합니다.

이 강의를 마치면:

- GPU 파드 하나가 `nvidia.com/gpu: 1`을 요청해서 실제 GPU에 닿기까지의 경로를 설명합니다.
- Auto Mode NodePool의 `requirements`·`taints`·`limits`·`disruption`이 비용과 어떤 관계인지 압니다.
- EKS Auto Mode에 g6.xlarge NodePool을 만들고 CUDA 테스트 파드로 GPU를 확인합니다.
- 인터넷이 없는 Private EKS에서 GPU Operator를 설치할 때 무엇을 미리 준비해야 하는지 압니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| NVIDIA 드라이버 | GPU 운전면허 | 서버에서 GPU를 제어하고 CUDA 프로그램이 장치를 쓸 수 있게 합니다. |
| 컨테이너 툴킷 | 컨테이너에 GPU 꽂아 주는 어댑터 | containerd가 컨테이너 안에 `/dev/nvidia*`와 드라이버 라이브러리를 넣게 함 |
| 디바이스 플러그인 | GPU 재고 신고 | 쿠버네티스가 GPU를 배정할 수 있도록 노드의 GPU 수를 `nvidia.com/gpu`로 등록합니다. |
| NodePool | 노드 주문서 | "g6.xlarge만, 온디맨드만, GPU 최대 2장, 비면 5분 뒤 반납" |
| taint `nvidia.com/gpu:NoSchedule` | GPU 노드 출입 제한 | 일반 파드가 비싼 GPU 노드에 올라가지 못하게 막음 |
| GPU Operator | GPU 설치 기사 | 위 세 가지 + DCGM exporter + 검증기를 DaemonSet으로 관리 |

## 2. 구조

**그림 1-1a. 물리 구조: EKS Auto Mode에서 GPU를 요청할 때**

```mermaid
flowchart TB
    NP["NodePool · gpu-g6"] -->|"노드 설정 참조"| NC["NodeClass · default"]
    NC -->|"서브넷 · 보안 그룹 · 역할"| N["GPU 노드 · Auto Mode AMI"]
    N -->|"GPU 1개 제공"| P["GPU를 요청한 파드"]
```

이 예는 온디맨드 `g6.xlarge`를 쓰고 GPU 한도를 2개로 둡니다. 노드의 드라이버·툴킷·디바이스 플러그인이 GPU를 노출합니다. 파드에는 `nvidia.com/gpu` taint에 맞는 toleration과 GPU 1개 요청이 필요합니다. 빈 노드는 5분 뒤 정리 대상이 됩니다.

**그림 1-1b. 물리 구조: 일반 노드 그룹에서 GPU Operator를 쓸 때**

```mermaid
flowchart TB
    O["GPU Operator · Helm"] -->|"구성 요소 관리"| D["DaemonSet"]
    D -->|"노드에 배치"| N["일반 AMI 또는 GPU AMI"]
```

Operator가 관리하는 항목은 드라이버, 툴킷, 디바이스 플러그인, dcgm-exporter와 검증기입니다.

**그림 1-2. 논리 구조: GPU가 스케줄러에 보이기까지**

```mermaid
flowchart LR
    DRV["NVIDIA 드라이버<br/>+ 컨테이너 툴킷"] --> DP["디바이스 플러그인<br/>kubelet에 GPU 등록"]
    DP --> AL["노드 allocatable<br/>nvidia.com/gpu: 1"]
    TAINT["노드 taint<br/>nvidia.com/gpu:NoSchedule"] -. "GPU 안 쓰는 파드 차단" .-> SCH
    POD["파드<br/>requests nvidia.com/gpu: 1<br/>+ toleration"] --> SCH["kube-scheduler"]
    AL --> SCH
    SCH --> BIND["GPU 노드에 배치"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class DRV,DP proc
    class AL store
    class TAINT,SCH ctrl
```

| 항목 | Auto Mode | 일반 EKS + GPU Operator |
| --- | --- | --- |
| 드라이버 | 노드 AMI에 포함 (AWS 관리) | Operator의 driver DaemonSet 또는 GPU AMI |
| 디바이스 플러그인 | 포함 | Operator가 설치 |
| DCGM exporter | 직접 설치 (03 강의 튜토리얼처럼 Helm) | Operator가 설치 |
| 노드 증감 | NodePool (Karpenter 내장) | Cluster Autoscaler 또는 Karpenter 직접 설치 |
| 추가 요금 | 인스턴스별 Auto Mode 관리비 | 없음 (운영 노력) |
| 인터넷 없는 클러스터 | VPC 엔드포인트 필요 | 이미지 전부 ECR로 미러링 필요 (튜토리얼) |

## 3. 동작 흐름 — GPU 파드 하나가 뜨기까지

**그림 1-3. 동작 흐름: GPU 파드 하나가 뜨기까지**

```mermaid
sequenceDiagram
    autonumber
    participant U as kubectl apply cuda-test.yaml
    participant S as 스케줄러
    participant K as Auto Mode (Karpenter)
    participant N as 새 g6.xlarge
    participant D as 디바이스 플러그인
    U->>S: Pod (nvidia.com/gpu: 1, toleration)
    S->>S: GPU 자원이 있는 노드 없음 → Pending
    K->>K: Pending Pod에 맞는 NodePool 찾기 (gpu-g6)
    K->>N: NodeClaim → EC2 기동 (1~3분)
    N->>D: 부팅 후 플러그인이 GPU 1장 신고
    S->>N: Pod 배치
    N->>N: 툴킷이 /dev/nvidia0 + 드라이버 라이브러리를 컨테이너에 주입
    N-->>U: vectorAdd → Test PASSED → Pod 종료
    K->>K: 노드가 비고 5분 뒤 반납 (WhenEmpty)
```

## 4. 기능 — NodePool 필드와 비용

| 필드 | LAB 값 | 비용과의 관계 |
| --- | --- | --- |
| `requirements` instance-type | `g6.xlarge` | 비싼 타입이 실수로 뜨지 않게 고정. 여러 개를 나열하면 Karpenter가 싼 것부터 |
| `requirements` capacity-type | `on-demand` | `spot`을 추가하면 싸지만 회수될 수 있음 |
| `taints` | `nvidia.com/gpu:NoSchedule` | 일반 파드가 GPU 노드를 붙잡아 반납을 막는 사고 방지 |
| `limits.nvidia.com/gpu` | `"2"` | 무엇이 GPU를 요청해도 최대 2장(=2대). **요금 상한 장치** |
| `disruption` | `WhenEmpty`, `5m` | 빈 노드를 5분 뒤 반납. 길게 잡으면 재기동이 빠르지만 비쌈 |

## 5. LAB — Auto Mode에 GPU 노드 붙이기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　GPU 요청과 노드 선택 조건 → 노드 생성과 파드 배치 결과

1. **Skydive에 요청** “이 실습에서 ‘GPU 요청과 노드 선택 조건’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘5-1. 클러스터와 NodePool (약 15분, $0.10/h)’입니다.
3. **결과 확인** **노드 생성과 파드 배치 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** NodePool의 limits.nvidia.com/gpu를 "4"로 바꾸고 GPU 1장짜리 파드 6개를 만들면 어떻게 되나요?

실행기 계획 · 기본 제외 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 5-1. 클러스터와 NodePool (약 15분, $0.10/h)

<!-- lab: paid tier=gpu -->
```bash
export AWS_REGION=us-east-2
source ai-inference/cloud-gpu-serving/labs/eks/run.sh
up
```

`up`은 g6.xlarge 판매 AZ와 쿼터를 보여 주고, [eksctl-cluster.yaml](../labs/eks/eksctl-cluster.yaml)로 클러스터를 만든 뒤 [gpu-nodepool.yaml](../labs/eks/gpu-nodepool.yaml)을 적용합니다.

<!-- lab: paid tier=gpu -->
```bash
kubectl get nodepool gpu-g6        # READY True, NODES 0 이 정상 (아직 GPU Pod가 없음)
kubectl get nodes                   # Auto Mode 범용 노드만 보이거나 0개
```

### 5-2. GPU 테스트 파드 (여기부터 약 $0.91/h)

<!-- lab: paid tier=gpu -->
```bash
gpu_test
```

`gpu_test`는 [cuda-test.yaml](../labs/eks/cuda-test.yaml)을 적용하고 파드가 끝날 때까지 기다린 뒤 로그와 노드 라벨을 보여 줍니다. 다른 터미널에서 노드가 생기는 과정을 봅니다.

<!-- lab: paid tier=gpu skip reason="Ctrl+C로 끝내는 감시(-w) 명령" -->
```bash
kubectl get nodeclaims -w
kubectl get pod cuda-vectoradd -w
```

출력 예시:

```text
[Vector addition of 50000 elements]
Copy input data from the host memory to the CUDA device
CUDA kernel launch with 196 blocks of 256 threads
Copy output data from the CUDA device to the host memory
Test PASSED
Done
NAME                  STATUS   INSTANCE-TYPE   INSTANCE-GPU-MANUFACTURER
i-0abc...             Ready    g6.xlarge       nvidia
```

### 5-3. 노드가 사라지는 것 확인

<!-- lab: paid tier=gpu skip reason="Ctrl+C로 끝내는 감시(-w) 명령" -->
```bash
kubectl get nodeclaims -w           # Pod 삭제 후 약 5분 뒤 g6.xlarge가 사라짐
lab_cost serving
```

02 강의를 바로 이어서 할 거면 클러스터를 지우지 않습니다. 아니라면:

<!-- lab: paid tier=gpu -->
```bash
down                                # NodePool → 클러스터 삭제, gpu_left·cluster_left 확인
```

### 5-4. (읽기) 일반 EKS + Private 클러스터에서 GPU Operator

튜토리얼은 인터넷이 없는 EKS에 GPU Operator v25.3.4를 설치합니다. 순서만 정리합니다.

1. 필요한 이미지 목록(`gpu-operator-v25.3.4-images.txt`)을 ECR로 미러링 (`push-to-ecr.sh`)
2. `helm fetch https://helm.ngc.nvidia.com/nvidia/charts/gpu-operator-v25.3.4.tgz`로 차트를 미리 받기
3. values 파일의 레지스트리를 내 ECR로 바꾸고, 노드 OS에 맞는 precompiled driver 사용
4. `helm install gpu-operator gpu-operator-v25.3.4.tgz -n gpu-operator --create-namespace -f values-v25.3.4.yaml`
5. 검증: `kubectl wait --for=condition=ready pod -l app=nvidia-operator-validator -n gpu-operator --timeout=600s`, `kubectl get nodes -l nvidia.com/gpu.present=true`, `kubectl get runtimeclass`

Private 클러스터에서는 ECR(api, dkr), S3(게이트웨이), STS 등 VPC 엔드포인트가 있어야 이미지를 받을 수 있습니다.

## 6. 제약사항

| 제약 | 영향 | 대응 |
| --- | --- | --- |
| Auto Mode에는 인스턴스별 관리비가 붙음 | g6e.xlarge는 $0.145/h 추가 (Price List) | 장기 운영은 일반 EKS와 비교 |
| Auto Mode에 GPU Operator를 또 설치하면 드라이버·플러그인 충돌 | 노드가 GPU를 못 씀 | Auto Mode에서는 DCGM exporter만 따로 설치 |
| `limits`가 없으면 잘못된 replica 수가 그대로 GPU 노드 수가 됨 | 요금 폭탄 | 모든 GPU NodePool에 `limits` |
| 새 노드는 이미지를 처음부터 받음 | vLLM 이미지 수 GB, 기동 지연 | SOCI 인덱스, 작은 이미지, 미리 띄운 최소 replica |
| 이 저장소에서 AWS 실행은 못 해 봄 | 명령은 AWS 문서·튜토리얼 기준, 미실측 | [validation.md](../labs/validation.md) |

## 7. 문제 해결

| 증상 | 원인 | 확인·조치 |
| --- | --- | --- |
| 파드 `Pending`, NodeClaim 없음 | 쿼터 부족, NodePool 조건 불일치, toleration 없음 | `kubectl describe pod`, `kubectl describe nodepool gpu-g6`, `quota_check` |
| NodeClaim이 생겼다 사라짐 반복 | AZ에 g6.xlarge 용량 없음 | `kubectl describe nodeclaim`, `requirements`에 타입 추가 (g5.xlarge 등) |
| `Insufficient nvidia.com/gpu` | 디바이스 플러그인 미동작 (일반 EKS) | GPU Operator validator 로그 |
| GPU 노드에 일반 파드가 올라가 노드가 안 사라짐 | taint 없음 | NodePool `taints` 확인 |
| `ImagePullBackOff` (Private) | ECR 미러 누락, VPC 엔드포인트 없음 | 이미지 목록과 ECR 저장소 비교 |

## 8. 확인 문제

1. NodePool의 `limits.nvidia.com/gpu`를 "4"로 바꾸고 GPU 1장짜리 파드 6개를 만들면 어떻게 되나요?
2. Auto Mode 클러스터에 GPU Operator를 설치하면 안 되는 이유는?
3. `consolidateAfter`를 5분에서 1시간으로 바꿀 때의 장단점을 비용으로 설명하세요.
4. Private EKS에서 GPU Operator 설치 전에 준비해야 하는 것 세 가지는?
