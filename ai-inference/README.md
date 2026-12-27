# AI 추론 — 서빙과 GPU 관측

[전체 지도](../STUDY_GUIDE.md) › AI 추론

[공용 AI 플랫폼 운영](ai-platform/README.md)에서 예비 모델 선택, 청구 이벤트 중복, 팀별 추적 기록을 검증합니다.

챗봇을 열고 질문을 보냅니다. 한참 기다리다가 첫 글자가 뜨고 나면 나머지는 금세 따라옵니다. 이럴 때 전체 답변을 만드는 시간만 재면 처음의 긴 기다림을 놓치기 쉽습니다. 모델이 요청을 받고 답을 내놓는 과정을 나눠 볼 이유입니다.

GPU가 없어도 [LiteLLM](litellm/learning-path.md)에서 모의 응답을 받아 보거나 [효율적 AI](efficient-ai/learning-path.md)에서 작은 모델에 질문을 하나씩 보낼 때와 여덟 개씩 보낼 때의 속도를 비교할 수 있습니다. 이미 모델을 실행 중이라면 [GPU 관측](gpu-observability/learning-path.md)에서 기다린 시간을 직접 재 보세요. [AI 전체 지도](../ai-models/ai-overview.md)

| 코스 | 기간 | 첫 문서 | 선수·환경 |
| --- | --- | --- | --- |
| [LiteLLM AI 게이트웨이](litellm/README.md) | 9강·약 20시간 | [학습 순서](litellm/learning-path.md) | [LAB 환경](litellm/labs/README.md): Docker만, API 키·GPU 불필요(무료) |
| [효율적 AI](efficient-ai/README.md)<br>MIT 6.5940 | 11강·약 32시간 | [학습 순서](efficient-ai/learning-path.md) | [LAB 안내](efficient-ai/labs/README.md): CPU + PyTorch만, GPU·API 키 불필요(무료) |
| [vLLM 기본 코스](vllm/README.md) | 8회·약 20시간 | [학습 순서](vllm/learning-path.md) | [환경과 선수 조건](vllm/environment.md) |
| [GPT-2 구현 → 추론 → 배포](vllm/gpt2/README.md) | 6회 | [학습 순서](vllm/gpt2/learning-path.md) | DL 기초 |
| [llm-d 기본 코스](llm-d/README.md) | 8회·약 20시간 | [학습 순서](llm-d/learning-path.md) | [환경과 선수 조건](llm-d/environment.md) |
| [GPU 관측·모델 서빙/임베딩](gpu-observability/README.md) | 기본 LAB 12–18시간, 심화 28주·14모듈 | [학습 순서](gpu-observability/learning-path.md) | [00 환경과 선수 조건](gpu-observability/labs/00-prepare.md), 정상 동작하는 서빙 서버 |
| [클라우드 GPU 서빙 (AWS)](cloud-gpu-serving/README.md) | 강의 4개 + LAB, 약 12시간 | [00 개요](cloud-gpu-serving/lessons/00-overview.md) | [환경과 비용](cloud-gpu-serving/environment.md), AWS 계정(EKS LAB 약 $16) 또는 로컬 무료 경로 |

공통 도구와 이수 경로: [서빙 공통](common/README.md)

## 권장 순서

DL 기초 → tiny GPT CPU 학습/export → vLLM GPU → llm-d CPU router → GPU backend → GPU 관측 L0–L4 → profiler/분산. 클라우드에 올릴 때는 [GPU 용량 계획](../ai-mlops/gpu-capacity-planning/README.md)으로 인스턴스·비용을 정한 뒤 [클라우드 GPU 서빙](cloud-gpu-serving/README.md)(EKS GPU 노드 → KEDA 오토스케일 → Dynamo KV 라우팅)으로 갑니다. GPU가 없으면 tiny GPT CPU 학습과 llm-d simulator 경로까지 진행할 수 있습니다. 프루닝·양자화·KV 캐시·StreamingLLM·분산 학습의 원리를 CPU에서 숫자로 먼저 확인하려면 [효율적 AI](efficient-ai/README.md)부터 봅니다. 여러 모델·공급자를 앱에 하나의 API로 내놓고 키·예산·fallback을 통제하려면 [LiteLLM](litellm/README.md)을 vLLM 앞에 둡니다(GPU 없이 가짜 공급자로 전 과정 실습 가능).

## 다른 카테고리와의 연결

- 서빙 지연을 오류·사용자 영향과 함께 보려면 [관측](../observability/README.md)의 Sentry
- 지표 수집·운영 진단 순서는 [장애 진단](../operations/README.md)
- 모델 자체의 원리는 [AI 모델 원리](../ai-models/README.md), 학습 플랫폼은 [MLOps](../ai-mlops/README.md)
