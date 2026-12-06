# CME295 용어 사전 — 쉬운 말로

[코스 개요](README.md) · [학습 순서](learning-path.md)

강의별로 처음 나오는 용어를 모았습니다. 각 강의 문서의 "쉬운 말로 먼저" 표보다 짧게, 한 줄 정의만 둡니다.

## 01 트랜스포머

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 토큰 | token | 모델이 읽는 최소 단위(단어 조각). 영어는 대략 단어의 3/4 | [01](lessons/01-transformers.md) |
| BPE | Byte Pair Encoding | 가장 자주 붙어 나오는 쌍을 반복해 합치며 어휘를 만드는 토큰화 | [01](lessons/01-transformers.md) |
| 임베딩 | embedding | 토큰을 의미가 비슷하면 가까운 벡터로 바꾼 것 | [01](lessons/01-transformers.md) |
| RNN | Recurrent Neural Network | 은닉 상태 하나로 과거를 요약하며 한 토큰씩 처리. 먼 과거를 잊기 쉬움 | [01](lessons/01-transformers.md) |
| 셀프 어텐션 | self-attention | 각 토큰이 Query로 모든 토큰의 Key를 비교해 Value를 가중합 | [01](lessons/01-transformers.md) |
| 멀티헤드 어텐션 | multi-head attention | 어텐션을 여러 개 병렬로 돌려 다른 관계를 동시에 봄 | [01](lessons/01-transformers.md) |
| 인과 마스크 | causal mask | 디코더에서 미래 토큰을 못 보게 가림 | [01](lessons/01-transformers.md) |
| 인코더-디코더 | encoder-decoder | 입력을 이해하는 쪽과 출력을 생성하는 쪽으로 나눈 원조 구조 | [01](lessons/01-transformers.md) |

## 02 대규모 언어 모델

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| BERT | Bidirectional Encoder Representations from Transformers | 인코더 전용, 마스크 단어 맞히기로 표현 학습 | [02](lessons/02-large-language-models.md) |
| GPT | Generative Pre-trained Transformer | 디코더 전용, 다음 토큰 예측으로 생성 | [02](lessons/02-large-language-models.md) |
| 스케일링 법칙 | scaling laws | 파라미터·데이터·연산을 늘리면 손실이 예측 가능하게 줄어든다는 경험 법칙 | [02](lessons/02-large-language-models.md) |
| Chinchilla | Chinchilla (DeepMind 2022 compute-optimal model) | 연산 예산이 정해지면 파라미터당 약 20토큰이 효율적이라는 결과 | [02](lessons/02-large-language-models.md) |
| 전문가 혼합(MoE) | Mixture of Experts | 전문가 여러 개 중 라우터가 고른 일부만 계산 | [02](lessons/02-large-language-models.md) |
| RoPE | Rotary Position Embedding | Query·Key를 위치만큼 회전시켜 내적에 상대 위치만 남기는 위치 인코딩 | [02](lessons/02-large-language-models.md) |
| GQA | Grouped-Query Attention | 여러 Query 헤드가 Key·Value 헤드를 공유해 KV 캐시를 줄임 | [02](lessons/02-large-language-models.md) |
| 온도·top-p | temperature · nucleus sampling | 확률 분포를 날카롭게/평평하게, 누적 확률 p 안에서만 샘플링 | [02](lessons/02-large-language-models.md) |

## 03 LLM 학습

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 사전학습 | pre-training | 대량 텍스트로 다음 토큰 예측 | [03](lessons/03-llm-training.md) |
| 교사 강요(teacher forcing) | teacher forcing | 다음 입력에 모델 예측 대신 정답 토큰을 넣어 병렬 학습 | [03](lessons/03-llm-training.md) |
| 퍼플렉서티 | perplexity | exp(평균 교차 엔트로피). 평균적으로 몇 개 후보 중 고민하는가 | [03](lessons/03-llm-training.md) |
| 지도 미세 조정(SFT) | Supervised Fine-Tuning | 지시-응답 쌍으로 응답 토큰에만 손실을 주는 미세조정 | [03](lessons/03-llm-training.md) |
| LoRA | Low-Rank Adaptation | 원래 가중치를 고정하고 저랭크 행렬 BA만 학습 | [03](lessons/03-llm-training.md) |
| 보상 모델 | reward model | 사람 선호 쌍(Bradley-Terry)으로 학습한 점수 모델 | [03](lessons/03-llm-training.md) |
| RLHF | Reinforcement Learning from Human Feedback | 보상 모델 점수를 올리도록 RL, KL로 원래 모델 근처 유지 | [03](lessons/03-llm-training.md) |
| DPO | Direct Preference Optimization | 보상 모델 없이 선호 쌍으로 직접 정책을 학습 | [03](lessons/03-llm-training.md) |

## 04 LLM과 강화학습

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 정책 | policy | 프롬프트가 주어졌을 때 응답을 내는 확률 분포(곧 LLM) | [04](lessons/04-rl-with-llms.md) |
| 정책 경사 | policy gradient | 보상 × log 확률의 기울기로 보상 기대값을 올림 | [04](lessons/04-rl-with-llms.md) |
| 기준선 | baseline | 보상에서 빼도 기대 기울기는 그대로, 분산만 줄이는 값 | [04](lessons/04-rl-with-llms.md) |
| 이득 | advantage | 보상 − 기준선. 평균보다 얼마나 나은가 | [04](lessons/04-rl-with-llms.md) |
| PPO 클리핑 | PPO clipping (Proximal Policy Optimization) | 새/옛 정책 확률 비를 1±ε 안으로 잘라 너무 멀리 가지 않게 | [04](lessons/04-rl-with-llms.md) |
| GRPO | Group Relative Policy Optimization | 같은 프롬프트 응답 그룹의 평균·표준편차로 이득을 계산, 가치 모델 불필요 | [04](lessons/04-rl-with-llms.md) |
| KL 발산 | KL divergence | 두 분포의 차이. 정 KL은 넓게 덮고 역 KL은 한 봉우리에 집중 | [04](lessons/04-rl-with-llms.md) |
| 온폴리시 증류 | on-policy distillation | 학생이 만든 응답을 교사가 토큰마다 평가(역 KL) | [04](lessons/04-rl-with-llms.md) |

## 05 LLM 시스템

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| HBM·SRAM | High Bandwidth Memory · Static RAM | GPU의 크고 느린 메모리 / 작고 빠른 칩 내부 메모리 | [05](lessons/05-llm-systems.md) |
| FlashAttention | FlashAttention | 어텐션을 타일로 나눠 SRAM 안에서 계산, 큰 행렬을 HBM에 안 씀 | [05](lessons/05-llm-systems.md) |
| 온라인 softmax | online softmax | 최댓값·합을 갱신하며 블록 단위로 정확한 softmax 계산 | [05](lessons/05-llm-systems.md) |
| 데이터·텐서·파이프라인 병렬 | data · tensor · pipeline parallelism | 배치를, 행렬을, 층을 GPU끼리 나눔 | [05](lessons/05-llm-systems.md) |
| 루프라인 | roofline model | 산술 강도(FLOP/byte)로 연산 병목인지 메모리 병목인지 판정 | [05](lessons/05-llm-systems.md) |
| KV 캐시 | KV cache | 이전 토큰의 Key·Value를 저장해 decode 때 재계산 생략 | [05](lessons/05-llm-systems.md) |
| MLA | Multi-head Latent Attention | Key·Value를 작은 잠재 벡터로 압축해 캐시 | [05](lessons/05-llm-systems.md) |
| 추측 디코딩 | speculative decoding | 작은 모델이 초안 여러 토큰, 큰 모델이 한 번에 검증 | [05](lessons/05-llm-systems.md) |

## 06 AI 에이전트

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 검색 증강 생성(RAG) | Retrieval-Augmented Generation | 관련 문서를 검색해 프롬프트에 넣고 답하게 함 | [06](lessons/06-ai-agents.md) |
| 바이-인코더·크로스-인코더 | bi-encoder · cross-encoder | 따로 임베딩해 비교(빠름) / 함께 넣어 점수(정확) | [06](lessons/06-ai-agents.md) |
| BM25 | Okapi BM25 | 단어 일치 기반 검색 점수 | [06](lessons/06-ai-agents.md) |
| NDCG@k | Normalized Discounted Cumulative Gain at k | 정답이 위에 있을수록 높은 순위 품질 지표 | [06](lessons/06-ai-agents.md) |
| 도구 호출 | tool calling | LLM이 함수·인자를 예측하고 시스템이 실행 | [06](lessons/06-ai-agents.md) |
| MCP | Model Context Protocol | 도구를 한 번 구현해 여러 LLM 앱에 붙이는 규격 | [06](lessons/06-ai-agents.md) |
| ReAct | Reasoning + Acting | 관찰 → 계획 → 행동 루프 | [06](lessons/06-ai-agents.md) |
| 하네스 | harness | 모델 바깥의 도구·프롬프트·압축·메모리 전체 | [06](lessons/06-ai-agents.md) |

## 07 LLM 평가

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Cohen's kappa | Cohen's kappa | 우연 일치를 뺀 평가자 간 일치도 | [07](lessons/07-llm-evaluation.md) |
| pass@k | pass@k | k번 중 한 번이라도 맞힐 확률. 비편향 추정 1 − C(n−c,k)/C(n,k) | [07](lessons/07-llm-evaluation.md) |
| consensus@k | consensus@k (majority vote) | k번 풀어 다수결 | [07](lessons/07-llm-evaluation.md) |
| BLEU·ROUGE | BLEU · ROUGE | 참조 답과 n-gram 겹침 지표 | [07](lessons/07-llm-evaluation.md) |
| LLM 판사 | LLM-as-a-judge | 다른 LLM이 기준에 따라 이유와 점수를 내는 평가 | [07](lessons/07-llm-evaluation.md) |
| 위치·장황함·자기 선호 편향 | position · verbosity · self-preference bias | 판사 LLM이 순서·길이·자기 모델에 끌리는 경향 | [07](lessons/07-llm-evaluation.md) |
| 벤치마크 과적합(benchmaxxing) | benchmaxxing | 벤치마크 점수만 최적화하는 것 | [07](lessons/07-llm-evaluation.md) |
| Goodhart의 법칙 | Goodhart's law | 지표가 목표가 되면 좋은 지표가 아니게 됨 | [07](lessons/07-llm-evaluation.md) |

## 08 디퓨전 LLM

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 자기회귀 | autoregressive | 한 토큰씩 앞에서부터 생성 | [08](lessons/08-diffusion-llms.md) |
| 마스크드 디퓨전 | masked diffusion | 전부 [MASK]에서 시작해 단계마다 일부 토큰을 드러냄 | [08](lessons/08-diffusion-llms.md) |
| 흡수 상태 | absorbing state | 한 번 MASK가 되면 계속 MASK | [08](lessons/08-diffusion-llms.md) |
| 노이즈 스케줄 α_t | noise schedule | 시각 t까지 가려지지 않고 남을 확률 | [08](lessons/08-diffusion-llms.md) |
| ELBO | Evidence Lower Bound | Jensen 부등식으로 얻은 로그 우도 하한 | [08](lessons/08-diffusion-llms.md) |
| 리마스킹 | remasking | 확정한 토큰 중 일부를 다시 가려 재예측 | [08](lessons/08-diffusion-llms.md) |
| 블록 디퓨전 | block diffusion | 블록 안은 양방향, 블록 사이는 인과적으로 캐시 | [08](lessons/08-diffusion-llms.md) |
| 단계 증류 | step distillation | 여러 단계 결과를 적은 단계로 맞히도록 학습 | [08](lessons/08-diffusion-llms.md) |
