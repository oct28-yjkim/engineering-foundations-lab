# 02. GPU 메모리 계산 — 몇 장이 필요한가

[코스 홈](../README.md) · [← 01 가속기 선택](01-accelerator-selection.md) · [다음: 03 구매 옵션과 요금 →](03-purchase-options.md)

[용어 사전](../glossary.md) · [튜토리얼: 가속기 선택 가이드 4절](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/xc-selection-guide/)

모델 가중치가 GPU 한 장에 들어가도 여러 사람이 동시에 긴 질문을 보내면 메모리가 부족할 수 있습니다. 추론할 때는 대화마다 쌓이는 KV 캐시를, 학습할 때는 기울기와 중간값을 더해 필요한 GPU 수를 추정합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 가중치 | 교과서 | 파라미터 수 × 바이트(BF16 = 2). 70B면 약 141 GB |
| KV cache | 대화 메모장 | 이미 읽은 토큰의 Key와 Value를 보관합니다. 문장이 길거나 동시 요청이 많을수록 더 많은 공간이 필요합니다. |
| 토큰당 KV | 메모 한 줄 크기 | 2(K,V) × 층 수 × KV head 수 × head_dim × 바이트 |
| 학습 상태 | 교과서 + 연습장 + 채점표 | BF16 가중치 2 + gradient 2 + FP32 마스터 가중치 4 + Adam 모멘트 4+4 = 16 B/param |
| ZeRO-3 / FSDP | 짐을 나눠 들기 | 학습 상태를 GPU N장에 쪼개 저장해 GPU당 1/N로 줄임 |
| gpu_memory_utilization | 작업대 중 내가 쓸 비율 | vLLM이 GPU 메모리의 몇 %를 가져갈지 (기본 0.9) |

## 2. 구조 — 메모리 구성

**그림 2-1. 논리 구조: 추론과 학습의 GPU 메모리 구성**

```mermaid
flowchart LR
    subgraph INFER["추론 GPU 메모리"]
      W1["가중치<br/>params × dtype"] --- K1["KV cache<br/>토큰당 KV × 컨텍스트 × 동시 요청"] --- O1["오버헤드<br/>CUDA 컨텍스트·activation (~5%)"]
    end
    subgraph TRAIN["전체 학습 GPU 메모리"]
      W2["BF16 가중치 2B"] --- G2["gradient 2B"] --- M2["FP32 마스터 4B"] --- A2["Adam m·v 8B"] --- ACT["activation<br/>(배치·시퀀스에 비례)"]
    end
```

**그림 2-2. 물리 구조: 텐서 병렬 2장에 나뉘어 올라간 모델**

```mermaid
flowchart TB
    subgraph G0["GPU 0 HBM"]
        W0["가중치 절반"]
        K0["KV cache (헤드 절반)"]
        O0["활성값 · 작업 공간"]
    end
    subgraph G1["GPU 1 HBM"]
        W1["가중치 나머지 절반"]
        K1["KV cache (나머지 헤드)"]
        O1["활성값 · 작업 공간"]
    end
    G0 <== "NVLink: 층마다 all-reduce" ==> G1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class W0,W1,K0,K1,O0,O1 store
```

## 3. 동작 흐름 — vLLM이 메모리를 나누는 순서

**그림 2-3. 동작 흐름: vLLM이 메모리를 나누는 순서**

```mermaid
sequenceDiagram
    autonumber
    participant V as vLLM
    participant G as GPU (48 GB)
    V->>G: 가중치 로드 (Qwen3-8B BF16 16.4 GB)
    V->>G: 더미 forward로 activation 최댓값 측정
    V->>V: 48 × 0.9 − 16.4 − activation = KV 예산
    V->>G: KV 예산을 16토큰 블록으로 미리 할당 (~11,000 블록)
    Note over V,G: 요청이 오면 블록을 빌려 쓰고, 끝나면 반납 (PagedAttention)
    V-->>V: 블록이 바닥나면 새 요청 대기 → num_requests_waiting 증가
```

KV 블록이 바닥나는 순간이 [클라우드 GPU 서빙 02](../../../ai-inference/cloud-gpu-serving/lessons/02-autoscaling.md)에서 오토스케일 신호로 쓰는 "대기열 증가"입니다.

## 4. 기능 — 공식 정리

| 계산 | 공식 | Llama 3.3 70B 예 |
| --- | --- | --- |
| 가중치 | params × bytes | 70.6B × 2 = 141.2 GB |
| 토큰당 KV | 2 × layers × kv_heads × head_dim × bytes | 2 × 80 × 8 × 128 × 2 = 327,680 B = 320 KiB |
| 요청 1건 KV | 토큰당 KV × 컨텍스트 | 320 KiB × 4,096 = 1.34 GB |
| 전체 학습 | 16 × params (+activation) | 8.2B(Qwen3-8B) × 16 = 131 GB |
| LoRA 학습 | 2 × params + 16 × LoRA params | 16.4 GB + 0.08 GB |
| 최소 GPU 수 | ⌈합계 ÷ GPU 1장 메모리⌉ | 238.5 ÷ 48 → 5장 |

참고: 튜토리얼 가속기 선택 가이드 4절 표는 같은 모델의 4K 요청 1건 KV를 1.07 GB로 적었지만, 위 공식대로 계산하면 1.34 GB입니다. 이 코스는 공식 계산값을 씁니다([검증 기록](../labs/validation.md)).

## 5. LAB — sizing.py로 직접 계산 (비용 $0)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　동시에 처리하는 요청 수 → 가중치와 KV 캐시의 메모리 합계

1. **Skydive에 요청** “이 실습에서 ‘동시에 처리하는 요청 수’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 계산 가능한 값부터 손으로 구하세요. 실제 장비가 필요한 측정은 환경과 비용을 확인하고 추정값과 따로 기록하세요. 첫 실습은 ‘5-1. 추론: 요청 1건 vs 동시 32건’입니다.
3. **결과 확인** **가중치와 KV 캐시의 메모리 합계**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 동시 요청 수를 2배로 늘리면 어떤 항목만 2배가 되나요?

실행기 계획 · 출력 대조 3 / 실행 후 직접 확인 1 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 5-1. 추론: 요청 1건 vs 동시 32건

```bash
cd ai-mlops/gpu-capacity-planning/labs   # 저장소 루트에서
python3 sizing.py infer --model llama-3.3-70b --ctx 4096 --batch 1
python3 sizing.py infer --model llama-3.3-70b --ctx 8192 --batch 32
```

예상 출력:

<!-- lab: expect -->
```text
모델 llama-3.3-70b: 파라미터 70.6B, 층 80, KV head 8, head_dim 128
  가중치 (bf16)                    141.2 GB
  KV cache (bf16, 4096 토큰 × 동시 1)       1.3 GB   (요청 1건 1.34 GB, 토큰당 320 KiB)
  오버헤드 (5%)                    7.1 GB
  합계                                 149.7 GB

인스턴스별 (텐서 병렬로 나눈다고 가정):
  g6.xlarge (L4)               총    24 GB  → 부족 (GPU 7장 필요)
  g5.xlarge (A10G)             총    24 GB  → 부족 (GPU 7장 필요)
  g6e.xlarge (L40S)            총    48 GB  → 부족 (GPU 4장 필요)
  g6.12xlarge (L4x4)           총    96 GB  → 부족 (GPU 7장 필요)
  g6e.12xlarge (L40Sx4)        총   192 GB  → 들어감
  p4d.24xlarge (A100 40GBx8)   총   320 GB  → 들어감
  p5.48xlarge (H100x8)         총   640 GB  → 들어감
  p5en.48xlarge (H200x8)       총  1128 GB  → 들어감
  p6-b200.48xlarge (B200x8)    총  1432 GB  → 들어감
모델 llama-3.3-70b: 파라미터 70.6B, 층 80, KV head 8, head_dim 128
  가중치 (bf16)                    141.2 GB
  KV cache (bf16, 8192 토큰 × 동시 32)      85.9 GB   (요청 1건 2.68 GB, 토큰당 320 KiB)
  오버헤드 (5%)                   11.4 GB
  합계                                 238.5 GB

인스턴스별 (텐서 병렬로 나눈다고 가정):
  g6.xlarge (L4)               총    24 GB  → 부족 (GPU 10장 필요)
  g5.xlarge (A10G)             총    24 GB  → 부족 (GPU 10장 필요)
  g6e.xlarge (L40S)            총    48 GB  → 부족 (GPU 5장 필요)
  g6.12xlarge (L4x4)           총    96 GB  → 부족 (GPU 10장 필요)
  g6e.12xlarge (L40Sx4)        총   192 GB  → 부족 (GPU 5장 필요)
  p4d.24xlarge (A100 40GBx8)   총   320 GB  → 들어감
  p5.48xlarge (H100x8)         총   640 GB  → 들어감
  p5en.48xlarge (H200x8)       총  1128 GB  → 들어감
  p6-b200.48xlarge (B200x8)    총  1432 GB  → 들어감
```

요청 1건일 때는 g6e.12xlarge(192 GB)에 들어가지만 동시 32건 × 8K면 KV가 86 GB로 늘어 넘칩니다. **동시성이 인스턴스 크기를 바꿉니다.**

### 5-2. FP8로 줄이면?

```bash
python3 sizing.py infer --model llama-3.3-70b --ctx 8192 --batch 32 --dtype fp8 --kv-dtype fp8
```

가중치·KV가 모두 절반이 되어 합계 약 119 GB, g6e.12xlarge에 들어갑니다. 정확도 영향은 모델별로 평가해야 합니다.

### 5-3. 학습: 전체 미세 조정 vs LoRA

```bash
python3 sizing.py train --model qwen3-8b --mode full | head -3
python3 sizing.py train --model qwen3-8b --mode lora | head -3
```

예상 출력:

<!-- lab: expect -->
```text
모델 qwen3-8b 전체 미세 조정 (혼합 정밀도 Adam): 16 B/param × 8.2B = 131 GB + activation
  activation 여유 20% 포함 약 157 GB (GPU 1장 기준, 데이터 병렬이면 GPU마다 이만큼)
  ZeRO-3/FSDP로 상태를 N장에 나누면 GPU당 약 157/N GB
모델 qwen3-8b LoRA: 가중치 bf16 16.4 GB + LoRA 5.3M × 16 B = 0.08 GB
  activation 여유 20% 포함 약 20 GB (GPU 1장 기준, 데이터 병렬이면 GPU마다 이만큼)
  ZeRO-3/FSDP로 상태를 N장에 나누면 GPU당 약 20/N GB
```

LoRA는 L4(24 GB) 한 장에도 들어가고, 전체 학습은 ZeRO-3로 8장에 나눠야 GPU당 약 20 GB가 됩니다. [분산 학습 03](../../distributed-training/lessons/03-kuberay-lora.md)이 g6e.12xlarge에서 LoRA를 DP=4로 돌리는 근거입니다.

### 5-4. GPU 한 장에 KV가 얼마나 들어가나

```bash
python3 sizing.py kv-capacity --model qwen3-8b --gpu-gb 48
```

예상 출력:

<!-- lab: expect -->
```text
qwen3-8b: GPU 48.0 GB × 사용률 0.9 − 가중치 16.4 GB = KV용 26.8 GB
  토큰당 KV 144 KiB → 약 182K 토큰 (블록 16토큰이면 약 11,359 블록)
  4K 컨텍스트 요청이면 동시 약 44건
```

### 5-5. 내 모델로 계산하기

Hugging Face의 `config.json`을 받아 쓰면 프리셋에 없는 모델도 계산됩니다(공개 모델은 로그인 불필요).

<!-- lab: skip reason="huggingface.co에서 파일을 내려받음(CI·오프라인 제외)" -->
```bash
curl -sL -o /tmp/config.json https://huggingface.co/Qwen/Qwen3-0.6B/resolve/main/config.json
python3 sizing.py infer --config /tmp/config.json --params 0.6e9 --ctx 4096 --batch 8
```

## 6. 제약사항

| 제약 | 의미 |
| --- | --- |
| activation은 근사 | 추론 5%, 학습 20%는 경험값. 긴 시퀀스·큰 배치 학습은 activation checkpointing 없이 훨씬 커질 수 있음 |
| 텐서 병렬 분할은 완벽하지 않음 | head 수가 TP로 나누어떨어져야 하고, 일부 층은 복제됨. 계산보다 10~20% 여유 권장 |
| MoE는 전체 파라미터 기준 | 활성 파라미터가 작아도 가중치는 전부 메모리에 올라감 |
| GQA·MLA 등 구조 차이 | sizing.py는 GQA(KV head 수)까지 반영. MLA(DeepSeek) 같은 압축 KV는 별도 계산 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| vLLM `No available memory for the cache blocks` | 가중치만으로 사용률 한도를 넘음 | TP 늘리기, FP8, 또는 `--gpu-memory-utilization` 상향 |
| `max_model_len` 관련 오류 | KV 예산으로 최대 컨텍스트 1건도 못 담음 | `--max-model-len` 줄이기 |
| 학습 중 OOM | activation이 예상보다 큼 | 마이크로배치 축소, activation checkpointing, ZeRO-3 |

## 8. 확인 문제

1. Llama 3.3 70B의 토큰당 KV 320 KiB를 공식으로 직접 계산해 보세요.
2. 동시 요청 수를 2배로 늘리면 어떤 항목만 2배가 되나요?
3. 결정표의 "필요 메모리 / GPU 수" 칸을 채우세요.
