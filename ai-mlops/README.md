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

## 권장 순서

ML 시스템 설계는 ML 기초 이후 병행합니다. Kubeflow는 환경 선택 → CPU 기본 8회 → GPT-2 × Kubeflow 순서입니다. AWS GPU 인프라는 [GPU 용량 계획](gpu-capacity-planning/README.md)(무엇을 몇 장, 어떻게 살지) → [분산 학습 인프라](distributed-training/README.md)(Slurm·집합 통신·KubeRay) 순서입니다. 프레임워크 내부(자동미분·GPU 커널·메모리·병렬화 원리)를 먼저 이해하고 싶다면 [DL 시스템](dl-systems/README.md)을 GPU 용량 계획 앞에 둡니다.

## 다른 카테고리와의 연결

- 학습된 모델의 서빙은 [AI 추론](../ai-inference/README.md)
- 작업 실행 인프라는 [프로비저닝](../provisioning/README.md)의 Terraform·OpenStack
- 데이터 파이프라인은 [데이터 처리·Lakehouse](../data-processing/README.md)
