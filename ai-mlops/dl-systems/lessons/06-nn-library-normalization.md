# 06. NN 라이브러리 추상화, 정규화와 규제

[← 05 MLP·최적화·초기화](05-mlp-optimization-init.md) · [학습 순서](../learning-path.md) · [다음: 07 하드웨어 가속 →](07-hardware-acceleration.md)

[용어 사전](../glossary.md#06-nn-라이브러리와-정규화) · 원 강의 [Lecture 7 - Neural Network Library Abstractions](https://www.youtube.com/watch?v=fzKNkS_5E6U) (60분, Tianqi) · [Lecture 8 - NN Library Implementation](https://www.youtube.com/watch?v=uB81vGRrH0c) (56분, Tianqi) · [Lecture 9 - Normalization and Regularization](https://www.youtube.com/watch?v=ky7qiKyZmnE) (79분, Kolter)

신경망에 층을 하나 더할 때마다 학습 코드까지 고쳐야 할까요? `Module`은 각 층의 계산을 정의하고 학습할 값을 모읍니다. `Optimizer`는 이 값들을 기울기에 따라 바꿉니다. 두 역할을 나누고 정규화와 드롭아웃을 추가해 봅니다.

이 강의를 마치면:

- Caffe(Layer), TensorFlow 1(선언형 그래프), PyTorch(명령형)의 추상화 차이와 장단점을 표로 말합니다.
- Module·Parameter·Optimizer가 각각 무엇을 책임지는지 설명하고 직접 작은 모듈을 만듭니다.
- LayerNorm과 BatchNorm의 정규화 축 차이, BatchNorm의 train/eval 함정, dropout을 "확률적 근사"로 보는 관점을 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Module | 레고 블록 | 입력에서 출력을 계산하는 방법을 정의하고 학습할 파라미터 목록을 제공합니다. |
| Parameter | "학습 대상" 스티커 | Tensor 하위 클래스. `parameters()`가 재귀로 찾아내는 표시 |
| Optimizer | 정비공 | 파라미터 목록을 받아 갱신 규칙 적용, 모멘텀 같은 보조 상태 보관 |
| LayerNorm | 학생마다 자기 평균으로 점수 보정 | 샘플(행)마다 특징 축 평균 0·분산 1 |
| BatchNorm | 과목마다 반 평균으로 점수 보정 | 특징(열)마다 배치 축 평균 0·분산 1. 평가 때는 이동 평균 |
| weight decay | 가중치에 매 스텝 세금 | W ← (1 − αλ)W − α∇ℓ. 손실에 (λ/2)‖W‖² 더한 것과 같음 |
| dropout | 일부 팀원 무작위 결근 | 학습 때 활성값을 확률 p로 0, 나머지는 1/(1−p)배 |

## 2. 구조: 세 세대의 추상화

**그림 6-1. 논리 구조: 세 세대의 추상화**

```mermaid
flowchart TB
    subgraph C["Caffe (1세대)"]
        L["Layer.forward<br/>(bottom→top)<br/>Layer.backward<br/>(top_grad→bottom_grad)"]
    end
    subgraph TF["TensorFlow 1.0 (선언형)"]
        G["그래프 먼저 선언<br/>v1=placeholder, v4=v2*v3"]
        S["sess.run(v4, feed_dict)"]
        G --> S
    end
    subgraph PT["PyTorch·needle (명령형, define-by-run)"]
        T["Tensor 연산 = 그래프 생성 + 즉시 계산<br/>if v4.numpy() > 0.5: 파이썬 제어 흐름"]
        M["nn.Module = 순방향만"]
        M --> T
    end
```

**물리 구조: 해당 없음** — 이 강의는 Module·Parameter 같은 코드 추상화를 다룹니다. 메모리·장치 배치는 [05강](05-mlp-optimization-init.md)(파라미터당 버퍼)에서 다룹니다.

## 3. 동작 흐름: `model.parameters()`와 학습 루프

**그림 6-2. 동작 흐름: `model.parameters()`와 학습 루프**

```mermaid
sequenceDiagram
    autonumber
    participant M as Sequential
    participant R as Residual
    participant Li as Linear
    participant O as Optimizer
    O->>M: parameters()
    M->>M: __dict__를 재귀로 훑기
    M->>R: Module이면 v.parameters()
    R->>Li: Module이면 v.parameters()
    Li-->>O: [weight, bias] (Parameter면 [v])
    loop 매 스텝
        O->>O: reset_grad()
        Note over M: loss = loss_fn(model(x), y)#59; loss.backward()
        O->>Li: p.cached_data ← p − lr·u (그래프 밖, 제자리)
    end
```

## 4. 기능 한눈에

**프레임워크 추상화 (Tianqi, 7강)**

| | Caffe | TensorFlow 1.0 | PyTorch·needle |
| --- | --- | --- | --- |
| 핵심 | Layer = forward + backward 묶음 | 계산 그래프 선언 후 세션 실행 | 연산하며 그래프 생성(Chainer가 개척) |
| 장점 | 단순, 한때 DL 워크로드 약 80% | 전체 그래프 최적화, 원격·분산 실행 | 디버깅(print), 동적 구조(stochastic depth, 가변 길이 NLP) |
| 단점 | 새 층마다 기울기도 직접 정의 | if·loop은 특수 노드, print 디버깅 불가 | 최적화 기회 적음 → JIT·배포용 그래프로 보완 |

핵심 정리: Caffe는 "기울기 계산"과 "모듈 합성"이 한 덩어리였습니다. needle·PyTorch는 **자동미분(Tensor 그래프)** 과 **합성(nn.Module 순방향)** 을 두 층으로 나눠, 모듈을 만들 때 기울기를 생각하지 않아도 됩니다. 이 모듈성 덕분에 "ResNet 백본 + 탐지 손실"처럼 부품만 바꿔 끼우는 실험 비용이 낮아졌습니다.

**구현 함정 (Tianqi, 8강)**

| 함정 | 해결 |
| --- | --- |
| `w = w − lr·g`로 갱신 → 그래프 사슬, 메모리 증가 | `w.data = w.data − lr·g.data`(제자리, 그래프 밖). 04강 `dls leak` |
| naive softmax: [100, 100, 101]이면 exp 오버플로 → NaN | exp(x − max x). logsumexp도 같은 원리 |
| 초기화 분산 | Var(out) = n·E[x²]·σ², ReLU 출력이면 E[x²] = Var/2 → σ² = 2/n. 균등분포면 균등분포 분산식(b = √(6/n)) |

**정규화·규제 (Kolter, 9강)**

| 기법 | 식 | 주의 |
| --- | --- | --- |
| LayerNorm | z = (ẑ − E[ẑ]) / √(Var[ẑ] + ε), 행마다 | 트랜스포머 표준. 일반 MLP에선 샘플 간 크기 차이(유용한 특징일 수도)를 지워 학습이 어려워지기도 |
| BatchNorm | 같은 식, 열마다 | 예측이 같은 배치의 다른 샘플에 의존 → 평가 땐 이동 평균 μ̂ ← (1−m)μ̂ + m·E[ẑ]. **PyTorch는 train 모드면 학습 안 해도 running 통계를 갱신**(흔한 버그) |
| weight decay | min Σℓ + (λ/2)Σ‖W‖² | 관례상 옵티마이저 옵션. Adam·모멘텀에선 규제항 포함 기울기를 그 옵티마이저에 넣기(needle-mini 방식). Kolter는 종종 생략 |
| dropout | 학습 때 p로 0, 나머지 /(1−p) | "결측에 강건"보다 **활성값 합의 확률적 근사**(SGD가 데이터 합을 미니배치로 근사하듯)로 보라 |

Kolter가 보여 준 놀라운 관찰: 학습 후 층별 가중치 노름 그래프가 초기화 때와 거의 구분되지 않습니다. 가중치는 생각보다 조금만 움직이므로 초기화 효과가 끝까지 남고, 그래서 "주어진 초기화에서 SGD로 도달 가능한 망만 탐색한다"는 것 자체가 **암묵적 규제**입니다.

BatchNorm의 세 번의 삶: (1) 원 논문 "internal covariate shift 감소" (2) Rahimi의 NeurIPS 2017 "연금술" 비판과 2018년 "최적화 지형을 매끄럽게" 논문, Kolter 제자의 반론 (3) 최근 **분포 이동 적응**: 테스트 때 배치 통계를 그대로 쓰면(TENT 논문의 기준선) 손상된 ImageNet에서 오류가 크게 줄어듦.

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　학습 모드와 평가 모드 → 정규화와 규제 적용 뒤의 출력

1. **Skydive에 요청** “이 실습에서 ‘학습 모드와 평가 모드’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 6-1. 모듈 직접 만들기’입니다.
3. **결과 확인** **정규화와 규제 적용 뒤의 출력**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** Caffe에서 Residual 층을 새로 만들 때와 needle에서 만들 때 작성해야 하는 코드의 차이는?

실행기 계획 · 출력 대조 3 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-mlops/dl-systems/labs/env.sh
```

### LAB 6-1. 모듈 직접 만들기

강의 노트북의 `ScaleAdd`와 두 경로를 더하는 `MultiPathScaleAdd`(잔차 모듈 만드는 법과 같음)를 needle-mini로 만듭니다.

```bash
python3 - <<'EOF'
import sys; sys.path.insert(0, "ai-mlops/dl-systems/labs")
import numpy as np, needle as ndl
from needle import nn
class ScaleAdd(nn.Module):
    def __init__(self):
        super().__init__()
        self.s = nn.Parameter(np.array([1.0])); self.b = nn.Parameter(np.array([0.0]))
    def forward(self, x): return x * self.s + self.b
class MultiPath(nn.Module):
    def __init__(self):
        super().__init__(); self.path0 = ScaleAdd(); self.path1 = ScaleAdd()
    def forward(self, x): return self.path0(x) + self.path1(x)
m = MultiPath()
print("parameters() 재귀 수집:", len(m.parameters()), "개")
x = ndl.Tensor([2.0], requires_grad=False)
loss = ((m(x) - 2.0) ** 2).sum()   # L2 손실, 라벨 2
loss.backward()
print("출력", float(m(x).numpy()[0]), "| 손실", float(loss.numpy()), "| ∂L/∂s0 =", float(m.path0.s.grad.numpy()[0]))
EOF
```

예상 출력:

<!-- lab: expect -->
```text
parameters() 재귀 수집: 4 개
출력 4.0 | 손실 4.0 | ∂L/∂s0 = 8.0
```

∂L/∂s₀ = 2(출력 − 2)·x = 2·2·2 = 8.

### LAB 6-2. 정규화 층의 효과: 30층 망

05강의 초기화 실험을 실제 needle 모듈로 다시 하고, 층마다 LayerNorm을 넣었을 때와 비교합니다.

```bash
dls norm
```

예상 출력:

<!-- lab: expect -->
```text
폭 100, 깊이 30. 마지막 층 활성값 노름 / 첫 층 가중치 기울기 노름
초기화                         정규화 없음                 LayerNorm
1/n           3.38e-04 /  4.78e-05      7.24e+00 /  9.50e-01
2/n           1.23e+01 /  2.52e+00      7.17e+00 /  1.31e+00
3/n           3.81e+03 /  5.96e+02      6.68e+00 /  2.46e-01
→ 정규화가 없으면 상수배 차이가 깊이만큼 거듭제곱됩니다. LayerNorm은 층마다 크기를 다시 맞춰 초기화와 무관하게 비슷해집니다.
```

정규화가 없으면 활성값이 10⁻⁴ ~ 10³으로 7자리 벌어지지만, LayerNorm이 있으면 셋 다 약 7로 같습니다(LayerNorm 출력은 평균 0·분산 1이라 ReLU 후 노름이 √(100/2) ≈ 7 근처). 기울기는 여전히 조금 들쭉날쭉한데, Kolter도 같은 관찰을 했습니다.

### LAB 6-3. train과 eval이 다른 모듈

```bash
dls modes
```

예상 출력:

<!-- lab: expect -->
```text
BatchNorm train: 배치 평균 -0.000, 표준편차 1.000  (배치 통계로 정규화)
BatchNorm eval : 평균 +2.286, 표준편차 1.495  (이동 평균이 1스텝만 쌓여 아직 0·1 근처 → 입력 분포가 거의 그대로 나옴)
Dropout train : [2.0, 0.0, 0.0, 0.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0]
Dropout eval  : [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
```

입력은 평균 3, 표준편차 2입니다. eval에서 BatchNorm은 running_mean(0.1×3 ≈ 0.3)·running_var만 쓰므로 거의 정규화가 안 됩니다. `model.eval()`을 잊거나, 반대로 평가 중 train 모드로 두면 결과가 이렇게 달라집니다.

### LAB 6-4. 전체 조합으로 나선 분류

Residual 블록 2개 + 정규화 + dropout + 옵티마이저를 바꿔 가며 학습합니다.

```bash
dls mlp --epochs 10
dls mlp --epochs 10 --norm batch --opt sgd --wd 1e-4
```

나선은 쉬운 문제라 조합 대부분이 eval 정확도 0.99 이상에 도달합니다. Kolter의 결론처럼 "서로 매우 다른 기법이 비슷한 성능에 도달하는 경우가 많으니" 하나씩 탐욕적으로 조정하고, 그리드 서치(조합 폭발)는 피합니다.

## 6. 제약사항

| 대상 | 제약 | 결과·대응 |
| --- | --- | --- |
| 명령형 프레임워크 | 즉시 실행이라 융합·불필요 계산 제거 어려움 | 배포는 선언형 그래프(ONNX 등), JIT. 13강 |
| BatchNorm | 작은 배치·배치 간 분포 차이에 취약, 샘플 간 의존 | LayerNorm(시퀀스·트랜스포머), GroupNorm |
| LayerNorm | 샘플 간 상대 크기 정보 소실 | MLP에선 오히려 손해일 수 있음 |
| weight decay | 정규화 층과 함께면 가중치 크기가 복잡도의 좋은 지표가 아님 | 효과를 실험으로 확인 |
| 하이퍼파라미터 | 옵티마이저·학습률·초기화·정규화·dropout·스케줄이 상호작용 | 그리드 서치 금지, 경험 기반 탐욕적 조정 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| 평가 정확도만 이상하게 낮음 | eval 모드 미전환(BatchNorm·dropout) | 평가 전 `model.eval()`, 학습 재개 시 `model.train()` |
| 학습 안 했는데 BatchNorm 통계가 바뀜 | train 모드에서 순방향만 해도 running 통계 갱신 | 통계 계산용이 아니면 eval 모드 |
| 옵티마이저가 일부 가중치를 안 바꿈 | 파라미터를 리스트·딕셔너리 밖 속성에 둠 | `parameters()`가 찾는 구조(속성, list, dict, 하위 Module)에 두기 |
| softmax 손실 NaN | exp 오버플로 | logsumexp에서 최댓값 빼기(needle-mini `ops.LogSumExp`) |

## 8. 확인 문제

1. Caffe에서 Residual 층을 새로 만들 때와 needle에서 만들 때 작성해야 하는 코드의 차이는?
2. 배치 크기 1로 학습할 때 BatchNorm과 LayerNorm 중 문제가 되는 쪽은? 이유는?
3. dropout p=0.5에서 살아남은 값에 2를 곱하는 이유는?

<details><summary>정답 보기</summary>

1. Caffe는 forward와 backward(기울기)를 모두 작성. needle은 forward만 작성하면 Tensor 연산의 gradient가 자동으로 처리.
2. BatchNorm. 배치 축 분산이 0이라 정규화가 의미 없음(출력이 bias로 고정). LayerNorm은 샘플 안에서 정규화하므로 무관.
3. 기댓값 유지. E[출력] = 0.5·0 + 0.5·2x = x. 평가 때 아무것도 안 해도 크기가 같음.

</details>
