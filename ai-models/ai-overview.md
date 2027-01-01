# AI 전체 지도 — 4개 카테고리

[전체 지도](../STUDY_GUIDE.md) › [AI 모델 원리](README.md) › AI 전체 지도

새로 입고된 상품이 있는지 챗봇에 물어봤더니 어제의 재고를 답합니다. 먼저 [MCP](../ai-agents/mcp/learning-path.md)로 현재 재고를 읽을 수 있는지 살펴보세요. 조회한 수량은 맞는데 답변까지 너무 오래 걸린다면 [AI 추론](../ai-inference/README.md)에서 기다린 시간을 나눠 봅니다. 아래 네 분야는 지금 풀려는 문제에 따라 골라 읽을 수 있습니다.

## AI 카테고리

[AI 시스템 핵심 15선](../ai-agents/ai-engineering/ai-systems-15.md)은 이 네 분야를 가로지르는 읽기 자료입니다. 같은 반품 질문으로 [언어 모델의 생성 원리](../ai-agents/ai-engineering/ai-systems-15.md#ai06)와 [근거를 채점하는 방법](../ai-agents/ai-engineering/ai-systems-15.md#ai07)을 비교하세요.

[15 AI systems concepts](../ai-agents/ai-engineering/ai-systems-15.md) connects all four areas. Follow one returns question from [how a language model generates an answer](../ai-agents/ai-engineering/ai-systems-15.md#ai06) to [how to check its evidence](../ai-agents/ai-engineering/ai-systems-15.md#ai07).

[AI Engineering from Scratch 학습 지도](../ai-agents/ai-engineering/roadmap.md)에서 원본 20단계와 아래 네 분야를 연결해 볼 수 있습니다. [한국어 실습 9강](../ai-agents/ai-engineering/README.md) · [원문 542편 찾기](../ai-agents/ai-engineering/catalog.md)

AI 영역은 최상위 카테고리 4개로 나뉩니다. 선수 기초와 Chip Huyen의 [AI Engineering 3계층](https://newsletter.pragmaticengineer.com/p/the-ai-engineering-stack)(모델 개발 · 인프라 · 애플리케이션 개발)에 맞춰 나눕니다.

| 카테고리 | 계층 | 코스 |
| --- | --- | --- |
| [AI 모델 원리](README.md) | 선수 기초 + 모델 개발 | [수학 기초](math/README.md), [로드맵](roadmap.md), [ML](ml-paper-lab/README.md)·[DL](dl-paper-lab/README.md)·[LLM](llm-paper-lab/README.md) 논문 실험, [CME295 강의](cme295/README.md), [CS336 직접 구현](cs336/README.md), [CS25 연구 강연](cs25/README.md) |
| [MLOps](../ai-mlops/README.md) | 인프라: 데이터·학습 | [ML 시스템 설계](../ai-mlops/ml-systems/README.md), [Kubeflow](../ai-mlops/kubeflow/README.md), [GPT-2 × Kubeflow](../ai-mlops/kubeflow/llm/README.md), [GPU 용량 계획](../ai-mlops/gpu-capacity-planning/README.md), [분산 학습 인프라](../ai-mlops/distributed-training/README.md), [DL 시스템](../ai-mlops/dl-systems/README.md) |
| [AI 추론](../ai-inference/README.md) | 인프라: 서빙·관측 | [vLLM](../ai-inference/vllm/README.md), [llm-d](../ai-inference/llm-d/README.md), [LiteLLM](../ai-inference/litellm/README.md), [효율적 AI](../ai-inference/efficient-ai/learning-path.md), [GPT-2 구현→배포](../ai-inference/vllm/gpt2/README.md), [GPU 관측](../ai-inference/gpu-observability/README.md), [클라우드 GPU 서빙](../ai-inference/cloud-gpu-serving/README.md) |
| [AI 에이전트](../ai-agents/README.md) | 애플리케이션 개발 | [MCP](../ai-agents/mcp/README.md), [MCP Gateway & Registry](../ai-agents/mcp-gateway-registry/README.md), [온톨로지](../ai-agents/ontology/README.md), [RAG 평가](../ai-agents/rag-evaluation/README.md), [AI 엔지니어링 실습](../ai-agents/ai-engineering/README.md), [LLM Agent Engineering](../ai-agents/llm-agent-engineering/README.md) |

## 처음 시작하는 경로

처음부터 배우는 경로는 **[ML → DL → LLM 로드맵](roadmap.md)**입니다. 데이터 분할·일반화·선형/트리 모델에서 시작해 역전파·표현 학습·시퀀스와 attention을 거쳐 기존 LLM 과정으로 이어집니다. 수학이 부족하면 [선택 기초 4주](math/four-week-plan.md)를 먼저 사용합니다.

벡터·미분에서 막히면 [수학 진단·보충](math/README.md)으로 돌아갑니다. 12문항 진단, 단계별 풀이 강의, 무료 공식 강의/교재, 다른 숫자의 재검산과 수학 LAB 4개를 제공합니다. 4주는 빠른 순환 예산이며 부족한 영역은 추가 학습합니다.

| 단계 | 논문과 과정 | 제공 CPU 실험 |
| --- | --- | --- |
| [ML](ml-paper-lab/README.md) | 핵심 11편·16주·8모듈·강의 4개 | ridge·logistic 학습, stump bagging, PCA/k-means 4개 |
| [DL](dl-paper-lab/README.md) | 핵심 12편·20주·10모듈·강의 4개 | autodiff/MLP·optimizer·공유 필터·Elman RNN 4개 |
| [LLM](llm-paper-lab/README.md) | 핵심 20편·28주·14모듈·강의 7개 | attention·LoRA·DPO·KV·retrieval·evaluation 모형 6개 |

ML/DL에는 작은 모델의 실제 fitting/학습을 포함하며, LLM의 기존 수학 모형을 실제 Transformer 학습으로 부르지 않습니다. Transformer는 DL과 LLM에 같은 원전으로 다시 등장합니다. GPU 학습·서빙과 외부 API는 선택 확장이며 기본 실행에서 모델·데이터를 내려받거나 외부 요청을 보내지 않습니다. [실행 환경](shared/environment.md)·[평가](shared/assessment.md)·[새 ML/DL 검증 기록](shared/validation.md)을 확인합니다.

세 단계를 순차 이수하는 명목 예산은 **64주·768시간**, 선택 기초까지 포함하면 68주·816시간입니다. 원논문 전체 재현과 실제 업무 숙련은 별도 검증이 필요합니다. 기존 LLM을 이미 학습했다면 ML의 누출/평가 또는 DL의 gradient/sequence 진단으로 필요한 부분만 보충할 수 있습니다.

**[ML 시스템 설계](../ai-mlops/ml-systems/README.md)**는 ML 기초 이후 병행하는 선택 **16주·8모듈·192시간**입니다. Stanford CS329S의 공개 Winter 2022 자료를 참고해 문제 정의·데이터/feature·평가·serving·rollout·모니터링·재학습을 연결했습니다. [출처와 대응표](../ai-mlops/ml-systems/references.md)에서 원 강의와 우리의 독자 실습을 구분합니다. 수학 모형과 달리 이 LAB은 `--run` 때 짧게 로컬 HTTP 서비스를 실행하며 외부 서비스/클라우드는 연결하지 않습니다. 64주에 자동 합산하지 않습니다.

**[GPU 관측·모델 서빙/임베딩](../ai-inference/gpu-observability/README.md)**은 **28주·14모듈·336시간** 선택 트랙입니다. nvidia-smi·DCGM Exporter·Prometheus/Grafana에서 시작해 vLLM의 TTFT/KV, TEI의 batch/text 처리량, 메모리·profiler·분산·SLO·비용·진단/복구를 연결합니다. [기본 LAB 00–08](../ai-inference/gpu-observability/labs/README.md)은 12–18시간의 실행 경로입니다. [환경](../ai-inference/gpu-observability/labs/00-prepare.md) → [CUDA 부하](../ai-inference/gpu-observability/labs/02-cuda-load.md) → [임베딩](../ai-inference/gpu-observability/labs/03-embedding.md) → [HTTP 서빙](../ai-inference/gpu-observability/labs/04-serving.md) → [관측·복구](../ai-inference/gpu-observability/labs/05-metrics.md) 순서로 따라갑니다. 부하 생성기·관측 코드·대시보드를 제공하고 [실제 WSL 검증과 제약](../ai-inference/gpu-observability/validation.md)을 별도로 기록합니다. 기존 64주에 자동 합산하지 않습니다.

[MCP 심화 트랙](../ai-agents/mcp/README.md)은 별도의 **28주·14모듈·7강·336시간**입니다. Model Context Protocol의 명세·wire·SDK·앱 정책을 분리하고 tool/resource/prompt, stdio/HTTP, 인증·권한, cache·취소·재시도, 호환성·운영을 연결합니다. 기본은 실제 공식 SDK stdio와 [요청·오류·지연 진단](../ai-agents/mcp/operations.md)이며 원리 모형 4개는 선택 보조자료입니다. 모델/API 없이 실행하며 ML→DL→LLM 64주에 자동 합산하지 않습니다.

MCP의 기준은 protocol 2026-07-28, SDK 2.3.0입니다. 2025-11-25 handshake는 비교 과정이며 현재 stateless core와 섞지 않습니다. [버전 계약](../ai-agents/mcp/compatibility.md)과 [실험 검증 범위](../ai-agents/mcp/labs/validation.md)를 확인합니다.

## 주제별로 골라 읽는 AI 교재

[GeekNews의 AI 기술 서적 토론](https://news.hada.io/topic?id=38849)에서 소개된 자료 다섯 가지입니다. 지금 실습에서 막힌 부분에 맞춰 골라 보세요.

| 궁금한 점 | 교재와 실습 코드 | 먼저 해 볼 일 |
| --- | --- | --- |
| 수식이 어떻게 코드가 될까요? | [Alice’s Adventures in a Differentiable Wonderland](https://www.sscardapane.it/alice-book/) | 6장에서 손으로 구한 기울기와 자동미분 결과를 비교해 보세요. |
| 신경망의 출력은 어떻게 달라질까요? | [Understanding Deep Learning](https://udlbook.github.io/udlbook/) | 3장 노트북에서 활성화 함수를 바꾸고 그래프가 어떻게 달라지는지 살펴보세요. |
| 학습 도구가 대신 해 주는 일은 무엇일까요? | [Dive into Deep Learning](https://d2l.ai/) | 선형 회귀를 직접 구현한 코드와 라이브러리로 작성한 코드를 나란히 읽어 보세요. |
| 언어 모델은 문장을 어떻게 읽을까요? | [Build a Large Language Model (From Scratch)](https://github.com/rasbt/LLMs-from-scratch) | 2장 코드로 문장을 토큰으로 나눠 보세요. PyTorch가 낯설다면 부록 A부터 읽어도 좋습니다. |
| 문맥이 길어지면 메모리가 얼마나 더 필요할까요? | [How To Scale Your Model](https://jax-ml.github.io/scaling-book/) | 7장의 추론 예제에서 입력 토큰 수를 두 배로 늘려 KV 캐시 크기를 계산해 보세요. |

## 기존 기술과 연결할 질문

**[vLLM](../ai-inference/vllm/README.md) · [llm-d](../ai-inference/llm-d/README.md)**는 각각 **8회·약 20시간 기본 실습**입니다. vLLM은 설치·실제 completion/streaming·scheduler/KV·성능·오류/복구, llm-d는 전용 kind·실제 router+공식 simulator·pool/replica·prefix/load 선택·진단을 배웁니다. **[GPT-2 연결 6회](../ai-inference/vllm/gpt2/README.md)**에는 직접 causal attention 모델의 CPU 학습, HF weight 변환·logits parity, vLLM 서빙과 [llm-d 실모델 배포](../ai-inference/llm-d/gpt2.md)를 제공합니다. [공통 경로](../ai-inference/common/README.md)에서 GPU가 필요한 단계와 simulator/CPU 단계를 구분하고 [실제 검증](../ai-inference/common/validation.md)을 확인합니다.

**[Kubeflow 로컬 스터디 랩](../ai-mlops/kubeflow/README.md)**은 WSL2 + kind를 권장하고 Vagrant Ubuntu + kind도 선택할 수 있는 **8회·약 20시간** 과정입니다. Workspaces·Pipelines·Katib·KServe를 연결하며 설치 파일·작은 모델 학습 코드·장애/복구 절차와 [실제 검증 범위](../ai-mlops/kubeflow/validation.md)를 제공합니다. **[GPT-2 from scratch 확장](../ai-mlops/kubeflow/llm/README.md)**에서는 기존 GPT 구현 Lab 00–14와 연계해 데이터·직접 attention 구현·사전학습·checkpoint·평가·서빙을 배웁니다. 로컬 CPU tiny 검증과 별도 GPU의 124M 장기 학습을 구분하며 기존 64주에 자동 합산하지 않습니다.

| 기술 | AI 시스템에서의 실험 질문 |
| --- | --- |
| [PostgreSQL](../databases/postgresql/README.md) | 문서·평가 데이터·정답의 버전과 권한을 어떻게 일관되게 관리하는가? |
| [Kafka](../streaming/kafka/README.md) | 비동기 평가·인덱스 갱신의 재시도와 중복을 어떤 업무 ID로 검산하는가? |
| [ClickHouse](../databases/clickhouse/README.md) | 모델·prompt·dataset별 품질/비용/latency 비교에서 분모와 누락을 보존하는가? |
| [Sentry](../observability/sentry/README.md) | 요청 실패와 모델 오답을 구별하며 prompt·사용자 데이터가 telemetry로 새지 않는가? |
| [Supabase](../platforms/supabase/README.md) | 검색 전에 tenant 권한을 적용하며 RLS·Storage·API의 경계가 일치하는가? |
| [MCP](../ai-agents/mcp/README.md) | protocol 성공·모델의 도구 선택·업무 허가·실제 실행 결과를 분리하는가? |
| [Qdrant/OpenSearch](../search/README.md) | representation의 의미 품질과 검색 엔진의 필터·근사 탐색·운영 상태를 분리하는가? |
| [OpenBao/Vault](../secrets-management/README.md) | 모델에 비밀을 노출하지 않고 trusted tool 실행 경계에만 credential을 전달하는가? |

이 연결은 학습자가 선택할 통합 과제입니다. ML/DL/LLM CPU 논문 실험에 Docker·DB·모델 API·전체 플랫폼 구축을 필수로 요구하지 않습니다. 기존 GPT 구현이나 에이전트 런타임 학습에서 만든 코드를 가져오는 경우에도 입력·버전·평가 계약을 새로 기록합니다.
