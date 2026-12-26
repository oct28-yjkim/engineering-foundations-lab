# 02. 미분·연쇄법칙 딥다이브 — 손실까지 이어지는 변화

[← 01 벡터·행렬](01-vectors-matrices.md) · [학습 순서](../learning-path.md) · [다음: 03 확률·통계 →](03-probability-statistics.md)

[용어 사전](../glossary.md#g02) · [진단 Q04~Q06](../diagnostic.md) · [공식 자료: MIT 18.02 연쇄법칙·기울기](https://ocw.mit.edu/courses/18-02sc-multivariable-calculus-fall-2010/pages/2.-partial-derivatives/part-b-chain-rule-gradient-and-directional-derivatives/)

3을 제곱하면 9입니다. 3을 아주 조금 키우면 결과는 얼마나 늘어날까요? 이 지점의 변화율은 6입니다. 계산이 여러 단계로 이어지면 각 단계의 변화율을 곱하고, 여러 경로로 나뉘면 경로별 결과를 더합니다.

이 강의를 마치면:

- 함수값과 미분값을 구분하고, 중앙 차분으로 미분을 근사합니다.
- 중간값을 두고 연쇄법칙으로 손실의 기울기를 구하고, 공유 경로의 기울기를 더합니다.
- 평균 손실과 합 손실의 기울기가 n배 다르다는 것을 숫자로 확인합니다.
- 20줄짜리 역전파 엔진으로 "저장한 중간값"과 "기울기 누적"이 왜 필요한지 직접 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 함수값 | 지금 높이 | 입력을 함수에 넣어 얻은 결과입니다. 제곱 함수에 3을 넣으면 `f(3) = 9`입니다. |
| 미분(derivative) | 그 자리의 경사 | `f'(3) = 6`. 입력을 아주 조금 늘릴 때 출력이 늘어나는 비율 |
| 중앙 차분(central difference) | 양옆을 재서 경사 어림 | `[f(x+h) − f(x−h)] / 2h` |
| 편미분(partial derivative) | 다른 손잡이는 고정하고 하나만 돌리기 | `∂L/∂w`. 나머지 변수는 상수로 봄 |
| 기울기(gradient) | 손잡이별 경사 목록 | 편미분을 모은 벡터 `(∂L/∂w, ∂L/∂b)` |
| 연쇄법칙(chain rule) | 톱니바퀴 비율 곱하기 | `dL/dw = dL/dz × dz/dw` |
| 계산 그래프 | 계산 순서도 | 값이 연산을 거쳐 손실까지 가는 경로 |
| 순전파(forward) | 앞으로 계산 | 입력에서 손실까지 값을 계산하며 중간값 저장 |
| 역전파(backpropagation) | 뒤로 책임 나누기 | 손실에서 입력 쪽으로 변화율을 곱해 전달 |
| 활성값(activation) | 계산 중 메모해 둔 중간 결과 | 역전파 때 다시 쓰려고 메모리에 남겨 둔 값 |
| 기울기 누적 | 경로별 몫을 합산 | 같은 파라미터로 돌아온 기울기를 `+=`로 더함 |
| half-MSE | 오차 제곱의 절반 평균 | `(1/n)Σ eᵢ²/2`. `/2`는 미분을 깔끔하게 하려는 약속 |
| ReLU | 음수를 0으로 자르는 함수 | `max(0, x)`. 0에서는 미분이 정의되지 않음 |

## 2. 구조

| 구성 | 하는 일 | 이 강의의 예 |
| --- | --- | --- |
| 파라미터 `w, b` | 학습으로 바꿀 숫자 | `ŷ = wx + b` |
| 중간값 `z` | 계산 그래프의 마디. 역전파 때 다시 읽음 | `z = 2w + 1` |
| 손실 `L` | 오차를 숫자 하나로 요약 | `L = z²/2` |
| 국소 미분 | 연산 하나의 입력→출력 변화율 | `dz/dw = 2`, `dL/dz = z` |
| 기울기 버퍼 | 파라미터마다 기울기를 모으는 칸 | PyTorch `w.grad` |
| 수치 미분 검사 | 해석 미분이 맞는지 근사값과 비교 | `lab.py`의 `central_difference` |

**그림 2-1. 논리 구조: L = (2w+1)²/2의 계산 그래프**

```mermaid
flowchart LR
    W["파라미터 w"]
    Z["중간값 z = 2w + 1"]
    L["손실 L = z²/2"]
    W -->|"순전파: ×2 + 1"| Z
    Z -->|"순전파: 제곱 ÷ 2"| L
    L -.->|"역전파: dL/dz = z"| Z
    Z -.->|"역전파: × dz/dw = 2"| W
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class Z,L proc
    class W store
```

실선은 순전파 값, 점선은 역전파로 돌아오는 변화율입니다. 각 연산은 자기 국소 미분만 알면 되고, 전체 기울기는 경로의 국소 미분을 곱한 값입니다.

**그림 2-2. 물리 구조: 순전파 중간값과 기울기가 메모리에 놓이는 곳**

```mermaid
flowchart TB
    subgraph PROC["python3 프로세스 메모리 (프레임워크라면 GPU 메모리)"]
        FWD["순전파 코드"]
        BWD["역전파 코드"]
        P[("파라미터 w<br/>값 2.0")]
        T[("저장된 활성값 (테이프)<br/>z = 5.0")]
        G[("기울기 버퍼 w.grad<br/>0.0에서 시작")]
    end
    FWD -->|"w 읽기"| P
    FWD -->|"z 저장"| T
    BWD -->|"z 읽기"| T
    BWD -->|"+= 10.0"| G
    BWD -.->|"역전파 끝나면 해제"| T
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class FWD,BWD proc
    class P,T,G store
```

역전파는 `dL/dz = z`처럼 순전파 때 계산한 값을 다시 씁니다. 그래서 순전파가 끝나도 중간값을 지우지 않고 역전파가 끝날 때까지 메모리에 둡니다. 큰 모델에서 활성값 메모리가 배치 크기·문맥 길이·층 수에 비례해 커지는 이유입니다. 기울기 버퍼는 덮어쓰지 않고 더하므로 다음 스텝 전에 0으로 비워야 합니다(PyTorch `optimizer.zero_grad()`).

## 3. 동작 흐름

**그림 2-3. 동작 흐름: 순전파 한 번과 역전파 한 번**

```mermaid
sequenceDiagram
    autonumber
    participant F as 순전파
    participant T as 테이프 (저장된 z)
    participant B as 역전파
    participant G as 기울기 버퍼 w.grad
    F->>F: w = 2 읽기
    F->>T: z = 2w + 1 = 5 저장
    F->>F: L = z²/2 = 12.5
    B->>B: dL/dL = 1에서 시작
    B->>T: z = 5 읽기
    B->>B: dL/dz = z = 5
    B->>B: dL/dw = 5 × dz/dw(2) = 10
    B->>G: += 10
    Note over B,G: 같은 w가 두 경로로 쓰이면 경로마다 += 한 번씩
```

1. 순전파는 입력에서 손실까지 계산하면서 역전파에 필요한 중간값을 저장합니다.
2. 역전파는 손실 쪽 변화율 1에서 시작해 연산을 거꾸로 지나며 국소 미분을 곱합니다.
3. 파라미터에 도착한 값은 기울기 버퍼에 **더합니다**. 경로가 둘이면 두 번 더해집니다.

<a id="d1"></a>
### 3-1. 함수값과 변화율은 다르다

`f(x) = x²`에서 `x = 3`의 함수값은 9, 미분값은 `f'(3) = 2×3 = 6`입니다. 높이 9와 그 지점의 경사 6은 다른 값입니다.

```text
중앙 차분 ≈ [f(x+h) - f(x-h)] / (2h)
x=3, h=0.1이면 [3.1² - 2.9²]/0.2 = (9.61-8.41)/0.2 = 6
```

이차식은 중앙 차분이 정확히 맞지만 일반 함수는 유한한 h 때문에 근사 오차가 있습니다. h를 너무 작게 하면 거의 같은 두 수를 빼면서 반올림 오차가 커집니다(LAB 2-1).

처음 쓸 규칙: `d(c)/dx = 0`, `d(x)/dx = 1`, `d(x²)/dx = 2x`, 합의 미분은 미분의 합.

<a id="d2"></a>
### 3-2. 연쇄법칙: 안쪽 변화도 곱하고, 갈라진 경로는 더하기

`L(w) = (2w+1)²/2`를 중간값으로 나눕니다.

```text
w → z=2w+1 → L=z²/2
dz/dw=2       dL/dz=z
dL/dw = (dL/dz)×(dz/dw) = 2z
```

`w = 2`이면 `z = 5`, 손실 `12.5`, 기울기 `5×2 = 10`입니다. 바깥 제곱만 보고 5라고 답하면 안쪽 변화율 2를 놓친 것입니다. 작은 변화 `Δw`에 대해 `ΔL ≈ 10×Δw`라는 국소 예측입니다.

같은 중간값이 두 곳으로 가면 경로별 기여를 **더합니다**. `u = 2w`, `L = u² + u`라면:

**그림 2-4. 논리 구조: 공유 경로가 있는 계산 그래프**

```mermaid
flowchart LR
    W["w"]
    U["u = 2w"]
    SQ["u²"]
    L["L = u² + u"]
    W -->|"×2"| U
    U -->|"제곱 경로"| SQ
    SQ -->|"더하기"| L
    U -->|"그대로 경로"| L
    L -.->|"제곱 경로 몫: 2u"| U
    L -.->|"그대로 경로 몫: 1"| U
    U -.->|"(2u + 1) × 2"| W
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class U,SQ,L proc
```

```text
dL/du = 2u + 1        (두 경로의 합)
dL/dw = (2u+1)×2
```

딥러닝의 역전파도 같은 파라미터로 돌아오는 영향을 누적합니다. 가중치를 여러 위치에서 공유하는 합성곱·순환 신경망·임베딩 공유가 모두 이 규칙을 씁니다.

<a id="d3"></a>
### 3-3. 여러 파라미터와 배치 평균

`ŷ = wx + b`에서 조정할 숫자는 `w, b` 두 개입니다. `w`로 미분할 때는 `b`를 고정하고, `b`로 미분할 때는 `w`를 고정합니다(편미분 `∂`). 편미분을 모은 것이 기울기입니다.

```text
e = wx+b-y
L = e²/2
∂L/∂w = e×x
∂L/∂b = e
```

`x=3, y=4, w=1, b=0`이면 `e = -1`, 기울기는 `(-3, -1)`입니다. `x`와 `y`는 데이터라 미분 대상이 아닙니다.

표본이 n개이면 이 강의는 손실을 `L = (1/n)Σᵢ(eᵢ²/2)`로 정의합니다. 그러면 `∂L/∂w = (1/n)Σᵢ eᵢxᵢ`, `∂L/∂b = (1/n)Σᵢ eᵢ`입니다. 합 손실은 기울기가 n배, 흔히 쓰는 MSE `mean(e²)`는 half-MSE의 2배입니다. 코드의 `sum`/`mean`과 `/2` 유무가 다르면 식이 맞아도 숫자가 다릅니다(LAB 2-3).

<a id="d4"></a>
### 3-4. 수치 미분은 검사 도구

직접 구현한 미분을 수치 미분과 비교하면 부호·계수·경로 누락을 찾을 수 있습니다. 파라미터 하나씩만 바꾸고 나머지는 고정합니다. float64에서 중앙 차분은 h가 `1e-5` 근처일 때 오차가 가장 작고, 그보다 크면 근사 오차, 작으면 반올림 오차가 커집니다.

`ReLU(x) = max(0, x)`는 음수 쪽 기울기 0, 양수 쪽 기울기 1입니다. 0에서는 양쪽 기울기가 달라 미분값이 없습니다. 중앙 차분은 0.5를 내지만 "0에서 도함수가 0.5"는 아닙니다. PyTorch는 0에서 기울기를 0으로 정해 쓰는데, 이것은 구현 관례이지 수학적 미분값이 아닙니다.

## 4. 기능 한눈에

| 기능 | 식 | 이 코스 코드 | 프레임워크에서 |
| --- | --- | --- | --- |
| 중앙 차분 | `[f(x+h) − f(x−h)] / 2h` | `lab.py`의 `central_difference(f, x, h)` | `torch.autograd.gradcheck`(float64 입력 권장) |
| 연쇄법칙 | `dL/dw = dL/dz · dz/dw` | LAB 2-2의 `backward` | `loss.backward()` |
| 경로 합산 | 경로별 곱의 합 | `p.grad = p.grad + local * n.grad` | `w.grad`가 누적됨 |
| 기울기 비우기 | 다음 스텝 전 0으로 | `w.grad = 0.0` | `optimizer.zero_grad()` |
| 평균·합 손실 | 기울기 n배 차이 | LAB 2-3 | `nn.MSELoss(reduction="mean")`, `"sum"` |
| 미분 불가 지점 | 좌·우 기울기 비교 | LAB 2-4 | ReLU 0에서 기울기 0(관례) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　미분 간격과 연산 순서 → 수치 미분과 연쇄법칙으로 구한 값의 차이

1. **Skydive에 요청** “이 실습에서 ‘미분 간격과 연산 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 2-1. h 크기에 따라 수치 미분 오차가 어떻게 변하나’입니다.
3. **결과 확인** **수치 미분과 연쇄법칙으로 구한 값의 차이**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 중간 계산 한 단계의 미분값이 0이면 그 경로의 기울기는 어떻게 바뀌나요?

실행기 계획 · 출력 대조 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

저장소 루트에서 실행합니다. 표준 라이브러리만 쓰며 비용은 $0입니다.

### LAB 2-1. h 크기에 따라 수치 미분 오차가 어떻게 변하나

`f(x) = x³`의 `x = 2`에서 정확한 미분은 12입니다. h를 `1e-1`부터 `1e-12`까지 줄이며 오차를 봅니다.

```bash
python3 - <<'PY'
f = lambda x: x * x * x
for k in range(1, 13):
    h = float(f"1e-{k}")
    d = (f(2 + h) - f(2 - h)) / (2 * h)
    print(f"h=1e-{k:02d} 오차={abs(d - 12):.1e}")
PY
```

<!-- lab: expect -->
```text
h=1e-01 오차=1.0e-02
h=1e-02 오차=1.0e-04
h=1e-03 오차=1.0e-06
h=1e-04 오차=1.0e-08
h=1e-05 오차=2.1e-10
h=1e-06 오차=3.5e-10
h=1e-07 오차=6.3e-09
h=1e-08 오차=7.3e-08
h=1e-09 오차=9.9e-07
h=1e-10 오차=9.9e-07
h=1e-11 오차=9.9e-07
h=1e-12 오차=1.1e-03
```

h가 클 때는 오차가 `h²`로 줄어들다가(근사 오차), `1e-5` 근처에서 가장 작고, 더 작아지면 다시 커집니다(반올림 오차). "작을수록 정확하다"가 아닙니다.

### LAB 2-2. 20줄 역전파 엔진

그림 2-2·2-3을 코드로 만듭니다. 곱셈 노드는 순전파 때 상대편 값(국소 미분)을 저장해 두고, 역전파 때 그 값을 곱합니다. 마지막 두 줄은 기울기를 더하지 않고 덮어쓰면 공유 경로에서 답이 틀린다는 것을 보여 줍니다.

```bash
python3 - <<'PY'
class V:
    def __init__(self, v, parents=()):
        self.v, self.parents, self.grad = v, parents, 0.0
    def __add__(self, o):
        o = o if isinstance(o, V) else V(o)
        return V(self.v + o.v, ((self, 1.0), (o, 1.0)))
    def __mul__(self, o):
        o = o if isinstance(o, V) else V(o)
        return V(self.v * o.v, ((self, o.v), (o, self.v)))  # 국소 미분 = 상대편 값(저장)
    __radd__, __rmul__ = __add__, __mul__

def backward(out, accumulate=True):
    order, seen = [], set()
    def visit(n):
        if id(n) not in seen:
            seen.add(id(n))
            for p, _ in n.parents:
                visit(p)
            order.append(n)
    visit(out)
    out.grad = 1.0
    for n in reversed(order):
        for p, local in n.parents:
            p.grad = p.grad + local * n.grad if accumulate else local * n.grad

w = V(2.0); z = 2 * w + 1; L = z * z * 0.5
backward(L)
print(f"L={L.v} 저장된 z={z.v} dL/dw={w.grad}")
for acc in (True, False):
    w = V(3.0); u = 2 * w; J = u * u + u
    backward(J, accumulate=acc)
    print(f"J={J.v} dJ/dw={w.grad} ({'+= 누적' if acc else '= 덮어쓰기'})")
PY
```

<!-- lab: expect -->
```text
L=12.5 저장된 z=5.0 dL/dw=10.0
J=42.0 dJ/dw=26.0 (+= 누적)
J=42.0 dJ/dw=12.0 (= 덮어쓰기)
```

`w = 3`이면 `u = 6`, 정답은 `(2u+1)×2 = 26`입니다. 덮어쓰기 버전은 마지막으로 도착한 경로의 몫만 남아 틀린 값을 냅니다.

### LAB 2-3. 평균 손실과 합 손실

표본 `(1,2), (2,3), (3,5)`, `w=1, b=0`에서 세 가지 손실 정의의 기울기를 비교합니다.

```bash
python3 - <<'PY'
data = [(1, 2), (2, 3), (3, 5)]
w, b = 1.0, 0.0
e = [w * x + b - y for x, y in data]
n = len(data)
gw = sum(ei * x for ei, (x, _) in zip(e, data))
gb = sum(e)
print("오차 e =", e)
print(f"합 half-MSE   기울기 (w, b) = ({gw}, {gb})")
print(f"평균 half-MSE 기울기 (w, b) = ({gw / n}, {gb / n:.4f})")
print(f"평균 MSE      기울기 (w, b) = ({2 * gw / n}, {2 * gb / n:.4f})")
PY
```

<!-- lab: expect -->
```text
오차 e = [-1.0, -1.0, -2.0]
합 half-MSE   기울기 (w, b) = (-9.0, -4.0)
평균 half-MSE 기울기 (w, b) = (-3.0, -1.3333)
평균 MSE      기울기 (w, b) = (-6.0, -2.6667)
```

같은 데이터, 같은 파라미터인데 손실 정의만 바꿔도 기울기가 3배, 2배 달라집니다. 학습률은 이 정의와 짝을 이루므로, 코드를 옮길 때 `reduction`을 같이 확인합니다.

### LAB 2-4. ReLU의 0에서 무슨 일이 생기나

```bash
python3 -B - <<'PY'
import sys
sys.path.insert(0, "ai-models/math/labs")
from lab import central_difference
relu = lambda x: max(0.0, x)
h = 1e-6
print("중앙 차분 at 0:", central_difference(relu, 0.0, h))
print("왼쪽 기울기   :", (relu(0.0) - relu(-h)) / h)
print("오른쪽 기울기 :", (relu(h) - relu(0.0)) / h)
print("x=0.5에서     :", central_difference(relu, 0.5, h))
PY
```

<!-- lab: expect -->
```text
중앙 차분 at 0: 0.5
왼쪽 기울기   : 0.0
오른쪽 기울기 : 1.0
x=0.5에서     : 1.000000000001
```

왼쪽 0과 오른쪽 1이 다르므로 0에서는 미분값이 없습니다. 중앙 차분 0.5는 두 값의 평균일 뿐입니다.

### LAB 2-5. 실험 묶음 실행

```bash
python3 -B ai-models/math/labs/lab.py --lab derivatives
```

예상 출력(판정 줄만 비교):

<!-- lab: expect match=regex -->
```text
"lab": "derivatives".*"status": "PASS"
```

출력의 `finite_difference_errors`에서 h별 오차를 LAB 2-1과 비교해 보세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 중앙 차분은 h가 너무 작으면 오히려 부정확 | float64 상대 오차 약 `2.2e-16`. 거의 같은 수를 빼면 유효숫자가 사라짐 | float64에서 h는 `1e-5`~`1e-6` 근처부터 시험, 여러 h로 비교 |
| 수치 미분은 파라미터마다 함수를 2번 계산 | 파라미터 N개면 2N번 순전파 | 검사에만 쓰고 학습에는 역전파 사용 |
| ReLU·절댓값은 꺾인 점에서 미분 불가 | 좌·우 기울기가 다름 | 꺾인 점을 피해서 수치 검사. 프레임워크 관례값(ReLU는 0)을 수학 정답으로 쓰지 않음 |
| 기울기 버퍼는 누적됨 | 공유 경로 합산을 위해 `+=` | 스텝마다 `optimizer.zero_grad()` |
| 활성값 메모리가 배치·문맥 길이에 비례 | 역전파가 끝날 때까지 중간값을 보관 | 배치 축소, 활성값 재계산(gradient checkpointing) |
| `sum`·`mean`, `/2` 유무에 따라 기울기 n배·2배 차이 | 손실 정의가 다름 | 손실 정의를 적고 학습률을 같이 맞춤 |
| float32로 기울기 검사하면 오차가 큼 | float32 상대 오차 약 `1.2e-7` | `gradcheck`는 float64 입력으로 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 해석 기울기가 수치 기울기의 정확히 절반·2배 | 안쪽 미분 누락, `/2` 또는 평균 정의 차이 | LAB 2-3처럼 손실 정의별로 계산 |
| 공유 파라미터의 기울기가 한 경로 값만 나옴 | 누적 대신 덮어쓰기 | LAB 2-2의 `accumulate=False`와 비교 |
| 스텝마다 기울기가 계속 커짐 | 기울기 버퍼를 비우지 않음 | 스텝 전후 `w.grad` 출력 |
| h를 줄였더니 수치 미분이 더 나빠짐 | 반올림 오차 | LAB 2-1처럼 h를 바꿔 가며 오차 표 출력 |
| 기울기가 0.5 같은 애매한 값 | 미분 불가 지점(ReLU 0)에서 검사 | 좌·우 기울기를 따로 계산(LAB 2-4) |
| 메모리 부족이 역전파에서 남 | 저장된 활성값 | 배치 크기를 절반으로 줄여 재현 |

## 8. 다음 과정과 자료

- ML: [목적함수](../../ml-paper-lab/lessons/02-supervised.md)에서 "무엇을 미분하는가"를 정합니다.
- DL: [역전파](../../dl-paper-lab/lessons/01-backprop-optimization.md)에서 층별 기울기를 연결합니다. 역전파 엔진 전체 구현은 [DL 시스템](../../../ai-mlops/dl-systems/README.md) 코스에서 이어집니다.
- LLM: [적응 학습](../../llm-paper-lab/lessons/02-adaptation-alignment.md)에서 어떤 파라미터를 고정하고 어떤 파라미터만 갱신하는지 봅니다.
- 공식 자료: [MIT 18.01 미분 정의와 기본 규칙](https://ocw.mit.edu/courses/18-01sc-single-variable-calculus-fall-2010/pages/1.-differentiation/part-a-definition-and-basic-rules/), [MIT 18.02 연쇄법칙·기울기](https://ocw.mit.edu/courses/18-02sc-multivariable-calculus-fall-2010/pages/2.-partial-derivatives/part-b-chain-rule-gradient-and-directional-derivatives/), [PyTorch autograd 동작 방식](https://docs.pytorch.org/docs/stable/notes/autograd.html)(저장된 텐서·기울기 누적).

## 확인 문제

<a id="r04"></a>
### R04 — 변화율

`f(x)=2x³`의 `x=-1`에서 함수값과 미분값을 구하세요. `h=0.01`의 중앙 차분과도 비교하세요.

<details>
<summary>R04 해설</summary>

함수값은 `-2`, 미분값은 `6x² = 6`입니다. 중앙 차분은 `6 + 2h² = 6.0002`로 근사 오차가 있습니다. 함수값이 음수여도 변화율은 양수일 수 있습니다.

</details>

<a id="r05"></a>
### R05 — 연결과 분기

`L(w)=(4w+1)²/2`의 `w=0.5`에서 미분을 구하세요. 별도 함수 `u=3w`, `J=u²+u`의 `w=1`에서 `dJ/dw`도 두 경로를 표시해 구하세요.

<details>
<summary>R05 해설</summary>

첫 함수는 `z = 3`, `dL/dz = 3`, `dz/dw = 4`이므로 `12`. 별도 함수는 `u = 3`, 제곱 경로 기여 `2u×3 = 18`, 그대로 경로 기여 `1×3 = 3`, 합은 `21`입니다.

</details>

<a id="r06"></a>
### R06 — 평균 손실

두 표본 `(x,y)=(1,1),(2,2)`에 `ŷ=wx+b`를 씁니다. `w=0,b=1`일 때 **평균 half-MSE**와 `w,b`의 기울기를 구하세요.

<details>
<summary>R06 해설</summary>

오차는 `0, -1`. 손실은 `(0²/2 + (-1)²/2)/2 = 0.25`. w의 기울기는 `(0×1 + (-1)×2)/2 = -1`, b의 기울기는 `(0 - 1)/2 = -0.5`입니다. 제곱의 1/2과 표본 평균의 1/2은 서로 다른 이유로 들어갑니다.

</details>

### 문제 4 — 메모리

순전파가 끝난 뒤 중간값 `z`를 지우면 역전파에서 무엇을 계산할 수 없나요? 이 메모리를 줄이는 방법 하나를 말하세요.

<details>
<summary>문제 4 해설</summary>

`dL/dz = z`처럼 국소 미분이 순전파 값에 의존하는 연산은 그 값을 다시 읽어야 합니다. `z`가 없으면 `dL/dw`를 계산할 수 없습니다. 줄이는 방법은 배치 크기 축소, 또는 일부 중간값만 저장하고 역전파 때 다시 계산하는 활성값 재계산(gradient checkpointing)입니다.

</details>

---

[← 01 벡터·행렬](01-vectors-matrices.md) · [학습 순서](../learning-path.md) · [다음: 03 확률·통계 →](03-probability-statistics.md)
