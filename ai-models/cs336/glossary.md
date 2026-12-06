# CS336 용어 사전 — 쉬운 말로

[코스 개요](README.md) · [학습 순서](learning-path.md)

강의별로 처음 나오는 용어를 한 줄 정의로 모았습니다. 비유와 자세한 설명은 각 강의의 "쉬운 말로 먼저" 표에 있습니다.

## 01 개요와 토큰화

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 토크나이저 | tokenizer | 문자열과 정수 id 열을 오가는 encode·decode 쌍 | [01](lessons/01-overview-tokenization.md) |
| 압축률 | compression ratio | 토큰 1개당 UTF-8 바이트 수. 클수록 시퀀스가 짧음 | [01](lessons/01-overview-tokenization.md) |
| BPE | Byte Pair Encoding | 바이트에서 시작해 가장 자주 붙어 나오는 쌍을 반복 병합 | [01](lessons/01-overview-tokenization.md) |
| 사전 토큰화 | pre-tokenization | 정규식으로 단어 경계를 먼저 자르고 그 안에서만 병합 | [01](lessons/01-overview-tokenization.md) |
| 특수 토큰 | special token | <code>&lt;&#124;endoftext&#124;&gt;</code>처럼 절대 쪼개지 않는 표지 | [01](lessons/01-overview-tokenization.md) |

## 02 자원 계산

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| FLOPs | floating-point operations | 부동소수점 연산 횟수. FLOP/s는 초당 속도 | [02](lessons/02-resource-accounting.md) |
| 6ND | 6 × parameters × tokens | 학습 FLOPs ≈ 6 x 파라미터 x 토큰(순전파 2 + 역전파 4) | [02](lessons/02-resource-accounting.md) |
| MFU | Model FLOPs Utilization | 실제 FLOP/s ÷ 사양 FLOP/s. 0.5 이상이면 좋음 | [02](lessons/02-resource-accounting.md) |
| bf16 | bfloat16 | 지수 8비트·가수 7비트. fp32와 범위가 같고 정밀도가 낮음 | [02](lessons/02-resource-accounting.md) |
| 혼합 정밀도 | mixed precision | 행렬곱은 bf16, 가중치 원본·옵티마이저 상태는 fp32 | [02](lessons/02-resource-accounting.md) |
| 활성값 체크포인팅 | activation checkpointing | 중간 결과를 버리고 역전파 때 재계산해 메모리 절약 | [02](lessons/02-resource-accounting.md) |

## 03 구조와 하이퍼파라미터

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 사전 정규화 | pre-norm | x + 블록(Norm(x)). 잔차 경로를 건드리지 않음 | [03](lessons/03-architecture-hyperparameters.md) |
| RMSNorm | Root Mean Square Normalization | 평균 빼기 없이 RMS로만 나누는 정규화 | [03](lessons/03-architecture-hyperparameters.md) |
| SwiGLU | Swish-Gated Linear Unit | (SiLU(xW1) ⊙ xW3)W2. 게이트 달린 FFN | [03](lessons/03-architecture-hyperparameters.md) |
| RoPE | Rotary Position Embedding | 쿼리·키를 위치 비례 각도로 회전해 상대 위치를 표현 | [03](lessons/03-architecture-hyperparameters.md) |
| z-loss | z-loss | 1e-4·(log Z)². softmax 정규화 상수의 표류 방지 | [03](lessons/03-architecture-hyperparameters.md) |
| QK-norm | query-key normalization | 쿼리·키를 정규화한 뒤 내적해 어텐션 로짓 폭발 방지 | [03](lessons/03-architecture-hyperparameters.md) |

## 04 어텐션 대안과 MoE

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 선형 어텐션 | linear attention | softmax를 빼고 Q(KᵀV)로 계산. 상태 크기가 길이와 무관 | [04](lessons/04-attention-alternatives-moe.md) |
| Mamba-2 | Mamba-2 | 선형 어텐션 상태에 입력 의존 감쇠 게이트를 곱한 형태 | [04](lessons/04-attention-alternatives-moe.md) |
| Gated DeltaNet | Gated DeltaNet | 게이트 + 현재 키 방향 내용을 지우고 쓰는 델타 규칙 | [04](lessons/04-attention-alternatives-moe.md) |
| 하이브리드 모델 | hybrid model | 선형 계열 층 여러 개마다 일반 어텐션 층 하나 | [04](lessons/04-attention-alternatives-moe.md) |
| 전문가 혼합(MoE) | Mixture of Experts | 전문가 FFN 여러 개 중 라우터가 고른 top-k만 계산 | [04](lessons/04-attention-alternatives-moe.md) |
| 부하 균형 손실 | load balancing loss | α·E·Σ f_i·P_i. 전문가 쏠림에 벌점 | [04](lessons/04-attention-alternatives-moe.md) |

## 05 GPU와 TPU

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| SM | Streaming Multiprocessor | GPU의 독립 실행 단위. 블록을 실행 | [05](lessons/05-gpus-tpus.md) |
| 워프 | warp | 같은 명령을 함께 실행하는 스레드 32개 | [05](lessons/05-gpus-tpus.md) |
| HBM / SRAM | High Bandwidth Memory / Static RAM | 크고 느린 전역 메모리 / 작고 빠른 SM 안 메모리 | [05](lessons/05-gpus-tpus.md) |
| 산술 강도 | arithmetic intensity | 읽고 쓴 바이트당 FLOPs | [05](lessons/05-gpus-tpus.md) |
| 루프라인 | roofline model | 성능 상한 = min(최대 FLOP/s, 대역폭 x 산술 강도) | [05](lessons/05-gpus-tpus.md) |
| 웨이브 양자화 | wave quantization | 타일 수가 SM 수를 살짝 넘어 마지막 웨이브가 비는 손해 | [05](lessons/05-gpus-tpus.md) |
| FlashAttention | FlashAttention | 타일링·온라인 softmax·재계산으로 T x T 행렬을 HBM에 쓰지 않는 어텐션 | [05](lessons/05-gpus-tpus.md) |

## 06 커널과 Triton

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 커널 | kernel | GPU에서 실행되는 함수 한 번의 단위 | [06](lessons/06-kernels-triton.md) |
| 커널 합치기 | kernel fusion | 여러 원소별 연산을 한 커널로 묶어 HBM 왕복 제거 | [06](lessons/06-kernels-triton.md) |
| 동기화 | torch.cuda.synchronize | 비동기 GPU 작업이 끝날 때까지 CPU가 기다림 | [06](lessons/06-kernels-triton.md) |
| Triton | OpenAI Triton | 블록 단위로 GPU 커널을 쓰는 파이썬 DSL | [06](lessons/06-kernels-triton.md) |
| torch.compile | torch.compile | 파이썬 코드를 추적해 합쳐진 커널을 자동 생성 | [06](lessons/06-kernels-triton.md) |

## 07 병렬화

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| all-reduce | all-reduce | 모든 rank의 값을 합쳐 모두에게 나눔 | [07](lessons/07-parallelism.md) |
| reduce-scatter / all-gather | reduce-scatter / all-gather | 합계를 조각내 나눔 / 조각을 모두 모음 | [07](lessons/07-parallelism.md) |
| DDP | Distributed Data Parallel | 모델 복제 + 배치 분할 + 기울기 all-reduce | [07](lessons/07-parallelism.md) |
| ZeRO 1·2·3 | Zero Redundancy Optimizer stage 1·2·3 | 옵티마이저 상태·기울기·가중치를 rank끼리 분할 | [07](lessons/07-parallelism.md) |
| FSDP | Fully Sharded Data Parallel | ZeRO-3의 PyTorch 구현 | [07](lessons/07-parallelism.md) |
| 텐서 병렬 | tensor parallelism | 행렬을 GPU에 나눠 곱함. 층마다 통신 | [07](lessons/07-parallelism.md) |
| 파이프라인 병렬 | pipeline parallelism | 층을 GPU에 나눠 마이크로배치를 흘림. 버블 (s−1)/m | [07](lessons/07-parallelism.md) |

## 08 스케일링 법칙

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 멱법칙 | power law | L = A·x^(−α) + E. 로그-로그 직선 | [08](lessons/08-scaling-laws.md) |
| 계산 최적 | compute-optimal | 예산 C 고정에서 손실 최소인 (N, D) | [08](lessons/08-scaling-laws.md) |
| IsoFLOP | IsoFLOP curve | C 고정, N을 바꿔 학습한 U자 곡선 | [08](lessons/08-scaling-laws.md) |
| Chinchilla 비율 | Chinchilla ratio (≈20 tokens per parameter) | 파라미터당 약 20토큰 | [08](lessons/08-scaling-laws.md) |
| muP | Maximal Update Parametrization | 폭에 따라 초기화·학습률을 스케일해 하이퍼파라미터를 이전 | [08](lessons/08-scaling-laws.md) |
| WSD | Warmup-Stable-Decay schedule | 워밍업-일정-감소 학습률 스케줄 | [08](lessons/08-scaling-laws.md) |

## 09 추론

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| prefill / decode | prefill / decode | 프롬프트 병렬 처리(계산 병목) / 한 토큰씩 생성(메모리 병목) | [09](lessons/09-inference.md) |
| KV 캐시 | KV cache | 지나간 토큰의 키·값 저장소 | [09](lessons/09-inference.md) |
| MLA | Multi-head Latent Attention | KV를 저차원 잠재 벡터로 압축(DeepSeek) | [09](lessons/09-inference.md) |
| 추측 디코딩 | speculative decoding | 작은 모델이 제안, 큰 모델이 한 번에 검증. 분포 보존 | [09](lessons/09-inference.md) |
| 연속 배칭 | continuous batching | 끝난 요청 자리에 즉시 새 요청 투입 | [09](lessons/09-inference.md) |
| PagedAttention | PagedAttention | KV 캐시를 고정 크기 블록으로 관리 | [09](lessons/09-inference.md) |

## 10 평가

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 퍼플렉서티 | perplexity | exp(평균 교차 엔트로피) | [10](lessons/10-evaluation.md) |
| 오염 | contamination | 평가 문항이 학습 데이터에 섞임 | [10](lessons/10-evaluation.md) |
| 타당성 | validity | 점수가 원하는 능력을 반영하는 정도 | [10](lessons/10-evaluation.md) |
| Bradley-Terry / Elo | Bradley-Terry model / Elo rating | 쌍대 승패에서 점수를 추정하는 모델 | [10](lessons/10-evaluation.md) |
| LLM 판사 | LLM-as-a-judge | 강한 LLM이 답을 채점·비교 | [10](lessons/10-evaluation.md) |

## 11 데이터

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Common Crawl | Common Crawl | 공개 월별 웹 크롤(WARC·WET) | [11](lessons/11-data.md) |
| Gopher 규칙 | Gopher rules | 단어 수·평균 길이·말줄임·알파벳 비율 필터 | [11](lessons/11-data.md) |
| 품질 분류기 | quality classifier | 좋은 글과 웹을 구분하는 모델(fastText, DCLM) | [11](lessons/11-data.md) |
| MinHash | MinHash | 해시 최솟값 서명으로 Jaccard 유사도 추정 | [11](lessons/11-data.md) |
| LSH | Locality-Sensitive Hashing | 서명을 밴드로 나눠 후보 쌍만 비교 | [11](lessons/11-data.md) |
| 데이터 혼합 | data mixture | 원천별 비율. 고품질은 반복, 웹은 1회 미만 | [11](lessons/11-data.md) |

## 12 SFT와 RLHF

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 지도 미세 조정(SFT) | Supervised Fine-Tuning | (지시, 응답) 쌍으로 응답 토큰만 학습 | [12](lessons/12-sft-rlhf.md) |
| 중간학습 | mid-training | 사전학습 감쇠 구간에 고품질·지시 데이터를 섞음 | [12](lessons/12-sft-rlhf.md) |
| 보상 모델 | reward model | 선호 쌍에 Bradley-Terry 손실로 학습한 점수 함수 | [12](lessons/12-sft-rlhf.md) |
| PPO | Proximal Policy Optimization | 클리핑된 정책 경사 + KL 벌점 | [12](lessons/12-sft-rlhf.md) |
| DPO | Direct Preference Optimization | 보상 모델 없이 선호 쌍 분류 손실로 정책 학습 | [12](lessons/12-sft-rlhf.md) |
| 과최적화 | over-optimization | 보상 점수는 오르는데 실제 품질은 떨어짐 | [12](lessons/12-sft-rlhf.md) |

## 13 RLVR과 GRPO

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| RLVR | Reinforcement Learning with Verifiable Rewards | 규칙 기반 검증기를 보상으로 쓰는 RL | [13](lessons/13-rlvr-grpo.md) |
| 이점 | advantage | 보상 − 기준선 | [13](lessons/13-rlvr-grpo.md) |
| GRPO | Group Relative Policy Optimization | 문제당 G개 샘플의 그룹 평균·표준편차로 이득을 정규화 | [13](lessons/13-rlvr-grpo.md) |
| Dr.GRPO | Dr. GRPO (GRPO Done Right) | 표준편차·길이 정규화를 빼 편향 제거 | [13](lessons/13-rlvr-grpo.md) |
| MaxRL | MaxRL | 그룹 평균(정답률)으로 나눠 어려운 문제의 정답을 크게 가중 | [13](lessons/13-rlvr-grpo.md) |
| 난이도 필터 | difficulty filter | 전부 정답·전부 오답 문제 제외 | [13](lessons/13-rlvr-grpo.md) |

## 14 멀티모달

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| CLIP | Contrastive Language-Image Pre-training | 이미지-캡션 대조 학습(softmax) | [14](lessons/14-multimodal.md) |
| SigLIP | Sigmoid Loss for Language-Image Pre-training | 쌍마다 sigmoid 이진 손실 | [14](lessons/14-multimodal.md) |
| ViT 패치 | Vision Transformer patch | 14x14 픽셀 패치 하나 = 토큰 하나 | [14](lessons/14-multimodal.md) |
| LLaVA | Large Language and Vision Assistant | 비전 인코더 + 투영 + LLM, 2단계 학습 | [14](lessons/14-multimodal.md) |
| 동적 해상도 | dynamic resolution | 원래 비율·크기로 패치화(Qwen2-VL) | [14](lessons/14-multimodal.md) |
| M-RoPE | Multimodal Rotary Position Embedding | 시간·세로·가로 3축으로 나눈 RoPE | [14](lessons/14-multimodal.md) |
| 초기 융합 | early fusion | 이미지를 이산 토큰으로 텍스트와 한 시퀀스에서 학습(Chameleon) | [14](lessons/14-multimodal.md) |
