# 02. 지도학습 딥다이브 — 목적 함수, 기울기, 확률, 정규화

[← 01 일반화와 실험 설계](01-generalization.md) · [학습 순서](../learning-path.md) · [다음: 03 트리와 앙상블 →](03-ensembles.md)

[용어 사전](../glossary.md#02-지도학습) · 논문 [ML01 퍼셉트론](../papers.md#ml01--perceptron) · [ML02 Ridge](../papers.md#ml02--ridge) · [ML03 Lasso](../papers.md#ml03--lasso) · [ML04 SVM](../papers.md#ml04--support-vector-networks)

같은 식 `z = w·x + b`에서 출발해도 숫자를 예측할 때와 두 부류를 구분할 때는 오차를 재는 법이 다릅니다. 선형 회귀는 예측값과 정답의 차이를 제곱합니다. 로지스틱 회귀는 점수를 확률로 바꾸고 정답에 준 확률이 낮을수록 큰 손실을 매깁니다.

이 강의를 마치면:

- Ridge의 닫힌 해를 손으로 계산하고 코드 출력과 맞춰 봅니다.
- 잡음이 없으면 Ridge가 지고, 잡음이 크고 표본이 적으면 Ridge가 이기는 것을 실측합니다.
- 로지스틱 회귀의 기울기 식 `p − y`를 유한차분으로 검산합니다.
- L1은 계수를 정확히 0으로 만들고 L2는 줄이기만 하는 것을 계산으로 보입니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 선형 회귀 | 점들 사이에 자를 대고 선 긋기 | 특성의 가중합 `w·x + b`로 숫자 예측 |
| 최소 제곱(OLS) | 빗나간 거리의 제곱 합이 가장 작은 선 | `Σ(yᵢ − w·xᵢ − b)²`(SSE)를 최소화. 평균이면 MSE |
| 잔차(residual) | 선과 점 사이 세로 거리 | 실제 값에서 예측값을 뺀 차이입니다. 양수라면 실제보다 작게 예측한 것입니다. |
| 정규화(regularization) | 손잡이를 너무 세게 돌리면 벌금 | 목적 함수에 가중치 크기 벌점을 더함. 표준화(standardization)와 다른 말 |
| Ridge(L2) | 벌금 = 가중치² | `SSE + α·w²`. 계수를 고르게 줄임 |
| Lasso(L1) | 벌금 = 가중치 절댓값 | `SSE + λ·Σ abs(w)`. 일부 계수를 정확히 0으로 |
| 절편(intercept) | 선의 높이 | `b`. 보통 벌점에서 뺌 |
| 로지스틱 회귀 | 점수를 0~1 확률로 눌러 담기 | `p = σ(z) = 1/(1+e^(−z))` |
| 로짓(logit) | 확률로 바꾸기 전 점수 | `z = w·x + b` |
| 음의 로그 가능도(NLL) | 정답에 준 확률이 낮을수록 큰 벌점 | 로그 손실과 같음. 한 표본 `softplus(z) − y·z` |
| 기울기(gradient) | 손실이 가장 빨리 커지는 방향 | 파라미터별 편미분. 로지스틱은 `∂손실/∂z = p − y` |
| 유한차분(finite difference) | 조금 움직여 보고 기울기 재기 | `(L(w+ε) − L(w−ε)) / 2ε`. 손으로 푼 기울기 검산용 |
| 확률적 경사 하강법(SGD) | 한 문제씩 풀고 바로 고치기 | 표본 하나마다 `w ← w − η·기울기` |
| 에포크(epoch) | 교과서 한 바퀴 | 학습 세트 전체를 한 번 도는 것 |
| 학습률(learning rate) | 한 번에 고치는 폭 | `η`. 이 코스 기본값 0.05 |
| 퍼셉트론(perceptron) | 틀렸을 때만 고치기 | 오분류 표본에서만 `w ← w + y·x`. 확률을 내지 않음 |
| 마진(margin) | 경계선과 가장 가까운 점 사이 여유 | SVM이 넓히려는 거리 |
| 소프트 마진 SVM | 여유는 넓게, 넘어온 점은 벌점 | `‖w‖²/2 + C·Σmax(0, 1 − yᵢ(w·xᵢ+b))`, y는 −1/+1 |
| 커널(kernel) | 좌표를 바꾸지 않고 유사도만 바꿔 계산 | 특성 공간의 내적을 대신하는 함수. 아무 유사도나 되는 것은 아님 |

## 2. 구조

**그림 2-1. 논리 구조: 선형 점수에서 회귀·분류·학습으로**

```mermaid
flowchart LR
    X["입력 특성 x"] -->|"가중합"| Z["선형 점수<br/>z = w·x + b"]
    Z -->|"회귀: 그대로"| YH["예측 ŷ"]
    YH -->|"제곱 오차"| LR["SSE + α·w²<br/>(Ridge)"]
    Z -->|"분류: 시그모이드"| P["확률 p = σ(z)"]
    P -->|"정답 y와 비교"| LC["로그 손실<br/>+ λ·w²/2"]
    P -->|"임계값 0.5"| LBL["레이블 0/1"]
    LR -.->|"닫힌 해"| W[("파라미터 w, b")]
    LC -.->|"기울기 p − y로 SGD"| W
    W -->|"다음 예측에 사용"| Z
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class Z,YH,P,LBL proc
    class W store
    class LR,LC ctrl
```

**물리 구조: 해당 없음** — 모든 계산이 [00강 그림 0-1](00-overview.md#2-구조)의 python3 프로세스 하나 안에서 끝납니다.

**학습 목표와 벌점**

| 모델 | 손실 | 벌점 |
| --- | --- | --- |
| OLS | 제곱 오차 합 | 없음 |
| Ridge | 제곱 오차 합 | `α·w²`, 절편 제외 |
| Lasso | 제곱 오차 합 | `λ·Σ abs(w)` |
| 로지스틱 | 로그 손실 | `λ·w²/2` |
| 퍼셉트론 | 오분류에만 반응 | 없음 |
| 소프트 마진 SVM | 힌지 `max(0, 1 − y·z)` | `‖w‖²/2`(C로 균형) |

**출력과 계산 방법**

| 모델 | 출력 | 해 구하는 법 | 이 코스 |
| --- | --- | --- | --- |
| OLS | 숫자 | 닫힌 해 | `fit_ridge(α=0)` 1차원 |
| Ridge | 숫자 | 닫힌 해 `(XᵀX + αI)⁻¹Xᵀy` | `fit_ridge(α>0)` 1차원 |
| Lasso | 숫자 | 좌표 하강법 등 반복 | 1변수 식만 손계산(LAB 2-6) |
| 로지스틱 | 확률 | SGD | `fit_logistic()` 1차원 |
| 퍼셉트론 | 레이블 | 오분류 갱신 반복 | 수기 과제 |
| 소프트 마진 SVM | 점수(확률 아님) | 이차 계획법·쌍대 문제 | 수기 과제 |

## 3. 동작 흐름

### 3-1. Ridge 닫힌 해

1. 학습 x로 표준화합니다(01강). 표준화 좌표를 `z`라고 부릅니다.
2. 평균을 빼서 절편을 분리합니다. `w = Σ(zᵢ − z̄)(yᵢ − ȳ) / (Σ(zᵢ − z̄)² + α)`, `b = ȳ − w·z̄`.
3. `α`가 분모에만 더해지므로 `α`가 커질수록 `w`가 0에 가까워집니다(축소, shrinkage). `b`는 벌점을 받지 않아 `ȳ`로 남습니다.
4. 손실을 합(SSE) 대신 평균(MSE)으로 쓰면 같은 `α`가 다른 세기를 뜻합니다. 구현마다 `α` 숫자를 그대로 비교하지 않습니다.

### 3-2. 로지스틱 SGD 한 에포크

**그림 2-2. 동작 흐름: 로지스틱 회귀 SGD 한 에포크**

```mermaid
sequenceDiagram
    autonumber
    participant R as 난수 생성기 (seed)
    participant S as SGD 루프
    participant F as sigmoid()
    participant W as 파라미터 w, b
    R->>S: 표본 순서 섞기
    loop 표본 6개마다
        S->>W: 현재 w, b 읽기
        S->>F: z = w·xᵢ + b
        F-->>S: p (z≥0이면 1/(1+e^(−z)), 아니면 e^z/(1+e^z))
        S->>S: 오차 = p − yᵢ
        S->>W: w ← w − η(오차·xᵢ + λw), b ← b − η·오차
    end
    Note over S,W: 120에포크 × 6표본 = 720스텝
```

- 시그모이드를 두 갈래로 계산하는 이유는 `z = −1000`에서 `e^1000`이 넘치지(overflow) 않게 하기 위해서입니다. 로그 손실도 `max(z,0) − y·z + log1p(e^(−|z|))`로 계산합니다.
- 손으로 푼 기울기 `p − y`는 유한차분과 비교해 검산합니다(LAB 2-4). 기울기 검산이 틀리면 최적화기를 바꾸지 않고 식부터 고칩니다.

## 4. 기능 한눈에

| 기능 | 함수(labs/lab.py) | 확인 명령 |
| --- | --- | --- |
| 1차원 OLS·Ridge 닫힌 해 | `fit_ridge(xs, ys, alpha)` | `ml --lab ridge` |
| 학습 세트 표준화 | `fit_scaler()`, `transform()` | `ml --lab ridge`의 `train_scaler` |
| 안정한 시그모이드 | `sigmoid(z)` | `mlpy`로 `lab.sigmoid(-1000)` |
| 로그 손실·기울기 | `logistic_loss_gradient(xs, ys, w, b, l2)` | `ml --lab classification` |
| 로지스틱 SGD | `fit_logistic(xs, ys, seed, epochs, rate, l2)` | `ml --lab classification --epochs N` |
| 기울기 검산 | `gradient_error()` (중심 유한차분, ε=1e-6) | `observed.gradient_max_error` |
| 확률 지표 | `probability_metrics()` | `observed.heldout_metrics` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　특징과 예측 규칙 → 정답과 예측 사이의 오차

1. **Skydive에 요청** “이 실습에서 ‘특징과 예측 규칙’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 2-1. Ridge 닫힌 해를 손으로 맞추기’입니다.
3. **결과 확인** **정답과 예측 사이의 오차**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** LAB 2-1에서 Ridge의 절편이 OLS와 같은 1인 이유는?

실행기 계획 · 출력 대조 7 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-models/ml-paper-lab/labs/env.sh
```

### LAB 2-1. Ridge 닫힌 해를 손으로 맞추기

학습 x=`[-2,-1,0,1,2]`, y=`2x+1`(잡음 없음), 테스트 x=`[3,4]`입니다.

```bash
ml --lab ridge | mlv observed.ols_model_on_train_z observed.ridge_model_on_train_z observed.ols_test_mse observed.ridge_test_mse
```

예상 출력:

<!-- lab: expect -->
```text
observed.ols_model_on_train_z = [2.82843, 1]
observed.ridge_model_on_train_z = [2.02031, 1]
observed.ols_test_mse = 0
observed.ridge_test_mse = 4.08163
```

손계산: 표준화 좌표 `z = x/√2`이므로 `Σz² = 5`, `Σz·(y−ȳ) = 20/√2 ≈ 14.142`입니다. OLS는 `14.142/5 = 2.828`, Ridge(α=2)는 `14.142/(5+2) = 2.020`입니다. 절편은 둘 다 `ȳ = 1`입니다. 잡음 없는 직선에서는 OLS가 정답이므로 Ridge의 테스트 MSE(`200/49 ≈ 4.08`)가 더 나쁩니다. 이것은 버그가 아닙니다.

### LAB 2-2. α를 키우면 계수가 줄고 오차가 는다(잡음 없음)

```bash
mlpy - <<'PY'
import lab
xs, ys, tx, ty = [-2, -1, 0, 1, 2], [-3, -1, 1, 3, 5], [3, 4], [7, 9]
sc = lab.fit_scaler(xs)
z, tz = lab.transform(xs, sc), lab.transform(tx, sc)
for a in (0, 0.5, 2, 10, 100):
    m = lab.fit_ridge(z, ys, a)
    print(f"alpha={a:<4} w={m[0]:.4f} b={m[1]:.4f} "
          f"train_mse={lab.mse(lab.predict_linear(m, z), ys):.4f} test_mse={lab.mse(lab.predict_linear(m, tz), ty):.4f}")
PY
```

예상 출력:

<!-- lab: expect -->
```text
alpha=0    w=2.8284 b=1.0000 train_mse=0.0000 test_mse=0.0000
alpha=0.5  w=2.5713 b=1.0000 train_mse=0.0661 test_mse=0.4132
alpha=2    w=2.0203 b=1.0000 train_mse=0.6531 test_mse=4.0816
alpha=10   w=0.9428 b=1.0000 train_mse=3.5556 test_mse=22.2222
alpha=100  w=0.1347 b=1.0000 train_mse=7.2562 test_mse=45.3515
```

`w`는 0을 향해 줄고 `b`는 그대로입니다(절편은 벌점 제외). 잡음이 없으니 줄일수록 손해입니다.

### LAB 2-3. 잡음이 크고 표본이 적으면 Ridge가 이긴다

진짜 기울기 0.5, 잡음 표준편차 1, 학습 표본 5개인 데이터를 500번 새로 뽑아 평균 테스트 MSE를 비교합니다([ML02](../papers.md#ml02--ridge)의 "편향을 조금 허용하고 분산을 줄인다").

```bash
mlpy - <<'PY'
import random, lab
rng, alphas, R = random.Random(0), (0, 1, 3, 10), 500
total = dict.fromkeys(alphas, 0.0)
for _ in range(R):
    xs = [rng.uniform(-1, 1) for _ in range(5)]
    ys = [0.5 * x + rng.gauss(0, 1) for x in xs]
    tx = [rng.uniform(-1, 1) for _ in range(50)]
    ty = [0.5 * x + rng.gauss(0, 1) for x in tx]
    for a in alphas:
        total[a] += lab.mse(lab.predict_linear(lab.fit_ridge(xs, ys, a), tx), ty) / R
for a in alphas:
    print(f"alpha={a:<3} 평균 test_mse={total[a]:.4f}")
PY
```

예상 출력:

<!-- lab: expect -->
```text
alpha=0   평균 test_mse=1.9181
alpha=1   평균 test_mse=1.3106
alpha=3   평균 test_mse=1.2739
alpha=10  평균 test_mse=1.2775
```

OLS(α=0)는 표본 5개의 x가 우연히 몰리면 기울기가 크게 튀어 평균 오차가 커집니다. Ridge는 기울기를 줄여 이 분산을 낮춥니다. α=3과 10이 비슷하듯, 좋은 α는 데이터 조건에 따라 다르며 검증 세트로 고릅니다.

### LAB 2-4. 로지스틱 학습과 기울기 검산

학습 x=`[-3,-2,-1,1,2,3]`, y=`[0,0,0,1,1,1]`, λ=0.02, η=0.05, 120에포크입니다.

```bash
ml --lab classification | mlv observed.model observed.sgd_steps observed.initial_regularized_loss observed.final_regularized_loss
```

예상 출력:

<!-- lab: expect -->
```text
observed.model = [2.12178, -0.000711764]
observed.sgd_steps = 720
observed.initial_regularized_loss = 0.693147
observed.final_regularized_loss = 0.0880659
```

처음 손실 `0.693 = log 2`는 `w=b=0`에서 모든 확률이 0.5이기 때문입니다. 기울기 검산 값은 기기마다 마지막 자리가 달라 범위로 비교합니다.

```bash
ml --lab classification | mlv observed.gradient_max_error
```

예상 출력(1e-7보다 작으면 통과, 실측 3.06492e-11):

<!-- lab: expect match=regex -->
```text
observed\.gradient_max_error = \d(\.\d+)?e-(0[89]|1\d)
```

### LAB 2-5. 에포크만 바꾸기

```bash
for e in 1 5 30 120 500; do printf 'epochs=%-4s ' "$e"; ml --lab classification --epochs "$e" | mlv observed.final_regularized_loss; done
```

예상 출력:

<!-- lab: expect -->
```text
epochs=1    observed.final_regularized_loss = 0.4661
epochs=5    observed.final_regularized_loss = 0.219385
epochs=30   observed.final_regularized_loss = 0.100198
epochs=120  observed.final_regularized_loss = 0.0880659
epochs=500  observed.final_regularized_loss = 0.0879364
```

120에서 500으로 늘려도 거의 줄지 않습니다. 분리 가능한 데이터에서 벌점이 없으면 `w`가 끝없이 커지지만, λ=0.02 벌점이 있어 최솟값 근처에 멈춥니다.

### LAB 2-6. L1은 0으로, L2는 줄이기만

1변수 목적 `0.5(w − a)² + λ|w|`의 해는 `sign(a)·max(|a| − λ, 0)`(소프트 임계값)이고, `0.5(w − a)² + λw²`의 해는 `a/(1 + 2λ)`입니다.

```bash
mlpy - <<'PY'
def l1(a, lam): return (1 if a > 0 else -1) * max(abs(a) - lam, 0)
def l2(a, lam): return a / (1 + 2 * lam)
for a in (3.0, 0.8, -0.5):
    print(f"a={a:<5} L1(lam=1) w={l1(a, 1):.4f}   L2(lam=1) w={l2(a, 1):.4f}")
PY
```

예상 출력:

<!-- lab: expect -->
```text
a=3.0   L1(lam=1) w=2.0000   L2(lam=1) w=1.0000
a=0.8   L1(lam=1) w=0.0000   L2(lam=1) w=0.2667
a=-0.5  L1(lam=1) w=0.0000   L2(lam=1) w=-0.1667
```

L1은 `|a| ≤ λ`인 계수를 정확히 0으로 만들어 변수 선택이 됩니다([ML03](../papers.md#ml03--lasso)). L2는 비율로 줄일 뿐 0이 되지 않습니다. 이 1변수 식은 다변량 Lasso 풀이기가 아닙니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| Ridge·로지스틱 모두 특성 1개 | 닫힌 해와 손계산 정답을 위해 | 다변량은 QR·SVD 분해로 풀기(역행렬 직접 계산은 불안정). 직접 구현(E) 과제 |
| 이 코스 Ridge의 `α`는 SSE 기준 | 구현마다 SSE·MSE 기준이 다름 | scikit-learn 등과 비교할 때 `α`를 표본 수로 환산 |
| SVM·퍼셉트론·Lasso 풀이기 없음 | 제공 범위 밖 | [ML01](../papers.md#ml01--perceptron)·[ML04](../papers.md#ml04--support-vector-networks) 읽고 점 2~4개로 수기 검산 |
| SVM 점수는 확률이 아님 | 힌지 손실은 확률 모델이 아님 | 확률이 필요하면 별도 보정 데이터로 Platt 보정([ML11](../papers.md#ml11--확률의-품질과-calibration)) |
| 학습률·에포크·λ는 고정값 | 결과 재현을 위해 | 하나만 바꿔 비교(LAB 2-5). 동시에 여러 개를 바꾸지 않음 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 | 확인 방법 |
| --- | --- | --- |
| 손실이 `nan`·`inf` | `exp`·`log` 범위, 학습률 | 시그모이드·로그 손실을 안정한 식으로 쓰는지, η를 1/10로 |
| 손실이 줄지 않음 | 기울기 부호·특성 스케일·반복 횟수 | `gradient_error()`로 검산, 표준화 여부 확인 |
| Ridge가 OLS보다 나쁨 | 잡음이 적거나 표본이 충분함 | LAB 2-2·2-3처럼 조건을 바꿔 비교. 정상일 수 있음 |
| 같은 α인데 다른 라이브러리와 계수가 다름 | SSE/MSE 기준, 절편 벌점 여부, 표준화 여부 | 세 가지를 맞춘 뒤 비교 |
| 레이블은 같은데 로그 손실이 크게 다름 | 확률의 확신 정도 차이 | 01강 LAB 1-3처럼 로그 손실·Brier를 함께 기록 |

## 확인 문제

1. LAB 2-1에서 Ridge의 절편이 OLS와 같은 1인 이유는?
2. LAB 2-3에서 α=0이 가장 나쁜 이유를 "분산"이라는 말로 설명하세요.
3. 로지스틱 회귀에서 `z`에 대한 한 표본 손실의 기울기는 무엇이고, 이것이 맞는지 어떻게 확인하나요?
4. a=0.8, λ=1일 때 L1 해가 0인 이유를 식으로 보이세요.

<details>
<summary>답</summary>

1. 절편은 벌점을 받지 않고, 표준화 좌표의 평균이 0이라 `b = ȳ − w·z̄ = ȳ = 1`이기 때문입니다.
2. 표본 5개는 뽑을 때마다 기울기 추정치가 크게 흔들립니다(분산이 큼). Ridge는 기울기를 0쪽으로 당겨 편향을 조금 늘리는 대신 분산을 크게 줄여 평균 오차가 작아집니다.
3. `p − y`입니다. 손실을 `w ± ε`에서 계산한 중심 유한차분과 비교해 차이가 1e-7보다 작은지 봅니다(LAB 2-4).
4. `sign(0.8)·max(|0.8| − 1, 0) = max(−0.2, 0) = 0`. 벌점 기울기 λ=1이 데이터가 당기는 힘 0.8보다 커서 0에서 움직이지 않습니다.

</details>

---

[← 01 일반화와 실험 설계](01-generalization.md) · [학습 순서](../learning-path.md) · [다음: 03 트리와 앙상블 →](03-ensembles.md)
