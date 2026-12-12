# AI 모델 원리 — 수학 기초와 논문 실험

[전체 지도](../STUDY_GUIDE.md) › AI 모델 원리

스팸을 걸러 주는 프로그램이 메일 20통 중 19통을 맞혔다고 합니다. 꽤 잘하는 것 같은데, 놓친 한 통이 유일한 스팸이라면 어떨까요? [머신러닝 첫 실험](ml-paper-lab/lessons/00-overview.md)에서 같은 결과를 두 가지 방법으로 채점해 봅니다.

수식이 낯설면 [수학 진단](math/diagnostic.md)에서 한 문제만 풀어 보고 해설을 펼쳐 보세요. 꼭 필요한 부분을 보충한 뒤 원래 문제로 돌아오면 됩니다. 모델을 실제 앱에서 사용하는 과정은 [AI 전체 지도](ai-overview.md)에서 고를 수 있습니다.

| 코스 | 기간 | 첫 문서 | 선수·환경 |
| --- | --- | --- | --- |
| [논문 학습 순서](roadmap.md) | 64주·768시간 (선택 기초 포함 68주) | [로드맵](roadmap.md) | [AI 선수 기초](math/four-week-plan.md) |
| [수학 기초](math/README.md) | 4주 기초 순환 + 진단·보충 | [4주 계획](math/four-week-plan.md) | — |
| [ML 논문 실험](ml-paper-lab/README.md) | 16주·8모듈, 핵심 논문 11편 | [학습 순서](ml-paper-lab/learning-path.md) | 수학 진단 통과 |
| [DL 논문 실험](dl-paper-lab/README.md) | 20주·10모듈, 핵심 논문 12편 | [학습 순서](dl-paper-lab/learning-path.md) | ML 논문 실험 |
| [트랜스포머와 LLM](cme295/README.md)<br>Stanford CME295 | 4주·강의 8개 (Stanford 2026 가을) | [학습 순서](cme295/learning-path.md) | 행렬·확률 기초 |
| [LLM 논문 실험](llm-paper-lab/README.md) | 28주·14모듈, 핵심 논문 20편 | [학습 순서](llm-paper-lab/learning-path.md) | DL 논문 실험 |
| [LLM 직접 구현](cs336/README.md)<br>Stanford CS336 | 7주·강의 14개 (Stanford 2026 봄), A1~A5 CPU 축소판 | [학습 순서](cs336/learning-path.md) | 파이썬·PyTorch, CME295 권장 |
| [트랜스포머 강연](cs25/README.md)<br>Stanford CS25 | 3주·강연 9개 (Stanford 2026 봄 V6) | [학습 순서](cs25/learning-path.md) | CME295 또는 트랜스포머 기초 |

ML·DL 공통 문서: [실행 환경](shared/environment.md) · [평가](shared/assessment.md) · [검증 기록](shared/validation.md)

## 권장 순서

[AI 선수 기초](math/four-week-plan.md) → ML → DL → LLM. LLM 전체 그림을 먼저 잡고 싶다면 [CME295](cme295/README.md)를 LLM 논문 실험 전에 봅니다. 토크나이저부터 GPU 커널·분산 학습·데이터·GRPO까지 직접 구현하며 깊게 가려면 CME295 다음에 [CS336](cs336/README.md)을 봅니다. 각 단계 진입 기준은 [로드맵](roadmap.md)에 있습니다.

## 다른 카테고리와의 연결

- 학습한 모델을 운영 파이프라인에 올리려면 [MLOps](../ai-mlops/README.md)
- 모델을 서빙하고 GPU를 관측하려면 [AI 추론](../ai-inference/README.md), 특히 [GPT-2 구현 → 추론 → 배포](../ai-inference/vllm/gpt2/README.md)
- LLM의 retrieval·평가 실험은 [검색](../search/README.md)의 OpenSearch·Qdrant와 연결됩니다
