# DL 논문 실험 — 학습 순서

<!-- reading:start -->

<a id="read"></a>

## 같은 계산을 반복했는데 왜 기울기가 두 배가 됐을까?

**Why did the gradient double on the second pass?**

**해설 / Reading**　기초 / Basic

x가 2일 때 x의 제곱을 미분하면 4입니다. 같은 계산 그래프를 새로 만들어 역전파를 두 번 하되 기존 기울기를 남기면 8이 쌓일 수 있습니다.

At x = 2, the derivative of x squared is four. Rebuilding the graph and running backpropagation twice can accumulate eight if the old gradient remains.

작은 묶음 여러 개를 합쳐 학습한다면 의도한 동작일 수 있습니다. 독립 실험이라면 두 번째 계산 전에 누적값을 확인하세요.

Accumulation can be intentional across small batches. For independent trials, inspect the stored gradient before the second pass.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

누적과 초기화 순서만 바꾸고 계산 결과가 처음 달라지는 줄을 찾는다.

Change when gradients are cleared and find the first differing value.

[과제 자료 / Exercise material](lessons/01-backprop-optimization.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md) · [용어 사전](glossary.md)

## 1. 무엇을 배우는가

딥러닝은 특징을 만드는 층의 파라미터까지 손실의 기울기로 학습합니다. 순전파 → 역전파 → 옵티마이저 갱신을 손계산과 맞춰 본 뒤, 같은 원리를 합성곱(위치 공유) → RNN(시간 공유) → 언어 모델(인과 마스크)로 넓힙니다. 모든 LAB은 python3 하나로 몇 초 안에 끝나고 비용은 0원입니다.

## 2. 첫 실행까지

1. python3 3.10 이상을 확인합니다. 저장소 루트에서 `source ai-models/dl-paper-lab/labs/env.sh && lab_up`을 실행해 `준비 완료`가 나오면 됩니다.
2. 강의를 위에서부터 읽습니다. 각 강의의 `## 5. LAB` 블록을 그대로 복사해 실행하고, 나온 숫자를 예상 출력과 비교합니다.
3. 강의 끝의 확인 문제를 답을 열기 전에 풉니다.

## 3. 순서

| 순서 | 강의 | LAB | 완료 기준 | 모듈 |
| --- | --- | --- | --- | --- |
| 01 | [역전파와 최적화](lessons/01-backprop-optimization.md) | `--show chain·zero-grad·xor·no-zero-grad·optim`, `--lab backprop·optimization` | `dL/dw = 26`을 손으로 구하고, `zero_grad` 누락이 왜 초반엔 빨라 보이는지 설명 | M01–03 |
| 02 | [합성곱과 일반화](lessons/02-convolution-regularization.md) | `--show conv·conv-train·modes·residual`, `--lab convolution` | 필터 기울기 `[6, 9]` 손계산, BatchNorm 평가 모드가 배치와 무관한 이유 설명 | M04–06 |
| 03 | [시퀀스와 어텐션](lessons/03-sequence-attention.md) | `--show rnn·vanish`, `--lab sequence` | teacher forcing과 생성을 따로 보고, 배율 8에서 기울기가 사라지는 이유 설명 | M07–08 |
| 04 | [언어 모델에서 LLM으로](lessons/04-language-model-bridge.md) | `--show lm`, `lab_check` | 한 칸 밀기 표 작성, 잘못된 마스크의 행 합이 1이 아닌 이유 설명 | M09–10 |

모듈별 시간 계획과 논문 읽기 과제는 [커리큘럼](curriculum.md), 논문별 읽을 부분은 [논문 지도](papers.md)에 있습니다.

## 4. 더 해 볼 것

- [LAB 문서의 직접 해 볼 과제](labs/README.md#4-직접-해-볼-과제): ε 바꾸기, 일부러 망가뜨리기, PyTorch로 옮기기, 긴 기억 과제.
- 텐서 라이브러리를 직접 만들며 같은 내용을 더 깊게: [CMU 10-414 DL 시스템](../../ai-mlops/dl-systems/learning-path.md).
- 작은 GPT를 직접 학습: [tiny GPT](../../ai-inference/vllm/gpt2/learning-path.md).

## 5. 마치고 다음으로

[DL→LLM 관문](../roadmap.md)을 확인한 뒤 [LLM 논문 실험](../llm-paper-lab/learning-path.md)으로 넘어갑니다. 04 강의의 "다음 과정으로" 표가 이 코스의 개념이 LLM 과정의 어느 모듈로 이어지는지 보여 줍니다.
