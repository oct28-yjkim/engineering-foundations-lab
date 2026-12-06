# 용어 사전

[코스 홈](README.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 데이터 병렬 | DP | 같은 모델을 여러 장에 복사 · GPU마다 모델 전체를 두고 데이터만 나눈 뒤 gradient를 all-reduce | [00](lessons/00-overview.md) |
| 텐서 병렬 | TP | 한 층을 쪼개 나눠 계산 · 행렬 곱을 GPU 여러 장에 나누고 층마다 activation을 all-reduce | [00](lessons/00-overview.md) |
| 파이프라인 병렬 | PP | 층을 구간별로 나눔 · 앞 층은 GPU0, 뒤 층은 GPU1처럼 나누고 activation을 다음 GPU로 전달 | [00](lessons/00-overview.md) |
| Expert 병렬 | EP | 전문가를 나눠 맡김 · MoE의 expert를 GPU마다 나누고 토큰을 all-to-all로 보냄 | [00](lessons/00-overview.md), [04](lessons/04-large-scale-stack.md) |
| rank | — | 참가자 번호 · 분산 잡의 프로세스 하나. 보통 GPU 1장당 rank 1개 | [01](lessons/01-slurm.md) |
| Slurm | — | 작업 배정 관리자 · 노드·CPU·GPU를 잡에 나눠 주는 HPC 스케줄러 | [01](lessons/01-slurm.md) |
| slurmctld / slurmd | — | 본부 / 지점 · 컨트롤러 데몬 / 각 노드에서 잡을 실행하는 데몬 | [01](lessons/01-slurm.md) |
| munge | — | 공용 도장 · 같은 키를 가진 노드끼리 요청을 인증하는 서비스 | [01](lessons/01-slurm.md) |
| GRES | Generic Resource Scheduling | 특수 자원 · GPU처럼 CPU·메모리 외에 잡에 배정하는 자원 | [01](lessons/01-slurm.md) |
| PMIx | — | 참가자 명부 · srun이 각 rank에 번호와 연락처를 알려 주는 표준 인터페이스. SSH 없이 MPI 실행 | [01](lessons/01-slurm.md) |
| 집합 통신 | collective | 단체 메시지 · 모든 rank가 함께 참여하는 통신. all-reduce, all-gather, all-to-all 등 | [02](lessons/02-collectives.md) |
| all-reduce | all-reduce | 모두 더해 모두에게 · 각 rank의 값을 합쳐 결과를 모든 rank가 갖게 함 | [02](lessons/02-collectives.md) |
| algbw / busbw | — | 겉보기 속도 / 보정 속도 · 데이터 크기÷시간 / 통신 패턴을 보정해 하드웨어 대역폭과 비교 가능한 값 | [02](lessons/02-collectives.md) |
| NCCL | NVIDIA Collective Communications Library | GPU용 단체 통신 도구 · NVIDIA의 집합 통신 라이브러리. NVLink·PCIe·네트워크 경로를 고름 | [02](lessons/02-collectives.md) |
| EFA | Elastic Fabric Adapter | AWS 고속 네트워크 카드 · OS를 거치지 않는 저지연 네트워크 장치. NCCL은 aws-ofi-nccl 플러그인으로 사용 | [04](lessons/04-large-scale-stack.md) |
| KubeRay | — | 쿠버네티스용 Ray 관리자 · RayCluster·RayJob CRD를 관리하는 operator | [03](lessons/03-kuberay-lora.md) |
| RayJob | — | 한 번 쓰고 버리는 Ray 클러스터 · 클러스터 생성 → 잡 실행 → 삭제를 한 리소스로 묶음 | [03](lessons/03-kuberay-lora.md) |
| NodePool (Auto Mode) | — | 노드 주문서 · 어떤 인스턴스를 몇 대까지 띄울지 정한 Karpenter 리소스 | [03](lessons/03-kuberay-lora.md) |
| Megatron Bridge | — | 미세 조정용 Megatron · Megatron Core 위에 HF 체크포인트 변환·레시피를 얹은 NVIDIA 학습 라이브러리 | [03](lessons/03-kuberay-lora.md) |
| LoRA | Low-Rank Adaptation | 작은 덧붙임 행렬 · 원래 가중치는 얼리고 저랭크 행렬만 학습하는 미세 조정 방법 | [03](lessons/03-kuberay-lora.md) |
| Pyxis / Enroot | — | srun용 컨테이너 · Enroot는 비특권 컨테이너 런타임, Pyxis는 srun에 `--container-image`를 붙이는 플러그인 | [04](lessons/04-large-scale-stack.md) |
| GDS | Graph Data Science | 디스크→GPU 직행 · GPUDirect Storage. 파일을 CPU 메모리를 거치지 않고 GPU 메모리로 읽음 | [04](lessons/04-large-scale-stack.md) |
| Capacity Block | — | GPU 호텔 예약 · 미래 날짜의 P 인스턴스를 1일 단위로 선불 예약 | [04](lessons/04-large-scale-stack.md) |
