# 수학 기초 — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 벡터를 이용하면 정답 수를 어떻게 점수 하나로 바꿀까?

**How does a vector turn quiz answers into a score?**

**해설 / Reading**　입문 / Intro

정답 여부를 1, 0, 1로 적고 배점을 2, 5, 3으로 둡니다. 같은 위치끼리 곱해 더하는 내적은 2+0+3, 즉 5점입니다.

Represent correct answers as 1, 0, 1 and weights as 2, 5, 3. The dot product multiplies matching entries and sums them to five.

맞힌 개수가 같아도 두 번째와 세 번째를 맞히면 8점입니다. 벡터의 각 위치가 같은 문제를 가리켜야 합니다.

Getting the last two right gives eight points. The positions in both vectors must refer to the same questions.

<a id="practice"></a>

**선택 과제 / Optional exercise**　기초 / Basic

간단한 합성함수의 기울기를 손으로 구하고 계산값과 대조한다.

Differentiate a simple composition by hand and check the result in code.

[과제 자료 / Exercise material](lessons/02-derivatives-chain-rule.md) · [원리 더 읽기 / Further reading](lessons/01-vectors-matrices.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md) · [용어 사전](glossary.md)

## 1. 무엇을 배우는가

ML 코드를 읽는 데 필요한 벡터·미분·확률·수치 계산을 작은 숫자로 설명합니다. 공식을 외우는 대신 크기(shape)와 단위를 먼저 적고, 손계산을 코드 결과와 맞춥니다. 강의는 모두 [강의 표준](../../foundations/lesson-standard.md)의 여덟 칸(쉬운 말 → 구조 → 동작 흐름 → 기능 → LAB → 제약 → 문제 해결 → 확인 문제)으로 되어 있습니다.

## 2. 첫 실행까지

1. [12문항 진단](diagnostic.md)을 30~60분 동안 풀고 막힌 영역을 표시합니다.
2. 아래 표의 강의를 위에서부터 읽습니다. 각 강의의 `2. 구조` 그림으로 무엇이 어디에 놓이는지, `3. 동작 흐름`으로 계산 순서를 먼저 잡습니다.
3. 강의의 `5. LAB` 블록을 저장소 루트에서 복사해 실행합니다. 실행 전에 결과를 손으로 예상해 적습니다.
4. 강의 끝 확인 문제(R01~R12)를 해설을 닫은 채 풉니다. 진단과 숫자가 달라서 정답 암기로는 풀리지 않습니다.

준비물은 Python 3.10 이상 하나입니다. 설치·네트워크·GPU·비용이 없습니다.

## 3. 강의 → LAB → 완료 기준

| 순서 | 강의 | 구조 그림 | 강의 안 LAB | 완료 증거 |
| --- | --- | --- | --- | --- |
| 01 | [벡터·행렬](lessons/01-vectors-matrices.md) | 선형 예측의 크기 흐름, 행렬의 메모리 배치(보폭) | 손계산 재현, `zip` 잘림, 투영·잔차, 메모리 바이트 위치, `lab.py vectors` | 결과 크기를 먼저 말하고 내적·투영을 검산 |
| 02 | [미분·연쇄법칙](lessons/02-derivatives-chain-rule.md) | 계산 그래프, 활성값·기울기 버퍼가 놓이는 곳 | h별 수치 미분 오차, 20줄 역전파 엔진, 평균·합 손실, ReLU, `lab.py derivatives` | 공유 경로 기울기를 더해서 구하고 수치 미분과 비교 |
| 03 | [확률·통계](lessons/03-probability-statistics.md) | 조건 분할 트리, 언어모델 손실 순서, float64 한 칸 | 정확한 분수 Bayes, n과 n−1, NLL·perplexity, 언더플로, `lab.py probability` | 분모를 표시한 Bayes 표, 평균 NLL과 perplexity |
| 04 | [최적화·수치 계산](lessons/04-optimization-numerics.md) | 학습 루프, 옵티마이저 메모리 | 경사 하강 스텝, 학습률 발산 경계, Adam 메모리 계산, 오버플로·log-sum-exp, `lab.py optimization` | 안정 학습률 범위와 로짓에서 구한 NLL |

강의 블록 전체는 `python3 scripts/lab_run.py ai-models/math`로 한 번에 검증합니다([LAB 안내](labs/README.md)).

## 4. 어디까지 제공되는가

Python 표준 라이브러리의 작은 수치 실험입니다. 대규모 선형대수 성능, 자동미분 엔진 전체, 신경망 학습 결과는 검증하지 않습니다. 역전파 엔진 전체 구현은 [DL 시스템](../../ai-mlops/dl-systems/README.md), 학습 메모리 계획은 [GPU 용량 계획](../../ai-mlops/gpu-capacity-planning/README.md) 코스에서 이어집니다.

## 5. 마치고 다음으로

네 영역의 확인 문제를 새 숫자로 풀고 계산 이유를 말로 설명할 수 있으면 ML로 넘어갑니다. 코드 출력과 다르면 부호, 분모, 평균, 크기, 로그 밑, 학습률 중 무엇이 다른지 좁힙니다. 4주 일정 예시는 [코스 개요](README.md#4주48시간-빠른-순환), 실행 검증 범위는 [검증 기록](validation.md)에 있습니다.

[다음 코스: ML](../ml-paper-lab/learning-path.md)
