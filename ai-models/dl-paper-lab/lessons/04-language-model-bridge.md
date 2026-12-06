# 04. 언어 모델에서 LLM으로 딥다이브 — 다음 토큰 확률과 인과 마스크

[← 03 시퀀스와 어텐션](03-sequence-attention.md) · [학습 순서](../learning-path.md) · [다음 과정: LLM 논문 실험 →](../../llm-paper-lab/README.md)

[용어 사전](../glossary.md#04-언어-모델에서-llm으로) · 원전: [DL04 신경 확률 언어 모델(Bengio 등, 2003)](https://jmlr.org/papers/volume3/bengio03a/bengio03a.pdf) · [DL11 Transformer(2017)](https://arxiv.org/abs/1706.03762) · [DL12 BERT(2018)](https://aclanthology.org/N19-1423.pdf) · [논문 지도](../papers.md)

**한 줄 요약:** 언어 모델은 문장 확률을 `p(x₁…x_T) = Π p(x_t | x_<t)`로 쪼개 **다음 토큰 분류 문제를 위치마다** 풉니다. 정답은 입력을 한 칸 민 것이고, 손실은 위치별 음의 로그 우도(NLL)의 평균, 퍼플렉서티는 그 `exp`입니다. Transformer는 순환 대신 **인과 마스크를 씌운 셀프 어텐션**으로 모든 위치를 한 번에 학습하고, BERT는 마스크를 바꿔 양쪽 문맥을 봅니다.

이 강의를 마치면:

- 시퀀스 `A B C D`에서 위치별 문맥과 정답 표를 만들고, 정답이 입력에 새는 실수를 찾습니다.
- NLL과 퍼플렉서티를 계산하고 균등 추측(어휘 3개 → 3.0)과 비교합니다.
- 인과 마스크 어텐션 가중치 표에서 미래 칸이 0이고 행 합이 1인지, 미래 토큰을 바꿔도 과거 출력이 그대로인지 확인합니다.
- Transformer 블록의 행렬 크기(shape)를 따라가고, 이 과정이 다음 LLM 과정의 어느 모듈로 이어지는지 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 언어 모델 | 다음 단어 맞히기 게임 선수 | 앞 토큰들이 주어졌을 때 다음 토큰의 확률 분포를 내는 모델 |
| 토큰 · 어휘 | 낱말 카드 · 카드 상자 | 모델이 다루는 최소 단위와 그 전체 목록(크기 V) |
| 임베딩(embedding) | 카드마다 붙인 좌표 | 토큰 ID → 학습되는 실수 벡터. V×d 표 한 장 |
| 한 칸 밀기(shift) | 문제와 답을 한 칸씩 어긋나게 놓기 | 입력 `x₁…x_(T−1)`, 정답 `x₂…x_T` |
| NLL | 정답에 준 확률이 낮을수록 큰 벌점 | `−log p(정답)`의 평균. 자연로그 기준 |
| 퍼플렉서티(perplexity) | 매번 몇 개 중에서 고르는 셈인가 | `exp(평균 NLL)`. 균등 추측이면 어휘 크기와 같음 |
| 셀프 어텐션 | 모든 단어가 서로를 훑어보기 | 쿼리(Q)·키(K)·값(V)로 위치 간 가중 평균을 계산 |
| 인과 마스크(causal mask) | 시험지 뒷장 가리기 | 위치 t가 t보다 뒤의 키를 못 보도록 점수를 −∞로 |
| 멀티헤드 | 여러 명이 각자 다른 관점으로 훑기 | 어텐션을 h개 부분 공간에서 따로 계산해 이어 붙임 |
| 디코더 전용 · 인코더 전용 | 받아쓰기 선수 · 빈칸 채우기 선수 | GPT류(인과 마스크, 다음 토큰) · BERT류(양방향, 가려진 토큰 맞히기) |

## 2. 구조

**물리 구조: 해당 없음** — 이 강의의 LAB은 [01 강의 그림 1-1](01-backprop-optimization.md#2-1-물리-구조-학습-한-step이-쓰는-메모리)과 같은 python3 프로세스 하나에서 작은 RNN과 4×4 어텐션만 계산합니다. 대신 실제 규모에서 메모리가 어디에 드는지는 아래 표로 정리합니다.

| 메모리 항목 | 크기 | 길이 T를 두 배로 하면 |
| --- | --- | --- |
| 임베딩 표 | V × d | 그대로 |
| 층별 활성값 | 배치 × T × d | 2배 |
| 어텐션 점수(헤드마다) | 배치 × T × T | 4배. FlashAttention은 이 행렬을 메모리에 다 만들지 않음([LLM M06](../../llm-paper-lab/lessons/03-efficient-inference.md)) |
| 생성 때 KV 캐시 | 층 × 2 × T × d | 2배 |

### 2-1. 논리 구조: 언어 모델 학습 데이터 흐름

**그림 4-1. 논리 구조: 토큰에서 손실까지**

```mermaid
flowchart LR
    TOK["토큰 ID<br/>x₁ … x_(T−1)"] -->|"표 조회"| EMB[("임베딩 표<br/>V × d")]
    EMB -->|"T × d"| BODY["본체<br/>RNN 또는 Transformer 블록 N개"]
    BODY -->|"T × d"| HEAD["출력층<br/>d → V"]
    HEAD -->|"logit T × V"| SM["softmax"]
    TGT["정답 = 한 칸 민 토큰<br/>x₂ … x_T"] -->|"위치별 정답"| LOSS["평균 NLL"]
    SM -->|"p(정답)"| LOSS
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class BODY,HEAD,SM,LOSS proc
    class EMB store
    class TOK,TGT ext
```

### 2-2. 논리 구조: 디코더 전용 Transformer 블록

**그림 4-2. 논리 구조: 블록 하나와 행렬 크기(T=시퀀스 길이, d=모델 차원, h=헤드 수)**

```mermaid
flowchart LR
    X["입력 X<br/>T × d"] -->|"W_Q · W_K · W_V"| QKV["Q · K · V<br/>헤드마다 T × d/h"]
    QKV -->|"QKᵀ / √(d/h)"| S["점수<br/>T × T"]
    S -->|"미래 칸 −∞"| MASK["인과 마스크"]
    MASK -->|"행마다 합 1"| A["softmax 가중치<br/>T × T"]
    A -->|"× V"| O["헤드 출력<br/>T × d/h"]
    O -->|"h개 이어 붙이고 W_O"| MH["멀티헤드 출력<br/>T × d"]
    MH -->|"더하기 + 정규화"| R1["잔차 1"]
    X -.->|"잔차 연결"| R1
    R1 -->|"d → 4d → d"| FFN["피드포워드"]
    FFN -->|"더하기 + 정규화"| R2["블록 출력<br/>T × d"]
    R1 -.->|"잔차 연결"| R2
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class QKV,S,A,O,MH,R1,FFN,R2 proc
    class MASK ctrl
```

| 구성 요소 | 하는 일 | 이어지는 개념 |
| --- | --- | --- |
| 임베딩 + 위치 정보 | 토큰과 위치를 벡터로. 어텐션은 순서를 모르므로 위치 정보가 필요 | 원문은 사인파 위치 인코딩, 최근 LLM은 RoPE 등 |
| 셀프 어텐션 | 위치마다 앞쪽 위치들의 가중 평균 | 03 강의의 어텐션을 인코더-디코더 사이가 아니라 시퀀스 자기 자신에 적용 |
| 인과 마스크 | 미래 차단. 학습 때 모든 위치를 한 번에 계산하면서도 다음 토큰 문제를 유지 | BERT는 이 마스크가 없음 |
| 피드포워드 | 위치마다 독립인 2층 MLP | 파라미터의 약 2/3가 여기 |
| 잔차 연결 + 정규화 | 깊은 층에서도 기울기 유지(02 강의 LAB 2-4) | 원문은 더한 뒤 정규화, 최근 모델은 앞에서 정규화 |

[Transformer 원문](https://arxiv.org/abs/1706.03762)은 번역용 **인코더-디코더**입니다. GPT류 LLM은 그중 디코더 쪽만 쌓은 구조이고, 교차 어텐션이 없습니다.

## 3. 동작 흐름

**그림 4-3. 동작 흐름: 학습은 모든 위치를 한 번에, 생성은 한 토큰씩**

```mermaid
sequenceDiagram
    autonumber
    participant D as 데이터
    participant M as 디코더 전용 모델
    participant C as KV 캐시
    participant L as 손실
    alt 학습 (teacher forcing)
        D->>M: 입력 x₁ … x_(T−1) 전체
        M->>M: 인과 마스크로 위치 t는 x₁ … x_t만 봄
        M->>L: T−1개 위치의 logit
        D->>L: 정답 x₂ … x_T
        L-->>M: 평균 NLL backward
    else 생성
        D->>M: 프롬프트
        M->>C: 프롬프트의 K, V 저장
        loop 정지 토큰 또는 최대 길이까지
            M->>M: 새 토큰 1개의 Q로 캐시된 K, V 전체에 어텐션
            M->>C: 새 토큰의 K, V 추가
            M->>D: 다음 토큰 출력 (탐욕·샘플링)
        end
    end
```

1. 학습 때는 정답 시퀀스가 통째로 있으므로 인과 마스크만 씌우면 T−1개 다음 토큰 문제를 **한 번의 순전파**로 풉니다. RNN처럼 시점을 순서대로 돌 필요가 없어 GPU 병렬화가 쉽습니다.
2. 생성 때는 다음 토큰을 알아야 그다음을 계산할 수 있어 한 토큰씩 진행합니다. 앞 토큰의 K·V는 변하지 않으므로 KV 캐시에 저장해 재사용합니다.
3. 마스크를 softmax **앞**에서 −∞로 넣어야 행 합이 1로 유지됩니다. softmax 뒤에 미래 칸만 0으로 지우면 합이 1보다 작아집니다(LAB 4-1 마지막 줄).

## 4. 기능 한눈에

| 기능 | 이 LAB(lab.py) | PyTorch 대응 |
| --- | --- | --- |
| 다음 토큰 정답 만들기 | `RNN.loss`의 `tokens[:-1]`, `tokens[1:]` | `logits[:, :-1]`, `labels[:, 1:]` |
| 교차 엔트로피(NLL) | `cross_entropy(logits, target)` | `torch.nn.CrossEntropyLoss` ([문서](https://docs.pytorch.org/docs/stable/generated/torch.nn.CrossEntropyLoss.html): 기본 `ignore_index=-100`, 무시한 정답을 뺀 평균) |
| 퍼플렉서티 | `exp(nll)` (`--show lm`) | `torch.exp(loss)` |
| 인과 마스크 어텐션 | `causal_attention(xs)` Q=K=V=X, 헤드 1개 | `torch.nn.functional.scaled_dot_product_attention(q, k, v, is_causal=True)` |
| 멀티헤드 · 블록 | 없음 | `torch.nn.MultiheadAttention`, `torch.nn.TransformerDecoderLayer` |
| 단계별 보기 | `lab.py --show lm` | — |

## 5. LAB

저장소 루트에서 실행합니다. python3만 쓰고 비용은 0원입니다.

### LAB 4-1. 정답 표, NLL·퍼플렉서티, 인과 마스크 어텐션

```bash
python3 -B ai-models/dl-paper-lab/labs/lab.py --show lm
```

<!-- lab: expect -->
```text
[다음 토큰 정답 만들기] 시퀀스 A B C D
위치  보는 문맥     정답
  0   A           B
  1   A B         C
  2   A B C       D
[NLL과 퍼플렉서티] 어휘 3개
  균등 추측: NLL = ln 3 = 1.0986, PPL = 3.00
  학습한 RNN(보류 시퀀스): NLL = 0.0501, PPL = exp(NLL) = 1.0514
[인과 마스크 어텐션] T=4, d=2, 행=쿼리 위치, 열=키 위치
  t=0  [1.000, 0.000, 0.000, 0.000]  합=1.000
  t=1  [0.330, 0.670, 0.000, 0.000]  합=1.000
  t=2  [0.248, 0.248, 0.503, 0.000]  합=1.000
  t=3  [0.283, 0.098, 0.139, 0.480]  합=1.000
  마지막 토큰만 바꿨을 때 t=0..2 출력 차이 = 0.0
  잘못된 마스크(softmax 뒤에 미래 칸만 0) t=1 합 = 0.546
```

- **정답 표**: 위치 2의 정답 D는 그 위치의 문맥(A B C)에 없어야 합니다. 문맥에 D가 들어가면 모델은 답을 베껴 손실이 0에 가까워지지만 생성은 못 합니다.
- **NLL·퍼플렉서티**: 균등 추측은 3개 중 하나를 고르는 셈(PPL 3.00)이고, 03 강의에서 학습한 RNN은 PPL 1.05로 거의 확신합니다. 퍼플렉서티는 **같은 토크나이저·같은 평가 데이터**에서만 비교합니다.
- **어텐션 표**: 행 t의 t보다 오른쪽 칸이 모두 0이고, 행 합이 1입니다. 마지막 토큰을 `[9, 9]`로 바꿔도 위치 0~2 출력 차이가 0이면 미래가 새지 않습니다.
- **잘못된 마스크**: softmax 뒤에 미래 칸만 0으로 지우면 위치 1의 합이 0.546이 됩니다. 다른 계산이 되어 버립니다.

### LAB 4-2. 과정 마무리 판정

이 코스의 실험 4개(역전파, 최적화, 합성곱, 시퀀스)를 모두 다시 돌려 PASS를 확인합니다.

```bash
source ai-models/dl-paper-lab/labs/env.sh
lab_check
```

<!-- lab: expect -->
```text
OK: 실험 4개 모두 PASS
```

이어서 [LLM 논문 실험 M01](../../llm-paper-lab/lessons/01-transformers-scaling.md)의 `attention` 실험이 같은 인과 마스크를 더 많은 불변식(접두사 불변, 미래 누출 반례, 키 패딩, 정규화)으로 검사합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 한 칸 밀기 실수는 작은 모델에서도 치명적 | 정답이 입력에 들어가면 손실만 낮아지고 생성은 실패 | 입력·정답 표를 출력해 위치별로 대조 |
| 패딩 토큰은 손실에서 빼야 함 | 패딩을 맞히는 쉬운 문제가 평균을 끌어내림 | 정답을 `-100`(`ignore_index`)으로, 평균 분모는 유효 토큰 수 |
| 퍼플렉서티는 토크나이저가 다르면 비교 불가 | 토큰 길이·어휘가 다르면 단위가 다름 | 같은 토크나이저·평가 데이터·마스크로만 비교. 다르면 바이트당 비트 등으로 |
| 퍼플렉서티가 낮다고 지시 수행·사실성이 좋은 것은 아님 | 다음 토큰 예측력만 잼 | 과제별 평가([LLM M12 평가](../../llm-paper-lab/lessons/06-evaluation.md)) |
| 어텐션 점수 메모리는 T²에 비례 | 위치 쌍마다 점수 하나 | FlashAttention·슬라이딩 윈도우, 길이 제한 |
| 어텐션은 순서를 모름 | 가중 평균은 위치를 섞어도 같은 결과 | 위치 인코딩(사인파, RoPE 등)을 반드시 추가 |
| BERT 손실을 GPT처럼 쓰면 안 됨 | BERT는 양방향 문맥으로 가려진 토큰(15%)을 맞힘, 다음 토큰 생성용이 아님 | 목적이 생성이면 디코더 전용, 분류·검색 임베딩이면 인코더 전용 |
| 이 LAB은 RNN과 4×4 어텐션까지 | 원리 확인용, Transformer 학습기 없음 | 전체 구현은 [CMU 10-414 Transformer](../../../ai-mlops/dl-systems/lessons/10-transformers.md), [CME295 01강](../../cme295/lessons/01-transformers.md) |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령·방법 |
| --- | --- | --- |
| 학습 손실이 거의 0인데 생성이 엉망 | 정답이 입력에 샘(한 칸 밀기 누락), 마스크 누락 | 정답 표 출력, 마지막 토큰만 바꿔 앞 출력 비교(LAB 4-1) |
| 손실이 ln V에서 안 내려감 | 정답 정렬이 한 칸 더 밀림, 학습률 | 작은 배치 하나에 과적합되는지 확인 |
| 배치 크기를 바꾸니 손실이 달라짐 | 패딩이 손실 분모에 포함됨 | 유효 토큰 수로 나누는지, `ignore_index` 확인 |
| 어텐션 행 합이 1이 아님 | softmax 뒤에 마스크 | 마스크를 점수에 −∞로 넣고 softmax |
| 긴 입력에서 메모리 부족 | T×T 점수 행렬 | 길이별 메모리 측정, `scaled_dot_product_attention` 사용 |

## 확인 문제

1. 시퀀스 `[A, B, C, D]`로 다음 토큰 학습을 할 때 입력과 정답은 각각 무엇입니까?
2. 어휘 50,000개를 균등하게 추측하는 모델의 퍼플렉서티는 얼마입니까?
3. T=4 인과 마스크 어텐션에서 위치 1의 가중치 중 0이어야 하는 칸은 어디입니까?
4. 어텐션 점수 메모리가 시퀀스 길이 T에 대해 어떻게 늘어납니까?
5. BERT와 GPT의 학습 목적은 어떻게 다릅니까?

<details>
<summary>답</summary>

1. 입력 `[A, B, C]`, 정답 `[B, C, D]`. 위치 t의 정답은 입력 t+1번째 토큰입니다.
2. 50,000. 균등 추측의 NLL은 ln 50,000이고, `exp`하면 어휘 크기가 됩니다.
3. 키 위치 2와 3(자기보다 뒤).
4. T²에 비례합니다. 길이가 두 배면 4배.
5. GPT는 인과 마스크로 앞 토큰만 보고 다음 토큰을 맞힙니다. BERT는 일부 토큰을 가리고 양쪽 문맥을 모두 봐서 가려진 토큰을 맞힙니다.

</details>

## 다음 과정으로

| 여기서 넘겨주는 개념 | 다음 LLM 모듈 | 새로 배울 것 |
| --- | --- | --- |
| 임베딩·인과 어텐션·NLL | [M01–02 구조·스케일링](../../llm-paper-lab/lessons/01-transformers-scaling.md) | 디코더 전용, 문맥 내 학습, 계산·데이터 예산 |
| 파라미터·기울기·옵티마이저 상태 | [M03–05 적응·정렬](../../llm-paper-lab/lessons/02-adaptation-alignment.md) | 고정·학습 파라미터, 선호 데이터, 기준 모델 |
| 활성값·시퀀스 메모리 | [M06–07 추론 최적화](../../llm-paper-lab/lessons/03-efficient-inference.md) | KV 캐시, IO, 배치 서빙, 추측 디코딩 |
| 표현과 평가 분리 | [M08–09 검색·문맥](../../llm-paper-lab/lessons/04-retrieval-context.md) | 검색 품질과 생성 품질, 문맥 예산 |
| 지표·반례·실패 기록 | [M10–14 추론·평가·연구](../../llm-paper-lab/lessons/05-reasoning-agents.md) | 도구 실행, 오염, 독립 평가, 재현 패키지 |

Transformer 논문은 이 과정의 DL11과 LLM 과정의 P01에 함께 나옵니다. 여기서는 계산 구조와 정보 경계를, LLM 과정에서는 학습·규모·사용 조건을 봅니다. 같은 논문이므로 한 편으로 셉니다.

---

[← 03 시퀀스와 어텐션](03-sequence-attention.md) · [학습 순서](../learning-path.md) · [다음 과정: LLM 논문 실험 →](../../llm-paper-lab/README.md)
