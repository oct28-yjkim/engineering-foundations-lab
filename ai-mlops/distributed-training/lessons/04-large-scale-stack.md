# 04. 대규모 학습 스택 — EFA·Pyxis·GDS·MoE (읽기 전용)

[← 03 KubeRay LoRA](03-kuberay-lora.md) · [코스 홈](../README.md)

[용어 사전](../glossary.md) · 튜토리얼: [EFA](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/efa-setup/) · [DLAMI 호스트](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/environment/dlami-host-setup/) · [컨테이너 (NGC + EFA)](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/environment/container-ngc-efa/) · [GDS](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/environment/gds-gpudirect-storage/) · [MoE / Hybrid-EP](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/environment/moe-hybrid-ep/) · [Ray + EFA on EKS](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/orchestration/ray-on-eks-efa/)

> **비용 경고 — 이 강의는 실습하지 않습니다.** 이 층은 EFA가 붙은 p5·p6급 노드 2대 이상이 있어야 의미가 있습니다. p5.48xlarge는 us-east-2 온디맨드 **$55.04/h**(한 대), 튜토리얼의 Ray + EFA LAB은 p5.48xlarge 2대 Capacity Block으로 **8시간 약 $739, 24시간 약 $1,993**이며 **선불·환불 불가**입니다. 개인 학습에서는 구조와 판정 기준을 읽고, 계산 LAB만 합니다.

서버를 늘렸는데 학습이 빨라지지 않는다면 GPU가 무엇을 기다리는지부터 살펴봅니다. 다른 서버와 계산 결과를 주고받는 경로와 저장소에서 훈련 데이터를 읽는 경로를 나눠 봅니다. 실제 장비는 빌리지 않고 전송 시간만 계산합니다.

이 강의를 마치면:

- 호스트(DLAMI) → 컨테이너(Enroot·Pyxis) → 네트워크(EFA) → 스토리지(GDS) 층에서 각각 무엇을 확인해야 하는지 압니다.
- MoE에서 EP를 노드 안(EP × TP ≤ 8)에 둬야 하는 이유를 대역폭 숫자로 설명합니다.
- 같은 학습을 Slurm(01)과 KubeRay(03)로 구성할 때 EFA를 붙이는 방법의 차이를 압니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| EFA | 전용 고속도로 | OS 커널을 우회하는 AWS 네트워크 장치. p5·p6는 인스턴스당 3.2 Tbps(400 GB/s) |
| libfabric / aws-ofi-nccl | 고속도로 진입로 | NCCL이 EFA를 쓰게 하는 라이브러리와 플러그인 |
| GPUDirect RDMA | 택배를 집 앞 대신 방 안까지 | 노드 간 전송이 호스트 메모리를 거치지 않고 GPU 메모리로 |
| Enroot | 루트 없이 여는 컨테이너 | 이미지를 squashfs(.sqsh)로 풀어 비특권 실행 |
| Pyxis | srun에 붙는 컨테이너 버튼 | `srun --container-image=...` 옵션을 추가하는 SPANK 플러그인 |
| GDS | 창고에서 GPU로 직배송 | FSx for Lustre 등의 파일을 CPU 메모리 없이 GPU로 읽기 |
| DLAMI | 학습용 표준 OS 이미지 | 드라이버·CUDA·EFA·NCCL 테스트가 깔린 AMI, 커널 고정 |

## 2. 구조

**그림 4-1. 물리 구조: p5/p6 노드 한 대의 층과 EFA·FSx**

```mermaid
flowchart TB
    subgraph NODE["p5/p6 노드 1대 (GPU 8)"]
        direction TB
        G["GPU 0~7<br/>NVLink/NVSwitch (노드 안 수백 GB/s/GPU)"]
        C["컨테이너 (Enroot/Pyxis 또는 containerd)<br/>NGC PyTorch · NCCL · aws-ofi-nccl · libfabric"]
        H["호스트 (DLAMI, 커널 고정)<br/>NVIDIA 드라이버 · EFA 커널 드라이버 · nvidia-fs(GDS) · Lustre client"]
        N["EFA × 8~16 (인스턴스당 400 GB/s → GPU당 약 50 GB/s)"]
        G --- C --- H --- N
    end
    N <== "EFA (같은 Capacity Block = 같은 UltraCluster)" ==> N2["다른 노드의 EFA"]
    H <-. "GDS: FSx for Lustre (EFA 경유)" .-> FSX[("FSx for Lustre")]
```

**그림 4-2. 논리 구조: 노드 사이 통신 소프트웨어 스택**

```mermaid
flowchart LR
    PT["PyTorch<br/>torch.distributed"] --> NC["NCCL<br/>집합 통신"]
    NC --> PL["aws-ofi-nccl<br/>NCCL 네트워크 플러그인"]
    PL --> LF["libfabric<br/>efa provider"]
    LF --> DEV["EFA 장치<br/>커널 드라이버"]
    NC -. "노드 안은 플러그인 없이" .-> NV["NVLink·NVSwitch"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class PT,NC,PL,LF proc
    class DEV,NV store
```

## 3. 동작 흐름 — 첫 학습 전에 거치는 검증 게이트

튜토리얼 [Slurm 기반 학습 클러스터](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/architectures/large-scale-gpu-training/)의 순서를 그대로 옮겼습니다. 아래 단계가 실패하면 위 단계는 의미가 없습니다.

**그림 4-3. 동작 흐름: 첫 학습 전에 거치는 검증**

```mermaid
flowchart LR
    A["① 용량<br/>Capacity Block 구매"] --> B["② 호스트<br/>uname -r 고정 · nvidia-smi · fi_info -p efa"]
    B --> C["③ 1노드 NCCL<br/>NVLink만"]
    C --> D["④ 2노드 호스트 nccl-tests<br/>Using network Libfabric · found N nics"]
    D --> E["⑤ 컨테이너 안 PyTorch 측정<br/>호스트와 비슷한가"]
    E --> F["⑥ fi_pingpong 지연"]
    F --> G["⑦ GDS 점검<br/>gdscheck -p · gdsio"]
    G --> H["⑧ 실제 모델로 수십 iteration<br/>기준선 기록"]
```

## 4. 기능 — 층별로 확인할 것

| 층 | 핵심 원칙 | 확인 명령·로그 | 튜토리얼 |
| --- | --- | --- | --- |
| 호스트 | 커널을 올리지 않는다. EFA·Lustre 모듈이 커널에 묶임 | `uname -r`이 AMI 기본값, `fi_info -p efa`, `nvidia-smi` | DLAMI 호스트 |
| 컨테이너 | NGC 베이스 + EFA installer. 같은 RUN에서 `apt-get update`, NGC의 Open MPI 위에 다른 MPI를 얹지 않음 | `/dev/infiniband`가 컨테이너에서 보임 (`ENROOT_RESTRICT_DEV n`) | 컨테이너 (NGC + EFA) |
| Enroot·Pyxis | `/run/enroot`를 tmpfiles로 매 부팅 보장, 캐시는 로컬 NVMe | `srun --help` 에 `--container-image` | Slurm + Pyxis + Enroot |
| 네트워크 | EFA 환경에서는 `NCCL_NET`·`NCCL_IB_*`를 건드리지 않음. IB 설정 잔재 제거 | `Using network Libfabric`, `provider is efa (found 8 nics)`, `via NET/Libfabric/.../GDRDMA` | EFA |
| 배치 | 한 Capacity Block 안은 같은 UltraCluster. 블록을 나누면 spine이 다를 수 있음. Placement Group 지정 불가 | `aws ec2 describe-instance-topology` | EFA |
| 스토리지 | GDS는 nvidia-fs 드라이버 + FSx 클라이언트 EFA 설정 + `gdscheck -p` 5줄 확인 | `gdscheck -p`, `gdsio`, nvidia-fs 카운터 | GDS |
| MoE | EP × TP ≤ 8로 EP 그룹을 노드 안에. 노드 간 all-to-all 상한은 GPU당 약 50 GB/s | Megatron `--moe-flex-dispatcher-backend hybridep` | MoE / Hybrid-EP |

### Slurm과 KubeRay에서 EFA를 붙이는 방법

| 항목 | Slurm (01 강의 확장) | KubeRay on EKS (03 강의 확장) |
| --- | --- | --- |
| 노드 준비 | DLAMI + Slurm·Pyxis·Enroot를 구운 AMI | Auto Mode NodePool + EFA 보안 그룹(자기 참조 전체 허용) + Capacity Block AZ 서브넷 |
| EFA 장치 노출 | 호스트에 그대로, 컨테이너는 `ENROOT_RESTRICT_DEV n` | EFA device plugin → 파드가 `vpc.amazonaws.com/efa` 요청 |
| 이미지 | NGC 이미지 → `.sqsh`로 공유 스토리지에 | aws-ofi-nccl을 넣은 Ray 이미지 (튜토리얼 `Dockerfile.efa`) |
| 실행 | `srun --mpi=pmix --cpus-per-task=24 --container-image=...` | RayJob, 워커 파드마다 GPU 8 + EFA 장치 |

## 5. LAB — 설계 판정 계산 (GPU 없이, $0)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　모델 크기와 병렬화 방식 → 장치별 메모리 및 통신 한도

1. **Skydive에 요청** “이 실습에서 ‘모델 크기와 병렬화 방식’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 계산 가능한 값부터 손으로 구하세요. 실제 장비가 필요한 측정은 환경과 비용을 확인하고 추정값과 따로 기록하세요.
3. **결과 확인** **장치별 메모리 및 통신 한도**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** Capacity Block 두 개(각 2대)를 따로 샀을 때 nccl-tests를 어떻게 나눠 측정해야 하나요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

MoE 병렬화 구성이 노드 안에 들어가는지와, 노드 간 all-to-all이 어디서 막히는지를 계산합니다. 숫자는 튜토리얼의 B200 2노드 실측(EFA 400 GB/s/노드, 노드 안 EP dispatch 419 GB/s)을 씁니다.

```bash
python3 - <<'PY'
GPUS_PER_NODE = 8
EFA_PER_NODE = 400          # GB/s, p6-b200 인스턴스당 (튜토리얼)
NVLINK_EP = 419             # GB/s, 노드 안 EP dispatch 실측 (튜토리얼, FP8)

def check(ep, tp, pp, nodes):
    world = nodes * GPUS_PER_NODE
    dp = world // (ep * tp * pp) if world % (ep * tp * pp) == 0 else None   # EP 그룹이 몇 벌 복제되는가
    inside = ep * tp <= GPUS_PER_NODE
    per_gpu_efa = EFA_PER_NODE / GPUS_PER_NODE
    path = f"노드 안 NVLink (~{NVLINK_EP} GB/s)" if inside else f"노드 간 EFA (GPU당 ~{per_gpu_efa:.0f} GB/s 상한)"
    verdict = "OK" if inside and dp else ("GPU 수가 나누어떨어지지 않음" if not dp else "EP 그룹이 노드를 넘음")
    print(f"EP={ep:2d} TP={tp} PP={pp} nodes={nodes} → 복제={dp}  all-to-all 경로: {path:32s} {verdict}")

for cfg in [(8, 1, 1, 2), (4, 2, 1, 2), (16, 1, 1, 2), (8, 2, 1, 4), (8, 1, 2, 4)]:
    check(*cfg)
PY
```

예상 출력:

<!-- lab: expect -->
```text
EP= 8 TP=1 PP=1 nodes=2 → 복제=2  all-to-all 경로: 노드 안 NVLink (~419 GB/s)          OK
EP= 4 TP=2 PP=1 nodes=2 → 복제=2  all-to-all 경로: 노드 안 NVLink (~419 GB/s)          OK
EP=16 TP=1 PP=1 nodes=2 → 복제=1  all-to-all 경로: 노드 간 EFA (GPU당 ~50 GB/s 상한)      EP 그룹이 노드를 넘음
EP= 8 TP=2 PP=1 nodes=4 → 복제=2  all-to-all 경로: 노드 간 EFA (GPU당 ~50 GB/s 상한)      EP 그룹이 노드를 넘음
EP= 8 TP=1 PP=2 nodes=4 → 복제=2  all-to-all 경로: 노드 안 NVLink (~419 GB/s)          OK
```

`복제`는 EP 그룹(EP×TP×PP개 GPU)이 클러스터에 몇 벌 있는지입니다. Megatron에서 EP는 데이터 병렬 그룹 안에서 잘리므로 실제 DP 크기와는 다를 수 있고, 이 계산은 "EP 그룹이 한 노드 안에 들어가는가"만 판정합니다.

튜토리얼에 따르면 노드 안 전용으로 빌드한 Hybrid-EP에서 EP 그룹이 노드를 넘으면 성능이 조용히 떨어지는 대신 시작 시점에 `Inter-node communication is not supported` 메시지로 바로 종료됩니다.

## 6. 제약사항

| 제약 | 영향 | 대응 |
| --- | --- | --- |
| Capacity Block은 선불·환불 불가, 최소 1일 | 개인 학습으로는 부담이 큼 | 이 강의는 읽기, 용량 계획은 [GPU 용량 계획 03](../../gpu-capacity-planning/lessons/03-purchase-options.md) |
| EFA는 AZ 안에서만 동작 | 노드·서브넷·Capacity Block이 같은 AZ여야 함 | NodePool·서브넷 선택자를 AZ로 고정 |
| g4dn.xlarge·g5.xlarge 같은 작은 인스턴스는 EFA 미지원 | 싼 노드로 EFA 연습 불가 | EFA 지원 타입은 EC2 문서의 지원 목록 확인 |
| 커널 업그레이드 시 EFA·Lustre 모듈 깨짐 | 통신 초기화 실패, FSx 마운트 실패 | 커널 hold, 패치는 새 DLAMI로 교체 |

## 7. 문제 해결 (튜토리얼 요약)

| 증상 | 원인 | 조치 |
| --- | --- | --- |
| `Using network Socket` | EFA 플러그인 미로드 | `NCCL_NET_PLUGIN`(ofi) 유지, IB용 `NCCL_*` 제거 |
| `Libfabric`인데 대역폭 1/4~1/10 | rank당 CPU 1개 | `--cpus-per-task=24` (p5) |
| 컨테이너에서 `/dev/infiniband` 없음 | cgroup 장치 격리, `ENROOT_RESTRICT_DEV` | `ConstrainDevices` 확인, `ENROOT_RESTRICT_DEV n` |
| Pyxis 잡 `mkdir: cannot create directory '/run/enroot'` | 재부팅으로 `/run` 비워짐 | `/etc/tmpfiles.d/enroot.conf` |
| EFA 장치 미인식 | 커널이 바뀜 | `uname -r` 비교, AMI 기본 커널로 |
| ConnectX-7 장치가 보임 | B200 세대의 미연결 장치 | 무시. IB 경로를 강제하지 않기 |

## 8. 확인 문제

1. p5.48xlarge 2대(16 GPU)로 MoE를 학습할 때 EP=16을 쓰면 어떤 일이 생기나요? 대안 구성을 하나 제시하세요.
2. Capacity Block 두 개(각 2대)를 따로 샀을 때 nccl-tests를 어떻게 나눠 측정해야 하나요?
3. 커널을 올리면 안 되는데 보안 패치가 필요하다면 어떻게 하나요?
4. 03 강의의 RayJob을 p5 2대 EFA 구성으로 바꿀 때 추가해야 할 쿠버네티스 리소스 세 가지는?
