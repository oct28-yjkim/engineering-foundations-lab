# 00. 개요 — GPU 여러 장으로 학습한다는 것

[코스 홈](../README.md) · [환경 준비](../environment.md) · [다음: 01 Slurm →](01-slurm.md)

[용어 사전](../glossary.md) · [튜토리얼: Slurm 기반 학습 클러스터 아키텍처](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/architectures/large-scale-gpu-training/)

연습 문제를 네 사람이 나눠 풀면 한 사람이 풀 때보다 네 배 빨리 끝날까요? 각자 푼 결과를 모으고 다음 문제에 적용할 공통 규칙을 정하는 시간이 얼마나 드느냐에 달려 있습니다. GPU 네 장에 학습 데이터를 나눠 줄 때도 비슷한 일이 생깁니다.

각 GPU는 같은 모델로 다른 예제를 보고, 모델의 숫자들을 어느 방향으로 얼마나 바꾸면 좋을지 계산합니다. 이 값이 **기울기**입니다. 다음 계산을 같은 모델에서 출발하려면 각자가 구한 기울기를 모아야 합니다. 학습할 숫자가 많을수록 서로 보낼 값도 늘어납니다.

첫 실습에서는 같은 모델 전체를 학습할 때와 일부 작은 행렬만 학습하는 방식(LoRA)을 비교합니다. GPU가 없어도 두 경우에 주고받을 데이터의 크기와 전송 시간을 계산해 볼 수 있습니다.

이 강의를 마치면:

- 데이터·텐서·파이프라인·expert 병렬화가 각각 무엇을 나누고 어떤 통신을 만드는지 설명합니다.
- 학습 클러스터의 층(용량 → 호스트 → 스케줄러 → 컨테이너 → 네트워크 → 스토리지)을 그립니다.
- 스텝당 통신량을 직접 계산해 "왜 LoRA는 PCIe로 충분하고 전체 학습은 EFA가 필요한가"를 숫자로 답합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 데이터 병렬 (DP) | 같은 문제집을 여러 명이 다른 페이지로 풀고 답을 맞춤 | 각 GPU가 같은 모델로 다른 데이터를 처리하고 계산한 기울기를 합칩니다. |
| 텐서 병렬 (TP) | 큰 곱셈 하나를 여럿이 나눠 계산 | 한 층의 행렬을 여러 GPU로 나눠 계산한 뒤 결과를 모읍니다. |
| 파이프라인 병렬 (PP) | 공장 조립 라인 | 신경망의 층을 구간별로 나눠 맡고 계산한 중간값을 다음 GPU에 보냅니다. |
| Expert 병렬 (EP) | 과목별 전문 강사에게 질문 보내기 | MoE expert를 나눠 두고 토큰을 담당 GPU로 보냄 |
| 집합 통신 | 단체 대화방 | 모든 rank가 함께 하는 통신 (all-reduce, all-to-all) |
| 스케줄러 | 회의실 예약 시스템 | 노드·GPU를 잡에 배정하고 프로세스를 띄움 (Slurm, Kubernetes) |

## 2. 구조 — 학습 클러스터의 층

**그림 0-1. 논리 구조: 학습 클러스터의 층**

```mermaid
flowchart TB
    CAP["용량 확보<br/>On-Demand · Capacity Block<br/>(GPU 용량 계획 코스)"]
    HOST["호스트<br/>드라이버 · CUDA · EFA 드라이버<br/>(DLAMI)"]
    SCHED["스케줄러<br/>Slurm (01) 또는 Kubernetes + KubeRay (03)"]
    CTR["컨테이너<br/>Enroot·Pyxis (04) 또는 containerd"]
    NET["노드 간 네트워크<br/>NCCL → aws-ofi-nccl → EFA (02, 04)"]
    STO["스토리지<br/>EBS · EFS · FSx for Lustre · GDS (04)"]
    APP["학습 코드<br/>torchrun · Megatron · DeepSpeed"]
    CAP --> HOST --> SCHED --> CTR --> APP
    APP <--> NET
    APP <--> STO
```

**그림 0-2. 물리 구조: GPU 노드 2대 학습 클러스터 배치**

```mermaid
flowchart TB
    LOGIN["로그인·헤드 노드<br/>slurmctld 또는 쿠버네티스 컨트롤 플레인"]
    subgraph N1["GPU 노드 1"]
        G1["GPU 8장<br/>NVLink·NVSwitch"]
        E1["EFA NIC 여러 개"]
    end
    subgraph N2["GPU 노드 2"]
        G2["GPU 8장"]
        E2["EFA NIC"]
    end
    LOGIN -- "잡 배정" --> N1
    LOGIN --> N2
    E1 <== "EFA (같은 placement group)" ==> E2
    FSX[("FSx for Lustre<br/>데이터 · 체크포인트")] --- N1
    FSX --- N2
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class LOGIN ctrl
    class G1,G2,E1,E2 proc
    class FSX store
```

튜토리얼의 [Slurm 기반 GPU 학습 클러스터](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/architectures/large-scale-gpu-training/)는 이 층을 1단계(Capacity Block)부터 8단계(MoE)까지 순서대로 쌓습니다. 이 코스는 비싼 층(EFA·GDS·p5)은 읽기로 두고, 무료이거나 싼 층(Slurm, 통신 원리, 단일 노드 KubeRay)을 손으로 해 봅니다.

## 3. 동작 흐름 — 데이터 병렬 학습 한 스텝

**그림 0-3. 동작 흐름: 데이터 병렬 학습 한 스텝**

```mermaid
sequenceDiagram
    autonumber
    participant S as 스케줄러 (srun / RayJob)
    participant R0 as rank 0 (GPU0)
    participant R1 as rank 1 (GPU1)
    S->>R0: 프로세스 실행, RANK=0, WORLD_SIZE=2, MASTER_ADDR
    S->>R1: 프로세스 실행, RANK=1, WORLD_SIZE=2, MASTER_ADDR
    R0->>R1: rendezvous (MASTER_ADDR:PORT에서 서로 찾기)
    Note over R0,R1: 각자 다른 미니배치로 forward·backward
    R0->>R1: gradient all-reduce (NCCL)
    R1->>R0: gradient all-reduce (NCCL)
    Note over R0,R1: 같은 평균 gradient로 optimizer step → 모델이 다시 같아짐
```

스케줄러가 하는 일은 "몇 번째 참가자인지, 전체가 몇 명인지, 대표가 어디 있는지"를 각 프로세스에 알려 주는 것까지입니다. 그다음 통신은 NCCL이 직접 합니다.

## 4. 기능 — 병렬화 방식별 통신

**무엇을 나누고 통신하나**

| 방식 | 나누는 것 | 스텝마다 생기는 통신 |
| --- | --- | --- |
| DP | 데이터 | gradient all-reduce 1회 |
| TP | 층 내부 행렬 | 층마다 activation all-reduce 2회 |
| PP | 층 구간 | 구간 경계에서 activation 전달 |
| EP | MoE expert | 토큰 all-to-all 2회 (dispatch, combine) |

**통신량과 적합한 연결**

| 방식 | 통신 크기 | 잘 맞는 연결 |
| --- | --- | --- |
| DP | 학습 파라미터 수 × 2바이트(bf16) | 노드 간도 가능 |
| TP | 배치 × 시퀀스 × hidden | 노드 안 NVLink만 |
| PP | 마이크로배치 × 시퀀스 × hidden | 노드 간도 가능 |
| EP | 토큰 × hidden | 노드 안 권장 |

규칙은 하나입니다. **자주, 많이 통신하는 방식(TP, EP)은 가장 빠른 연결(노드 안 NVLink) 안에 두고, 드물게 통신하는 방식(DP, PP)을 노드 사이에 둡니다.** [03 강의](03-kuberay-lora.md)의 g6e.12xlarge는 GPU 사이에 NVLink가 없고 PCIe뿐이라 TP=1, DP=4를 고릅니다.

## 5. LAB — 스텝당 통신 시간 계산

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　스텝당 전송량과 대역폭 → 통신에 드는 시간

1. **Skydive에 요청** “이 실습에서 ‘스텝당 전송량과 대역폭’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 계산 가능한 값부터 손으로 구하세요. 실제 장비가 필요한 측정은 환경과 비용을 확인하고 추정값과 따로 기록하세요.
3. **결과 확인** **통신에 드는 시간**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 8 GPU 2노드에서 DP로 1.5B 모델을 전체 학습할 때 스텝당 gradient all-reduce 데이터는 몇 GB인가요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

GPU 없이 계산만 합니다. 저장소 루트에서 실행합니다.

```bash
python3 - <<'PY'
# 데이터 병렬에서 gradient all-reduce가 보내는 양과 걸리는 시간
def allreduce_time(nbytes, ranks, gbps):
    # ring all-reduce: rank마다 2*(N-1)/N * 데이터 크기를 보냄
    sent = 2 * (ranks - 1) / ranks * nbytes
    return sent / (gbps * 1e9)

cases = [
    ("Qwen3-8B 전체 학습 (bf16 grad)", 8.2e9 * 2),
    ("Qwen3-8B LoRA r=8 (bf16 grad)", 5.3e6 * 2),
]
links = [("PCIe 4.0 x16 (~25 GB/s)", 25), ("EFA p5 노드당 (~400 GB/s)", 400), ("10GbE TCP (~1.2 GB/s)", 1.2)]
for name, nbytes in cases:
    print(f"\n{name}: grad {nbytes/1e9:.3f} GB")
    for lname, gbps in links:
        t = allreduce_time(nbytes, 4, gbps)
        print(f"  4 rank, {lname:28s} -> {t*1e3:10.1f} ms/step")
PY
```

예상 출력:

<!-- lab: expect -->
```text
Qwen3-8B 전체 학습 (bf16 grad): grad 16.400 GB
  4 rank, PCIe 4.0 x16 (~25 GB/s)      ->      984.0 ms/step
  4 rank, EFA p5 노드당 (~400 GB/s)       ->       61.5 ms/step
  4 rank, 10GbE TCP (~1.2 GB/s)        ->    20500.0 ms/step

Qwen3-8B LoRA r=8 (bf16 grad): grad 0.011 GB
  4 rank, PCIe 4.0 x16 (~25 GB/s)      ->        0.6 ms/step
  4 rank, EFA p5 노드당 (~400 GB/s)       ->        0.0 ms/step
  4 rank, 10GbE TCP (~1.2 GB/s)        ->       13.2 ms/step
```

읽는 법: 전체 학습은 TCP로 하면 스텝마다 20초를 통신에 씁니다. LoRA는 학습하는 파라미터가 530만 개(튜토리얼 기준)뿐이라 PCIe로도 1ms 미만입니다. 그래서 03 강의는 EFA 없는 단일 노드로 충분하고, 04 강의의 전체 학습은 EFA와 Capacity Block이 필요합니다.

직접 바꿔 볼 것: `ranks`를 16으로(2노드 × 8 GPU), 파라미터를 70e9로 바꿔 봅니다.

같은 연결에서 두 학습 방식을 먼저 비교해 보세요. 초당 25GB를 보낸다고 가정하면 한 번 정보를 모으는 데 984ms와 0.6ms가 걸립니다. 이 숫자는 전송량을 대역폭으로 나눈 추정치입니다. 실제 학습 시간에는 계산도 들어가고, 계산하면서 일부를 동시에 전송할 수도 있습니다.

## 6. 제약사항

| 제약 | 영향 | 대응 |
| --- | --- | --- |
| 위 계산은 대역폭만 보고 지연·겹침(overlap)을 무시 | 실제 스텝 시간과 다름 | 02 강의에서 실측, NCCL은 backward와 통신을 겹침 |
| TP는 NVLink 없는 GPU에서 매우 느림 | g6e(L40S)·g5 계열에서 TP 비효율 | 모델이 한 장에 들어가면 TP=1 |
| DP는 GPU마다 모델 전체 + optimizer 상태가 필요 | 큰 모델은 한 장에 안 들어감 | ZeRO·FSDP로 상태를 나누거나 TP/PP 병행 (메모리 계산은 [GPU 용량 계획 02](../../gpu-capacity-planning/lessons/02-memory-sizing.md)) |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| GPU를 늘렸는데 스텝이 느려짐 | 통신 시간 비중. NCCL 로그의 경로(NVLink/PCIe/Socket) |
| rank 하나만 느림 (straggler) | 그 노드의 GPU 클럭·온도·네트워크. [GPU 관측 분산 편](../../../ai-inference/gpu-observability/distributed.md) |
| 학습 시작 전 멈춤 | rendezvous: MASTER_ADDR·포트·방화벽 (01 강의 LAB) |

## 8. 확인 문제

1. TP를 노드 사이에 두면 왜 안 되나요? 통신 횟수와 크기로 설명하세요.
2. 8 GPU 2노드에서 DP로 1.5B 모델을 전체 학습할 때 스텝당 gradient all-reduce 데이터는 몇 GB인가요?
3. LoRA 학습에서 EFA가 거의 필요 없는 이유를 숫자로 설명하세요.
