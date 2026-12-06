# 모델 원리와 논문 실험

[전체 지도](../../STUDY_GUIDE.md) › [AI](../README.md) › 모델 원리

모델이 **어떻게 학습하고 왜 동작하는지**를 논문과 작은 CPU 실험으로 검산하는 영역입니다. AI Engineering 3계층 중 모델 개발 계층에 해당합니다. 선수 수학은 [AI 선수 기초](../math/four-week-plan.md)에서 보충합니다.

| 코스 | 기간 | 첫 문서 | 선수·환경 |
| --- | --- | --- | --- |
| [ML → DL → LLM 로드맵](roadmap.md) | 64주·768시간 (선택 기초 포함 68주) | [로드맵](roadmap.md) | [AI 선수 기초](../math/four-week-plan.md) |
| [ML 논문 실험](ml-paper-lab/README.md) | 16주·8모듈, 핵심 논문 11편 | [학습 순서](ml-paper-lab/learning-path.md) | 수학 진단 통과 |
| [DL 논문 실험](dl-paper-lab/README.md) | 20주·10모듈, 핵심 논문 12편 | [학습 순서](dl-paper-lab/learning-path.md) | ML 논문 실험 |
| [LLM 논문 실험](llm-paper-lab/README.md) | 28주·14모듈, 핵심 논문 20편 | [학습 순서](llm-paper-lab/learning-path.md) | DL 논문 실험 |

ML·DL 공통 문서: [실행 환경](paper-labs-environment.md) · [평가](paper-labs-assessment.md) · [검증 기록](paper-labs-validation.md)

## 권장 순서

[AI 선수 기초](../math/four-week-plan.md) → ML → DL → LLM. 각 단계 진입 기준은 [로드맵](roadmap.md)에 있습니다.

## 다른 카테고리와의 연결

- 학습한 모델을 운영 파이프라인에 올리려면 [MLOps](../mlops/README.md)
- 모델을 서빙하고 GPU를 관측하려면 [추론 서빙](../inference/README.md), 특히 [GPT-2 구현 → 추론 → 배포](../inference/vllm/gpt2/README.md)
- LLM의 retrieval·평가 실험은 [검색](../../search/README.md)의 OpenSearch·Qdrant와 연결됩니다
