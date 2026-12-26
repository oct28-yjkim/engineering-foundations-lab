# 03. 확률·통계 딥다이브 — 분모와 질문을 먼저 정하기

[← 02 미분·연쇄법칙](02-derivatives-chain-rule.md) · [학습 순서](../learning-path.md) · [다음: 04 최적화·수치 계산 →](04-optimization-numerics.md)

[용어 사전](../glossary.md#g03) · [진단 Q07~Q09](../diagnostic.md) · [공식 자료: Stanford CS229 확률 복습](https://cs229.stanford.edu/section/cs229-prob.pdf)

‘불량품 중 경고가 뜬 비율’과 ‘경고가 뜬 제품 중 불량품의 비율’은 분모가 다릅니다. 같은 표에서 두 확률을 계산하고, 새 정보를 얻으면 확률이 어떻게 바뀌는지 베이즈 정리로 확인합니다.

이 강의를 마치면:

- 개수 표로 `P(경고|불량)`과 `P(불량|경고)`의 분모가 다르다는 것을 보이고 Bayes 식과 맞춥니다.
- 분포의 분산(n으로 나눔)과 불편 표본분산(n−1로 나눔)을 질문에 맞게 고릅니다.
- 정답 확률 목록에서 평균 NLL과 perplexity를 구하고, "평균 확률의 로그"와 구분합니다.
- 확률 400개를 곱하면 float64에서 0이 되는 것을 직접 보고, 로그 합으로 고칩니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 확률 `P(A)` | 전체 중 A의 몫 | 사건 A가 일어날 가능성을 0에서 1 사이의 숫자로 나타냅니다. |
| 조건부 확률 `P(A∣B)` | B인 사람만 모아 놓고 A의 몫 | `P(A와 B) / P(B)`. 세로선 뒤 B가 분모 집단 |
| 기본 비율(base rate) | 원래 얼마나 흔한가 | 조건을 보기 전의 비율. 사전확률(prior)이라고도 함 |
| 사후확률(posterior) | 증거를 본 뒤 고친 믿음 | `P(불량∣경고)` |
| Bayes 정리 | 분모 다시 잡기 | `P(A∣B) = P(B∣A)P(A) / P(B)` |
| 평균(기댓값) | 무게 중심 | `μ = Σ pᵢxᵢ` |
| 분산(variance) | 평균에서 퍼진 정도 | `Σ pᵢ(xᵢ − μ)²`. 단위는 원래 단위의 제곱 |
| 불편 표본분산 | 표본으로 모집단 분산 어림 | 제곱 편차 합 ÷ `(n − 1)` |
| 표준편차 | 원래 단위로 본 퍼짐 | 분산의 제곱근 |
| 로그 확률 | 곱을 합으로 바꾸는 안경 | `ln p`. `ln(ab) = ln a + ln b` |
| NLL(음의 로그 우도) | 정답에 준 확률이 낮을수록 큰 벌점 | `−ln p_정답`. 단위는 nat(자연로그) |
| perplexity | "평균 몇 개 중에 고민했나" | `exp(평균 NLL)` |
| 언더플로(underflow) | 너무 작아 0으로 뭉개짐 | float64 최소 양수 약 `4.9e-324`보다 작으면 0 |

## 2. 구조

| 구성 | 하는 일 | 이 강의의 예 |
| --- | --- | --- |
| 표본 공간과 분할 | 모든 경우를 겹치지 않게 나눈 표 | 불량/정상 × 경고/경고 없음 |
| 사전확률 | 증거 전 비율 | 불량 5% |
| 조건부 확률 표 | 상태별 증거가 나올 확률 | 불량의 80%, 정상의 10%에 경고 |
| 분모(정규화 상수) | 조건 집단 전체 크기 | 경고가 뜬 전체 135개 |
| 정답 확률 목록 | 모델이 각 위치의 정답에 준 확률 | `[0.5, 0.125]` |
| float64 | 확률·로그를 담는 8바이트 칸 | 범위·정밀도 한계가 있음 |

**그림 3-1. 논리 구조: 부품 1,000개를 조건으로 나누기**

```mermaid
flowchart LR
    ALL["부품 1,000개"]
    D["불량 50"]
    N["정상 950"]
    DA["불량이면서 경고 40"]
    DN["불량이면서 경고 없음 10"]
    NA["정상이면서 경고 95"]
    NN["정상이면서 경고 없음 855"]
    POST["경고 135개 중 불량 40<br/>= 0.296"]
    ALL -->|"5%"| D
    ALL -->|"95%"| N
    D -->|"80% 경고"| DA
    D -->|"20%"| DN
    N -->|"10% 경고"| NA
    N -->|"90%"| NN
    DA -.->|"분자"| POST
    NA -.->|"분모에 더함"| POST
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class POST proc
```

`P(경고|불량) = 40/50 = 0.8`은 불량 50개가 분모이고, `P(불량|경고) = 40/135 ≈ 0.296`은 경고 135개가 분모입니다. 정상 부품이 훨씬 많아서 정상 쪽 경고 95개가 분모를 키웁니다.

**그림 3-2. 논리 구조: 언어모델 손실이 계산되는 순서**

```mermaid
flowchart LR
    Z["로짓 z<br/>어휘 크기만큼의 점수"]
    SM["softmax<br/>합이 1인 확률"]
    PT["정답 토큰 확률 p"]
    NLL["NLL = −ln p"]
    AVG["토큰 n개 평균"]
    PPL["perplexity = exp(평균)"]
    Z -->|"exp 후 나누기"| SM
    SM -->|"정답 위치 하나 고름"| PT
    PT -->|"로그"| NLL
    NLL -->|"위치마다 반복"| AVG
    AVG -->|"exp"| PPL
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class SM,NLL,AVG proc
```

**그림 3-3. 물리 구조: float64 한 칸과 확률 곱의 언더플로**

```mermaid
flowchart TB
    subgraph MEM["메모리 8바이트 = float64 한 칸 (IEEE 754)"]
        S["부호 1비트"]
        E["지수 11비트<br/>약 1e-308 ~ 1.8e308"]
        M["가수 52비트<br/>유효숫자 약 15~16자리"]
    end
    PROD["확률 곱<br/>0.1을 400번 곱함 = 1e-400"]
    LOGS["로그 합<br/>400 × ln 0.1 = −921.03"]
    ZERO[("저장값 0.0<br/>언더플로")]
    OK[("저장값 −921.03<br/>범위 안")]
    PROD -->|"최소 양수 4.9e-324보다 작음"| ZERO
    LOGS -->|"정상 저장"| OK
    ZERO -.->|"이 칸에 담김"| MEM
    OK -.->|"이 칸에 담김"| MEM
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class PROD,LOGS proc
    class ZERO,OK store
```

확률 하나하나는 문제없이 저장되지만, 문장 하나의 확률(토큰 확률의 곱)은 금방 float64 범위 아래로 내려갑니다. 그래서 언어모델은 확률을 곱하지 않고 로그 확률을 더합니다. GPU에서 많이 쓰는 float32는 최소 양수가 약 `1.4e-45`, float16은 약 `6e-8`이라 훨씬 빨리 0이 됩니다.

## 3. 동작 흐름

**그림 3-4. 동작 흐름: 경고 한 번을 보고 불량 확률을 고치기 (Bayes)**

```mermaid
sequenceDiagram
    autonumber
    participant O as 관측 (경고 발생)
    participant P as 사전확률
    participant T as 조건부 확률 표
    participant N as 분모 계산
    participant Q as 사후확률
    O->>P: 불량 비율은? → 0.05
    O->>T: 불량일 때 경고 0.8, 정상일 때 경고 0.1
    T->>N: 불량·경고 0.05×0.8 = 0.04
    T->>N: 정상·경고 0.95×0.1 = 0.095
    N->>N: 경고 전체 = 0.04 + 0.095 = 0.135
    N->>Q: 0.04 / 0.135
    Q-->>O: 경고일 때 불량 확률 ≈ 0.296
    Note over P,Q: 다음 관측이 오면 0.296이 새 사전확률
```

1. 사전확률(기본 비율)을 정합니다.
2. 상태마다 관측이 나올 확률을 곱해 "그 상태이면서 관측" 몫을 구합니다.
3. 관측이 나오는 모든 몫을 더해 분모를 만듭니다.
4. 원하는 상태의 몫을 분모로 나눕니다.

**그림 3-5. 동작 흐름: 언어모델이 문장 하나의 NLL을 쌓는 과정**

```mermaid
sequenceDiagram
    autonumber
    participant D as 평가 문장
    participant M as 언어모델
    participant A as 누적기 (로그 합)
    D->>M: 문맥 "나는" → 다음 토큰 "학교" 예측
    M-->>A: p = 0.5 → −ln 0.5 = 0.693 더함
    D->>M: 문맥 "나는 학교" → 다음 토큰 "에" 예측
    M-->>A: p = 0.125 → −ln 0.125 = 2.079 더함
    A->>A: 합 2.773 ÷ 토큰 2개 = 평균 NLL 1.386
    A-->>D: perplexity = exp(1.386) = 4
```

각 토큰의 확률은 **앞 문맥에 조건부**입니다. 문장 확률은 조건부 확률의 곱이고, 토큰들이 서로 독립이라는 뜻이 아닙니다.

<a id="p1"></a>
### 3-1. 조건부 확률과 Bayes

`P(A|B)`는 B가 일어났다는 조건 아래 A일 확률입니다. `P(B) > 0`일 때 `P(A|B) = P(A와 B) / P(B)`입니다.

| 부품 상태 | 전체 | 경고 | 경고 없음 |
| --- | ---: | ---: | ---: |
| 불량 | 50 | 40 | 10 |
| 정상 | 950 | 95 | 855 |
| 합계 | 1,000 | 135 | 865 |

위 개수는 비율대로 나눈 계산상 개수입니다(가상의 부품 검사).

```text
P(불량|경고)
= P(경고|불량)P(불량)
  / [P(경고|불량)P(불량) + P(경고|정상)P(정상)]
= 0.8×0.05 / (0.8×0.05 + 0.1×0.95)
= 0.04 / 0.135 = 8/27 ≈ 0.2963
```

기본 비율을 무시하면 경고의 의미를 크게 오해합니다. 두 사건이 독립이면 조건을 알아도 확률이 바뀌지 않지만, 근거 없이 독립이라고 가정해 조건을 지우면 안 됩니다.

<a id="p2"></a>
### 3-2. 평균과 분산: 질문에 따라 분모가 다르다

```text
평균 μ = Σᵢ pᵢxᵢ
분산 Var(X) = Σᵢ pᵢ(xᵢ-μ)²  = E[X²] - (E[X])²
```

0과 2를 각각 확률 1/2로 뽑는 분포는 평균 1, 편차 `-1, 1`, 제곱 `1, 1`이므로 분산 1입니다. `E[X²] = 2`에서 `(E[X])² = 1`을 빼도 1입니다.

같은 `[0, 2]`가 더 큰 모집단에서 뽑은 독립 표본 두 개라면, 모집단 분산을 어림하는 불편 표본분산은 제곱 편차 합을 `n − 1`로 나눠 `2/(2−1) = 2`입니다. 분포를 알고 계산한 분산 1과 질문이 다릅니다. 표본 평균을 데이터로 계산하면서 자유도 하나를 쓰기 때문에 n으로 나누면 평균적으로 작게 나옵니다. `n = 1`이면 표본분산을 계산할 수 없습니다. 이 설명은 같은 분포에서 독립적으로 뽑은 표본을 전제로 합니다.

<a id="p3"></a>
### 3-3. 로그 확률, NLL, perplexity

```text
한 정답의 NLL = -ln(p_true)
p_true=0.8 → 약 0.2231
p_true=0.2 → 약 1.6094
```

`ln`은 자연로그, `exp`는 그 역함수입니다. 정답 확률이 높을수록 NLL은 작습니다. `ln 0`은 음의 무한대라서 확률이 정확히 0이 되면 손실이 무한대가 됩니다. 그래서 프레임워크는 확률을 먼저 만들지 않고 로짓에서 바로 NLL을 계산합니다(04강 3-3).

```text
평균 NLL = -(1/n)Σᵢ ln(p_true,i)
perplexity = exp(평균 NLL)
```

정답 확률이 1/2과 1/8이면 평균 NLL은 `(ln2 + ln8)/2 = ln4`, perplexity는 4입니다. 확률의 산술 평균 `5/16`에 로그를 씌우면 다른 값이 나옵니다(LAB 3-3). 자연로그 대신 밑 2를 썼다면 단위는 bit이고 되돌릴 때도 `2^`를 씁니다.

정확도(accuracy)는 가장 높은 확률의 답을 맞혔는지 세고, NLL은 정답에 준 확률의 크기까지 봅니다. 정확도가 같아도 확신의 정도가 다르면 NLL이 다릅니다. perplexity는 토크나이저·평가 데이터·문맥 길이·패딩 처리가 같을 때만 비교합니다.

## 4. 기능 한눈에

| 기능 | 식 | 표준 라이브러리 Python | 프레임워크 |
| --- | --- | --- | --- |
| Bayes 사후확률 | `P(B∣A)P(A) / ΣP(B∣·)P(·)` | `lab.py`의 `posterior(prior, tpr, fpr)`, 정확한 분수는 `fractions.Fraction` | — |
| 분포 분산 | `Σ(x − μ)² / n` | `statistics.pvariance(xs)` | `np.var(x)`, `torch.var(x, correction=0)` |
| 불편 표본분산 | `Σ(x − μ)² / (n − 1)` | `statistics.variance(xs)` | `np.var(x, ddof=1)`, `torch.var(x)`(기본 n−1) |
| 로그 | `ln p`, `ln(1+x)` | `math.log`, `math.log1p` | `torch.log`, `torch.log1p` |
| 평균 NLL | `−mean(ln p)` | `lab.py`의 `token_nll(ps)` | `F.cross_entropy(logits, target)`(로짓 입력, 평균) |
| perplexity | `exp(평균 NLL)` | `math.exp(nll)` | `torch.exp(loss)` |
| float 범위 확인 | — | `sys.float_info` | `torch.finfo(torch.float32)` |

NumPy `np.var`의 기본은 n으로 나누고, PyTorch `torch.var`의 기본은 n−1로 나눕니다. 같은 이름이라도 기본값이 다르므로 인자를 적어 둡니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　기준 확률과 관측 증거 → 관측 전후의 확률

1. **Skydive에 요청** “이 실습에서 ‘기준 확률과 관측 증거’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 3-1. Bayes를 정확한 분수로 계산하고 기본 비율 바꿔 보기’입니다.
3. **결과 확인** **관측 전후의 확률**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 조건을 바꾸면 분모에 속하는 표본이 어떻게 달라지나요?

실행기 계획 · 출력 대조 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

저장소 루트에서 실행합니다. 표준 라이브러리만 쓰며 비용은 $0입니다.

### LAB 3-1. Bayes를 정확한 분수로 계산하고 기본 비율 바꿔 보기

`Fraction`은 반올림 없는 분수 계산입니다. 검사 성능(불량의 90% 경고, 정상의 5% 경고)은 그대로 두고 기본 비율만 바꿉니다.

```bash
python3 - <<'PY'
from fractions import Fraction as F
tpr, fpr = F(9, 10), F(1, 20)
for prior in (F(1, 1000), F(1, 100), F(1, 10), F(1, 2)):
    post = prior * tpr / (prior * tpr + (1 - prior) * fpr)
    print(f"불량 비율 {float(prior):>6.1%} -> 경고 시 불량 확률 {post} = {float(post):.4f}")
PY
```

<!-- lab: expect -->
```text
불량 비율   0.1% -> 경고 시 불량 확률 2/113 = 0.0177
불량 비율   1.0% -> 경고 시 불량 확률 2/13 = 0.1538
불량 비율  10.0% -> 경고 시 불량 확률 2/3 = 0.6667
불량 비율  50.0% -> 경고 시 불량 확률 18/19 = 0.9474
```

검사 성능은 같아도 불량이 드물수록 경고의 신뢰도가 크게 떨어집니다. 불량 비율 1%에서 `2/13`은 `lab.py`가 확인하는 값과 같습니다.

### LAB 3-2. 분모 n과 n−1

```bash
python3 - <<'PY'
import statistics as st
xs = [1, 2, 6]
mu = sum(xs) / len(xs)
ss = sum((x - mu) ** 2 for x in xs)
print("평균", mu, "제곱 편차 합", ss)
print("분포 분산   pvariance =", st.pvariance(xs), "=", ss, "/ 3")
print("표본 분산   variance  =", st.variance(xs), "=", ss, "/ 2")
print("E[X²] - μ²  =", sum(x * x for x in xs) / len(xs) - mu ** 2)
try:
    st.variance([5])
except st.StatisticsError as e:
    print("표본 1개:", e)
PY
```

<!-- lab: expect -->
```text
평균 3.0 제곱 편차 합 14.0
분포 분산   pvariance = 4.666666666666667 = 14.0 / 3
표본 분산   variance  = 7 = 14.0 / 2
E[X²] - μ²  = 4.666666666666666
표본 1개: variance requires at least two data points
```

`E[X²] − μ²`의 끝자리가 `pvariance`와 다릅니다. 큰 수끼리 빼는 공식은 반올림 오차가 커서, 라이브러리는 편차를 먼저 구하는 방식으로 계산합니다.

### LAB 3-3. 평균 NLL과 "평균 확률의 로그"는 다르다

```bash
python3 - <<'PY'
import math
ps = [0.5, 0.125]
nll = -sum(math.log(p) for p in ps) / len(ps)
print(f"평균 NLL = {nll:.6f} nats, perplexity = {math.exp(nll):.6f}")
wrong = -math.log(sum(ps) / len(ps))
print(f"틀린 계산 -ln(평균 확률) = {wrong:.6f}, exp = {math.exp(wrong):.6f}")
bits = -sum(math.log2(p) for p in ps) / len(ps)
print(f"밑 2로 계산: 평균 {bits} bits, 2**평균 = {2 ** bits}")
PY
```

<!-- lab: expect -->
```text
평균 NLL = 1.386294 nats, perplexity = 4.000000
틀린 계산 -ln(평균 확률) = 1.163151, exp = 3.200000
밑 2로 계산: 평균 2.0 bits, 2**평균 = 4.0
```

밑을 바꾸면 손실 숫자는 달라지지만(nat ↔ bit), 같은 밑으로 되돌린 perplexity는 4로 같습니다.

### LAB 3-4. 확률을 곱하면 0이 된다

그림 3-3을 확인합니다.

```bash
python3 - <<'PY'
import math, struct, sys
print("float64 최소 정규 양수 :", sys.float_info.min)
print("float64 최소 양수      :", 5e-324, "-> 그 절반은", 5e-324 / 2)
print("0.1의 비트 :", format(struct.unpack(">Q", struct.pack(">d", 0.1))[0], "064b"))
p = 1.0
for _ in range(400):
    p *= 0.1
print("0.1을 400번 곱함 :", p)
logp = sum(math.log(0.1) for _ in range(400))
print(f"ln 0.1을 400번 더함 : {logp:.2f}")
try:
    math.log(p)
except ValueError as e:
    print("ln(0.0):", type(e).__name__)
PY
```

<!-- lab: expect -->
```text
float64 최소 정규 양수 : 2.2250738585072014e-308
float64 최소 양수      : 5e-324 -> 그 절반은 0.0
0.1의 비트 : 0011111110111001100110011001100110011001100110011001100110011010
0.1을 400번 곱함 : 0.0
ln 0.1을 400번 더함 : -921.03
ln(0.0): ValueError
```

비트 문자열은 앞에서부터 부호 1비트, 지수 11비트, 가수 52비트입니다. `0.1`도 2진수로는 정확히 표현되지 않아 가수는 `1001`이 반복되다가 마지막 자리에서 반올림(`...1010`)되어 있습니다.

### LAB 3-5. 실험 묶음 실행

```bash
python3 -B ai-models/math/labs/lab.py --lab probability
```

예상 출력(판정 줄만 비교):

<!-- lab: expect match=regex -->
```text
"lab": "probability".*"status": "PASS"
```

출력의 `synthetic_counts`(부품 10,000개 중 참양성 90, 거짓양성 495)로 개수 표를 직접 그려 보세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| `P(A∣B)`와 `P(B∣A)`는 다름 | 분모 집단이 다름 | 개수 표를 먼저 그리고 분모를 표시 |
| 조건 사건의 확률이 0이면 조건부 확률이 정의되지 않음 | 0으로 나눔 | `lab.py`는 `conditioning event has zero probability` 오류 |
| 불편 표본분산은 표본 2개 이상 필요 | 분모 `n − 1 = 0` | `statistics.variance`는 `StatisticsError` |
| 라이브러리마다 분산 기본 분모가 다름 | NumPy n, PyTorch n−1 | `ddof`·`correction`을 명시 |
| 확률 곱은 float64에서 `4.9e-324` 아래가 0 | 지수 11비트 범위 | 로그 확률을 더함 |
| `ln 0`은 계산 불가 | 음의 무한대 | Python `math.log(0)`은 `ValueError`, NumPy는 `-inf`. 로짓에서 직접 NLL 계산 |
| 0 확률을 작은 값으로 바꾸면 손실이 바뀜 | 임의 보정 | 보정했다면 값과 이유를 기록 |
| perplexity는 같은 조건끼리만 비교 | 토크나이저·데이터·문맥 길이에 따라 값이 달라짐 | 평가 설정을 함께 적음 |
| nat과 bit 혼용 | 로그 밑이 다름 | 같은 밑으로 되돌림(`exp` ↔ `ln`, `2**` ↔ `log2`) |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 경고가 떴으니 불량 확률 80%라고 계산됨 | 조건 방향을 뒤집음 | LAB 3-1처럼 개수 표 분모 출력 |
| 분산이 라이브러리마다 다름 | n과 n−1 | `statistics.pvariance`와 `variance`를 같이 출력 |
| 손실이 `inf` 또는 `nan` | 확률 0의 로그 | 정답 확률의 최솟값 출력, 로짓 경로로 바꿈 |
| 긴 문장의 확률이 정확히 0 | 언더플로 | LAB 3-4처럼 곱 대신 로그 합 |
| perplexity가 손계산과 다름 | 평균 확률에 로그, 또는 밑 혼용 | LAB 3-3의 세 계산 비교 |

## 8. 다음 과정과 자료

- ML: [일반화](../../ml-paper-lab/lessons/01-generalization.md)와 [분류](../../ml-paper-lab/lessons/02-supervised.md)에서 데이터 분할과 확률 지표를 함께 봅니다.
- DL: [언어모델 연결](../../dl-paper-lab/lessons/04-language-model-bridge.md)에서 교차 엔트로피 손실로 이어집니다.
- LLM: [평가](../../llm-paper-lab/lessons/06-evaluation.md)에서 토큰 단위와 평가 조건을 확인합니다.
- 공식 자료: [Stanford CS229 확률 복습](https://cs229.stanford.edu/section/cs229-prob.pdf) §1~2, [Harvard Stat110 강의](https://stat110.hsites.harvard.edu/youtube)(조건부 확률), [Python `statistics` 모듈](https://docs.python.org/3/library/statistics.html), [Python 부동소수점 한계](https://docs.python.org/3/tutorial/floatingpoint.html).

## 확인 문제

<a id="r07"></a>
### R07 — 작은 기본 비율

부품 불량 비율 2%, 불량의 경고율 75%, 정상의 경고율 5%입니다. 경고가 실제 불량일 확률을 10,000개 표와 식으로 각각 구하세요.

<details>
<summary>R07 해설</summary>

불량 200개 중 경고 150개, 정상 9,800개 중 경고 490개입니다. `150/(150+490) = 15/64 = 0.234375`. 식으로도 `0.02×0.75 / (0.02×0.75 + 0.98×0.05)`로 같습니다. 75%는 반대 방향의 조건부 확률입니다.

</details>

<a id="r08"></a>
### R08 — 두 가지 분산

`[2,4,6]`을 같은 확률로 뽑는 분포의 평균과 분산을 구하세요. 같은 세 값을 독립 표본으로 보았을 때 불편 표본분산도 구하고 두 결과가 다른 이유를 설명하세요.

<details>
<summary>R08 해설</summary>

평균 4, 제곱 편차 합 `4+0+4 = 8`. 분포의 분산은 `8/3`, 표본분산은 `8/(3−1) = 4`입니다. 전자는 주어진 분포 자체의 퍼짐, 후자는 표본 평균을 써서 모집단 분산을 어림하는 계산입니다.

</details>

<a id="r09"></a>
### R09 — NLL과 다른 지표

두 정답 토큰의 확률이 `0.25, 0.5`입니다. 평균 NLL과 perplexity를 구하세요. 이 두 값만으로 top-1 정확도도 알 수 있나요?

<details>
<summary>R09 해설</summary>

평균 NLL은 `(ln4 + ln2)/2 = ln(√8) ≈ 1.0397208`. perplexity는 `√8 ≈ 2.8284271`입니다. 다른 후보의 확률을 모르므로 정확도는 정할 수 없습니다.

</details>

### 문제 4 — 언더플로

정답 확률이 모두 0.01인 토큰 200개짜리 문장의 확률을 float64로 곱하면 어떻게 되나요? 평균 NLL과 perplexity는 얼마인가요?

<details>
<summary>문제 4 해설</summary>

`0.01^200 = 1e-400`으로 최소 양수 `4.9e-324`보다 작아 0.0이 됩니다. 로그로 계산하면 평균 NLL은 `−ln 0.01 = ln 100 ≈ 4.605`, perplexity는 100입니다.

</details>

---

[← 02 미분·연쇄법칙](02-derivatives-chain-rule.md) · [학습 순서](../learning-path.md) · [다음: 04 최적화·수치 계산 →](04-optimization-numerics.md)
