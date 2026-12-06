# 04. 최적화·수치 계산 딥다이브 — 맞는 식을 안정적으로 실행하기

[← 03 확률·통계](03-probability-statistics.md) · [학습 순서](../learning-path.md) · [과정 마무리 →](../learning-path.md#5-마치고-다음으로)

[용어 사전](../glossary.md#g04) · [진단 Q10~Q12](../diagnostic.md) · [공식 자료: Mathematics for Machine Learning 7장](https://mml-book.github.io/)

**한 줄 요약:** 경사 하강법은 "기울기 반대 방향으로 학습률만큼" 파라미터를 옮기는 반복입니다. 학습률은 가장 가파른 방향이 정하는 한도(`η < 2/a`)를 넘으면 발산합니다. 컴퓨터에서는 `exp`의 입력이 709.78을 넘으면 float64가 넘치므로, softmax와 log-sum-exp는 최댓값을 먼저 빼고 계산합니다.

이 강의를 마치면:

- 경사 하강법 한 스텝을 손으로 계산하고, 손실이 실제로 줄었는지 새 위치에서 확인합니다.
- 축마다 가파름이 다른 이차식에서 학습률의 안정 범위를 구하고, 범위를 넘으면 발산하는 것을 봅니다.
- 옵티마이저(SGD·모멘텀·Adam)가 파라미터 말고 메모리에 무엇을 더 들고 있는지 바이트로 계산합니다.
- 최댓값을 빼는 softmax·log-sum-exp로 오버플로 없이 NLL을 계산합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 목적함수·손실 | 낮출수록 좋은 점수 | `L(w)`. 파라미터의 함수 |
| 경사 하강법(gradient descent) | 내리막 쪽으로 한 걸음 | `w ← w − η·∇L(w)` |
| 학습률(learning rate) `η` | 보폭 | 한 번에 얼마나 움직일지 정하는 양수 |
| 곡률 | 골짜기가 얼마나 가파르게 휘었나 | 이차식 `a·w²/2`의 `a` |
| 수렴·진동·발산 | 바닥에 닿음·좌우로 튐·튕겨 나감 | 반복할수록 `w`가 최솟값에 가까워지는지 |
| 표준화(standardization) | 단위 맞추기 | 특성마다 (값 − 평균) / 표준편차 |
| 데이터 누출(leakage) | 시험 문제를 미리 봄 | 평가 데이터 정보가 학습에 섞임 |
| softmax | 점수를 확률로 | `exp(zᵢ) / Σ exp(zⱼ)` |
| log-sum-exp | 큰 지수 없이 로그 합 | `m + ln Σ exp(zⱼ − m)`, `m = max z` |
| 오버플로(overflow) | 칸이 넘침 | float64는 약 `1.8e308` 초과 시 계산 불가 |
| 기울기 클리핑(gradient clipping) | 보폭 상한 | 기울기 노름이 한도를 넘으면 줄임 |
| 모멘텀(momentum) | 관성 | 이전 이동 방향을 누적해 함께 씀 |
| Adam | 축마다 보폭 자동 조절 | 기울기의 이동 평균(m)과 제곱의 이동 평균(v)을 씀 |
| 옵티마이저 상태 | 옵티마이저가 기억하는 값 | 모멘텀 1벌, Adam 2벌(파라미터와 같은 크기) |

## 2. 구조

| 구성 | 하는 일 | 이 강의의 예 |
| --- | --- | --- |
| 파라미터 | 학습으로 바꿀 숫자 | `w`, `(x, y)` |
| 손실 | 현재 파라미터가 얼마나 나쁜지 | `L(w) = (w−3)²/2` |
| 기울기 | 손실이 가장 빨리 커지는 방향 | `∇L = (x, 25y)` |
| 옵티마이저 | 기울기로 새 파라미터를 만드는 규칙 | SGD, 모멘텀, Adam |
| 학습률 | 이동 크기 | `η = 0.04` |
| 수치 안정화 | 같은 식을 넘치지 않게 계산 | 최댓값 빼기, `log1p` |

**그림 4-1. 논리 구조: 학습 루프**

```mermaid
flowchart LR
    P["파라미터 w"]
    L["손실 L(w)"]
    G["기울기 ∇L(w)"]
    O["옵티마이저<br/>w ← w − η·g"]
    LR["학습률 η"]
    ST[("옵티마이저 상태<br/>SGD 없음 · 모멘텀 1벌 · Adam 2벌")]
    P -->|"순전파"| L
    L -->|"역전파"| G
    G -->|"입력"| O
    O -->|"새 w"| P
    LR -.->|"이동 크기 제어"| O
    O -.->|"읽고 갱신"| ST
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class L,G,O proc
    class P,ST store
    class LR ctrl
```

**그림 4-2. 물리 구조: 파라미터 N개를 학습할 때 메모리에 놓이는 것 (FP32 + Adam)**

```mermaid
flowchart TB
    subgraph DEV["GPU 메모리 (CPU라면 RAM)"]
        W[("파라미터<br/>4N 바이트")]
        G[("기울기<br/>4N 바이트")]
        M[("Adam m (기울기 이동 평균)<br/>4N 바이트")]
        V[("Adam v (제곱 이동 평균)<br/>4N 바이트")]
        ACT[("활성값<br/>배치 · 문맥 길이 · 층 수에 비례")]
        K["옵티마이저 커널"]
    end
    K -->|"읽기"| G
    K -->|"읽고 갱신"| M
    K -->|"읽고 갱신"| V
    K -->|"w ← w − η·m̂/(√v̂ + ε)"| W
    ACT -.->|"역전파가 기울기 계산에 사용"| G
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class K proc
    class W,G,M,V,ACT store
```

FP32 파라미터 하나는 4바이트입니다. Adam은 파라미터·기울기 외에 같은 크기의 `m`, `v`를 들고 있어 파라미터당 16바이트가 듭니다. 70억(7B) 파라미터면 `7e9 × 16 = 112GB`이고 활성값은 별도입니다. SGD는 8바이트, 모멘텀은 12바이트입니다(LAB 4-3). 옵티마이저 선택이 수렴 속도뿐 아니라 필요한 GPU 메모리를 바꾸는 이유입니다.

## 3. 동작 흐름

**그림 4-3. 동작 흐름: 학습 한 스텝**

```mermaid
sequenceDiagram
    autonumber
    participant D as 배치
    participant M as 모델 (순전파)
    participant B as 역전파
    participant C as 기울기 클리핑
    participant O as 옵티마이저
    D->>M: 입력 x, 정답 y
    M->>M: 로짓 → log-sum-exp로 손실 L
    alt L이 NaN 또는 inf
        M-->>D: 스텝 중단, 학습률·입력 스케일 점검
    else L이 유한
        M->>B: L
        B->>B: 기울기 g 계산
        B->>C: g
        C->>C: 노름이 한도보다 크면 g × 한도/노름
        C->>O: g
        O->>O: 상태 갱신, w ← w − η·(갱신량)
    end
```

**그림 4-4. 상태 변화: 이차식 a·w²/2에서 학습률에 따른 결과**

```mermaid
stateDiagram-v2
    state "시작 w0" as START
    state "단조 수렴" as MONO
    state "부호를 바꾸며 수렴" as OSC
    state "제자리 진동" as FLIP
    state "발산" as DIV
    [*] --> START
    START --> MONO: ηa 0~1
    START --> OSC: ηa 1~2
    START --> FLIP: ηa = 2
    START --> DIV: ηa 2 초과
    MONO --> [*]: w → 0
    OSC --> [*]: w → 0
    FLIP --> FLIP: w0, −w0 반복
    DIV --> DIV: 매 스텝 크기 증가
```

한 스텝은 `w_new = (1 − ηa)·w`입니다. 곱하는 수 `1 − ηa`의 절댓값이 1보다 작으면 줄어들고(수렴), 정확히 1이면 크기가 그대로(진동), 1보다 크면 커집니다(발산). `ηa = 1`이면 한 번에 바닥에 도착합니다.

<a id="o1"></a>
### 3-1. 현재값에서 한 번 움직이기

미분값이 양수면 입력을 늘릴 때 함수가 커지므로 반대쪽으로 움직입니다.

```text
w_new = w_old - η × gradient(w_old)
```

`L(w) = (w−3)²/2`에서 기울기는 `w − 3`입니다. 시작 `w = 0`, 학습률 `0.5`이면:

```text
현재 기울기 = -3
새 w = 0 - 0.5×(-3) = 1.5
이전 손실 = 9/2 = 4.5
새 손실 = (-1.5)²/2 = 1.125
```

기울기가 음수이므로 `w`는 커졌습니다. "항상 w를 줄인다"가 아니라 **기울기의 반대 방향**으로 움직입니다. 한 스텝의 감소, 여러 스텝의 수렴, 처음 보는 데이터에서의 성능 향상은 각각 다른 주장입니다.

<a id="o2"></a>
### 3-2. 학습률과 축별 가파름

`L(w) = a·w²/2`(`a > 0`)의 기울기는 `aw`, 업데이트는 `w_new = (1 − ηa)w`입니다. 반복할수록 줄려면 `|1 − ηa| < 1`, 즉 `0 < η < 2/a`입니다.

축이 두 개면 가파름이 축마다 다를 수 있습니다.

```text
L(x,y) = (x² + 25y²)/2
gradient = (x, 25y)
시작 (x,y) = (1,1), 손실 = 13
```

학습률 `0.1`이면 새 좌표 `(0.9, -1.5)`, 손실 `(0.81 + 25×2.25)/2 = 28.53`으로 커집니다. x에게는 작은 학습률이 y에게는 너무 큽니다. 학습률 `0.04`이면 `(0.96, 0)`, 손실 `0.4608`입니다.

가장 가파른 축(곡률 25)이 안정 범위 `0 < η < 2/25 = 0.08`을 정하고, 가장 완만한 축(곡률 1)은 그 학습률로 느리게 내려갑니다. 두 곡률의 비율(여기서 25)이 클수록 이 불균형이 심해집니다. 이 비율 계산은 대각 이차식에서만 이렇게 단순합니다.

입력 단위가 천 배 다르면 곡률도 크게 달라집니다. 특성을 표준화하거나, Adam처럼 축마다 보폭을 조절하는 옵티마이저를 쓰는 이유입니다. 표준화에 쓰는 평균·표준편차는 **학습 데이터에서만** 구하고 검증·평가 데이터에는 그 값을 그대로 적용합니다. 전체 데이터로 구하면 평가 데이터 정보가 학습에 섞입니다.

<a id="o3"></a>
### 3-3. 큰 지수를 만들지 않고 계산하기

softmax는 `exp(zᵢ) / Σⱼ exp(zⱼ)`입니다. float64에서 `exp(709.78)`을 넘으면 결과가 표현 범위를 넘습니다. 모든 점수에서 같은 수 `m`을 빼도 분자·분모가 같은 비율로 바뀌어 확률은 그대로입니다. `m = max(z)`로 두면 지수의 입력이 모두 0 이하가 됩니다.

```text
z = [1001,1000], m = 1001
z-m = [0,-1]
확률 = [1/(1+exp(-1)), exp(-1)/(1+exp(-1))]
     ≈ [0.731059, 0.268941]
```

```text
log-sum-exp(z) = m + ln(Σⱼ exp(zⱼ-m))
              = 1001 + ln(1+exp(-1))
```

softmax에서는 `m`이 사라지지만 log-sum-exp에는 `m`을 **다시 더합니다**. 정답이 t번째일 때 로짓에서 바로 NLL을 구하면 `NLL = log-sum-exp(z) − z_t`입니다. 위 예에서 두 번째가 정답이면 `1 + ln(1 + exp(−1)) ≈ 1.313262`입니다. 확률을 먼저 만든 뒤 로그를 씌우면 아주 작은 확률이 0이 되어 `ln 0` 문제가 생기지만, 이 경로는 생기지 않습니다. PyTorch `F.cross_entropy`가 로짓을 받는 이유입니다.

<a id="o4"></a>
### 3-4. 관측하며 오류 좁히기

손실 한 숫자만 보지 말고 작은 예제에서 다음을 기록합니다.

- 업데이트 전후 파라미터, 기울기, 실제 이동량: 방향과 학습률이 맞는가?
- 스텝별 손실과 유한값 여부: 감소, 진동, 증가, `NaN`·`inf`를 구분했는가?
- 축별 기울기 크기와 입력 단위: 한 축이 압도하고 있지 않은가?
- 학습 데이터로 정한 변환을 평가 데이터에 그대로 쓰는가?

기울기 클리핑은 기울기의 크기를 제한합니다. 모멘텀·Adam은 과거 값이 섞이므로 실제 이동량까지 똑같이 제한되지는 않습니다.

## 4. 기능 한눈에

| 기능 | 갱신 식 | 상태(파라미터와 같은 크기) | PyTorch |
| --- | --- | --- | --- |
| 경사 하강법(SGD) | `w ← w − η·g` | 없음 | `torch.optim.SGD(params, lr)` |
| 모멘텀 | `v ← βv + g`, `w ← w − η·v` | 1벌 | `SGD(params, lr, momentum=0.9)` |
| Adam | `m ← β₁m + (1−β₁)g`, `v ← β₂v + (1−β₂)g²`, `w ← w − η·m̂/(√v̂+ε)` | 2벌 | `torch.optim.Adam(params, lr)` |
| 기울기 클리핑 | 노름 > c이면 `g ← g·c/노름` | 없음 | `torch.nn.utils.clip_grad_norm_(params, c)` |
| 표준화 | `(x − μ_학습) / σ_학습` | 평균·표준편차 | `sklearn.preprocessing.StandardScaler().fit(학습)` |
| 안정적인 softmax | `exp(z − max z) / Σ` | — | `torch.softmax(z, dim=-1)` |
| log-sum-exp | `m + ln Σ exp(z − m)` | — | `torch.logsumexp(z, dim=-1)` |
| 로짓에서 NLL | `logsumexp(z) − z_t` | — | `F.cross_entropy(logits, target)` |

## 5. LAB

저장소 루트에서 실행합니다. 표준 라이브러리만 쓰며 비용은 $0입니다.

### LAB 4-1. 한 스텝, 그리고 다섯 스텝

```bash
python3 - <<'PY'
L = lambda w: (w - 3) ** 2 / 2
w, eta = 0.0, 0.5
for step in range(1, 6):
    g = w - 3
    w_new = w - eta * g
    print(f"스텝 {step}: w {w:.4f} -> {w_new:.4f} (기울기 {g:+.4f}), 손실 {L(w):.4f} -> {L(w_new):.4f}")
    w = w_new
PY
```

<!-- lab: expect -->
```text
스텝 1: w 0.0000 -> 1.5000 (기울기 -3.0000), 손실 4.5000 -> 1.1250
스텝 2: w 1.5000 -> 2.2500 (기울기 -1.5000), 손실 1.1250 -> 0.2812
스텝 3: w 2.2500 -> 2.6250 (기울기 -0.7500), 손실 0.2812 -> 0.0703
스텝 4: w 2.6250 -> 2.8125 (기울기 -0.3750), 손실 0.0703 -> 0.0176
스텝 5: w 2.8125 -> 2.9062 (기울기 -0.1875), 손실 0.0176 -> 0.0044
```

`ηa = 0.5`라서 스텝마다 최솟값까지 남은 거리가 절반이 됩니다.

### LAB 4-2. 학습률을 바꿔 가며 발산 경계 찾기

`L(x, y) = (x² + 25y²)/2`, 시작 `(1, 1)`에서 20스텝 뒤를 봅니다. 안정 한도는 `η < 2/25 = 0.08`입니다.

```bash
python3 - <<'PY'
a = 25
for eta in (0.01, 0.04, 0.06, 0.079, 0.08, 0.1):
    x = y = 1.0
    for _ in range(20):
        x, y = x - eta * x, y - eta * a * y
    loss = (x * x + a * y * y) / 2
    print(f"η={eta:<5} η·a={eta * a:<5.3g} x={x:.4f} y={y:+.3e} 손실={loss:.4g}")
PY
```

<!-- lab: expect -->
```text
η=0.01  η·a=0.25  x=0.8179 y=+3.171e-03 손실=0.3346
η=0.04  η·a=1     x=0.4420 y=+0.000e+00 손실=0.09768
η=0.06  η·a=1.5   x=0.2901 y=+9.537e-07 손실=0.04208
η=0.079 η·a=1.98  x=0.1928 y=+6.027e-01 손실=4.559
η=0.08  η·a=2     x=0.1887 y=+1.000e+00 손실=12.52
η=0.1   η·a=2.5   x=0.1216 y=+3.325e+03 손실=1.382e+08
```

`η = 0.04`(`ηa = 1`)는 y를 한 번에 0으로 보내지만 x는 느립니다. `0.06`은 y가 부호를 바꾸며 수렴하는 동안 x가 더 빨리 줄어 손실이 가장 작습니다. `0.08`에서 y는 1과 −1을 오가고, `0.1`에서는 폭발합니다. 같은 기울기 식이어도 학습률 하나로 결과가 갈립니다.

### LAB 4-3. 옵티마이저가 쓰는 메모리 계산

```bash
python3 - <<'PY'
N = 7_000_000_000
fp32 = 4
for name, copies in (("SGD", 2), ("모멘텀", 3), ("Adam", 4)):
    print(f"{name}: 파라미터·기울기·상태 합계 {copies}벌 = {copies * fp32} 바이트/파라미터 -> {N * copies * fp32 / 1e9:.0f} GB")
print(f"혼합 정밀도 Adam (16바이트/파라미터) -> {N * 16 / 1e9:.0f} GB, 그중 FP16 파라미터 사본만 {N * 2 / 1e9:.0f} GB")
PY
```

<!-- lab: expect -->
```text
SGD: 파라미터·기울기·상태 합계 2벌 = 8 바이트/파라미터 -> 56 GB
모멘텀: 파라미터·기울기·상태 합계 3벌 = 12 바이트/파라미터 -> 84 GB
Adam: 파라미터·기울기·상태 합계 4벌 = 16 바이트/파라미터 -> 112 GB
혼합 정밀도 Adam (16바이트/파라미터) -> 112 GB, 그중 FP16 파라미터 사본만 14 GB
```

혼합 정밀도 Adam도 파라미터당 약 16바이트(FP16 파라미터 2 + FP16 기울기 2 + FP32 파라미터·m·v 12)가 듭니다. 이 수치는 [ZeRO 논문](https://arxiv.org/abs/1910.02054) 3절의 계산과 같습니다. 활성값은 따로 더해야 합니다.

### LAB 4-4. 오버플로와 log-sum-exp

```bash
python3 - <<'PY'
import math, sys
print(f"float64 최대 {sys.float_info.max:.4e}, ln(최대) = {math.log(sys.float_info.max):.2f}")
print("exp(709) =", f"{math.exp(709):.4e}")
try:
    math.exp(710)
except OverflowError as e:
    print("exp(710):", type(e).__name__)
z = [1001.0, 1000.0]
try:
    s = sum(math.exp(v) for v in z)
except OverflowError as e:
    print("그대로 softmax:", type(e).__name__)
m = max(z)
probs = [math.exp(v - m) / sum(math.exp(u - m) for u in z) for v in z]
lse = m + math.log(sum(math.exp(v - m) for v in z))
print("안정적 softmax =", [round(p, 6) for p in probs], "합", sum(probs))
print(f"log-sum-exp = {lse:.6f}, 두 번째가 정답일 때 NLL = {lse - z[1]:.6f}")
PY
```

<!-- lab: expect -->
```text
float64 최대 1.7977e+308, ln(최대) = 709.78
exp(709) = 8.2184e+307
exp(710): OverflowError
그대로 softmax: OverflowError
안정적 softmax = [0.731059, 0.268941] 합 1.0
log-sum-exp = 1001.313262, 두 번째가 정답일 때 NLL = 1.313262
```

float32는 `ln(3.4e38) ≈ 88.7`, float16은 `ln(65504) ≈ 11.1`만 넘어도 넘칩니다. GPU에서 낮은 정밀도로 학습할 때 최댓값 빼기가 더 중요해지는 이유입니다.

### LAB 4-5. 실험 묶음 실행

```bash
python3 -B ai-models/math/labs/lab.py --lab optimization
```

예상 출력(판정 줄만 비교):

<!-- lab: expect match=regex -->
```text
"lab": "optimization".*"status": "PASS"
```

`lab.py`는 곡률 비율이 100인 `(x² + 100y²)/2`를 씁니다. 출력의 `rate_0_03_first_loss`가 왜 커졌는지 `2/100`과 비교해 설명해 보세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 고정 학습률은 `η < 2/a_max`여야 수렴(이차식) | 가장 가파른 축에서 `1 − ηa`의 절댓값이 먼저 1을 넘음 | 손실이 커지면 학습률을 줄이거나 입력을 표준화 |
| 가파른 축에 맞추면 완만한 축이 느림 | 곡률 비율만큼 속도 차이 | 표준화, Adam 같은 축별 보폭 조절 |
| 표준화 통계는 학습 데이터에서만 | 평가 데이터 정보 누출 | `fit`은 학습 데이터, `transform`은 전체 |
| float64 `exp`는 입력 709.78 초과 시 오버플로 | 최대값 약 `1.8e308` | 최댓값 빼기, `logsumexp` |
| float32는 88.7, float16은 11.1 초과 시 오버플로 | 지수 비트 수가 적음 | 손실 계산은 FP32로, 로짓 경로 유지 |
| 확률을 먼저 만들고 로그를 씌우면 `ln 0` | 작은 확률의 언더플로 | `cross_entropy`에 로짓을 넘김 |
| Adam은 파라미터당 16바이트(FP32) | `m`, `v` 상태 2벌 | 메모리 계산에 포함, 필요하면 상태 분할(ZeRO) |
| 기울기 클리핑이 이동량을 보장하지 않음 | 모멘텀·Adam은 과거 값이 섞임 | 클리핑 전후 노름과 실제 이동량을 기록 |
| 작은 이차식 결과를 실제 모델 순위로 일반화할 수 없음 | 실제 손실은 비볼록·잡음 있음 | 이 LAB은 원리 확인용 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 손실이 스텝마다 커짐 | 학습률이 `2/a_max` 초과 | LAB 4-2처럼 학습률을 절반씩 줄여 비교 |
| 손실이 큰 값과 작은 값을 번갈아 냄 | `ηa`가 2 근처 | 축별 좌표를 스텝마다 출력 |
| 한 축만 거의 안 줄어듦 | 곡률 불균형·입력 단위 차이 | 특성별 평균·표준편차 출력 |
| 손실이 `nan`·`inf` | `exp` 오버플로 또는 `ln 0` | 로짓 최댓값 출력, `math.isfinite(loss)` 확인 |
| 검증 성능이 이상하게 좋음 | 전체 데이터로 표준화(누출) | 표준화 통계를 어떤 데이터로 구했는지 확인 |
| 메모리 부족이 첫 옵티마이저 스텝에서 남 | Adam 상태가 그때 할당됨 | LAB 4-3으로 필요한 바이트 계산 |

## 8. 다음 과정과 자료

- ML: [일반화](../../ml-paper-lab/lessons/01-generalization.md)와 [회귀](../../ml-paper-lab/lessons/02-supervised.md)에서 학습 데이터만으로 표준화하고 맞춥니다.
- DL: [최적화](../../dl-paper-lab/lessons/01-backprop-optimization.md)에서 모멘텀·Adam을 단순 경사 하강법과 비교합니다.
- LLM: [효율적 추론](../../llm-paper-lab/lessons/03-efficient-inference.md)에서 낮은 정밀도·계산 순서가 정확도에 주는 영향을 봅니다. 학습 메모리 계산은 [GPU 용량 계획](../../../ai-mlops/gpu-capacity-planning/README.md) 코스로 이어집니다.
- 공식 자료: [Mathematics for Machine Learning](https://mml-book.github.io/) 7장, [Stanford CS229 선형대수 복습](https://cs229.stanford.edu/section/cs229-linalg.pdf) §3.11·§4.2~4.3, [PyTorch `torch.optim`](https://docs.pytorch.org/docs/stable/optim.html), [Adam 논문](https://arxiv.org/abs/1412.6980), [ZeRO 논문](https://arxiv.org/abs/1910.02054).

## 확인 문제

<a id="r10"></a>
### R10 — 한 스텝

`L(w)=w²/2`, `w=2`, 학습률 `0.1`입니다. 새 w와 새 손실을 구하고 이전 손실과 비교하세요.

<details>
<summary>R10 해설</summary>

기울기 2, 새 값 `2 − 0.1×2 = 1.8`. 손실은 `2 → 1.8²/2 = 1.62`로 줄었습니다. 기울기는 이동 전 w로 계산하고, 이동 중에 새 w를 다시 섞지 않습니다.

</details>

<a id="r11"></a>
### R11 — 맞는 기울기로 발산하기

`L(x,y)=(x²+4y²)/2`의 `(1,1)`에서 학습률 `0.6`으로 한 번 이동하세요. 손실을 비교하고, 두 축 모두 수렴하게 만드는 고정 학습률 범위를 구하세요.

<details>
<summary>R11 해설</summary>

기울기 `(1, 4)`, 새 좌표 `(0.4, −1.4)`. 손실은 `2.5 → (0.16 + 4×1.96)/2 = 4`. 가장 큰 곡률 4가 제한하므로 범위는 `0 < η < 0.5`입니다. `η = 0.5`에서는 y의 부호만 바뀌어 y가 0이 아니면 수렴하지 않습니다.

</details>

<a id="r12"></a>
### R12 — 안정적인 로그 계산

점수 `[1000,998]`의 softmax와 log-sum-exp를 큰 양수 exp 없이 구하세요. 두 번째가 정답일 때 NLL도 구하세요.

<details>
<summary>R12 해설</summary>

최댓값 1000을 빼면 `[0, −2]`. 확률은 `[1/(1+exp(−2)), exp(−2)/(1+exp(−2))] ≈ [0.8807971, 0.1192029]`. log-sum-exp는 `1000 + ln(1+exp(−2)) ≈ 1000.126928`. NLL은 여기서 998을 뺀 `2.126928`입니다. 확률 두 개의 합이 1인지도 검산합니다.

</details>

### 문제 4 — 메모리

FP32로 13억(1.3B) 파라미터 모델을 모멘텀 SGD와 Adam으로 학습할 때, 활성값을 빼고 각각 몇 GB가 필요한가요?

<details>
<summary>문제 4 해설</summary>

모멘텀은 파라미터·기울기·속도 3벌 × 4바이트 = 12바이트 → `1.3e9 × 12 = 15.6GB`. Adam은 4벌 = 16바이트 → `20.8GB`입니다.

</details>

---

[← 03 확률·통계](03-probability-statistics.md) · [학습 순서](../learning-path.md) · [과정 마무리 →](../learning-path.md#5-마치고-다음으로)
