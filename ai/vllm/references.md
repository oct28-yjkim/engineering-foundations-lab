# vLLM 출처·버전 계약

확인일 2026-12-05. 아래 공식 자료를 참고해 한국어 실습과 예제 코드를 독자 작성했습니다. live 문서는 바뀔 수 있어 실행 기준은 **image v0.34.0**과 내려받은 digest, 모델 revision으로 남깁니다.

| 출처 | 확인할 내용 |
| --- | --- |
| [v0.34.0 release](https://github.com/vllm-project/vllm/releases/tag/v0.34.0) | runner V2·KV 기본값·호환성 변화 |
| [GPU 설치 고정 소스](https://github.com/vllm-project/vllm/blob/v0.34.0/docs/getting_started/installation/gpu.cuda.inc.md) | CUDA wheel·compute capability·새 환경 |
| [OpenAI 서버](https://docs.vllm.ai/en/latest/serving/openai_compatible_server/) | completion·chat template·sampling·API 지원 경계 |
| [지원 모델](https://docs.vllm.ai/en/latest/models/supported_models/) | `GPT2LMHeadModel`, LoRA/PP 등 개별 지원 |
| [GPT-2 loader](https://github.com/vllm-project/vllm/blob/v0.34.0/vllm/model_executor/models/gpt2.py) | architecture·HF weight mapping |
| [Cache 설정](https://github.com/vllm-project/vllm/blob/v0.34.0/vllm/config/cache.py) | 명시 KV budget·prefix·extensible cache |
| [scheduler](https://github.com/vllm-project/vllm/tree/v0.34.0/vllm/v1/core/sched) | token scheduling·자원 할당 |
| [KV manager](https://github.com/vllm-project/vllm/blob/v0.34.0/vllm/v1/core/kv_cache_manager.py) | block 생명주기·prefix reuse |
| [Metrics](https://docs.vllm.ai/en/latest/usage/metrics/) | endpoint의 실제 지표·scope |
| [PagedAttention 논문](https://arxiv.org/abs/2309.06180) | block 관리의 원리; 현재 구현과 논문 실험 환경 구분 |
| [HF GPT-2 v4.57.3](https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/gpt2/modeling_gpt2.py) | Conv1D 저장 방향·GELU·position·weight tying |
| [공개 GPT-2 snapshot](https://huggingface.co/openai-community/gpt2/tree/607a30d783dfa663caf39e06633721c8d4cfcd7e) | baseline weight와 tokenizer·model card |

CPU 교육 코드의 torch 2.9.1 / transformers 4.57.3 / tokenizers 0.22.1 환경과 vLLM image 안의 라이브러리는 별개입니다. 패키지 버전을 맞추려고 image 내부 PyTorch를 임의 교체하지 않습니다. llm-d의 GPU backend는 그 release 가이드에 맞춘 **vLLM 0.30.0**이고 단독 코스 0.34와 구분합니다. cross-version 성능 비교에서는 엔진 차이도 실험 변수입니다.
