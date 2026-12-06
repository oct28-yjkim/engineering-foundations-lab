# Stanford CS336 — 언어 모델을 밑바닥부터

[전체 지도](../../STUDY_GUIDE.md) › [AI 모델 원리](../README.md) › CS336

> **처음이라면 [학습 순서](learning-path.md)부터 읽으세요.** 강의 14개를 같은 틀(쉬운 말 → 구조 → 흐름 → 기능 → LAB → 제약 → 문제 해결 → 확인 문제)로 정리했습니다.

Stanford **CS336 Language Modeling from Scratch (2026 봄, Percy Liang·Tatsunori Hashimoto)** 를 한국어로 다시 엮은 코스입니다. 토크나이저부터 트랜스포머, GPU 커널, 분산 학습, 스케일링 법칙, 데이터 파이프라인, 사후학습(SFT·RLHF·GRPO)까지 언어 모델을 만드는 전 과정을 직접 구현하며 배웁니다. 이 과목의 질문은 하나입니다. "정해진 계산·데이터 예산으로 가장 좋은 모델을 어떻게 만드나?"

- 원 강의: [강의 페이지](https://cs336.stanford.edu/), [YouTube 재생목록](https://www.youtube.com/watch?v=JuoVZkPBiKk&list=PLoROMvodv4rMqXOcazWaTUHhq-yembLCV), [강의 자료 리포](https://github.com/stanford-cs336/lectures)(고정 커밋 de53a9f).
- 정리 근거: 영상 자막이 아니라 **공식 강의 자료**(실행형 강의 코드 lecture_01·02·06·07·10·12·13·14·17, 슬라이드 PDF lecture_03·04·05·08·09·11·15·16)와 **과제 PDF 5개**를 읽고 작성했습니다. 영상에서만 나온 설명이나 질의응답은 빠져 있을 수 있습니다.
- LAB: 과제 A1~A5의 핵심 부품을 CPU 축소판으로 다시 구현해 모두 실측했습니다([LAB 안내](labs/README.md)). **비용 0원**. GPU로 원판을 돌리는 비용은 [비용 가이드](labs/README.md#gpu로-원판-과제-돌리기-비용-가이드)(전체 약 B200 65시간, $200~$590).
- 선수: 파이썬·PyTorch 기초, 행렬 곱·확률. 개념 위주로 먼저 보고 싶다면 [CME295](../cme295/README.md)가 더 가볍습니다.

## 강의

| 강의 | 주제 | 원 강의 | 핵심 키워드 | 과제 |
| --- | --- | --- | --- | --- |
| [01](lessons/01-overview-tokenization.md) | 개요와 토큰화 | L1 | 효율, 바이트·BPE, 사전 토큰화, 특수 토큰 | A1 |
| [02](lessons/02-resource-accounting.md) | 자원 계산 | L2 | 6ND, MFU, bf16·fp8·fp4, AdamW 메모리 | A1 |
| [03](lessons/03-architecture-hyperparameters.md) | 구조와 하이퍼파라미터 | L3 | pre-norm, RMSNorm, SwiGLU, RoPE, z-loss | A1 |
| [04](lessons/04-attention-alternatives-moe.md) | 어텐션 대안과 MoE | L4 | 선형 어텐션, Mamba-2, Gated DeltaNet, top-k 라우팅 | - |
| [05](lessons/05-gpus-tpus.md) | GPU와 TPU | L5 | SM·HBM, 루프라인, 웨이브 양자화, FlashAttention | A2 |
| [06](lessons/06-kernels-triton.md) | 커널과 Triton | L6 | 벤치마크·프로파일, 커널 합치기, torch.compile | A2 |
| [07](lessons/07-parallelism.md) | 병렬화 | L7·L8 | 집합 통신, DDP, ZeRO·FSDP, 텐서·파이프라인 | A2 |
| [08](lessons/08-scaling-laws.md) | 스케일링 법칙 | L9·L11 | 멱법칙, IsoFLOP, Chinchilla, muP, WSD | A3 |
| [09](lessons/09-inference.md) | 추론 | L10 | prefill·decode, KV 캐시, GQA·MLA, 추측 디코딩 | - |
| [10](lessons/10-evaluation.md) | 평가 | L12 | 퍼플렉서티, 벤치마크 종류, 오염, Elo | - |
| [11](lessons/11-data.md) | 데이터 | L13·L14 | Common Crawl, 필터링, MinHash·LSH, 혼합 | A4 |
| [12](lessons/12-sft-rlhf.md) | SFT와 RLHF | L15 | SFT 마스크, 보상 모델, PPO, DPO | A5 |
| [13](lessons/13-rlvr-grpo.md) | RLVR과 GRPO | L16 | 검증 가능한 보상, GRPO·Dr.GRPO·MaxRL, 길이 편향 | A5 |
| [14](lessons/14-multimodal.md) | 멀티모달 | L17 | CLIP·SigLIP, LLaVA, Qwen-VL, Chameleon | - |

초청 강연(L18, L19)은 공개 자료가 없어 다루지 않았습니다. [쉬운 용어 사전](glossary.md) · [LAB 안내](labs/README.md)

## 과제와 LAB

| 과제 | 원판에서 만드는 것 | 이 코스 LAB(CPU 실측) |
| --- | --- | --- |
| A1 basics | BPE, 트랜스포머, AdamW, 학습 루프, 생성 | BPE가 공식 정답과 병합 243개 일치, 0.85M 모델 학습(val 2.43) 후 동화 문장 생성 |
| A2 systems | 벤치마크, Triton FlashAttention-2, DDP, ZeRO-1 | Flash 순전파·역전파 오차 1e-15, DDP·ZeRO-1이 단일 학습과 1e-7 이내 일치 |
| A3 scaling | 학습 API로 스케일링 법칙 | 공식 IsoFLOP 데이터로 N_opt = 1.16·C^0.469, CPU 스윕 |
| A4 data | Common Crawl 필터링 + 학습 평가 | 추출·PII·Gopher·품질 점수·줄 중복·MinHash·LSH |
| A5 alignment | OLMo-2 1B GSM8K SFT·GRPO | 채점기, 이득 변형 비교, 장난감 GRPO 정답률 0.18 → 1.00 |

## 다른 코스와의 연결

- 개념을 더 가볍게 먼저: [CME295](../cme295/README.md)(같은 주제를 강의 8개로)
- 논문을 직접 재현: [LLM 논문 실험](../llm-paper-lab/README.md)
- 05·07강의 GPU·분산 학습을 클라우드에서: [분산 학습](../../ai-mlops/distributed-training/README.md), [GPU 용량 계획](../../ai-mlops/gpu-capacity-planning/README.md)
- 09강의 추론을 실제 엔진으로: [AI 추론](../../ai-inference/README.md)
- 수학이 부족하면: [수학 기초](../math/README.md)
