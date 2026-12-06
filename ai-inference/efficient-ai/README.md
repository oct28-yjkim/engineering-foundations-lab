# MIT 6.5940 — 효율적 AI (TinyML and Efficient AI Computing)

[전체 지도](../../STUDY_GUIDE.md) › [AI 추론](../README.md) › 효율적 AI

> **처음이라면 [학습 순서](learning-path.md)부터 읽으세요.** 강의 11개를 같은 틀(쉬운 말 → 구조 → 흐름 → 기능 → LAB → 제약 → 문제 해결 → 확인 문제)로 정리했습니다.

MIT **6.5940 TinyML and Efficient Deep Learning Computing (2026 가을, Song Han 연구실)** 공개 강의를 한국어로 다시 엮은 코스입니다. "모델은 GPU 메모리보다 빨리 커진다. 그 차이를 압축·구조·시스템으로 메운다"가 한 줄 주제입니다. 프루닝·양자화·NAS·증류 같은 일반 기법에서 출발해, MCU에서 돌리는 TinyML, LLM 서빙(KV 캐시·AWQ·PagedAttention·추측 디코딩), 장문맥(StreamingLLM·DuoAttention), 비전·디퓨전 가속, 분산 학습까지 이어집니다.

- 원 강의: [YouTube 재생목록 EfficientML.ai (MIT 6.5940 Fall 2026)](https://www.youtube.com/watch?v=tY75czj43_4). 영상이 공개된 20개 강의의 영어 자막 전체를 읽고 정리했습니다(20·21·23~25강은 초청 강연·프로젝트 발표라 영상 없음). 강의마다 문서 상단에 원 영상 링크가 있습니다.
- LAB: [eff.py](labs/README.md) 한 파일. 85만 파라미터짜리 작은 GPT를 **이 저장소의 마크다운으로 CPU에서 4분 안에 학습**한 뒤, 같은 모델에 프루닝·양자화·KV 캐시·StreamingLLM·증류·LoRA를 직접 걸어 품질(bpb)과 속도를 잽니다. GPU·API 키가 필요 없고 **비용은 0원**입니다(PyTorch CPU 설치 약 1~2GB 디스크).
- 선수: 행렬 곱·확률 기초와 트랜스포머 구조. 트랜스포머가 처음이면 [CME295 01~02강](../../ai-models/cme295/README.md)을 먼저 보세요.

## 강의

| 강의 | 주제 | 원 강의 | 핵심 키워드 |
| --- | --- | --- | --- |
| [00](lessons/00-overview-metrics.md) | 개요와 효율 지표 | 1~2강 | 지연 vs 처리량, MAC·FLOP, 파라미터 vs 피크 활성값, 데이터 이동 에너지 |
| [01](lessons/01-pruning.md) | 프루닝과 희소성 | 3~4강 | 크기 기준, 세분도, 2:4, 반복 프루닝, AMC, EIE |
| [02](lessons/02-quantization.md) | 양자화 | 5~6강 | 정수·FP8·FP4, K-means, 선형 r=S(q−Z), 세분도, PTQ·QAT, 이진·삼진 |
| [03](lessons/03-nas-distillation.md) | NAS와 지식 증류 | 7~9강 | 탐색 공간·전략, ProxylessNAS, Once-for-All, 온도, 특징 증류 |
| [04](lessons/04-tinyml.md) | TinyML | 10~11강 | SRAM·플래시, 피크 메모리, TinyNAS, 패치 추론, 루프 최적화, im2col |
| [05](lessons/05-transformer-llm.md) | 트랜스포머와 LLM | 12강 | 어텐션 O(N²), RoPE, KV 캐시, MQA·GQA, SwiGLU, MoE |
| [06](lessons/06-llm-deployment.md) | LLM 양자화와 서빙 | 13강 | SmoothQuant, AWQ, QServe, Wanda, PagedAttention, 연속 배칭, 추측 디코딩 |
| [07](lessons/07-post-training.md) | 사후학습과 PEFT | 14강 | SFT, RLHF·DPO·GRPO, LoRA·QLoRA·BitDelta, VLM, RAG |
| [08](lessons/08-long-context.md) | 장문맥 LLM | 15강 | LongLoRA, NIAH, attention sink, DuoAttention, Quest, Mamba |
| [09](lessons/09-vision-diffusion.md) | ViT와 디퓨전 가속 | 16~18강 | 윈도·선형·희소 어텐션, 병렬 AR, DC-AE, SVDQuant, 희소 비디오 어텐션 |
| [10](lessons/10-distributed-training.md) | 분산 학습 | 19·22강 | DP·PP·TP·SP, all-reduce, ZeRO·FSDP, 기울기 압축, 지연 갱신 |

[쉬운 용어 사전](glossary.md) · [LAB 안내](labs/README.md)

## 비용 가이드

| 항목 | 비용 | 메모 |
| --- | --- | --- |
| 모든 LAB | 0원 | CPU만 사용. 4스레드 기준 학습 약 4분, 나머지 명령은 각 수 초~2분 |
| PyTorch CPU 설치 | 디스크 약 1~2GB | `python3 -m pip install torch==2.15.0` |
| 강의 내용을 GPU에서 재현하려면 | 클라우드 GPU 시간당 과금 | 금액 산정은 [GPU 용량 계획](../../ai-mlops/gpu-capacity-planning/README.md) |

## 다른 코스와의 연결

- 05·06강의 KV 캐시·PagedAttention·연속 배칭을 실제 엔진으로: [vLLM 기본 코스](../vllm/README.md)
- 06강의 KV 캐시 인지 라우팅(접두사 매칭)을 클러스터로: [llm-d 기본 코스](../llm-d/README.md)
- 10강의 병렬화를 실제 Slurm 클러스터로: [분산 학습](../../ai-mlops/distributed-training/README.md)
- 트랜스포머·LLM 학습 원리: [CME295](../../ai-models/cme295/README.md)
