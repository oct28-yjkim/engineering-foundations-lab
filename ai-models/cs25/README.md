# Stanford CS25 V6 — 트랜스포머 연구 최전선 강연

[전체 지도](../../STUDY_GUIDE.md) › [AI 모델 원리](../README.md) › CS25

> **처음이라면 [학습 순서](learning-path.md)부터 읽으세요.** 강연 9편을 같은 틀(쉬운 말 → 구조 → 흐름 → 기능 → LAB → 제약 → 리포 코스 연결 → 확인 문제)로 정리했습니다.

Stanford **CS25 Transformers United V6 (2026 봄, 목요일 세미나)** 의 외부 연사 강연을 한국어로 다시 엮은 가벼운 코스입니다. 과제 없는 세미나라 강연별 요약과 "이 저장소에서 어디로 이어지나" 연결표가 중심입니다. 트랜스포머 이후 구조(JEPA·SSM), 수천 GPU 학습, 사전학습 데이터 전략, 파라미터와 문맥의 일반화 차이, 과학 에이전트, 멀티모달, 프로덕션 서빙까지 연구 현장의 지금을 훑습니다.

- 원 강연: [CS25 공식 사이트](https://web.stanford.edu/class/cs25/)의 일정, YouTube 재생목록 [Stanford CS25 - Transformers United](https://www.youtube.com/playlist?list=PLoROMvodv4rNiJRchCzutFw5ItR_Z27CM). 강의마다 문서 상단에 원 영상 링크와 길이, 날짜, 연사를 적었습니다. 정리는 영상 영어 자막 전체를 읽고 작성했습니다.
- LAB: 표준 라이브러리만 쓰는 [cs25.py](labs/README.md) 한 파일(18개 명령). GPU·API 키·설치 없이 **비용 0원**입니다.
- 선수: [CME295 트랜스포머·LLM](../cme295/README.md) 수준(어텐션, KV 캐시, RLHF·GRPO). CS25는 기초 강의가 아니라 연구 발표라 CME295를 먼저 보는 것을 권합니다.

## 강의

| 강의 | 날짜 | 연사(소속) | 주제 | 핵심 키워드 |
| --- | --- | --- | --- | --- |
| [01](lessons/01-overview-of-transformers.md) | 04-02 | 강의 조교 | 트랜스포머 개요 | 데이터 질·커리큘럼·RAG 배분, 사후학습 지도, 환각 통합 정의, 남은 숙제 |
| [02](lessons/02-jepa-world-models.md) | 04-09 | Hazel Nam, Lucas Maes (Brown·Mila) | JEPA와 세계 모델 | 잠재 예측, 붕괴, Causal-JEPA 객체 마스킹, LeWorldModel·SIGReg |
| [03](lessons/03-ssm-vs-transformers.md) | 04-16 | Albert Gu (CMU·Cartesia) | SSM과 트랜스포머 | 자기회귀 상태, 선택성, 데이터베이스 vs 뇌, 하이브리드, H-Net |
| [04](lessons/04-ultra-scale-training.md) | 04-23 | Nouamane Tazi (Hugging Face) | 수천 GPU 학습 | DP·ZeRO·FSDP, TP·SP, PP 스케줄, CP, EP |
| [05](lessons/05-future-of-pretraining.md) | 04-30 | Shrimai Prabhumoye (Mistral, 전 NVIDIA) | 사전학습의 미래 | 2단계 혼합, 추론 데이터 앞당기기, RLP 정보 이득 보상 |
| [06](lessons/06-generalization-parameters-context.md) | 05-07 | Andrew Lampinen (Anthropic) | 파라미터와 문맥의 일반화 | 역전의 저주, 잠재 정보, 보강·검색·RL 다리 |
| [07](lessons/07-collaborative-ai-agents.md) | 05-14 | Vivek Natarajan (Google DeepMind) | 과학·의학 AI 에이전트 | Co-Scientist, 토론 토너먼트·Elo, 실험실 검증 |
| [08](lessons/08-native-multimodal.md) | 05-21 | Victoria Lin (Thinking Machines) | 네이티브 멀티모달 | 패치 토큰화, Chameleon, Transfusion, MoT |
| [09](lessons/09-serving-transformers.md) | 05-28 | Charles Frye (Modal) | 트랜스포머 서빙 | 워크로드·SLO, 엔진, 하드웨어, 배포, 관측, 추측 디코딩·양자화 |

[쉬운 용어 사전](glossary.md) · [LAB 안내](labs/README.md)

## 리포 코스 연결표

강연을 듣고 직접 손으로 해 보고 싶을 때 이 저장소에서 이어지는 곳입니다. 강의마다 더 자세한 연결표가 7절에 있습니다.

| 강연 | 이어지는 코스 | 무엇을 하나 |
| --- | --- | --- |
| 01 개요 | [CME295](../cme295/README.md), [AI 에이전트](../../ai-agents/README.md) | 어텐션·RLHF 기초, 에이전트 루프 |
| 02 JEPA | [DL 논문 실험](../dl-paper-lab/README.md) | 자기지도·대조 학습 논문 재현 |
| 03 SSM | [CME295 05 LLM 시스템](../cme295/lessons/05-llm-systems.md), [vLLM](../../ai-inference/vllm/README.md) | KV 캐시가 서빙 메모리를 정하는 방식 |
| 04 학습 확장 | [분산 학습 인프라](../../ai-mlops/distributed-training/README.md), [GPU 용량 계획](../../ai-mlops/gpu-capacity-planning/README.md) | Slurm 3노드 all-reduce, GPU 메모리·대수 계산 |
| 05 사전학습 | [LLM 논문 실험](../llm-paper-lab/README.md) | 데이터·스케일링 논문 재현 |
| 06 일반화 | [온톨로지](../../ai-agents/ontology/README.md), [Qdrant](../../search/qdrant/README.md) | 관계를 명시적으로 저장, 검색으로 문맥 공급 |
| 07 과학 에이전트 | [MCP](../../ai-agents/mcp/README.md), [LiteLLM](../../ai-inference/litellm/README.md) | 도구 연동, 여러 모델 라우팅·비용 관리 |
| 08 멀티모달 | [CME295 08 디퓨전 LLM](../cme295/lessons/08-diffusion-llms.md) | 디퓨전 원리 |
| 09 서빙 | [vLLM](../../ai-inference/vllm/README.md), [llm-d](../../ai-inference/llm-d/README.md), [GPU 관측](../../ai-inference/gpu-observability/README.md) | 엔진 실행, KV 인지 라우팅, GPU 지표 |

## 이 코스에서 하지 않는 것

- 강연에 나온 실제 모델(Mamba, LeWorldModel, Co-Scientist 등)을 학습·실행하지 않습니다. LAB은 현상을 숫자로 확인하는 장난감 모형입니다.
- 강연의 수치는 연사가 발표한 값을 옮긴 것이며 이 저장소에서 재현하지 않았습니다. 3강 뒤 후원사(MongoDB) 발표는 요약에서 제외했습니다.
