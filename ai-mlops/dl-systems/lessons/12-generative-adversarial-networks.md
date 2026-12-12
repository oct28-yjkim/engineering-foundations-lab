# 12. 생성 모델(GAN): 분포를 맞추는 손실 모듈

[← 11 대규모 모델 학습](11-large-scale-training.md) · [학습 순서](../learning-path.md) · [다음: 13 사전학습 모델 맞춤과 배포 →](13-customize-deploy.md)

[용어 사전](../glossary.md#12-생성-모델gan) · 원 강의 [Lecture 20 - Generative Adversarial Networks](https://www.youtube.com/watch?v=iIx_8_pxzhs) · [Lecture 21 - GAN Implementation](https://www.youtube.com/watch?v=DmBw8SEeAc0), 모두 Tianqi Chen

새로 만든 이미지에는 비교할 정답 사진이 없습니다. GAN은 **생성기**가 만든 이미지와 실제 이미지를 **판별기**가 구별하도록 학습합니다. 이어 생성기가 판별기를 더 잘 속이도록 두 모델을 번갈아 고칩니다.

이 강의를 마치면:

- GAN의 minimax 목적과 실무용 non-saturating 생성기 손실을 구분합니다.
- needle로 G·D를 번갈아 업데이트하는 루프를 쓰고, detach가 어디에 왜 들어가는지 말합니다.
- DCGAN·CycleGAN이 "레고 블록 조합"으로 어떻게 구성되는지 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 생성기 G | 위조지폐범 | 잡음 z ~ N(0, I)를 받아 샘플 G(z)를 만듦 |
| 판별기 D | 감별사 | 입력이 진짜일 확률. 진짜=1, 가짜=0으로 NLL 최소화 |
| 분포 거리 | 두 무더기가 얼마나 닮았나 | 생성한 데이터의 분포와 실제 데이터의 분포가 얼마나 다른지를 나타냅니다. |
| minimax | 술래잡기 | D는 손실 최소화, G는 그 손실 최대화 |
| non-saturating 손실 | 속이는 쪽으로 직접 밀기 | G 손실 = −log D(G(z)). 라벨 1을 넣고 G 쪽으로 역전파 |
| detach | 감별사 훈련 땐 위조범 손 묶기 | D 업데이트 때 G(z)를 상수 취급해 G에 기울기 안 보냄 |
| 모드 붕괴 | 위조범이 한 종류만 찍어 냄 | G가 분포 일부만 생성. 수렴 어려움의 대표 증상 |

## 2. 구조: 두 네트워크와 손실 두 개

**그림 12-1. 논리 구조: 두 네트워크와 손실 두 개**

```mermaid
flowchart LR
    Z["z ~ N(0, I)"] --> G["생성기 G"]
    G --> F["가짜 G(z)"]
    R["진짜 데이터 x"] --> D["판별기 D"]
    F -->|"detach, D 업데이트 때"| D
    F -->|"그대로, G 업데이트 때"| D
    D --> LD["D 손실: 진짜→1, 가짜→0 NLL"]
    D --> LG["G 손실: 가짜→1 NLL<br/>(non-saturating)"]
    LD -->|opt_D.step| D
    LG -->|"역전파가 D를 지나 G로, opt_G.step"| G
```

**물리 구조: 해당 없음** — GAN은 학습 목표의 구조라 장치 배치가 따로 정해지지 않습니다. 메모리·장치 배치는 [05강](05-mlp-optimization-init.md)(옵티마이저 두 벌의 버퍼)에서 다룹니다.

## 3. 동작 흐름: 한 반복 (21강 needle 구현)

**그림 12-2. 동작 흐름: 한 반복 (21강 needle 구현)**

```mermaid
sequenceDiagram
    autonumber
    participant G as 생성기
    participant D as 판별기
    participant L as 학습 루프
    L->>G: z 샘플 → x_fake = G(z)
    L->>D: update_D: D(x_fake.detach())→0, D(x_real)→1
    D->>D: loss_D.backward(), opt_D.step()
    Note over D,G: detach 덕분에 G의 grad는 건드리지 않음
    L->>G: update_G: loss = NLL(D(G(z)), 1)
    G->>G: loss.backward() (D를 통과해 G까지), opt_G.step()
    Note over D: D의 grad도 쌓이지만 opt_D가 다음 reset 때 지움
```

21강의 모듈화: `GANLoss(model_D, opt_D).forward(x_fake, x_real)`가 안에서 D를 한 스텝 업데이트(detach)한 뒤 `loss_D(D(x_fake), ones)`를 돌려줍니다. 그러면 바깥 루프는 `reset_grad → loss = gan_loss(G(z), batch) → backward → opt_G.step`으로 지도학습과 똑같아집니다. D 업데이트가 손실 안에 "숨은" 셈입니다.

## 4. 기능 한눈에

**20강 개념**

| 항목 | 내용 |
| --- | --- |
| 지도학습과 차이 | 지도학습은 샘플 하나로 품질 측정 가능. 생성은 집합 대 집합 비교, 라벨 불필요 |
| 거리 후보 | 평균·분산 일치, 클러스터 중심 등. 미분 가능해야 함 |
| 핵심 아이디어 | 진짜/가짜를 가리는 완벽한 판별기가 있다면 G는 그걸 속이게 학습. 없으니 D도 학습 |
| 직관 | D가 "고양이 귀가 이상하다" 같은 미세한 결함을 계속 찾고 G가 따라잡음. 적대적 예제처럼 사람 눈에 안 보이는 차이도 잡음 |
| 단점 | minimax라 수렴이 어렵고 튜닝이 많이 필요. 이후 diffusion 모델이 앞섬 |

**레고 조합 (20강)**

| 모델 | 구성 |
| --- | --- |
| DCGAN | G: z(128) → Conv2dTranspose(= dilation + 합성곱)로 해상도를 키움. D: 일반 CNN |
| CycleGAN (Jun-Yan Zhu) | 짝 없는 변환(여름↔겨울, 말↔얼룩말, 사진↔모네). G: X→Y, F: Y→X, GAN 손실 2개 + cycle consistency L1 ‖F(G(x))−x‖ 양방향 = 목적 4개 |
| 짝 있는 변환 | 스케치↔사진처럼 쌍이 있으면 그냥 지도학습 |

21강 실습은 2D 가우시안(randn @ A + μ)을 Linear(2, 2) 생성기로 흉내 냅니다. 학습 후 G의 AᵀA와 μ는 진짜와 거의 같지만 A 자체는 다릅니다(같은 공분산을 주는 A가 여럿).

## 5. LAB (복사해 실행)

```bash
source ai-mlops/dl-systems/labs/env.sh
```

### LAB 12-1. 1차원 GAN: N(3, 0.5) 흉내 내기

G: 잡음 2차원 → 16 → 1, D: 1 → 32 → 32 → 2(tanh). D 학습률은 G의 2배, Adam, 배치 128.

```bash
dls gan
```

예상 출력:

<!-- lab: expect -->
```text
step   600  D loss 0.633  G loss 0.849  생성 평균 3.22 표준편차 1.00  (목표 3.00 / 0.50)
step  1200  D loss 0.685  G loss 0.694  생성 평균 3.07 표준편차 0.47  (목표 3.00 / 0.50)
step  1800  D loss 0.679  G loss 0.702  생성 평균 3.33 표준편차 0.55  (목표 3.00 / 0.50)
step  2400  D loss 0.681  G loss 0.717  생성 평균 3.07 표준편차 0.44  (목표 3.00 / 0.50)
step  3000  D loss 0.704  G loss 0.677  생성 평균 3.48 표준편차 0.40  (목표 3.00 / 0.50)
```

- G는 진짜 데이터를 한 번도 보지 않고 D의 기울기만으로 평균 3 근처, 표준편차 0.5 근처에 도달합니다.
- D 손실이 ln 2 ≈ 0.693 근처에 머뭅니다. 진짜와 가짜를 50:50으로밖에 못 가린다는 뜻으로, GAN의 이론적 평형점입니다.
- 하지만 값이 **진동**합니다(평균 3.07 → 3.33 → 3.07 → 3.48). 지도학습처럼 손실이 내려가며 수렴하지 않습니다. minimax의 전형적인 모습이고, "어느 step의 G를 쓸지"도 따로 골라야 합니다.

### LAB 12-2. 원래 minimax 식으로 G를 학습하면

G 손실을 log(1 − D(G(z))) 최소화(= 가짜 라벨 0의 NLL을 최대화)로 바꿉니다.

```bash
dls gan --saturating 1
```

예상 출력:

<!-- lab: expect -->
```text
step   600  D loss 0.609  G loss -0.714  생성 평균 3.50 표준편차 1.23  (목표 3.00 / 0.50)
step  1200  D loss 0.720  G loss -0.706  생성 평균 3.35 표준편차 0.47  (목표 3.00 / 0.50)
step  1800  D loss 0.696  G loss -0.696  생성 평균 2.87 표준편차 0.32  (목표 3.00 / 0.50)
step  2400  D loss 0.688  G loss -0.686  생성 평균 3.26 표준편차 0.35  (목표 3.00 / 0.50)
step  3000  D loss 0.690  G loss -0.691  생성 평균 2.29 표준편차 0.32  (목표 3.00 / 0.50)
```

- 이 실행에서는 평균이 2.29까지 흔들리고 표준편차가 0.32로 좁아졌습니다(분포를 덜 덮는 쪽, 모드 붕괴의 약한 형태).
- 이론적 이유: D가 가짜를 확신하면(D(G(z)) ≈ 0) log(1 − D)의 기울기가 거의 0이라 G가 배우지 못합니다(포화). −log D(G(z))는 바로 그때 기울기가 큽니다. 1차원 작은 문제라 차이가 극적이지는 않지만 non-saturating 쪽이 더 안정적이었습니다.

## 6. 제약사항

| 대상 | 제약 | 결과·대응 |
| --- | --- | --- |
| 수렴 | minimax라 손실이 수렴 지표가 아님 | 샘플 품질 지표(FID 등)로 체크포인트 선택 |
| 균형 | D가 너무 강하면 G 기울기 소멸, 너무 약하면 신호 없음 | 학습률 비율, 업데이트 횟수 비율 조정 |
| 모드 붕괴 | G가 분포 일부만 생성 | 배치 통계 활용, 손실 변형, 다른 생성 모델(diffusion) |
| 평가 | 정답 라벨이 없음 | 분포 거리를 별도 측정 |
| needle-mini LAB | 1차원 가우시안, CPU | 이미지 GAN은 같은 루프에 Conv·ConvTranspose를 끼우면 됨 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| D 업데이트 후 G 가중치가 바뀜 | x_fake를 detach하지 않음(같은 옵티마이저이거나 grad 공유) | `G(z).detach()`, 옵티마이저 분리 |
| D 손실이 0으로, G가 정체 | D가 완승, 포화 | non-saturating 손실, D 학습률↓ |
| 생성 샘플이 한 점에 몰림 | 모드 붕괴 | 학습률·배치 조정, 손실 변형 |
| 손실은 안정인데 샘플이 나쁨 | 손실이 품질 지표가 아님 | 샘플을 직접 보거나 분포 통계 비교 |

## 8. 확인 문제

1. D 손실이 계속 0.693 근처라는 것은 무엇을 뜻하나요?
2. D 업데이트에서 detach를 빼면 무엇이 낭비되고, 옵티마이저가 하나라면 무엇이 잘못되나요?
3. CycleGAN의 목적 함수 4개를 말하세요.

<details><summary>정답 보기</summary>

1. 진짜·가짜를 반반으로 예측(ln 2) = D가 둘을 못 가림. 이론상 G가 진짜 분포에 도달한 평형점입니다(실무에서는 진동하며 머묾).
2. G까지 역전파하는 계산과 메모리가 낭비됩니다. 옵티마이저가 하나면 D 손실의 기울기로 G가 업데이트되어 G가 "D에게 가짜로 잘 보이도록" 반대로 학습됩니다.
3. X→Y GAN 손실, Y→X GAN 손실, ‖F(G(x)) − x‖₁, ‖G(F(y)) − y‖₁.

</details>
