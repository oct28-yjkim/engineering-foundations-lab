# 환경 설정 — 호스트 → Vagrant → kind → Kubeflow

[코스 홈](README.md) · [공식 출처](source-reading.md) · [문제 해결](operations.md)

이 문서는 **선택 Vagrant 경로**입니다. Kubeflow·LLM 학습 중심의 권장 경로는 [WSL2 + Docker + kind](wsl2.md)이며 [환경 비교](environment-choice.md)에서 목적에 맞춰 선택합니다.

## 1. 버전과 실행 경계

| 항목 | 기준 |
| --- | --- |
| 게스트 | `bento/ubuntu-24.04`, x86_64, VirtualBox |
| KCD | `26.10.0`, commit `7e4c522f87d293ac413d89e05a3935a9d76016ec` |
| kind / Kubernetes / Kustomize | `v0.33.0` / `v1.37.0` / `v5.8.1`, 고정 upstream helper와 node digest 사용 |
| KFP SDK / backend | `2.18.0` / `2.18.0` |
| Workspaces / Katib / KServe / Trainer | `2.0.0` / `0.19.0` / `0.21.0` / `2.4.0` |
| 작은 실습 컨테이너 | `python:3.11.14-slim` |

KCD commit과 kind node digest는 고정합니다. Ubuntu box는 기본적으로 조회 시 선택되는 버전, Docker는 Ubuntu apt 저장소 패키지이므로 **모든 바이트가 잠긴 환경은 아닙니다**. 첫 성공 시 box 버전·Docker 패키지·실제 imageID와 `runs/versions.txt`를 기록하고 다음 실행에서는 `KF_BOX_VERSION`을 지정합니다. Python 이미지 태그도 필요하면 검증한 digest로 잠급니다. 버전 변경 시 새 VM에서 전체 실습을 재검증합니다.

## 2. 호스트 터미널에서 VM 만들기

이 절의 명령은 **저장소 루트에서 시작하는 호스트 bash**입니다(Ubuntu 데스크톱 등 Linux 호스트, macOS 터미널, Windows는 PowerShell에서 같은 `vagrant` 명령). Vagrant·VirtualBox를 설치하고 BIOS/UEFI 가상화가 켜져 있어야 합니다. Ubuntu 호스트는 `sudo apt-get install -y virtualbox` 후 [Vagrant 공식 설치](https://developer.hashicorp.com/vagrant/install)의 apt 저장소를 씁니다. Windows는 Hyper-V/VBS와 VirtualBox의 공존 문제가 호스트 설정별로 다르며, 이 과정은 Windows 보안 기능을 자동으로 끄지 않습니다. 클라우드 VM 안에서는 VirtualBox 중첩이 어렵기 때문에 [WSL2 경로](wsl2.md)처럼 Docker가 있는 Ubuntu에서 게스트 스크립트를 직접 쓰는 방식을 고려합니다.

```bash
cd ai/mlops/kubeflow/vagrant
vagrant --version
vagrant validate
# 기존 성공 기록의 box 버전이 있을 때만 설정:
# export KF_BOX_VERSION="기록한 실제 버전"     # Windows PowerShell: $env:KF_BOX_VERSION = "..."
vagrant up --provider=virtualbox
vagrant box list
vagrant ssh
```

기본값을 바꾸려면 `vagrant up` 전에 `export KF_CPUS=8 KF_MEMORY_MB=24576`을 지정합니다(PowerShell은 `$env:KF_CPUS = "8"`). 설치 전 검사는 이보다 작은 VM을 거부합니다. 24GiB를 VM에 줄 수 없다면 아래 축소 경로를 사용합니다.

Vagrant는 새 `kubeflow-data` 디스크를 붙입니다. provision은 **VM의 `/dev/sdb`가 130GB 이상이고 서명·파티션·mount가 없는 경우만** ext4로 초기화합니다. 이미 `kubeflow-data` label이 있으면 재사용합니다. 장치 순서가 다르거나 다른 데이터가 있으면 중단하므로 `lsblk -f`로 확인하고 임의로 다른 디스크에 재실행하지 않습니다. Docker 데이터는 `/srv/kubeflow/docker`에 저장합니다. 이 초기화는 호스트 디스크를 포맷하는 명령이 아닙니다.

## 3. 게스트 Bash에서 클러스터 만들기

이제부터 별도 표시가 없으면 **`vagrant ssh`로 들어간 Ubuntu Bash**입니다. Windows에서 스크립트를 직접 실행하지 않습니다. `/workspace`는 호스트의 `ai/mlops/kubeflow`를 공유합니다.

```bash
cd /workspace
lsblk -f
df -h /srv/kubeflow
free -h
docker info
bash scripts/01-cluster.sh
kubectl get nodes -o wide
kubectl get storageclass
```

기대: `kubeflow-control-plane`, worker 2개가 Ready이고 기본 StorageClass가 있습니다. local-path의 `WaitForFirstConsumer` PVC는 소비 Pod가 스케줄되기 전 Pending일 수 있습니다. host 공유폴더를 Kubernetes 저장소로 쓰지 않습니다.

스크립트는 고정 릴리스의 공식 helper를 실행합니다. KUBECONFIG는 `~/.kube/kubeflow-lab`로 분리하고 CI 전용 정리 경로를 끕니다. 이미 `kubeflow-*` 컨테이너가 있으면 삭제하지 않고 중단합니다. 재기동은 `vagrant up`, 상태 진단은 `kubectl get nodes`이며 클러스터 생성 스크립트를 다시 돌리는 일이 아닙니다.

## 4. Kubeflow 설치와 확인

```bash
bash scripts/02-install.sh
# 설치 이후 상태만 다시 확인할 때:
bash scripts/03-check.sh
kubectl get pods -A
kubectl get pvc -A
```

12자 이상 로컬 비밀번호를 두 번 입력합니다. 사용자 이름은 `user@example.com`, namespace는 `kubeflow-user-example-com`입니다. 비밀번호 bcrypt hash는 게스트의 manifest `.lab` overlay에만 저장합니다. upstream 공개 기본 비밀번호를 그대로 사용하지 않습니다.

처음 apply는 CRD/webhook 생성 순서 때문에 실패할 수 있습니다. 동일하게 렌더한 파일을 20초 간격으로 최대 30회 적용하고, 실패하면 중단합니다. 이 랩의 `--force-conflicts`는 **전용 새 클러스터의 배포판 설치에만** 쓰며 공유/운영 클러스터 변경 지침이 아닙니다. apply 성공·Deployment Available·StatefulSet/PVC 확인과 UI/업무 성공은 다른 단계입니다. 실패 로그를 보고 이미지/스토리지/자원 문제를 먼저 해결합니다.

## 5. 브라우저 연결: loopback + SSH 터널

**게스트 터미널 A**에서 다음 명령을 계속 실행합니다.

```bash
bash /workspace/scripts/04-dashboard.sh
```

**새 호스트 터미널 B**, `ai/mlops/kubeflow/vagrant`에서:

```bash
vagrant ssh -- -L 8080:127.0.0.1:8080
```

브라우저에서 [로컬 Dashboard](http://localhost:8080)를 열고 설정한 비밀번호로 로그인합니다. 두 터미널을 유지합니다. NAT VM의 게스트 loopback을 호스트에 단순 포트 매핑해서는 접근할 수 없어 SSH 터널을 사용합니다. 포트 충돌 시 SSH의 앞 숫자만 `18080`으로 바꾸고 브라우저도 `http://localhost:18080`을 사용합니다. `0.0.0.0` port-forward나 bridged network는 필요 없습니다.

26.10.0은 Dashboard가 과거 버전 문자열을 보여주는 알려진 표시 문제가 있습니다. 설치 버전 판단은 UI 숫자 대신 manifest commit과 실제 이미지로 합니다. 이를 고치려고 수업 중 release branch로 자동 이동하지 않습니다.

## 6. 정지·재개·삭제

호스트의 **이 코스 `vagrant` 디렉터리**에서 실행합니다.

```bash
vagrant halt       # VM 정지, 디스크 유지
vagrant up         # 같은 VM 재개
vagrant ssh        # 상태 확인 후 Dashboard port-forward/터널 다시 실행
```

재개 후 `bash /workspace/scripts/03-check.sh`를 실행합니다. `kind delete cluster`는 kind 컨테이너 안 PVC 데이터도 잃게 하므로 재시작 방법이 아닙니다.

영구 초기화가 필요할 때만 결과를 `/workspace/runs`로 내보낸 뒤 `vagrant destroy`를 실행하고 Vagrant의 확인에 답합니다. VM·추가 디스크·PVC·artifact·내부 DB는 삭제 대상입니다. 호스트 공유폴더의 코드는 남습니다. snapshot·VM 정지를 애플리케이션 일관성 백업으로 간주하지 않습니다.

## 7. 자원이 부족한 경우

16GB 호스트에는 이 전체 구성을 권장하지 않습니다. 우선 `labs/pipeline.py` 컴파일, `labs/test_serve.py`의 HTTP 검사, 공식 manifest 읽기를 수행할 수 있지만 Kubeflow 실습 완료는 아닙니다. 별도 경량 환경에서 [Pipelines standalone](https://www.kubeflow.org/docs/components/pipelines/operator-guides/installation/)만 선택할 수도 있습니다. 이 경우 Dashboard/Profiles/Workspaces/Katib/KServe가 함께 제공되지 않으며 이 코스 설치 스크립트의 대체 프로필로 구현되어 있지 않습니다. 전체 8회를 수행하려면 충분한 로컬 RAM 또는 별도 승인된 더 큰 환경이 필요합니다.
