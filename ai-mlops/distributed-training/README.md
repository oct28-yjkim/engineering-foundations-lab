# 분산 학습 인프라 — Slurm·집합 통신·KubeRay

<!-- reading:start -->

<a id="read"></a>

## 네 대가 같이 학습해도 왜 네 배 빨라지지 않을까?

**Why do four workers deliver less than a fourfold speedup?**

**해설 / Reading**　기초 / Basic

혼자 100초 걸리는 계산을 네 대가 정확히 나눴습니다. 매번 통신에 15초를 더 쓰고 계산과 겹치지 않으면 40초가 걸립니다.

Divide 100 seconds of work equally across four workers. Add 15 seconds of communication with no overlap and the run takes 40 seconds.

속도 향상은 2.5배입니다. 장치를 늘릴 때는 한 단계의 가장 느린 작업자와 통신 대기 시간도 확인하세요.

That is a 2.5× speedup. Inspect the slowest worker and time spent waiting for collectives.

<a id="practice"></a>

**선택 과제 / Optional exercise**　심화 / Advanced

워커 수를 바꿨을 때 통신이 차지하는 비율을 비교하고 증설 조건을 고른다.

Change the worker count and decide when communication limits scaling.

[과제 자료 / Exercise material](lessons/02-collectives.md) · [원리 더 읽기 / Further reading](lessons/00-overview.md)

<!-- reading:end -->

---

[전체 지도](../../STUDY_GUIDE.md) › [MLOps](../README.md) › 분산 학습 인프라

> **처음이라면 [환경 준비](environment.md) → [00 개요](lessons/00-overview.md) 순서로 시작하세요.**

GPU 여러 장으로 모델을 학습할 때 필요한 **스케줄러, 노드 간 통신, 쿠버네티스 위 학습 잡**을 다룹니다. 모델 수식은 [AI 모델 원리](../../ai-models/README.md)에서, 파이프라인·실험 관리는 [Kubeflow](../kubeflow/README.md)에서 배우고, 이 코스는 그 사이의 "GPU 묶음을 어떻게 굴리나"를 맡습니다. 각 강의는 "쉬운 용어 → 구조 → 동작 흐름 → 기능 → 복사해서 실행하는 LAB → 제약사항 → 문제 해결 → 확인 문제" 순서입니다.

출발점은 AWS [accelerated-compute-tutorials의 AI Infra 섹션](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/)입니다. 튜토리얼의 명령을 그대로 옮기지 않고, 구성 요소와 흐름을 먼저 설명한 뒤 LAB에서 튜토리얼 원본 파일(고정 커밋)을 실행합니다.

## 강의

| 강의 | 주제 | 한 줄 설명 | 환경 | 실습비 |
| --- | --- | --- | --- | --- |
| [00](lessons/00-overview.md) | 개요 | 데이터·텐서·파이프라인·전문가 병렬화와 각 방식이 만드는 통신 | 없음 | $0 |
| [01](lessons/01-slurm.md) | Slurm 스케줄러 | munge 인증, slurm.conf, sinfo·srun·sbatch, 자주 터지는 함정 3가지 | 로컬 Docker 3노드 | $0 |
| [02](lessons/02-collectives.md) | 집합 통신과 nccl-tests | ring all-reduce를 직접 구현해 algbw·busbw를 재고, nccl-tests 결과 읽기 | 로컬 Docker + (선택) GPU | $0 / 선택 시 약 $1.05/h |
| [03](lessons/03-kuberay-lora.md) | KubeRay 위 LoRA 미세 조정 | RayJob이 GPU 노드를 띄우고 Megatron Bridge로 Qwen3-8B LoRA를 학습한 뒤 사라지는 과정 | EKS Auto Mode, g6e.12xlarge | 약 $11.4/h, 1회 $15~25 |
| [04](lessons/04-large-scale-stack.md) | 대규모 학습 스택 (읽기 전용) | EFA, GPUDirect Storage, Pyxis·Enroot, MoE Expert Parallel, p5 Capacity Block | p5.48xlarge | 실습 비권장 (24시간 약 $1,993) |

용어는 [용어 사전](glossary.md)에 모았습니다.

## 실습비 요약

| LAB | 인스턴스 | us-east-2 시간당 | 예상 1회 비용 |
| --- | --- | --- | --- |
| 01·02 로컬 Slurm | 내 PC Docker | $0 | $0 |
| 02 선택: GPU 2노드 nccl-tests (TCP) | g4dn.xlarge × 2 | $1.05 | 1시간 약 $1 |
| 03 KubeRay LoRA | g6e.12xlarge + EKS Auto Mode 관리비 + EKS $0.10 | $11.41 | 1~2시간 약 $15~25 (학습 시간은 튜토리얼에 없음, 추정) |
| 04 Ray + EFA (참고만) | p5.48xlarge × 2 Capacity Block 24시간 | - | 튜토리얼 기준 약 $1,993, 선불·환불 불가 |

요금 근거는 [GPU 용량 계획 코스의 요금표](../gpu-capacity-planning/lessons/03-purchase-options.md#요금표)에 있습니다.

## LAB 자료

| 파일 | 역할 |
| --- | --- |
| [labs/env.sh](labs/env.sh) | node1 안에서 실행하는 `n1`, `lab_up`·`lab_check`·`lab_down`(로컬 Slurm) |
| [labs/lab.yaml](labs/lab.yaml) | LAB 메타데이터(비용·검증 상태·CI) |
| [labs/slurm/](labs/slurm/compose.yaml) | Ubuntu 24.04 + Slurm 23.11.4 + munge 3노드 클러스터 (Dockerfile, slurm.conf, entrypoint) |
| [labs/slurm/jobs/ring_allreduce.py](labs/slurm/jobs/ring_allreduce.py) | 표준 라이브러리만 쓰는 ring all-reduce와 algbw·busbw 측정 |
| [labs/slurm/jobs/allreduce.sbatch](labs/slurm/jobs/allreduce.sbatch) | 3노드 배치 잡 예시 |
| [labs/aws-lab.sh](labs/aws-lab.sh) | 튜토리얼 원본 받기, 쿼터 확인, 요금 미터, 남은 GPU 인스턴스 확인 |
| [labs/kuberay/run.sh](labs/kuberay/run.sh) | 03 강의 LAB을 단계별 함수로 묶은 스크립트 |
| [labs/validation.md](labs/validation.md) | 실제로 실행해 본 범위와 못 해 본 범위 |

강의의 로컬 LAB(00·01·02·04)은 저장소 루트에서 공통 러너로 한 번에 실행하고 예상 출력과 비교합니다([LAB 표준](../../foundations/lab-standard.md)). GPU·AWS 블록(`paid` 마커)은 `--include-paid`를 줄 때만 실행합니다.

```bash
python3 scripts/lab_run.py ai-mlops/distributed-training            # 약 4분(첫 이미지 빌드 제외)
python3 scripts/lab_run.py ai-mlops/distributed-training --mode smoke   # lab_up → lab_check → lab_down
```

## 다른 코스와의 연결

- LoRA의 원리: [LLM 논문 실험](../../ai-models/llm-paper-lab/README.md)
- GPU 사용률·NCCL 타임라인 관측: [GPU 관측](../../ai-inference/gpu-observability/distributed.md)
- 학습할 GPU를 고르고 메모리를 계산하기: [GPU 용량 계획](../gpu-capacity-planning/README.md)
- 학습한 어댑터를 서빙하기: [클라우드 GPU 서빙](../../ai-inference/cloud-gpu-serving/README.md), [vLLM](../../ai-inference/vllm/README.md)

## 근거 자료

- [Slurm + Pyxis + Enroot](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/environment/slurm-pyxis-enroot/) · [Megatron Bridge on KubeRay](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/orchestration/megatron-kuberay/) · [EFA](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/efa-setup/) · [Ray + EFA](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/orchestration/ray-on-eks-efa/) (원본: [awslabs/accelerated-compute-tutorials](https://github.com/awslabs/accelerated-compute-tutorials), MIT-0)
- [Slurm 문서](https://slurm.schedmd.com/documentation.html) · [slurm.conf](https://slurm.schedmd.com/slurm.conf.html) · [srun](https://slurm.schedmd.com/srun.html)
- [NCCL 사용자 가이드](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/index.html) · [nccl-tests 성능 지표 설명](https://github.com/NVIDIA/nccl-tests/blob/master/doc/PERFORMANCE.md)
- [KubeRay RayJob](https://docs.ray.io/en/latest/cluster/kubernetes/getting-started/rayjob-quick-start.html) · [Megatron Bridge](https://docs.nvidia.com/nemo/megatron-bridge/latest/)
