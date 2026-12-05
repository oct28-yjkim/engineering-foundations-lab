# 버전별 공식 출처와 소스 읽기

확인일: **2026-12-05 (Asia/Seoul)**. 기능·버전 설명은 아래 공식 자료에서 확인했고 로컬 실행 범위는 [validation.md](validation.md)에 별도로 기록합니다.

| 질문 | 고정 출처 / 읽을 위치 |
| --- | --- |
| 26.10의 변경점은? | [릴리스](https://github.com/kubeflow/community-distribution/releases/tag/26.10.0): Workspaces 기본화, KFP/Trainer/KServe 버전, UI 표시 문제 |
| 무엇을 설치하나? | [example/kustomization.yaml](https://github.com/kubeflow/community-distribution/blob/26.10.0/example/kustomization.yaml): components·인증 overlay·SeaweedFS·Hub |
| 어떤 K8s 조합인가? | [kind helper](https://github.com/kubeflow/community-distribution/blob/26.10.0/tests/install_KinD_create_KinD_cluster_install_kustomize.sh): node digest·3노드·도구 버전 |
| Workspace와 SA는? | [WorkspaceKind sample](https://github.com/kubeflow/community-distribution/blob/26.10.0/applications/workspaces/upstream/controller/samples/jupyterlab_v1beta1_workspacekind.yaml), [권한 검사](https://github.com/kubeflow/community-distribution/blob/26.10.0/tests/workspaces_test.sh) |
| KFP의 역할은? | [Pipelines 개요](https://www.kubeflow.org/docs/components/pipelines/overview/), [2.18.0 소스](https://github.com/kubeflow/pipelines/tree/2.18.0): SDK IR와 backend 실행 구분 |
| Katib는 무엇을 조율하나? | [공식 Katib](https://github.com/kubeflow/katib/tree/v0.19.0), [배포판 fixture](https://github.com/kubeflow/community-distribution/blob/26.10.0/tests/katib_test.yaml): Experiment→Trial→Job→metric |
| KServe 모드 이름은? | [v0.21.0 constants](https://github.com/kserve/kserve/blob/v0.21.0/pkg/constants/constants.go): Standard/Knative와 legacy 별칭 |
| Vagrant 디스크 설정은? | [Disk configuration](https://developer.hashicorp.com/vagrant/docs/disks/configuration), [Ubuntu box](https://portal.cloud.hashicorp.com/vagrant/discover/bento/ubuntu-24.04) |

## 선택 Trainer 실습

기본 KFP component는 일반 컨테이너 작업이며 Trainer TrainJob을 자동 생성하지 않습니다. 다음 확장은 별도 실행 과제입니다.

1. [26.10.0 Trainer 검사](https://github.com/kubeflow/community-distribution/blob/26.10.0/tests/trainer_test.py)를 읽고 `TrainerClient`, `CustomTrainer`, `num_nodes=1`, resources와 job 완료 조건을 찾습니다.
2. cluster의 `kubectl get clustertrainingruntimes`와 `kubectl api-resources | grep -E 'trainjob|jobset'`를 확인합니다.
3. 별도 SDK venv와 CPU PyTorch를 준비한 뒤 **공식 테스트의 필요한 의존성/버전**을 먼저 확인하고 동일한 1노드 예제를 실행합니다. 기본 requirements.txt에는 이 SDK와 torch를 설치하지 않습니다.
4. TrainJob→JobSet→Pod, 학습 loss와 종료 상태를 연결합니다. 2노드로 늘리는 일은 코드에 process group·sampler·rank/seed 계약이 갖춰진 다음 수행합니다.

분산 GPT 학습의 단계별 확장은 [LLM 코스](llm/README.md)를 따릅니다. `PyTorchJob` v1 manifest와 Trainer v2 `TrainJob` API를 서로 바꿔 쓰지 않습니다.
