# 01. Transformer와 스케일링 딥다이브 — 마스크 한 줄과 계산 예산 하나

[학습 순서](../learning-path.md) · [다음: 02 적응과 정렬 →](02-adaptation-alignment.md)

[용어 사전](../glossary.md#01-transformer와-스케일링) · 원문 [P01 Attention Is All You Need](https://arxiv.org/html/1706.03762v7) · [P02 GPT-3](https://arxiv.org/html/2005.14165v4) · [P03 Chinchilla](https://arxiv.org/html/2203.15556v1)

**한 줄 요약:** 어텐션(attention)은 `softmax(QKᵀ/√d_k + mask)V` 한 줄이고, 디코더의 정확성은 그중 **mask가 미래 토큰을 softmax 전에 지우는지**에 달려 있습니다. 스케일링은 "계산 예산 C가 정해지면 파라미터 수 N과 학습 토큰 수 D를 어떻게 나눌까"라는 질문이며, Chinchilla는 `C ≈ 6ND`와 손실 근사식 `L̂ = E + A/N^α + B/D^β`로 그 답을 냈습니다.

모듈: M01 어텐션과 in-context learning(1–2주) · M02 compute-optimal 스케일링(3–4주)

이 강의를 마치면:

- 인과 마스크가 맞는지 "미래를 바꿔도 앞 출력이 그대로인가"와 "마스크를 빼면 바뀌는가" 두 검사로 확인합니다.
- `√d_k`로 나누는 이유와 큰 점수에서 최댓값을 빼는 안정화 softmax를 설명합니다.
- 계산 예산이 같을 때 모델을 키우면 토큰이 줄어드는 맞교환(IsoFLOP)을 숫자로 보여 줍니다.
- 발표된 Chinchilla 계수로 최적점을 계산하고, 논문 표와 어긋나는 부분을 찾아 기록합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 어텐션(attention) | 회의에서 누구 말을 얼마나 들을지 정하기 | Query와 각 Key의 내적으로 가중치를 만들고 Value를 가중 평균 |
| Query·Key·Value | 질문·이름표·내용물 | 같은 입력을 세 행렬로 투영한 벡터. `d_q = d_k` |
| 인과 마스크(causal mask) | 시험 중 뒷장 가리기 | 위치 i가 i보다 뒤의 Key를 못 보게 점수를 −∞로 만드는 것 |
| 패딩 마스크(padding mask) | 빈 의자 치우기 | 길이를 맞추려 넣은 패딩 Key 열을 제외 |
| 안정화 softmax | 기준점을 0으로 옮기고 계산 | `exp(s − max s)`로 오버플로를 막음. 결과는 같음 |
| 멀티헤드(multi-head) | 여러 관점의 회의록 | 서로 다른 투영으로 어텐션을 여러 번 하고 이어 붙임 |
| in-context learning | 예시 보고 따라 하기 | 가중치 업데이트 없이 프롬프트 안 예시만으로 과제를 수행 |
| 오염(contamination) | 시험 문제 유출 | 평가 문제가 사전 학습 데이터에 이미 들어 있는 것 |
| 계산 예산 C | 쓸 수 있는 연료 | 학습에 쓰는 총 FLOPs. 근사식 `C ≈ 6ND` |
| IsoFLOP | 같은 연료로 갈 수 있는 경로들 | C를 고정하고 N과 D를 바꿔 손실을 비교하는 실험 |
| compute-optimal | 연비가 가장 좋은 지점 | 정해진 C에서 손실이 최소인 N·D 조합 |

## 2. 구조

**그림 1-1. 논리 구조: 디코더 어텐션 한 층의 계산 순서**

```mermaid
flowchart LR
    X["입력 X<br/>[n, d_model]"] -->|"W_q·W_k·W_v 투영"| QKV["Q, K: [n, d_k]<br/>V: [n, d_v]"]
    QKV -->|"QKᵀ / √d_k"| S["점수 행렬<br/>[n, n]"]
    M["인과 마스크<br/>j > i 이면 −∞"] -->|"softmax 전에 더함"| S
    S -->|"행마다 안정화 softmax"| A["가중치 A<br/>행 합 = 1"]
    A -->|"A · V"| OUT["출력<br/>[n, d_v]"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class QKV,S,A,OUT proc
    class M ctrl
```

**그림 1-2. 논리 구조: 스케일링 변수 사이의 관계**

```mermaid
flowchart LR
    C["계산 예산 C<br/>(FLOPs)"] -->|"C ≈ 6ND로 나눔"| N["파라미터 수 N"]
    C -->|"C ≈ 6ND로 나눔"| D["학습 토큰 수 D"]
    N -->|"A / N^α"| L["손실 근사 L̂<br/>= E + A/N^α + B/D^β"]
    D -->|"B / D^β"| L
    L -->|"dL̂/dN = 0"| OPT["최적점 N_opt, D_opt"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class N,D,L proc
    class C,OPT ctrl
```

**물리 구조: 해당 없음** — 이 강의는 식과 실험 설계(논리)를 다룹니다. LAB은 저장소 루트에서 Python 프로세스 하나로 끝나며 GPU·서버 배치가 없습니다. GPU 메모리 배치는 [03 효율적 추론](03-efficient-inference.md)의 그림 3-1에서 다룹니다.

| 구성 요소 | 하는 일 | 확인할 점 |
| --- | --- | --- |
| 투영 행렬 `W_q·W_k·W_v` | 입력을 Query·Key·Value로 바꿈 | shape: `[d_model, d_k]`, `[d_model, d_v]` |
| `√d_k` 나눗셈 | 내적 분산을 1로 맞춤 | 성분이 평균 0·분산 1이면 내적 분산은 `d_k` → softmax 포화 방지 |
| 마스크 | 볼 수 없는 Key를 −∞로 | **softmax 전**에 더해야 함. 후에 0으로 만들면 행 합이 1이 아님 |
| softmax | 점수를 확률로 | 최댓값을 빼고 지수. 전부 마스크된 행은 정의를 정하거나 거부 |
| 손실 근사식 | N·D로 손실을 예측 | E = 줄일 수 없는 손실, A·B·α·β = 적합한 계수 |
| `6ND` | 학습 FLOPs 근사 | 순전파 2ND + 역전파 4ND. 어텐션의 시퀀스 길이 항은 빠져 있음 |

원 Transformer(P01)는 인코더-디코더이고 오늘의 디코더 전용 모델과 구조가 다릅니다. GPT-3(P02)는 같은 디코더 구조를 키워 few-shot 성능을 측정했고, Chinchilla(P03)는 같은 계산으로 더 작은 모델에 더 많은 토큰을 주는 편이 낫다고 보고했습니다(70B 파라미터·1.4T 토큰).

## 3. 동작 흐름

<a id="m01"></a>

### 3-1. 인과 어텐션 한 행 계산과 두 가지 검사

**그림 1-3. 동작 흐름: 위치 i의 출력을 만들고 마스크를 검사하기**

```mermaid
sequenceDiagram
    autonumber
    participant Q as 위치 i의 Query
    participant K as Key 1..n
    participant M as 인과 마스크
    participant S as 안정화 softmax
    participant V as Value 1..n
    Q->>K: 내적 후 √d_k로 나눔
    K->>M: 점수 n개
    M->>S: j > i 점수를 −∞로 바꿈
    S->>S: 최댓값을 빼고 exp, 합으로 나눔
    S->>V: 가중치 (j > i는 0)
    V-->>Q: 가중 평균 = 출력 i
    Note over Q,V: 검사 1 - 미래 K·V를 크게 바꿔도 출력 1..i는 그대로
    Note over Q,V: 검사 2 - 마스크를 빼면 같은 교란에 출력이 바뀌어야 함
```

1. 점수는 `q_i · k_j / √d_k`입니다. 큰 값(예: 10000)이 있어도 최댓값을 빼면 `exp`가 넘치지 않습니다.
2. 마스크는 softmax **전에** −∞를 더합니다. 그래서 허용된 Key만으로 행 합이 1이 됩니다.
3. 검사 1만 하면 "원래 미래 값이 출력에 영향을 못 주는 입력"에서 잘못된 마스크도 통과합니다. 검사 2(음성 대조군)가 있어야 검사 1이 의미가 있습니다.
4. GPT-3식 in-context learning은 이 계산을 그대로 두고 입력 프롬프트에 예시를 넣습니다. 학습(가중치 변경) 없이 평가합니다.

<a id="m02"></a>

### 3-2. 계산 예산을 N과 D로 나누기

**그림 1-4. 동작 흐름: IsoFLOP 실험과 최적점 계산**

```mermaid
sequenceDiagram
    autonumber
    participant R as 연구자
    participant T as 학습 실행 (N, D 조합)
    participant F as 손실식 적합
    participant H as 남겨 둔 예산 (hold-out)
    R->>R: 예산 C 몇 개를 고정
    loop 예산마다 N을 바꿈
        R->>T: N 선택, D = C / 6N
        T-->>R: 최종 손실
    end
    R->>F: (N, D, 손실) 전부
    F-->>R: E, A, B, α, β
    R->>R: D = C/6N 대입, dL̂/dN = 0
    R->>H: 적합에 안 쓴 예산의 손실 예측
    H-->>R: 예측 오차 (실패도 보고)
```

- 최적 조건은 `α·A·N^−α = β·B·D^−β`이고, 정리하면 `N_opt ∝ C^(β/(α+β))`, `D_opt ∝ C^(α/(α+β))`입니다. α = β이면 N과 D를 같은 비율로 늘립니다.
- 적합 R²가 높아도 범위 밖 예측(외삽)은 따로 검증해야 합니다. 그래서 4단계의 hold-out 예산이 있습니다.
- 한 학습 실행의 체크포인트 여러 개를 독립 실행처럼 세면 불확실성이 작게 보입니다.

## 4. 기능 한눈에

| 기능 | 무엇을 하나 | 대표 식·명령 |
| --- | --- | --- |
| 스케일드 닷 프로덕트 | 점수 계산 | `QKᵀ / √d_k` |
| 인과·패딩 마스크 | 볼 수 없는 Key 제외 | `scores + mask` (−∞) |
| 안정화 softmax | 오버플로 방지 | `exp(s − max s) / Σ` |
| 마스크 검사 | 양성·음성 대조 | `lab.py --lab attention` |
| few-shot 평가 | 예시 수만 바꿔 비교 | zero/one/few-shot, 같은 test split |
| 손실 근사식 | N·D로 손실 예측 | `E + A/N^α + B/D^β` |
| 최적점 계산 | 닫힌 식 vs 격자 탐색 | `paper_checks.py scaling` |

## 5. LAB

준비: 저장소 루트, Python 3.10 이상. 표준 라이브러리만 쓰므로 설치가 없고 비용은 $0입니다. 환경 설명은 [실습 안내](../labs/README.md)에 있습니다.

### LAB 1-1. 인과 마스크의 양성·음성 검사

토큰 3개, head 1개, head 차원 2인 어텐션을 계산하고, 3번째 토큰의 K·V를 크게 바꿨을 때 앞 두 출력이 그대로인지 봅니다.

```bash
python3 -B ai-models/llm-paper-lab/labs/lab.py --lab attention
```

예상 출력(판정 줄만 비교):

<!-- lab: expect -->
```text
"lab": "attention",
"status": "PASS",
"causal prefix invariance"
"future-leak negative control"
"key padding"
"normalization"
```

- `causal_weights`의 위 삼각이 전부 `0.0`이고 각 행 합이 1입니다.
- `causal_prefix_max_error`가 `0.0`(미래를 바꿔도 앞 출력 동일), `unmasked_future_leak`이 약 786(마스크를 빼면 크게 바뀜)입니다. 두 값이 함께 있어야 마스크 검사가 성립합니다.
- `stable_large_logit_probabilities`는 점수 10000·10001에서도 `[0.269, 0.731, 0.0]`입니다. 최댓값을 빼지 않으면 `exp(10001)`이 넘칩니다.

### LAB 1-2. Chinchilla 계수로 최적점 계산하기

P03 부록의 Approach 3 계수(E=1.69, A=406.4, B=410.7, α=0.34, β=0.28)로 Chinchilla와 같은 예산(`6 × 70e9 × 1.4e12`)의 최적점을 닫힌 식과 격자 탐색으로 구하고, 논문 표 A3와 비교합니다.

```bash
python3 -B ai-models/llm-paper-lab/labs/paper_checks.py scaling
```

예상 출력:

<!-- lab: expect -->
```text
예산 C = 6 x 70e9 x 1.4e12 = 5.880e+23 FLOPs
닫힌 식 최적점   N_opt =   32.5B  D_opt =  3.02T  토큰/파라미터 =  92.8
격자 탐색 최적점 N     =   32.5B  (닫힌 식과 차이 0.05%)
N_opt ∝ C^0.452
작은 모델·많은 토큰
최적점
큰 모델·적은 토큰
C=1.71e+24  표 A3 N=  67B D= 4.10T  |  반올림 계수 N= 52.6B D= 5.42T
PASS: 닫힌 식 = 격자 탐색, IsoFLOP 양쪽이 더 나쁨
```

- IsoFLOP 세 줄에서 최적점의 `L_hat`(1.9300)이 양쪽(1.9529, 1.9517)보다 낮습니다. 같은 예산에서 모델만 4배 키우거나 줄이면 손실이 오릅니다.
- 발표된 반올림 계수로 계산하면 토큰/파라미터가 약 93이고, 같은 논문 표 A3의 예측(1.71e24 FLOPs에서 67B)과 최대 23% 어긋납니다. "파라미터당 약 20토큰"이라는 널리 알려진 비율은 Approach 1·2에서 나온 것이며, Approach 3 추정의 불일치는 [Besiroglu et al. 2024](https://arxiv.org/abs/2404.10102)가 재현 시도에서 지적했습니다. 논문 수치는 계수·표·본문을 서로 대조해서 씁니다.
- 직접 해 보기: `chinchilla_optimum()`에 β를 α와 같게(0.34) 넣으면 지수가 0.5가 되어 N과 D가 같은 비율로 늘어납니다.

### 확장 과제(선택, 별도 환경)

모델 다운로드·GPU 학습은 이 저장소 명령이 자동으로 실행하지 않습니다. 직접 할 때는 모델·데이터 라이선스와 자원 상한을 먼저 정합니다.

| 과제 | 바꾸는 것 | 고정할 것 |
| --- | --- | --- |
| few-shot 비교 | 예시 0·1·k개, 올바른/섞인/무관한 예시 | 모델·토크나이저 revision, test split, 디코딩 설정, 예시 선택·순서·샘플링 seed를 따로 |
| 오염 점검 | — | test 문항과 사전 학습 데이터의 중복 여부 기록 |
| 축소 IsoFLOP | 같은 C에서 N 3개 이상 | 토크나이저, 데이터 분포, 옵티마이저, 정밀도. 미완료 실행은 "미실행"으로 |

통과 기준: 마스크를 고의로 빼면 검사가 실패해야 하고, 합성 데이터로 적합한 결과를 실측 스케일링 법칙이라고 부르지 않으며, hold-out 예산에서 틀린 예측도 보고합니다. 제출물은 shape 추적표, 마스크 양성·음성 테스트, 최적점 유도, 적합 잔차와 hold-out 결과입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| LAB 어텐션은 head 1개·토큰 3개 | 식과 마스크 불변식만 보는 크기 | 멀티헤드·학습·토크나이저는 확장 과제로 |
| 패딩 마스크는 Key 열만 지움 | 패딩된 Query의 출력은 0이 되지 않음 | 손실 계산에서 패딩 위치를 따로 제외 |
| 전부 마스크된 행 | softmax 분모가 0 | 이 LAB 구현은 오류로 거부. 라이브러리마다 처리가 다름 |
| 같은 seed여도 결과가 다를 수 있음 | 장치·커널·연산 순서가 다르면 부동소수점 합이 달라짐 | 허용 오차를 실행 전에 정함(float64 작은 배열이면 `1e-10` 수준) |
| `6ND`는 근사 | 어텐션의 시퀀스 길이 항·임베딩이 빠짐 | 긴 시퀀스·작은 모델이면 FLOPs를 직접 계산 |
| 같은 실행 시간 ≠ 같은 FLOPs | 장치 활용률이 다름 | IsoFLOP 표와 같은 실행 시간 표를 따로 |
| 발표 계수는 반올림 값 | α=0.34, β=0.28로 계산한 지수(0.452)가 논문 값 0.46과 다름 | 표·본문·재현 논문과 대조하고 차이를 기록 |
| few-shot 개선은 보장이 아님 | GPT-3 결과는 특정 모델·데이터 조건의 관측 | 개선이 없어도 통제·오차 분석이 완전하면 유효한 결과 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령·방법 |
| --- | --- | --- |
| softmax 결과에 `nan`·`inf` | 최댓값을 빼지 않았거나 전부 마스크된 행 | `lab.py --lab attention`의 `stable_large_logit_probabilities`와 비교 |
| 미래 교란 검사는 통과하는데 마스크가 틀림 | 교란이 출력에 영향을 못 주는 입력(모든 V가 같음 등) | 마스크를 뺀 대조군에서 출력이 바뀌는지 확인 |
| 행 합이 1이 아님 | softmax 후에 마스크 위치를 0으로 만듦 | 마스크를 softmax 전에 −∞로 더했는지 코드 확인 |
| 최적점이 논문과 다름 | 반올림 계수, 다른 FLOPs 근사, 다른 Approach | `paper_checks.py scaling`의 표 A3 비교 줄 |
| 적합은 좋은데 예측이 틀림 | N 범위가 좁거나 D가 고정 | hold-out 예산 오차, N·D를 모두 바꾼 데이터인지 |
| `python3: command not found` | Python 미설치 | Ubuntu `sudo apt-get install -y python3`, AL2023 `sudo dnf install -y python3` |

## 확인 문제

1. 인과 마스크 검사에서 "미래를 바꿔도 앞 출력이 같다"만 확인하면 안 되는 이유는 무엇인가요?
2. 마스크를 softmax 후에 적용하면 무엇이 틀어지나요?
3. α = β이면 계산 예산이 4배가 될 때 N_opt와 D_opt는 각각 몇 배가 되나요?
4. LAB 1-2에서 발표 계수로 계산한 토큰/파라미터 비율이 "약 20"과 다른 이유를 어떻게 설명하고 기록해야 하나요?

<details><summary>답 보기</summary>

1. 입력에 따라 미래 값이 원래 출력에 영향을 못 줄 수 있습니다(예: 모든 V가 같음). 마스크를 뺀 대조군에서 같은 교란이 출력을 바꾸는 것을 함께 보여야 검사가 마스크를 실제로 시험합니다.
2. 미래 위치의 가중치를 0으로 만들어도 남은 가중치 합이 1보다 작아집니다. 분모에 미래 점수가 이미 들어갔기 때문입니다.
3. 지수가 β/(α+β) = 0.5이므로 둘 다 2배입니다.
4. "파라미터당 약 20토큰"은 Approach 1·2 결과이고, Approach 3의 발표 계수는 반올림돼 있으며 같은 논문의 표 A3와도 어긋납니다. 사용한 계수·출처·차이를 적고 재현 논문(Besiroglu et al. 2024)의 지적을 함께 기록합니다.

</details>

---

[학습 순서](../learning-path.md) · [다음: 02 적응과 정렬 →](02-adaptation-alignment.md)
