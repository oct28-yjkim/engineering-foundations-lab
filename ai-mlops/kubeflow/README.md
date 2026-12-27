# Kubeflow — WSL2 / Vagrant 로컬 MLOps 스터디 랩

<!-- reading:start -->

<a id="read"></a>

## 작업 공간을 지워도 어제의 파일이 남을까?

**Will yesterday’s files survive a workspace restart?**

**해설 / Reading**　기초 / Basic

작업 공간 안의 두 폴더가 비슷해 보여도 하나는 임시 파일 시스템, 다른 하나는 별도 저장 볼륨일 수 있습니다.

Two workspace folders can look identical while one uses temporary storage and the other a persistent volume.

프로그램 재시작과 작업 공간 재생성은 다른 실험입니다. 파일을 놓은 경로와 다시 연결한 볼륨의 식별자를 함께 확인하세요.

Restarting a process is different from replacing a workspace. Check both the file path and the identity of the remounted volume.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

재시작 전후 파일 위치와 볼륨을 대조해 보존 여부를 확인한다.

Compare the file and volume identities before and after replacement.

[과제 자료 / Exercise material](labs/README.md) · [원리 더 읽기 / Further reading](learning-path.md) · [관련 글 / Related · GPT-2 × Kubeflow / GPT-2 on Kubeflow](llm/README.md#read)

<!-- reading:end -->

---

[전체 지도](../../STUDY_GUIDE.md) › [MLOps](../README.md) › Kubeflow

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

Kubeflow는 **Kubernetes 위에서 모델 개발 → 학습 실행 → 실험 비교 → 파이프라인 → 배포를 연결하는 도구 모음**입니다. Vagrant는 Linux VM을 만들고, Kubernetes는 컨테이너를 배치하며, Kubeflow는 그 위에 ML 작업의 API·UI·실행 관리를 제공합니다. 모델 정확도를 자동으로 보장하거나 Kubernetes 운영을 대신해 주지는 않습니다.

이 과정은 **8회·회당 2~3시간, 약 20시간**의 입문 실습입니다. 최초 이미지 다운로드·환경 준비에는 별도 시간이 들며, 인터넷·디스크 속도에 따라 크게 달라집니다. Python 기초, 터미널 사용, 파드·Service·PVC·namespace 개념을 알고 시작합니다. GPU·클라우드 계정·유료 API는 필요 없습니다. ML 이론은 [ML 기초](../../ai-models/ml-paper-lab/README.md), 설계 판단은 [ML 시스템 설계](../ml-systems/README.md)와 연결하며 기존 학습 기간에 합산하지 않습니다.

**Windows에서 Kubeflow·LLM 학습에 집중한다면 [WSL2 + Docker + kind](wsl2.md)를 권장합니다.** [Vagrant + VirtualBox](environment.md)는 VM·디스크·네트워크까지 함께 배우는 선택 경로입니다. [minikube와 비교한 선택 이유](environment-choice.md)를 먼저 확인합니다.

## 어떤 기능을 배우나

| 기능 | 무엇을 제공하나 | 이 코스에서 직접 하는 일 |
| --- | --- | --- |
| Dashboard·Profiles | 로그인, 사용자 namespace와 도구 진입점 | UI 로그인, 관리자와 workload 권한 구분 |
| Workspaces | Kubernetes에서 JupyterLab 같은 개발 환경 실행 | CPU Workspace 생성, PVC 파일 보존, pause/resume |
| Pipelines v2 | Python DAG, 실행 이력, parameter·artifact·metric·캐시 | 합성 데이터 → centroid 학습 → 검증, 재실행·실패 비교 |
| Katib | 하이퍼파라미터 탐색과 Trial 관리 | 학습률 3개로 작은 회귀 학습, 검증 loss 비교 |
| KServe | 모델 추론 workload와 endpoint 관리 | 파이프라인 모델을 custom predictor로 배포, 정확한 예측·입력 오류 검증 |
| Trainer | TrainJob·runtime 기반 학습 작업, 분산 학습 지원 | 구조 읽기와 별도 선택 실행; 기본 파이프라인 작업과 구별 |
| Hub·Spark Operator | 모델/버전 메타데이터, Spark 작업 관리 | 전체 배포에 포함되지만 기본 8회에서 실행 과제로 평가하지 않음 |

이 표의 구성은 [KCD 26.10.0 릴리스](https://github.com/kubeflow/community-distribution/releases/tag/26.10.0)를 기준으로 합니다. **기본 개발 환경은 Workspaces 2.0.0이며 Notebooks v1이 아닙니다.** KFP SDK도 배포판과 같은 2.18.0을 사용합니다. 과거 튜토리얼의 `kfctl`, KFP v1 `ContainerOp`, `PyTorchJob` 예제를 이 경로에 섞지 않습니다.

## 로컬 구성과 준비물

**그림 0-1. 물리 구조: Windows 호스트·WSL2 또는 VM·kind 클러스터**

```mermaid
flowchart TB
    H["Windows 브라우저"] -->|localhost 8080| WSL["WSL2 Ubuntu / Docker 권장"]
    H -->|SSH tunnel 선택| V["Ubuntu Vagrant VM"]
    WSL --> K["kind: control-plane 1 + worker 2"]
    V --> K
    K --> D["Istio / Dex / Dashboard"]
    D --> W["Workspaces / PVC"]
    D --> P["Pipelines / artifact storage"]
    D --> T["Katib / Trainer"]
    D --> S["KServe"]
```

kind의 세 노드는 **같은 로컬 Docker engine의 컨테이너**입니다. 서로 다른 물리 장애 도메인이나 HA 검증 환경이 아닙니다. Vagrant 경로도 VirtualBox 안에서 컨테이너를 실행하므로 VM 안에 또 다른 하이퍼바이저를 켤 필요는 없습니다.

- 기준 호스트: **x86_64, RAM 32GB 이상(48~64GB면 여유), 논리 CPU 8개 이상, SSD 여유 180GB 이상**. 호스트 OS 자원을 남깁니다.
- 공통 Docker engine 예산: **8 CPU·24GiB RAM**. WSL2는 Docker Desktop 자원을 확인합니다. Vagrant VM은 Ubuntu 24.04와 별도 140GB 데이터 디스크를 사용합니다.
- WSL2 Ubuntu + Docker Desktop, 또는 Vagrant 2.4.9·VirtualBox provider, 인터넷 연결. ARM Mac·Hyper-V provider·GPU passthrough는 이 구성의 검증 대상이 아닙니다.
- 16GB 호스트라면 전체 배포를 무리하게 시작하지 말고 [환경 안내](environment.md)의 축소 학습 경로를 선택합니다.

공식 전체 설치 안내의 8 CPU·16GB 이상 권고에 VM/실습 여유를 더한 **이 코스의 예산**이며 성능 보장치는 아닙니다. 전체 스택을 자동 기동했다고 주장하지 않습니다. [실제 검증 기록](validation.md)을 먼저 확인합니다.

## 시작 순서

1. [환경 선택](environment-choice.md) 후 [WSL2 설정](wsl2.md) 또는 [Vagrant 설정](environment.md): kind → 고정 버전 Kubeflow → Dashboard.
2. [커리큘럼](curriculum.md): 8회 목표·시간·제출물 확인.
3. [실습 안내](labs/README.md): 명령 실행 위치와 순서 확인.
4. [운영·문제 해결](operations.md): 정상 관측 후 장애 2개 진단·복구.
5. [평가](assessment.md): 모델 버전·예측·캐시·복구 근거로 완료 판단.
6. [GPT-2 from scratch 확장](llm/README.md): 기존 GPT 구현 과정과 연결해 CPU tiny 학습부터 선택 GPU 사전학습·평가·서빙까지 확장.

제공물은 WSL2 준비 스크립트, Vagrantfile/VM provision, 공통 설치/상태확인 스크립트, KFP Python 코드, Workspace·Katib·KServe YAML, HTTP 계약 검사, 수동 실습 지침입니다. 선택한 Linux 환경에서 클러스터 생성·Kubeflow 설치를 명시적으로 실행합니다. 실행 기록·개인 비밀번호·kubeconfig는 Git에 올리지 않습니다.
