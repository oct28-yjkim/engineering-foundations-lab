# DL 원리와 논문 실험실

[전체 지도](../../STUDY_GUIDE.md) › [AI 모델 원리](../README.md) › DL 논문 실험

> **처음이라면 [학습 순서](learning-path.md)부터 읽으세요.** 강의 4개를 같은 틀(쉬운 말 → 구조 → 흐름 → 기능 → LAB → 제약 → 문제 해결 → 확인 문제)로 정리했습니다.

[전체 경로](../roadmap.md) · [앞 단계 ML](../ml-paper-lab/README.md) · [다음 단계 LLM](../llm-paper-lab/README.md) · [용어 사전](glossary.md)

ML의 손실·평가·일반화 위에 **학습되는 표현, 계산 그래프, 역전파, 구조적 가정**을 더합니다. 역전파 원문(1986)부터 BERT(2018)까지 논문 12편을 네 강의로 묶고, 강의마다 파이썬 표준 라이브러리로 만든 작은 신경망을 실제로 학습시켜 손계산과 같은 숫자가 나오는지 확인합니다.

- 강의 4개: 역전파·최적화 → 합성곱·정규화·잔차 연결 → RNN·BPTT·어텐션 → 언어 모델·인과 마스크·Transformer.
- LAB: `lab.py --show` 단계별 화면 12개 + `--lab` 판정 실험 4개. python3만 필요하고 설치·다운로드·GPU·API 키가 없어 **비용 0원**입니다. 강의의 예상 출력은 모두 실제 실행 결과입니다.
- 선수: Python, 행렬 곱·미분 기초. 부족하면 [벡터·행렬](../math/lessons/01-vectors-matrices.md), [미분·연쇄법칙](../math/lessons/02-derivatives-chain-rule.md), [최적화·수치](../math/lessons/04-optimization-numerics.md).
- 계획 예산: 20주·10모듈·주 12시간(약 240시간, [커리큘럼](curriculum.md)). 강의와 LAB만 하면 강의당 2~3시간입니다.

## 바로 실행

```bash
source ai-models/dl-paper-lab/labs/env.sh
lab_up
python3 -B ai-models/dl-paper-lab/labs/lab.py --show chain
lab_check
```

## 강의

| 강의 | 핵심 질문 | LAB에서 보는 숫자 | 원전 |
| --- | --- | --- | --- |
| [01 역전파와 최적화](lessons/01-backprop-optimization.md) | 기울기는 어떻게 계산되고 어디에 쌓이나 | `dL/dw = 26`, 공유 노드 13, `zero_grad` 누락 시 파라미터 511 | DL01 역전파, DL07 Adam |
| [02 합성곱과 일반화](lessons/02-convolution-regularization.md) | 필터 하나를 모든 위치에 나눠 쓰면 무엇이 달라지나 | 필터 기울기 `[6, 9]`, 파라미터 4 대 28, 20층 기울기 7e-7 대 2.58 | DL02 LeNet, DL08 Dropout, DL09 BatchNorm, DL10 ResNet |
| [03 시퀀스와 어텐션](lessons/03-sequence-attention.md) | 같은 가중치를 시간에 나눠 쓰면 기울기는 어떻게 흐르나 | teacher forcing 12/12, 시점 기울기 0.18 → 4.2e-04 | DL03 LSTM, DL05 Seq2Seq, DL06 어텐션 |
| [04 언어 모델에서 LLM으로](lessons/04-language-model-bridge.md) | 다음 토큰 확률과 인과 마스크는 어떻게 맞물리나 | PPL 3.00 대 1.05, 마스크 위치 1 행 합 1.000 대 0.546 | DL04 신경 확률 언어 모델, DL11 Transformer, DL12 BERT |

## 자료

| 자료 | 역할 |
| --- | --- |
| [학습 순서](learning-path.md) | 강의·LAB·완료 기준을 한 표로 |
| [용어 사전](glossary.md) | 강의별 용어·영문·쉬운 말 |
| [논문 지도](papers.md) | 12편의 읽을 부분·핵심 주장·실험 연결·한계 |
| [커리큘럼](curriculum.md) | ML 선수 조건부터 LLM 진입까지 10모듈 |
| [LAB](labs/README.md) | `--show` 12개, `--lab` 4개, 단위 테스트, 직접 해 볼 과제 |
| [공통 평가](../shared/assessment.md) · [환경](../shared/environment.md) | 논문 실험 코스 공통 |

## 이 코스가 다루는 범위

| 직접 실행하는 것 | 강의에서 설명만 하는 것 | 다른 코스에서 |
| --- | --- | --- |
| 스칼라 자동미분, XOR MLP, SGD 모멘텀·Adam, 1D 공유 필터, Dropout·BatchNorm 계산, 잔차 기울기, Elman RNN, 4×4 인과 어텐션 | LSTM 게이트, 인코더-디코더, 멀티헤드·Transformer 블록, BERT | 텐서 라이브러리·GPU 커널·Transformer 구현: [CMU 10-414 DL 시스템](../../ai-mlops/dl-systems/README.md) · LLM 학습·서빙: [LLM 논문 실험](../llm-paper-lab/README.md), [CME295](../cme295/README.md) |

마지막 강의를 마치면 [DL→LLM 관문](../roadmap.md)을 거쳐 [LLM M01](../llm-paper-lab/lessons/01-transformers-scaling.md)로 이어집니다. Transformer 원문은 여기서 구조로, LLM 과정에서 학습·규모 관점으로 다시 읽으며 같은 논문으로 한 번만 셉니다.
