# 손계산과 연결하는 수학 검산 LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 행렬과 확률 계산이 모델의 입력을 점수로 바꾸는 과정을 이해합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 작은 벡터를 손으로 계산한 뒤 코드의 모양과 원소별 값, 단위를 비교하세요. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 학습 순서](../learning-path.md) · [수학 시작](../README.md) · [12문항 진단](../diagnostic.md) · [용어 사전](../glossary.md)

| 칸 | 내용 |
| --- | --- |
| 목적 | 강의의 손계산(내적·행렬 곱·투영, 연쇄법칙, Bayes·분산·NLL, 경사 하강법·log-sum-exp)을 다른 숫자와 잘못된 입력으로 다시 확인 |
| 관련 강의 | [01 벡터·행렬](../lessons/01-vectors-matrices.md) · [02 미분·연쇄법칙](../lessons/02-derivatives-chain-rule.md) · [03 확률·통계](../lessons/03-probability-statistics.md) · [04 최적화·수치 계산](../lessons/04-optimization-numerics.md) |
| 구조 | `python3` 프로세스 하나가 `lab.py`를 실행하고 JSON 한 줄을 표준 출력에 씀. 파일·네트워크·설치 없음. 메모리 배치는 [그림 1-2](../lessons/01-vectors-matrices.md#2-구조), float64 한 칸은 [그림 3-3](../lessons/03-probability-statistics.md#2-구조) |
| 제약 | Python 3.10 이상 표준 라이브러리, CPU, 1분 이내, 비용 $0. 작은 입력의 수식 검산이며 모델 학습·대규모 행렬 성능·실데이터 통계를 검증하지 않음 |

## 1. 실행

저장소 루트에서 실행합니다.

```bash
python3 -B ai-models/math/labs/lab.py --lab all
python3 -B ai-models/math/labs/lab.py --lab derivatives
python3 -B -m unittest discover -s ai-models/math/labs -p test_lab.py -v
```

`--lab`에는 `vectors`, `derivatives`, `probability`, `optimization`, `all`만 씁니다. 결과의 `expected`와 `observed`를 비교하고, 차이가 허용되는 이유(부동소수점 오차 등)를 설명할 수 있어야 합니다.

강의 문서의 명령 블록 전체(강의마다 LAB 5개)를 공통 러너로 실행하고 예상 출력과 비교합니다(규격: [LAB 표준](../../../foundations/lab-standard.md)).

```bash
python3 scripts/lab_run.py ai-models/math               # 강의 01~04 블록 20개 + lab_check
python3 scripts/lab_run.py ai-models/math 03            # 03 강의만
python3 scripts/lab_run.py ai-models/math --mode smoke  # lab_up → lab_check → lab_down
```

환경 함수는 `source ai-models/math/labs/env.sh` 후 `lab_up`(python3 3.10 이상 확인), `lab_check`(실험 4개 PASS 확인), `lab_down`(정리할 것 없음)입니다.

## 2. 실험별로 확인하는 것

| 실험 | 확인하는 값 | 일부러 넣은 반례 | 강의 |
| --- | --- | --- | --- |
| `vectors` | 내적 `[1,2]·[3,-1] = 1`, `X(2×2)·W(2×3)`의 결과 `2×3`, `[3,4]`를 축 `[2,0]`에 투영 = `[3,0]`, 잔차 `[0,4]`와 축의 내적 0 | 길이가 다른 벡터, 비정형 행렬, 0 방향, NaN·boolean 입력 거부 | [01](../lessons/01-vectors-matrices.md#5-lab) |
| `derivatives` | `L(w) = (2w−3)²/2`의 `w=1` 기울기 −2, 공유 경로 `u=2w`, `L=u²+u`의 `w=3` 기울기 26, 두 표본 평균 half-MSE 기울기 `(−1.5, −1)` | h를 `1e-2`~`1e-8`로 바꾼 오차, ReLU 0의 중앙 차분 0.5(도함수 아님) | [02](../lessons/02-derivatives-chain-rule.md#5-lab) |
| `probability` | 부품 10,000개·불량 100개·참양성률 0.9·거짓양성률 0.05에서 `90/(90+495) = 2/13`, `[1,3]`의 분산 1·표본분산 2, 정답 확률 `0.5, 0.25`의 perplexity `√8` | 확률 범위 밖·조건 확률 0 거부 | [03](../lessons/03-probability-statistics.md#5-lab) |
| `optimization` | `(x² + 100y²)/2`의 `(1,1)` 손실 50.5, 학습률 0.01이면 첫 손실 0.49005, 0.03이면 200.47045, 100스텝 뒤 x = `0.99¹⁰⁰` | `exp(1000)` 오버플로, 최댓값을 뺀 log-sum-exp는 유한 | [04](../lessons/04-optimization-numerics.md#5-lab) |

## 3. 값이 다를 때

정답을 먼저 예상하고, 값·크기·단위·계산 순서 중 무엇이 다른지 기록합니다. 허용 오차부터 넓히지 않습니다. 손계산, 코드의 식, 독립 테스트(`test_lab.py`)를 순서대로 대조한 뒤 [진단](../diagnostic.md)의 해당 영역과 강의 확인 문제(R01~R12)로 돌아갑니다. 실제 검사 범위는 [검증 기록](../validation.md)에 있습니다.
