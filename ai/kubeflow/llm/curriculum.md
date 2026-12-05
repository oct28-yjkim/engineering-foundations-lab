# GPT-2 구현 × Kubeflow: 단계별 실습

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

[개요](README.md) · [원 구현 과제](https://github.com/oct28-yjkim/gpt-from-scratch/blob/1075f824c5cf7fa46f2bac7008d0e476fea0b014/CURRICULUM.md)

각 단계는 **직접 구현 → CPU 정답 검사 → 작은 실제 실행 → Kubeflow에 옮기기 → 실패/복구 확인** 순서입니다. 완성 코드가 제공됐거나 전체 학습을 이미 실행한 것으로 표시하지 않습니다. 아래 추가 CLI와 artifact 형식은 [학생이 구현할 계약](training-contract.md)입니다.

## L01 — 데이터·token·batch (원 Lab 00–02)

목표: next-token prediction과 데이터 누출 경계를 설명합니다.

1. 먼저 256개 byte vocabulary 또는 작은 character vocabulary로 encode/decode를 구현합니다. GPT-2 tokenizer와 같은 것이라고 부르지 않습니다.
2. 작은 합성 텍스트 또는 이용 조건을 확인한 공개 텍스트를 train/validation으로 **token window 생성 전에** 나눕니다. 원문 hash·split·tokenizer version을 기록합니다.
3. 입력 `(B,T)`와 target `(B,T)`의 한 token shift를 손으로 검산하고 seed 고정 batch를 만듭니다.
4. Workspace에서 검사한 후 CPU Job으로 같은 config fingerprint를 확인합니다. 실제 데이터는 image에 무심코 포함하지 말고 read-only 입력 경로를 설계합니다.

실패 실험: split을 뒤로 미뤄 겹치는 window가 train/val에 들어가게 한 대조본과 정상본의 중복 hash를 비교합니다. 제출: round-trip, shift, split disjointness 검사. 종료: 입력/target·vocab·OOV 정책을 설명하고 중복을 제거합니다.

## L02 — attention 직접 구현 (원 Lab 03–05)

목표: Q/K/V, causal mask, multi-head, residual/pre-norm을 이해합니다.

1. `(B,T,C)` → `(B,H,T,D)` 변환, `QK^T / sqrt(D)`와 upper-triangle mask를 직접 구현합니다.
2. softmax 행 합, 미래 token 확률 0, head split/merge의 shape를 검사합니다.
3. GELU MLP와 residual, LayerNorm을 붙입니다. 초기 단계에는 `nn.Transformer`, `nn.MultiheadAttention`, fused SDPA를 사용하지 않습니다.
4. Workspace 출력만 보지 말고 코드 검사와 tiny tensor 결과를 image의 CPU Job에서도 확인합니다.

실패 실험: mask를 제거하고 미래 token을 바꿨을 때 과거 position logits가 변하는 것을 확인합니다. 제출: 수동 예측·causality 검사·gradient finite. 종료: mask 복구 후 미래 token 변경이 과거 logits에 영향을 주지 않습니다.

## L03 — tiny GPT 학습과 checkpoint (원 Lab 06–07)

목표: 무작위 초기화한 decoder-only 모델을 실제로 학습합니다.

1. token/position embedding, 2-layer Transformer, final norm, language-model head를 구현합니다. CPU 시작 예산은 `T=32~64`, `C=64`, `H=4`, 작은 batch입니다.
2. cross entropy를 구현/사용하고 random baseline `log(vocab_size)`와 비교합니다. 작은 한 batch를 충분히 overfit하는지 봅니다.
3. AdamW step, validation `eval/no_grad`, sampling temperature/top-k, checkpoint 저장/불러오기를 구현합니다.
4. checkpoint에 model·optimizer·scheduler·global step·RNG·data cursor를 넣고 PVC에 저장합니다. atomic 임시파일→rename으로 완료 checkpoint를 구별합니다.

실패 실험: optimizer나 RNG를 누락한 resume와 완전한 resume를 비교합니다. 제출: finite loss, 감소한 loss, 저장 전후 logits, 이어서 1 update의 동치/허용 오차. 종료: 실제 weight와 loss artifact가 있어야 합니다. Lab 00 smoke fingerprint만으로 통과하지 않습니다.

## L04 — GPT-2 124M 구조 호환 (원 Lab 08–09)

목표: 작은 GPT와 GPT-2 호환성을 구분합니다.

1. 12 layer·12 head·768 dim·1024 context·50257 vocab, learned position embedding, bias/GELU/LayerNorm epsilon과 weight tying을 확인합니다.
2. embedding/lm-head weight tying 기준 parameter 수 **124,439,808**을 수식/코드로 검산합니다. 설정 숫자만 맞았다는 이유로 호환이라 하지 않습니다.
3. 이 시점부터 GPT-2 BPE tokenizer(`tiktoken`)를 사용하고 tokenizer/EOT/분할 정책을 기록합니다. BPE 자체 구현은 선택 확장입니다.
4. pretrained GPT-2 weight import를 **별도 호환성 Run**에서만 수행하고 고정 입력 logits와 tensor shape/transposition을 비교합니다. from-scratch Run은 별도 seed로 새로 초기화합니다.

실패 실험: QKV weight 전치 또는 weight tying을 틀리게 만들어 parameter/logits 검사로 찾아냅니다. 종료: 구조·tokenizer·numerical parity 근거와 무작위 초기화 Run의 provenance를 분리해 제출합니다. CPU에서는 작은 config 검사를 우선하고 124M 학습을 강제하지 않습니다.

## L05 — training engineering과 관측 (원 Lab 10–11)

목표: 메모리를 줄인 학습과 속도 개선이 의미를 바꾸지 않는지 검증합니다.

1. `effective tokens/update = micro_batch × context × accumulation × world_size`를 계산합니다.
2. loss scaling을 포함한 gradient accumulation과 큰 batch update를 비교합니다. warmup/cosine schedule, gradient clipping, weight decay 적용 대상을 기록합니다.
3. GPU 환경에서만 BF16·SDPA·compile을 선택하고 수동 attention 기준과 forward/backward 허용 오차를 비교합니다.
4. warmup·compile 시간을 분리해 tokens/sec·peak memory·validation loss를 기록합니다. Kubeflow task elapsed time과 순수 training throughput은 다릅니다.

실패 실험: accumulation에서 loss 나누기를 빠뜨리거나 resume scheduler step을 초기화합니다. 종료: 오류를 update 동치 검사로 탐지하고 복구합니다. Katib는 작은 모델에서 `maxTrialCount=3`, 동시 1개로 learning rate만 탐색하며 동일 validation split/token budget을 씁니다.

## L06 — 데이터 shard와 재현 가능한 Pipeline (원 Lab 12)

목표: 데이터 준비와 학습의 입력·출력 계약을 명확히 합니다.

1. 문서 경계·EOT·shard dtype/vocab 범위·token count·checksum manifest를 만듭니다.
2. KFP DAG를 `validate_data → tokenize → train → evaluate`로 구성합니다. [실행 계약](training-contract.md)의 경로/메타데이터를 매개변수와 artifact로 연결합니다.
3. 전처리 캐시는 dataset/tokenizer/code hash가 같을 때만 사용하고, train task는 기본적으로 캐시를 끕니다.
4. checkpoint는 작은 YAML parameter나 ConfigMap에 넣지 않습니다. PVC 또는 S3 URI와 checksum을 전달하고 접근 권한을 검증합니다.

실패 실험: shard 하나의 checksum을 바꾸어 학습 전에 거부하는지, shard 경계에서 token 누락/중복이 있는지 확인합니다. 종료: dataset→tokenizer→config→image→Run→checkpoint→evaluation 계보가 한 보고서로 연결됩니다.

## L07 — Trainer와 GPU/DDP (원 Lab 13, 선택 환경)

목표: 분산 학습을 실행 수 증가와 구별합니다.

1. GPU node의 allocatable·실제 CUDA 실행, driver/runtime/plugin, image·storage 접근을 확인합니다.
2. 설치한 Trainer v2의 ClusterTrainingRuntime과 [고정 버전 예제](https://github.com/kubeflow/community-distribution/blob/26.10.0/tests/trainer_test.py)를 읽고 1노드 job부터 수행합니다.
3. DDP process group·rank/world size·distributed sampler·rank별 seed·gradient synchronization·rank0 checkpoint를 구현합니다. 기존 Training Operator v1 `PyTorchJob` YAML을 그대로 가져오지 않습니다.
4. 전체 token batch와 optimizer step을 맞춘 single-process vs multi-process update를 비교하고 처리량을 측정합니다.

실패 실험: sampler를 나누지 않아 각 rank가 같은 데이터를 처리하는 경우, rank 중단 시 남은 process가 기다리는 경우를 작은 예산으로 관측합니다. 종료: rank별 shard, update 동치, bounded timeout, checkpoint 재개 근거. 한 VM의 kind 3노드로 물리 GPU 분산 성능을 증명하지 않습니다.

## L08 — 평가·generation serving·모델 카드 (원 Lab 14)

목표: 학습 성공과 언어모델 품질·배포 적합성을 구분합니다.

1. 고정 validation corpus의 token-weighted loss와 perplexity를 계산합니다. tokenizer가 다르면 raw perplexity 수치를 바로 비교하지 않습니다.
2. fixed prompt·seed·temperature·top-k·max_new_tokens로 생성 결과를 남깁니다. HellaSwag 등 추가 평가는 라이선스·형식·누출을 확인한 별도 benchmark입니다.
3. 직접 구현한 tokenizer/model loader/generation 함수를 custom serving image에 넣습니다. readiness는 tokenizer·checkpoint 로딩 완료 뒤 true로 하고 입력 길이와 생성 token 수를 제한합니다.
4. KServe Standard replica 1에서 모델 버전·tokenizer version·completion·latency를 반환하는 API를 만듭니다. 기본 centroid `serve.py`는 GPT용 서버가 아닙니다.
5. 이전 checkpoint로 되돌린 뒤 같은 prompt 계약으로 API·모델 버전을 확인하고 모델 카드를 작성합니다.

실패 실험: tokenizer/checkpoint 불일치, context 초과 입력, 깨진 checkpoint를 명확히 거부하고 이전 모델로 복구합니다. 종료: 모델 카드에 실제 학습 token 수·데이터 조건·hardware/시간·평가 한계·from-scratch 여부를 기록합니다. GPT-2 호환 구조라는 이유로 원 논문 성능·채팅 품질을 주장하지 않습니다.

## 최종 제출물

모델 구현 commit, CPU 정답 검사, tensor shape/causal mask 설명, data/tokenizer manifest, finite-loss 학습 이력, checkpoint/resume 비교, KFP Run과 artifact 계보, 선택 GPU/DDP 측정, generation API와 모델 카드입니다. CPU tiny 과정만 수행했다면 그 범위를 명시해 완료할 수 있습니다. 124M 장기 사전학습과 원 품질 재현은 별도 목표·평가입니다.

구조 참고: [OpenAI GPT-2 공개 모델 코드](https://github.com/openai/gpt-2/blob/master/src/model.py), [GPT-2 모델 설정](https://github.com/openai/gpt-2/blob/master/src/model.py), [PyTorch DDP 문서](https://docs.pytorch.org/docs/stable/generated/torch.nn.parallel.DistributedDataParallel.html). 실행 예제는 원 코드를 복사하지 않고 직접 구현·검증합니다.
