# MLOps — 학습 결과를 다시 만들 수 있을까?

[전체 지도](../STUDY_GUIDE.md) › MLOps

어제 만든 모델을 오늘 다시 학습시켰더니 결과가 달라졌습니다. 코드가 그대로여도 밤새 주문이 추가됐거나, 어제는 비어 있던 결제 상태가 바뀌었을 수 있습니다. 먼저 어떤 시점의 자료를 읽었는지부터 남겨야 비교가 가능합니다.

[ML 시스템 설계](ml-systems/learning-path.md)에서는 학습에 쓴 데이터부터 모델이 유독 자주 틀리는 문제까지 살펴봅니다. 학습을 여러 번 되풀이해야 한다면 [Kubeflow](kubeflow/learning-path.md)에서 실행 환경과 결과를 관리하는 방법을 익힐 수 있습니다. [AI 전체 지도](../ai-models/ai-overview.md)

| 코스 | 기간 | 첫 문서 | 선수·환경 |
| --- | --- | --- | --- |
| [ML 시스템 설계](ml-systems/README.md) | 16주·8모듈·192시간 | [학습 순서](ml-systems/learning-path.md) | [ML 논문 실험](../ai-models/ml-paper-lab/README.md) 기본 |
| [DL 시스템](dl-systems/README.md)<br>CMU 10-414 | 강의 14개, 약 6주·40시간 | [학습 순서](dl-systems/learning-path.md) | Python·numpy만, 비용 0원 |
| [Kubeflow 로컬 랩](kubeflow/README.md) | 8회·약 20시간 | [학습 순서](kubeflow/learning-path.md) | [환경과 선수 조건](kubeflow/environment-choice.md) |
| [GPT-2 from scratch × Kubeflow](kubeflow/llm/README.md) | Kubeflow 기본 이후 확장 | [학습 순서](kubeflow/llm/learning-path.md) | Kubeflow 로컬 랩, DL 기초 |
| [GPU 용량 계획](gpu-capacity-planning/README.md) | 강의 5개, 약 6시간 | [00 개요](gpu-capacity-planning/lessons/00-overview.md) | Python 3만, 비용 $0 |
| [분산 학습 인프라 (AWS)](distributed-training/README.md) | 강의 5개 + LAB, 약 15시간 | [00 개요](distributed-training/lessons/00-overview.md) | [환경과 비용](distributed-training/environment.md), Docker(무료) · 선택 GPU LAB |

<a id="mlpe"></a>

## 모델을 올렸는데 왜 어제와 같은 답이 나올까?

한 서버는 새 모델로 대답하고 다른 서버는 어제의 모델로 대답합니다. 두 요청이 모두 성공해도 사용자는 다른 결과를 받습니다. **한 번의 예측을 거꾸로 따라가 보세요.** 어느 서버가 어떤 모델과 입력값을 썼고, 그 모델을 무슨 근거로 배포했는지까지 설명할 수 있어야 합니다.

[CloudNet@의 머신러닝 플랫폼 엔지니어링 스터디](https://gasidaseo.notion.site/26-Machine-Learning-Platform-Engineering-Study-43d50aec5edf80dd921be02f4efc7afa)는 참여자들의 실습과 운영 경험을 모은 글입니다. 아래는 [교재 1~13장](https://www.manning.com/books/machine-learning-platform-engineering)과 기존 강의를 엮어 **이 저장소에서 제안하는 6주 순서**입니다. 관심 있는 질문부터 시작해도 됩니다.

| 주차 · 교재 | 먼저 던질 질문 | 직접 확인할 것 |
| --- | --- | --- |
| 1주 · 1~3장 · 기초 | 코드가 같으면 같은 모델이 만들어질까? | [실험 환경과 실행 이력](kubeflow/labs/README.md#pipeline-run)에서 코드 버전, 데이터와 난수 시드, 실행 번호를 구분합니다. 캐시를 썼다면 새로 학습한 단계만 표시합니다. |
| 2주 · 4~5장 · 기초 | 어제의 수요를 예측할 때 오늘 도착한 기록을 넣어도 될까? | [시점별 입력값](ml-systems/labs/README.md#feature-time)에서 시각 100에 보였던 값 1과 뒤늦게 들어온 값 99를 구분합니다. |
| 3주 · 6~7장 · 응용 | 모델 파일이 같아도 예측값이 다를 수 있을까? | [서울 자전거 사례](ml-systems/references.md#mlpe-cases)를 읽고 [서빙 검사](kubeflow/labs/README.md#serving-check)에서 입력 순서, 전처리, 모델 버전과 예측값을 대조합니다. |
| 4주 · 8~10장 · 응용 | 12건 중 11건을 맞힌 후보를 배포해도 될까? | [집단별 평가](ml-systems/labs/README.md#quality-gate)에서 후보를 거절한 이유를 찾고 [서버 두 대의 응답](ml-systems/labs/README.md#alias-rollout)으로 복구 여부를 확인합니다. |
| 5주 · 11장 · 응용 | 입력 분포가 달라지면 바로 재학습해야 할까? | [분포 변화와 정확도](ml-systems/labs/README.md#drift)를 따로 비교합니다. 정답 도착률과 오류가 집중된 집단을 확인하고, 어떤 입력이 판단을 바꿨는지 설명합니다. |
| 6주 · 12~13장 · 심화 | 챗봇이 기한을 맞혔는데도 배포를 보류하는 이유는? | [검색 증강 생성(RAG) 평가](../ai-agents/rag-evaluation/lessons/00-retrieval-and-answer.md#rag-results)에서 정답과 근거를 따로 채점하고, [프롬프트 변경 사례](ml-systems/references.md#mlpe-prompt)에서 실제 응답 버전을 추적합니다. |

**지금 시작하기**　클러스터가 없다면 [4주차의 5분 실험](ml-systems/labs/README.md#alias-rollout)부터 실행하세요. Python 3.10 이상만 필요합니다. 쿠버네티스에서 학습과 배포까지 하려면 [Kubeflow 환경](kubeflow/environment-choice.md)을 먼저 확인하세요. 두 실습은 모델이 다르므로 같은 요청을 같은 모델의 배포 전후에 비교합니다.

[참여자별 읽을거리와 프로젝트 선택](ml-systems/references.md#mlpe-cases) · [데이터부터 응답까지 도구의 역할](ml-systems/operations.md#mlpe-trace)

## 권장 순서

ML 시스템 설계는 ML 기초 이후 병행합니다. Kubeflow는 환경 선택 → CPU 기본 8회 → GPT-2 × Kubeflow 순서입니다. AWS GPU 인프라는 [GPU 용량 계획](gpu-capacity-planning/README.md)(무엇을 몇 장, 어떻게 살지) → [분산 학습 인프라](distributed-training/README.md)(Slurm·집합 통신·KubeRay) 순서입니다. 프레임워크 내부(자동미분·GPU 커널·메모리·병렬화 원리)를 먼저 이해하고 싶다면 [DL 시스템](dl-systems/README.md)을 GPU 용량 계획 앞에 둡니다.

## 다른 카테고리와의 연결

- 학습된 모델의 서빙은 [AI 추론](../ai-inference/README.md)
- 작업 실행 인프라는 [프로비저닝](../provisioning/README.md)의 Terraform·OpenStack
- 데이터 파이프라인은 [데이터 처리·Lakehouse](../data-processing/README.md)
