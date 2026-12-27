# LLM 확장 — GPT-2 from scratch를 Kubeflow에서 실행하기

<!-- reading:start -->

<a id="read"></a>

## 다른 환경에서 재현하려면 학습 설정 중 무엇을 고정할까?

**What needs to travel with a training job?**

**해설 / Reading**　응용 / Applied

두 작업이 같은 모델 이름을 사용해도 입력 데이터의 버전이 다르면 결과를 직접 비교하기 어렵습니다. 실행 인자와 데이터 버전을 한 기록에 남깁니다.

Two runs can share a model name and use different data. Capture the arguments and the dataset version together.

준비 확인용 실행이 성공해도 학습이 끝난 것은 아닙니다. 갱신된 가중치와 평가 결과가 어디에 남았는지 확인하세요.

A smoke test can pass without training. Locate the updated weights and evaluation result before marking the run complete.

<a id="practice"></a>

**선택 과제 / Optional exercise**　심화 / Advanced

실행 가능한 옵션과 구현할 옵션을 구분해 최소 재현 절차를 작성한다.

Separate implemented flags from proposed ones and outline a reproducible run.

[과제 자료 / Exercise material](training-contract.md) · [원리 더 읽기 / Further reading](learning-path.md) · [관련 글 / Related · Kubeflow](../README.md#read)

<!-- reading:end -->

---

[전체 지도](../../../STUDY_GUIDE.md) › [MLOps](../../README.md) › [Kubeflow](../README.md) › GPT-2 × Kubeflow

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

[Kubeflow 기본 코스](../README.md) · [상세 커리큘럼](curriculum.md) · [학습 실행 계약](training-contract.md)

**가능합니다. 모델 구현은 직접 하고, Kubeflow로 학습 작업·데이터/체크포인트·실험·평가·서빙을 관리하는 과정**입니다. 기존 [GPT from Scratch — The Hard Way](https://github.com/oct28-yjkim/gpt-from-scratch)의 Lab 00–14를 모델 구현 축으로, 이 디렉터리를 Kubernetes 실행 축으로 사용합니다. 같은 모델 구현을 두 저장소에 복제하지 않습니다.

확인한 기존 저장소 commit은 `1075f824c5cf7fa46f2bac7008d0e476fea0b014`입니다. **현재 `train_gpt.py`는 Lab 00 재현성 골격이며, 학습 가능한 GPT-2 완성 구현이 아닙니다.** 아래 smoke 성공은 seed/config fingerprint를 확인한 것이고 사전학습 성공이 아닙니다. 모델·학습 loop는 커리큘럼을 따라 학습자가 구현합니다.

## 목표를 세 단계로 나누기

직접 구현한 모델의 **실제 tiny 학습 예제·HF weight 변환/logits 검산·vLLM 서빙**은 [GPT-2 추론 연결 코스](../../../ai-inference/vllm/gpt2/README.md)에서 이어갑니다. [llm-d 배포](../../../ai-inference/llm-d/gpt2.md)는 같은 export를 GPU Kubernetes에 올려 요청 라우팅·교체·복구를 실습합니다. 이 문서의 기존 smoke Job은 여전히 학습 코드가 아닙니다.

| 수준 | 만드는 것 | 환경과 완료 범위 |
| --- | --- | --- |
| Tiny GPT from scratch | byte/char tokenizer, 직접 causal attention·Transformer, 무작위 초기화 학습 | WSL2/Vagrant CPU, 짧은 문맥·2 layer·작은 batch; 수학/학습/저장/재개 검증 |
| GPT-2 124M 호환 구현 | 12 layer·12 head·768 dim·1024 context·50257 vocab, weight tying | 먼저 작은 smoke 설정, 이후 별도 GPU; 구조/parameter/logits 호환 검증 |
| GPT-2 규모 사전학습 | 새로운 데이터로 무작위 초기화부터 긴 학습, 평가·모델 카드 | 별도 GPU 자원·스토리지·데이터 사용 조건·토큰 예산을 정한 선택 프로젝트 |

**GPT-2 구조를 만든 것, 124M을 잠깐 학습한 것, 원 논문 수준의 품질을 재현한 것은 서로 다릅니다.** 기존 pretrained weight를 읽는 Lab 09는 호환성 비교용입니다. from-scratch 사전학습 Run은 pretrained weight를 가져오지 않고 seed부터 새로 초기화합니다. SFT·채팅 모델·RAG·agent는 사전학습 본편 이후의 선택 확장입니다.

## 어떤 Kubeflow 기능과 연결하나

- Workspaces: 코드 작성, 작은 tensor·attention mask·gradient 확인.
- Pipelines: 데이터 검증 → tokenization → training → evaluation → 등록 판단의 DAG, 입력 hash와 artifact 계보.
- Trainer: 실제 분산 training runtime과 TrainJob, process/rank·GPU 자원 관리. 처음에는 일반 CPU Job으로 계약을 검증합니다.
- Katib: 작은 모델에서 learning rate·weight decay를 제한된 Trial로 비교. 큰 모델의 무제한 탐색은 하지 않습니다.
- Hub: dataset/tokenizer/config/code와 checkpoint version의 metadata 연결. 실제 weight는 object storage/PVC에 둡니다.
- KServe: 구현한 tokenizer·GPT·generation API를 custom predictor로 패키징. GPT-2라는 이름만으로 임의의 serving runtime이 지원하는 것은 아닙니다.

기본 8회 LAB 03·04·06을 마치면 이 확장을 시작할 수 있습니다. 권장 학습 예산은 **10~12주, 주 6~8시간**이며 모델 구현 숙련도에 따라 늘어납니다. 대규모 학습의 GPU 실행 시간은 이 예산과 별도입니다.

## 지금 바로 실행 가능한 CPU smoke

아래는 **선택한 WSL2 또는 Vagrant Ubuntu Bash**입니다. 기본 LAB과 같은 `LAB_ROOT`, `PATH`, `KUBECONFIG`를 사용합니다. 새 checkout을 만들며 기존 로컬 구현을 덮어쓰지 않습니다. 먼저 모델을 WSL2 Python/PyTorch에서 검증하고 컨테이너로 옮기는 환경 선택 이유는 [비교 문서](../environment-choice.md)에 있습니다.

```bash
cd "$HOME"
git clone https://github.com/oct28-yjkim/gpt-from-scratch.git gpt-kubeflow-lab
cd gpt-kubeflow-lab
git checkout 1075f824c5cf7fa46f2bac7008d0e476fea0b014
python3 train_gpt.py --smoke
docker build -f "$LAB_ROOT/llm/Dockerfile.smoke" --build-arg SOURCE_REVISION="$(git rev-parse HEAD)" -t gpt-scratch-lab:smoke .
kind load docker-image gpt-scratch-lab:smoke --name kubeflow
kubectl apply -f "$LAB_ROOT/llm/job-smoke.yaml"
kubectl -n kubeflow-user-example-com wait --for=condition=Complete job/gpt-scratch-smoke --timeout=180s
kubectl -n kubeflow-user-example-com logs job/gpt-scratch-smoke
```

image는 kind의 모든 node에 load해야 합니다. `imagePullPolicy: Never`는 registry에서 다른 이미지를 가져오지 않도록 하며, node에 없으면 ErrImageNeverPull로 실패합니다. 호스트 Docker Desktop의 image와 게스트 Docker/kind image는 별개입니다.

이어서 기존 KFP venv에서 실행 경로도 확인할 수 있습니다.

```bash
source "$HOME/kf-sdk/bin/activate"
cd "$LAB_ROOT"
python3 -m pip install kfp-kubernetes==2.18.0
python3 llm/pipeline_smoke.py
```

`runs/gpt-smoke-pipeline.yaml`을 UI에 업로드합니다. Run의 task 로그에서 fingerprint를 로컬 실행과 비교합니다. 캐시는 꺼져 있어 실제 컨테이너를 실행합니다. **이 Job/파이프라인에는 PyTorch·학습 데이터·학습된 weight가 없으며 loss를 출력하지 않습니다.** 이후 코스에서 학생이 구현한 trainer와 [학습 계약](training-contract.md)을 만족하는 image로 교체합니다.

정리: `kubectl -n kubeflow-user-example-com delete job gpt-scratch-smoke`. 같은 이름의 완료 Job을 apply해도 다시 실행되지 않으므로 로그 보존 후 삭제·재생성합니다. 모델 코드 변경 후에는 `smoke` 태그를 재사용하지 말고 commit 기반 새 image tag/digest로 버전을 남깁니다.

## GPU로 확장하는 시점

Vagrant에 GPU를 요청하는 YAML만 추가해서 GPU가 생기지는 않습니다. 별도 Linux GPU Kubernetes, 드라이버·container runtime·device plugin, `nvidia.com/gpu` allocatable과 실제 CUDA tensor 실행을 먼저 확인합니다. 목표 batch/context/precision에 맞춰 짧은 메모리·처리량 측정을 하고 토큰 예산으로 소요 시간을 추정합니다. 124M parameter 수만 보고 VRAM이나 완료 시간을 단정하지 않습니다.

기본 실습의 kind kubeconfig를 GPU 클러스터로 바꿔치기하지 않습니다. 별도 context/namespace·storage·image registry를 정하고, 그 환경에 맞게 설치와 실행 권한을 검증합니다. GPU·클라우드 생성과 유료 장기 Run은 이 코스 파일 작성만으로 실행하지 않습니다.
