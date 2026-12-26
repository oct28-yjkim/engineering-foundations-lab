# 01. 벡터·행렬 딥다이브 — 숫자 묶음이 모델 계산이 되기까지

[학습 순서](../learning-path.md) · [다음: 02 미분·연쇄법칙 →](02-derivatives-chain-rule.md)

[용어 사전](../glossary.md#g01) · [진단 Q01~Q03](../diagnostic.md) · [공식 자료: Stanford CS229 선형대수 복습](https://cs229.stanford.edu/section/cs229-linalg.pdf)

퀴즈에서 한 문제를 맞히고 세 문제를 틀렸습니다. 정답 하나에 2점, 오답 하나에 감점 1점이라면 총점은 몇 점일까요?

정답으로 2점을 얻고 오답으로 3점을 잃었으니 총점은 −1점입니다. 맞고 틀린 개수를 순서대로 적은 `[1, 3]`과 배점을 적은 `[2, -1]`이 **벡터**입니다. 같은 자리끼리 곱하면 `[2, -3]`, 그 둘을 더하면 숫자 하나인 `-1`이 나옵니다. 이 마지막 계산까지 한 것을 **내적**이라고 합니다.

여러 사람의 점수를 한꺼번에 구하려면 어떻게 할까요? 사람마다 한 줄씩 적어서 표를 만들고 같은 배점을 각 줄에 적용하면 됩니다. 그 표가 행렬이고, 한 줄씩 내적을 계산하는 일이 첫 실습에서 해 볼 행렬 곱입니다.

이 강의를 마치면:

- 내적·행렬 곱·투영을 손으로 계산하고 코드 결과와 맞춥니다.
- `A(m×n)·B(n×k) = m×k` 규칙으로 계산 전에 결과 크기를 말합니다.
- 투영 뒤 남는 벡터가 기준 방향과 직각(내적 0)인지 검산합니다.
- 행렬이 메모리에 한 줄로 저장되고, 전치는 데이터를 옮기지 않고 보폭만 바꾼다는 것을 실제 바이트 위치로 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 스칼라(scalar) | 숫자 한 개 | `3`처럼 크기만 있는 값 |
| 벡터(vector) | 칸 수가 정해진 숫자 줄 | 순서 있는 숫자 묶음 `[1, 3]`. 원소 개수가 차원 |
| 내적(dot product) | 짝끼리 곱해 모두 더한 점수 | 같은 위치의 숫자끼리 곱한 뒤 모두 더한 값입니다. `Σᵢ xᵢwᵢ`의 결과는 숫자 하나입니다. |
| 행렬(matrix) | 숫자 표 | `m×n`은 행 m개, 열 n개. 이 코스는 한 행 = 한 표본(sample), 한 열 = 한 특성(feature) |
| 크기(shape) | 표의 세로·가로 칸 수 | `(2, 3)`. 곱셈이 되는지와 결과 크기를 정함 |
| 전치(transpose) | 표를 대각선으로 뒤집기 | `Xᵀ`. 행과 열을 바꿈. `(2, 3)` → `(3, 2)` |
| 노름(norm) | 화살표 길이 | `‖x‖ = √(Σxᵢ²)`. 원소 개수와 다름 |
| 직교(orthogonal) | 직각 | 두 벡터의 내적이 0 |
| 투영(projection) | 직각으로 내린 그림자 | `(x·u)/(u·u) × u` |
| 잔차(residual) | 그림자를 빼고 남은 부분 | `x − 투영`. 기준 방향과 직교 |
| 보폭(stride) | 다음 칸까지 건너뛸 거리 | 메모리에서 행이나 열 하나를 넘어갈 때 이동하는 바이트 수 |

## 2. 구조

| 구성 | 하는 일 | 이 강의의 예 |
| --- | --- | --- |
| 벡터 `x` | 한 표본의 특성 값들 | `x = [1, 3]` |
| 가중치 `w`, 편향 `b` | 특성마다 곱할 중요도, 모든 표본에 같이 더할 값 | `ŷ = x·w + b` |
| 행렬 `X` | 표본 n개를 행으로 쌓은 표 | `X(n×d)` |
| 행렬 곱 | 행 × 열 내적을 결과 칸마다 반복 | `Xw(n×1)`, 어텐션의 `QKᵀ` |
| 투영 | 벡터를 기준 방향 성분과 나머지로 나눔 | 주성분 분석(PCA)·최소제곱의 기본 단위 |

**그림 1-1. 논리 구조: 선형 예측에서 크기가 이어지는 방식**

```mermaid
flowchart LR
    X["입력 X<br/>n×d (한 행 = 한 표본)"]
    W["가중치 w<br/>d×1"]
    B["편향 b<br/>스칼라"]
    MM["행렬 곱 Xw"]
    ADD["더하기 Xw + b"]
    Y["예측 ŷ<br/>n×1 (표본마다 숫자 하나)"]
    X -->|"n×d"| MM
    W -->|"d×1"| MM
    MM -->|"n×1"| ADD
    B -->|"모든 행에 같은 값"| ADD
    ADD -->|"n×1"| Y
    X -.->|"가운데 d가 같은지 검사"| W
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class MM,ADD proc
    class X,W,B,Y store
```

가운데 크기 `d`가 같아야 곱할 수 있고, 바깥 크기 `n`과 `1`이 결과 크기가 됩니다. 어텐션 점수 `QKᵀ`도 같습니다. `Q(토큰 수×차원)`과 `Kᵀ(차원×토큰 수)`를 곱하면 `토큰 수×토큰 수` 표가 나옵니다.

**그림 1-2. 물리 구조: 2×3 행렬이 메모리에 놓이는 방식(행 우선)**

```mermaid
flowchart TB
    subgraph PROC["python3 프로세스 메모리"]
        BUF[("연속 버퍼 48바이트 (float64 6개)<br/>0: 1.0 · 8: 2.0 · 16: 3.0 · 24: 4.0 · 32: 5.0 · 40: 6.0")]
        VX["보기 X<br/>shape (2, 3) · stride (24, 8)"]
        VT["보기 Xᵀ<br/>shape (3, 2) · stride (8, 24)"]
        LST["Python 리스트의 리스트<br/>행마다 별도 객체 (연속 아님)"]
    end
    VX -->|"X(1,0): 1×24 + 0×8 = 24번 바이트"| BUF
    VT -->|"Xᵀ(0,1): 0×8 + 1×24 = 24번 바이트"| BUF
    LST -.->|"array·NumPy·PyTorch로 바꾸면 연속 버퍼"| BUF
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class VX,VT,LST proc
    class BUF store
```

`X = [[1,2,3],[4,5,6]]`은 메모리에 `1,2,3,4,5,6` 한 줄로 놓입니다. 행 하나를 넘으면 3칸(24바이트), 열 하나를 넘으면 1칸(8바이트)을 건너뜁니다. 위치는 `i×stride[0] + j×stride[1]`입니다. 전치 `Xᵀ`는 같은 버퍼를 두고 보폭만 `(8, 24)`로 바꾼 "보기"라서 복사가 없습니다. NumPy `X.T`와 PyTorch `X.T`가 이렇게 동작합니다. 이 코스의 `lab.py`는 리스트의 리스트를 쓰므로 계산 규칙만 확인하고, 메모리 배치는 LAB 1-4에서 `array`로 확인합니다.

## 3. 동작 흐름

**그림 1-3. 동작 흐름: 행렬 곱 AB 한 번**

```mermaid
sequenceDiagram
    autonumber
    participant C as 호출 코드
    participant S as 크기 검사
    participant K as 칸 계산 (행 i · 열 j)
    participant R as 결과 행렬
    C->>S: A(m×n), B(n'×k) 전달
    alt n = n'
        S-->>C: 결과 크기 m×k 확정
        loop i = 1..m, j = 1..k
            C->>K: A의 i번째 행, B의 j번째 열
            K->>K: 짝 곱 n개를 모두 더함 (내적)
            K-->>R: (i, j) 칸 채움
        end
        R-->>C: m×k 행렬
    else n ≠ n'
        S-->>C: 오류 (자르거나 0을 채우지 않음)
    end
```

1. 곱하기 전에 크기부터 확인합니다. 가운데 크기가 다르면 계산을 시작하지 않습니다.
2. 결과의 `(i, j)` 칸 하나는 A의 i번째 **행**과 B의 j번째 **열**의 내적입니다.
3. 결과 칸 수는 `m×k`, 칸마다 곱셈 n번이므로 곱셈은 모두 `m×n×k`번입니다. 행렬이 커질수록 계산량이 세제곱으로 늘어나는 이유입니다.

<a id="v1"></a>
### 3-1. 벡터와 내적

숫자 하나 `3`은 스칼라, 순서가 있는 숫자 묶음 `[1, 3]`은 벡터입니다. 벡터의 "길이 2"는 **원소 개수**이고 3-3의 기하학적 길이(노름)와 다릅니다.

같은 개수의 원소를 가진 벡터 `x, w`의 내적은 짝끼리 곱해 모두 더합니다.

```text
x = [1, 3], w = [2, -1]
x·w = 1×2 + 3×(-1) = -1
```

결과는 숫자 하나입니다. `Σᵢ xᵢwᵢ`의 `Σ`는 "모두 더하라", 아래 첨자 `i`는 몇 번째 원소인지를 뜻합니다. `(1×2, 3×(-1)) = (2, -3)`에서 멈추면 원소별 곱이지 내적이 아닙니다.

선형 예측 `ŷ = x·w + b`는 각 입력에 중요도 `w`를 곱해 더하고 공통값 `b`를 더하는 계산입니다. 학습은 이 `w, b`를 오차에 맞춰 바꾸는 과정이며 02·04강에서 다룹니다.

<a id="v2"></a>
### 3-2. 행렬 곱은 크기부터

```text
A가 m×n, B가 n×k이면 AB는 m×k
가운데 n이 같아야 곱할 수 있다.
```

```text
X = [[1, 2],       w = [[3],
     [0, -1]]          [-2]]

Xw = [[1×3 + 2×(-2)],   = [[-1],
      [0×3 + (-1)×(-2)]]    [ 2]]
```

`X(2×2)·w(2×1)`이므로 두 표본의 예측 `2×1`이 나옵니다. 본문에서 `[3, -2]`처럼 쓰더라도 행렬 곱을 할 때는 열벡터 `(2×1)`인지 행벡터 `(1×2)`인지 정합니다. NumPy의 1차원 배열 `(2,)`는 행·열 구분이 없어 수학 규칙과 다르게 동작할 수 있습니다(6절).

`Xᵀ`는 행과 열을 바꿉니다. `X(2×3)`이면 `Xᵀ(3×2)`입니다. `AB`가 된다고 `BA`도 되는 것은 아니고, 둘 다 되어도 결과 크기와 값이 다를 수 있습니다.

<a id="v3"></a>
### 3-3. 길이, 직각, 투영

노름 `‖x‖`는 원소 제곱의 합에 제곱근을 씌운 값입니다. `x = (3, 4)`이면 `‖x‖ = √(9+16) = 5`입니다. `‖x‖² = 25`와 길이 5를 구분합니다.

두 벡터의 내적이 0이면 직교(직각)입니다. 기준 벡터 `u` 방향 직선 위에 `x`의 그림자를 직각으로 내린 것이 **투영**입니다.

```text
투영 = (x·u)/(u·u) × u
잔차 r = x - 투영
검산: r·u = 0
```

`x = (3, 1)`, `u = (1, 1)`이면 `x·u = 4`, `u·u = 2`. 투영은 `2×(1, 1) = (2, 2)`, 잔차는 `(1, -1)`, 검산 `r·u = 1 - 1 = 0`입니다.

분모 `u·u`는 기준 벡터의 길이를 지우는 보정입니다. `u`를 `(2, 2)`로 바꿔도 같은 직선이므로 투영은 `(2, 2)` 그대로여야 합니다. 분모를 빼먹으면 기준 벡터를 늘리기만 해도 답이 바뀝니다. 0벡터는 방향이 없고 분모도 0이므로 투영할 수 없습니다. 주성분 분석과 최소제곱은 이 "남는 성분"을 가장 작게 만드는 방향·계수를 찾는 계산입니다.

## 4. 기능 한눈에

| 기능 | 식 | 표준 라이브러리 Python | NumPy·PyTorch |
| --- | --- | --- | --- |
| 내적 | `Σ xᵢwᵢ` | `sum(a*b for a, b in zip(x, w, strict=True))` | `x @ w`, `torch.dot(x, w)` |
| 행렬 곱 | `(AB)ᵢⱼ = A의 i행 · B의 j열` | `[[dot(r, c) for c in zip(*B)] for r in A]` | `A @ B` |
| 전치 | `(Xᵀ)ᵢⱼ = Xⱼᵢ` | `[list(c) for c in zip(*X)]` (복사) | `X.T` (복사 없이 보폭만 교환) |
| 노름 | `√Σxᵢ²` | `math.hypot(*x)` | `np.linalg.norm(x)`, `torch.linalg.norm(x)` |
| 투영 | `(x·u)/(u·u) × u` | `lab.py`의 `projection(x, u)` | `(x @ u) / (u @ u) * u` |
| 크기·보폭 | — | `memoryview(...).shape`, `.strides` | `.shape`, NumPy `.strides`(바이트), PyTorch `.stride()`(원소 수) |
| 검사 | 크기 불일치·0 방향·NaN 거부 | `lab.py`의 `dot`·`matmul`·`projection` | 연산이 `RuntimeError`·`ValueError` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　벡터 방향과 행렬 모양 → 손계산과 코드의 곱셈 결과

1. **Skydive에 요청** “이 실습에서 ‘벡터 방향과 행렬 모양’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 1-1. 손계산을 코드로 다시 하기’입니다.
3. **결과 확인** **손계산과 코드의 곱셈 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 두 행렬을 곱할 수 있는 조건과 결과 행렬의 크기를 설명해 보세요.

실행기 계획 · 출력 대조 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

저장소 루트에서 실행합니다. Python 3.10 이상 표준 라이브러리만 쓰므로 설치·네트워크·비용이 없습니다($0). 각 블록을 실행하기 전에 결과 크기와 값을 먼저 손으로 적어 보세요.

### LAB 1-1. 손계산을 코드로 다시 하기

3-1·3-2의 예제를 그대로 계산합니다.

```bash
python3 - <<'PY'
x, w = [1, 3], [2, -1]
print("원소별 곱 =", [a * b for a, b in zip(x, w)])
print("내적 x·w  =", sum(a * b for a, b in zip(x, w)))
X = [[1, 2], [0, -1]]
W = [[3], [-2]]
XW = [[sum(a * b for a, b in zip(row, col)) for col in zip(*W)] for row in X]
print("Xw =", XW, "크기", (len(XW), len(XW[0])))
XT = [list(c) for c in zip(*[[1, 2, 3], [4, 5, 6]])]
print("(2×3)ᵀ =", XT, "크기", (len(XT), len(XT[0])))
PY
```

<!-- lab: expect -->
```text
원소별 곱 = [2, -3]
내적 x·w  = -1
Xw = [[-1], [2]] 크기 (2, 1)
(2×3)ᵀ = [[1, 4], [2, 5], [3, 6]] 크기 (3, 2)
```

첫 두 줄이 퀴즈 채점 결과입니다. 세 번째 줄부터는 예제가 바뀝니다. 행렬의 두 행이 각각 `[1, 2]`, `[0, -1]`이고 가중치가 `[3, -2]`일 때 첫 줄은 `1×3 + 2×(-2) = -1`, 둘째 줄은 `0×3 + (-1)×(-2) = 2`입니다. 같은 두 칸끼리 짝지을 수 있어야 계산이 된다는 점에 주목하세요.

### LAB 1-2. 크기가 안 맞을 때 조용히 틀리는 코드

Python `zip`은 짧은 쪽에 맞춰 남는 원소를 버립니다. 오류 없이 틀린 값이 나오는 가장 흔한 경우입니다.

```bash
python3 -B - <<'PY'
import sys
sys.path.insert(0, "ai-models/math/labs")
from lab import dot, LabError
x, short = [2, 5, -1], [1, 1]
print("zip으로 곱하면:", sum(a * b for a, b in zip(x, short)), "<- 세 번째 원소 -1이 버려짐")
try:
    sum(a * b for a, b in zip(x, short, strict=True))
except ValueError as e:
    print("zip(strict=True):", e)
try:
    dot(x, short)
except LabError as e:
    print("lab.py dot:", e)
PY
```

<!-- lab: expect -->
```text
zip으로 곱하면: 7 <- 세 번째 원소 -1이 버려짐
zip(strict=True): zip() argument 2 is shorter than argument 1
lab.py dot: dot dimension mismatch
```

### LAB 1-3. 투영과 잔차 검산

기준 벡터를 늘려도 투영이 그대로인지, 잔차가 기준 방향과 직교하는지 확인합니다.

```bash
python3 -B - <<'PY'
import sys
sys.path.insert(0, "ai-models/math/labs")
from lab import dot, projection, LabError
x = [3, 1]
for u in ([1, 1], [2, 2], [5, 5]):
    p = projection(x, u)
    r = [a - b for a, b in zip(x, p)]
    print(f"u={u} 투영={p} 잔차={r} 잔차·u={dot(r, u)}")
try:
    projection(x, [0, 0])
except LabError as e:
    print("u=[0, 0]:", e)
PY
```

<!-- lab: expect -->
```text
u=[1, 1] 투영=[2.0, 2.0] 잔차=[1.0, -1.0] 잔차·u=0.0
u=[2, 2] 투영=[2.0, 2.0] 잔차=[1.0, -1.0] 잔차·u=0.0
u=[5, 5] 투영=[2.0, 2.0] 잔차=[1.0, -1.0] 잔차·u=0.0
u=[0, 0]: zero direction has no projection axis
```

### LAB 1-4. 행렬이 메모리에 놓이는 방식

그림 1-2를 실제 바이트로 확인합니다. `array("d")`는 float64를 연속으로 담는 버퍼이고, `memoryview`로 2×3 모양을 씌웁니다.

```bash
python3 - <<'PY'
from array import array
buf = array("d", [1, 2, 3, 4, 5, 6])
X = memoryview(buf).cast("B").cast("d", shape=[2, 3])
print("X shape", X.shape, "strides(바이트)", X.strides, "전체", X.nbytes, "바이트")
print("X =", X.tolist())
def at(i, j, strides):
    return (i * strides[0] + j * strides[1]) // buf.itemsize
print("X[1][0]은", 1 * 24 + 0 * 8, "번 바이트 ->", buf[at(1, 0, (24, 8))])
T = (8, 24)
print("Xᵀ =", [[buf[at(i, j, T)] for j in range(2)] for i in range(3)])
print("Xᵀ[0][1]은", 0 * 8 + 1 * 24, "번 바이트 ->", buf[at(0, 1, T)], "(같은 칸, 복사 없음)")
PY
```

<!-- lab: expect -->
```text
X shape (2, 3) strides(바이트) (24, 8) 전체 48 바이트
X = [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]
X[1][0]은 24 번 바이트 -> 4.0
Xᵀ = [[1.0, 4.0], [2.0, 5.0], [3.0, 6.0]]
Xᵀ[0][1]은 24 번 바이트 -> 4.0 (같은 칸, 복사 없음)
```

### LAB 1-5. 실험 묶음 실행

`lab.py`는 이 강의와 다른 숫자로 내적·행렬 곱·투영·잘못된 입력 거부를 한 번에 확인하고 JSON 한 줄을 출력합니다.

```bash
python3 -B ai-models/math/labs/lab.py --lab vectors
```

예상 출력(판정 줄만 비교):

<!-- lab: expect match=regex -->
```text
"lab": "vectors".*"status": "PASS"
```

출력의 `expected`와 `observed`를 비교하고, `matmul` 결과 `[[2, 2, -1], [6, 4, -1]]`의 한 칸을 행 × 열로 직접 계산해 보세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 내적은 원소 개수가 같아야 함 | 짝이 없는 원소를 어떻게 할지 정의되지 않음 | Python `zip`은 조용히 자름 → `zip(..., strict=True)`(3.10+) 또는 길이 검사 |
| `AB`가 돼도 `BA`는 안 될 수 있고, 돼도 다름 | 곱하는 순서가 크기와 값을 정함 | 결과 크기를 먼저 적고 계산 |
| 전치로 크기를 억지로 맞추면 뜻이 바뀜 | 크기 일치 ≠ 의미 일치 | "행 = 표본, 열 = 특성" 약속을 먼저 확인 |
| 0벡터에는 투영할 수 없음 | 분모 `u·u = 0`, 방향이 없음 | `lab.py`는 `zero direction has no projection axis` 오류 |
| 1차원 배열은 행·열 벡터 구분이 없음 | NumPy `(3,) + (3,1)`은 브로드캐스팅으로 `(3,3)`이 됨 | `reshape(-1, 1)`로 열벡터를 명시하고 `.shape`를 출력 |
| float64 덧셈은 순서에 따라 끝자리가 다를 수 있음 | 상대 반올림 오차 약 `2.2e-16` | `math.isclose`로 비교, 긴 합은 `math.fsum` |
| 전치 보기는 메모리가 연속이 아님 | 보폭이 `(8, 24)`로 바뀜 | PyTorch `.view()`가 실패하면 `.contiguous()`(복사) 또는 `.reshape()` |
| 행렬 곱 계산량은 `m×n×k` | 칸 `m×k`개마다 곱셈 n번 | 큰 모델은 행렬 곱이 계산 시간의 대부분 |
| 내적이 크다고 의미가 가깝다고 단정할 수 없음 | 노름이 크면 내적도 커짐 | 코사인 유사도 `x·u / (‖x‖‖u‖)`로 길이를 지움 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 내적 값이 손계산보다 작거나 크고 오류는 없음 | `zip`이 긴 쪽 원소를 버림 | `python3 -c "print(list(zip([1,2,3],[4,5])))"` |
| `matrix dimension mismatch` | 가운데 크기 n이 다름 | `print(len(A[0]), len(B))` |
| 결과가 `(n, n)`처럼 예상보다 큼 | `(n,)`과 `(n,1)`의 브로드캐스팅 | 각 피연산자의 `.shape` 출력 |
| 투영이 기준 벡터 길이에 따라 바뀜 | 분모 `u·u` 누락 | LAB 1-3처럼 `u`와 `2u`로 두 번 계산해 비교 |
| 잔차·u가 `0`이 아니라 `1e-16` 수준 | 부동소수점 반올림 | `math.isclose(v, 0, abs_tol=1e-12)` |
| PyTorch `view size is not compatible` | 전치 뒤 메모리가 연속이 아님 | `t.is_contiguous()`, `t.stride()` |

## 8. 다음 과정과 자료

- ML: [지도학습](../../ml-paper-lab/lessons/02-supervised.md)의 `Xw`, [표현 학습](../../ml-paper-lab/lessons/04-representation.md)의 주성분 분석.
- DL: [역전파](../../dl-paper-lab/lessons/01-backprop-optimization.md)에서 층마다 입력·출력·기울기의 크기를 맞춥니다.
- LLM: [Transformer](../../llm-paper-lab/lessons/01-transformers-scaling.md)에서 토큰 수와 은닉 차원을 구분하고 `QKᵀ`의 크기를 계산합니다.
- 공식 자료: [Stanford CS229 선형대수 복습](https://cs229.stanford.edu/section/cs229-linalg.pdf) §2(행렬 곱), [MIT 18.06 강의 14~16](https://ocw.mit.edu/courses/18-06-linear-algebra-spring-2010/video_galleries/video-lectures/)(직교·투영), [NumPy 배열 메모리 배치](https://numpy.org/doc/stable/reference/arrays.ndarray.html#internal-memory-layout-of-an-ndarray)(보폭).

## 확인 문제

<a id="r01"></a>
### R01 — 내적

`[3,-2,1]·[1,4,-1]`을 구하세요. 첫 벡터와 `[1,4]`의 내적도 같은 규칙으로 계산할 수 있나요?

<details>
<summary>R01 해설</summary>

`3×1 + (-2)×4 + 1×(-1) = 3 - 8 - 1 = -6`입니다. 두 번째는 원소 개수가 달라 내적이 정의되지 않습니다. 남는 원소를 버리거나 0을 채우는 규칙은 없습니다(LAB 1-2).

</details>

<a id="r02"></a>
### R02 — 행렬 곱

`A=[[1,2],[0,-1]]`, `B=[[2,1,0],[3,-2,4]]`입니다. `AB`의 크기와 여섯 값을 계산하세요. 첫 번째 행, 두 번째 열의 중간 계산도 적으세요.

<details>
<summary>R02 해설</summary>

`(2×2)(2×3) → 2×3`. 결과는 `[[8,-3,8],[-3,2,-4]]`입니다. 첫 번째 행, 두 번째 열은 `1×1 + 2×(-2) = -3`입니다. 한 칸이라도 행 × 열로 직접 확인해야 크기만 맞는 오류를 찾을 수 있습니다.

</details>

<a id="r03"></a>
### R03 — 투영

`x=(4,2)`를 `u=(1,1)` 방향에 투영하세요. 잔차와 `u`의 내적을 검사한 뒤, 기준을 `2u=(2,2)`로 바꾸어 답이 같은지 확인하세요.

<details>
<summary>R03 해설</summary>

계수는 `(4+2)/(1+1) = 3`, 투영은 `(3,3)`, 잔차는 `(1,-1)`, 내적은 0입니다. 기준 `(2,2)`에서는 계수 `12/8 = 1.5`, 투영 `1.5×(2,2) = (3,3)`으로 같습니다.

</details>

### 문제 4 — 메모리 위치

float64 `3×4` 행렬을 행 우선으로 저장했습니다. 보폭(바이트)과 `X[2][1]`의 바이트 위치를 구하세요. 전치 `Xᵀ`의 보폭은 무엇인가요?

<details>
<summary>문제 4 해설</summary>

행 하나 = 4칸 × 8바이트 = 32바이트, 열 하나 = 8바이트이므로 보폭은 `(32, 8)`입니다. `X[2][1]`은 `2×32 + 1×8 = 72`번 바이트입니다. `Xᵀ`는 같은 버퍼에 보폭 `(8, 32)`인 보기입니다.

</details>

---

[학습 순서](../learning-path.md) · [다음: 02 미분·연쇄법칙 →](02-derivatives-chain-rule.md)
