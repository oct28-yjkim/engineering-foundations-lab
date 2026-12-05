# Vagrant, WSL2, minikube 중 무엇을 선택하나?

**이 코스의 목적이 Kubeflow 기능과 GPT-2 학습이라면 WSL2 + Docker + kind를 권장합니다.** Vagrant + VirtualBox는 Linux VM·디스크·네트워크까지 함께 공부할 때 선택합니다. 처음 요청에 맞춰 만든 Vagrant 경로도 유지합니다.

Vagrant/WSL2는 Linux 실행 환경이고, minikube/kind는 로컬 Kubernetes 구성 도구입니다. 같은 계층의 대안이 아니므로 `Vagrant + kind`, `WSL2 + kind`, `WSL2 + minikube` 조합이 모두 가능합니다.

| 구성 | 장점 | 이 코스에서 고려할 점 | 제공 범위 |
| --- | --- | --- | --- |
| **WSL2 + Docker + kind** | Windows 개발 도구와 연결, 별도 VirtualBox VM·SSH tunnel 단계 감소 | Docker engine 자원·WSL 저장 위치 확인; kind GPU 자동 지원은 아님 | **권장 경로**, 준비/설치 스크립트·[실행 안내](wsl2.md) |
| WSL2 + minikube | 로컬 cluster 명령·애드온·서비스 노출 실습에 편리 | KCD 인증 overlay·issuer·storage와 설치 버전 조합을 다시 검증해야 함 | 선택지 비교; 전용 자동 설치 프로필은 제공하지 않음 |
| Vagrant + VirtualBox + kind | 전용 Ubuntu VM·디스크·OS 상태를 명시적으로 관리 | 별도 VM 자원·공유폴더·SSH 터널 필요, Windows VirtualBox GPU 경로는 본편에서 다루지 않음 | [Vagrantfile과 환경 안내](environment.md) |

판단 근거는 [KCD 26.10.0의 kind 기본 설치·CI 조합](https://github.com/kubeflow/community-distribution/blob/26.10.0/tests/install_KinD_create_KinD_cluster_install_kustomize.sh)입니다. 이는 **WSL2 위의 이 코스 전체 구성을 upstream이 인증했다는 뜻은 아닙니다**. 공식 manifest 경로와 버전을 맞춰 차이를 줄이는 설계 선택입니다.

minikube도 [Docker driver의 WSL 경로](https://minikube.sigs.k8s.io/docs/drivers/docker/)를 제공합니다. Windows에서 node IP에 곧바로 접근되지 않을 수 있어 service/tunnel 또는 명시적인 port-forward를 사용합니다. 이 코스 스크립트는 context `kind-kubeflow`와 kind용 인증 overlay를 고정하므로 `minikube start`만 실행하고 그대로 이어 붙이지 않습니다.

## LLM 학습은 두 단계로

1. **모델 correctness:** WSL2의 Python/PyTorch에서 tiny GPT의 attention·loss·checkpoint·resume를 먼저 검증합니다. 처음부터 Kubernetes까지 동시에 디버깅할 필요는 없습니다.
2. **실행 관리:** 동일 코드를 image로 만들고 Kubeflow Job/Pipeline/Trainer로 옮겨 artifact·실험·자원·복구를 배웁니다.

[Docker Desktop의 NVIDIA GPU-PV 지원](https://docs.docker.com/desktop/features/gpu/)은 Windows의 WSL2 backend를 사용합니다. 그러나 **WSL에서 CUDA가 된다는 것, Docker container에 GPU가 보인다는 것, Kubernetes Pod에 GPU가 할당된다는 것은 각각 확인해야 합니다.** [minikube NVIDIA 안내](https://minikube.sigs.k8s.io/docs/tutorials/nvidia/)는 Linux·driver/runtime 조건을 요구하며 Windows/WSL 조합의 자동 성공을 약속하는 근거가 아닙니다.

따라서 CPU Kubeflow 기능 실습은 WSL2 + kind, 로컬 단일 GPU 모델 개발은 WSL2 PyTorch/지원 컨테이너, 본격 GPU/DDP orchestration은 검증된 별도 GPU Kubernetes를 권장합니다. GPU가 없는 PC도 tiny CPU 코스는 수행할 수 있지만 긴 124M 사전학습의 실용성은 별개입니다.

WSL2로 바꿔도 Kubeflow 전체 스택의 메모리 요구량은 없어지지 않습니다. 이 코스의 Docker engine 예산은 8 CPU·24GiB, 호스트는 32GB 이상이며 다른 앱과 동시에 사용할 때는 추가 여유가 필요합니다.
