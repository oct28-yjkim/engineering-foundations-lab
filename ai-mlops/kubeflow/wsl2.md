# 권장 환경 — Docker + kind (WSL2 또는 Linux 호스트)

[환경 비교](environment-choice.md) · [Vagrant 대안](environment.md) · [검증 범위](validation.md)

이 경로는 Windows x86_64, WSL2 Ubuntu 24.04, Docker Desktop의 WSL2 backend/Linux containers와 해당 Ubuntu integration을 전제로 합니다. **실제 WSL2 전체 설치는 아직 실행 검증하지 않았습니다.** Vagrant VM이나 VirtualBox, Vagrant 디스크 provision 스크립트를 사용하지 않습니다.

## 0. Linux 호스트(Ubuntu · Amazon Linux)라면

WSL2 없이 Linux PC나 클라우드 VM(x86_64, 8 vCPU·32GiB 이상 권장)에서 바로 진행할 수 있습니다. 1절은 건너뛰고 Docker Engine만 설치한 뒤 2절의 명령을 그대로 씁니다. 준비 스크립트는 WSL2와 Linux 호스트를 모두 받아들입니다.

```bash
# Ubuntu: Docker 공식 apt 저장소 대신 간단히 배포판 패키지 사용
sudo apt-get update && sudo apt-get install -y docker.io
# Amazon Linux 2023:
#   sudo dnf install -y docker git jq httpd-tools python3 && sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"   # 로그아웃 후 재로그인해야 sudo 없이 docker 사용
docker info --format 'OS={{.OSType}} CPUs={{.NCPU}} MemoryBytes={{.MemTotal}}'
```

Amazon Linux는 2절의 `apt-get` 줄 대신 위 주석의 `dnf` 줄을 씁니다(`htpasswd`는 `httpd-tools`에 들어 있습니다). Dashboard는 같은 PC의 브라우저에서 `http://localhost:8080`, 클라우드 VM이면 `ssh -L 8080:127.0.0.1:8080 <사용자>@<VM 주소>`로 터널을 연 뒤 엽니다. 클라우드 VM은 시간당 과금이므로 쓰지 않을 때 정지합니다([EC2 온디맨드 요금](https://aws.amazon.com/ec2/pricing/on-demand/)).

## 1. Windows에서 준비

관리자 PowerShell에서 WSL이 아직 없을 때 설치합니다. 이미 사용 중이면 기존 배포판과 데이터를 보존하고 상태부터 확인합니다.

```powershell
wsl --status
wsl --list --verbose
# Ubuntu 24.04가 없을 때만:
# wsl --install -d Ubuntu-24.04
# 필요 시 WSL 업데이트:
# wsl --update
```

Docker Desktop에서 WSL2 backend, Linux containers, Ubuntu-24.04 WSL integration을 켭니다. 이 경로에서는 Ubuntu 안에 `docker.io` daemon을 추가 설치하지 않습니다. Docker Desktop engine과 별도 WSL daemon이 섞이면 image·node가 다른 곳에 생길 수 있습니다.

Docker engine에 **8 CPU·24GiB RAM**, host SSD 여유 180GB 이상을 확보합니다. WSL2 자원 상한은 `%UserProfile%\.wslconfig`의 기존 내용을 확인해 조정할 수 있습니다. 예시는 다음과 같으며 기존 파일을 통째로 덮어쓰지 않습니다.

```ini
[wsl2]
memory=24GB
processors=8
```

변경 적용에 `wsl --shutdown`을 사용하면 **모든 WSL 배포판과 Docker 작업에 영향**이 있으므로 진행 중인 작업을 저장·정지한 시점에만 수행하고 Docker Desktop을 다시 시작합니다. 실제 자원은 아래 `docker info`에서 확인합니다. Docker 가상 디스크의 저장 위치·최대 크기와 host drive 여유를 확인합니다. WSL의 `df -h ~`만으로 Docker Desktop backend의 여유를 확인했다고 하지 않습니다.

## 2. WSL Ubuntu Bash에서 준비

다음 명령은 Ubuntu 터미널(WSL2 또는 Linux 호스트)입니다. `/mnt/c` 대신 Linux filesystem의 `~/src`에 checkout을 둡니다. Windows checkout에서 생성한 `.venv`를 복사해서 재사용하지 않습니다.

```bash
sudo apt-get update
sudo apt-get install -y git curl ca-certificates jq python3-venv apache2-utils
mkdir -p "$HOME/src"
cd "$HOME/src"
git clone https://github.com/oct28-yjkim/engineering-foundations-lab.git
cd engineering-foundations-lab
git switch main
cd ai-mlops/kubeflow
export LAB_ROOT="$PWD"
docker context show
docker info --format 'OS={{.OSType}} CPUs={{.NCPU}} MemoryBytes={{.MemTotal}}'
bash scripts/00-wsl-prepare.sh
bash scripts/01-cluster.sh
```

이미 checkout이 있다면 새 clone을 반복하지 말고 해당 경로에서 branch/변경 상태를 확인합니다. Docker context는 로컬 Docker Desktop Linux engine을 가리켜야 합니다. 원격 업무 engine이라면 진행하지 않습니다. 준비 스크립트는 WSL2·의존성·engine을 확인하고 이 checkout의 경로를 사용자 설정에 기록합니다. 클러스터 스크립트는 같은 engine에 `kubeflow-*` 컨테이너가 이미 있으면 중단하며 자동 삭제하지 않습니다.

KCD·kind·Kubernetes·Kustomize 버전은 [버전 표](environment.md#1-버전과-실행-경계)와 동일합니다. helper는 guest의 inotify 값을 조정할 수 있으며, Docker node가 watch limit 오류를 내면 실제 Docker backend의 제한도 조사합니다.

## 3. 설치·접속

새 터미널에서도 이 설정을 반복합니다. 스크립트 내부에는 설정되지만 자식 process의 export는 부모 shell에 남지 않습니다.

```bash
cd "$HOME/src/engineering-foundations-lab/ai-mlops/kubeflow"
export LAB_ROOT="$PWD"
export PATH="$HOME/.local/bin:$PATH"
export KUBECONFIG="$HOME/.kube/kubeflow-lab"
export KF_NAMESPACE=kubeflow-user-example-com
bash scripts/02-install.sh
bash scripts/03-check.sh
bash scripts/04-dashboard.sh
```

Dashboard port-forward를 실행한 채 Windows 브라우저에서 [localhost:8080](http://localhost:8080)을 엽니다. WSL의 Linux 앱은 일반적으로 Windows에서 localhost로 접근할 수 있습니다. [Microsoft 네트워크 안내](https://learn.microsoft.com/en-us/windows/wsl/networking)처럼 NAT/mirrored·방화벽·VPN에 따른 차이는 별도 진단합니다. Vagrant의 SSH 터널 단계는 이 경로에 필요 없습니다. 포트 충돌은 우선 기존 8080 listener를 확인하고 필요 시 명시적으로 다른 loopback 포트를 사용합니다.

## 4. 공통 LAB 진행

[LAB 02부터](labs/README.md) 같은 Kubeflow 리소스·Python 코드를 사용합니다. `LAB_ROOT`는 이 checkout의 `ai-mlops/kubeflow` 경로입니다. 게스트 전용 `/workspace`가 쓰인 Vagrant 안내는 그대로 실행하지 않고 이 경로로 읽습니다. LAB 문서의 `$LAB_ROOT` 명령은 양쪽 환경에서 동일하게 동작합니다.

생성된 `runs/centroid-pipeline.yaml`은 Windows Explorer의 WSL 공유 경로, 예를 들어 `\\wsl.localhost\Ubuntu-24.04\home\<사용자>\src\engineering-foundations-lab\ai\mlops\kubeflow\runs`에서 UI 업로드할 수 있습니다. 필요한 YAML만 Windows 폴더로 복사해도 됩니다. data/weights를 Windows↔WSL 경로 사이에서 반복해서 읽는 구조는 피합니다.

## 5. 정지·재개·초기화

먼저 진행 중인 Run을 완료/중지하고 결과를 보관합니다. port-forward는 Ctrl+C로 끝냅니다. Docker Desktop/WSL을 정지하면 클러스터도 사용할 수 없습니다. 재개 후 Docker가 실행 중인지, `kind get clusters`와 `kubectl get nodes`로 확인하고 `03-check.sh`·Dashboard port-forward를 다시 실행합니다. 단순 휴식에 `kind delete cluster`를 사용하지 않습니다.

클러스터와 그 안의 데이터까지 버릴 때만, 대상 engine/context를 확인한 뒤 `kind delete cluster --name kubeflow`를 실행합니다. kind node의 local PVC·Pipeline 내부 DB/artifact는 삭제됩니다. WSL 배포판 전체 삭제(`wsl --unregister`)는 이 코스 정리 명령이 아닙니다. 준비 기록만 지우려면 `~/.config/kubeflow-course/wsl2` 파일을 삭제합니다.

## 공식 설정 자료

- [Docker Desktop WSL2 backend](https://docs.docker.com/desktop/features/wsl/)
- [WSL 설정과 .wslconfig](https://learn.microsoft.com/en-us/windows/wsl/wsl-config)
- [WSL 파일 저장 위치 권장](https://learn.microsoft.com/en-us/windows/wsl/filesystems)
- [KCD 26.10.0 kind helper](https://github.com/kubeflow/community-distribution/blob/26.10.0/tests/install_KinD_create_KinD_cluster_install_kustomize.sh)
