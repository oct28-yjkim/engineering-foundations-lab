# 01. 역전파와 최적화 딥다이브 — 기울기는 어떻게 계산되고 어디에 쌓이나

[학습 순서](../learning-path.md) · [다음: 02 합성곱과 일반화 →](02-convolution-regularization.md)

[용어 사전](../glossary.md#01-역전파와-최적화) · 원전: [DL01 역전파(Rumelhart 등, 1986)](https://www.cs.toronto.edu/~hinton/absps/naturebp.pdf) · [DL07 Adam(Kingma·Ba, 2014)](https://arxiv.org/abs/1412.6980) · [논문 지도](../papers.md)

같은 계산을 똑같은 입력으로 두 번 시켰는데, 처음엔 4였던 기울기가 두 번째에는 8이 됩니다. 입력도 안 바뀌었고 모델을 학습시키지도 않았는데 어디서 4가 더 생겼을까요?

먼저 `x = 2`를 제곱해 봅시다. 결과는 4이고, 이 지점에서 기울기 `2x`도 우연히 4입니다. 실습 코드에서 `backward()`를 부르면 계산을 거꾸로 따라가며 기울기를 구합니다. 이때 구한 값을 기존에 저장해 둔 기울기에 **더합니다**. 한 번 더 부르면 미분한 값 4가 한 번 더 쌓이죠.

그렇다면 매번 비우면 될까요? 하나의 입력이 계산 도중 여러 갈래로 쓰일 때는 각 갈래에서 온 기울기를 모두 더해야 합니다. 첫 실습에서 이 경우를 손으로 풀어 보고, 다음 실습에서 이전 계산의 기울기가 남았을 때를 비교합니다.

이 강의를 마치면:

- 작은 식 `L = (w·x)² + w·x`의 기울기를 손으로 구하고 자동미분·중앙차분 값과 맞춰 봅니다.
- 같은 노드가 두 번 쓰이면 기울기가 더해지는 이유를 경로 수로 설명합니다.
- `zero_grad`를 빼먹었을 때 학습이 어떻게 망가지는지 직접 재현합니다.
- SGD 모멘텀과 Adam이 같은 목적함수에서 서로 다른 길로 최솟점에 가는 것을 표로 비교합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 파라미터(parameter) θ | 조절 손잡이 | 학습으로 바뀌는 숫자. 이 LAB의 XOR 모델은 33개 |
| 손실(loss) L | 채점 점수(낮을수록 좋음) | 모델의 예측이 정답과 얼마나 다른지 나타내는 값. 이 실습에서는 오차를 제곱한 뒤 평균을 냅니다(MSE). |
| 순전파(forward) | 계산서를 위에서 아래로 쓰기 | 입력에서 손실까지 값을 계산하고 중간값을 계산 그래프에 남김 |
| 계산 그래프 | 계산서의 줄 사이 화살표 | 어떤 값이 어떤 값으로 만들어졌는지 기록한 방향 그래프 |
| 역전파(backpropagation) | 결과에서 원인 쪽으로 책임 나누기 | 연쇄법칙으로 `∂L/∂노드`를 출력에서 입력 순서로 계산 |
| 기울기(gradient) | 손잡이를 조금 돌렸을 때 점수가 변하는 정도 | `∂L/∂θ`. 파라미터마다 하나 |
| 누적(accumulation) | 영수증을 같은 봉투에 계속 넣기 | `backward()`가 기울기를 `+=`로 더함. 비우지 않으면 지난 step 값이 남음 |
| 중앙차분 | 손잡이를 양쪽으로 살짝 돌려 재기 | `(L(θ+ε) − L(θ−ε)) / 2ε`. 자동미분 검산용 |
| 옵티마이저(optimizer) | 손잡이를 돌리는 사람 | 기울기로 파라미터를 갱신하는 규칙(SGD, 모멘텀, Adam) |
| 옵티마이저 상태 | 그 사람의 메모 | 모멘텀 속도 v, Adam의 1차·2차 모멘트 m·v, step 수 |
| 학습률(learning rate) η | 한 번에 돌리는 폭 | 갱신 크기를 정하는 배율 |

## 2. 구조

### 2-1. 물리 구조: 학습 한 step이 쓰는 메모리

이 LAB은 python3 프로세스 하나가 CPU와 메모리만 씁니다. 파일·네트워크·GPU는 쓰지 않습니다. 그래도 메모리 안에는 실제 프레임워크와 같은 네 구역이 있습니다.

**그림 1-1. 물리 구조: python3 프로세스 안의 학습 메모리**

```mermaid
flowchart TB
    USER["학습자 셸<br/>python3 -B lab.py --lab backprop"]
    subgraph HOST["호스트 (Ubuntu 24.04 · Amazon Linux 2023, CPU)"]
        subgraph PROC["python3 프로세스 (표준 라이브러리만)"]
            LOOP["학습 루프<br/>train()"]
            P[("파라미터 θ<br/>Value.data × 33")]
            G[("기울기<br/>Value.grad × 33")]
            S[("옵티마이저 상태<br/>SGDM 속도 v × 33")]
            GRAPH[("계산 그래프<br/>순전파마다 새로 생성")]
        end
        OUT["표준 출력<br/>JSON 한 줄"]
    end
    USER -->|"실행"| LOOP
    LOOP -->|"순전파: 노드 생성"| GRAPH
    GRAPH -->|"backward: += 누적"| G
    G -->|"step: 읽기"| S
    S -->|"갱신"| P
    LOOP -->|"print"| OUT
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class LOOP proc
    class P,G,S,GRAPH store
    class USER,OUT ext
```

| 구역 | 크기(파라미터 N개) | 언제 생기고 없어지나 |
| --- | --- | --- |
| 파라미터 θ | N | 모델을 만들 때. 학습 내내 유지 |
| 기울기 | N | `backward()`가 채움. `zero_grad`로 비움 |
| 옵티마이저 상태 | SGD 0, 모멘텀 N, Adam 2N | 옵티마이저를 만들 때. 체크포인트에 같이 저장해야 학습을 그대로 이어감 |
| 계산 그래프(활성값) | 모델·배치·시퀀스 길이에 비례 | 순전파마다 생기고 역전파 뒤 버림 |

GPU 학습에서도 같은 네 구역이 GPU 메모리에 올라갑니다. Adam이면 활성값을 빼고도 파라미터 크기의 약 4배(θ, 기울기, m, v)가 필요합니다.

### 2-2. 논리 구조: 계산 그래프

**그림 1-2. 논리 구조: `u = w·x`, `L = u·u + u`의 계산 그래프**

```mermaid
flowchart LR
    W["w = 3<br/>(파라미터)"] -->|"곱"| MUL["u = w·x<br/>= 6"]
    X["x = 2<br/>(입력)"] -->|"곱"| MUL
    MUL -->|"u 첫 사용"| SQ["u·u = 36"]
    MUL -->|"u 두 번째 사용"| SQ
    MUL -->|"u 세 번째 사용"| ADD["L = u·u + u<br/>= 42"]
    SQ -->|"더하기"| ADD
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class MUL,SQ,ADD proc
    class W,X ext
```

| 구성 요소 | 하는 일 | lab.py에서 |
| --- | --- | --- |
| 노드(`Value`) | 값 하나, 부모 목록, 기울기 하나를 들고 있음 | `Value.data`, `Value.parents`, `Value.grad` |
| 국소 미분 | 연산마다 "입력이 출력에 주는 영향" 한 줄 | `__mul__` 안의 `self.grad += right * out.grad` |
| 위상 정렬 | 출력 → 입력 순서로 노드를 한 번씩 방문 | `backward()`의 후위 순회 |
| 누적 | 한 노드로 들어오는 여러 경로의 기여를 더함 | `+=` |

`u`는 세 군데에서 쓰입니다. 그래서 `dL/du`는 세 경로의 합 `u + u + 1 = 13`이고, `dL/dw = 13 × x = 26`입니다. 경로 하나라도 덮어쓰면(`=`) 값이 틀립니다.

## 3. 동작 흐름

### 3-1. 학습 한 step

**그림 1-3. 동작 흐름: 학습 루프 한 step**

```mermaid
sequenceDiagram
    autonumber
    participant T as 학습 루프 (train)
    participant M as 모델 (MLP)
    participant G as 계산 그래프
    participant O as 옵티마이저 (SGDM)
    T->>O: zero_grad: 기울기 33개를 0으로
    T->>M: 순전파: XOR 네 점 입력
    M->>G: 노드 생성, 중간값 저장
    G-->>T: 손실 L (MSE)
    T->>G: L.backward()
    G->>G: 출력→입력 순서로 국소 미분 곱하고 += 누적
    T->>O: step()
    O->>O: v = μ·v + g, θ = θ − η·v
    Note over T,O: 300번 반복. 그래프는 매 step 새로 만들어짐
```

1. **기울기 비우기**: 지난 step의 기울기를 지웁니다. 빼먹으면 지난 기울기가 계속 더해집니다(LAB 1-3).
2. **순전파**: 값을 계산하면서 그래프를 만듭니다. 역전파에 필요한 중간값(`tanh` 출력 등)이 여기 저장됩니다.
3. **역전파**: 손실의 기울기를 1로 두고 출력에서 입력으로 내려가며 `국소 미분 × 들어온 기울기`를 부모에게 더합니다.
4. **갱신**: 옵티마이저가 기울기와 자기 상태로 파라미터를 옮깁니다. 그래프는 이 step에서만 쓰고 버립니다.

### 3-2. 옵티마이저 세 가지의 갱신식

| 옵티마이저 | 갱신식 | 상태 | lab.py |
| --- | --- | --- | --- |
| SGD | `θ ← θ − η·g` | 없음 | `SGDM(momentum=0)` |
| SGD 모멘텀 | `v ← μ·v + g`, `θ ← θ − η·v` | 속도 v | `SGDM(lr, momentum)` |
| Adam | `m ← β₁m + (1−β₁)g`, `v ← β₂v + (1−β₂)g²`, `m̂ = m/(1−β₁ᵗ)`, `v̂ = v/(1−β₂ᵗ)`, `θ ← θ − η·m̂/(√v̂ + ε)` | m, v, t | `Adam(lr)` |

Adam의 `1−β₁ᵗ`로 나누는 **편향 보정** 덕분에 첫 step의 크기는 기울기 크기와 상관없이 거의 η입니다(`m̂/√v̂ = g/|g|`). 식은 [Adam 원문 Algorithm 1](https://arxiv.org/abs/1412.6980)과 같습니다.

## 4. 기능 한눈에

| 기능 | 이 LAB(lab.py) | PyTorch 대응 |
| --- | --- | --- |
| 미분 가능한 연산 | `Value`의 `+ * - tanh exp log` | `torch.Tensor` 연산(`requires_grad=True`) |
| 역전파 | `loss.backward()` | `loss.backward()` |
| 기울기 비우기 | `zero_grad(params)` | `optimizer.zero_grad()` (기본 `set_to_none=True`) |
| 기울기 검산 | `gradient_check(f, params)` 중앙차분 | `torch.autograd.gradcheck` |
| SGD 모멘텀 | `SGDM(params, 0.05, 0.8)` | `torch.optim.SGD(params, lr, momentum)` |
| Adam | `Adam(params, 0.15)` | `torch.optim.Adam(params, lr)` |
| 학습 루프 | `train(objective, optimizer, steps)` | 직접 작성하는 `for` 루프 |
| 단계별 보기 | `lab.py --show chain·zero-grad·xor·no-zero-grad·optim` | — |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　역전파 순서와 갱신 폭 → 각 층의 기울기와 손실 변화

1. **Skydive에 요청** “이 실습에서 ‘역전파 순서와 갱신 폭’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 1-1. 손미분, 자동미분, 중앙차분 맞춰 보기’입니다.
3. **결과 확인** **각 층의 기울기와 손실 변화**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** x=3, loss = x·x + x·x + x이면 d loss/dx는 몇이고, 경로는 몇 개입니까?

실행기 계획 · 출력 대조 7 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

모든 명령은 저장소 루트에서 실행합니다. 준비물은 python3 3.10 이상뿐입니다(설치·다운로드 없음, 비용 0원).

```bash
source ai-models/dl-paper-lab/labs/env.sh
lab_up
```

<!-- lab: expect -->
```text
준비 완료: Python 3.
```

### LAB 1-1. 손미분, 자동미분, 중앙차분 맞춰 보기

그림 1-2의 식을 세 방법으로 미분합니다.

```bash
python3 -B ai-models/dl-paper-lab/labs/lab.py --show chain
```

<!-- lab: expect -->
```text
[순전파] w=3, x=2
  u = w*x       = 6.0
  L = u*u + u   = 42.0
[역전파] 출력에서 입력 쪽으로
  dL/du = 2u+1  = 13.0
  dL/dw = dL/du * x = 26.0
  dL/dx = dL/du * w = 39.0
[검산] 손미분 (2u+1)*x = 26.0, 중앙차분 = 26.000000
[공유 노드] x=3, u=x*x, loss=u+u+x
  u를 거치는 두 경로: 2 * (du/dx=6) = 12.0
  직접 경로: 1.0
  자동미분 x.grad = 13.0  (경로 기여를 더해야 13)
```

- `dL/du = 13`은 `u`가 세 번 쓰여 세 경로(`u`, `u`, `1`)를 더한 값입니다.
- 자동미분 `26.0`과 중앙차분 `26.000000`이 같으면 역전파 구현이 맞습니다.
- 공유 노드 예에서 경로 기여 12와 1을 더해야 13이 나옵니다. 하나를 덮어쓰면 1이나 12가 나옵니다.

### LAB 1-2. 기울기는 쌓인다

같은 그래프에 `backward()`를 두 번 부르면 기울기가 두 배가 됩니다.

```bash
python3 -B ai-models/dl-paper-lab/labs/lab.py --show zero-grad
```

<!-- lab: expect -->
```text
x=2, f=x*x, df/dx=4
  backward 1번          x.grad = 4.0
  backward 2번(초기화 X) x.grad = 8.0  <- 누적됨
  zero_grad 후 backward x.grad = 4.0
```

여러 미니배치의 기울기를 일부러 더하는 **기울기 누적**은 이 성질을 이용합니다. 일반 학습 루프에서는 매 step 비워야 합니다.

처음의 4와 8이 여기서 나옵니다. 기울기를 지운 뒤 다시 4가 나온다는 사실까지 확인해야 이전 계산의 값이 남아 있었다는 설명이 맞는지 판단할 수 있습니다.

### LAB 1-3. XOR을 실제로 학습하고, zero_grad를 빼서 망가뜨리기

직선 하나로 나눌 수 없는 XOR 네 점을 2-8-1 신경망으로 학습합니다.

```bash
python3 -B ai-models/dl-paper-lab/labs/lab.py --show xor
```

<!-- lab: expect -->
```text
2-8-1 tanh MLP, 파라미터 33개, SGDM(lr=0.05, momentum=0.8)
step  MSE
   0  1.1192
  50  0.0150
 100  0.0054
 150  0.0032
 200  0.0023
 250  0.0017
 300  0.0014
입력       정답  예측
(-1,-1)  -1   -0.962
(-1,+1)  +1   0.960
(+1,-1)  +1   0.967
(+1,+1)  -1   -0.961
```

손실이 1.12에서 0.0014로 줄고 네 점의 부호를 모두 맞힙니다. 이제 같은 시드에서 `zero_grad`만 빼고 학습합니다.

```bash
python3 -B ai-models/dl-paper-lab/labs/lab.py --show no-zero-grad
```

<!-- lab: expect -->
```text
XOR MLP를 같은 시드로 두 번 학습: zero_grad 있음 / 없음
step  있음     없음
   0  1.1192   1.1192
  10  0.8450   0.3018
  20  0.3710   0.1766
  50  0.0150   0.0000
 100  0.0054   1.0000
 300  0.0014   1.0000
최대 |파라미터|  있음 1.79 / 없음 511.00
```

- 처음 20 step은 `zero_grad`가 없는 쪽이 **더 빨리** 줄어 보입니다. 쌓인 기울기만큼 보폭이 커졌기 때문입니다.
- 곧 파라미터가 수백까지 커지고 `tanh`가 ±1에 붙어(포화) 손실이 1.0에서 움직이지 않습니다.
- 초반 곡선만 보고 "학습이 잘 된다"고 판단하면 이 버그를 놓칩니다.

### LAB 1-4. SGD 모멘텀과 Adam의 경로 비교

`(x−1)² + 4(y+2)²`는 y 방향이 4배 가파른 골짜기입니다. 두 옵티마이저를 (4, −3)에서 출발시킵니다.

```bash
python3 -B ai-models/dl-paper-lab/labs/lab.py --show optim
```

<!-- lab: expect -->
```text
목적함수 (x-1)^2 + 4(y+2)^2, 시작점 (4,-3), 최솟점 (1,-2)
[SGDM lr=0.05 momentum=0.8] 파라미터마다 상태 속도 v 1개
step       x        y     loss
   0   4.0000  -3.0000  13.000000
   1   3.7000  -2.6000  8.730000
   2   3.1900  -2.0400  4.802500
   5   1.2883  -1.4634  1.235030
  10   0.0131  -2.2722  1.270267
  20   1.3245  -2.0543  0.117079
  50   0.9885  -1.9973  0.000162
 100   1.0000  -2.0000  0.000000
[Adam lr=0.15] 파라미터마다 상태 m, v 2개
step       x        y     loss
   0   4.0000  -3.0000  13.000000
   1   3.8500  -2.8500  11.012500
   2   3.7002  -2.7011  9.257641
   5   3.2544  -2.2739  5.382461
  10   2.5369  -1.7541  2.603914
  20   1.3337  -1.8606  0.189108
  50   0.8864  -1.9807  0.014404
 100   0.9874  -2.0003  0.000160
```

- SGD 모멘텀은 10 step 근처에서 x가 0.01까지 **지나쳤다가** 돌아옵니다. 속도 v가 관성처럼 남기 때문입니다.
- Adam의 첫 step은 x, y 모두 정확히 0.15(=η)만 움직입니다. 편향 보정으로 기울기 크기가 지워졌기 때문입니다.
- 이 목적함수·학습률에서는 SGD 모멘텀이 더 작은 손실에 도착합니다. 학습률을 각자 다르게 고른 결과라 옵티마이저 순위로 읽지 않습니다.

### LAB 1-5. 판정 실행

강의 내용을 한 번에 검산합니다. 33개 파라미터 전부를 중앙차분과 비교하고(오차 < 1e-6), 학습에 쓰지 않은 근처 점 8개도 맞히는지 봅니다.

```bash
python3 -B ai-models/dl-paper-lab/labs/lab.py --lab backprop
python3 -B ai-models/dl-paper-lab/labs/lab.py --lab optimization
```

<!-- lab: expect match=regex -->
```text
"lab": "backprop".*"status": "PASS"
"lab": "optimization".*"status": "PASS"
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| `backward()`는 기울기를 더하기만 함 | 공유 노드·기울기 누적을 지원하려고 `+=`로 설계 | 매 step `zero_grad`. PyTorch `optimizer.zero_grad()` 기본값은 `set_to_none=True`라 0 대신 `None`이 됨 |
| 순전파와 역전파 사이에 파라미터를 바꾸면 안 됨 | 국소 미분이 순전파 때 값으로 계산됨 | 갱신은 `backward()` 뒤에만 |
| 중앙차분 허용 오차 1e-6은 이 LAB 전용 | 매끄러운 함수·float64·작은 값이라 가능 | ReLU 꺾이는 점, float16·bfloat16에서는 상대 오차와 더 큰 ε로 판단 |
| 기울기 검산은 느림 | 파라미터마다 순전파 2번(33개면 66번) | 작은 모델·일부 좌표로만. 큰 모델은 무작위 좌표 몇 개 |
| 옵티마이저 상태도 체크포인트에 넣어야 함 | Adam의 m·v·t가 없으면 재시작 직후 갱신 크기가 달라짐 | 파라미터와 옵티마이저 상태를 함께 저장·복원 |
| Adam의 `weight_decay`와 AdamW는 다름 | Adam은 L2 항을 기울기에 더해 m·v를 거침, AdamW는 따로 감쇠 | 감쇠가 목적이면 AdamW([PyTorch Adam 문서](https://docs.pytorch.org/docs/stable/generated/torch.optim.Adam.html)의 `decoupled_weight_decay`) |
| 스칼라 자동미분이라 텐서·GPU·혼합 정밀도 없음 | 원리 확인용 최소 구현 | 같은 초기값으로 PyTorch에 옮겨 "출력 → 기울기 → 한 step → 짧은 학습" 순서로 대조 |
| XOR 근처 점 8개는 일반화 지표가 아님 | 학습한 네 모서리 바로 옆의 고정 점 | 일반화는 [ML 일반화](../../ml-paper-lab/lessons/01-generalization.md)처럼 분리한 평가 데이터로 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령·방법 |
| --- | --- | --- |
| 손실이 전혀 안 변함 | 기울기가 0이거나 `step()`을 안 부름, 파라미터가 옵티마이저에 등록 안 됨 | 갱신 전후 파라미터 비교, `--show zero-grad`처럼 기울기 값 출력 |
| 초반엔 빠르다가 갑자기 발산·정체 | `zero_grad` 누락, 학습률 과대 | `--show no-zero-grad`와 곡선 비교. 학습률을 1/10로 |
| 손실이 `nan`·`inf` | `exp` 넘침, `log(0)` | 소프트맥스는 최댓값을 빼고 계산(`cross_entropy` 구현 참고) |
| 자동미분과 중앙차분이 다름 | 공유 노드 기울기를 덮어씀, 국소 미분 식 오류 | 파라미터 하나만 `gradient_check`, 연산 하나씩 단위 테스트 |
| 층이 깊어지면 처음부터 출력이 ±1에 붙음 | 초기값이 커서 `tanh` 포화 | 층별 활성값 분포 출력. 초기화 스케일은 [Glorot·Bengio 2010](https://proceedings.mlr.press/v9/glorot10a.html) |

## 확인 문제

1. `L = u·u + u`, `u = w·x`에서 w=3, x=2일 때 `dL/dw`를 손으로 구하세요.
2. `x=3`, `loss = x·x + x·x + x`이면 `d loss/dx`는 몇이고, 경로는 몇 개입니까?
3. `zero_grad`를 빼먹으면 왜 처음 몇 step은 오히려 손실이 빨리 줄어듭니까?
4. Adam의 첫 step이 기울기 크기와 상관없이 약 η만큼 움직이는 이유는 무엇입니까?
5. Adam으로 학습하던 모델을 파라미터만 저장했다가 다시 시작하면 무엇이 달라집니까?

<details>
<summary>답</summary>

1. `dL/du = 2u + 1 = 13`, `dL/dw = 13 × x = 26`.
2. `4x + 1 = 13`. `x·x` 두 개에 각각 x가 두 번씩 들어가 네 경로(각 3), 직접 경로 1. 합 13.
3. 지난 step 기울기가 더해져 실제 보폭이 학습률보다 커지기 때문입니다. 곧 지나쳐서 발산하거나 포화합니다.
4. 편향 보정 후 `m̂ = g`, `v̂ = g²`라 `m̂/√v̂ = g/|g| = ±1`이 되어 갱신 크기가 η가 됩니다.
5. m·v·t가 0부터 다시 시작하므로 편향 보정이 처음부터 다시 걸리고 갱신 크기·방향이 끊기기 전과 달라집니다. 옵티마이저 상태도 함께 저장해야 합니다.

</details>

---

[학습 순서](../learning-path.md) · [다음: 02 합성곱과 일반화 →](02-convolution-regularization.md)
