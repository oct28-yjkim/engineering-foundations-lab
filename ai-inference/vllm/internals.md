# vLLM 내부 동작을 관측과 연결하기

[기본 LAB](labs/README.md) · [고정 소스](references.md)

**그림 0-1. 논리 구조: 요청이 거치는 vLLM 엔진 단계**

```mermaid
flowchart LR
  A["HTTP·validation·tokenizer"] --> B["engine request queue"]
  B --> C["scheduler: token budget·KV block"]
  C --> D["worker·model runner·attention kernel"]
  D --> E["sampling·detokenization·SSE"]
  E --> A
  C <--> K["KV cache manager"]
```

**Prefill**은 입력 token의 K/V와 다음 token 분포를 계산합니다. **Decode**는 이전 KV를 이용해 다음 token을 추가합니다. 이 구분은 요청 단위의 두 거대한 고정 batch를 뜻하지 않습니다. scheduler는 진행 중 sequence와 신규 작업을 token·KV 예산 안에서 배치하고, 완료/취소된 요청의 자원을 반환합니다.

## 1. Continuous batching

고정 batch는 한 묶음의 모든 요청이 끝날 때까지 빈 자리가 남을 수 있습니다. continuous batching은 iteration 경계에서 새 요청을 넣고 완료 요청을 제거합니다. `max-num-seqs`는 한 iteration에서 다룰 sequence의 상한이고 `max-num-batched-tokens`는 token 작업 예산입니다. HTTP connection 수나 client concurrency와 동일하지 않습니다.

V04에서 concurrency를 1→4로 올려 token/s가 늘어도 p95가 나빠질 수 있습니다. 이를 'GPU가 느려졌다'로 끝내지 말고 waiting/running·prefill/decode 구간·입력 길이를 나눕니다. 미측정 구간을 다른 histogram p95의 차로 계산하지 않습니다.

## 2. Paged KV와 prefix reuse

KV는 layer·head별 이전 token 정보를 저장합니다. block table은 논리 token 구간을 물리 저장 block에 연결합니다. 이 구조는 가변 길이 요청의 메모리 사용과 공유를 관리하는 기반입니다. prefix cache는 **동일한 이전 token 문맥의 계산 결과**를 재사용하며 완성 응답을 반환하는 cache가 아닙니다. model·adapter·tokenizer·token prefix가 다르면 같은 문장처럼 보여도 호환 cache라고 볼 수 없습니다.

GPT-2 124M의 단순 FP16 KV payload 근사:

`2(K,V) × 12 layers × 12 heads × 64 head_dim × T tokens × 2 bytes`

T=1024이면 약 36MiB/sequence입니다. weight·activation·allocator·block padding·CUDA graph·runtime 공간은 포함하지 않습니다. prefix 공유나 병렬 분할도 별도입니다. 이 숫자를 전체 VRAM 최소량으로 사용하지 않습니다.

v0.34는 GPU Model Runner V2와 extensible KV cache가 기본인 판본입니다. 이전 블로그의 V1 runner 경로·고정 메모리 기본값을 그대로 사용하지 않습니다. 이 LAB의 `kv-cache-memory-bytes`는 학습자가 cache budget을 명시적으로 제한하기 위한 선택입니다.

## 3. 취소·스케줄링·분산의 경계

- client timeout은 네트워크 관측입니다. server가 abort를 처리하고 KV를 회수했는지는 별도 신호입니다.
- TP는 한 모델의 tensor 연산을 나누고, replica는 여러 독립 모델 사본으로 요청을 분산합니다.
- llm-d의 EPP는 **어느 engine**으로 보낼지 고릅니다. 선택된 vLLM engine의 scheduler가 **어느 token 작업**을 지금 수행할지 고릅니다.
- P/D disaggregation은 두 역할 사이 KV 전송을 요구합니다. 단순 replica 2개는 P/D 분리가 아닙니다.

## 4. 소스 읽기 과제

```bash
git clone --depth 1 --branch v0.34.0 https://github.com/vllm-project/vllm.git ai-inference/vllm/runs/source
cd ai-inference/vllm/runs/source
git rev-parse HEAD
rg -n 'class Scheduler|def schedule' vllm/v1/core
rg -n 'allocate_slots|free|prefix' vllm/v1/core/kv_cache_manager.py
rg -n 'class GPT2|load_weights' vllm/model_executor/models/gpt2.py
rg -n 'abort|cancel' vllm/v1/engine
```

각각 queue→schedule, block 할당/반환, GPT-2 weight loading, abort 처리의 함수 1개와 호출자를 찾습니다. 경로·commit·입력/상태변화·관련 metric을 한 장에 그립니다. kernel을 수정하기 전에 서버 지표가 그 내부 상태를 얼마나 직접 보여 주는지 설명합니다. 태그를 가져온 실제 commit도 보고서에 남깁니다.
