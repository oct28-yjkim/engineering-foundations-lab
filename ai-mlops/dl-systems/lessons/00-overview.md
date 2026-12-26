# 00. 개요: 딥러닝 프레임워크를 직접 만든다는 것

[학습 순서](../learning-path.md) · [다음: 01 ML 복습과 소프트맥스 회귀 →](01-ml-refresher.md)

[용어 사전](../glossary.md#00-개요) · 원 강의 [Lecture 1 - Introduction](https://www.youtube.com/watch?v=ftP5HeOvsI0) (57분, Zico Kolter·Tianqi Chen)

1, 2, 3을 각각 제곱하고 1씩 더하면 2, 5, 10이 됩니다. 합계는 17입니다. 여기까지는 계산기로 충분합니다. 그런데 **17을 조금 줄이고 싶다면 처음의 세 숫자 중 어느 것을 살짝 줄이는 게 가장 효과적일까요?**

1을 0.1 줄이면 제곱한 값은 1에서 0.81로 줄어듭니다. 3을 똑같이 0.1 줄이면 9에서 8.41로, 훨씬 더 많이 줄어들죠. 입력을 아주 조금 바꿀 때 결과가 얼마나 민감하게 반응하는지를 나타내는 값이 **기울기**입니다.

딥러닝 라이브러리는 계산한 순서를 기억했다가 거꾸로 따라가며 이 기울기를 구합니다. 이 과정을 **자동미분**이라고 합니다. 첫 실습에서는 NumPy로 만든 작은 라이브러리 `needle-mini`에 위 계산을 맡기고 `backward()` 한 줄로 세 숫자의 기울기를 한꺼번에 구해 봅니다.

이 강의를 마치면:

- 딥러닝 시스템을 배워야 하는 이유 세 가지를 말합니다.
- needle(원 과제)과 이 코스의 needle-mini가 어떤 층으로 이루어지는지 그림으로 설명합니다.
- LAB 환경을 켜고 첫 명령과 기울기 검사 스크립트를 실행합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 딥러닝 시스템 | 자동차 엔진 | 신경망을 만들고 학습시키고 실행하는 데 쓰는 소프트웨어. PyTorch, TensorFlow, JAX 등이 있습니다. |
| needle | 교육용 조립 키트 | CMU 10-414 과제에서 학생이 직접 만드는 PyTorch 비슷한 라이브러리(NEcessary Elements of Deep LEarning) |
| needle-mini | 이 코스의 축소판 키트 | 이 저장소의 `labs/needle/`. numpy만 써서 약 1,100줄 |
| 자동미분 | 계산 과정을 녹화해 거꾸로 재생 | 계산 그래프를 기록했다가 역순으로 기울기를 구하는 기법 |
| 경사하강 | 안개 속에서 발밑 경사만 보고 내려가기 | θ ← θ − α∇f(θ). 딥러닝 학습의 99%를 움직이는 한 줄 |
| 하드웨어 가속 | 고속도로 | 같은 계산을 CPU 벡터 명령·GPU 수천 개 코어로 빠르게 |

## 2. 구조: 라이브러리의 층

**그림 0-1. 논리 구조: 라이브러리의 층**

```mermaid
flowchart TB
    subgraph User["사용자 코드"]
        T["학습 루프<br/>reset_grad → forward → loss → backward → step"]
    end
    subgraph NN["nn · optim · data (06강)"]
        M["Module: Linear, Conv, LSTM, Attention"]
        O["Optimizer: SGD, Adam"]
        D["DataLoader"]
    end
    subgraph AG["autograd (03·04강)"]
        TS["Tensor: cached_data, op, inputs, grad"]
        OP["Op: compute + gradient"]
    end
    subgraph ARR["배열 백엔드 (07강)"]
        NP["numpy (이 코스 기본)"]
        ND["NDArray: shape, strides, offset<br/>CPU·CUDA 커널(원 과제 HW3)"]
    end
    T --> M & O & D
    M --> TS
    O --> TS
    TS --> OP --> NP
    OP -.원 과제.-> ND
```

**그림 0-2. 물리 구조: Tensor와 NDArray가 놓이는 메모리**

```mermaid
flowchart TB
    subgraph HOST["CPU 메모리 (Python 프로세스)"]
        T["Tensor 객체<br/>op · inputs · cached_data"]
        G["계산 그래프<br/>Tensor끼리의 참조"]
        ND["NDArray 객체<br/>shape · strides · offset · handle"]
        CA[("CPU 백엔드 버퍼<br/>AlignedArray")]
    end
    subgraph DEV["GPU 메모리"]
        GA[("CUDA 백엔드 버퍼<br/>cudaMalloc")]
    end
    T --> G
    T --> ND
    ND -- "device=cpu" --> CA
    ND -- "device=cuda" --> GA
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class T,G,ND proc
    class CA,GA store
```

원 과제(HW0~HW4)와 이 코스의 대응은 이렇습니다.

| 원 과제 | 내용 | 이 코스 |
| --- | --- | --- |
| HW0 | 소프트맥스 회귀, 손 역전파, C++ 백엔드 | 01·02강 `dls softmax`, `dls backprop` |
| HW1 | 자동미분(Value·Tensor·Op, 역방향 모드) | 03·04강, `needle/autograd.py`, `needle/ops.py` |
| HW2 | nn 모듈, 옵티마이저, 데이터 로더 | 05·06강, `needle/nn.py`, `needle/optim.py` |
| HW3 | NDArray(strides), CPU·CUDA 백엔드 | 07강, `needle/ndarray.py`(파이썬 축소판), `dls matmul` |
| HW4 | CNN, RNN·LSTM, 트랜스포머 | 08~10강, `nn.Conv`, `nn.LSTMCell`, `nn.SelfAttention` |

## 3. 동작 흐름: 학습 한 스텝

**그림 0-3. 동작 흐름: 학습 한 스텝**

```mermaid
sequenceDiagram
    autonumber
    participant U as 학습 루프
    participant M as Module
    participant G as 계산 그래프
    participant O as Optimizer
    U->>O: reset_grad() (지난 기울기 지우기)
    U->>M: model(x)
    M->>G: 연산마다 Tensor 노드 생성 + numpy로 즉시 계산(eager)
    U->>G: loss.backward()
    G->>G: 역위상 순서로 adjoint 계산, 잎(파라미터)에 grad 저장
    U->>O: step()
    O->>M: w.data = w.data − lr·g (그래프 밖에서 제자리 갱신)
```

## 4. 기능 한눈에: 왜 배우나

Kolter가 1강에서 든 이유는 세 가지입니다.

| 이유 | 설명 | 강의 속 근거 |
| --- | --- | --- |
| 1. 시스템을 만들려면 | 프레임워크 판도는 아직 유동적(JAX의 등장) | Torch(Lua) → TensorFlow·PyTorch → JAX |
| 2. 내부를 알면 더 잘 쓴다 | 가장 강조한 이유. 메모리 누수, 느린 코드, 이상한 기울기를 스스로 진단 | Kolter가 PyTorch CUDA 커널의 stride 가정 버그를 찾은 일화 |
| 3. 재미 | 핵심 알고리즘은 단순. 2,000줄 미만으로 GPU·CNN·RNN·트랜스포머가 되는 라이브러리 가능 | Tianqi가 2012년에 ImageNet CNN GPU 구현에 44,000줄·6개월, 지금은 약 100줄 |

Kolter의 관찰: Google Trends에서 딥러닝 관심이 급증한 시점은 AlexNet(2012)보다 Keras·TensorFlow·PyTorch가 나온 2015~16년과 겹칩니다. "쓰기 쉬운 자동미분 라이브러리"가 확산의 가장 큰 동력이었다는 주장입니다.

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　프레임워크의 연산 단계 → 입력에서 출력까지 만들어진 중간값

1. **Skydive에 요청** “이 실습에서 ‘프레임워크의 연산 단계’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 0-1. needle-mini 첫 텐서’입니다.
3. **결과 확인** **입력에서 출력까지 만들어진 중간값**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** needle-mini의 네 층(사용자 코드, nn, autograd, 배열 백엔드) 중 "기울기를 어떻게 구하는지"를 아는 층은?

실행기 계획 · 출력 대조 2 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

준비물은 `python3`와 `numpy`뿐입니다. GPU, 인터넷 다운로드, API 키가 필요 없고 **비용은 0원**입니다. 저장소 루트에서 실행합니다.

```bash
source ai-mlops/dl-systems/labs/env.sh
python3 -c "import numpy; print('numpy', numpy.__version__)"
dls list
```

`dls list`가 강의 번호별 명령 25개를 보여 주면 준비 끝입니다.

### LAB 0-1. needle-mini 첫 텐서

```bash
python3 - <<'EOF'
import sys; sys.path.insert(0, "ai-mlops/dl-systems/labs")
import needle as ndl
x = ndl.Tensor([1.0, 2.0, 3.0])
y = (x * x + 1).sum()
print("y =", y.numpy(), "| y.op =", type(y.op).__name__, "| 입력 수 =", len(y.inputs))
y.backward()
print("dy/dx =", x.grad.numpy(), "(식: 2x)")
EOF
```

예상 출력:

<!-- lab: expect -->
```text
y = 17.0 | y.op = Summation | 입력 수 = 1
dy/dx = [2. 4. 6.] (식: 2x)
```

출력의 마지막 숫자 6은 입력 3을 아주 조금 바꾸면 결과가 그 변화량의 약 여섯 배만큼 바뀐다는 뜻입니다. 처음에 0.1을 줄였을 때 실제로는 0.59만큼 줄었죠. 변화량을 더 작게 할수록 이 비율은 6에 가까워집니다. 다음 검사는 이 원리를 다른 연산에도 적용합니다.

### LAB 0-2. 모든 연산의 기울기 검사

needle-mini의 연산·모듈 20개를 float64 중앙 차분과 비교합니다(04강에서 원리를 다룹니다).

```bash
python3 ai-mlops/dl-systems/labs/gradcheck.py | tail -4
```

예상 출력:

<!-- lab: expect -->
```text
OK   LSTMCell               최대 오차 1.3e-10
OK   SelfAttention causal   최대 오차 6.4e-10
OK   log                    최대 오차 1.1e-10
통과 20/20
```

## 6. 제약사항

| 대상 | 제약 | 결과·대응 |
| --- | --- | --- |
| needle-mini 백엔드 | numpy만 사용, GPU 없음 | 속도는 PyTorch보다 훨씬 느림. 데이터는 작은 합성 데이터(나선, 막대 이미지, 비트열) |
| NDArray | 파이썬 축소판, 연산은 numpy가 수행 | strides·compact 개념 확인용. 원 과제의 C++·CUDA 커널은 07강 설명과 원 과제 저장소로 |
| 원 과제 자동채점 | CMU 수강생·공개 과정 등록자용 | 이 코스는 채점 대신 `gradcheck.py`와 LAB 출력으로 확인 |
| 강의 영상 | 2022년 공개판(dlsyscourse.org) | 22강(사전학습 모델 맞춤)은 영상 없이 슬라이드만 공개 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| `dls: command not found` | env.sh를 source하지 않음 | `source ai-mlops/dl-systems/labs/env.sh` |
| `numpy가 필요합니다` | numpy 미설치 | Ubuntu 24.04: `sudo apt-get install -y python3-numpy`, AL2023: `python3 -m pip install --user numpy==2.5.3` |
| `ModuleNotFoundError: needle` | 저장소 루트가 아닌 곳에서 실행 | 저장소 루트로 이동하거나 `sys.path`에 labs 경로 추가 |

## 8. 확인 문제

1. needle-mini의 네 층(사용자 코드, nn, autograd, 배열 백엔드) 중 "기울기를 어떻게 구하는지"를 아는 층은?
2. 학습 한 스텝에서 `reset_grad()`를 빼먹으면 무슨 일이 생길까요?
3. Kolter가 꼽은 "딥러닝 확산의 가장 큰 동력"은 무엇이었나요?

<details><summary>정답 보기</summary>

1. autograd. Op마다 `gradient`를 정의하고 Tensor 그래프를 역순으로 돕니다. nn 모듈은 순방향만 정의합니다.
2. 이 코스의 needle-mini는 backward 때 grad를 새로 대입하므로 값이 누적되지는 않지만, PyTorch는 `.grad`에 더하기 때문에 이전 스텝 기울기가 쌓입니다. 습관적으로 매 스텝 지웁니다.
3. 쓰기 쉬운 자동미분 라이브러리(TensorFlow·PyTorch·Keras)의 등장.

</details>
