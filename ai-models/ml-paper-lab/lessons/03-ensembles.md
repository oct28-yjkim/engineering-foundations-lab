# 03. 트리와 앙상블 딥다이브 — 분할 기준, 배깅, 부스팅

[← 02 지도학습](02-supervised.md) · [학습 순서](../learning-path.md) · [다음: 04 표현 학습 →](04-representation.md)

[용어 사전](../glossary.md#03-트리와-앙상블) · 논문 [ML05 의사 결정 트리](../papers.md#ml05--decision-trees) · [ML06 랜덤 포레스트](../papers.md#ml06--random-forests) · [ML07 그래디언트 부스팅](../papers.md#ml07--gradient-boosting)

의사 결정 트리는 데이터를 어떤 조건으로 나누면 같은 부류가 더 잘 모이는지 따져 질문을 고릅니다. 트리를 여러 개 만들 때는 각자 내린 예측을 합치거나, 앞선 트리가 남긴 오차를 다음 트리가 줄이도록 할 수 있습니다.

이 강의를 마치면:

- 분할 후보마다 가중 지니 불순도를 계산해 최적 분할과 동점 처리 규칙을 확인합니다.
- 부트스트랩 표본 6개 중 서로 다른 원소가 평균 4개 정도인 이유를 계산합니다.
- 트리 수를 늘려도 좋아지지 않는 경우를 실측합니다.
- 제곱 손실 부스팅을 세 단계 손으로 돌려 잔차가 줄어드는 것을 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 의사 결정 트리(decision tree) | 스무고개 | 특성 조건으로 데이터를 반복해 나누고, 마지막 칸(잎)에서 예측 |
| 스텀프(stump) | 질문 하나짜리 스무고개 | 깊이 1인 트리. 분할 한 번, 잎 두 개 |
| 잎(leaf) | 마지막 칸 | 더 나누지 않는 노드. 이 코스는 잎의 양성 비율을 확률로 씀 |
| 지니 불순도(Gini impurity) | 한 칸에 섞인 정도 | `1 − Σpₖ²`. 이진이면 `2p(1−p)`, 한 클래스만 있으면 0 |
| 가중 불순도 | 칸 크기를 반영한 섞임 | `(n_왼·G_왼 + n_오·G_오) / n`. 단순 평균은 크기가 다른 분할을 잘못 비교 |
| 정보 이득(information gain) | 질문 후 불확실성이 준 양 | 엔트로피 감소량. ID3가 쓰는 기준([ML05](../papers.md#ml05--decision-trees)) |
| 임계값 후보 | 자를 수 있는 자리 | 정렬한 서로 다른 값 사이의 가운데 |
| 앙상블(ensemble) | 여러 명에게 물어보기 | 모델 여러 개의 예측을 합침 |
| 부트스트랩(bootstrap) | 주머니에서 뽑고 다시 넣기 | 학습 세트에서 같은 크기만큼 복원 추출 |
| 배깅(bagging) | 다른 문제집으로 공부한 여러 명의 평균 | 부트스트랩 표본마다 모델을 학습하고 평균·투표 |
| OOB(out-of-bag) | 그 학생이 안 푼 문제 | 어떤 트리의 부트스트랩에 뽑히지 않은 학습 원소 |
| 랜덤 포레스트(random forest) | 각자 일부 과목만 보고 판단 | 배깅 + 분할마다 특성 일부만 후보로. 트리끼리 덜 닮게 함([ML06](../papers.md#ml06--random-forests)) |
| 부스팅(boosting) | 앞사람 오답 노트로 공부 | 이전 모델이 틀린 만큼을 다음 모델이 학습하는 순차적 덧셈 모델 |
| 그래디언트 부스팅 | 오답의 방향을 따라 고치기 | 손실의 음의 기울기(제곱 손실이면 잔차)를 다음 트리가 근사([ML07](../papers.md#ml07--gradient-boosting)) |
| 축소율(shrinkage) | 한 번에 조금만 고치기 | 부스팅 학습률. 단계 수·트리 깊이와 함께 용량을 정함 |

## 2. 구조

**그림 3-1. 논리 구조: 배깅(병렬 평균)과 부스팅(순차 보정)**

```mermaid
flowchart LR
    subgraph BAG["배깅 · 랜덤 포레스트"]
        D1[("학습 세트")] -->|"복원 추출"| B1["표본 1 → 트리 1"]
        D1 -->|"복원 추출"| B2["표본 2 → 트리 2"]
        D1 -->|"복원 추출"| BN["표본 B → 트리 B"]
        B1 -->|"확률"| AVG["평균"]
        B2 -->|"확률"| AVG
        BN -->|"확률"| AVG
    end
    subgraph BOOST["그래디언트 부스팅"]
        D2[("학습 세트")] -->|"평균값"| F0["F0"]
        F0 -->|"잔차 학습"| T1["트리 1"]
        T1 -->|"F1 = F0 + η·트리1, 남은 잔차"| T2["트리 2"]
        T2 -->|"F2 = F1 + η·트리2"| FM["최종 F"]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class B1,B2,BN,AVG,F0,T1,T2,FM proc
    class D1,D2 store
```

**물리 구조: 해당 없음** — 모든 계산이 [00강 그림 0-1](00-overview.md#2-구조)의 python3 프로세스 하나 안에서 끝납니다.

**모델을 학습하고 합치는 방법**

| 방법 | 다음 모델이 보는 것 | 합치는 방법 |
| --- | --- | --- |
| 단일 스텀프 | 학습 세트 전체 | 없음 |
| 배깅 | 부트스트랩 표본 | 잎 확률 평균 |
| 랜덤 포레스트 | 부트스트랩 + 분할마다 특성 부분집합 | 평균·투표 |
| 그래디언트 부스팅 | 현재 앙상블 손실의 음의 기울기 | 순차 덧셈(축소율 곱) |

**줄이려는 오차와 실습**

| 방법 | 줄이는 오차 | 이 코스 |
| --- | --- | --- |
| 단일 스텀프 | — | `fit_stump()` 1차원 지니 |
| 배깅 | 분산(트리끼리 오차 상관이 높으면 이득 작음) | `fit_bagging()` 스텀프 31그루 |
| 랜덤 포레스트 | 분산 + 트리 간 상관 | 직접 구현 과제 |
| 그래디언트 부스팅 | 편향 | LAB 3-6 손계산, 구현은 과제 |

## 3. 동작 흐름

### 3-1. 스텀프 한 번 학습

**그림 3-2. 동작 흐름: 지니 스텀프의 분할 선택**

```mermaid
sequenceDiagram
    autonumber
    participant S as fit_stump()
    participant C as 임계값 후보
    participant G as gini()
    S->>S: x 값을 정렬하고 중복 제거
    S->>C: 인접한 두 값의 가운데를 후보로
    loop 후보마다 (작은 값부터)
        C->>G: 왼쪽(x ≤ t)·오른쪽(x > t) 레이블
        G-->>C: 왼쪽·오른쪽 불순도
        C->>S: 가중 불순도 = (n왼·G왼 + n오·G오)/n
        S->>S: 지금까지 최소보다 "작을 때만" 교체
    end
    Note over S: 동점이면 먼저 본 작은 임계값이 남음 (재현성 규칙)
    S->>S: 잎 확률 = 각 쪽의 양성 비율
```

### 3-2. 배깅

1. 시드로 만든 난수 생성기로 학습 원소 n개를 **복원 추출**해 표본을 만듭니다. 원소 하나가 한 번도 안 뽑힐 확률은 `(1 − 1/n)ⁿ`이고 n=6이면 0.335, 서로 다른 원소의 기댓값은 `6 × (1 − 0.335) ≈ 3.99`개입니다.
2. 표본마다 스텀프를 학습합니다.
3. 예측은 스텀프들의 잎 확률을 평균합니다. 레이블 다수결과는 다른 집계입니다.
4. 부트스트랩은 **학습 세트**를 재표본합니다. 테스트 세트를 재표본해 학습하지 않습니다.

### 3-3. 제곱 손실 그래디언트 부스팅

1. `F0 = 평균(y)`로 시작합니다.
2. 잔차 `r = y − F`를 계산합니다. 제곱 손실의 음의 기울기가 잔차와 같기 때문입니다(다른 손실에서는 잔차가 아님).
3. 잔차를 가장 잘 맞추는(제곱 오차가 최소인) 스텀프를 학습합니다.
4. `F ← F + η·스텀프`로 더하고 2번으로 돌아갑니다. 학습률 η·단계 수·트리 깊이가 함께 용량을 정합니다.

## 4. 기능 한눈에

| 기능 | 함수(labs/lab.py) | 확인 명령 |
| --- | --- | --- |
| 이진 지니 불순도 | `gini(labels)` = `2p(1−p)` | `mlpy`로 `lab.gini([0,0,1,1])` |
| 1차원 지니 스텀프 | `fit_stump(xs, ys)` | `ml --lab ensembles`의 `literal_stump` |
| 스텀프 예측 | `predict_stump(model, xs)` | `observed.single_stump_heldout_metrics` |
| 부트스트랩 배깅 | `fit_bagging(xs, ys, seed, trees)` | `ml --lab ensembles --trees N` |
| 확률 평균 예측 | `predict_bagging(models, xs)` | `observed.heldout_probabilities` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　분기 기준과 여러 트리의 예측 → 단일 트리와 집계 결과의 차이

1. **Skydive에 요청** “이 실습에서 ‘분기 기준과 여러 트리의 예측’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 3-1. 손으로 푼 스텀프와 맞추기’입니다.
3. **결과 확인** **단일 트리와 집계 결과의 차이**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 부트스트랩 표본 크기를 학습 세트와 같게 해도 표본마다 다른 이유는?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-models/ml-paper-lab/labs/env.sh
```

### LAB 3-1. 손으로 푼 스텀프와 맞추기

x=`[0,1,2,3]`, y=`[0,0,1,1]`이면 1.5에서 자르면 양쪽이 순수해져 가중 지니가 0입니다.

```bash
ml --lab ensembles | mlv observed.literal_stump
```

예상 출력:

<!-- lab: expect -->
```text
observed.literal_stump = {threshold: 1.5, left_probability: 0, right_probability: 1, weighted_gini: 0}
```

### LAB 3-2. 분할 후보 전부 계산하고 동점 규칙 보기

잡음이 섞인 x=`[-3,-2,-1,1,2,3]`, y=`[0,0,1,0,1,1]`입니다.

```bash
mlpy - <<'PY'
import lab
xs, ys = [-3, -2, -1, 1, 2, 3], [0, 0, 1, 0, 1, 1]
u = sorted(set(xs))
for a, b in zip(u, u[1:]):
    t = (a + b) / 2
    L = [y for x, y in zip(xs, ys) if x <= t]
    R = [y for x, y in zip(xs, ys) if x > t]
    g = (len(L) * lab.gini(L) + len(R) * lab.gini(R)) / len(ys)
    print(f"threshold={t:<5} 왼쪽={L} 오른쪽={R} 가중 Gini={g:.4f}")
print("fit_stump 선택:", lab.fit_stump(xs, ys))
PY
```

예상 출력:

<!-- lab: expect -->
```text
threshold=-2.5  왼쪽=[0] 오른쪽=[0, 1, 0, 1, 1] 가중 Gini=0.4000
threshold=-1.5  왼쪽=[0, 0] 오른쪽=[1, 0, 1, 1] 가중 Gini=0.2500
threshold=0.0   왼쪽=[0, 0, 1] 오른쪽=[0, 1, 1] 가중 Gini=0.4444
threshold=1.5   왼쪽=[0, 0, 1, 0] 오른쪽=[1, 1] 가중 Gini=0.2500
threshold=2.5   왼쪽=[0, 0, 1, 0, 1] 오른쪽=[1] 가중 Gini=0.4000
fit_stump 선택: {'threshold': -1.5, 'left_probability': 0.0, 'right_probability': 0.75, 'weighted_gini': 0.25}
```

-1.5와 1.5가 0.25로 동점입니다. 코드는 "더 작을 때만 교체"하므로 먼저 본 -1.5가 남습니다. 동점 규칙이 바뀌면 같은 데이터에서 다른 모델이 나오므로 재현성 계약의 일부입니다.

### LAB 3-3. 부트스트랩 표본에는 중복이 있다

학습 원소 6개에서 6번 복원 추출한 표본 31개의 "서로 다른 원소 수"입니다.

```bash
ml --lab ensembles | mlv observed.trees observed.bootstrap_unique_counts
```

예상 출력:

<!-- lab: expect -->
```text
observed.trees = 31
observed.bootstrap_unique_counts = [4, 4, 5, 4, 3, 4, 4, 4, 6, 5, 4, 3, 3, 3, 3, 3, 4, 5, 4, 4, 4, 4, 3, 5, 4, 4, 6, 3, 5, 4, 4]
```

평균은 4.03개로 3-2절의 기댓값 3.99와 가깝습니다. 표본마다 약 1/3의 원소가 빠지고, 빠진 원소가 그 트리의 OOB 표본입니다.

### LAB 3-4. 배깅이 단일 스텀프보다 나쁠 수 있다

```bash
ml --lab ensembles | mlv observed.heldout_probabilities observed.bagging_heldout_metrics observed.single_stump_heldout_metrics
```

예상 출력:

<!-- lab: expect -->
```text
observed.heldout_probabilities = [0, 0.0967742, 0.709677, 0.967742]
observed.bagging_heldout_metrics = {accuracy: 1, brier: 0.0236733, positive_recall: 1}
observed.single_stump_heldout_metrics = {accuracy: 1, brier: 0, positive_recall: 1}
```

학습 데이터가 0에서 깨끗하게 나뉘므로 단일 스텀프가 이미 최선입니다. 일부 부트스트랩 표본은 경계 근처 원소가 빠져 임계값이 어긋나고, 그 트리들이 평균 확률을 0이나 1에서 끌어당겨 Brier 점수가 나빠집니다. 배깅은 **분산이 큰 모델**(깊은 트리)에서 이득이 큽니다.

### LAB 3-5. 트리 수만 바꾸기

```bash
for t in 1 5 31 101; do printf 'trees=%-4s ' "$t"; ml --lab ensembles --trees "$t" | mlv observed.bagging_heldout_metrics.brier; done
```

예상 출력:

<!-- lab: expect -->
```text
trees=1    observed.bagging_heldout_metrics.brier = 0
trees=5    observed.bagging_heldout_metrics.brier = 0.01
trees=31   observed.bagging_heldout_metrics.brier = 0.0236733
trees=101  observed.bagging_heldout_metrics.brier = 0.018356
```

트리 수를 늘려도 단조롭게 좋아지지 않습니다. 트리 수는 평균의 흔들림을 줄일 뿐, 개별 트리의 편향이나 트리끼리 닮은 정도(상관)를 바꾸지 않습니다. 개선이 없으면 표본 수·깊이·특성 다양성·잡음·오차 상관을 하나씩 나눠 봅니다.

### LAB 3-6. 제곱 손실 부스팅 세 단계 손으로

x=`[1..6]`, y=`[1,1,2,2,4,4]`, 학습률 1.0입니다.

```bash
mlpy - <<'PY'
xs, ys = [1, 2, 3, 4, 5, 6], [1.0, 1.0, 2.0, 2.0, 4.0, 4.0]
def stump(xs, r):
    best = None
    for t in [(a + b) / 2 for a, b in zip(xs, xs[1:])]:
        L = [v for x, v in zip(xs, r) if x <= t]
        R = [v for x, v in zip(xs, r) if x > t]
        ml_, mr = sum(L) / len(L), sum(R) / len(R)
        sse = sum((v - ml_) ** 2 for v in L) + sum((v - mr) ** 2 for v in R)
        if best is None or sse < best[0] - 1e-12:
            best = (sse, t, ml_, mr)
    return best[1:]
F = [sum(ys) / len(ys)] * len(ys)
print("F0 =", round(F[0], 3))
for m in range(3):
    r = [y - f for y, f in zip(ys, F)]
    t, a, b = stump(xs, r)
    F = [f + (a if x <= t else b) for x, f in zip(xs, F)]
    mse = sum((y - f) ** 2 for y, f in zip(ys, F)) / len(ys)
    print(f"단계 {m + 1}: 잔차={[round(v, 3) for v in r]} 분할={t} 보정(왼/오)={a:.3f}/{b:.3f} train_mse={mse:.4f}")
PY
```

예상 출력:

<!-- lab: expect -->
```text
F0 = 2.333
단계 1: 잔차=[-1.333, -1.333, -0.333, -0.333, 1.667, 1.667] 분할=4.5 보정(왼/오)=-0.833/1.667 train_mse=0.1667
단계 2: 잔차=[-0.5, -0.5, 0.5, 0.5, 0.0, 0.0] 분할=2.5 보정(왼/오)=-0.500/0.250 train_mse=0.0417
단계 3: 잔차=[0.0, 0.0, 0.25, 0.25, -0.25, -0.25] 분할=4.5 보정(왼/오)=0.125/-0.250 train_mse=0.0104
```

1단계는 4.5에서 큰 덩어리를 나누고, 2단계는 남은 잔차가 큰 왼쪽(1~4)을 2.5에서 나눕니다. 각 트리는 앞 단계가 **남긴 잔차**를 학습하므로 순서에 의존합니다. 배깅의 트리들은 서로를 보지 않습니다. 학습 오차가 계속 줄지만 이것은 과적합 위험이기도 하므로 실제로는 검증 세트로 단계 수를 정합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 특성 1개·깊이 1 스텀프만 | 손계산 가능한 정답을 위해 | 깊은 CART·범주형·결측값·가지치기는 직접 구현(E) 과제 |
| 랜덤 포레스트의 특성 무작위 선택 없음 | 특성이 1개라 의미 없음 | 특성 여러 개 데이터를 `mlpy`로 만들어 분할마다 후보 일부만 쓰도록 확장 |
| OOB 추정 없음 | 제공 범위 밖 | OOB로 반복 튜닝하면 최종 독립 평가가 아님. 테스트 세트는 따로 둠 |
| 부스팅은 손계산 스크립트만 | `lab.py`에 없음 | XGBoost·LightGBM의 분산 학습·정규화 항은 이 설명으로 배운 것이 아님 |
| 특성 중요도는 인과가 아님 | 고유값이 많거나 서로 상관된 특성에서 흔들림 | 퍼뮤테이션 중요도를 검증 세트에서, 상관 구조와 함께 기록 |
| 한 사람이 여러 행이면 부트스트랩 단위가 문제 | 같은 사람이 표본 안팎에 갈림 | 그룹 단위 부트스트랩 고려(01강 분할 단위와 같은 문제) |

## 7. 문제 해결

| 증상 | 원인 | 확인 방법 |
| --- | --- | --- |
| 실행마다 분할이 다름 | 동점 처리·정렬 규칙이 정해지지 않음 | LAB 3-2처럼 후보 전체의 불순도 출력 |
| 트리 수를 늘려도 개선 없음 | 개별 트리 편향·트리 간 상관·잡음 | 트리 간 예측 차이와 틀리는 표본의 겹침 확인 |
| 배깅이 단일 트리보다 나쁨 | 기본 모델이 이미 안정적(분산 작음) | LAB 3-4처럼 단일 모델과 같은 지표로 비교 |
| 부스팅 학습 오차는 0인데 테스트가 나쁨 | 단계 수·깊이·학습률 과다 | 검증 세트 오차를 단계별로 기록해 최소 지점에서 멈춤 |
| 중요도 상위 특성이 ID 열 | 고유값 많은 특성이 분할에 유리 | 해당 열 제거 후 재학습, 퍼뮤테이션 중요도 비교 |

## 확인 문제

1. LAB 3-2에서 임계값 0.0의 가중 지니 0.4444를 손으로 계산하세요.
2. 부트스트랩 표본 크기를 학습 세트와 같게 해도 표본마다 다른 이유는?
3. LAB 3-5에서 트리 1그루의 Brier가 0인데도 "트리 1그루가 가장 좋은 설정"이라고 결론 내리면 안 되는 이유는?
4. 배깅과 부스팅 중 트리를 병렬로 학습할 수 있는 쪽은 어디고, 왜인가요?

<details>
<summary>답</summary>

1. 왼쪽 `[0,0,1]`의 p=1/3 → `2·(1/3)·(2/3) = 0.4444`, 오른쪽 `[0,1,1]`도 0.4444. 가중 평균 `(3·0.4444 + 3·0.4444)/6 = 0.4444`.
2. 복원 추출이라 같은 원소가 여러 번 뽑히고 일부(평균 약 1/3)는 빠지기 때문입니다.
3. 그 1그루가 우연히 좋은 부트스트랩 표본을 받은 결과입니다. 시드가 바뀌면 크게 달라지는 단일 실행이고, 01강 LAB 1-4의 시드 쇼핑과 같은 함정입니다.
4. 배깅입니다. 각 트리가 자기 부트스트랩 표본만 보고 서로의 결과를 쓰지 않습니다. 부스팅은 앞 트리의 잔차가 있어야 다음 트리를 학습할 수 있습니다.

</details>

---

[← 02 지도학습](02-supervised.md) · [학습 순서](../learning-path.md) · [다음: 04 표현 학습 →](04-representation.md)
