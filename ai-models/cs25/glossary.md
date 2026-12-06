# CS25 용어 사전 — 쉬운 말로

[코스 개요](README.md) · [학습 순서](learning-path.md)

강연별로 처음 나오는 용어를 모았습니다. 각 강의 문서의 "쉬운 말로 먼저" 표보다 짧게, 한 줄 정의만 둡니다. 어텐션·KV 캐시·RLHF처럼 기본 용어는 [CME295 용어 사전](../cme295/glossary.md)에 있습니다.

## 01 트랜스포머 개요

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 자기지도 학습 | self-supervised learning | 입력 일부를 가리거나 망가뜨리고 원래 값을 복원하도록 학습. 라벨 불필요 | [01](lessons/01-overview-of-transformers.md) |
| 문맥 임베딩 | contextual embedding | 주변 단어에 따라 같은 단어도 다른 벡터가 되는 임베딩 | [01](lessons/01-overview-of-transformers.md) |
| CGLS | Curriculum-Guided Layer Scaling | 작은 모델·쉬운 데이터에서 시작해 층을 늘리며 어려운 데이터로 가는 커리큘럼 | [01](lessons/01-overview-of-transformers.md) |
| 과정 보상 | process reward | 최종 답뿐 아니라 추론 단계마다 주는 보상 | [01](lessons/01-overview-of-transformers.md) |
| 환각 | hallucination | 참조 세계·뷰·충돌 규칙 아래에서 거짓인 주장. 계획 오류와 구분 | [01](lessons/01-overview-of-transformers.md) |
| 모델 편집 | ROME | 특정 사실을 가중치 rank-1 수정으로 바꾸는 기법. 연관 사실로 전파 안 됨 | [01](lessons/01-overview-of-transformers.md) |
| 지속 학습 | continual learning | 배포 후 상호작용으로 가중치를 계속 갱신하는 학습 | [01](lessons/01-overview-of-transformers.md) |

## 02 JEPA와 세계 모델

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 세계 모델 | world model | f(상태, 행동) → 다음 상태를 예측하는 시뮬레이터 | [02](lessons/02-jepa-world-models.md) |
| JEPA | Joint-Embedding Predictive Architecture | 미래를 픽셀이 아니라 잠재 표현으로 예측하는 학습 틀(Joint-Embedding Predictive Architecture) | [02](lessons/02-jepa-world-models.md) |
| 표현 붕괴 | representation collapse | 인코더가 입력을 무시하고 상수를 내 예측 손실이 0이 되는 실패 | [02](lessons/02-jepa-world-models.md) |
| 슬롯 어텐션 | slot attention | 패치 특징을 객체별 슬롯에 배정하는 어텐션 | [02](lessons/02-jepa-world-models.md) |
| SIGReg | Sketched Isotropic Gaussian Regularization | 임베딩을 무작위 1차원 방향에 투영해 각각 가우시안이 되게 하는 붕괴 방지 정규화 | [02](lessons/02-jepa-world-models.md) |
| 모델 예측 제어(MPC) | Model Predictive Control | 행동 시퀀스를 굴려 최적화하고 첫 행동만 실행하길 반복하는 제어 | [02](lessons/02-jepa-world-models.md) |

## 03 SSM과 트랜스포머

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 자기회귀 상태 | autoregressive state | 생성 스텝 사이에 메모리에 남는 것(KV 캐시 또는 고정 크기 상태) | [03](lessons/03-ssm-vs-transformers.md) |
| 상태 공간 모델(SSM) | State Space Model | h_t = A·h_t-1 + B·x_t, y_t = C·h_t 꼴의 선형 재귀 시퀀스 모델 | [03](lessons/03-ssm-vs-transformers.md) |
| 선택성 | selectivity | SSM 파라미터를 입력의 함수로 두어 무엇을 기억할지 고르는 성질(Mamba) | [03](lessons/03-ssm-vs-transformers.md) |
| 하이브리드 모델 | hybrid model | SSM(선형) 층과 어텐션 층을 섞은 모델. 보통 3:1~10:1 | [03](lessons/03-ssm-vs-transformers.md) |
| H-Net | H-Net (hierarchical network) | 바이트를 받아 모델 안에서 청크 경계를 학습하는 계층형 네트워크 | [03](lessons/03-ssm-vs-transformers.md) |
| 동적 청킹 | dynamic chunking | 고정 토크나이저 대신 데이터에 따라 경계를 정해 압축 | [03](lessons/03-ssm-vs-transformers.md) |

## 04 수천 GPU 학습

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| AllReduce | all-reduce | 여러 GPU 값의 합을 모두가 받는 통신. Reduce-Scatter + All-Gather | [04](lessons/04-ultra-scale-training.md) |
| ZeRO-1/2/3 | Zero Redundancy Optimizer stage 1/2/3 | 옵티마이저 상태 / + 기울기 / + 파라미터를 GPU에 나눠 저장 | [04](lessons/04-ultra-scale-training.md) |
| FSDP | Fully Sharded Data Parallel | ZeRO-3 구현. 층마다 파라미터를 모아 쓰고 해제, 다음 층은 미리 가져옴 | [04](lessons/04-ultra-scale-training.md) |
| 텐서 병렬 | tensor parallelism | 같은 입력으로 행렬을 열·행으로 나눠 계산 | [04](lessons/04-ultra-scale-training.md) |
| 시퀀스 병렬 | sequence parallelism | TP 영역 밖 활성값을 시퀀스 축으로 나눠 메모리 절감 | [04](lessons/04-ultra-scale-training.md) |
| 파이프라인 버블 | pipeline bubble | 파이프라인 병렬에서 앞뒤 단계를 기다리며 노는 시간 | [04](lessons/04-ultra-scale-training.md) |
| 링 어텐션 | ring attention | 시퀀스를 나눈 GPU들이 K·V를 돌려 가며 온라인 softmax로 어텐션 계산 | [04](lessons/04-ultra-scale-training.md) |
| all-to-all | all-to-all | 모든 GPU가 서로에게 메시지를 보내는 통신(MoE 토큰 배달) | [04](lessons/04-ultra-scale-training.md) |

## 05 사전학습의 미래

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 자연 분포 혼합 | natural distribution mixing | 소스별 토큰 수에 비례해 샘플링하는 혼합 | [05](lessons/05-future-of-pretraining.md) |
| 에포크 추정 | epoch estimation | 소스를 몇 번 반복하면 이득이 꺾이는지 찾는 실험 | [05](lessons/05-future-of-pretraining.md) |
| 2단계 사전학습 | two-stage pre-training | 1단계 다양성, 2단계 고품질 반복으로 순서를 둔 사전학습 | [05](lessons/05-future-of-pretraining.md) |
| 추론 데이터 앞당기기 | front-loading reasoning data | 질문-긴 추론-답 데이터를 사전학습부터 섞는 것 | [05](lessons/05-future-of-pretraining.md) |
| RLP | Reinforcement Learning Pretraining | 생각을 생성한 뒤 다음 토큰을 예측하고 생각의 기여를 보상하는 사전학습 목표 | [05](lessons/05-future-of-pretraining.md) |
| 정보 이득 보상 | information-gain reward | log p(다음 토큰, 문맥·생각이 주어짐) − log p(다음 토큰, 문맥만 주어짐) | [05](lessons/05-future-of-pretraining.md) |

## 06 파라미터와 문맥의 일반화

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 역전의 저주 | reversal curse | "A는 B"로 학습한 모델이 "B는 무엇?"에 답하지 못하는 현상 | [06](lessons/06-generalization-parameters-context.md) |
| 잠재 정보 | latent information | 명시된 문장에 함축되어 있지만 직접 쓰이지 않은 정보 | [06](lessons/06-generalization-parameters-context.md) |
| 학습 데이터 보강 | training data augmentation | 문맥 학습으로 뒤집기·연결을 생성해 데이터에 추가 후 미세조정 | [06](lessons/06-generalization-parameters-context.md) |
| 일화 기억 검색 | episodic memory retrieval | 테스트 때 관련 훈련 문서를 문맥으로 가져오는 것 | [06](lessons/06-generalization-parameters-context.md) |
| 데이터 처리 부등식 | data processing inequality | 처리로 원본보다 많은 정보를 만들 수 없다는 정보이론 결과 | [06](lessons/06-generalization-parameters-context.md) |

## 07 과학·의학 AI 에이전트

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 시스템 1 / 2 | System 1 / System 2 | 빠른 직관 / 느리고 엄밀한 숙고 | [07](lessons/07-collaborative-ai-agents.md) |
| 일반성 | generality | 어떤 문제든 이해하고 단계로 나눠 진전을 시도하는 능력 | [07](lessons/07-collaborative-ai-agents.md) |
| 자기 대국 | self-play | 에이전트끼리 겨루고 결과를 보상으로 강화하는 학습(AlphaGo) | [07](lessons/07-collaborative-ai-agents.md) |
| 과학 토론 | scientific debate | 가설 둘을 두고 에이전트가 몇 턴 토론해 우열을 가리는 비교 | [07](lessons/07-collaborative-ai-agents.md) |
| Elo 점수 | Elo rating | 승패로 갱신하는 상대 실력 점수 | [07](lessons/07-collaborative-ai-agents.md) |
| 인식적 겸손 | epistemic humility | 확신도와 남은 불확실성을 함께 보고하는 태도 | [07](lessons/07-collaborative-ai-agents.md) |

## 08 네이티브 멀티모달

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 패치화 | patchification | 이미지를 16×16 같은 조각으로 나눠 조각마다 벡터 하나로 만드는 것 | [08](lessons/08-native-multimodal.md) |
| 옴니 모델 | omni model | 입력과 출력 모두 멀티모달인 모델 | [08](lessons/08-native-multimodal.md) |
| VQ-VAE | Vector-Quantized Variational Autoencoder | 연속 벡터를 학습된 코드북의 가장 가까운 항목 번호로 바꾸는 이산화 | [08](lessons/08-native-multimodal.md) |
| Transfusion | Transfusion | 텍스트는 자기회귀, 이미지는 디퓨전으로 한 트랜스포머에서 생성 | [08](lessons/08-native-multimodal.md) |
| MoT | Mixture of Transformers | 모달리티별 QKV·FFN 파라미터 + 공동 어텐션(Mixture of Transformers) | [08](lessons/08-native-multimodal.md) |
| 결정적 라우팅 | deterministic routing | 토큰의 모달리티로 경로를 고정(MoE의 학습된 라우팅과 대비) | [08](lessons/08-native-multimodal.md) |

## 09 트랜스포머 서빙

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 서비스 수준 목표(SLO) | Service Level Objective | 실패율·속도·비용에 대한 서비스 목표 | [09](lessons/09-serving-transformers.md) |
| TTFT / TPOT | Time To First Token / Time Per Output Token | 첫 토큰까지 시간 / 출력 토큰당 시간 | [09](lessons/09-serving-transformers.md) |
| 접두사 재사용 | prefix reuse | 이전에 본 토큰 열의 KV 캐시를 다시 쓰는 것 | [09](lessons/09-serving-transformers.md) |
| 복제본 | replica | 독립적으로 요청을 처리하는 추론 엔진 한 벌 | [09](lessons/09-serving-transformers.md) |
| 효율 제약 / 능력 제약 | efficiency-bound / capability-bound | 지능은 충분해 비용이 핵심 / 최고 지능도 부족해 큰 모델 필요 | [09](lessons/09-serving-transformers.md) |
| 꼬리 지연 시간 | tail latency | P95·P99 같은 상위 백분위 지연. 긴 응답에서는 거의 매번 체감 | [09](lessons/09-serving-transformers.md) |
| 체크포인트 복원 | checkpoint restore | 초기화를 마친 프로세스·GPU 메모리를 저장했다가 빠르게 복원 | [09](lessons/09-serving-transformers.md) |
