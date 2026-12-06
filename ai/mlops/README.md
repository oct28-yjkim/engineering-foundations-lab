# MLOps: ML 시스템 설계와 학습 플랫폼

[전체 지도](../../STUDY_GUIDE.md) › [AI](../README.md) › MLOps

모델을 **데이터·학습·배포·모니터링이 이어진 시스템**으로 다루는 영역입니다. AI Engineering 3계층 중 인프라 계층의 데이터·컴퓨트 관리에 해당합니다.

| 코스 | 기간 | 첫 문서 | 선수·환경 |
| --- | --- | --- | --- |
| [ML 시스템 설계](ml-systems/README.md) | 16주·8모듈·192시간 | [학습 순서](ml-systems/learning-path.md) | [ML 논문 실험](../models/ml-paper-lab/README.md) 기본 |
| [Kubeflow 로컬 랩](kubeflow/README.md) | 8회·약 20시간 | [학습 순서](kubeflow/learning-path.md) | [환경과 선수 조건](kubeflow/environment-choice.md) |
| [GPT-2 from scratch × Kubeflow](kubeflow/llm/README.md) | Kubeflow 기본 이후 확장 | [학습 순서](kubeflow/llm/learning-path.md) | Kubeflow 로컬 랩, DL 기초 |

## 권장 순서

ML 시스템 설계는 ML 기초 이후 병행합니다. Kubeflow는 환경 선택 → CPU 기본 8회 → GPT-2 × Kubeflow 순서입니다.

## 다른 카테고리와의 연결

- 학습된 모델의 서빙은 [추론 서빙](../inference/README.md)
- 작업 실행 인프라는 [프로비저닝](../../provisioning/README.md)의 Terraform·OpenStack
- 데이터 파이프라인은 [데이터 처리·Lakehouse](../../data-processing/README.md)
