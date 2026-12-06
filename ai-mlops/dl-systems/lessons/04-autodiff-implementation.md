# 04. 자동미분 구현: Tensor·Op·그래프 누수

[← 03 자동미분](03-automatic-differentiation.md) · [학습 순서](../learning-path.md) · [다음: 05 MLP·최적화·초기화 →](05-mlp-optimization-init.md)

[용어 사전](../glossary.md#04-자동미분-구현) · 원 강의 [Lecture 5 - Automatic Differentiation Implementation](https://www.youtube.com/watch?v=cNADlHfHQHg) (66분, Tianqi Chen)

**한 줄 요약:** needle의 자동미분은 **Tensor(값 + 만든 연산 + 입력)** 와 **Op(compute + gradient)** 두 클래스가 전부입니다. gradient가 Tensor를 받아 Tensor를 돌려주기 때문에 기울기도 그래프가 되고, 바로 그 성질 때문에 "손실을 그냥 누적하면 메모리가 샌다"는 함정이 생깁니다.

이 강의를 마치면:

- `x1 + x2` 한 줄이 Tensor 노드가 되기까지의 호출 경로를 설명합니다.
- eager 모드와 lazy 모드의 차이와 각각의 이점을 말합니다.
- 2차 미분을 직접 계산하고, 그래프 누수를 재현한 뒤 `.data`·`detach`·`no_grad`로 고칩니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Tensor(Value) | 영수증이 붙은 값 | `cached_data`(numpy 배열) + `op`(만든 연산) + `inputs`(재료) + `requires_grad` + `grad` |
| Op | 조리법 카드 | `compute`(numpy로 실제 계산), `gradient`(출력 adjoint → 입력별 partial adjoint) |
| 잎 노드 | 원재료 | `op=None`, `inputs=[]`. 파라미터·입력 데이터 |
| eager 모드 | 주문 즉시 조리 | 노드를 만들 때 바로 계산(needle·PyTorch 기본) |
| lazy 모드 | 주문을 모았다가 한 번에 | 값이 필요할 때(`.numpy()` 등) 계산 → 큰 그래프를 보고 최적화(PyTorch XLA) |
| detach | 영수증 떼기 | 같은 값, 그래프와 연결 끊은 새 텐서 |

## 2. 구조: needle-mini의 두 클래스

**그림 4-1. 논리 구조: needle-mini의 두 클래스**

```mermaid
classDiagram
    class Tensor {
        cached_data: numpy.ndarray
        op: Op 또는 None
        inputs: list~Tensor~
        requires_grad: bool
        grad: Tensor
        make_from_op(op, inputs)
        backward()
        detach()
        data
    }
    class Op {
        compute(*arrays) ndarray
        gradient(out_grad, node) Tensor 또는 tuple
        gradient_as_tuple()
    }
    class EWiseMul {
        compute(a, b) = a*b
        gradient = (out_grad*rhs, out_grad*lhs)
    }
    class AddScalar {
        scalar
        compute(a) = a+scalar
        gradient = out_grad
    }
    Op <|-- EWiseMul
    Op <|-- AddScalar
    Tensor --> Op : op
    Tensor --> Tensor : inputs
```

**그림 4-2. 물리 구조: 순방향 뒤 메모리에 남는 그래프와 배열**

```mermaid
flowchart TB
    subgraph MEM["프로세스 메모리"]
        X1["Tensor x1 (잎)"] --> D1[("cached_data 배열")]
        X2["Tensor x2 (잎)"] --> D2[("cached_data 배열")]
        Z["Tensor z = x1 + x2<br/>op=EWiseAdd, inputs=[x1, x2]"] --> DZ[("cached_data 배열")]
        L["Tensor loss"] --> DL[("cached_data 배열")]
    end
    Z -- "inputs 참조" --> X1
    Z -- "inputs 참조" --> X2
    L -- "inputs 참조" --> Z
    L -. "loss가 살아 있으면 그래프 전체가 해제되지 않음 → detach·no_grad" .-> Z
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class X1,X2,Z,L proc
    class D1,D2,DZ,DL store
```

원 needle은 Value(기반) → Tensor(하위)로 나뉘고 autograd.py 약 400줄, ops.py 약 300줄입니다. needle-mini는 `labs/needle/autograd.py`(196줄)와 `ops.py`(348줄)로 같은 구조를 줄였습니다.

## 3. 동작 흐름: `z = x1 + x2`

**그림 4-3. 동작 흐름: `z = x1 + x2`**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant T as Tensor
    participant O as EWiseAdd
    U->>T: x1 + x2
    T->>O: Tensor.__add__ → EWiseAdd()(x1, x2)
    O->>T: Op.__call__ → Tensor.make_from_op(op, [x1, x2])
    T->>T: op·inputs 저장, requires_grad = 입력 중 하나라도 True
    T->>O: (eager) op.compute(x1.cached_data, x2.cached_data)
    O-->>T: numpy 결과를 cached_data에
    Note over T: requires_grad가 False면 op·inputs를 비워 그래프를 끊음(needle-mini)
```

원 needle에는 `LAZY_MODE` 플래그가 있어 켜면 compute를 미뤘다가 `realize_cached_data()`에서 계산합니다. Tianqi: 그래프 생성 비용은 큰 모델의 계산량에 비하면 무시할 수준이고, eager 모드는 그래프 생성과 계산을 섞어 그 비용을 숨깁니다.

## 4. 기능 한눈에

| 기능 | needle-mini에서 | 강의 포인트 |
| --- | --- | --- |
| 연산자 오버로딩 | `x + 1` → `AddScalar(1)(x)` | 속성(scalar)을 가진 Op |
| 역방향 | `y.backward()` → `compute_gradient_of_variables` | 03강 node_to_grad 알고리즘 그대로 |
| 그래프 확장 | `gradient`가 Tensor 연산으로 계산 | 기울기의 기울기 가능 |
| 그래프 끊기 | `detach()`, `.data`, `no_grad()` | 누수 방지, 평가·옵티마이저 갱신 |
| 기울기 검사 | `labs/gradcheck.py` | 출력에 무작위 가중치 w를 곱해 스칼라 L = Σw·f(x)로 만든 뒤 입력 좌표별 중앙 차분과 비교(float64) |

**그래프 누수(Tianqi가 짚은 흔한 버그):** `sum_loss += loss`를 100번 하면 `sum_loss`가 매 반복의 손실 그래프를 사슬처럼 붙잡아 아무것도 해제되지 않습니다. "PyTorch로 몇 epoch 돌리면 메모리가 터진다"는 질문의 단골 원인입니다. 가중치 갱신 `w = w − lr·g`도 마찬가지로 w가 이전 그래프를 계속 참조합니다(06강의 옵티마이저가 `w.data = …`를 쓰는 이유).

## 5. LAB (복사해 실행)

```bash
source ai-mlops/dl-systems/labs/env.sh
```

### LAB 4-1. 노드 들여다보기

강의 노트북의 예제 v2 = exp(v1), v3 = v2 + 1, v4 = v2·v3를 그대로 만듭니다.

```bash
python3 - <<'EOF'
import sys; sys.path.insert(0, "ai-mlops/dl-systems/labs")
import needle as ndl
from needle import ops
v1 = ndl.Tensor([0.0]); v2 = ops.exp(v1); v3 = v2 + 1; v4 = v2 * v3
for name, v in [("v1", v1), ("v2", v2), ("v3", v3), ("v4", v4)]:
    op = type(v.op).__name__ if v.op else None
    print(f"{name}: 값 {float(v.numpy()[0]):.1f}, op {op}, 입력 노드 {len(v.inputs)}개")
g = v4.op.gradient_as_tuple(ndl.Tensor([1.0]), v4)
print("v4.op.gradient(1) =", [float(x.numpy()[0]) for x in g], "→ (v3, v2)")
EOF
```

예상 출력:

<!-- lab: expect -->
```text
v1: 값 0.0, op None, 입력 노드 0개
v2: 값 1.0, op Exp, 입력 노드 1개
v3: 값 2.0, op AddScalar, 입력 노드 1개
v4: 값 2.0, op EWiseMul, 입력 노드 2개
v4.op.gradient(1) = [2.0, 1.0] → (v3, v2)
```

곱셈의 gradient는 "상대편 입력 × 출력 adjoint"이므로 v2 쪽 몫은 v3=2, v3 쪽 몫은 v2=1입니다.

### LAB 4-2. 기울기의 기울기

```bash
dls autodiff --x 1
```

예상 출력:

<!-- lab: expect -->
```text
y = x³ + eˣ, x = 1.0
  dy/dx  = 5.7183  (식: 3x² + eˣ = 5.7183)
  grad 노드의 op = EWiseAdd, 입력 2개 → 기울기 자체가 그래프
  d²y/dx² = 8.7183  (식: 6x + eˣ = 8.7183)
```

x.grad가 op를 가진 Tensor(그래프 노드)이므로 그 grad에 다시 backward를 부르면 2차 미분이 나옵니다. 03강에서 말한 "그래프 확장"의 실물입니다.

### LAB 4-3. 그래프 누수 재현

```bash
dls leak
```

예상 출력:

<!-- lab: expect -->
```text
  total = total + loss          1번째  total이 붙잡은 노드     6개
  total = total + loss         10번째  total이 붙잡은 노드    42개
  total = total + loss        100번째  total이 붙잡은 노드   402개
  total = total + loss.data     1번째  total이 붙잡은 노드     1개
  total = total + loss.data    10번째  total이 붙잡은 노드     1개
  total = total + loss.data   100번째  total이 붙잡은 노드     1개
→ 첫 방식은 반복마다 노드가 4개(w, 곱, 합, 덧셈)씩 늘어 이전 반복의 텐서가 해제되지 않습니다(PyTorch '몇 epoch 뒤 OOM'의 흔한 원인).
  w = w - lr*g 5번 → w의 그래프 노드 11개
  w.data = w.data - lr*g 5번 → 노드 1개 (옵티마이저가 쓰는 방식)
```

`--steps 1000`으로 늘리면 노드가 4,002개가 됩니다. PyTorch에서 같은 실수를 고치는 법은 `total += loss.item()`(파이썬 숫자로) 또는 `loss.detach()`입니다.

## 6. 제약사항

| 대상 | 제약 | 결과·대응 |
| --- | --- | --- |
| eager 모드 | 연산마다 즉시 실행 → 전체 그래프 최적화(융합) 어려움 | lazy 모드·JIT(13강 ML 컴파일) |
| 그래프 확장 | 노드가 계속 생김 | 미분이 필요 없는 곳은 `no_grad()`, 값만 필요하면 `.data` |
| `.data`·`detach` | 메모리를 공유(복사 아님, 원 needle 기준) | 제자리로 바꾸면 원본도 바뀜 |
| needle-mini 2차 미분 | Conv의 역방향은 numpy로 계산해 상수 Tensor 반환 | Conv는 2차 미분 불가(다른 연산은 가능) |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| 반복할수록 메모리 증가 | 손실·지표를 그래프째 누적 | `loss.data`(needle), `loss.item()`(PyTorch) |
| x.grad가 None | x를 `requires_grad=False`로 만들었거나 손실과 연결이 끊김 | 그래프 경로 확인, detach 위치 확인 |
| 수치 검사가 미묘하게 틀림 | float32 반올림 | 검사할 때만 float64(gradcheck.py가 이렇게 함) |

## 8. 확인 문제

1. Op의 `gradient`가 numpy 배열이 아니라 Tensor를 돌려주는 이유는?
2. eager와 lazy 중 디버깅이 쉬운 쪽과 최적화가 쉬운 쪽은?
3. `dls leak`에서 첫 반복 노드가 6개인 이유를 노드 이름으로 세어 보세요.

<details><summary>정답 보기</summary>

1. 기울기 계산도 그래프로 기록해 기울기의 기울기를 구하고, 기울기 그래프도 최적화할 수 있게 하려고.
2. 디버깅은 eager(값이 바로 있음), 최적화는 lazy(전체 그래프를 미리 봄).
3. total(초기 0), x, w, x·w, sum, total+loss. 다음 반복부터는 x를 공유하므로 4개씩 늘어남.

</details>
