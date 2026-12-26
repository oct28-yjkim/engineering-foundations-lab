# 05. 트랜스포머와 LLM — 효율의 관점에서 다시 보기

[← 04 TinyML](04-tinyml.md) · [학습 순서](../learning-path.md) · [다음: 06 LLM 양자화와 서빙 →](06-llm-deployment.md)

[용어 사전](../glossary.md#05-트랜스포머와-llm) · 원 강의 [Lecture 12 - Transformer and LLM](https://www.youtube.com/watch?v=vQ6YFJ2FlM4) (76분)

입력 길이가 두 배가 되면 일반적인 셀프 어텐션이 비교할 토큰 쌍은 약 네 배가 됩니다. 이미 읽은 토큰의 계산 결과를 보관하는 **KV 캐시**는 두 배로 늘어납니다. 트랜스포머의 각 구성 요소가 연산량과 메모리에 주는 영향을 구분해 봅니다.

이 강의를 마치면:

- 어텐션 softmax(QKᵀ/√d)V의 비용이 왜 O(N²)인지 설명합니다.
- KV 캐시가 없으면 생성 비용이 O(N³)가 되는 이유를 설명하고 LAB으로 속도 차이를 잽니다.
- 공개 모델의 설정값으로 KV 캐시 크기를 계산하고 GQA·FP8의 효과를 확인합니다.
- RoPE·ALiBi·SwiGLU·MoE capacity factor를 한 줄씩 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 토크나이저 | 문장을 낱말 카드로 | 문장을 토큰으로 나눠 번호를 붙이는 프로그램입니다. 110단어가 162토큰이 될 수도 있습니다. |
| QKV 어텐션 | 검색 엔진 | Query와 각 Key를 비교해 참고할 비중을 정하고, 그 비중만큼 Value를 곱해 더합니다. |
| 인과 마스크 | 뒷장 가리기 | 디코더가 미래 토큰을 못 보게 함 |
| Pre-norm | 들어가기 전에 정돈 | 블록 입력에 LayerNorm(RMSNorm). 잔차 통로가 깨끗해 학습 안정 |
| RoPE | 시계 바늘 돌리기 | Q·K를 위치만큼 회전 → 내적이 상대 거리에만 의존 |
| ALiBi | 거리만큼 감점 | 헤드별 기울기로 먼 토큰 점수를 깎음 |
| KV 캐시 | 계산해 둔 인덱스 | 앞 토큰의 K·V를 저장해 재사용 |
| GQA / MQA | 인덱스 공유 | 여러 Query 헤드가 K·V 헤드를 그룹으로(GQA) 또는 하나로(MQA) 공유 |
| MoE | 전문가 회의 | 라우터가 토큰마다 일부 FFN 전문가만 실행 |

## 2. 구조: 디코더 전용 LLM 블록

**그림 5-1. 논리 구조: 디코더 전용 LLM 블록**

```mermaid
flowchart TB
    T["토큰 → 임베딩 룩업"] --> B
    subgraph B["블록 × L"]
      N1["RMSNorm"] --> A["인과 어텐션<br/>RoPE, GQA(KV 헤드 < Q 헤드)"] --> R1["+ 잔차"]
      R1 --> N2["RMSNorm"] --> F["FFN(SwiGLU, 은닉 8/3·D)<br/>또는 MoE(top-k 전문가)"] --> R2["+ 잔차"]
    end
    B --> H["RMSNorm → 선형 head → 다음 토큰 확률"]
```

**그림 5-2. 물리 구조: 생성 중 GPU 메모리에 있는 것**

```mermaid
flowchart TB
    subgraph GPU["GPU HBM"]
        W[("가중치<br/>모든 층, 요청과 무관하게 고정")]
        KV[("KV 캐시<br/>층마다 K·V, 토큰 수에 비례해 증가")]
        ACT[("활성값<br/>현재 토큰의 중간 결과, 작음")]
    end
    SM["SM·텐서코어"] -- "토큰마다 가중치 전체 읽기" --> W
    SM -- "지난 토큰 K·V 읽기, 새 K·V 쓰기" --> KV
    SM --> ACT
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class SM proc
    class W,KV,ACT store
```

변형 세 갈래: 인코더-디코더(T5), 인코더 전용(BERT, 토큰 15% 마스킹), 디코더 전용(GPT). 원조 트랜스포머는 더 적은 학습 연산으로 더 높은 BLEU를 냈고, 지금은 디코더 전용이 표준입니다.

## 3. 동작 흐름: KV 캐시로 토큰 하나 생성

**그림 5-3. 동작 흐름: KV 캐시로 토큰 하나 생성**

```mermaid
sequenceDiagram
    autonumber
    participant U as 새 토큰
    participant L as 각 층
    participant C as KV 캐시
    U->>L: 임베딩
    L->>L: 새 토큰의 q, k, v만 계산 (RoPE는 q·k에 위치 m만큼 회전)
    L->>C: k, v 추가
    C-->>L: 지금까지의 K, V 전체
    L->>L: softmax(q·Kᵀ/√d)·V  → 토큰당 O(N)
    L-->>U: 다음 층 → 마지막 head에서 다음 토큰 샘플
    Note over L,C: 캐시가 없으면 앞 N개를 매번 다시 계산<br/>토큰당 O(N²), 전체 O(N³)
```

Query는 캐시하지 않습니다. 그 토큰이 한 번 쓰고 끝나지만, K·V는 이후 모든 토큰이 다시 씁니다.

## 4. 기능 한눈에

### 위치 인코딩

| 방식 | 원리 | 길이 확장 |
| --- | --- | --- |
| 절대(학습형) | 위치마다 벡터를 더함 | 학습 길이 밖 불가 |
| ALiBi | 어텐션 점수에 −기울기×거리 | 외삽에 비교적 강함 |
| RoPE | d/2개 차원 쌍을 m·θ_i만큼 회전 | 위치 보간(PI)으로 2K → 32K |
| NoPE | 위치 인코딩 없음(인과 마스크가 순서 정보 제공) | 강의 예: Kimi 계열 |

### KV 캐시 크기

토큰당 = 2(K, V) × 층 × KV 헤드 × 헤드 차원 × 바이트. Llama-2-7B(MHA)는 토큰당 512KB, 70B를 MHA로 가정하면 2.5MB라 배치 16 × 4K = 160GB입니다. 긴 문맥·큰 배치에선 캐시가 가중치보다 커집니다. GQA(그룹 8)는 8배 줄이고 정확도는 MHA와 비슷, MQA는 더 줄지만 정확도가 떨어집니다.

### FFN과 모델 계보

- SwiGLU: 행렬 3개, 은닉 8/3·D로 파라미터 8D²를 유지.
- Llama 7B: 은닉 4096, 32헤드, 32층. Llama 2: 문맥 4K, 2T 토큰, 70B에 GQA. Llama 3: 15T 토큰, 405B. Mistral 7B가 Llama 2 13B를 이김. Chinchilla: 모델과 데이터를 함께 키워라.
- 멀티모달: Flamingo(고정 개수 쿼리로 이미지 요약 + 0에서 시작하는 tanh 게이트 cross-attention), PaLM-E(센서를 토큰으로), RT-2(행동을 토큰으로).

### MoE와 capacity factor

총 30B·활성 3B처럼 파라미터는 크게, 토큰당 연산은 작게. 토큰 6개·전문가 3개에서 capacity factor 1이면 전문가당 2개까지만 받고 넘치면 버립니다(드롭). 1.5면 3개.

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　문맥 길이와 캐시 정밀도 → KV 캐시 크기와 생성 속도

1. **Skydive에 요청** “이 실습에서 ‘문맥 길이와 캐시 정밀도’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 5-1. 공개 모델의 KV 캐시 크기’입니다.
3. **결과 확인** **KV 캐시 크기와 생성 속도**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 층 80, KV 헤드 8, 헤드 차원 128, FP16이면 토큰당 KV는 몇 KB인가요?

실행기 계획 · 출력 대조 3 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-inference/efficient-ai/labs/env.sh
```

### LAB 5-1. 공개 모델의 KV 캐시 크기

공개 config의 층·헤드·KV 헤드·헤드 차원으로 계산합니다(배치 1, FP16).

```bash
eff kv-size
```

예상 출력:

<!-- lab: expect -->
```text
KV 캐시 = 2(K,V) x 레이어 x KV헤드 x 헤드차원 x 토큰 x 배치 x 2바이트(fp16)
모델                 L   H  KV    토큰당 KB       8K토큰      32K토큰     128K토큰
llama-3.1-8b      32  32   8       128      1.0GB      4.0GB     16.0GB
llama-3.1-70b     80  64   8       320      2.5GB     10.0GB     40.0GB
qwen3-8b          36  32   8       144      1.1GB      4.5GB     18.0GB
mistral-7b        32  32   8       128      1.0GB      4.0GB     16.0GB
llama-2-7b        32  32  32       512      4.0GB     16.0GB     64.0GB
(배치 1. GQA 없이 KV=H였다면 llama-3.1-8b는 4배)
```

GQA가 없는 Llama-2-7B는 같은 7~8B급인데 토큰당 4배입니다. 128K 문맥이면 캐시 하나가 64GB입니다.

### LAB 5-2. FP8 캐시 + 배치 16

```bash
eff kv-size --model llama-3.1-8b --dtype fp8 --batch 16
```

예상 출력:

<!-- lab: expect -->
```text
KV 캐시 = 2(K,V) x 레이어 x KV헤드 x 헤드차원 x 토큰 x 배치 x 1바이트(fp8)
모델                 L   H  KV    토큰당 KB       8K토큰      32K토큰     128K토큰
llama-3.1-8b      32  32   8        64      8.0GB     32.0GB    128.0GB
(배치 16. GQA 없이 KV=H였다면 llama-3.1-8b는 4배)
```

FP8로 절반이 돼도 배치 16 × 32K면 32GB입니다. 가중치(8B × 2바이트 = 16GB)보다 큽니다. 06강의 PagedAttention·KV 양자화, 08강의 StreamingLLM·DuoAttention이 이 문제를 다룹니다.

### LAB 5-3. KV 캐시 유무로 생성 속도

00강 모델로 프롬프트 128 + 새 토큰 128개를 만듭니다. 캐시 없이는 매 토큰마다 전체를 다시 계산합니다.

```bash
eff kv-decode
```

예상 출력:

<!-- lab: expect -->
```text
KV 캐시 없음: 프롬프트 128 + 새 토큰 128개   21445.7 ms  (    6.0 토큰/s)
KV 캐시 사용: 프롬프트 128 + 새 토큰 128개   11176.8 ms  (   11.5 토큰/s)
```

짧은 길이(256)에서도 3배 넘게 차이 납니다. 길이가 길수록 격차는 더 벌어집니다.

## 6. 제약사항

| 대상 | 제약 | 결과 |
| --- | --- | --- |
| 어텐션 | 길이 N에 O(N²) 연산 | 장문맥에선 희소·선형 어텐션 필요(08·09강) |
| KV 캐시 | 길이·배치·층에 비례하는 메모리 | 동시 요청 수가 메모리로 제한(06강) |
| 절대 위치 임베딩 | 학습 길이 밖 일반화 불가 | RoPE + 보간 또는 장문맥 미세조정 |
| MQA | K·V 표현력 부족 | 대부분 GQA로 절충 |
| MoE | 전문가 부하 불균형, 토큰 드롭 | 보조 손실·capacity factor 조정, 메모리는 전체 파라미터만큼 |
| LAB 5-3 | 작은 모델·짧은 길이 | 비율 차이를 보는 용도 |

## 7. 문제 해결

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| 긴 프롬프트에서 OOM | KV 캐시가 가중치보다 커짐 | 배치·최대 길이 축소, FP8 KV, GQA 모델 선택 |
| 학습 길이 넘으면 출력이 깨짐 | 위치 일반화 실패 | RoPE 스케일링·보간, 08강의 sink 유지 |
| 계산한 KV 크기와 실측이 다름 | 엔진이 블록 단위로 미리 할당 | vLLM은 gpu_memory_utilization만큼 미리 잡음 |
| `--model` 이름 오류 | 표에 없는 모델 | `eff kv-size`로 목록 확인 |

## 8. 확인 문제

1. 층 80, KV 헤드 8, 헤드 차원 128, FP16이면 토큰당 KV는 몇 KB인가요?
2. 위 모델로 배치 8 × 32K 토큰이면 캐시는 몇 GB인가요?
3. 캐시 없이 N토큰을 생성하는 비용이 O(N³)인 이유는?
4. RoPE에서 q_m·k_n이 m−n에만 의존하는 이유를 회전 관점에서 말해 보세요.
5. capacity factor를 1에서 2로 올리면 무엇을 얻고 무엇을 잃나요?

<details><summary>정답 보기</summary>

1. 2 × 80 × 8 × 128 × 2바이트 = 327,680바이트 = 320KB(LAB의 llama-3.1-70b와 같음).
2. 320KB × 32,768 × 8 = 80GiB(1024 기준).
3. 토큰 t마다 길이 t 전체의 어텐션 O(t²)를 다시 계산하므로 1~N까지 합하면 O(N³).
4. q를 mθ, k를 nθ만큼 돌리면 둘의 내적은 각도 차 (m−n)θ에만 의존.
5. 토큰 드롭이 줄어 품질↑, 대신 전문가별 버퍼·패딩이 늘어 메모리·연산 낭비.

</details>
