# 환경 준비

[코스 홈](README.md) · [다음: 00 개요 →](lessons/00-overview.md)

| 강의 | 필요한 것 | 비용 |
| --- | --- | --- |
| 02 로컬 경로 | Docker, kind, kubectl, Helm, Python 3 | $0 |
| 01, 02 EKS 경로, 03 | AWS 계정, AWS CLI v2, kubectl 1.30+, eksctl 0.200+ (Auto Mode), Helm 3, jq | 강의별 표 참고 |

## 1. 로컬 도구 (Windows는 WSL2 Ubuntu 24.04 안에서)

```bash
docker version --format '{{.Server.Version}}'
kind version          # 없으면 https://kind.sigs.k8s.io/docs/user/quick-start/#installation
kubectl version --client
helm version
python3 --version
```

k6는 설치하지 않아도 됩니다. LAB은 `grafana/k6` 컨테이너 이미지로 실행합니다.

## 2. AWS

```bash
aws sts get-caller-identity
eksctl version        # 0.200.0 이상
source ai-inference/cloud-gpu-serving/labs/aws-lab.sh
quota_check           # Running On-Demand G and VT instances: 01·02는 4(g6.xlarge 1대)~8, 03은 8 이상
tut_get               # 03 강의용 튜토리얼 원본 (고정 커밋)
```

G·VT 한도가 0이면 Service Quotas 콘솔에서 증설을 먼저 요청합니다. 신규 계정은 승인에 하루 이상 걸릴 수 있습니다.

## 3. 비용 사고를 막는 습관

| 습관 | 명령 |
| --- | --- |
| LAB 시작 때 요금 미터 켜기 | `lab_start <이름> <시간당USD>` |
| 중간 확인 | `lab_cost <이름>` |
| 끝나면 남은 GPU·클러스터 확인 | `gpu_left`, `cluster_left` |
| 계정에 월 예산 알림 | AWS Budgets (예: $50) |

| 남기기 쉬운 자원 | 시간당 | 지우는 곳 |
| --- | --- | --- |
| EKS 클러스터 | $0.10 | 각 LAB의 `down`/`cleanup` |
| GPU 노드 | $0.805(g6.xlarge)~$1.861(g6e.xlarge) | NodePool 삭제 또는 Pod 삭제 후 5분 |
| EFS (03) | GB당 월 약 $0.30 + 읽기·쓰기 | 03 `cleanup` (클러스터보다 먼저) |
| NAT 게이트웨이 (eksctl 기본 VPC) | 약 $0.045 + 데이터 | 클러스터 삭제 시 함께 |
