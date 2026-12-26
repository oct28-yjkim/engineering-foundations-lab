# 02. 합성곱과 일반화 딥다이브 — 필터 하나를 모든 위치에 나눠 쓰기

[← 01 역전파와 최적화](01-backprop-optimization.md) · [학습 순서](../learning-path.md) · [다음: 03 시퀀스와 어텐션 →](03-sequence-attention.md)

[용어 사전](../glossary.md#02-합성곱과-일반화) · 원전: [DL02 LeNet(LeCun 등, 1998)](https://bottou.org/papers/lecun-98h) · [DL08 Dropout(2014)](https://jmlr.org/papers/volume15/srivastava14a/srivastava14a.pdf) · [DL09 BatchNorm(2015)](https://proceedings.mlr.press/v37/ioffe15.pdf) · [DL10 ResNet(2015)](https://arxiv.org/abs/1512.03385) · [논문 지도](../papers.md)

입력의 여러 위치에서 같은 무늬를 찾을 때 합성곱 층은 필터 하나를 옮겨 가며 씁니다. 그렇다면 이 필터를 고칠 때는 어느 위치의 계산을 기준으로 삼아야 할까요? 각 위치에서 온 기울기를 더해 하나의 필터를 갱신하는 과정을 확인합니다.

이 강의를 마치면:

- `x=[1,2,3,4]`, `k=[1,−1]`의 출력과 필터 기울기 `[6, 9]`를 손으로 구합니다.
- 공유 필터와 완전 연결 층의 파라미터 수를 계산하고, 필터가 정답 값으로 학습되는 과정을 봅니다.
- 입력을 한 칸 밀었을 때 출력도 밀리는지(등변성) 확인하고 경계에서 깨지는 위치를 찾습니다.
- Dropout과 BatchNorm이 학습·평가 모드에서 다른 값을 내는 것, 잔차 연결이 깊은 층의 기울기를 지키는 것을 숫자로 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 합성곱 층 | 돋보기 하나로 신문 전체를 훑기 | 필터를 위치마다 대고 내적. 딥러닝 라이브러리는 필터를 뒤집지 않는 상호상관(cross-correlation)으로 계산 |
| 필터(kernel) | 돋보기 렌즈 | 학습되는 작은 가중치 묶음. 이 LAB은 3칸 + bias |
| 가중치 공유 | 같은 렌즈를 모든 칸에 사용 | 위치마다 같은 파라미터. 파라미터 수가 입력 길이와 무관 |
| valid · stride | 종이 밖으로 안 나가기 · 몇 칸씩 건너뛰기 | valid는 패딩 없이 다 들어가는 위치만 계산. stride 1은 한 칸씩 |
| 패딩(padding) | 종이 가장자리에 여백 붙이기 | 경계 밖을 0 등으로 채워 출력 길이를 맞춤 |
| 등변성(equivariance) | 그림을 밀면 결과도 같이 밀림 | 입력 이동 → 출력도 같은 만큼 이동 |
| 불변성(invariance) | 그림을 밀어도 결과가 같음 | 입력 이동에도 출력이 그대로. 풀링·전역 평균이 일부 제공 |
| Dropout | 연습 때 팀원 몇 명을 무작위로 빼기 | 학습 중 확률 p로 값을 0으로, 남은 값은 `1/(1−p)`배. 평가 때는 그대로 통과 |
| BatchNorm | 반 평균으로 점수 표준화 | 배치 평균·분산으로 정규화. 평가 때는 학습 중 쌓은 누적 평균·분산 사용 |
| 잔차 연결(residual) | 원본 사본을 옆길로 같이 보내기 | `h + F(h)`. 기울기가 옆길로 그대로 흐름 |

## 2. 구조

**물리 구조: 해당 없음** — 이 강의의 실험은 [01 강의 그림 1-1](01-backprop-optimization.md#2-1-물리-구조-학습-한-step이-쓰는-메모리)과 같은 python3 프로세스 하나에서 돕니다. 새로 생기는 실행 요소·파일·네트워크가 없고, 메모리의 파라미터 개수만 4개로 바뀝니다.

### 2-1. 논리 구조: 공유 필터 한 층

**그림 2-1. 논리 구조: 길이 6 입력에 3칸 필터를 공유해 대기**

```mermaid
flowchart LR
    X["입력 신호 x<br/>길이 6"]
    K["공유 필터 k<br/>3칸 + bias b"]
    W0["창 0<br/>x0 x1 x2"]
    W1["창 1<br/>x1 x2 x3"]
    W2["창 2<br/>x2 x3 x4"]
    W3["창 3<br/>x3 x4 x5"]
    Y["출력 y<br/>길이 4"]
    X -->|"잘라냄"| W0
    X -->|"잘라냄"| W1
    X -->|"잘라냄"| W2
    X -->|"잘라냄"| W3
    K -->|"같은 k 적용"| W0
    K -->|"같은 k 적용"| W1
    K -->|"같은 k 적용"| W2
    K -->|"같은 k 적용"| W3
    W0 -->|"내적 + b"| Y
    W1 -->|"내적 + b"| Y
    W2 -->|"내적 + b"| Y
    W3 -->|"내적 + b"| Y
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class K store
    class X ext
```

| 구성 | 공유 필터 | 완전 연결 층 |
| --- | --- | --- |
| 파라미터(입력 6 → 출력 4) | 3 + 1 = **4개** | 6×4 + 4 = **28개** |
| 입력 길이가 1,000이 되면 | 그대로 4개 | 1,000×998 + 998개 |
| 가정 | 가까운 값끼리 관계가 있고, 같은 무늬는 어디서나 같은 뜻 | 가정 없음 |

출력 길이는 `(입력 길이 + 2×패딩 − 필터 폭) / stride + 1`입니다. 이 LAB은 패딩 0, stride 1이라 `6 − 3 + 1 = 4`입니다.

### 2-2. 논리 구조: 깊은 합성곱 블록의 부품

**그림 2-2. 논리 구조: 합성곱 블록과 잔차 연결**

```mermaid
flowchart LR
    IN["입력 h"] -->|"순전파"| CONV["합성곱"]
    CONV -->|"정규화"| BN["BatchNorm"]
    BN -->|"비선형"| ACT["활성 함수"]
    ACT -->|"학습 때만 무작위 0"| DROP["Dropout"]
    DROP -->|"F(h)"| SUM["더하기<br/>h + F(h)"]
    IN -.->|"잔차 연결 (그대로 전달)"| SUM
    SUM -->|"다음 블록"| OUT["출력"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class CONV,BN,ACT,DROP,SUM proc
    class IN,OUT ext
```

| 부품 | 하는 일 | 상태 |
| --- | --- | --- |
| 합성곱 | 국소 무늬 추출 | 필터·bias(학습) |
| BatchNorm | 배치 평균 0·분산 1로 맞춘 뒤 학습되는 scale·offset 적용 | scale·offset(학습), 누적 평균·분산(학습 아님, 평가용) |
| 활성 함수 | 비선형. 없으면 층을 쌓아도 선형 하나 | 없음 |
| Dropout | 학습 중 무작위로 끄기. 특정 뉴런 의존을 줄임 | 없음(난수만) |
| 잔차 연결 | 입력을 출력에 더함. `d(h+F)/dh = 1 + F'` | 없음 |

이 부품들의 순서(BN 앞뒤, Dropout 위치)는 모델마다 다릅니다. [ResNet 원문](https://arxiv.org/abs/1512.03385)은 합성곱 → BN → ReLU 뒤에 더하기를 둡니다.

## 3. 동작 흐름

### 3-1. 공유 필터의 순전파와 역전파

**그림 2-3. 동작 흐름: 위치마다 같은 필터, 기울기는 합산**

```mermaid
sequenceDiagram
    autonumber
    participant X as 입력 x
    participant K as 필터 k (공유)
    participant Y as 출력 y
    participant L as 손실 L
    loop 위치 i = 0, 1, 2
        X->>Y: 창 x[i], x[i+1]
        K->>Y: 같은 k[0], k[1]
        Y->>Y: y[i] = k[0]·x[i] + k[1]·x[i+1]
    end
    Y->>L: L = y[0] + y[1] + y[2]
    L-->>K: dL/dk[0] = x[0] + x[1] + x[2] = 6
    L-->>K: dL/dk[1] = x[1] + x[2] + x[3] = 9
    Note over K: 위치 3곳의 기여를 더해 필터 하나를 갱신
```

### 3-2. 학습 모드와 평가 모드

**그림 2-4. 상태 변화: 모델 모드에 따라 바뀌는 부품 동작**

```mermaid
stateDiagram-v2
    state "학습 모드" as TRAIN
    state "평가 모드" as EVAL
    [*] --> TRAIN: 모델 생성
    TRAIN --> EVAL: model.eval()
    EVAL --> TRAIN: model.train()
    TRAIN: Dropout 무작위 0, 남은 값 1/(1-p)배
    TRAIN: BatchNorm 배치 통계로 정규화, 누적 통계 갱신
    EVAL: Dropout 그대로 통과
    EVAL: BatchNorm 누적 통계로 정규화, 갱신 없음
```

검증 손실을 잴 때 학습 모드로 두면 같은 입력에도 결과가 매번 바뀌고, 배치 크기·구성에 따라 값이 달라집니다. 평가 직전 모드 전환을 확인합니다.

## 4. 기능 한눈에

| 기능 | 이 LAB(lab.py) | PyTorch 대응 |
| --- | --- | --- |
| 1차원 합성곱 | `cross_correlation(x, k, b)` valid·stride 1 | `torch.nn.Conv1d` ([문서](https://docs.pytorch.org/docs/stable/generated/torch.nn.Conv1d.html): "valid cross-correlation operator") |
| 패딩·stride | 없음(valid·1 고정) | `Conv1d(padding=, stride=)` |
| Dropout | `dropout(values, p, training, rng)` | `torch.nn.Dropout(p)` ([문서](https://docs.pytorch.org/docs/stable/generated/torch.nn.Dropout.html): 학습 때 `1/(1-p)`배, 평가 때 항등) |
| BatchNorm | `--show modes` 안의 계산 | `torch.nn.BatchNorm1d` ([문서](https://docs.pytorch.org/docs/stable/generated/torch.nn.BatchNorm1d.html): eps 1e-5, momentum 0.1) |
| 잔차 연결 | `--show residual`의 `h + tanh(0.5h)` | `out = x + block(x)` |
| 모드 전환 | 함수 인자 `training` | `model.train()` / `model.eval()` |
| 단계별 보기 | `lab.py --show conv·conv-train·modes·residual` | — |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　필터와 입력의 겹침 → 합성곱 출력과 필터 기울기

1. **Skydive에 요청** “이 실습에서 ‘필터와 입력의 겹침’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 2-1. 출력과 필터 기울기를 손으로 맞추고, 경계 찾기’입니다.
3. **결과 확인** **합성곱 출력과 필터 기울기**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** Dropout p=0.5에서 살아남은 값에 2를 곱하는 이유는 무엇입니까?

실행기 계획 · 출력 대조 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

저장소 루트에서 실행합니다. python3만 쓰고 비용은 0원입니다.

### LAB 2-1. 출력과 필터 기울기를 손으로 맞추고, 경계 찾기

```bash
python3 -B ai-models/dl-paper-lab/labs/lab.py --show conv
```

<!-- lab: expect -->
```text
x = [1, 2, 3, 4], k = [1, -1], valid, stride 1
  y[0] = 1*1 + 2*(-1) = -1
  y[1] = 2*1 + 3*(-1) = -1
  y[2] = 3*1 + 4*(-1) = -1
y = [-1.0, -1.0, -1.0]
d(sum y)/dk = [6.0, 9.0]  (k[0]: 1+2+3, k[1]: 2+3+4)
파라미터 수 (입력 6 -> 출력 4): 공유 필터 3+1 = 4개, 완전 연결 6*4+4 = 28개
[이동 비교] 입력을 오른쪽으로 1칸 밀고 왼쪽을 0으로 채움
  밀린 입력의 출력  = [-1.0, -1.0, -1.0]
  원래 출력을 밀기  = [0.0, -1.0, -1.0]
  위치별            = ['다름', '같음', '같음']  (경계 위치 0만 다름)
```

- 필터 기울기 `[6, 9]`는 그림 2-3처럼 세 위치의 입력을 더한 값입니다.
- 입력을 오른쪽으로 밀고 0을 채우면, 안쪽 위치 1·2는 "원래 출력을 민 것"과 같고 **경계 위치 0만 다릅니다.** 합성곱의 등변성은 패딩·잘라내기가 없는 안쪽에서만 정확히 성립합니다.

### LAB 2-2. 필터가 정답 값으로 학습되는 과정

정답 필터 `[0.5, −1, 0.25]`, bias 0.1로 만든 신호 4개를 주고 필터를 처음부터 학습합니다.

```bash
python3 -B ai-models/dl-paper-lab/labs/lab.py --show conv-train
```

<!-- lab: expect -->
```text
정답 필터 [0.5, -1.0, 0.25], bias 0.1 / 학습 신호 4개, SGD lr=0.08
step  kernel                       bias     MSE
   0  [-0.2000, 0.3000, 0.1000]     0.0000  4.780000
  10  [0.5746, -0.8099, 0.3907]    -0.0596  0.031158
  50  [0.5221, -0.9733, 0.2612]     0.0675  0.000631
 100  [0.5025, -0.9969, 0.2513]     0.0963  0.000008
 300  [0.5000, -1.0000, 0.2500]     0.1000  0.000000
학습에 안 쓴 신호의 최대 오차 < 1e-4: 예
```

파라미터가 4개뿐이고 정답이 같은 형태라 300 step 만에 정답 값에 도착합니다. 학습에 쓰지 않은 신호에서도 오차가 1e-4 미만입니다.

### LAB 2-3. Dropout과 BatchNorm의 두 얼굴

```bash
python3 -B ai-models/dl-paper-lab/labs/lab.py --show modes
```

<!-- lab: expect -->
```text
[Dropout p=0.5] 입력 8칸이 모두 1.0
  학습 모드 1회: [0.0, 0.0, 0.0, 2.0, 0.0, 0.0, 0.0, 0.0]  평균 0.25
  학습 모드 2회: [2.0, 2.0, 2.0, 2.0, 0.0, 0.0, 0.0, 0.0]  평균 1.00
  평가 모드    : [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
[BatchNorm] 같은 값 2.0을 서로 다른 배치에 넣기 (eps=1e-5, momentum=0.1)
  학습 모드, 배치 A=[0.0, 2.0, 4.0]: 평균 2.00, 2.0 -> 0.000
  학습 모드, 배치 B=[2.0, 3.0, 4.0]: 평균 3.00, 2.0 -> -1.225
  평가 모드(누적 평균 0.480, 누적 분산 1.270): 어느 배치든 2.0 -> 1.349
```

- Dropout 학습 모드는 부를 때마다 다른 칸이 꺼지고, 남은 칸은 2배가 됩니다. 기댓값은 1.0이지만 한 번의 결과는 0.25도 1.00도 나옵니다.
- BatchNorm 학습 모드에서는 **같은 2.0**이 배치 A에서는 0.000, 배치 B에서는 −1.225가 됩니다. 다른 표본이 결과를 바꿉니다.
- 평가 모드는 누적 통계를 써서 배치와 상관없이 같은 값을 냅니다. 배치 두 개만 본 누적 평균(0.48)은 아직 실제 평균(2.5)과 멀어서, 평가 출력이 학습 때와 크게 다릅니다. 학습 초반 체크포인트를 평가하면 이 차이가 그대로 드러납니다.

### LAB 2-4. 잔차 연결이 깊은 층의 기울기를 지키는 것

```bash
python3 -B ai-models/dl-paper-lab/labs/lab.py --show residual
```

<!-- lab: expect -->
```text
층마다 f(h) = tanh(0.5*h), 입력 x = 1.0
깊이  plain h=f(h)          residual h=h+f(h)
      출력     dy/dx        출력     dy/dx
   1    0.4621  3.93e-01      1.4621  1.39e+00
   5    0.0282  2.29e-02      4.7114  2.51e+00
  10    0.0009  7.16e-04      9.6831  2.58e+00
  20    0.0000  6.99e-07     19.6829  2.58e+00
```

- 잔차 연결이 없으면(plain) 층마다 `tanh` 미분(≤ 0.5)이 곱해져 20층에서 입력 기울기가 7e-7로 사라집니다.
- 잔차 연결이 있으면 층마다 `1 + F'`가 곱해져 기울기가 2.58 근처로 유지됩니다.

### LAB 2-5. 판정 실행

필터 4개 파라미터의 중앙차분, 학습되지 않은 신호 오차, 경계 반례를 한 번에 검산합니다.

```bash
python3 -B ai-models/dl-paper-lab/labs/lab.py --lab convolution
```

<!-- lab: expect match=regex -->
```text
"lab": "convolution".*"status": "PASS"
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 라이브러리의 "합성곱"은 필터를 뒤집지 않음 | 학습되는 필터라 뒤집든 말든 결과가 같아 계산이 간단한 상호상관을 씀 | 수학 교재 식과 비교할 때 인덱스 방향 확인 |
| 등변성은 경계·stride에서 깨짐 | 패딩 값이 새로 들어오고, stride > 1이면 한 칸 이동이 출력 칸과 맞지 않음 | 안쪽 위치와 경계를 나눠 평가 |
| 풀링도 완전한 이동 불변을 보장하지 않음 | 풀링 창 경계를 넘는 이동은 결과를 바꿈 | 데이터 증강·전역 평균 풀링과 함께 사용 |
| Dropout은 학습 때만 켜짐 | 평가 때는 항등. 학습 때 `1/(1−p)`배로 기댓값을 맞춤 | 평가 전 `model.eval()` |
| BatchNorm은 배치 크기·구성에 의존 | 학습 때 배치 통계로 정규화(편향 분산), 누적 분산은 불편 분산으로 저장 | 배치가 너무 작으면 LayerNorm·GroupNorm 고려, 평가 전 누적 통계 확인 |
| BatchNorm의 "내부 공변량 이동" 설명은 원문 저자의 동기 | 효과와 원인 설명은 별개 | 측정된 효과(학습 속도·안정성)만 근거로 사용 |
| 잔차 연결은 shape가 같아야 바로 더함 | 채널·길이가 다르면 더할 수 없음 | 1×1 합성곱 등 projection으로 맞춤 |
| 이 LAB은 1차원·채널 1개·선형 층 하나 | 원리 확인용 | 2D 이미지·다채널·풀링·LeNet 전체는 [CMU 10-414 합성곱 강의](../../../ai-mlops/dl-systems/lessons/08-convolutional-networks.md)나 PyTorch로 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령·방법 |
| --- | --- | --- |
| 출력 길이가 예상과 다름 | 패딩·stride·필터 폭 계산 착오 | `(L + 2P − K) / S + 1` 손계산 후 출력 shape 출력 |
| 필터 기울기가 위치 하나 몫만큼만 나옴 | 위치마다 기울기를 덮어씀 | `--show conv`의 `[6, 9]`와 비교 |
| 검증 손실이 실행할 때마다 다름 | 평가 중 Dropout이 켜져 있음 | `model.training` 값 확인, 같은 입력 두 번 비교 |
| 배치 크기를 바꾸니 검증 결과가 바뀜 | BatchNorm이 학습 모드라 배치 통계 사용 | `--show modes`의 배치 A·B 비교, `model.eval()` 확인 |
| 깊게 쌓을수록 학습이 멈춤 | 기울기 소실 | 층별 기울기 크기 출력. `--show residual`처럼 잔차 연결 유무 비교 |

## 확인 문제

1. `x=[1,2,3,4]`, `k=[1,−1]`, valid·stride 1일 때 출력과 `d(Σy)/dk`를 구하세요.
2. 입력 길이 100, 필터 폭 5, 출력 채널 1일 때 공유 필터와 완전 연결 층(출력 길이 같게)의 파라미터 수를 비교하세요.
3. Dropout p=0.5에서 살아남은 값에 2를 곱하는 이유는 무엇입니까?
4. BatchNorm 모델의 검증 정확도가 배치 크기 1에서 크게 떨어졌습니다. 가장 먼저 의심할 것은 무엇입니까?
5. 잔차 연결이 있으면 층마다 기울기에 무엇이 곱해지고, 왜 사라지지 않습니까?

<details>
<summary>답</summary>

1. 출력 `[−1, −1, −1]`, 기울기 `[1+2+3, 2+3+4] = [6, 9]`.
2. 출력 길이 96. 공유 필터 5 + 1 = 6개, 완전 연결 100×96 + 96 = 9,696개.
3. 평균적으로 절반이 꺼지므로 2배해서 학습 때 출력의 기댓값을 평가 때(항등)와 같게 맞추려고.
4. 평가 모드 전환 누락. 학습 모드면 값 1개로 평균·분산을 구해 정규화 결과가 늘 0이 됩니다(PyTorch `BatchNorm1d`는 이 경우 오류를 냅니다).
5. `1 + F'(h)`. 1이 항상 더해지므로 `F'`가 작아도 곱이 0으로 줄지 않습니다.

</details>

---

[← 01 역전파와 최적화](01-backprop-optimization.md) · [학습 순서](../learning-path.md) · [다음: 03 시퀀스와 어텐션 →](03-sequence-attention.md)
