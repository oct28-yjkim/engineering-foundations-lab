# GPT-2: 직접 구현한 모델을 vLLM·llm-d로 서빙하기

<!-- reading:start -->

<a id="read"></a>

## 형식을 바꾼 모델이 같은 답을 냈다고 충분할까?

**Is matching the next word enough to verify a conversion?**

**해설 / Reading**　기초 / Basic

두 모델이 모두 ‘책’을 골라도 두 번째 후보와의 점수 차이는 크게 다를 수 있습니다. 다음 토큰 하나만 맞으면 이런 변화를 놓칩니다.

Two models can both pick “book” while disagreeing on the runner-up. Matching the top token can hide that change.

같은 입력 토큰에 대해 확률 변환 전의 점수인 로짓을 비교합니다. 허용 오차 안에 들어온 결과는 시험한 입력 범위에서만 해석하세요.

Compare logits, the scores before normalization, for identical input tokens. The conclusion applies to the inputs tested.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

동일 입력의 변환 전후 로짓과 허용 오차를 대조한다.

Compare logits before and after conversion against a stated tolerance.

[과제 자료 / Exercise material](#conversion) · [원리 더 읽기 / Further reading](learning-path.md) · [관련 글 / Related · llm-d](../../llm-d/README.md#read)

<!-- reading:end -->

---

[전체 지도](../../../STUDY_GUIDE.md) › [AI 추론](../../README.md) › [vLLM](../README.md) › GPT-2 구현 → 추론 → 배포

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

[vLLM 기본](../README.md) · [llm-d 배포](../../llm-d/gpt2.md) · [Kubeflow 학습 연결](../../../ai-mlops/kubeflow/llm/README.md)

이 과정은 **공개 GPT-2 baseline → 무작위 초기화 tiny 학습 → HF 형식 변환·logits 검산 → vLLM → llm-d 배포**의 6회·약 18시간 연결 과정입니다. 실제 작은 학습 코드를 제공합니다. 124M 장기 사전학습과 원 논문 수준 품질 재현은 별도 확장입니다.

## G01: 공개 모델로 서빙 기준선 만들기·2h

[설치](../environment.md)의 고정 GPT-2 snapshot으로 기본 API·streaming·token count를 기록합니다. 공개 weight를 사용한 이 단계는 from-scratch 학습이 아닙니다. GPT-2는 base language model이므로 `/v1/completions`를 사용합니다.

## G02: 수동 causal attention·실제 tiny 학습·4h

[`model.py`](model.py)는 embedding·position·Q/K/V·causal softmax·multi-head merge·pre-norm residual·MLP·GELU·weight tying을 직접 구현합니다. Transformer/SDPA/사전학습 weight를 사용하지 않습니다. tokenizer는 별도의 ByteLevel BPE 라이브러리로 만들며 BPE 학습 알고리즘 자체를 구현한 것은 아닙니다.

별도 CPU venv, 저장소 루트:

```bash
python3 -m venv ai-inference/vllm/runs/gpt-venv
source ai-inference/vllm/runs/gpt-venv/bin/activate
python3 -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python3 -m pip install -r ai-inference/vllm/gpt2/requirements.txt
python3 -m unittest discover -s ai-inference/vllm/gpt2 -p 'test_*.py' -v
python3 ai-inference/vllm/gpt2/train.py --steps 200 --out ai-inference/vllm/runs/my-tiny-001
```

[`data.txt`](data.txt)는 이 LAB을 위해 작성한 합성 영어 문장입니다. 마지막 4줄은 validation으로 분리하고 tokenizer는 train split만 봅니다. 기본은 2 layer·2 head·128 hidden·128 context, 학습 sequence 32·batch 4입니다. 출력은 `checkpoint.pt`, `tokenizer.json`, `training.json`이며 seed·token 수·corpus hash·train/val loss가 기록됩니다. 작은 고정 validation batch의 loss이며 대규모 언어 이해/일반화 성능 척도가 아닙니다.

완료 기준: 미래 token을 바꿔도 과거 logits가 같음, 한 token shift target 확인, fixed-batch overfit, finite gradient, 저장/복원 logits 일치. loss가 줄었다는 이유만으로 다음 단계를 생략하지 않습니다. `train.py`의 checkpoint에는 optimizer/RNG도 저장하지만 **resume CLI는 제공하지 않습니다**. 재개는 기존 GPT Lab 07/10의 구현 과제로 연결합니다.

<a id="conversion"></a>

## G03: checkpoint → HF GPT-2 형식·3h

```bash
python3 ai-inference/vllm/gpt2/export_hf.py --run ai-inference/vllm/runs/my-tiny-001 \
  --out ai-inference/vllm/runs/my-tiny-hf-001
cat ai-inference/vllm/runs/my-tiny-hf-001/parity.json
```

변환은 model config·전체 state key·shape를 검사하고 다음 네 Linear weight를 전치합니다: `attn.c_attn`, `attn.c_proj`, `mlp.c_fc`, `mlp.c_proj`. 직접 구현의 Linear는 `[out,in]`, HF GPT-2 Conv1D는 `[in,out]`입니다. 특히 정사각 projection은 잘못 전치해도 shape가 같아 **logits 비교**가 필요합니다.

HF reference는 eager·dropout 0·CPU FP32로 비교합니다. 3개 prompt 전체 logits가 `atol=rtol=2e-5`를 만족해야 export하고, 저장 후 다시 읽은 모델도 검산합니다. `config.json`의 `architectures=GPT2LMHeadModel`, tokenizer id·vocab·EOS·position·GELU·layer norm epsilon이 함께 맞아야 합니다. 파일 이름만 바꾸거나 safetensors로 저장한 것만으로 호환이 생기지 않습니다.

## G04: vLLM과 reference 비교·3h

```bash
# 기존 vLLM 서버를 종료한 뒤 실행; GPU가 필요한 단계
bash ai-inference/vllm/scripts/serve.sh ai-inference/vllm/runs/my-tiny-hf-001 off
# 다른 터미널
python3 ai-inference/common/client.py --prompt 'The lab' --max-tokens 16 --stream \
  --out ai-inference/vllm/runs/my-tiny-served.json
```

같은 export·prompt를 HF에서도 읽어 첫 greedy token과 top-k를 비교합니다:

```bash
python3 - <<'PY'
import torch
from transformers import AutoTokenizer, GPT2LMHeadModel
p = 'ai-inference/vllm/runs/my-tiny-hf-001'
t = AutoTokenizer.from_pretrained(p)
m = GPT2LMHeadModel.from_pretrained(p, attn_implementation='eager').eval()
ids = t('The lab', return_tensors='pt')['input_ids']
with torch.no_grad():
    z = m(ids).logits[0, -1]
    print('input_ids:', ids.tolist(), 'top5:', z.topk(5).indices.tolist())
    print('next:', t.decode([z.argmax().item()]))
PY
curl -fsS http://127.0.0.1:8000/v1/completions -H 'Content-Type: application/json' \
  -d '{"model":"lab-model","prompt":"The lab","max_tokens":1,"temperature":0,"logprobs":5}'
```

FP16 GPU와 CPU FP32의 bitwise 동일성은 요구하지 않습니다. token화가 같고 상위 후보·첫 greedy 선택이 일관적인지 여러 prompt에서 확인합니다. near-tie는 logprob 차이를 기록하고 원인을 분리합니다. 전체 CPU logits parity와 GPU sampling 비교는 다른 검사입니다. tiny 학습의 텍스트 품질이 낮아도 artifact 경로는 검사할 수 있습니다.

## G05: GPT-2 124M from scratch 확장·4h 연결 실습

[기존 구현 Lab 00–14](https://github.com/oct28-yjkim/gpt-from-scratch)의 Lab 08–09가 구조 호환 기준입니다. 목표 config는 **12 layer, 12 head, 768 hidden, 1024 context, 50257 vocab**입니다. 본 tiny 모델도 같은 구조 계열이지만 작은 BPE vocab이어서 GPT-2 124M 자체는 아닙니다.

1. 직접 구현을 위 config로 확장하고 parameter 수·weight tying·causal mask를 확인합니다. 기존 모델 module 이름이 다르면 명시적 key mapping을 작성합니다. 제공 exporter는 이 폴더의 naming 계약만 지원합니다.
2. GPT-2 tokenizer를 사용할 경우 vocab 50257·EOS 50256과 byte-level BPE를 일치시킵니다. 현재 tiny exporter의 EOS=0을 그대로 사용하지 말고 config/tokenizer 계약을 변경합니다.
3. 호환 검산 run은 공개 weight import 후 reference와 비교합니다. from-scratch run은 **무작위 초기화**로 새 run id를 사용합니다.
4. 작은 train/val shard·checkpoint resume·gradient accumulation·GPU 메모리 측정부터 시작합니다. 실제 GPU 시간은 `목표 token 수 / 실측 training token/s`로 추정합니다. 4h 연결 실습 예산에 전체 사전학습이 포함되지 않습니다.
5. 충분히 학습된 checkpoint·tokenizer·데이터/코드 revision을 하나의 artifact로 export하고 G03/G04 관문을 다시 통과합니다. tokenizer만 바꾸어 기존 embedding 의미가 유지된다고 가정하지 않습니다.

학습 작업 자동화·dataset/checkpoint 계보는 [Kubeflow 과정](../../../ai-mlops/kubeflow/llm/training-contract.md), 서빙 품질·지연과 배포는 여기서 담당합니다. 채팅 SFT·alignment·RAG는 GPT-2 사전학습의 자동 결과가 아닙니다.

## G06: llm-d 배포·교체·복구·2h

[llm-d GPT-2 절차](../../llm-d/gpt2.md)로 같은 artifact를 image에 담고 GPU Deployment를 만듭니다. 학습/export/서빙/배포의 model hash가 일치해야 합니다. simulator를 먼저 0으로 줄여 실제 GPT-2 요청과 섞이지 않게 하고, modelserver 직접 호출과 router 경유 호출을 비교합니다. 실패하면 공개 GPT-2 baseline 또는 직전 image로 되돌려 같은 입력을 다시 확인합니다.
