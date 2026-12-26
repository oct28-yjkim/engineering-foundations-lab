# 01. 일반화와 실험 설계 딥다이브 — 학습이 본 정보와 평가가 볼 정보를 나누기

[← 00 코스 한눈에 보기](00-overview.md) · [학습 순서](../learning-path.md) · [다음: 02 지도학습 →](02-supervised.md)

[용어 사전](../glossary.md#01-일반화와-실험-설계) · 논문 [ML10 Kohavi 1995](../papers.md#ml10--평가와-모델-선택) · [ML11 Niculescu-Mizil·Caruana 2005](../papers.md#ml11--확률의-품질과-calibration)

시험 문제를 미리 본 모델의 점수로 처음 보는 문제를 얼마나 잘 풀지 판단하기는 어렵습니다. 먼저 데이터를 학습용, 검증용, 테스트용으로 나눕니다. 검증 결과로 모델을 고른 뒤 마지막에 테스트 데이터로 성능을 확인합니다.

이 강의를 마치면:

- 테스트 값이 표준화 fit에 들어가면 학습된 상태가 바뀌는 것을 숫자로 보입니다.
- 정확도가 95%여도 양성을 하나도 못 찾는 모델을 만들어 봅니다.
- 정확도가 같은 두 모델의 확률 품질 차이를 로그 손실·Brier 점수로 읽습니다.
- 시드만 바꿔 좋은 결과를 고르는 것이 왜 "모델 선택"인지 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 일반화(generalization) | 연습 문제가 아니라 실전 시험 점수 | 학습에 쓰지 않은 데이터에서의 성능 |
| 경험 위험(empirical risk) | 연습 문제 오답률 | 학습 세트 위에서 계산한 평균 손실 |
| 학습 세트(training set) | 교과서 | 파라미터와 전처리 상태를 정하는 데이터 |
| 검증 세트(validation set) | 모의고사 | 하이퍼파라미터·모델을 고르는 데이터. 여러 번 봐도 됨 |
| 테스트 세트(test set) | 봉인된 수능 | 선택이 끝난 뒤 한 번만 여는 데이터 |
| 분할 단위 | 반 편성 기준 | 행·사람·시간 등 무엇을 기준으로 나눌지. 같은 사람의 행이 양쪽에 있으면 안 될 때가 많음 |
| 데이터 누출(leakage) | 시험지를 미리 본 것 | 예측 시점에 알 수 없는 정보나 평가 데이터가 학습 쪽으로 새는 것 |
| 표준화(standardization) | 단위 맞추기 | `(x − 평균) / 표준편차`. 평균·표준편차가 학습된 상태임 |
| 과적합(overfitting) | 기출만 외움 | 학습 세트는 잘 맞히는데 새 데이터에서 성능이 떨어지는 상태 |
| 편향·분산(bias·variance) | 늘 같은 쪽으로 빗나감 · 매번 다르게 빗나감 | 모델이 너무 단순해서 생기는 오차 · 데이터가 조금 바뀌면 크게 흔들리는 오차 |
| 교차 검증(cross-validation) | 모의고사를 돌려 가며 출제 | 학습 세트를 k조각으로 나눠 조각마다 검증. 조각마다 전처리부터 다시 fit |
| 정확도(accuracy) | 맞힌 비율 | 임계값 0.5로 자른 레이블이 정답과 같은 비율 |
| 재현율(recall) | 진짜 환자 중 찾아낸 비율 | 실제 양성 중 양성으로 예측한 비율 |
| 로그 손실(log loss) | 자신 있게 틀리면 크게 감점 | `−[y·log p + (1−y)·log(1−p)]`의 평균 |
| Brier 점수 | 확률과 정답의 거리 | `(p − y)²`의 평균. 0이 최고 |
| 임계값(threshold) | 합격선 | 확률을 0/1 레이블로 바꾸는 기준값 |

## 2. 구조

**그림 1-1. 논리 구조: 데이터 세트와 학습 상태의 경계**

```mermaid
flowchart LR
    RAW[("원본 데이터<br/>단위·시점 정의")] -->|"분할 고정"| TR[("학습 세트")]
    RAW -->|"분할 고정"| VA[("검증 세트")]
    RAW -->|"분할 고정"| TE[("테스트 세트<br/>봉인")]
    TR -->|"fit: 평균·표준편차"| SC["표준화 상태"]
    TR -->|"fit: w, b"| MD["모델"]
    SC -->|"transform"| MD
    VA -->|"점수 비교"| SEL["선택 절차<br/>α·에포크·모델"]
    SEL -.->|"하이퍼파라미터 확정"| MD
    TE -->|"마지막 1회"| FIN["최종 보고"]
    MD -->|"예측"| FIN
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class SC,MD,FIN proc
    class RAW,TR,VA,TE store
    class SEL ctrl
```

**물리 구조: 해당 없음** — 모든 계산이 [00강 그림 0-1](00-overview.md#2-구조)의 python3 프로세스 하나 안에서 끝납니다.

| 구성 요소 | 하는 일 | 무엇을 보면 안 되나 | 이 코스 코드 |
| --- | --- | --- | --- |
| 분할 원장 | 어느 행이 어느 세트인지 고정 | 분할 후 결과를 보고 다시 나누기 | 픽스처의 `train_x`·`test_x`(고정) |
| 표준화 상태 | 학습 세트의 평균·표준편차 | 검증·테스트 값 | `fit_scaler()` / `transform()` |
| 모델 | 학습 세트로 파라미터 결정 | 검증·테스트 레이블 | `fit_ridge()`, `fit_logistic()` |
| 선택 절차 | 검증 점수로 하이퍼파라미터 결정 | 테스트 점수 | 이 코스는 수기 설계(제공 러너 없음) |
| 최종 보고 | 테스트 세트에서 한 번 측정 | 결과를 보고 다시 고르기 | `heldout_*` 출력값 |

## 3. 동작 흐름

**그림 1-2. 동작 흐름: 학습부터 최종 평가까지**

```mermaid
sequenceDiagram
    autonumber
    participant D as 분할 원장
    participant P as 전처리(표준화)
    participant M as 모델
    participant V as 검증 세트
    participant T as 테스트 세트
    D->>P: 학습 세트만 전달
    P->>P: 평균·표준편차 fit
    P->>M: 변환된 학습 세트
    M->>M: 파라미터 학습
    loop 하이퍼파라미터 후보마다
        M->>V: 예측(같은 표준화 상태로 변환)
        V-->>M: 검증 점수
    end
    Note over M,V: 가장 좋은 후보 고정
    M->>T: 마지막 1회 예측
    T-->>M: 최종 점수(이후 선택에 쓰지 않음)
    alt 테스트 값이 2번에 들어감
        Note over P,T: 누출: 표준화 상태가 바뀌어 최종 점수가 독립 평가가 아님
    end
```

1. 원본을 **예측 시점에 알 수 있는 정보**로만 정의하고 분할 단위(행·사람·시간)를 정합니다. 시간 예측은 과거로 학습하고 미래로 평가합니다.
2. 전처리는 학습 세트로만 fit합니다. 교차 검증이면 조각마다 다시 fit합니다.
3. 검증 점수로 하이퍼파라미터를 고릅니다. 바깥 평가와 안쪽 선택을 분리하는 **중첩 교차 검증(nested CV)**은 직접 구현 과제입니다.
4. 테스트 세트는 선택이 끝난 뒤 한 번 엽니다. 테스트 점수를 보고 다시 고르면 테스트 세트는 그 순간 검증 세트가 됩니다.

**그림 1-3. 상태 변화: 테스트 세트의 수명**

```mermaid
stateDiagram-v2
    state "봉인" as SEALED
    state "개봉(1회 측정)" as OPENED
    state "검증 세트로 강등" as DEMOTED
    [*] --> SEALED: 분할 고정
    SEALED --> OPENED: 선택 완료 후 측정
    SEALED --> DEMOTED: 선택 중에 점수 확인
    OPENED --> DEMOTED: 점수 보고 다시 선택
    OPENED --> [*]: 보고서에 기록
    DEMOTED --> [*]: 새 테스트 세트 필요
```

## 4. 기능 한눈에

| 기능 | 언제 쓰나 | 대표 명령·코드 |
| --- | --- | --- |
| 학습 세트로만 표준화 | 모든 실험의 기본 | `fit_scaler(train_x)` 후 양쪽에 `transform()` |
| 누출 반례 만들기 | 정보 경계가 지켜지는지 확인 | `ml --lab ridge`의 `leaked_*` 값 |
| 확률 지표 함께 보기 | 정확도만으로 비교하면 안 될 때 | `probability_metrics()` → 정확도·Brier·재현율 |
| 불균형 반례 | 양성이 드문 문제 | `ml --lab classification`의 `constant_p01`·`constant_p05` |
| 시드 목록 고정 | 무작위성이 있는 실험 비교 | `ml --lab ensembles --seed N`을 미리 정한 시드 전부로 |

| 분할 방식 | 추정하는 것 | 맞는 경우 |
| --- | --- | --- |
| 무작위 분할 | 같은 분포의 새 행 | 행끼리 독립일 때 |
| 그룹 분할 | 처음 보는 사람·기기 | 한 사람이 여러 행을 가질 때 |
| 시간 분할 | 미래 시점 | 배포 후 미래 데이터를 예측할 때 |
| 층화(stratified) 분할 | 클래스 비율 유지 | 양성이 드물 때 |

무작위 분할과 시간 분할의 차이는 "어느 쪽이 더 정확한가"가 아니라 **무엇을 추정하는가**의 차이입니다([ML10](../papers.md#ml10--평가와-모델-선택)).

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　훈련·평가 분할 방식 → 훈련 점수와 새 데이터 점수의 차이

1. **Skydive에 요청** “이 실습에서 ‘훈련·평가 분할 방식’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 1-1. 테스트 값이 표준화에 새면 무엇이 바뀌나’입니다.
3. **결과 확인** **훈련 점수와 새 데이터 점수의 차이**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** LAB 1-1에서 누출했는데 Ridge 점수가 나빠졌습니다. 그래도 이 실험이 "잘못된 절차"인 이유는 무엇인가요?

실행기 계획 · 출력 대조 4 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-models/ml-paper-lab/labs/env.sh
```

### LAB 1-1. 테스트 값이 표준화에 새면 무엇이 바뀌나

학습 x=`[-2,-1,0,1,2]`, y=`2x+1`, 테스트 x=`[3,4]`입니다. 정상 경로는 학습 x로만 표준화하고, 반례 경로는 테스트 x까지 넣어 fit합니다.

```bash
ml --lab ridge | mlv observed.train_scaler observed.train_z_mean observed.ridge_test_mse \
  observed.leaked_scaler observed.leaked_train_z_mean observed.leaked_ridge_test_mse observed.leaked_ols_test_mse
```

예상 출력:

<!-- lab: expect -->
```text
observed.train_scaler = [0, 1.41421]
observed.train_z_mean = 0
observed.ridge_test_mse = 4.08163
observed.leaked_scaler = [1, 2]
observed.leaked_train_z_mean = -0.5
observed.leaked_ridge_test_mse = 9.87654
observed.leaked_ols_test_mse = 0
```

- 표준화 상태가 `[평균 0, 표준편차 √2]`에서 `[1, 2]`로 바뀌었습니다. 테스트 값이 **학습된 상태**를 바꿨다는 것이 누출의 증거입니다.
- 누출했더니 Ridge의 테스트 MSE가 오히려 나빠졌습니다(4.08 → 9.88). 누출이 항상 점수를 좋게 만드는 것은 아닙니다. 확인할 것은 점수가 아니라 정보 경계입니다.
- 정규화가 없는 OLS(`α=0`)는 누출해도 0 그대로입니다. 절편이 있는 1차원 OLS는 표준화(아핀 변환)에 영향을 받지 않기 때문입니다.

### LAB 1-2. 정확도 95%인데 양성을 하나도 못 찾는 모델

20개 중 양성이 1개인 데이터에 항상 낮은 확률(0.01 또는 0.05)을 내는 상수 모델 두 개입니다.

```bash
ml --lab classification | mlv observed.constant_p01 observed.constant_p05
```

예상 출력:

<!-- lab: expect -->
```text
observed.constant_p01 = {accuracy: 0.95, brier: 0.0491, positive_recall: 0}
observed.constant_p05 = {accuracy: 0.95, brier: 0.0475, positive_recall: 0}
```

- 둘 다 정확도 0.95, 재현율 0입니다. 정확도만 보면 좋은 모델처럼 보입니다.
- Brier 점수는 0.05를 낸 쪽이 낫습니다. 실제 양성 비율(1/20=0.05)과 같은 확률이기 때문입니다.

### LAB 1-3. 정확도가 같아도 확률 품질은 다르다

로지스틱 회귀를 1에포크와 120에포크 학습해 테스트 점 4개에서 비교합니다.

```bash
for e in 1 120; do echo "epochs=$e"; ml --lab classification --epochs $e | mlv observed.heldout_metrics; done
```

예상 출력:

<!-- lab: expect -->
```text
epochs=1
observed.heldout_metrics = {accuracy: 1, brier: 0.165833, positive_recall: 1, log_loss: 0.52018}
epochs=120
observed.heldout_metrics = {accuracy: 1, brier: 0.0330725, positive_recall: 1, log_loss: 0.151102}
```

정확도는 둘 다 1이지만 로그 손실은 0.52 → 0.15로 3배 넘게 차이 납니다. 임계값을 넘었는지만 보는 정확도는 확률이 0.51인지 0.99인지 구분하지 못합니다([ML11](../papers.md#ml11--확률의-품질과-calibration)).

### LAB 1-4. 시드 쇼핑은 모델 선택이다

같은 배깅 실험을 시드 5개로 돌립니다.

```bash
for s in 1 2 3 17 42; do printf 'seed=%-3s ' "$s"; ml --lab ensembles --seed "$s" | mlv observed.bagging_heldout_metrics.brier; done
```

예상 출력:

<!-- lab: expect -->
```text
seed=1   observed.bagging_heldout_metrics.brier = 0.0176899
seed=2   observed.bagging_heldout_metrics.brier = 0.041103
seed=3   observed.bagging_heldout_metrics.brier = 0.0202914
seed=17  observed.bagging_heldout_metrics.brier = 0.0236733
seed=42  observed.bagging_heldout_metrics.brier = 0.0463059
```

시드만 바꿔도 Brier 점수가 0.018~0.046으로 2.6배 차이 납니다. 결과를 본 뒤 seed=1을 골라 보고하면 테스트 점수로 모델을 고른 것과 같습니다. 시드 목록을 **실행 전에** 정하고 전부 보고합니다. 같은 시드를 반복하는 것은 버그 재현에는 쓸모 있지만 통계적 표본을 늘리지 않습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 픽스처의 학습·테스트 분할은 코드에 고정 | 손계산 정답을 위해 | 분할 단위·시점 설계는 보고서에 직접 작성(그룹·시간 분할) |
| 교차 검증·중첩 교차 검증 실행기 없음 | 제공 범위 밖 | `mlpy`로 k조각 루프를 직접 쓰고, 조각마다 `fit_scaler`를 다시 호출 |
| 테스트 점 4개, 불균형 반례 20개 | 손계산 가능 크기 | 이 숫자로 일반화나 실서비스 보정을 주장하지 않음 |
| 편향·분산 분해는 제곱 손실에서만 깔끔함 | 0/1 손실·로그 손실은 분해식이 다름 | 학습 곡선(데이터 수·용량·정규화를 하나씩 바꾸기)으로 관찰 |
| 확률 보정(Platt·isotonic) 학습기 없음 | 제공 범위 밖 | 학습·보정·테스트 세트를 셋으로 나누는 계약을 수기로 설계([ML11](../papers.md#ml11--확률의-품질과-calibration)) |

## 7. 문제 해결

| 증상 | 먼저 의심할 원인 | 확인 방법 |
| --- | --- | --- |
| 검증 점수가 비현실적으로 좋음 | 중복 행·그룹 누출·레이블 이후 정보가 특성에 있음 | 분할 원장과 전처리 fit 대상 확인, 새로 떼어 둔 데이터로 다시 평가 |
| 학습만 좋고 테스트가 나쁨 | 과적합·분포 이동·전처리 불일치 | 시점·구간별 특성 분포 비교, 학습 곡선 |
| 정확도는 같은데 서비스 실패 증가 | 클래스 비율·비용·임계값 변화 | 혼동 행렬·로그 손실·Brier·업무 비용을 함께 비교 |
| 시드마다 순위가 뒤집힘 | 작은 표본·불안정한 최적화·선택 편향 | 미리 정한 시드 전부를 같은 예산으로 반복, 결론 보류 |
| 표준화 평균이 학습 세트 평균과 다름 | 테스트·검증 값이 fit에 들어감 | LAB 1-1처럼 `train_z_mean`이 0인지 확인 |

## 확인 문제

1. LAB 1-1에서 누출했는데 Ridge 점수가 나빠졌습니다. 그래도 이 실험이 "잘못된 절차"인 이유는 무엇인가요?
2. 양성 비율 1%인 데이터에서 정확도 99%가 의미 없는 이유를 재현율로 설명하세요.
3. 테스트 점수를 본 뒤 하이퍼파라미터를 한 번 더 바꿨습니다. 그 테스트 세트는 무엇이 되었나요?
4. 고객 한 명이 여러 행을 가진 이탈 예측에서 무작위 행 분할을 쓰면 어떤 문제가 생기나요?

<details>
<summary>답</summary>

1. 테스트 값이 표준화 상태(평균·표준편차)를 바꿨기 때문입니다. 점수의 방향과 상관없이 최종 점수가 테스트 세트와 독립적이지 않습니다.
2. 항상 음성이라고 답해도 정확도 99%가 나오지만 재현율은 0입니다. 찾아야 할 양성을 하나도 못 찾습니다.
3. 검증 세트가 되었습니다(그림 1-3의 "검증 세트로 강등"). 독립 평가를 하려면 새 테스트 세트가 필요합니다.
4. 같은 고객의 행이 학습·테스트 양쪽에 들어가 모델이 고객 자체를 외울 수 있습니다. "처음 보는 고객"의 성능을 추정하려면 고객 단위 그룹 분할이 필요합니다.

</details>

---

[← 00 코스 한눈에 보기](00-overview.md) · [학습 순서](../learning-path.md) · [다음: 02 지도학습 →](02-supervised.md)
