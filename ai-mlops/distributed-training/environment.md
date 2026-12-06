# 환경 준비

[코스 홈](README.md) · [다음: 00 개요 →](lessons/00-overview.md)

이 코스는 두 종류의 환경을 씁니다. 01·02 강의는 **내 PC의 Docker**에서 무료로, 03 강의는 **AWS 계정**에서 유료로 실습합니다. 04 강의는 읽기 전용입니다.

| 강의 | 필요한 것 | 비용 |
| --- | --- | --- |
| 01·02 | Docker Engine + Compose v2, 4 CPU·4GB 여유 메모리 | $0 |
| 02 선택 GPU 단계 | AWS 계정, g4dn.xlarge 2대 | 약 $1.05/h |
| 03 | AWS 계정, AWS CLI v2, kubectl 1.30+, eksctl 0.200+, Helm 3, Docker buildx, 빌드용 디스크 100GB | 약 $11.4/h |

## 1. 로컬 Docker (01·02 강의)

Windows라면 WSL2 Ubuntu 24.04 안에서 Docker Engine을 쓰거나 Docker Desktop의 WSL 통합을 켭니다. Ubuntu·Amazon Linux 2023에서는 그대로 실행합니다.

```bash
docker version --format '{{.Server.Version}}'
docker compose version
cd ai-mlops/distributed-training/labs/slurm
docker compose up -d --build        # 첫 빌드 2~3분
docker compose exec node1 sinfo     # node[1-3] idle 이 보이면 준비 완료
```

끝나면 `docker compose down -v`로 지웁니다.

## 2. AWS (03 강의, 02 선택 단계)

```bash
aws --version                    # aws-cli/2.x
aws sts get-caller-identity      # 계정 확인
kubectl version --client
eksctl version                   # 0.200.0 이상 (Auto Mode)
helm version
docker buildx version
```

저장소 루트에서 공용 도우미를 불러 튜토리얼 원본과 쿼터를 확인합니다.

```bash
source ai-mlops/distributed-training/labs/aws-lab.sh
tut_get           # lab-workspaces/aws-gpu/accelerated-compute-tutorials 에 고정 커밋으로 받기
quota_check       # G and VT 한도가 48 이상이어야 03 LAB 가능
offered g6e.12xlarge
```

한도가 부족하면 Service Quotas 콘솔에서 **Running On-Demand G and VT instances** 증설을 요청합니다. 승인에 하루 이상 걸릴 수 있으니 LAB 전에 먼저 해 둡니다.

## 3. 비용 사고를 막는 습관

1. LAB을 시작할 때 `lab_start <이름> <시간당USD>`로 미터를 켜고, 중간중간 `lab_cost <이름>`으로 확인합니다.
2. LAB이 끝나면 강의의 정리 단계를 끝까지 실행하고 `gpu_left`, `cluster_left`가 비었는지 확인합니다.
3. AWS Budgets에 월 예산 알림(예: $50)을 걸어 둡니다.

| 남기기 쉬운 자원 | 시간당 비용 | 확인 명령 |
| --- | --- | --- |
| EKS 클러스터 | $0.10 | `cluster_left` |
| GPU 노드 (Auto Mode가 안 지운 경우) | $0.53~10.49 | `gpu_left` |
| EBS 볼륨 (PVC) | GB당 월 약 $0.08 | `aws ec2 describe-volumes --filters Name=status,Values=available` |
| NAT 게이트웨이 (eksctl 기본 VPC) | 약 $0.045 + 데이터 | `aws ec2 describe-nat-gateways` |
