# 실행형 LAB 01–08

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 작업 공간, 저장소, 학습 파이프라인의 수명이 어떻게 다른지 이해합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 전용 클러스터에서 작업 재시작 전후 파일과 실행 이력을 대조합니다. 클러스터 자원과 볼륨 정리 범위를 먼저 확인하세요. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

**마무리 질문** 워크스페이스를 재시작했을 때 어떤 파일이 남고, 이를 어떻게 입증할 수 있나요?

실행기 계획 · 실행 후 직접 확인 9 / 기본 제외 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

[WSL2 설정](../wsl2.md) · [Vagrant 설정](../environment.md) · [커리큘럼](../curriculum.md) · [평가](../assessment.md)

**LAB 01의 호스트 명령 외에는 선택한 Ubuntu Bash**에서 실행합니다. WSL2는 Dashboard port-forward, Vagrant는 port-forward와 SSH 터널을 유지하고 새 터미널을 엽니다. WSL2의 새 터미널은 [설정 3절](../wsl2.md#3-설치접속)의 `LAB_ROOT`, `PATH`, `KUBECONFIG`를 먼저 설정합니다. 매번 다음 대상 확인부터 시작합니다. 클러스터 생성·설치·점검은 `source ai-mlops/kubeflow/labs/env.sh` 후 `lab_up`·`lab_check`, 클러스터 삭제는 `lab_down`으로도 할 수 있습니다([LAB 표준](../../../foundations/lab-standard.md)).

```bash
export LAB_ROOT="${LAB_ROOT:-/workspace}"   # Vagrant 기본; WSL2는 앞서 설정한 checkout 경로
cd "$LAB_ROOT"
export KUBECONFIG="$HOME/.kube/kubeflow-lab"
export KF_NAMESPACE=kubeflow-user-example-com
kubectl config current-context     # kind-kubeflow 이어야 함
kubectl get nodes
mkdir -p runs
```

다른 context라면 중단합니다. `runs/`는 호스트에도 남지만 Git에서 제외됩니다. 예측은 실행 전에 적고, 실패 로그·관측값과 복구 결과를 함께 보관합니다.

## LAB 01 — 기반 설치와 정상 관측

[WSL2 설정](../wsl2.md) 또는 [Vagrant 설정 2~5절](../environment.md)을 완료합니다. Linux 실행 환경/컨테이너/Kubernetes resource를 구분해 그립니다.

```bash
kubectl get pods -A -o wide > runs/lab01-pods.txt
kubectl get pvc -A > runs/lab01-pvc.txt
kubectl get events -A --sort-by=.lastTimestamp > runs/lab01-events.txt
kubectl get profiles
```

통과: 버전 기록, Ready 노드 3개, 주요 Deployment Available·StatefulSet ready, Bound PVC, 로그인 후 사용자 namespace 선택. 이미지 pull이나 PVC가 실패하면 다음 실습으로 진행하지 않습니다. `kubectl top`은 metrics-server가 없으면 동작하지 않으며 이 배포에서 추가 설치했다고 가정하지 않습니다.

## LAB 02 — Workspace와 데이터 수명

26.10.0에 포함된 **고정 버전 WorkspaceKind sample**을 등록하고 작은 Workspace를 만듭니다. 이 sample은 관리자 정의 템플릿이며 운영 정책의 완성본이 아닙니다.

```bash
kubectl apply -f "$HOME/kubeflow-manifests/applications/workspaces/upstream/controller/samples/jupyterlab_v1beta1_workspacekind.yaml"
kubectl apply -f manifests/workspace.yaml
kubectl -n "$KF_NAMESPACE" get workspaces,pods,pvc
```

Dashboard → Workspaces에서 `lab`의 JupyterLab을 엽니다. 첫 이미지 pull은 시간이 걸릴 수 있습니다. Jupyter Python cell에서 다음을 실행합니다.

```python
from pathlib import Path
import hashlib
artifact = Path.home() / "lab-proof.txt"
artifact.write_text("kubeflow-pvc-proof\n")
print(hashlib.sha256(artifact.read_bytes()).hexdigest())
```

게스트 터미널에서 pause하고 파드가 종료되는지 확인합니다.

```bash
kubectl -n "$KF_NAMESPACE" patch workspace lab --type=merge -p '{"spec":{"paused":true}}'
kubectl -n "$KF_NAMESPACE" get workspaces,pods,pvc
kubectl -n "$KF_NAMESPACE" patch workspace lab --type=merge -p '{"spec":{"paused":false}}'
```

재접속 후 **파일을 다시 만들지 말고** 읽어서 같은 hash인지 비교합니다. 파드 재생성과 PVC 지속을 구별합니다. 종료 후에는 pause해 자원을 비웁니다.

```bash
kubectl -n "$KF_NAMESPACE" get workspace lab -o jsonpath='{.status.podTemplatePod.serviceAccountName}'
kubectl auth can-i list secrets -n "$KF_NAMESPACE" --as=system:serviceaccount:default:default
kubectl -n "$KF_NAMESPACE" patch workspace lab --type=merge -p '{"spec":{"paused":true}}'
```

마지막 권한 조회는 `no`를 기대합니다. 게스트 kubeconfig는 cluster-admin이므로 그 계정의 조회 성공으로 사용자 격리를 증명하지 않습니다. Workspaces v2의 SA는 `default-editor`와 다르며, sample은 추가 ClusterRole을 부여하지 않습니다. 이 코스는 Notebook 안에서 KFP API를 호출하지 않고 다음 절의 UI 업로드를 사용합니다.

통과: pause/resume 전후 파일 보존, 실제 SA 이름, 권한 거부 근거. PVC 삭제나 kind 삭제 뒤 복구까지 검증한 것은 아닙니다.

<a id="pipeline-run"></a>

## LAB 03 — 실제 모델 학습 파이프라인

게스트에서 SDK를 별도 venv에 설치하고 컴파일합니다. 이 단계는 클러스터 실행이 아닙니다.

```bash
python3 -m venv "$HOME/kf-sdk"
source "$HOME/kf-sdk/bin/activate"
python -m pip install -r labs/requirements.txt
python labs/pipeline.py
```

호스트 브라우저의 Pipelines → Upload pipeline에서 공유폴더의 `ai-mlops/kubeflow/runs/centroid-pipeline.yaml`을 선택합니다. Experiment `vagrant-study`를 만들고 `seed=42`, `min_accuracy=0.95`로 Run을 생성합니다. 학습자 계정으로 선택한 namespace 안에 생성됐는지 확인합니다.

| 단계 | 입력과 출력 | 독립적으로 확인할 것 |
| --- | --- | --- |
| prepare | seed → train/test Dataset | train 160행, test 40행, 두 클래스; test로 center를 계산하지 않음 |
| train | train Dataset → Model JSON | 학습한 center 2개, features=2, labels=[0,1], model_version |
| evaluate | test·Model·기준값 → Metrics | accuracy, test_rows=40, 품질 게이트 결과 |

각 component는 별도 파드에서 실행됩니다. 이미지와 KFP runtime 의존성을 처음 내려받을 때 인터넷이 필요합니다. artifact는 노트북의 로컬 파일이 아니라 배포판의 S3 호환 저장소(이 버전은 SeaweedFS)와 metadata를 통해 전달됩니다. 모델 파일, 실행 metadata DB, Notebook PVC는 서로 다른 저장 계층입니다.

통과: Run Succeeded, DAG 연결과 parameter/artifact 구분, accuracy ≥ 0.95, 모델 JSON 확인. 이는 쉽게 분리되는 합성 데이터의 검증 결과이며 실제 분류 문제의 품질 증거가 아닙니다. 학습 파드 로그의 `LAB_MODEL_JSON=...`와 Run ID를 보관합니다. 이 작은 모델만 로그로 내보내며 실제 데이터·대형 모델은 같은 방식으로 기록하지 않습니다.

## LAB 04 — 재실행·캐시·품질 게이트

같은 pipeline version을 UI에서 세 번 더 실행합니다. Run 설정이 캐시를 강제로 끄지 않았는지 확인합니다.

1. `seed=42`, `min_accuracy=0.95`: prepare/train은 캐시 재사용 가능, evaluate는 코드에서 캐시를 끄므로 새로 실행합니다. UI의 실제 캐시 표시와 새 파드 유무로 확인합니다.
2. `seed=43`, `min_accuracy=0.95`: data 입력이 바뀌어 downstream artifact와 model_version이 바뀌는지 확인합니다.
3. `seed=42`, `min_accuracy=1.1`: accuracy가 1보다 클 수 없으므로 evaluate가 의도적으로 실패해야 합니다. 이는 기준값을 잘못 설정한 사건이며 인프라 장애가 아닙니다.

마지막 Run의 로그에서 `Quality gate rejected`를 확인하고 기준을 0.95로 되돌려 새 Run을 실행합니다. 원래 실패 Run은 감사 증거로 남깁니다. 여기에는 자동 모델 배포 단계가 없으므로 quality gate 성공이 곧 배포는 아닙니다.

통과: Run ID·seed·기준·캐시 hit·accuracy·model_version 비교표, 실패/복구 로그. 데이터 내용이 같은 외부 URL만 입력으로 넘겼을 때 캐시가 왜 위험한지도 설명합니다. 실제 데이터에는 revision/content hash를 입력 계약에 넣습니다.

각 Run 직후 아래 명령으로 파드 생성 시각과 상태를 기록하세요. UI의 캐시 표시와 비교하면 작업을 건너뛴 경우와 실행 도중 실패한 경우를 구분할 수 있습니다.

<!-- lab: skip reason="사용자가 UI에서 실행한 파이프라인에 대응하는 파드 확인" -->
```bash
kubectl --context kind-kubeflow -n "$KF_NAMESPACE" get pods \
  --sort-by=.metadata.creationTimestamp \
  -o custom-columns=START:.metadata.creationTimestamp,NAME:.metadata.name,PHASE:.status.phase
read -rp '실패한 evaluate 파드 이름 > ' pod
kubectl --context kind-kubeflow -n "$KF_NAMESPACE" logs "$pod" --all-containers \
  | grep -F 'Quality gate rejected'
```

이미 파드가 정리됐다면 Run 상세 화면의 evaluate 로그를 확인합니다. 새 실행에서 해당 오류가 사라지고 evaluate가 성공했는지 봅니다.

## LAB 05 — Katib 학습률 탐색

이 실습은 centroid 분류기와 별개인 **`y=2x` 회귀 모델의 학습률 탐색**입니다. 동일 모델에 적용한 자동 튜닝으로 혼동하지 않습니다. 각 Trial은 weight를 0에서 시작해 30번 학습하고 다른 x 값의 validation loss를 출력합니다.

```bash
kubectl label namespace "$KF_NAMESPACE" katib.kubeflow.org/metrics-collector-injection=enabled --overwrite
kubectl apply -f manifests/katib.yaml
kubectl -n "$KF_NAMESPACE" get experiments,trials,jobs,pods
kubectl -n "$KF_NAMESPACE" wait --for=condition=Succeeded experiment/learning-rate --timeout=900s
kubectl -n "$KF_NAMESPACE" get experiment learning-rate -o yaml > runs/lab05-experiment.yaml
kubectl -n "$KF_NAMESPACE" get trials -o yaml > runs/lab05-trials.yaml
```

예산: `parallelTrialCount=1`, `maxTrialCount=3`, 학습 컨테이너 CPU limit 1, 256Mi, Job deadline 300초. metrics collector sidecar는 별도 자원을 사용할 수 있습니다. 데이터 다운로드나 GPU는 없습니다.

예상: lr 0.005는 느리게 수렴, 0.05는 더 낮은 loss, 0.2는 이 작은 식에서 최적 기울기에 빠르게 도달합니다. 실제 Trial parameter·최종 loss·best parameter를 표로 기록합니다. `Succeeded`인데 metric이 없거나 Trial이 멈추면 controller/metrics collector와 학습 로그를 구분해 봅니다. 같은 이름을 다시 apply해도 새 Experiment가 되지 않으므로 기록 후 명시적으로 삭제·재생성하거나 metadata.name을 바꿉니다.

<a id="serving-check"></a>

## LAB 06 — 파이프라인 모델을 KServe로 서빙

LAB 03/04에서 품질 게이트가 통과한 Run을 하나 선택합니다. **그 Run의 train 로그 `LAB_MODEL_JSON=` 뒤 JSON 한 줄**을 `runs/model.json`에 저장합니다. 캐시 때문에 새 train 로그가 없으면 원본 Run을 열거나 캐시를 끈 별도 Run을 수행합니다. 임의의 예제 모델로 바꾸지 않습니다.

```bash
python -m json.tool runs/model.json
sha256sum runs/model.json > runs/model.sha256
kubectl -n "$KF_NAMESPACE" create configmap centroid-code --from-file=serve.py=labs/serve.py --dry-run=client -o yaml | kubectl apply -f -
kubectl -n "$KF_NAMESPACE" create configmap centroid-model --from-file=model.json=runs/model.json --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f manifests/inference-service.yaml
kubectl -n "$KF_NAMESPACE" wait --for=condition=Ready inferenceservice/centroid --timeout=600s
kubectl -n "$KF_NAMESPACE" get inferenceservice,pods,deployments,services
```

KServe `Standard` 모드와 replica 1을 사용합니다. Knative scale-to-zero·canary·autoscaling을 검증하는 실습은 아닙니다. ConfigMap은 작은 합성 JSON을 전달하기 위한 단순화이며 큰 가중치를 저장할 곳은 PVC/object storage입니다.

게스트 터미널 C에서 predictor 파드 이름을 확인한 뒤 직접 포워딩합니다.

<!-- lab: skip reason="다른 터미널에서 port-forward를 유지하는 명령" -->
```bash
kubectl -n "$KF_NAMESPACE" get pods -l serving.kserve.io/inferenceservice=centroid
PREDICTOR_POD=$(kubectl -n "$KF_NAMESPACE" get pods -l serving.kserve.io/inferenceservice=centroid -o jsonpath='{.items[0].metadata.name}')
kubectl -n "$KF_NAMESPACE" port-forward --address=127.0.0.1 "pod/$PREDICTOR_POD" 8081:8080
```

다른 **게스트** 터미널에서:

<!-- lab: skip reason="다른 터미널의 port-forward(8081)가 떠 있어야 함" -->
```bash
curl -fsS http://127.0.0.1:8081/v1/models/centroid
curl -sS -i http://127.0.0.1:8081/v1/models/centroid:predict -H 'Content-Type: application/json' -d '{"instances":[[0,0],[3,3]]}'
curl -sS -i http://127.0.0.1:8081/v1/models/centroid:predict -H 'Content-Type: application/json' -d '{"instances":[[0]]}'
curl -sS -i http://127.0.0.1:8081/v1/models/centroid:predict -H 'Content-Type: application/json' -d '{"instances":[[0,0],[3,3]]}'
```

기대: 정상은 HTTP 200·`predictions: [0,1]`, 잘못된 차원은 HTTP 400, 다시 정상 요청은 같은 결과. `model_version`은 학습 artifact와 일치해야 합니다. 이 직접 포워딩은 Kubernetes 관리자 통로로서 ingress 로그인·tenant endpoint 인가를 검증하지 않습니다. 내부 mesh 정책을 전역 해제하는 방식으로 우회하지 않습니다.

새 모델 ConfigMap을 적용해도 Python process는 시작 때 읽은 모델을 유지합니다. 새 배포/파드를 시작하고 포워딩을 다시 연결해 버전 전환을 확인해야 합니다. 캡스톤에서는 이전 JSON을 보관한 뒤 복원·파드 재생성·동일 요청 검산까지 수행합니다.

**[플랫폼 스터디](../../README.md#mlpe)와 연결하기**　[서울 자전거 사례](https://ddii.dev/mlops/ml-platform-engineering-model-contract/)처럼 같은 입력을 앱 안팎에서 비교해 보세요. 이 실습에서는 `runs/model.json`의 두 중심점 중 `[0,0]`과 `[3,3]`에 각각 더 가까운 점의 라벨을 먼저 구합니다. [예측 함수](serve.py)는 각 좌표 차이의 제곱을 더해 거리를 비교합니다. 이 결과와 HTTP 응답의 라벨 **및** 모델 버전을 대조합니다. 파드 하나에 직접 보낸 요청으로 다른 파드의 버전까지 알 수는 없습니다. [서버 두 대 비교](../../ml-systems/labs/README.md#alias-rollout)에서 그 이유를 재현할 수 있습니다.

## LAB 07 — 정상 관측 후 대표 문제 2개

먼저 위 정상 입력·예측 결과를 기록합니다. [운영 문서](../operations.md)의 절차로 아래를 하나씩 수행합니다.

1. `manifests/pending-pod.yaml`을 적용해 100 CPU request를 만족할 수 없는 Pending을 관찰합니다. 실제 CPU를 100개 소모하는 부하 실험이 아닙니다. `describe pod`의 FailedScheduling 증거를 남기고 파드를 삭제한 뒤 request/limit을 100m/1로 바꾼 사본을 만들어 재실행합니다.
2. LAB 04의 잘못된 quality threshold 또는 LAB 06의 입력 차원 오류를 재현하고, 인프라 상태와 애플리케이션 로그를 비교해 복구합니다.

각 사건에 경쟁 가설 두 개, 원인 구분 명령, 수정 대상, 동일 정상 입력의 결과를 남깁니다. 단순 파드 restart로 원인 분석을 대신하지 않습니다.

첫 번째 사건은 저장소 루트에서 다음과 같이 재현합니다. `create`가 이름 충돌로 실패하면 기존 파드를 그대로 두고 중단합니다.

<!-- lab: skip reason="전용 kind 클러스터와 정상 설치 완료 후 수동 장애 훈련" -->
```bash
(
  set -eu
  k=(kubectl --context kind-kubeflow -n kubeflow-user-example-com)
  manifest=ai-mlops/kubeflow/manifests/pending-pod.yaml
  "${k[@]}" create -f "$manifest"
  trap '"${k[@]}" delete pod lab-pending --ignore-not-found' EXIT
  "${k[@]}" wait --for=condition=PodScheduled=false pod/lab-pending --timeout=60s
  "${k[@]}" describe pod lab-pending | grep -E 'FailedScheduling|Insufficient cpu'
  "${k[@]}" delete pod lab-pending --wait
  sed -e '/requests:/s/cpu: "100"/cpu: "100m"/' \
      -e '/limits:/s/cpu: "100"/cpu: "1"/' "$manifest" | "${k[@]}" create -f -
  "${k[@]}" wait --for=jsonpath='{.status.phase}'=Succeeded pod/lab-pending --timeout=180s
  "${k[@]}" logs lab-pending
)
```

수정 후 `scheduled successfully`가 출력됩니다. 처음부터 quota나 admission 오류로 생성이 거부되면 스케줄러까지 전달되지 않은 상태입니다. 이벤트와 생성 오류를 따로 기록하세요.

## LAB 08 — 계보·재개·정리

다른 사람이 읽을 한 페이지 보고서에 `code commit → seed/data 행 수 → Pipeline Run ID → model_version/hash → KServe 응답`을 연결합니다. 캐시 hit와 실제 재학습을 구분하고, Katib는 별도 모델 실험이라고 표시합니다.

Vagrant는 `vagrant halt` → `vagrant up`, WSL2는 [안전한 정지·재개](../wsl2.md#5-정지재개초기화)를 따릅니다. 상태 확인 후 port-forward/필요한 터널을 다시 엽니다. Workspace 파일 hash, 모델 버전, `[0,1]` 예측을 재확인합니다. 이 결과는 로컬 환경 재개 확인이며 클러스터 재생성·백업 복구가 아닙니다.

정리할 때는 아래처럼 이 코스의 자원만 명시합니다. 필요한 결과와 모델 JSON을 먼저 보관합니다.

```bash
kubectl -n "$KF_NAMESPACE" delete pod lab-pending --ignore-not-found
kubectl -n "$KF_NAMESPACE" delete experiment learning-rate --ignore-not-found
kubectl -n "$KF_NAMESPACE" delete inferenceservice centroid --ignore-not-found
kubectl -n "$KF_NAMESPACE" delete configmap centroid-code centroid-model --ignore-not-found
kubectl -n "$KF_NAMESPACE" delete workspace lab --ignore-not-found
# lab-home PVC의 파일도 버릴 때만 실행:
# kubectl -n "$KF_NAMESPACE" delete pvc lab-home
```

Pipeline Run·artifact는 UI와 배포판의 보존 정책으로 별도 관리합니다. 위 삭제가 모든 metadata/artifact를 제거하는 것은 아닙니다. 환경 전체 초기화는 선택한 [WSL2](../wsl2.md) 또는 [Vagrant](../environment.md)의 삭제 안내를 따릅니다.
