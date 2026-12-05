# 추론 서빙과 GPU 관측

[전체 지도](../../STUDY_GUIDE.md) › [AI](../README.md) › 추론 서빙

학습된 모델을 **요청을 받는 서비스로 실행하고, 지연·처리량·GPU 자원을 관측**하는 영역입니다. AI Engineering 3계층 중 인프라 계층의 서빙·모니터링에 해당합니다.

| 코스 | 기간 | 첫 문서 | 선수·환경 |
| --- | --- | --- | --- |
| [vLLM 기본 코스](vllm/README.md) | 8회·약 20시간 | [학습 순서](vllm/learning-path.md) | [환경과 선수 조건](vllm/environment.md) |
| [llm-d 기본 코스](llm-d/README.md) | 8회·약 20시간 | [학습 순서](llm-d/learning-path.md) | [환경과 선수 조건](llm-d/environment.md) |
| [GPT-2 구현 → 추론 → 배포](vllm/gpt2/README.md) | 6회 | [학습 순서](vllm/gpt2/learning-path.md) | DL 기초 |
| [GPU 관측·모델 서빙/임베딩](gpu-observability/README.md) | 기본 LAB 12–18시간, 심화 28주·14모듈 | [학습 순서](gpu-observability/learning-path.md) | [00 환경과 선수 조건](gpu-observability/labs/00-prepare.md), 정상 동작하는 서빙 서버 |

공통 도구와 이수 경로: [서빙 공통](common/README.md)

## 권장 순서

DL 기초 → tiny GPT CPU 학습/export → vLLM GPU → llm-d CPU router → GPU backend → GPU 관측 L0–L4 → profiler/분산. GPU가 없으면 tiny GPT CPU 학습과 llm-d simulator 경로까지 진행할 수 있습니다.

## 다른 카테고리와의 연결

- 서빙 지연을 오류·사용자 영향과 함께 보려면 [관측·제품 분석](../../observability/README.md)의 Sentry
- 지표 수집·운영 진단 순서는 [운영 지도](../../operations/README.md)
- 모델 자체의 원리는 [모델 원리](../models/README.md), 학습 플랫폼은 [MLOps](../mlops/README.md)
