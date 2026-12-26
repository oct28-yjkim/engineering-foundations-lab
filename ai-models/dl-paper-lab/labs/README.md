# DL 논문 실험 LAB — 미분을 검산하고 작은 신경망을 실제로 학습하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 모델의 오차가 기울기를 거쳐 가중치 변경으로 이어지는 과정을 확인합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 같은 입력으로 기울기를 누적한 경우와 초기화한 경우를 비교하고 변화량을 직접 계산하세요. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 학습 순서](../learning-path.md) · [코스 개요](../README.md) · [용어 사전](../glossary.md) · [논문 지도](../papers.md)

| 칸 | 내용 |
| --- | --- |
| 목적 | 역전파·옵티마이저·합성곱·RNN·인과 마스크를 손계산과 같은 숫자로 확인하고, 작은 신경망의 파라미터를 기울기로 실제 갱신 |
| 관련 강의 | [01 역전파와 최적화](../lessons/01-backprop-optimization.md) · [02 합성곱과 일반화](../lessons/02-convolution-regularization.md) · [03 시퀀스와 어텐션](../lessons/03-sequence-attention.md) · [04 언어 모델에서 LLM으로](../lessons/04-language-model-bridge.md) |
| 구조 | python3 프로세스 하나, CPU와 메모리만 사용([01 강의 그림 1-1](../lessons/01-backprop-optimization.md#2-1-물리-구조-학습-한-step이-쓰는-메모리)). 파일·네트워크·GPU·외부 패키지 없음 |
| 제약 | 스칼라 자동미분(텐서·GPU·혼합 정밀도 없음), 합성 데이터만, 실험당 수 초. 논문의 원래 모델·데이터셋·성능 재현이 아님. 비용 0원 |

## 1. 준비와 정리

Python 3.10 이상만 있으면 됩니다(Ubuntu 24.04·Amazon Linux 2023 기본 python3로 동작). 저장소 루트에서 실행합니다.

```bash
source ai-models/dl-paper-lab/labs/env.sh
lab_up      # python3 버전 확인
lab_check   # 실험 4개를 돌려 PASS 4개 확인
lab_down    # 만든 파일이 없어 정리할 것 없음
```

## 2. 명령 두 종류

[lab.py](lab.py)는 두 가지 모드로 실행합니다. 둘 다 시드 `20261005`로 고정돼 같은 숫자가 나옵니다.

| 모드 | 용도 | 출력 |
| --- | --- | --- |
| `--show 이름` | 강의 LAB에서 단계별로 읽기 | 사람이 읽는 표(소수 넷째 자리 등으로 반올림) |
| `--lab 이름` | 판정 | JSON 한 줄(`expected`·`observed`·`scope`·`status`). 실패하면 `ERROR`와 종료 코드 1 |

| `--show` | 강의 | 보여 주는 것 |
| --- | --- | --- |
| `chain` | 01 | 손미분·자동미분·중앙차분 비교, 공유 노드 기울기 합산 |
| `zero-grad` | 01 | `backward()` 두 번이면 기울기 두 배, `zero_grad` 후 원래대로 |
| `xor` | 01 | 2-8-1 MLP의 XOR 학습 곡선과 네 점 예측 |
| `no-zero-grad` | 01 | `zero_grad`를 빼면 초반엔 빠르다가 포화로 멈추는 것 |
| `optim` | 01 | 같은 목적함수에서 SGD 모멘텀과 Adam의 경로 |
| `conv` | 02 | 1D 합성곱 손계산, 필터 기울기 `[6, 9]`, 파라미터 수, 경계에서 깨지는 등변성 |
| `conv-train` | 02 | 필터가 정답 `[0.5, −1, 0.25]`로 학습되는 과정 |
| `modes` | 02 | Dropout·BatchNorm의 학습 모드와 평가 모드 차이 |
| `residual` | 02 | 20층에서 잔차 연결 유무에 따른 입력 기울기 |
| `rnn` | 03 | RNN 학습, teacher forcing 12/12, 생성, 인과성 |
| `vanish` | 03 | 순환 가중치 배율별 시점 기울기(소실·폭발·포화) |
| `lm` | 04 | 다음 토큰 정답 표, NLL·퍼플렉서티, 인과 마스크 어텐션 |

| `--lab` | 실제 학습 | 판정 기준 |
| --- | --- | --- |
| `backprop` | 2-8-1 tanh MLP, 파라미터 33개, SGD 모멘텀 300 step | 33개 전부 중앙차분 오차 < 1e-6, XOR 4/4, 근처 보류 점 8/8, 공유 노드 기울기 13 |
| `optimization` | `(x−1)² + 4(y+2)²`에 SGD 모멘텀·Adam 각 100 step | 최솟점 (1, −2), 손실이 처음의 1% 미만, Adam 첫 갱신, 기울기 누적 4 → 8 → 4 |
| `convolution` | 3칸 필터 + bias, 길이 6 신호 4개, SGD 300 step | 필터 `[0.5, −1, 0.25]`·bias 0.1 복원, 보류 신호 오차 < 1e-4, 경계 반례 |
| `sequence` | 어휘 3·은닉 4 Elman RNN, 파라미터 47개, 전체 BPTT, Adam 100 step | 47개 중앙차분, 보류 시퀀스 12/12, 접두사 출력 불변, 12 step 생성 |

```bash
python3 -B ai-models/dl-paper-lab/labs/lab.py --lab all
python3 -B ai-models/dl-paper-lab/labs/lab.py --show chain
```

`-B`는 `__pycache__`를 만들지 않게 합니다. `--lab all`은 실험 4개를 순서대로 돌리므로 마지막 종료 코드까지 확인합니다.

## 3. 공통 러너와 단위 테스트

강의의 명령 블록을 공통 러너가 실행해 "예상 출력"과 비교합니다(규격: [LAB 표준](../../../foundations/lab-standard.md)).

```bash
python3 scripts/lab_run.py ai-models/dl-paper-lab                # 강의 01~04 전체 + lab_check
python3 scripts/lab_run.py ai-models/dl-paper-lab --mode smoke   # lab_up → lab_check → lab_down
python3 -B -m unittest discover -s ai-models/dl-paper-lab/labs -p 'test_*.py'
```

[test_lab.py](test_lab.py)는 46개 테스트로 다음을 검사합니다.

| 묶음 | 검사 내용 |
| --- | --- |
| 자동미분 | 손계산·독립 수치 미분, 공유 노드 세 경로, 잎 노드 누적과 초기화, 긴 그래프(재귀 한도 없음) |
| 옵티마이저 | SGD 모멘텀·Adam 두 step 손계산, 잘못된 인자 거부, 기울기가 무한대면 거부 |
| 합성곱·RNN | 필터 방향(뒤집지 않음), 가중치 공유 기울기, 이동 경계 반례, 교차 엔트로피 안정성, 접두사 인과성, BPTT 중앙차분 |
| 학습·CLI | 네 실험이 실제로 학습하고 파라미터가 바뀌는지, 결정성, `-O`에서도 같은 결과, 잘못된 선택은 종료 코드 2 |
| `--show` | 모든 화면이 결정적이고 판정 실험과 같은 숫자(기울기 13·`[6, 9]`·12/12·인과 마스크 행 합 1) |

## 4. 직접 해 볼 과제

1. **ε 바꾸기**: `gradient_check`의 ε를 1e-2, 1e-5, 1e-9로 바꿔 오차가 어떻게 변하는지 기록합니다(너무 크면 근사 오차, 너무 작으면 반올림 오차).
2. **일부러 망가뜨리기**: 아래 중 하나를 고친 뒤 어떤 테스트가 실패하는지 보고 되돌립니다.
    - `Value.__mul__`의 `+=`를 `=`로(공유 노드 기울기 덮어쓰기)
    - `train()`의 `zero_grad` 삭제
    - `cross_correlation`에서 필터 뒤집기
    - `RNN.loss`의 정답을 `tokens[:-1]`로(정답 누출)
3. **PyTorch로 옮기기**: 같은 초기값으로 `--lab backprop`의 MLP를 PyTorch에 옮겨 출력 → 기울기 → 한 step → 300 step 순서로 값을 맞춥니다(PyTorch 설치 필요, CPU로 충분).
4. **긴 기억 과제**: RNN에 "3 시점 전 토큰을 출력" 과제를 만들고 지연 거리별 정확도를 기록합니다. LSTM과 비교하려면 [CMU 10-414 RNN 강의](../../../ai-mlops/dl-systems/lessons/09-rnn-lstm.md)의 needle 구현을 씁니다.
