# 03. 시퀀스와 어텐션 딥다이브 — 같은 가중치를 시간에 나눠 쓰기

[← 02 합성곱과 일반화](02-convolution-regularization.md) · [학습 순서](../learning-path.md) · [다음: 04 언어 모델에서 LLM으로 →](04-language-model-bridge.md)

[용어 사전](../glossary.md#03-시퀀스와-어텐션) · 원전: [DL03 LSTM(1997)](https://www.bioinf.jku.at/publications/older/2604.pdf) · [DL05 Seq2Seq(2014)](https://arxiv.org/abs/1409.3215) · [DL06 Bahdanau 어텐션(2014)](https://arxiv.org/abs/1409.0473) · [논문 지도](../papers.md)

기호를 하나씩 읽는 RNN은 같은 계산을 반복하며 앞서 읽은 정보를 다음 단계로 넘깁니다. 처음 본 기호가 마지막 예측에 영향을 주려면 몇 단계를 거쳐야 할까요? LSTM이 정보를 유지하는 방식과 어텐션이 과거의 값을 직접 참고하는 방식을 비교합니다.

이 강의를 마치면:

- 3개 기호가 반복되는 시퀀스를 작은 RNN으로 학습하고, teacher forcing 평가와 생성 결과를 따로 읽습니다.
- 앞부분이 같은 두 입력의 앞부분 출력이 정확히 같은지(인과성) 확인합니다.
- 순환 가중치의 크기에 따라 기울기가 사라지거나 커지는 것을 시점별 숫자로 봅니다.
- LSTM 게이트와 어텐션이 각각 어떤 정보 경로를 추가하는지 그림으로 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 시퀀스 | 한 줄로 늘어선 구슬 | 순서가 있는 토큰 목록. 이 LAB은 기호 0·1·2 |
| 순환 신경망(RNN) | 매 페이지 요약 메모를 다음 페이지로 넘기며 읽기 | `h_t = tanh(W_x·x_t + W_h·h_(t−1) + b)`. 같은 W를 모든 시점에 사용 |
| 은닉 상태(hidden state) h | 넘겨주는 요약 메모 | 지금까지 본 입력을 담은 고정 크기 벡터. 이 LAB은 4칸 |
| 펼치기(unroll) | 메모 넘기는 과정을 한 장에 다 그리기 | 시점 T개를 T층 신경망처럼 나열 |
| BPTT | 펼친 그림 위의 역전파 | 시점 T에서 1로 내려가며 같은 W에 기울기를 더함 |
| 기울기 소실·폭발 | 귓속말 전달이 끝에 가면 사라지거나 부풀기 | 시점마다 `W_h`와 `tanh` 미분이 곱해져 0이나 무한대로 |
| teacher forcing | 받아쓰기 연습 때 정답 앞부분을 보여 주기 | 학습·평가 때 이전 시점 **정답** 토큰을 입력 |
| 생성(rollout) | 혼자 이어서 쓰기 | 모델이 낸 토큰을 다음 입력으로 다시 넣음 |
| 인과성(causality) | 미래 페이지를 미리 보지 않기 | 시점 t 출력은 t까지의 입력에만 의존 |
| LSTM | 메모 옆에 지우개·연필 달린 노트 | 셀 상태와 입력·출력(이후 망각) 게이트로 정보를 오래 유지 |
| 인코더-디코더 | 통역사가 다 듣고 나서 말하기 | 입력 시퀀스를 상태로 요약(인코더) → 출력 시퀀스 생성(디코더) |
| 어텐션(attention) | 말하면서 원문의 필요한 부분을 다시 보기 | 디코더 시점마다 인코더 상태들의 가중 평균을 새로 계산 |

## 2. 구조

### 2-1. 물리 구조: BPTT가 붙잡는 메모리

**그림 3-1. 물리 구조: RNN 학습 중 python3 프로세스의 메모리**

```mermaid
flowchart TB
    USER["학습자 셸<br/>python3 -B lab.py --lab sequence"]
    subgraph HOST["호스트 (CPU)"]
        subgraph PROC["python3 프로세스"]
            LOOP["학습 루프<br/>Adam 100 step"]
            P[("파라미터 47개<br/>W_x 12 · W_h 16 · W_y 12 · b 7<br/>모든 시점이 공유")]
            ACT[("시점별 은닉 상태·logit<br/>T개, 길이에 비례")]
            G[("기울기 47개<br/>시점별 기여 합산")]
            S[("Adam 상태 m·v<br/>94개")]
        end
    end
    USER -->|"실행"| LOOP
    LOOP -->|"순전파 t=1..T: 저장"| ACT
    P -->|"매 시점 같은 값 읽기"| ACT
    ACT -->|"역전파 t=T..1: += 누적"| G
    G -->|"step"| S
    S -->|"갱신"| P
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class LOOP proc
    class P,ACT,G,S store
    class USER ext
```

| 메모리 | 시퀀스 길이 T에 따라 | 줄이는 방법 |
| --- | --- | --- |
| 파라미터·기울기·옵티마이저 상태 | 그대로(47 + 47 + 94개) | — |
| 시점별 은닉 상태·logit | T에 비례. 역전파가 끝날 때까지 모두 보관 | truncated BPTT(k 시점마다 그래프를 끊음), 체크포인팅(일부만 저장하고 다시 계산) |

### 2-2. 논리 구조: 펼친 RNN

**그림 3-2. 논리 구조: 3시점으로 펼친 Elman RNN**

```mermaid
flowchart LR
    X1["x₁"] -->|"W_x"| H1["h₁"]
    X2["x₂"] -->|"W_x"| H2["h₂"]
    X3["x₃"] -->|"W_x"| H3["h₃"]
    H0["h₀ = 0<br/>시퀀스마다 초기화"] -->|"W_h"| H1
    H1 -->|"W_h (같은 값)"| H2
    H2 -->|"W_h (같은 값)"| H3
    H1 -->|"W_y"| Y1["logit₁ → x₂ 예측"]
    H2 -->|"W_y"| Y2["logit₂ → x₃ 예측"]
    H3 -->|"W_y"| Y3["logit₃ → x₄ 예측"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class H1,H2,H3 proc
    class X1,X2,X3 ext
```

| 구성 요소 | 하는 일 | 이 LAB 크기 |
| --- | --- | --- |
| 입력 가중치 `W_x` | 원-핫 토큰을 은닉 공간으로 | 4×3 |
| 순환 가중치 `W_h` | 이전 상태를 다음 상태로 전달. **모든 시점이 공유** | 4×4 |
| 출력 가중치 `W_y` | 은닉 상태 → 다음 토큰 logit | 3×4 |
| 초기 상태 `h₀` | 시퀀스마다 0으로 초기화 | 4칸 |

### 2-3. 논리 구조: 인코더-디코더와 어텐션

**그림 3-3. 논리 구조: 어텐션을 쓰는 인코더-디코더**

```mermaid
flowchart LR
    SRC["입력 시퀀스"] -->|"인코딩"| E1["인코더 상태 e₁"]
    SRC -->|"인코딩"| E2["인코더 상태 e₂"]
    SRC -->|"인코딩"| E3["인코더 상태 e₃"]
    D["디코더 상태 s_t"] -->|"점수 score(s_t, e_i)"| W["가중치 α_t<br/>softmax, 합 1"]
    E1 -->|"비교 대상"| W
    E2 -->|"비교 대상"| W
    E3 -->|"비교 대상"| W
    W -->|"Σ α_i·e_i"| C["문맥 벡터 c_t"]
    C -->|"다음 토큰 생성"| OUT["출력 토큰 y_t"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class E1,E2,E3,D,W,C proc
    class SRC,OUT ext
```

[Seq2Seq](https://arxiv.org/abs/1409.3215)는 인코더의 마지막 상태 하나만 디코더에 넘겨 긴 문장에서 정보가 병목에 걸렸습니다. [Bahdanau 어텐션](https://arxiv.org/abs/1409.0473)은 디코더 시점마다 모든 인코더 상태를 다시 보게 해 이 병목을 없앴고, 04 강의의 Transformer는 순환 없이 어텐션만으로 시퀀스를 처리합니다.

## 3. 동작 흐름

### 3-1. 순전파와 BPTT

**그림 3-4. 동작 흐름: 시퀀스 하나의 학습 step**

```mermaid
sequenceDiagram
    autonumber
    participant T as 학습 루프
    participant R as RNN (W_x, W_h, W_y)
    participant M as 은닉 상태 메모리
    participant G as 기울기
    T->>R: h₀ = 0, 시퀀스 [0,1,2,0,…]
    loop t = 1 … T
        R->>M: h_t = tanh(W_x·x_t + W_h·h_(t−1) + b) 저장
        R->>T: logit_t, 다음 토큰과 교차 엔트로피
    end
    T->>G: 평균 손실 backward
    loop t = T … 1
        M->>G: dL/dh_t = (t 시점 손실 몫) + (t+1에서 W_h로 돌아온 몫)
        G->>G: dL/dW_h += dL/dh_t · tanh' · h_(t−1)ᵀ
    end
    Note over G: 같은 W_h에 T개 시점의 기여가 모두 더해짐
```

`dL/dh_t`가 한 시점 거슬러 갈 때마다 `W_hᵀ · diag(tanh')`가 곱해집니다. 이 곱의 크기가 1보다 작으면 먼 시점의 기울기가 지수적으로 사라지고, 크면 커집니다([Pascanu 등, 2013](https://arxiv.org/abs/1211.5063)).

### 3-2. teacher forcing과 생성

**그림 3-5. 동작 흐름: 같은 모델의 두 가지 입력 방식**

```mermaid
sequenceDiagram
    autonumber
    participant D as 데이터 (정답 시퀀스)
    participant R as RNN
    participant O as 출력
    alt teacher forcing (학습·평가)
        D->>R: 시점 t의 정답 토큰
        R->>O: 다음 토큰 예측
        Note over R,O: 틀려도 다음 입력은 다시 정답
    else 생성 (rollout)
        D->>R: 시작 토큰 하나
        loop 12번
            R->>O: 다음 토큰 예측
            O->>R: 예측을 다음 입력으로
        end
        Note over R,O: 한 번 틀리면 오류가 다음 입력으로 이어짐
    end
```

teacher forcing 정확도가 높아도 생성은 실패할 수 있습니다. 두 결과는 따로 기록합니다.

## 4. 기능 한눈에

| 기능 | 이 LAB(lab.py) | PyTorch 대응 |
| --- | --- | --- |
| Elman RNN | `RNN(vocabulary=3, hidden=4)` | `torch.nn.RNN(nonlinearity="tanh")` |
| 다음 토큰 손실 | `RNN.loss(tokens)` 입력 `tokens[:-1]`, 정답 `tokens[1:]` | `torch.nn.CrossEntropyLoss` |
| 안정한 교차 엔트로피 | `cross_entropy` 최댓값을 빼고 log-sum-exp | `CrossEntropyLoss`가 내부 처리 |
| BPTT | 시퀀스 전체 그래프에 `backward()` | 같음. truncated는 `h = h.detach()` |
| 기울기 자르기 | 없음 | `torch.nn.utils.clip_grad_norm_` (기본 2-노름) |
| LSTM · GRU | 없음 | `torch.nn.LSTM`, `torch.nn.GRU` |
| 단계별 보기 | `lab.py --show rnn·vanish` | — |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　이전 시점의 입력과 참조 범위 → 다음 예측에 반영되는 정보

1. **Skydive에 요청** “이 실습에서 ‘이전 시점의 입력과 참조 범위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 3-1. RNN 학습, teacher forcing, 생성, 인과성’입니다.
3. **결과 확인** **다음 예측에 반영되는 정보**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 길이 10 시퀀스로 RNN을 펼치면 W&#95;h는 몇 번 쓰이고, dL/dW&#95;h는 어떻게 계산됩니까?

실행기 계획 · 출력 대조 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

저장소 루트에서 실행합니다. python3만 쓰고 비용은 0원입니다.

### LAB 3-1. RNN 학습, teacher forcing, 생성, 인과성

학습 시퀀스 `0,1,2,0,1,2,…`(길이 10)로 학습하고, 위상과 길이가 다른 보류 시퀀스로 평가합니다.

```bash
python3 -B ai-models/dl-paper-lab/labs/lab.py --show rnn
```

<!-- lab: expect -->
```text
Elman RNN: 어휘 3, 은닉 4, 파라미터 47개, Adam lr=0.04
학습 시퀀스 [0, 1, 2, 0, 1, 2, 0, 1, 2, 0]
step  교차 엔트로피
   0  1.0965
  20  0.0652
  40  0.0097
  60  0.0053
  80  0.0040
 100  0.0032
[teacher forcing] 매 시점 정답 토큰을 입력
  보류 시퀀스 [1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1]
  다음 토큰 예측 [2, 0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1]
  맞힘 12/12
[생성] 자기 예측을 다음 입력으로
  [0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2, 0]
[인과성] [0,1,2,0]과 [0,1,1,1]은 앞 2개가 같음
  앞 2개 시점 출력 차이 = 0.0
```

- 교차 엔트로피가 1.0965(= 균등 추측 ln 3 ≈ 1.0986 근처)에서 0.0032로 줄었습니다.
- teacher forcing으로 12개 중 12개를 맞히고, 혼자 생성한 13개도 `0,1,2` 반복을 지킵니다.
- `[0,1,2,0]`과 `[0,1,1,1]`은 앞 2개가 같으므로 앞 2개 시점 출력 차이가 정확히 0입니다. 미래 입력이 섞이는 구현이면 0이 아닙니다.
- 이 규칙은 직전 토큰 하나만 보면 풀리므로 **긴 기억을 증명하지는 않습니다.** 긴 기억을 시험하려면 "먼 과거 토큰에 따라 정답이 달라지는" 지연 복사 같은 과제가 필요합니다.

### LAB 3-2. 기울기 소실과 폭발을 시점별로 보기

마지막 시점 손실이 각 시점 은닉 상태에 주는 기울기 크기를 `W_h` 배율을 바꿔 가며 잽니다.

```bash
python3 -B ai-models/dl-paper-lab/labs/lab.py --show vanish
```

<!-- lab: expect -->
```text
마지막 시점 손실이 각 시점 은닉 상태 h_t에 주는 기울기 크기 |dL/dh_t|
길이 12 시퀀스, 초기화 직후 RNN, W_h에 배율 s를 곱함
[s=0.5] t=12 -> t=1
  1.8e-01 3.0e-02 9.3e-03 3.2e-03 9.5e-04 2.9e-04 8.8e-05 2.5e-05 7.4e-06 2.3e-06 6.4e-07 1.9e-07
[s=1] t=12 -> t=1
  1.8e-01 6.0e-02 3.8e-02 2.6e-02 1.6e-02 9.7e-03 5.9e-03 3.4e-03 2.0e-03 1.2e-03 7.0e-04 4.2e-04
[s=2] t=12 -> t=1
  1.8e-01 1.3e-01 1.6e-01 2.2e-01 2.7e-01 3.3e-01 4.0e-01 4.5e-01 5.4e-01 6.7e-01 7.6e-01 9.2e-01
[s=8] t=12 -> t=1
  2.0e-01 2.9e-04 4.0e-07 1.9e-09 1.0e-11 3.8e-14 8.3e-17 1.6e-19 4.4e-22 3.4e-24 3.6e-24 8.7e-24
```

| 배율 s | 12시점 거슬러 간 기울기 | 해석 |
| --- | --- | --- |
| 0.5 | 0.18 → 1.9e-07 | `W_h`가 작아 매 시점 줄어듦(소실) |
| 1 | 0.18 → 4.2e-04 | 기본 초기화도 천천히 소실 |
| 2 | 0.18 → 0.92 | 매 시점 조금씩 커짐(폭발 방향) |
| 8 | 0.20 → 8.7e-24 | `W_h`가 너무 커서 `tanh`가 ±1에 붙고(포화) 미분이 0에 가까워져 오히려 소실 |

가중치를 키운다고 소실이 해결되지 않습니다. LSTM은 셀 상태를 더하기로 넘기는 경로(그림 2-2의 잔차 연결과 같은 원리)를 추가해 이 곱의 사슬을 피합니다.

### LAB 3-3. 판정 실행

47개 파라미터 전부의 중앙차분(BPTT 검산), 보류 시퀀스 12/12, 인과성, 생성 결과를 한 번에 검산합니다.

```bash
python3 -B ai-models/dl-paper-lab/labs/lab.py --lab sequence
```

<!-- lab: expect match=regex -->
```text
"lab": "sequence".*"status": "PASS"
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| BPTT 메모리는 시퀀스 길이에 비례 | 모든 시점의 은닉 상태를 역전파까지 보관 | truncated BPTT(`detach`), 체크포인팅 |
| truncated BPTT는 끊긴 지점 너머 기울기를 못 봄 | 그래프를 끊었으므로 | k를 가장 긴 의존 거리보다 길게, 또는 LSTM·어텐션 |
| 시퀀스 사이에 은닉 상태가 남으면 안 됨 | 독립 시퀀스끼리 정보가 새고 평가가 실행 순서에 의존 | 시퀀스마다 `h₀ = 0`. 이어지는 긴 문서만 상태를 넘기되 `detach` |
| 기울기 자르기는 폭발만 막음 | 노름 상한일 뿐, 소실·잘못된 정답 정렬은 못 고침 | 자르기 전후 노름을 기록하고 정답 위치를 따로 검사 |
| teacher forcing과 생성은 다른 지표 | 생성은 자기 오류가 다음 입력이 됨 | 두 결과를 따로 보고. 생성 길이·정지 조건·샘플링 방식 고정 |
| 1997년 LSTM과 지금의 LSTM은 다름 | 원문에는 망각 게이트가 없음(이후 추가) | 구현할 변형과 게이트 식을 먼저 고정 |
| 어텐션 가중치는 "근거 설명"이 아님 | 정보 접근 비율일 뿐 인과 기여를 보장하지 않음 | 설명 목적이면 입력을 바꿔 출력 변화를 측정 |
| 이 LAB은 어휘 3·은닉 4·한 규칙 | 원리 확인용 | LSTM·긴 의존 과제는 [CMU 10-414 RNN 강의](../../../ai-mlops/dl-systems/lessons/09-rnn-lstm.md)나 PyTorch로 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령·방법 |
| --- | --- | --- |
| 손실이 ln(어휘 수)에서 안 내려감 | 입력·정답 한 칸 밀기 오류, 기울기 누락 | 입력·정답 표를 출력해 대조, `gradient_check` |
| 길이가 길면 발산 | 기울기 폭발 | 시점별 기울기 노름 출력(`--show vanish` 방식), `clip_grad_norm_` |
| 먼 과거를 전혀 못 씀 | 기울기 소실, truncated 길이 부족 | 지연 복사 과제로 거리별 정확도, LSTM·어텐션 비교 |
| teacher forcing은 좋은데 생성이 엉망 | 노출 편향(학습 때 자기 오류를 본 적 없음) | 생성 첫 오류 위치 확인, 샘플링·정지 조건 고정 |
| 미래 토큰을 바꿨더니 과거 출력이 바뀜 | 양방향 처리·패딩·패킹으로 미래가 섞임 | `--show rnn`의 인과성 검사처럼 접두사 같은 두 입력 비교 |
| 평가 결과가 실행 순서에 따라 다름 | 시퀀스 사이 은닉 상태 미초기화 | 시퀀스 순서를 섞어 두 번 평가해 비교 |

## 확인 문제

1. 길이 10 시퀀스로 RNN을 펼치면 `W_h`는 몇 번 쓰이고, `dL/dW_h`는 어떻게 계산됩니까?
2. LAB 3-1의 RNN이 12/12를 맞혔는데도 "긴 기억을 학습했다"고 할 수 없는 이유는 무엇입니까?
3. `W_h` 배율을 8로 키웠더니 기울기가 오히려 더 빨리 사라졌습니다. 왜입니까?
4. truncated BPTT(k=20)로 학습하면 50 시점 전 토큰에 의존하는 규칙을 배울 수 있습니까?
5. Seq2Seq의 어떤 한계를 어텐션이 풀었습니까?

<details>
<summary>답</summary>

1. 시점마다 한 번씩 10번(h₀→h₁ 포함) 쓰입니다. 각 시점에서 계산한 기여를 모두 더한 값이 `dL/dW_h`입니다.
2. `0→1→2→0` 규칙은 직전 토큰 하나로 결정되어 기억이 필요 없습니다. 먼 과거에 따라 정답이 바뀌는 과제로 시험해야 합니다.
3. 은닉 상태가 `tanh`의 포화 구간(±1)에 들어가 미분이 0에 가까워지고, 그 작은 값이 시점마다 곱해지기 때문입니다.
4. 기울기로는 배울 수 없습니다. 20 시점 너머로 기울기가 전달되지 않습니다(순전파 상태는 넘어가므로 우연히 쓸 수는 있음).
5. 입력 전체를 고정 크기 상태 하나에 담아야 하는 병목. 어텐션은 디코더 시점마다 모든 인코더 상태를 가중 평균으로 다시 봅니다.

</details>

---

[← 02 합성곱과 일반화](02-convolution-regularization.md) · [학습 순서](../learning-path.md) · [다음: 04 언어 모델에서 LLM으로 →](04-language-model-bridge.md)
