# 08. 합성곱 신경망: 지역성·가중치 공유·im2col

[← 07 하드웨어 가속](07-hardware-acceleration.md) · [학습 순서](../learning-path.md) · [다음: 09 RNN과 LSTM →](09-rnn-lstm.md)

[용어 사전](../glossary.md#08-합성곱-신경망) · 원 강의 [Lecture 10 - Convolutional Networks](https://www.youtube.com/watch?v=-5RPPjn0hPg) (68분) · [Lecture 14 - Implementing Convolutions](https://www.youtube.com/watch?v=7kclgMIcMq0) (80분), 모두 Kolter

사진 속 같은 무늬가 왼쪽에 있든 오른쪽에 있든 찾으려면 어떻게 할까요? **합성곱**은 작은 필터를 옮겨 가며 모든 위치에 같은 계산을 적용합니다. 각 위치의 픽셀을 모아 이 계산을 행렬 곱으로 구현합니다.

이 강의를 마치면:

- 다채널 합성곱을 "필터 칸마다 C_out×C_in 행렬"로 보는 관점으로 설명합니다.
- padding·stride·pooling·group(depthwise)·dilation이 각각 무엇을 해결하는지 말합니다.
- 합성곱의 역방향(∂L/∂x = 뒤집은 필터 합성곱, ∂L/∂W = im2col 행렬의 전치 곱)을 유도하고 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 합성곱(ML) | 돋보기를 밀며 훑기 | k×k 필터를 모든 위치에 대고 내적. 신호처리 기준으로는 correlation(필터 안 뒤집음) |
| 채널 | 색 필름 겹 | 입력 RGB 3장, 은닉층은 64·128장처럼 많이 |
| padding | 테두리에 0 덧대기 | (k−1)/2만큼 0을 둘러 출력 크기를 입력과 같게(홀수 k 관례) |
| stride / pooling | 듬성듬성 보기 / 요약 | 해상도를 절반으로(2×2 max·avg pool 또는 stride 2) |
| depthwise | 채널별 개인 필터 | 그룹 수 = 채널 수인 group conv. 파라미터 절감 |
| dilation | 듬성듬성한 돋보기 | 필터 칸 사이를 벌려 수용 영역 확대(패딩 더 필요) |
| im2col | 돋보기 창을 모두 펼쳐 표로 | 모든 창을 행으로 펼친 행렬 → 행렬곱 한 번 |

## 2. 구조: 다채널 합성곱을 행렬로 보기

**그림 8-1. 논리 구조: 다채널 합성곱을 행렬로 보기**

```mermaid
flowchart LR
    X["입력 x (H×W×C_in)<br/>각 픽셀 x_ij ∈ R^C_in"] --> WIN["k×k 창"]
    W["필터 W (k×k×C_in×C_out)<br/>각 칸 W_ab = C_in×C_out 행렬"] --> SUM
    WIN --> SUM["z_ij = Σ_ab x_(i+a,j+b) · W_ab<br/>(행렬-벡터 곱 k²개의 합)"]
    SUM --> Z["출력 z (H'×W'×C_out)"]
```

**그림 8-2. 물리 구조: im2col이 만드는 메모리 버퍼**

```mermaid
flowchart TB
    X[("입력 N x H x W x Cin")] --> IM["im2col<br/>창마다 K x K x Cin 원소를 한 행으로 복사"]
    IM --> COL[("열 행렬<br/>(N·H'·W') x (K·K·Cin)<br/>입력의 약 K² 배 크기")]
    WT[("가중치 (K·K·Cin) x Cout")] --> MM["행렬곱 1번<br/>BLAS·텐서코어"]
    COL --> MM
    MM --> Y[("출력 N x H' x W' x Cout")]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class IM,MM proc
    class X,COL,WT,Y store
```

Kolter가 권하는 저장 순서: 입력 **NHWC**, 가중치 **(K, K, C_in, C_out)**. 채널이 마지막이어야 "픽셀 벡터 × 행렬"이 자연스럽다는 이유입니다(PyTorch는 NCHW, (C_out, C_in, K, K)를 쓰고, Kolter는 "드물게 PyTorch에 동의하지 않는 지점"이라고 말함). needle-mini도 내부는 NHWC, `nn.Conv`가 NCHW 입력을 받아 바꿉니다.

## 3. 동작 흐름: im2col 합성곱 (14강 구현)

**그림 8-3. 동작 흐름: im2col 합성곱 (14강 구현)**

```mermaid
sequenceDiagram
    autonumber
    participant Z as 입력 Z (N,H,W,C_in), 패딩 후
    participant V as as_strided 뷰
    participant M as 행렬곱
    Z->>V: shape (N, H−K+1, W−K+1, K, K, C_in)<br/>strides (Ns, Hs, Ws, Hs, Ws, Cs)
    Note over V: 메모리 복사 0. 같은 원소를 여러 창이 가리킴
    V->>M: reshape(−1, K·K·C_in) ← 여기서 실제 복사(최대 K²배 메모리)
    M->>M: @ W.reshape(K·K·C_in, C_out)
    M-->>Z: reshape(N, H', W', C_out)
```

## 4. 기능 한눈에

**왜 합성곱인가 (10강)**

| 완전연결의 문제 | 합성곱의 해법 |
| --- | --- |
| 256×256×3 → 은닉 1000 = 약 2억 파라미터 | 3×3 필터, 1채널→1채널이면 9개 |
| 한 픽셀 이동하면 전혀 다른 가중치가 적용 | 같은 필터를 모든 위치에 → 이동에 등변 |
| 이미지 구조를 무시 | 지역성 가정을 구조에 내장 |

고전 영상처리도 합성곱이었습니다(Gaussian blur, 이미지 기울기·Sobel). 딥러닝의 차이는 필터를 **학습**한다는 것뿐입니다.

**구현 세 가지 (14강, 배치 100·32×32×8→16 기준 Kolter 측정)**

| 방법 | 코드 | 시간 |
| --- | --- | --- |
| 7중 for 루프 | 배치·채널·위치·필터 칸 | 배치 10에서 7초 |
| 필터 칸마다 행렬곱 | `for i,j: out += Z[:, i:i+H', j:j+W', :] @ W[i,j]` | 27ms |
| im2col 한 번 | as_strided + reshape + @ | 14.4ms (PyTorch 4.2ms) |

**역방향 (10강):** 합성곱은 선형 연산이라 "밴드 행렬 Ŵ와의 곱"으로 쓸 수 있습니다. 역방향은 Ŵᵀ를 곱하는 것이고, Ŵᵀ는 **필터를 뒤집은 합성곱**과 같습니다(신호처리의 진짜 convolution이 뒤집는 이유와 연결). ∂L/∂W 쪽은 z = X̂w(X̂ = im2col 행렬)로 쓰면 ∂L/∂W = X̂ᵀ·Ḡ입니다. 중요한 점: 이것들은 **Op 안에서만** 계산해야 합니다. 합성곱을 작은 행렬곱 Tensor 연산 k²개로 그래프에 넣으면 중간값이 9배로 저장됩니다.

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　필터 크기와 이동 간격 → 출력 모양과 공유하는 가중치 수

1. **Skydive에 요청** “이 실습에서 ‘필터 크기와 이동 간격’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 8-1. im2col 합성곱 검증과 "전치 = 뒤집기"’입니다.
3. **결과 확인** **출력 모양과 공유하는 가중치 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 입력 32×32×64, 3×3 합성곱, 출력 채널 128의 파라미터 수(편향 제외)는?

실행기 계획 · 출력 대조 2 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-mlops/dl-systems/labs/env.sh
```

### LAB 8-1. im2col 합성곱 검증과 "전치 = 뒤집기"

```bash
dls conv
```

예상 출력:

<!-- lab: expect -->
```text
출력 (2, 4, 4, 4), 순진한 루프와 최대 오차 1.9e-06
im2col 뷰 shape (2, 4, 4, 3, 3, 3), 실제 메모리 864 B, 펼치면 3456 B (4.0배)
파라미터: 32x32x3 → 32x32x16 완전연결 50,331,648개 vs 3x3 합성곱 432개
역방향 ∂L/∂x vs '뒤집은 필터로 합성곱' 최대 오차 1.9e-06  ← 전치 = 필터 뒤집기
```

- 6×6 입력, 3×3 필터, 패딩 없음 → 4×4 출력(H − K + 1).
- 뷰는 864바이트 그대로인데 펼치면 4배. 같은 픽셀이 여러 창에 들어가기 때문이고, 이 복사가 im2col 비용입니다.
- 마지막 줄: needle-mini의 역방향(col2im) 결과와, 출력 기울기 G에 패딩 2를 두르고 공간축 뒤집기 + 입출력 채널 교환한 필터로 합성곱한 결과가 같습니다.

### LAB 8-2. 이동 불변성: 처음 보는 위치

8×8 이미지에 가로줄·세로줄·대각선·역대각선 4종. 학습은 가로·세로줄이 **위쪽 0~3행·열**에만, 평가는 **아래쪽 4~7행·열**에만 나옵니다.

```bash
dls cnn
```

예상 출력:

<!-- lab: expect -->
```text
CNN: 파라미터   700개,  0.4s, 학습 위치 정확도 1.000, 처음 보는 위치 정확도 0.975
MLP: 파라미터  2212개,  0.1s, 학습 위치 정확도 1.000, 처음 보는 위치 정확도 0.540
→ MLP는 픽셀 자리마다 따로 배운 가중치라 새 위치에서 무너집니다(대각선 두 종류만 맞힘 ≈ 0.5).
```

CNN은 3×3 필터 두 층 + 전역 평균 풀링이라 "어디에 있든 같은 필터"가 반응합니다. 파라미터는 MLP의 1/3인데 새 위치에서 0.975입니다.

## 6. 제약사항

| 대상 | 제약 | 결과·대응 |
| --- | --- | --- |
| 작은 커널 | 한 층의 수용 영역이 작음 | 깊게 쌓기, pooling·stride, dilation(최근엔 패치+트랜스포머가 더 흔함) |
| 짝수 커널 | 양쪽 패딩이 비대칭 | 홀수 커널 관례 |
| im2col | 메모리 최대 K²배 | 그래도 큰 행렬곱 하나가 대체로 빠름. 작은 커널 전용 최적화(Winograd 등)는 별도 |
| 큰 채널 수 | 필터 칸마다 C_in×C_out 행렬 | group·depthwise conv |
| needle-mini Conv | 역방향을 numpy로 계산해 상수 Tensor로 반환 | 2차 미분 불가, NHWC 내부 표현 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| 출력 크기가 예상보다 작음 | 패딩 없음 | padding = (k−1)/2, dilation이면 더 큼 |
| PyTorch 결과와 다름 | NHWC ↔ NCHW, 가중치 축 순서 | permute(0,3,1,2), W.permute(3,2,0,1) (Kolter의 참조 구현 방식) |
| as_strided 결과가 쓰레기 | numpy strides는 **바이트** 단위 | 원소 단위 × itemsize. needle NDArray는 원소 단위 |
| 합성곱 학습 중 메모리 폭발 | 합성곱을 Tensor 연산 조합으로 구현 | 하나의 Op으로(compute·gradient 안에서 numpy) |

## 8. 확인 문제

1. 입력 32×32×64, 3×3 합성곱, 출력 채널 128의 파라미터 수(편향 제외)는?
2. 1×1 합성곱은 무엇과 같나요?
3. 1D 신호 x(길이 5, 앞뒤 0 패딩)와 필터 (w₁, w₂, w₃)의 합성곱을 밴드 행렬로 쓰고, 그 전치가 어떤 필터의 합성곱인지 말하세요.

<details><summary>정답 보기</summary>

1. 3·3·64·128 = 73,728.
2. 픽셀마다 같은 C_in×C_out 행렬을 곱하는 것 = Z.reshape(−1, C_in) @ W[0,0]. 행렬곱 한 번.
3. 행 i에 (…, w₁, w₂, w₃, …)가 대각선 띠로 놓인 5×5 행렬. 전치하면 띠가 (w₃, w₂, w₁) 순서 → 뒤집은 필터의 합성곱.

</details>
