# 01. Slurm — GPU 노드를 잡에 나눠 주는 스케줄러

[← 00 개요](00-overview.md) · [코스 홈](../README.md) · [다음: 02 집합 통신 →](02-collectives.md)

[용어 사전](../glossary.md) · [튜토리얼: Slurm + Pyxis + Enroot](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/environment/slurm-pyxis-enroot/) · [Slurm Quick Start](https://slurm.schedmd.com/quickstart.html)

여러 서버에 학습 프로그램을 띄울 때마다 하나씩 접속할 필요는 없습니다. Slurm에 필요한 CPU와 GPU 수를 알려 주면 사용할 서버를 배정합니다. `srun`으로 배정받은 서버에서 프로그램을 한꺼번에 실행합니다.

이 강의를 마치면:

- slurmctld·slurmd·munge가 각각 어떤 일을 하는지, 잡 하나가 어떤 순서로 실행되는지 설명합니다.
- 내 PC Docker에 3노드 Slurm 클러스터를 띄우고 `sinfo`·`srun`·`sbatch`·`scontrol`을 씁니다.
- 튜토리얼이 경고하는 함정(`--export`에 ALL 누락, `--cpus-per-task` 누락, 노드 이름 해석)을 직접 재현합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| slurmctld | 본부 | 자원 상태를 알고 잡을 배정하는 컨트롤러. 클러스터에 1개 (예비 1개 가능) |
| slurmd | 지점 | 각 노드에서 잡 프로세스를 실행하고 상태를 보고하는 데몬 |
| munge | 공용 도장 | 모든 노드가 같은 `/etc/munge/munge.key`를 가져야 서로의 요청을 믿음 |
| 파티션 | 회의실 그룹 | 노드 묶음. 잡은 파티션을 골라 제출 |
| 잡 / 스텝 | 예약 / 예약 안의 회의 | `sbatch`·`salloc`이 자원을 잡고, 그 안에서 `srun`이 스텝을 실행 |
| task (rank) | 참가자 | srun이 띄우는 프로세스 하나. `SLURM_PROCID`가 번호 |
| GRES | 특수 장비 | GPU 같은 추가 자원. `--gres=gpu:8` |

## 2. 구조

**그림 1-1. 물리 구조: LAB의 Docker Slurm 3노드**

```mermaid
flowchart LR
    U["사용자<br/>sbatch / srun"] --> CTL
    subgraph N1["node1 (컨트롤러 겸임)"]
        CTL["slurmctld<br/>자원 배정"]
        D1["slurmd"]
        M1["munged"]
    end
    subgraph N2["node2"]
        D2["slurmd"]
        M2["munged"]
    end
    subgraph N3["node3"]
        D3["slurmd"]
        M3["munged"]
    end
    CTL -- "잡 실행 지시" --> D1
    CTL --> D2
    CTL --> D3
    K[("공유 스토리지<br/>munge.key · 잡 스크립트")] -.-> M1
    K -.-> M2
    K -.-> M3
```

**그림 1-2. 논리 구조: 잡·파티션·job step·task의 관계**

```mermaid
flowchart LR
    SB["sbatch 스크립트<br/>#SBATCH --nodes=3"] --> JOB["잡 (job id)"]
    JOB --> PART["파티션"]
    PART --> ALLOC["노드 할당<br/>node1~node3"]
    ALLOC --> STEP["job step<br/>srun 한 번"]
    STEP --> T0["task 0 = rank 0"]
    STEP --> T1["task 1 = rank 1"]
    STEP --> T2["task 2 = rank 2"]
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class SB ext
    class JOB,PART,ALLOC ctrl
    class STEP,T0,T1,T2 proc
```

튜토리얼은 GPU 노드 1대가 slurmctld를 겸임하는 구성을 권합니다. 별도 관리 노드가 필요 없고, Slurm·Pyxis·Enroot를 설치한 상태를 AMI로 구워 두면 장애 노드를 같은 템플릿으로 교체할 수 있습니다. 이 LAB의 Docker 클러스터도 같은 모양입니다.

| 구성 요소 | 설정 파일 | LAB에서 위치 |
| --- | --- | --- |
| 노드·파티션 정의 | `/etc/slurm/slurm.conf` | [labs/slurm/slurm.conf](../labs/slurm/slurm.conf) |
| cgroup 동작 | `/etc/slurm/cgroup.conf` | [labs/slurm/cgroup.conf](../labs/slurm/cgroup.conf) |
| GPU 장치 등록 | `/etc/slurm/gres.conf` | GPU가 없어 생략 (아래 4절) |
| 인증 키 | `/etc/munge/munge.key` (munge:munge, 400) | node1이 만들어 공유 볼륨으로 배포 |

## 3. 동작 흐름 — `sbatch`부터 결과 파일까지

**그림 1-3. 동작 흐름: `sbatch`부터 결과 파일까지**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant C as slurmctld (node1)
    participant D as slurmd (node1~3)
    participant P as 잡 프로세스 (rank 0~2)
    U->>C: sbatch allreduce.sbatch (munge로 서명)
    C->>C: 자원 검사 → node[1-3] 배정, 잡 ID 발급
    C->>D: 배치 스크립트를 첫 노드(node1)에서 실행
    D->>D: 스크립트 안의 srun → slurmctld에 스텝 요청
    C->>D: 각 노드에 task 1개씩
    D->>P: SLURM_PROCID, SLURM_NTASKS, SLURM_JOB_NODELIST 설정 후 실행
    P->>P: MASTER_ADDR(첫 노드)로 서로 찾기 → 통신
    P-->>U: 결과는 --output 파일에
```

핵심은 마지막 두 줄입니다. Slurm은 각 프로세스에 **번호(`SLURM_PROCID`)와 전체 수(`SLURM_NTASKS`)와 노드 목록**만 줍니다. 대표 주소(`MASTER_ADDR`)는 잡 스크립트가 노드 목록에서 직접 고릅니다.

## 4. 기능

| 기능 | 명령 | 언제 쓰나 |
| --- | --- | --- |
| 노드 상태 | `sinfo`, `sinfo -N -o "%N %T %c %m"` | 노드가 idle·alloc·down인지 |
| 바로 실행 | `srun -N2 --ntasks-per-node=1 hostname` | 짧은 확인, 대화형 |
| 자원만 잡기 | `salloc -N2` → 안에서 `srun` 여러 번 | 디버깅 중 같은 노드 재사용 |
| 배치 제출 | `sbatch job.sbatch` | 실제 학습 잡 |
| 대기열 | `squeue`, `scancel <잡ID>` | 내 잡이 왜 PD(대기)인지 |
| 노드 상세 | `scontrol show node node2` | CPU·메모리 선언값, down 이유 |
| 노드 목록 풀기 | `scontrol show hostnames "$SLURM_JOB_NODELIST"` | `node[1-3]` → 한 줄에 하나 |
| 하드웨어 자동 감지 | `slurmd -C` | slurm.conf에 적을 CPU·메모리 값 |
| MPI 연결 방식 | `srun --mpi=list`, `srun --mpi=pmix` | SSH 없이 MPI 프로그램 실행 |

GPU 노드라면 `slurm.conf`에 `GresTypes=gpu`와 노드별 `Gres=gpu:8`을, `gres.conf`에 `Name=gpu File=/dev/nvidia[0-7]`을 적습니다. 잡은 `--gres=gpu:8`로 요청합니다.

## 5. LAB — 3노드 Slurm 클러스터 (로컬 Docker, $0)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　작업 요청 자원과 큐 → 대기 이유와 실행 노드

1. **Skydive에 요청** “이 실습에서 ‘작업 요청 자원과 큐’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 계산 가능한 값부터 손으로 구하세요. 실제 장비가 필요한 측정은 환경과 비용을 확인하고 추정값과 따로 기록하세요. 첫 실습은 ‘5-1. 띄우기’입니다.
3. **결과 확인** **대기 이유와 실행 노드**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** srun -N2 --ntasks-per-node=8 잡에서 SLURM&#95;PROCID와 SLURM&#95;LOCALID의 범위는 각각 얼마인가요?

실행기 계획 · 출력 대조 4 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 5-1. 띄우기

저장소 루트에서 시작합니다. `env.sh`는 node1 안에서 명령을 실행하는 `n1` 함수를 줍니다(5-2부터 사용).

```bash
source ai-mlops/distributed-training/labs/env.sh
cd ai-mlops/distributed-training/labs/slurm
docker compose up -d --build
# slurmctld가 노드 3개를 idle로 볼 때까지 최대 2분 대기(보통 10초 안팎)
for i in $(seq 60); do docker compose exec -T node1 sinfo -h -t idle -o %D 2>/dev/null | grep -qx 3 && break; sleep 2; done
docker compose exec node1 sinfo
docker compose exec node1 bash -c 'munge -n | unmunge | grep STATUS'
```

예상 출력:

<!-- lab: expect -->
```text
PARTITION AVAIL  TIMELIMIT  NODES  STATE NODELIST
train*       up    1:00:00      3   idle node[1-3]
STATUS:          Success (0)
```

### 5-2. 여러 노드에 동시에 실행

이제부터는 node1 컨테이너 안에서 실행할 명령입니다. `n1 <<'SH'` … `SH` 사이 줄이 node1의 `/shared/jobs`에서 실행됩니다. 컨테이너에 직접 들어가 보고 싶다면 `docker compose exec node1 bash`로 셸을 연 뒤 안쪽 줄만 붙여 넣어도 같습니다(나올 때는 `exit`).

```bash
n1 <<'SH'
srun -N3 --ntasks-per-node=1 hostname | sort
srun -N2 --ntasks-per-node=2 bash -c 'echo "$(hostname) rank=$SLURM_PROCID/$SLURM_NTASKS local=$SLURM_LOCALID"' | sort -k2
srun --mpi=list
srun --mpi=pmix -N2 --ntasks-per-node=1 bash -c 'echo "$(hostname) PMIX_RANK=$PMIX_RANK"' | sort
SH
```

예상 출력:

<!-- lab: expect -->
```text
node1
node2
node3
node1 rank=0/4 local=0
node1 rank=1/4 local=1
node2 rank=2/4 local=0
node2 rank=3/4 local=1
MPI plugin types are...
	none
	pmix
	cray_shasta
	pmi2
specific pmix plugin versions available: pmix_v5
node1 PMIX_RANK=0
node2 PMIX_RANK=1
```

`rank`는 전체 번호, `local`은 노드 안 번호입니다. GPU 학습에서는 `SLURM_LOCALID`로 `cuda:N`을 고릅니다. `--mpi=list`에 `pmix`가 있어야 nccl-tests 같은 MPI 프로그램을 SSH 없이 띄울 수 있습니다.

### 5-3. 배치 잡

```bash
n1 <<'SH'
cat allreduce.sbatch
jid=$(sbatch --parsable allreduce.sbatch); echo "잡 $jid"
squeue
while squeue -h -j "$jid" | grep -q .; do sleep 1; done   # 잡이 끝날 때까지 대기
cat ring-allreduce-$jid.out
SH
```

예상 출력:

<!-- lab: expect -->
```text
#!/bin/bash
#SBATCH --job-name=ring-allreduce
#SBATCH --nodes=3
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=2
#SBATCH --output=/shared/jobs/%x-%j.out
# 첫 노드를 rendezvous 주소로 씁니다. 노드 이름이 연속 번호라고 가정하지 않습니다.
export MASTER_ADDR=$(scontrol show hostnames "$SLURM_JOB_NODELIST" | head -1)
export MASTER_PORT=29500
echo "job $SLURM_JOB_ID nodes=$SLURM_JOB_NODELIST master=$MASTER_ADDR"
srun python3 /shared/jobs/ring_allreduce.py --sizes 8K,64K,512K,4M
잡 4
job 4 nodes=node[1-3] master=node1
world=3 ring: r0@172.19.0.4 -> r1@172.19.0.3 -> r2@172.19.0.2 -> r0
   size(B)   time(ms)  algbw(MB/s)  busbw(MB/s)  check
      8192       9.93          0.8          1.1     OK
     65536       1.75         37.4         49.8     OK
    524288      11.58         45.3         60.3     OK
   4194304      65.35         64.2         85.6     OK
```

잡 스크립트는 `MASTER_ADDR=$(scontrol show hostnames "$SLURM_JOB_NODELIST" | head -1)`로 첫 노드를 대표로 정합니다. 노드 이름이 연속 번호라고 가정하지 않습니다. 출력 표의 의미는 [02 강의](02-collectives.md)에서 다룹니다.

### 5-4. 함정 재현

<!-- lab: expect-fail -->
```bash
n1 <<'SH'
# 함정 1: --export에 ALL 없이 변수만 넘기면 PATH가 사라져 bash를 못 찾습니다
srun -N1 --export=FOO=1 bash -c 'echo $FOO'
srun -N1 --export=ALL,FOO=1 bash -c 'echo FOO=$FOO'

# 함정 2: --cpus-per-task를 안 주면 rank당 CPU 1개만 배정됩니다
srun -N1 -n1 bash -c 'echo 배정 CPU=$SLURM_CPUS_ON_NODE'
srun -N1 -n1 -c2 bash -c 'echo 배정 CPU=$SLURM_CPUS_ON_NODE'

# 함정 3: 없는 자원을 요청하면 영원히 대기합니다. --immediate로 바로 실패시키기
srun -N4 --immediate=3 hostname
SH
```

예상 출력:

<!-- lab: expect -->
```text
slurmstepd-node1: error: execve(): bash: No such file or directory
FOO=1
배정 CPU=1
배정 CPU=2
srun: error: Unable to allocate resources: Requested nodes are busy
```

첫 줄이 튜토리얼이 말하는 그 오류입니다. 튜토리얼 실측(p6-b200 2노드)에서 `--cpus-per-task`를 빠뜨리면 all-reduce 대역폭이 368 → 92 GB/s로 1/4이 됐습니다. NCCL의 프록시 스레드가 CPU 1개를 나눠 쓰기 때문입니다. GPU 노드에서는 `--cpus-per-task = vCPU ÷ GPU 수`(p5는 192÷8=24)로 줍니다.

### 5-5. 노드 하나 고장 내기

```bash
docker compose stop node3
for i in 1 2 3; do sleep 20; docker compose exec node1 sinfo -h -n node3 -o "%N %T"; done
docker compose start node3
sleep 15
docker compose exec node1 sinfo -N -o "%N %T"
```

20초 뒤 `idle*`(별표 = 응답 없음), 40초 뒤 `down*`으로 바뀝니다. LAB의 slurm.conf는 `SlurmdTimeout=30`으로 줄여 두었습니다(기본 300초). 다시 켜면 `ReturnToService=2` 설정 덕분에 `idle`로 돌아옵니다. 실서버에서는 `scontrol update nodename=node3 state=resume`으로 직접 복귀시키는 경우가 많습니다.

### 5-6. 정리

```bash
docker compose down -v
```

## 6. 제약사항

| 제약 | 영향 | 대응 |
| --- | --- | --- |
| LAB은 GPU·gres.conf·Pyxis가 없음 | GPU 배정(`--gres`)과 컨테이너 실행은 못 해 봄 | 04 강의에서 읽기, GPU 노드에서 확인 |
| LAB은 `ProctrackType=proctrack/linuxproc`, `TaskPlugin=task/none` | rank가 노드의 CPU를 전부 볼 수 있음 (`nproc`=전체) | 실서버는 `proctrack/cgroup`, `task/cgroup,task/affinity` |
| Ubuntu 24.04는 호스트 이름이 IPv6 링크 로컬(`fe80::`)로 풀릴 수 있음 | 노드가 down, 통신 오류 | slurm.conf에 `NodeAddr=<사설 IPv4>` 또는 `/etc/hosts` 고정 |
| `RealMemory`가 실제보다 크면 노드가 down | 노드가 잡을 안 받음 | `slurmd -C` 값보다 약간 작게 |
| apt의 Slurm은 23.11 (2026년 기준 최신은 더 높음) | 최신 기능 없음 | 운영은 직접 빌드 또는 AWS ParallelCluster·PCS |

## 7. 문제 해결

| 증상 | 원인 | 확인·조치 |
| --- | --- | --- |
| `sinfo`에 노드가 `down` | munge 키 불일치, 메모리 선언 초과, 이름 해석 | `scontrol show node <이름>`의 `Reason=`, `docker compose logs node2` |
| `srun`이 `queued and waiting for resources`에서 멈춤 | 요청 자원이 클러스터보다 큼 | `scontrol show job <ID>`의 `Reason`, `--immediate` |
| `execve(): bash: No such file or directory` | `--export`에 ALL 없음 | `--export=ALL,...` |
| 통신이 기준값의 1/4~1/10 | rank당 CPU 1개 | `--cpus-per-task` |
| 컨테이너 기동 직후 `slurmd: error: ... pmix` | PMIx 라이브러리 없음 | 이미지에 `libpmix2t64` 설치 (LAB Dockerfile에 포함) |

## 8. 확인 문제

1. munge 키를 노드마다 다르게 만들면 어떤 증상이 나오나요? LAB에서 node3의 키를 바꿔 확인해 보세요.
2. `srun -N2 --ntasks-per-node=8` 잡에서 `SLURM_PROCID`와 `SLURM_LOCALID`의 범위는 각각 얼마인가요?
3. 잡 스크립트에서 `MASTER_ADDR=node1`처럼 고정하면 어떤 문제가 생기나요?
4. p5.48xlarge(192 vCPU, GPU 8장)에서 `--cpus-per-task`를 얼마로 줘야 하나요?
