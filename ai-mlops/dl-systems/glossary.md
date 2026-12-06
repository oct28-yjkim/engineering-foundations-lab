# DL 시스템 용어 사전 — 쉬운 말로

[코스 개요](README.md) · [학습 순서](learning-path.md)

강의별 "쉬운 말로 먼저" 표의 용어를 한 줄 정의로 모았습니다. 비유와 자세한 설명은 각 강의 문서에 있습니다.

## 00 개요

[강의 문서](lessons/00-overview.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 딥러닝 시스템 | deep learning system | 모델을 정의·학습·실행하게 해 주는 라이브러리(PyTorch, TensorFlow, JAX) | [00](lessons/00-overview.md) |
| needle | — | CMU 10-414 과제에서 학생이 직접 만드는 PyTorch 비슷한 라이브러리(NEcessary Elements of Deep LEarning) | [00](lessons/00-overview.md) |
| needle-mini | — | 이 저장소의 `labs/needle/`. numpy만 써서 약 1,100줄 | [00](lessons/00-overview.md) |
| 자동미분 | automatic differentiation | 계산 그래프를 기록했다가 역순으로 기울기를 구하는 기법 | [00](lessons/00-overview.md) |
| 경사하강 | gradient descent | θ ← θ − α∇f(θ). 딥러닝 학습의 99%를 움직이는 한 줄 | [00](lessons/00-overview.md) |
| 하드웨어 가속 | hardware acceleration | 같은 계산을 CPU 벡터 명령·GPU 수천 개 코어로 빠르게 | [00](lessons/00-overview.md) |

## 01 ML 복습

[강의 문서](lessons/01-ml-refresher.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 지도학습 | supervised learning | (입력, 라벨) 쌍으로 입력→출력 프로그램 h를 찾음 | [01](lessons/01-ml-refresher.md) |
| 가설 클래스 | hypothesis class | 파라미터 θ로 모양이 정해지는 함수 집합. 선형이면 h_θ(x)=θᵀx | [01](lessons/01-ml-refresher.md) |
| 로짓 | logit | 아직 확률이 아닌 실수 점수 k개 | [01](lessons/01-ml-refresher.md) |
| 소프트맥스 | softmax | z = exp(h) / Σexp(h). 합이 1인 확률 | [01](lessons/01-ml-refresher.md) |
| 교차 엔트로피 | cross entropy | ℓ = −log z_y = −h_y + log Σ_j exp(h_j) | [01](lessons/01-ml-refresher.md) |
| SGD | Stochastic Gradient Descent | 전체 대신 미니배치 B개의 평균 기울기로 갱신 | [01](lessons/01-ml-refresher.md) |

## 02 신경망과 역전파

[강의 문서](lessons/02-neural-nets-backprop.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 특징 변환 φ | feature transform | φ: Rⁿ → R^d. 예: x₁²+x₂²로 동심원을 직선 문제로 | [02](lessons/02-neural-nets-backprop.md) |
| 활성화 함수 σ | activation function | ReLU max(0,x), sigmoid, tanh. 원소별 비선형 | [02](lessons/02-neural-nets-backprop.md) |
| 은닉층 | hidden layer | σ(XW₁). 바깥에서 보이지 않는 중간 표현 | [02](lessons/02-neural-nets-backprop.md) |
| MLP | Multi-Layer Perceptron | Z₁=X, Z_{i+1}=σ(Z_iW_i) | [02](lessons/02-neural-nets-backprop.md) |
| 역전파 | backpropagation | G_i = ∂ℓ/∂Z_i를 뒤에서부터 재귀로 계산 | [02](lessons/02-neural-nets-backprop.md) |
| VJP | Vector-Jacobian Product | vector-Jacobian product. 각 층이 맡는 유일한 역방향 일 | [02](lessons/02-neural-nets-backprop.md) |

## 03 자동미분

[강의 문서](lessons/03-automatic-differentiation.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 계산 그래프 | computational graph | DAG. 노드 = 중간값(연산), 간선 = 입출력 관계 | [03](lessons/03-automatic-differentiation.md) |
| 위상 정렬 | topological sort | 모든 입력이 출력보다 먼저 오는 순서 | [03](lessons/03-automatic-differentiation.md) |
| 순방향 모드 | forward mode | v̇_i = ∂v_i/∂x₁를 입력부터 계산. 입력 하나당 한 번 | [03](lessons/03-automatic-differentiation.md) |
| 역방향 모드 | reverse mode | v̄_i = ∂y/∂v_i를 출력부터 계산. 출력 하나당 한 번 | [03](lessons/03-automatic-differentiation.md) |
| adjoint | — | v̄_i = ∂y/∂v_i | [03](lessons/03-automatic-differentiation.md) |
| partial adjoint | — | v̄_{i→j} = v̄_j · ∂v_j/∂v_i. 실제 adjoint는 모든 경로의 합 | [03](lessons/03-automatic-differentiation.md) |

## 04 자동미분 구현

[강의 문서](lessons/04-autodiff-implementation.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Tensor(Value) | — | `cached_data`(numpy 배열) + `op`(만든 연산) + `inputs`(재료) + `requires_grad` + `grad` | [04](lessons/04-autodiff-implementation.md) |
| Op | — | `compute`(numpy로 실제 계산), `gradient`(출력 adjoint → 입력별 partial adjoint) | [04](lessons/04-autodiff-implementation.md) |
| 잎 노드 | leaf node | `op=None`, `inputs=[]`. 파라미터·입력 데이터 | [04](lessons/04-autodiff-implementation.md) |
| eager 모드 | eager mode | 노드를 만들 때 바로 계산(needle·PyTorch 기본) | [04](lessons/04-autodiff-implementation.md) |
| lazy 모드 | lazy mode | 값이 필요할 때(`.numpy()` 등) 계산 → 큰 그래프를 보고 최적화(PyTorch XLA) | [04](lessons/04-autodiff-implementation.md) |
| detach | — | 같은 값, 그래프와 연결 끊은 새 텐서 | [04](lessons/04-autodiff-implementation.md) |

## 05 최적화와 초기화

[강의 문서](lessons/05-mlp-optimization-init.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 브로드캐스팅 | broadcasting | m×n 행렬에 길이 n 벡터를 복사 없이 더함. needle은 명시적 `broadcast_to` | [05](lessons/05-mlp-optimization-init.md) |
| 조건수 κ | condition number | 헤시안 최대/최소 고윳값 비. 클수록 경사하강이 지그재그 | [05](lessons/05-mlp-optimization-init.md) |
| 모멘텀 | momentum | 기울기의 지수 이동 평균으로 이동 | [05](lessons/05-mlp-optimization-init.md) |
| Nesterov | — | 모멘텀으로 간 지점에서 기울기 계산 | [05](lessons/05-mlp-optimization-init.md) |
| Adam | — | 기울기 제곱 평균으로 차원별 스케일 보정 | [05](lessons/05-mlp-optimization-init.md) |
| Kaiming 초기화 | Kaiming initialization | ReLU 망에서 W ~ N(0, 2/n) | [05](lessons/05-mlp-optimization-init.md) |

## 06 NN 라이브러리와 정규화

[강의 문서](lessons/06-nn-library-normalization.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Module | — | 텐서 입력 → 텐서 출력. 순방향만 정의하고 파라미터 목록을 알려 줌 | [06](lessons/06-nn-library-normalization.md) |
| Parameter | — | Tensor 하위 클래스. `parameters()`가 재귀로 찾아내는 표시 | [06](lessons/06-nn-library-normalization.md) |
| Optimizer | — | 파라미터 목록을 받아 갱신 규칙 적용, 모멘텀 같은 보조 상태 보관 | [06](lessons/06-nn-library-normalization.md) |
| LayerNorm | — | 샘플(행)마다 특징 축 평균 0·분산 1 | [06](lessons/06-nn-library-normalization.md) |
| BatchNorm | — | 특징(열)마다 배치 축 평균 0·분산 1. 평가 때는 이동 평균 | [06](lessons/06-nn-library-normalization.md) |
| weight decay | — | W ← (1 − αλ)W − α∇ℓ. 손실에 (λ/2)‖W‖² 더한 것과 같음 | [06](lessons/06-nn-library-normalization.md) |
| dropout | — | 학습 때 활성값을 확률 p로 0, 나머지는 1/(1−p)배 | [06](lessons/06-nn-library-normalization.md) |

## 07 하드웨어 가속

[강의 문서](lessons/07-hardware-acceleration.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| strides | — | 각 축 인덱스를 1 늘릴 때 평평한 메모리에서 몇 칸 이동하는지 | [07](lessons/07-hardware-acceleration.md) |
| compact | — | 연속(row-major) 메모리로 실제 복사 | [07](lessons/07-hardware-acceleration.md) |
| 벡터화 | vectorization | SIMD로 float 4·8개를 한 명령에. 정렬된 연속 메모리 필요 | [07](lessons/07-hardware-acceleration.md) |
| 타일링 | tiling | 행렬을 블록으로 잘라 레지스터·캐시에서 재사용 | [07](lessons/07-hardware-acceleration.md) |
| SIMT | Single Instruction, Multiple Threads | GPU: 모든 스레드가 같은 코드, threadIdx·blockIdx만 다름 | [07](lessons/07-hardware-acceleration.md) |
| shared memory | — | 같은 block 스레드가 공유하는 빠른 메모리(SM마다) | [07](lessons/07-hardware-acceleration.md) |

## 08 합성곱 신경망

[강의 문서](lessons/08-convolutional-networks.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 합성곱 | ML | k×k 필터를 모든 위치에 대고 내적. 신호처리 기준으로는 correlation(필터 안 뒤집음) | [08](lessons/08-convolutional-networks.md) |
| 채널 | channel | 입력 RGB 3장, 은닉층은 64·128장처럼 많이 | [08](lessons/08-convolutional-networks.md) |
| padding | — | (k−1)/2만큼 0을 둘러 출력 크기를 입력과 같게(홀수 k 관례) | [08](lessons/08-convolutional-networks.md) |
| stride / pooling | — | 해상도를 절반으로(2×2 max·avg pool 또는 stride 2) | [08](lessons/08-convolutional-networks.md) |
| depthwise | — | 그룹 수 = 채널 수인 group conv. 파라미터 절감 | [08](lessons/08-convolutional-networks.md) |
| dilation | — | 필터 칸 사이를 벌려 수용 영역 확대(패딩 더 필요) | [08](lessons/08-convolutional-networks.md) |
| im2col | — | 모든 창을 행으로 펼친 행렬 → 행렬곱 한 번 | [08](lessons/08-convolutional-networks.md) |

## 09 RNN과 LSTM

[강의 문서](lessons/09-rnn-lstm.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 순차 데이터 | sequential data | 샘플이 독립(IID)이 아님. x₁…x_T 순서가 의미를 가짐 | [09](lessons/09-rnn-lstm.md) |
| 은닉 상태 h_t | hidden state | x₁…x_t를 요약한 벡터. 다음 시점 입력으로 다시 들어감 | [09](lessons/09-rnn-lstm.md) |
| BPTT | Backpropagation Through Time | 시간 축으로 펼친 그래프에 일반 역전파. 특별한 알고리즘이 아님 | [09](lessons/09-rnn-lstm.md) |
| 기울기 소멸·폭발 | vanishing / exploding gradient | 같은 W_hh와 활성 미분을 T번 곱해 0이나 무한대로 | [09](lessons/09-rnn-lstm.md) |
| LSTM 셀 상태 c_t | cell state | c_t = f⊙c_{t−1} + i⊙g. 곱셈 체인 대신 덧셈 경로 | [09](lessons/09-rnn-lstm.md) |
| 잘린 BPTT | truncated BPTT | 100스텝 같은 블록마다 backward. 블록 밖으로는 기울기 안 보냄 | [09](lessons/09-rnn-lstm.md) |
| hidden repackaging | — | 이전 블록 마지막 h를 `detach`해서 다음 블록의 h₀으로 | [09](lessons/09-rnn-lstm.md) |

## 10 트랜스포머와 어텐션

[강의 문서](lessons/10-transformers.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 잠재 상태 방식 | latent state approach | RNN. 무한 과거를 담을 수 있지만 경로가 길다 | [10](lessons/10-transformers.md) |
| 직접 예측 방식 | direct prediction | y_t = f(x₁…x_t). 경로는 짧지만 상태가 없음 | [10](lessons/10-transformers.md) |
| 어텐션 | attention | 가중치 w = softmax(점수)로 상태들을 가중합 | [10](lessons/10-transformers.md) |
| 셀프 어텐션 | self-attention | K = XW_K, Q = XW_Q, V = XW_V, 출력 = softmax(KQᵀ/√d)V | [10](lessons/10-transformers.md) |
| 인과 마스크 | causal mask | 위 삼각을 −∞로 더해 미래 위치 가중치를 0으로 | [10](lessons/10-transformers.md) |
| 위치 인코딩 | positional encoding | 순열에 둔감한 어텐션에 "몇 번째"를 알려 주는 벡터 | [10](lessons/10-transformers.md) |
| 멀티헤드 어텐션 | multi-head attention | D열을 h개로 쪼개 head마다 softmax 따로 | [10](lessons/10-transformers.md) |
| bmm | — | (B,T,D)@(B,D,T). 가중치 하나와 곱하던 기존 배치와 다름 | [10](lessons/10-transformers.md) |

## 11 대규모 모델 학습

[강의 문서](lessons/11-large-scale-training.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 활성값 | activation | 역전파가 다시 읽어야 하는 순전파 중간값 | [11](lessons/11-large-scale-training.md) |
| 핑퐁 버퍼 | ping-pong buffer | 추론은 이전 층 값이 필요 없어 버퍼 2개로 충분 | [11](lessons/11-large-scale-training.md) |
| 체크포인팅 | activation checkpointing (rematerialization) | k층마다 경계 값만 저장하고 역방향 때 구간을 다시 순전파 | [11](lessons/11-large-scale-training.md) |
| 데이터 병렬 | data parallelism | 작업자마다 같은 모델 복제, 미니배치를 나눠 기울기 계산 후 합산 | [11](lessons/11-large-scale-training.md) |
| all-reduce | all-reduce | 모든 작업자 기울기를 더해 모두에게 돌려줌(NCCL, Horovod) | [11](lessons/11-large-scale-training.md) |
| 파라미터 서버 | parameter server | 서버가 기울기 합산·업데이트 후 가중치 배포 | [11](lessons/11-large-scale-training.md) |
| 파이프라인 병렬 | pipeline parallelism | 층을 장비별로 나누고 마이크로배치를 흘려 동시에 가동 | [11](lessons/11-large-scale-training.md) |

## 12 생성 모델(GAN)

[강의 문서](lessons/12-generative-adversarial-networks.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 생성기 G | generator | 잡음 z ~ N(0, I)를 받아 샘플 G(z)를 만듦 | [12](lessons/12-generative-adversarial-networks.md) |
| 판별기 D | discriminator | 입력이 진짜일 확률. 진짜=1, 가짜=0으로 NLL 최소화 | [12](lessons/12-generative-adversarial-networks.md) |
| 분포 거리 | distribution distance | 평균·분산 맞추기(모멘트 매칭)보다 훨씬 미세한 차이까지 D가 찾음 | [12](lessons/12-generative-adversarial-networks.md) |
| minimax | — | D는 손실 최소화, G는 그 손실 최대화 | [12](lessons/12-generative-adversarial-networks.md) |
| non-saturating 손실 | non-saturating loss | G 손실 = −log D(G(z)). 라벨 1을 넣고 G 쪽으로 역전파 | [12](lessons/12-generative-adversarial-networks.md) |
| detach | — | D 업데이트 때 G(z)를 상수 취급해 G에 기울기 안 보냄 | [12](lessons/12-generative-adversarial-networks.md) |
| 모드 붕괴 | mode collapse | G가 분포 일부만 생성. 수렴 어려움의 대표 증상 | [12](lessons/12-generative-adversarial-networks.md) |

## 13 사전학습 모델 맞춤과 배포

[강의 문서](lessons/13-customize-deploy.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 미세조정 | fine-tuning | 사전학습 가중치에서 시작해 새 데이터로 조금 더 학습 | [13](lessons/13-customize-deploy.md) |
| 머리만 학습 | linear probing (head-only tuning) | 몸통(특징 추출)은 고정, 마지막 층만 학습 | [13](lessons/13-customize-deploy.md) |
| LoRA | Low-Rank Adaptation | W는 고정, ΔW = A·B(랭크 r)만 학습 | [13](lessons/13-customize-deploy.md) |
| 제약 디코딩 | constrained decoding | 문법(JSON 등)에 안 맞는 토큰의 logits를 −∞로 | [13](lessons/13-customize-deploy.md) |
| 추론 엔진 | inference engine | TensorRT·TFLite·Core ML·ARM Compute Library | [13](lessons/13-customize-deploy.md) |
| 모델 포맷 | model format | ONNX·Core ML·TFLite = 연산 순서 + 가중치를 담은 그래프 | [13](lessons/13-customize-deploy.md) |
| 연산 융합 | operator fusion | matmul + add + relu를 커널 하나로, 메모리 왕복 감소 | [13](lessons/13-customize-deploy.md) |
| 양자화 | quantization | FP32 가중치를 int8·int4 정수 + 스케일로 | [13](lessons/13-customize-deploy.md) |
| ML 컴파일 | ML compilation | TVM·MLC: 그래프 → 루프 IR → 변환 → C/CUDA 생성 | [13](lessons/13-customize-deploy.md) |
