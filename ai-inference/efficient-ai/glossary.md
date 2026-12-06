# 효율적 AI 용어 사전 — 쉬운 말로

[코스 개요](README.md) · [학습 순서](learning-path.md)

강의별로 처음 나오는 용어를 모았습니다. 각 강의 문서의 "쉬운 말로 먼저" 표보다 짧게, 한 줄 정의만 둡니다.

## 00 개요와 효율 지표

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 지연 | latency | 입력 하나가 결과로 나올 때까지 걸린 시간 | [00](lessons/00-overview-metrics.md) |
| 처리량 | throughput | 단위 시간당 처리한 입력·토큰 수 | [00](lessons/00-overview-metrics.md) |
| MAC | Multiply-Accumulate | 곱하고 더하기 한 번. 1 MAC = 2 FLOP | [00](lessons/00-overview-metrics.md) |
| 피크 활성 메모리 | peak activation memory | 실행 중 동시에 살아 있는 활성값의 최대 크기 | [00](lessons/00-overview-metrics.md) |
| 메모리 bound | memory-bound | 연산 장치가 데이터 도착을 기다리는 상태 | [00](lessons/00-overview-metrics.md) |
| compute bound | — | 데이터는 충분하고 연산 속도가 한계인 상태 | [00](lessons/00-overview-metrics.md) |
| bpb | — | bits per byte. 바이트 하나를 맞히는 데 드는 평균 비트, 낮을수록 좋음 | [00](lessons/00-overview-metrics.md) |

## 01 프루닝과 희소성

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 프루닝 | pruning | 중요하지 않은 가중치·채널을 0으로 만들어 제거 | [01](lessons/01-pruning.md) |
| 희소율 | sparsity | 0인 원소의 비율 | [01](lessons/01-pruning.md) |
| 비정형 프루닝 | unstructured pruning | 원소 단위로 아무 위치나 제거. 압축률 높고 가속 어려움 | [01](lessons/01-pruning.md) |
| N:M 희소성 | N:M sparsity | M개마다 N개만 남기는 패턴. 2:4는 Ampere 텐서코어 지원 | [01](lessons/01-pruning.md) |
| 채널 프루닝 | channel pruning | 출력 채널 전체를 제거해 작은 밀집 행렬로 만듦 | [01](lessons/01-pruning.md) |
| 반복 프루닝 | iterative pruning | 조금 자르고 미세조정하기를 반복 | [01](lessons/01-pruning.md) |
| AMC | AutoML for Model Compression | 강화학습으로 층별 프루닝 비율을 정하는 방법 | [01](lessons/01-pruning.md) |
| EIE | Efficient Inference Engine | 희소·양자화 모델을 직접 실행하는 가속기 | [01](lessons/01-pruning.md) |

## 02 양자화

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 선형 양자화 | linear quantization | r = S·(q − Z)로 실수를 정수에 대응 | [02](lessons/02-quantization.md) |
| 스케일·영점 | scale · zero point | 정수 1칸의 실수 크기(S), 실수 0에 대응하는 정수(Z) | [02](lessons/02-quantization.md) |
| 세분도 | granularity | 스케일 하나를 공유하는 범위(텐서·채널·그룹) | [02](lessons/02-quantization.md) |
| BF16 | bfloat16 | 지수 8bit·가수 7bit. FP32와 같은 범위, 낮은 정밀도 | [02](lessons/02-quantization.md) |
| FP8 E4M3 / E5M2 | — | 추론용(정밀도) / 학습 기울기용(범위) 8bit 부동소수점 | [02](lessons/02-quantization.md) |
| FP4 E2M1 | — | 0, 0.5, 1, 1.5, 2, 3, 4, 6을 표현하는 4bit 형식 | [02](lessons/02-quantization.md) |
| K-means 양자화 | K-means quantization | 가중치를 코드북 인덱스로 저장, 연산은 FP | [02](lessons/02-quantization.md) |
| PTQ / QAT | — | 학습 후 양자화 / 학습 중 가짜 양자화로 적응 | [02](lessons/02-quantization.md) |
| STE | Straight-Through Estimator | 반올림의 기울기를 1로 통과시키는 근사 | [02](lessons/02-quantization.md) |
| MX·NVFP4 | Microscaling · NVIDIA FP4 | 블록마다 공유 스케일을 두는 마이크로 스케일 형식 | [02](lessons/02-quantization.md) |

## 03 NAS와 지식 증류

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| NAS | Neural Architecture Search | 탐색 공간 안에서 좋은 신경망 구조를 자동으로 찾는 일 | [03](lessons/03-nas-distillation.md) |
| 슈퍼넷 | supernet | 후보 구조를 모두 겹친 큰 망. 서브넷이 가중치를 공유 | [03](lessons/03-nas-distillation.md) |
| ProxylessNAS | — | 목표 데이터·하드웨어에서 직접, 실측 지연으로 탐색 | [03](lessons/03-nas-distillation.md) |
| Once-for-All | — | 한 번 학습한 슈퍼넷에서 기기별 서브넷을 재학습 없이 선택 | [03](lessons/03-nas-distillation.md) |
| 지식 증류 | knowledge distillation | 학생이 교사의 출력 분포를 따라 학습 | [03](lessons/03-nas-distillation.md) |
| 온도 | temperature | softmax(z/T)의 T. 크면 분포가 평평해져 2등 이하 정보가 드러남 | [03](lessons/03-nas-distillation.md) |

## 04 TinyML

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| MCU | Microcontroller Unit | SRAM 수백 KB·플래시 1MB 안팎의 단일 칩 컴퓨터 | [04](lessons/04-tinyml.md) |
| SRAM / 플래시 | SRAM / flash memory | 활성값이 들어가는 실행 메모리 / 가중치가 들어가는 저장 공간 | [04](lessons/04-tinyml.md) |
| TinyNAS | — | MCU 메모리 제약에 맞춰 탐색 공간부터 고르는 NAS | [04](lessons/04-tinyml.md) |
| TinyEngine | — | MCUNet용 추론 엔진. 코드 생성·in-place 연산 | [04](lessons/04-tinyml.md) |
| 패치 추론 | patch-based inference | 앞쪽 층을 공간 패치 단위로 처리해 피크 메모리 감소 | [04](lessons/04-tinyml.md) |
| im2col | — | 콘볼루션 수용장을 행으로 펼쳐 행렬곱으로 계산 | [04](lessons/04-tinyml.md) |
| Winograd | — | 변환 공간에서 3×3 콘볼루션 곱셈 수를 줄이는 기법 | [04](lessons/04-tinyml.md) |

## 05 트랜스포머와 LLM

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| KV 캐시 | KV cache | 앞 토큰들의 Key·Value를 저장해 생성 때 재사용 | [05](lessons/05-transformer-llm.md) |
| RoPE | Rotary Position Embedding | Q·K를 위치만큼 회전해 내적에 상대 위치만 남기는 위치 인코딩 | [05](lessons/05-transformer-llm.md) |
| ALiBi | — | 거리에 비례한 페널티를 어텐션 점수에 더하는 위치 방식 | [05](lessons/05-transformer-llm.md) |
| GQA / MQA | — | Query 헤드 여러 개가 K·V 헤드를 그룹으로 / 하나로 공유 | [05](lessons/05-transformer-llm.md) |
| SwiGLU | Swish-Gated Linear Unit | 게이트가 있는 FFN. 은닉 8/3·D, 행렬 3개 | [05](lessons/05-transformer-llm.md) |
| 전문가 혼합(MoE) | Mixture of Experts | 라우터가 토큰마다 일부 전문가 FFN만 실행 | [05](lessons/05-transformer-llm.md) |
| capacity factor | — | MoE에서 전문가 하나가 받을 수 있는 토큰 수의 배율 | [05](lessons/05-transformer-llm.md) |

## 06 LLM 양자화와 서빙

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 활성 이상치 | activation outlier | 특정 채널에 반복해서 나타나는 매우 큰 활성값 | [06](lessons/06-llm-deployment.md) |
| SmoothQuant | — | 활성 채널을 s로 나누고 가중치에 s를 곱해 양자화 난이도 이동 | [06](lessons/06-llm-deployment.md) |
| LLM.int8 | — | 이상치 채널만 FP16으로 계산하는 혼합 정밀도 | [06](lessons/06-llm-deployment.md) |
| AWQ | Activation-aware Weight Quantization | 활성이 큰 채널의 가중치를 키워 4bit 오차를 줄이는 가중치 양자화 | [06](lessons/06-llm-deployment.md) |
| W4A16 / W8A8 / W4A8 | — | 가중치·활성 비트 조합 | [06](lessons/06-llm-deployment.md) |
| Wanda | — | \ | [06](lessons/06-llm-deployment.md) |
| TTFT / TPOT | Time To First Token / Time Per Output Token | 첫 토큰까지 시간 / 출력 토큰당 평균 시간 | [06](lessons/06-llm-deployment.md) |
| PagedAttention | PagedAttention | KV 캐시를 고정 크기 블록과 블록 테이블로 관리 | [06](lessons/06-llm-deployment.md) |
| 연속 배칭 | continuous batching | 매 디코딩 스텝마다 요청이 들고 나는 토큰 단위 스케줄링 | [06](lessons/06-llm-deployment.md) |
| FlashAttention | FlashAttention | 타일 단위 계산과 online softmax로 N×N 행렬을 HBM에 쓰지 않음 | [06](lessons/06-llm-deployment.md) |
| 추측 디코딩 | speculative decoding | 작은 모델이 제안하고 큰 모델이 한 번에 검증하는 무손실 가속 | [06](lessons/06-llm-deployment.md) |

## 07 사후학습과 PEFT

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 지도 미세 조정(SFT) | Supervised Fine-Tuning | 모범 (프롬프트, 응답) 쌍으로 지도 미세조정 | [07](lessons/07-post-training.md) |
| RLHF | Reinforcement Learning from Human Feedback | 사람 선호로 학습한 보상 모델과 PPO로 정책 최적화 | [07](lessons/07-post-training.md) |
| DPO | Direct Preference Optimization | 보상 모델 없이 선호·거절 쌍의 확률 비로 직접 최적화 | [07](lessons/07-post-training.md) |
| GRPO | Group Relative Policy Optimization | 같은 질문 응답 그룹의 평균 보상을 기준으로 advantage 계산 | [07](lessons/07-post-training.md) |
| rollout | — | RL에서 현재 정책으로 응답을 생성하는 단계 | [07](lessons/07-post-training.md) |
| LoRA | Low-Rank Adaptation | 고정 가중치에 저랭크 B·A를 더해 그것만 학습 | [07](lessons/07-post-training.md) |
| QLoRA | — | 4bit 양자화 백본 위에서 LoRA 학습 | [07](lessons/07-post-training.md) |
| BitDelta | — | 미세조정 델타를 1bit 부호와 스케일로 압축 | [07](lessons/07-post-training.md) |
| 검색 증강 생성(RAG) | Retrieval-Augmented Generation | 외부 문서를 검색해 프롬프트에 넣고 답하게 하는 방식 | [07](lessons/07-post-training.md) |

## 08 장문맥 LLM

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 위치 보간 | position interpolation | RoPE 위치를 나눠 더 긴 문맥을 학습 범위 각도에 넣음 | [08](lessons/08-long-context.md) |
| LongLoRA | — | 이동 희소 어텐션 + LoRA로 저비용 문맥 확장 미세조정 | [08](lessons/08-long-context.md) |
| NIAH | Needle In A Haystack | 긴 문서에 숨긴 문장을 찾게 하는 스트레스 테스트 | [08](lessons/08-long-context.md) |
| attention sink | — | 의미와 무관하게 첫 토큰들이 큰 어텐션을 받는 현상 | [08](lessons/08-long-context.md) |
| StreamingLLM | — | sink 토큰 + 최근 창만 KV에 유지하는 스트리밍 생성 | [08](lessons/08-long-context.md) |
| DuoAttention | — | retrieval 헤드만 전체 KV, 나머지는 sink + 창 | [08](lessons/08-long-context.md) |
| Quest | — | 쿼리마다 중요 KV 페이지만 골라 읽는 쿼리 인지 희소 어텐션 | [08](lessons/08-long-context.md) |
| Mamba | — | 입력에 따라 갱신되는 고정 크기 상태를 쓰는 선형 시간 모델 | [08](lessons/08-long-context.md) |

## 09 ViT와 디퓨전 가속

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| ViT | — | 이미지를 패치 토큰으로 바꿔 트랜스포머로 처리 | [09](lessons/09-vision-diffusion.md) |
| 윈도 어텐션 | window attention | 고정 크기 창 안에서만 어텐션, 층마다 창 이동 | [09](lessons/09-vision-diffusion.md) |
| 선형 어텐션 | linear attention | 유사도를 선형화해 KᵀV를 먼저 계산, 길이에 선형 | [09](lessons/09-vision-diffusion.md) |
| VQ 토크나이저 | Vector Quantization tokenizer | 연속 특징을 코드북 인덱스(이산 토큰)로 바꿈 | [09](lessons/09-vision-diffusion.md) |
| DDPM | Denoising Diffusion Probabilistic Model | 잡음을 더하는 과정을 거꾸로 학습하는 디퓨전 모델 | [09](lessons/09-vision-diffusion.md) |
| CFG | Classifier-Free Guidance | 조건 있음·없음 예측 차이로 조건을 강조하는 샘플링 | [09](lessons/09-vision-diffusion.md) |
| 잠재 디퓨전 | latent diffusion | 오토인코더로 압축한 공간에서 디노이징 | [09](lessons/09-vision-diffusion.md) |
| DC-AE | Deep Compression Autoencoder | 공간 64배 압축 오토인코더 | [09](lessons/09-vision-diffusion.md) |
| SVDQuant | — | 저랭크 분기로 이상치를 흡수하는 W4A4 디퓨전 양자화 | [09](lessons/09-vision-diffusion.md) |

## 10 분산 학습

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| DP / PP / TP / SP | — | 데이터 / 층 / 텐서 / 시퀀스를 나누는 병렬화 | [10](lessons/10-distributed-training.md) |
| all-reduce | all-reduce | 모든 노드의 값을 합해 모든 노드에 돌려주는 집단 통신 | [10](lessons/10-distributed-training.md) |
| ring all-reduce | — | 이웃에게만 보내며 N−1단계씩 두 바퀴로 완성 | [10](lessons/10-distributed-training.md) |
| ZeRO | — | 옵티마이저 상태·기울기·가중치를 GPU마다 분할 보관 | [10](lessons/10-distributed-training.md) |
| FSDP | Fully Sharded Data Parallel | PyTorch의 ZeRO-3 구현(Fully Sharded Data Parallel) | [10](lessons/10-distributed-training.md) |
| Ring Attention | — | K·V 청크를 링으로 돌려 긴 시퀀스 어텐션을 분산 | [10](lessons/10-distributed-training.md) |
| DGC | Deep Gradient Compression | 큰 기울기만 보내고 나머지는 누적하는 기울기 압축 | [10](lessons/10-distributed-training.md) |
| 지연 기울기 갱신 | delayed gradient update | 통신 지연만큼 늦게 도착한 기울기를 보정해 반영 | [10](lessons/10-distributed-training.md) |
