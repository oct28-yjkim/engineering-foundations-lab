# Stanford CME295 — 트랜스포머와 대규모 언어 모델

[전체 지도](../../STUDY_GUIDE.md) › [AI 모델 원리](../README.md) › CME295

> **처음이라면 [학습 순서](learning-path.md)부터 읽으세요.** 강의 8개를 같은 틀(쉬운 말 → 구조 → 흐름 → 기능 → LAB → 제약 → 문제 해결 → 확인 문제)로 정리했습니다.

Stanford ICME의 **CME295 Transformers & Large Language Models (2026 가을, Afshine·Shervine Amidi)** 공개 강의를 한국어로 다시 엮은 코스입니다. 트랜스포머 구조에서 출발해 LLM 학습(사전학습·SFT·선호 학습·RL), 서빙 시스템, 에이전트, 평가, 디퓨전 LLM까지 "오늘의 LLM이 어떻게 만들어지고 돌아가는가"를 한 줄로 꿰어 봅니다.

- 원 강의: YouTube 공개 영상, [1강](https://www.youtube.com/watch?v=114i2Kz-LZA)부터 강의마다 문서 상단에 원 영상 링크. 정리는 영상 영어 자막 전체를 읽고 작성했습니다.
- LAB: 표준 라이브러리만 쓰는 [cme.py](labs/README.md) 한 파일. GPU·API 키·설치 없이 **비용 0원**으로 개념(어텐션, RoPE, KV 캐시 크기, GRPO 이득, pass@k, 마스크드 디퓨전 등)을 숫자로 확인합니다.
- 선수: 행렬 곱·확률 기초. 부족하면 [수학 기초](../math/README.md).

## 강의

| 강의 | 주제 | 핵심 키워드 |
| --- | --- | --- |
| [01](lessons/01-transformers.md) | 트랜스포머 | 토큰화(BPE), 임베딩, RNN의 한계, 셀프 어텐션, 인코더-디코더 |
| [02](lessons/02-large-language-models.md) | 대규모 언어 모델 | BERT·GPT, 디코더 전용, 스케일링, MoE, RoPE·GQA, 샘플링 |
| [03](lessons/03-llm-training.md) | LLM 학습 | 사전학습 → SFT → RLHF·DPO → GRPO, LoRA, perplexity |
| [04](lessons/04-rl-with-llms.md) | LLM과 강화학습 | 정책 경사, PPO(기준선·클리핑·KL), GRPO 길이 편향, 역 KL |
| [05](lessons/05-llm-systems.md) | LLM 시스템 | FlashAttention, 5가지 병렬화, 루프라인, KV 캐시·MLA, 추측 디코딩 |
| [06](lessons/06-ai-agents.md) | AI 에이전트 | RAG 2단계, BM25·하이브리드, 도구 호출, MCP, 하네스 |
| [07](lessons/07-llm-evaluation.md) | LLM 평가 | kappa, pass@k, LLM-as-a-judge, 에이전트 실패 진단, benchmaxxing |
| [08](lessons/08-diffusion-llms.md) | 디퓨전 LLM | 마스크드 디퓨전, ELBO, 리마스킹, 블록 디퓨전 |

[쉬운 용어 사전](glossary.md) · [LAB 안내](labs/README.md)

## 다른 코스와의 연결

- 논문을 직접 재현하려면 [LLM 논문 실험](../llm-paper-lab/README.md)
- 05강의 서빙 개념을 실제 엔진으로: [AI 추론](../../ai-inference/README.md)
- 06강의 에이전트·도구를 실습으로: [AI 에이전트](../../ai-agents/README.md), 검색은 [검색](../../search/README.md)
