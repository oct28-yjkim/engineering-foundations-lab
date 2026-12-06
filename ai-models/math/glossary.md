# 수학 기초 용어 사전

[코스 개요](README.md) · [학습 순서](learning-path.md)

강의별로 처음 나오는 용어를 모았습니다. 강의의 "쉬운 말로 먼저" 표보다 짧게 한 줄로 정의합니다. 표기는 [용어 표준](../../foundations/terminology.md)을 따릅니다.

<a id="g01"></a>
## 01 벡터·행렬

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 스칼라 | scalar | 숫자 한 개 | [01](lessons/01-vectors-matrices.md#v1) |
| 벡터 | vector | 순서 있는 숫자 묶음. 원소 개수가 차원 | [01](lessons/01-vectors-matrices.md#v1) |
| 내적 | dot product | 짝끼리 곱해 모두 더한 숫자 하나 | [01](lessons/01-vectors-matrices.md#v1) |
| 행렬 | matrix | 행과 열로 놓은 숫자 표. 이 코스는 한 행 = 한 표본 | [01](lessons/01-vectors-matrices.md#v2) |
| 크기 | shape | `(행 수, 열 수)`. 곱셈 가능 여부와 결과 크기를 정함 | [01](lessons/01-vectors-matrices.md#v2) |
| 전치 | transpose | 행과 열을 바꾼 행렬 `Xᵀ` | [01](lessons/01-vectors-matrices.md#v2) |
| 노름 | norm | 벡터의 기하학적 길이 `√Σxᵢ²` | [01](lessons/01-vectors-matrices.md#v3) |
| 직교 | orthogonal | 내적이 0인 두 벡터 | [01](lessons/01-vectors-matrices.md#v3) |
| 투영 | projection | 기준 방향 직선에 직각으로 내린 그림자 | [01](lessons/01-vectors-matrices.md#v3) |
| 잔차 | residual | 원래 벡터에서 투영을 뺀 나머지 | [01](lessons/01-vectors-matrices.md#v3) |
| 보폭 | stride | 메모리에서 행·열 하나를 넘을 때 건너뛰는 바이트 수 | [01](lessons/01-vectors-matrices.md#2-구조) |
| 브로드캐스팅 | broadcasting | 크기가 다른 배열을 자동으로 늘려 계산하는 규칙 | [01](lessons/01-vectors-matrices.md#6-제약사항과-주의점) |

<a id="g02"></a>
## 02 미분·연쇄법칙

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 미분 | derivative | 입력을 아주 조금 바꿀 때 출력이 바뀌는 비율 | [02](lessons/02-derivatives-chain-rule.md#d1) |
| 중앙 차분 | central difference | `[f(x+h) − f(x−h)] / 2h`로 미분을 어림 | [02](lessons/02-derivatives-chain-rule.md#d1) |
| 연쇄법칙 | chain rule | 경로의 국소 미분을 곱하고, 갈라진 경로는 더함 | [02](lessons/02-derivatives-chain-rule.md#d2) |
| 계산 그래프 | computational graph | 값이 연산을 거쳐 손실까지 가는 경로 | [02](lessons/02-derivatives-chain-rule.md#2-구조) |
| 편미분 | partial derivative | 다른 변수는 고정하고 하나로만 미분 | [02](lessons/02-derivatives-chain-rule.md#d3) |
| 기울기 | gradient | 편미분을 모은 벡터 | [02](lessons/02-derivatives-chain-rule.md#d3) |
| 순전파 | forward pass | 입력에서 손실까지 계산하며 중간값 저장 | [02](lessons/02-derivatives-chain-rule.md#3-동작-흐름) |
| 역전파 | backpropagation | 손실에서 입력 쪽으로 국소 미분을 곱해 전달 | [02](lessons/02-derivatives-chain-rule.md#3-동작-흐름) |
| 활성값 | activation | 역전파 때 다시 쓰려고 저장한 중간값 | [02](lessons/02-derivatives-chain-rule.md#2-구조) |
| 기울기 누적 | gradient accumulation | 같은 파라미터로 돌아온 기울기를 `+=`로 더함 | [02](lessons/02-derivatives-chain-rule.md#d2) |
| half-MSE | half mean squared error | `(1/n)Σ eᵢ²/2`. 흔한 MSE의 절반 | [02](lessons/02-derivatives-chain-rule.md#d3) |
| ReLU | rectified linear unit | `max(0, x)`. 0에서 미분 불가 | [02](lessons/02-derivatives-chain-rule.md#d4) |

<a id="g03"></a>
## 03 확률·통계

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 조건부 확률 | conditional probability | 조건 집단만 분모로 놓은 확률 `P(A∣B)` | [03](lessons/03-probability-statistics.md#p1) |
| 기본 비율 | base rate | 조건을 보기 전 원래 비율. 사전확률(prior) | [03](lessons/03-probability-statistics.md#p1) |
| 사후확률 | posterior | 증거를 본 뒤의 확률 | [03](lessons/03-probability-statistics.md#p1) |
| Bayes 정리 | Bayes' theorem | `P(A∣B) = P(B∣A)P(A) / P(B)` | [03](lessons/03-probability-statistics.md#p1) |
| 기댓값 | expected value | 확률을 곱한 가중 평균 | [03](lessons/03-probability-statistics.md#p2) |
| 분산 | variance | 평균에서 떨어진 정도의 제곱 평균 | [03](lessons/03-probability-statistics.md#p2) |
| 불편 표본분산 | unbiased sample variance | 제곱 편차 합 ÷ `(n − 1)` | [03](lessons/03-probability-statistics.md#p2) |
| 로그 확률 | log probability | `ln p`. 곱을 합으로 바꿈 | [03](lessons/03-probability-statistics.md#p3) |
| NLL | negative log-likelihood | 정답 확률의 `−ln`. 낮을수록 좋음 | [03](lessons/03-probability-statistics.md#p3) |
| perplexity | perplexity | `exp(평균 NLL)` | [03](lessons/03-probability-statistics.md#p3) |
| 언더플로 | underflow | 너무 작은 값이 0으로 저장됨 | [03](lessons/03-probability-statistics.md#2-구조) |
| float64 | double precision | 8바이트 실수. 부호 1·지수 11·가수 52비트 | [03](lessons/03-probability-statistics.md#2-구조) |

<a id="g04"></a>
## 04 최적화·수치 계산

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 경사 하강법 | gradient descent | 기울기 반대 방향으로 학습률만큼 이동 | [04](lessons/04-optimization-numerics.md#o1) |
| 학습률 | learning rate | 한 번에 움직이는 크기 `η` | [04](lessons/04-optimization-numerics.md#o1) |
| 곡률 | curvature | 손실 골짜기가 휜 정도. 이차식 `a·w²/2`의 `a` | [04](lessons/04-optimization-numerics.md#o2) |
| 표준화 | standardization | (값 − 평균) / 표준편차. 통계는 학습 데이터에서만 | [04](lessons/04-optimization-numerics.md#o2) |
| 데이터 누출 | data leakage | 평가 데이터 정보가 학습에 섞임 | [04](lessons/04-optimization-numerics.md#o2) |
| softmax | softmax | 점수를 합 1인 확률로 바꿈 | [04](lessons/04-optimization-numerics.md#o3) |
| log-sum-exp | log-sum-exp | 최댓값을 빼고 계산하는 `ln Σ exp` | [04](lessons/04-optimization-numerics.md#o3) |
| 오버플로 | overflow | 표현 범위를 넘는 값. float64는 `exp(709.78)` 초과 | [04](lessons/04-optimization-numerics.md#o3) |
| 기울기 클리핑 | gradient clipping | 기울기 노름이 한도를 넘으면 줄임 | [04](lessons/04-optimization-numerics.md#o4) |
| 모멘텀 | momentum | 이전 이동 방향을 누적해 함께 씀 | [04](lessons/04-optimization-numerics.md#4-기능-한눈에) |
| Adam | Adam | 기울기와 제곱의 이동 평균으로 축별 보폭 조절 | [04](lessons/04-optimization-numerics.md#4-기능-한눈에) |
| 옵티마이저 상태 | optimizer state | 옵티마이저가 파라미터마다 기억하는 값 | [04](lessons/04-optimization-numerics.md#2-구조) |
