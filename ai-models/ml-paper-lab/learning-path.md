# ML 논문 실험 — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 쓸모없는 모델의 정확도가 95%일 수 있을까?

**Can a useless model be 95% accurate?**

**해설 / Reading**　입문 / Intro

거래 100건 중 이상 거래가 다섯 건입니다. 모두 정상이라고 답하면 정확도는 95%지만 이상 거래는 하나도 못 찾습니다.

Five of 100 transactions are unusual. Predicting “normal” every time gets 95% accuracy and misses every unusual case.

찾아야 했던 다섯 건을 분모로 다시 보면 재현율은 0입니다. 모델을 비교할 때는 두 평가 집합의 구성도 확인하세요.

Recall is zero out of five. Check the class mix in each evaluation set before comparing models.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

학습·평가 분할을 바꾼 뒤 좋아 보이던 수치가 유지되는지 확인한다.

Change the split and see whether the apparent improvement holds.

[과제 자료 / Exercise material](lessons/01-generalization.md) · [원리 더 읽기 / Further reading](lessons/00-overview.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

머신러닝은 데이터에서 parameter를 정하고 보지 않은 데이터의 성능을 검증하는 과정입니다. split·전처리·목적함수·평가 지표를 먼저 고정한 뒤 선형 모델, 앙상블, 표현 학습으로 넓힙니다. 논문의 모든 알고리즘이 제공 코드에 구현된 것은 아니므로 실행 범위를 함께 읽습니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](../shared/environment.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. [00 코스 한눈에 보기](lessons/00-overview.md)로 실행 구조와 `ml`·`mlv`·`mlpy` 함수를 익힌 뒤 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. 처음부터 all만 실행하지 말고 ridge→classification→ensembles→representation을 강의와 교차합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 00 | 코스 지도: 실험이 어디서 어떻게 실행되는지 본다 | [강의 0](lessons/00-overview.md) | `ml --lab all`, 단위 테스트 38개 — [실습으로 이동](labs/README.md) | 실험 4개 PASS, 잘못된 입력 FAIL | 제공 코드 |
| 01 | 일반화: 학습과 평가가 본 정보를 분리한다 | [강의 1](lessons/01-generalization.md) |ridge 누출 반례와 split 그림 작성 (M01/M04) — [실습으로 이동](labs/README.md) | train에서만 fit한 scaler와 held-out MSE | 제공 코드 + 수기 |
| 02 | 지도학습: 목적함수·gradient·확률·threshold를 구분한다 | [강의 2](lessons/02-supervised.md) |ridge→classification 실행 (M02–04) — [실습으로 이동](labs/README.md) | OLS/Ridge 손계산, gradient·Brier·recall | 제공 코드 + 수기 |
| 03 | 앙상블: 독립 평균과 순차 잔차 보정은 다르다 | [강의 3](lessons/03-ensembles.md) |ensembles stump/bagging 실행, boosting 한 step 수기 (M05–06) — [실습으로 이동](labs/README.md) | split 1.5·Gini 0와 bootstrap/평균 | 제공 코드 + 수기/직접 구현 |
| 04 | 표현: 좌표가 달라도 같은 해일 수 있다 | [강의 4](lessons/04-representation.md) |representation 실행 후 한 변인 미니 연구 (M07–08) — [실습으로 이동](labs/README.md) | PCA 부호 불변·cluster 순열·inertia 4 | 제공 코드 + 직접 구현 |

## 4. 어디까지 제공되는가

1D Ridge/logistic, stump bagging, 2D PCA/k-means를 제공합니다. SVM·Lasso·깊은 Random Forest·GBM·calibration fitting은 수기/구현 확장입니다. 원논문 benchmark 재현과 구분합니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [기존 실행 검증 범위](../shared/validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.

[다음 코스: DL](../dl-paper-lab/learning-path.md) · [병행: ML 시스템](../../ai-mlops/ml-systems/learning-path.md)
