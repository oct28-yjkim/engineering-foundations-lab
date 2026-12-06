# ML 논문 실험 용어 사전

[코스 개요](README.md) · [학습 순서](learning-path.md) · [00 코스 한눈에 보기](lessons/00-overview.md)

강의마다 `## 1. 쉬운 말로 먼저` 표에 처음 나온 용어를 모았습니다. 표기는 [용어 표준](../../foundations/terminology.md)을 따르고, ML 용어가 갈리면 AWS 한국어 문서(Amazon Machine Learning·SageMaker 개발자 안내서)의 표기(특성, 레이블, 하이퍼파라미터, 정규화, 과적합, 정확도·정밀도·재현율)를 기준으로 했습니다. 표준화(standardization)는 정규화(regularization)와 구분하려고 따로 씁니다.

## 00 코스 한눈에 보기

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 머신러닝 | machine learning (ML) | 데이터로 모델의 파라미터를 정하고, 보지 않은 데이터에서 성능을 확인하는 과정 | [00](lessons/00-overview.md) |
| 모델 | model | `w·x + b` 같은 식과 그 안의 숫자(파라미터) | [00](lessons/00-overview.md) |
| 파라미터 | parameter | 학습이 정하는 숫자(가중치 `w`, 절편 `b`) | [00](lessons/00-overview.md) |
| 하이퍼파라미터 | hyperparameter | 사람이 정하는 설정(정규화 세기 `α`, 에포크 수, 트리 수) | [00](lessons/00-overview.md) |
| 특성 | feature | 모델 입력 열 하나(나이, 금액 등) | [00](lessons/00-overview.md) |
| 레이블 | label | 예측해야 하는 값. 분류면 0/1, 회귀면 숫자 | [00](lessons/00-overview.md) |
| 오라클 | oracle | 코드와 따로 손으로 계산해 둔 정답. 실험 결과를 이것과 비교 | [00](lessons/00-overview.md) |
| 픽스처 | fixture | 코드 안에 고정한 작은 합성 데이터(점 4~8개) | [00](lessons/00-overview.md) |
| 시드 | seed | 난수 생성기 시작값. 같으면 같은 결과가 재현됨 | [00](lessons/00-overview.md) |

## 01 일반화와 실험 설계

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 일반화 | generalization | 학습에 쓰지 않은 데이터에서의 성능 | [01](lessons/01-generalization.md) |
| 경험 위험 | empirical risk | 학습 세트 위에서 계산한 평균 손실 | [01](lessons/01-generalization.md) |
| 학습 세트 | training set | 파라미터와 전처리 상태를 정하는 데이터 | [01](lessons/01-generalization.md) |
| 검증 세트 | validation set | 하이퍼파라미터·모델을 고르는 데이터. 여러 번 봐도 됨 | [01](lessons/01-generalization.md) |
| 테스트 세트 | test set | 선택이 끝난 뒤 한 번만 여는 데이터 | [01](lessons/01-generalization.md) |
| 분할 단위 | split unit | 행·사람·시간 등 무엇을 기준으로 나눌지. 같은 사람의 행이 양쪽에 있으면 안 될 때가 많음 | [01](lessons/01-generalization.md) |
| 데이터 누출 | leakage | 예측 시점에 알 수 없는 정보나 평가 데이터가 학습 쪽으로 새는 것 | [01](lessons/01-generalization.md) |
| 표준화 | standardization | `(x − 평균) / 표준편차`. 평균·표준편차가 학습된 상태임 | [01](lessons/01-generalization.md) |
| 과적합 | overfitting | 학습 세트는 잘 맞히는데 새 데이터에서 성능이 떨어지는 상태 | [01](lessons/01-generalization.md) |
| 편향·분산 | bias·variance | 모델이 너무 단순해서 생기는 오차 · 데이터가 조금 바뀌면 크게 흔들리는 오차 | [01](lessons/01-generalization.md) |
| 교차 검증 | cross-validation | 학습 세트를 k조각으로 나눠 조각마다 검증. 조각마다 전처리부터 다시 fit | [01](lessons/01-generalization.md) |
| 정확도 | accuracy | 임계값 0.5로 자른 레이블이 정답과 같은 비율 | [01](lessons/01-generalization.md) |
| 재현율 | recall | 실제 양성 중 양성으로 예측한 비율 | [01](lessons/01-generalization.md) |
| 로그 손실 | log loss | `−[y·log p + (1−y)·log(1−p)]`의 평균 | [01](lessons/01-generalization.md) |
| Brier 점수 | Brier score | `(p − y)²`의 평균. 0이 최고 | [01](lessons/01-generalization.md) |
| 임계값 | threshold | 확률을 0/1 레이블로 바꾸는 기준값 | [01](lessons/01-generalization.md) |

## 02 지도학습

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 선형 회귀 | linear regression | 특성의 가중합 `w·x + b`로 숫자 예측 | [02](lessons/02-supervised.md) |
| 최소 제곱 | ordinary least squares (OLS) | `Σ(yᵢ − w·xᵢ − b)²`(SSE)를 최소화. 평균이면 MSE | [02](lessons/02-supervised.md) |
| 잔차 | residual | `y − 예측` | [02](lessons/02-supervised.md) |
| 정규화 | regularization | 목적 함수에 가중치 크기 벌점을 더함. 표준화(standardization)와 다른 말 | [02](lessons/02-supervised.md) |
| Ridge(L2) | ridge regression | `SSE + α·w²`. 계수를 고르게 줄임 | [02](lessons/02-supervised.md) |
| Lasso(L1) | lasso | `SSE + λ·Σ abs(w)`. 일부 계수를 정확히 0으로 | [02](lessons/02-supervised.md) |
| 절편 | intercept | `b`. 보통 벌점에서 뺌 | [02](lessons/02-supervised.md) |
| 로지스틱 회귀 | logistic regression | `p = σ(z) = 1/(1+e^(−z))` | [02](lessons/02-supervised.md) |
| 로짓 | logit | `z = w·x + b` | [02](lessons/02-supervised.md) |
| 음의 로그 가능도 | NLL | 로그 손실과 같음. 한 표본 `softplus(z) − y·z` | [02](lessons/02-supervised.md) |
| 기울기 | gradient | 파라미터별 편미분. 로지스틱은 `∂손실/∂z = p − y` | [02](lessons/02-supervised.md) |
| 유한차분 | finite difference | `(L(w+ε) − L(w−ε)) / 2ε`. 손으로 푼 기울기 검산용 | [02](lessons/02-supervised.md) |
| 확률적 경사 하강법 | stochastic gradient descent (SGD) | 표본 하나마다 `w ← w − η·기울기` | [02](lessons/02-supervised.md) |
| 에포크 | epoch | 학습 세트 전체를 한 번 도는 것 | [02](lessons/02-supervised.md) |
| 학습률 | learning rate | `η`. 이 코스 기본값 0.05 | [02](lessons/02-supervised.md) |
| 퍼셉트론 | perceptron | 오분류 표본에서만 `w ← w + y·x`. 확률을 내지 않음 | [02](lessons/02-supervised.md) |
| 마진 | margin | SVM이 넓히려는 거리 | [02](lessons/02-supervised.md) |
| 소프트 마진 SVM | soft-margin SVM | `‖w‖²/2 + C·Σmax(0, 1 − yᵢ(w·xᵢ+b))`, y는 −1/+1 | [02](lessons/02-supervised.md) |
| 커널 | kernel | 특성 공간의 내적을 대신하는 함수. 아무 유사도나 되는 것은 아님 | [02](lessons/02-supervised.md) |

## 03 트리와 앙상블

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 의사 결정 트리 | decision tree | 특성 조건으로 데이터를 반복해 나누고, 마지막 칸(잎)에서 예측 | [03](lessons/03-ensembles.md) |
| 스텀프 | stump | 깊이 1인 트리. 분할 한 번, 잎 두 개 | [03](lessons/03-ensembles.md) |
| 잎 | leaf | 더 나누지 않는 노드. 이 코스는 잎의 양성 비율을 확률로 씀 | [03](lessons/03-ensembles.md) |
| 지니 불순도 | Gini impurity | `1 − Σpₖ²`. 이진이면 `2p(1−p)`, 한 클래스만 있으면 0 | [03](lessons/03-ensembles.md) |
| 가중 불순도 | weighted impurity | `(n_왼·G_왼 + n_오·G_오) / n`. 단순 평균은 크기가 다른 분할을 잘못 비교 | [03](lessons/03-ensembles.md) |
| 정보 이득 | information gain | 엔트로피 감소량. ID3가 쓰는 기준([ML05](papers.md#ml05--decision-trees)) | [03](lessons/03-ensembles.md) |
| 임계값 후보 | candidate threshold | 정렬한 서로 다른 값 사이의 가운데 | [03](lessons/03-ensembles.md) |
| 앙상블 | ensemble | 모델 여러 개의 예측을 합침 | [03](lessons/03-ensembles.md) |
| 부트스트랩 | bootstrap | 학습 세트에서 같은 크기만큼 복원 추출 | [03](lessons/03-ensembles.md) |
| 배깅 | bagging | 부트스트랩 표본마다 모델을 학습하고 평균·투표 | [03](lessons/03-ensembles.md) |
| OOB | out-of-bag | 어떤 트리의 부트스트랩에 뽑히지 않은 학습 원소 | [03](lessons/03-ensembles.md) |
| 랜덤 포레스트 | random forest | 배깅 + 분할마다 특성 일부만 후보로. 트리끼리 덜 닮게 함([ML06](papers.md#ml06--random-forests)) | [03](lessons/03-ensembles.md) |
| 부스팅 | boosting | 이전 모델이 틀린 만큼을 다음 모델이 학습하는 순차적 덧셈 모델 | [03](lessons/03-ensembles.md) |
| 그래디언트 부스팅 | gradient boosting | 손실의 음의 기울기(제곱 손실이면 잔차)를 다음 트리가 근사([ML07](papers.md#ml07--gradient-boosting)) | [03](lessons/03-ensembles.md) |
| 축소율 | shrinkage | 부스팅 학습률. 단계 수·트리 깊이와 함께 용량을 정함 | [03](lessons/03-ensembles.md) |

## 04 표현 학습

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 표현 | representation | 데이터를 나타내는 좌표·특성의 집합 | [04](lessons/04-representation.md) |
| 비지도 학습 | unsupervised learning | 레이블 없이 데이터 구조를 찾는 학습 | [04](lessons/04-representation.md) |
| 주성분 분석 | principal component analysis (PCA) | 공분산의 고유 벡터 방향으로 투영해 차원을 줄임 | [04](lessons/04-representation.md) |
| 중심화 | centering | 각 특성에서 평균을 뺌 | [04](lessons/04-representation.md) |
| 공분산 행렬 | covariance matrix | 2차원이면 `[[a, b], [b, c]]`. 분모 `n`(모집단)과 `n−1`(표본)을 구분 | [04](lessons/04-representation.md) |
| 고유 벡터·고윳값 | eigenvector·eigenvalue | PCA에서 방향 = 주성분, 고윳값 = 그 방향의 분산 | [04](lessons/04-representation.md) |
| 투영 | projection | 점을 주성분 축 위의 숫자 하나로 바꿈 | [04](lessons/04-representation.md) |
| 재구성 오차 | reconstruction error | 버린 차원의 분산만큼 생김 | [04](lessons/04-representation.md) |
| 군집화 | clustering | 레이블 없이 점을 묶음 | [04](lessons/04-representation.md) |
| k-means | k-means | 할당(가까운 중심) ↔ 갱신(평균) 반복으로 군집 내 제곱거리 합을 줄임 | [04](lessons/04-representation.md) |
| 로이드 반복 | Lloyd's algorithm | 배치 방식 k-means. MacQueen 원전의 점 하나씩 갱신(온라인)과 다름 | [04](lessons/04-representation.md) |
| inertia | inertia | 각 점과 소속 중심 사이 제곱거리의 합 | [04](lessons/04-representation.md) |
| 국소 최적해 | local optimum | 더 나은 해가 있어도 반복이 멈추는 지점. 초기값에 따라 다름 | [04](lessons/04-representation.md) |
| 비식별성 | non-identifiability | 고유 벡터 부호, 군집 번호처럼 바꿔도 같은 해 | [04](lessons/04-representation.md) |
| 상호작용 특성 | interaction feature | `x₁·x₂` 같은 사람이 만든 비선형 특성 | [04](lessons/04-representation.md) |
