# 02. 집합 통신 — all-reduce를 직접 만들고 nccl-tests 읽기

[← 01 Slurm](01-slurm.md) · [코스 홈](../README.md) · [다음: 03 KubeRay LoRA →](03-kuberay-lora.md)

[용어 사전](../glossary.md) · [튜토리얼: 분산 학습 검증 (nccl-tests)](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/environment/slurm-pyxis-enroot/#distributed-training-validation) · [nccl-tests PERFORMANCE.md](https://github.com/NVIDIA/nccl-tests/blob/master/doc/PERFORMANCE.md)

서로 다른 데이터를 학습한 GPU들이 다음 단계에서 같은 모델을 쓰려면 각자 계산한 기울기를 모아야 합니다. **all-reduce**는 그 합을 구해 모든 GPU에 돌려줍니다. 직접 구현한 뒤 nccl-tests 결과로 통신 속도를 읽어 봅니다.

이 강의를 마치면:

- ring all-reduce가 reduce-scatter와 all-gather 두 단계로 동작하는 과정을 코드로 따라갑니다.
- busbw = algbw × 2(N−1)/N 보정식이 왜 필요한지 설명합니다.
- 느린 노드 하나가 전체 통신을 끌어내리는 현상(straggler)을 재현합니다.
- nccl-tests 출력에서 정확성(`#wrong`), 경로(`Using network Libfabric`/`Socket`), 성능(큰 메시지의 busbw)을 순서대로 읽습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| all-reduce | 모두 자기 점수를 내고 합계를 모두가 받음 | 각 rank의 배열을 원소별로 더해 모든 rank에 돌려줌 |
| reduce-scatter | 합계를 조각별로 나눠 맡음 | 각자 계산한 값을 더한 뒤 각 프로세스가 합계의 일부만 나눠 갖습니다. |
| all-gather | 각자 맡은 조각을 돌려 봄 | 프로세스마다 맡은 조각을 서로 보내 모두가 전체 결과를 갖습니다. |
| all-to-all | 편지 교환 | rank마다 다른 데이터를 다른 rank에게 보냄 (MoE) |
| ring | 원탁 | 각 rank가 오른쪽에 보내고 왼쪽에서 받는 원형 연결 |
| algbw | 겉보기 속도 | 메시지 크기 ÷ 걸린 시간 |
| busbw | 링크 실속도 | algbw를 통신 패턴으로 보정. 링크 대역폭과 직접 비교 |

## 2. 구조 — ring all-reduce

**그림 2-1. 논리 구조: ring all-reduce의 조각 전달**

```mermaid
flowchart LR
    R0["rank 0<br/>[a0 a1 a2]"] -->|"조각 하나씩"| R1["rank 1<br/>[b0 b1 b2]"]
    R1 --> R2["rank 2<br/>[c0 c1 c2]"]
    R2 --> R0
```

**그림 2-2. 물리 구조: LAB의 rank 프로세스와 실제 GPU 클러스터의 통신 경로**

```mermaid
flowchart TB
    subgraph LAB["LAB: Docker Slurm"]
        R0["node1 컨테이너<br/>ring_allreduce.py rank 0"]
        R1["node2 컨테이너<br/>rank 1"]
        R2["node3 컨테이너<br/>rank 2"]
        R0 -- "TCP 소켓" --> R1
        R1 -- "TCP" --> R2
        R2 -- "TCP" --> R0
    end
    subgraph REAL["실제: p5 노드 2대"]
        GA["노드 A GPU 8장<br/>노드 안은 NVLink"]
        GB["노드 B GPU 8장"]
        GA <== "노드 사이는 EFA (NCCL)" ==> GB
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class R0,R1,R2,GA,GB proc
```

배열을 rank 수(N)만큼 조각으로 나눕니다. 각 단계에서 모두가 **동시에** 조각 하나를 오른쪽으로 보내고 왼쪽에서 받습니다.

| 단계 | 하는 일 | 끝나면 |
| --- | --- | --- |
| reduce-scatter (N−1번) | 받은 조각을 내 조각에 더해서 다음에 넘김 | rank마다 조각 하나의 **완성된 합계** |
| all-gather (N−1번) | 완성된 조각을 그대로 넘김 | 모든 rank가 **전체 합계** |

rank 하나가 보내는 총량은 2(N−1)/N × 메시지 크기입니다. N이 커져도 2배를 넘지 않아서, ring은 rank가 많아도 대역폭을 효율적으로 씁니다. 대신 단계 수가 2(N−1)이라 작은 메시지에서는 지연이 쌓입니다. NCCL은 그래서 크기·토폴로지에 따라 ring과 tree를 골라 씁니다.

## 3. 동작 흐름 — rendezvous부터 결과까지

**그림 2-3. 동작 흐름: rendezvous부터 결과까지**

```mermaid
sequenceDiagram
    autonumber
    participant S as srun
    participant R0 as rank 0 (MASTER_ADDR)
    participant R1 as rank 1
    participant R2 as rank 2
    S->>R0: SLURM_PROCID=0, SLURM_NTASKS=3
    S->>R1: SLURM_PROCID=1
    S->>R2: SLURM_PROCID=2
    R1->>R0: 내 주소는 이것 (rendezvous)
    R2->>R0: 내 주소는 이것
    R0-->>R1: 전체 주소록
    R0-->>R2: 전체 주소록
    Note over R0,R2: 오른쪽 이웃에 연결 → ring 완성
    loop reduce-scatter 2단계 + all-gather 2단계
        R0->>R1: 조각
        R1->>R2: 조각
        R2->>R0: 조각
    end
    Note over R0,R2: 모두 같은 합계 → 검사 (1+2+3=6)
```

NCCL도 같은 순서입니다. PyTorch의 `init_process_group`이 MASTER_ADDR에서 주소록(NCCL unique id)을 나누고, 그다음 NCCL이 GPU 사이 연결(NVLink, PCIe, 네트워크)을 직접 맺습니다.

## 4. 기능 — nccl-tests 결과 읽는 순서

튜토리얼이 정한 순서를 그대로 따릅니다. 앞 단계가 실패하면 뒤는 볼 필요가 없습니다.

| 순서 | 볼 곳 | 정상 | 비정상이면 |
| --- | --- | --- | --- |
| ① 정확성 | `# Out of bounds values : 0 OK`, 표의 `#wrong` 열 | 모두 0 | 성능과 무관하게 실패 (GPU·메모리 불량 의심) |
| ② 경로 | `NCCL_DEBUG=INFO` 로그 앞부분 | `Using network Libfabric`, `provider is efa`, `found 8 nics` | `Using network Socket` = TCP로 떨어짐 |
| ③ 성능 | 큰 메시지(수백 MiB~GiB) 줄의 `busbw` | 기준값의 90% 이상 | `--cpus-per-task`, 노드 배치, 문제 노드 찾기 |
| ④ 기록 | 측정값과 환경(드라이버·NCCL·EFA 버전) | 기준선으로 저장 | 운영 중 비교 불가 |

튜토리얼의 참고값(p6-b200 2노드, 16 GiB): 호스트 all-reduce algbw 374 GB/s · busbw 702 GB/s, all-to-all algbw 95 GB/s, `fi_pingpong` 64B 10.85 µs. 노드당 EFA 약 400 GB/s의 94%입니다.

<!-- lab: paid tier=gpu -->
```bash
# 튜토리얼의 호스트 2노드 측정 명령 (p5·p6 노드에서, 참고용)
TESTDIR=/usr/local/cuda-13.2/efa/test-cuda-13.2
LIBS=/usr/local/cuda-13.2/lib:/usr/local/cuda-13.2/lib64:/opt/amazon/efa/lib:/opt/amazon/ofi-nccl/lib:/opt/amazon/openmpi/lib
srun -N2 --ntasks-per-node=8 --cpus-per-task=24 --gres=gpu:8 --mpi=pmix \
  --export=ALL,LD_LIBRARY_PATH=$LIBS,NCCL_DEBUG=INFO \
  $TESTDIR/all_reduce_perf -b 8 -e 16G -f 2 -g 1 -c 1 -n 50
```

`-b 8 -e 16G -f 2`는 8바이트부터 16 GiB까지 2배씩, `-g 1`은 rank당 GPU 1장, `-c 1`은 정확성 검사, `-n 50`은 크기당 50회입니다.

## 5. LAB — ring all-reduce와 straggler (로컬 Docker, $0)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　메시지 크기와 장치 수 → 정확성 검사와 실효 대역폭

1. **Skydive에 요청** “이 실습에서 ‘메시지 크기와 장치 수’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 계산 가능한 값부터 손으로 구하세요. 실제 장비가 필요한 측정은 환경과 비용을 확인하고 추정값과 따로 기록하세요. 첫 실습은 ‘5-2. rank 수를 바꿔 측정’입니다.
3. **결과 확인** 커널 제한과 전송 지연 모사 중 실행된 방식을 확인한 뒤, 정확도와 큰 메시지의 busbw를 비교하세요. Skydive에 “내 결과와 아래 재검증 기록을 비교하고, 차이가 있으면 처음 달라진 단계에서 멈춰 줘.”라고 요청하세요.

**마무리 질문** rank 8개 all-reduce에서 algbw가 100 GB/s면 busbw는 얼마인가요?

실행기 계획 · 출력 대조 2 / 실행 후 직접 확인 1 / 기본 제외 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[01 강의](01-slurm.md)의 클러스터를 씁니다. 꺼져 있으면 `docker compose up -d`로 켭니다.

### 5-1. 코드 읽기

[ring_allreduce.py](../labs/slurm/jobs/ring_allreduce.py)에서 세 함수를 봅니다.

| 함수 | 하는 일 |
| --- | --- |
| `rendezvous` | rank 0이 MASTER_ADDR:PORT에서 모두의 주소를 모아 돌려줌 |
| `exchange` | 오른쪽으로 보내면서 왼쪽에서 받기. 둘 다 먼저 보내기만 하면 소켓 버퍼가 차서 서로 기다리다 멈추기 때문에 보내기를 스레드로 분리 |
| `ring_allreduce` | reduce-scatter N−1단계 + all-gather N−1단계 |

### 5-2. rank 수를 바꿔 측정

01 강의의 3노드 클러스터를 씁니다. 저장소 루트에서 시작하며, 클러스터를 이미 지웠다면 `docker compose up`이 다시 띄웁니다(떠 있으면 그대로 둠).

```bash
source ai-mlops/distributed-training/labs/env.sh
cd ai-mlops/distributed-training/labs/slurm
docker compose up -d --build
for i in $(seq 60); do docker compose exec -T node1 sinfo -h -t idle -o %D 2>/dev/null | grep -qx 3 && break; sleep 2; done
n1 <<'SH'
srun -N2 --ntasks-per-node=1 bash -c 'MASTER_ADDR=node1 MASTER_PORT=29511 python3 ring_allreduce.py --sizes 64K,4M,16M'
srun -N3 --ntasks-per-node=2 bash -c 'MASTER_ADDR=node1 MASTER_PORT=29512 python3 ring_allreduce.py --sizes 64K,4M,16M'
SH
```

예상 출력:

<!-- lab: expect -->
```text
world=2 ring: r0@172.19.0.2 -> r1@172.19.0.3 -> r0
   size(B)   time(ms)  algbw(MB/s)  busbw(MB/s)  check
     65536       5.50         11.9         11.9     OK
   4194304      33.53        125.1        125.1     OK
  16777216     121.02        138.6        138.6     OK
world=6 ring: r0@172.19.0.2 -> r1@172.19.0.2 -> r2@172.19.0.3 -> r3@172.19.0.3 -> r4@172.19.0.4 -> r5@172.19.0.4 -> r0
   size(B)   time(ms)  algbw(MB/s)  busbw(MB/s)  check
     65536       3.87         16.9         28.2     OK
   4194304     142.78         29.4         49.0     OK
  16777216     493.28         34.0         56.7     OK
```

읽는 법:

- rank 2개에서는 보정 계수가 2×1/2=1이라 algbw와 busbw가 같습니다. 6개에서는 2×5/6=1.67배입니다.
- ring 순서를 보면 같은 노드의 rank가 이웃(r0→r1)입니다. NCCL도 노드 안 연결을 먼저 묶도록 ring을 만듭니다.
- 이 LAB의 병목은 네트워크가 아니라 **파이썬의 덧셈 루프**입니다. 그래서 MB/s 단위입니다. NCCL은 GPU 커널이 더하고 NVLink·EFA로 보내서 GB/s 단위가 나옵니다. 숫자보다 "보정식과 경향"을 보는 LAB입니다.

<a id="lab-recheck"></a>

### 5-3. 느린 노드 하나 만들기

> **재검증 통과 · 2026-12-27**　Slurm의 node3에 커널 TBF를 적용한 결과 세 크기 모두 `OK`, 16 MiB의 busbw는 6.1 MB/s였습니다. 별도 WSL 로컬 3프로세스 실험에서 rank 2의 전송 지연을 모사하자 같은 크기의 busbw가 99.5에서 6.0 MB/s로 줄었습니다. [Ubuntu 실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043659479/job/160918039447)

```bash
(
  set -e
  slow=()
  if docker compose exec -T node3 tc qdisc add dev eth0 root tbf rate 50mbit burst 32kbit latency 400ms; then
    trap 'docker compose exec -T node3 tc qdisc del dev eth0 root' EXIT
    echo "node3 커널 TBF 사용"
  else
    echo "TBF 설치 실패. rank 2 전송 지연 모사 사용"
    slow=(--slow-rank 2 --mbps 50)
  fi
  n1 srun -N3 --ntasks-per-node=1 env MASTER_ADDR=node1 MASTER_PORT=29531 \
    python3 ring_allreduce.py --sizes 64K,4M,16M --iters 2 "${slow[@]}"
)
```

예상 출력:

<!-- lab: expect -->
```text
world=3 ring: r0@172.19.0.2 -> r1@172.19.0.3 -> r2@172.19.0.4 -> r0
   size(B)   time(ms)  algbw(MB/s)  busbw(MB/s)  check
     65536      16.43          4.0          5.3     OK
   4194304     953.58          4.4          5.9     OK
  16777216    3827.56          4.4          5.8     OK
```

위 표는 node3에 커널 TBF로 50 Mbit/s를 적용한 예입니다. **전체 busbw가 약 6 MB/s로 떨어집니다.** WSL 등에서 TBF를 만들 수 없으면 rank 2가 조각을 보내기 전에 `조각 바이트 × 8 / 50,000,000`초를 기다립니다. 이 경우 계산과 실제 전송 시간도 더해지므로 커널 제한과 수치가 다릅니다. 첫 줄에서 방식을 확인하고, 세 크기가 전부 `OK`인지와 큰 메시지의 대역폭을 5-2와 비교합니다. ring은 가장 느린 링크 속도로 돈다는 뜻입니다. 튜토리얼의 판정 지침 "노드를 늘렸을 때 값이 크게 떨어지면 노드를 절반씩 나눠 다시 측정해 문제 노드를 좁힌다"가 이 때문입니다.

### 5-4. (선택, 유료) GPU에서 nccl-tests

실제 NCCL을 보고 싶다면 GPU 4장이 있는 단일 노드 하나면 충분합니다. 노드 안 PCIe 경로만 보지만 ①~③ 읽는 순서를 연습할 수 있습니다.

| 인스턴스 | GPU | us-east-2 시간당 | 비고 |
| --- | --- | --- | --- |
| g4dn.12xlarge | T4 16GB × 4 | $3.91 | PCIe, 가장 저렴한 4-GPU |
| g6e.12xlarge | L40S 48GB × 4 | $10.49 | 03 강의와 같은 노드 |

Deep Learning Base OSS Nvidia Driver GPU AMI(Ubuntu 24.04)로 띄우면 nccl-tests가 들어 있습니다. 경로는 AMI 버전마다 다르니 먼저 찾습니다.

<!-- lab: paid tier=gpu -->
```bash
# GPU 인스턴스 안에서
ls -d /usr/local/cuda-*/efa/test-cuda-*/ 2>/dev/null
TESTDIR=$(ls -d /usr/local/cuda-*/efa/test-cuda-*/ | tail -1)
nvidia-smi topo -m                                   # GPU 사이가 PIX/PHB/SYS 인지 (NV# 가 없으면 NVLink 없음)
/opt/amazon/openmpi/bin/mpirun -n 4 --bind-to none \
  -x LD_LIBRARY_PATH=/usr/local/cuda/lib64:/opt/amazon/efa/lib:/opt/amazon/ofi-nccl/lib:$LD_LIBRARY_PATH \
  -x NCCL_DEBUG=INFO \
  ${TESTDIR}all_reduce_perf -b 8 -e 1G -f 2 -g 1 -c 1 -n 20 2>&1 | tee nccl-allreduce.log
grep -E "Out of bounds|Avg bus bandwidth" nccl-allreduce.log
grep -E "via (P2P|SHM)" nccl-allreduce.log | head -4
```

끝나면 인스턴스를 종료하고 `gpu_left`([aws-lab.sh](../labs/aws-lab.sh))로 확인합니다.

### 5-5. 정리

로컬 클러스터를 지웁니다(`labs/slurm` 폴더에서).

```bash
docker compose down -v
```

## 6. 제약사항

| 제약 | 영향 | 대응 |
| --- | --- | --- |
| LAB 구현은 ring만, 파이썬 연산 | 절대 속도는 NCCL과 비교 불가 | 보정식·straggler 경향만 학습 |
| `tc`는 privileged 컨테이너와 sch_tbf 커널 모듈 필요 | WSL2 커널에 따라 `tc`가 실패할 수 있음 | 실패하면 5-3은 읽기만 |
| 컨테이너 안에서 nccl-tests를 MPI로 돌리면 이미지의 Open MPI와 충돌 | 실행 실패·잘못된 결과 | 튜토리얼처럼 컨테이너 안은 PyTorch 측정 스크립트 사용 |
| 단일 노드 측정은 네트워크(EFA)를 안 탐 | 노드 간 문제는 못 찾음 | 2노드 측정은 04 강의 범위 (p5급, 실습 비권장) |

## 7. 문제 해결

| 증상 | 원인 | 확인·조치 |
| --- | --- | --- |
| LAB이 `cannot reach MASTER_ADDR`로 끝남 | 이전 실행이 포트를 잡고 있음 | `MASTER_PORT`를 바꾸거나 `scancel -u root` |
| LAB이 큰 크기에서 멈춤 | 송수신을 동시에 안 하면 교착 | `exchange` 함수가 스레드를 쓰는지 확인 |
| nccl-tests `#wrong`이 0이 아님 | GPU·메모리 오류 | 그 노드를 빼고 DCGM 진단 (GPU 관측 코스) |
| `Using network Socket` | EFA 플러그인 미로드, IB용 `NCCL_*` 잔존 | `NCCL_NET_PLUGIN`(ofi) 유지, `NCCL_IB_*` 제거 |
| busbw가 기준의 1/4~1/10 | rank당 CPU 1개 | `--cpus-per-task` |

## 8. 확인 문제

1. rank 8개 all-reduce에서 algbw가 100 GB/s면 busbw는 얼마인가요?
2. ring all-reduce에서 rank 하나가 보내는 양이 N이 커져도 메시지 크기의 2배를 넘지 않는 이유는?
3. 5-3에서 node3 대신 node1(MASTER_ADDR)을 느리게 하면 결과가 달라질까요? 직접 해 보고 설명하세요.
4. nccl-tests에서 작은 메시지(8B~64KB)의 busbw가 낮은 것은 문제인가요?
