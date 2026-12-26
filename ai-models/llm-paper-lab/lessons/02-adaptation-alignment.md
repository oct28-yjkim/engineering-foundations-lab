# 02. 적응과 정렬 딥다이브 — 무엇을 업데이트하고 무엇을 최적화하나

[← 01 Transformer와 스케일링](01-transformers-scaling.md) · [학습 순서](../learning-path.md) · [다음: 03 효율적 추론 →](03-efficient-inference.md)

[용어 사전](../glossary.md#02-적응과-정렬) · 원문 [P04 LoRA](https://arxiv.org/html/2106.09685v2) · [P05 QLoRA](https://arxiv.org/html/2305.14314v1) · [P06 InstructGPT](https://arxiv.org/html/2203.02155v1) · [P07 DPO](https://arxiv.org/html/2305.18290v3)

모델이 원하는 답을 내도록 학습할 때는 어떤 가중치를 바꿀지, 어떤 답을 더 좋다고 평가할지 정해야 합니다. LoRA는 원래 가중치를 고정한 채 작은 행렬 두 개만 학습합니다. DPO는 사람이 고른 답과 고르지 않은 답을 한 쌍으로 비교해 학습합니다.

모듈: M03 LoRA·QLoRA(5–6주) · M04 SFT·보상 모델·RLHF(7–8주) · M05 DPO(9–10주)

이 강의를 마치면:

- LoRA의 분기형 계산과 병합(merge)형 계산이 같은 함수임을 확인하고, 학습 파라미터 수 `r(d_in + d_out)`을 셉니다.
- NF4 저장과 이중 양자화가 파라미터당 몇 비트를 쓰는지 계산해 QLoRA 논문의 "65B에서 약 3GB 절감"을 다시 얻습니다.
- 길이만 보는 보상 모델이 긴 오답을 고르는 보상 악용(reward hacking) 반례를 만듭니다.
- DPO 손실이 기준 모델과 같을 때 `log 2`이고, chosen 확률을 올리면 줄어드는 방향을 수치 미분으로 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 미세 조정(fine-tuning) | 기성복 수선 | 사전 학습 모델을 과제 데이터로 더 학습 |
| LoRA | 원본은 두고 덧대는 천 | `W0 + (α/r)·B·A`. `A[r, d_in]`, `B[d_out, r]`만 학습 |
| 랭크 r | 덧대는 천의 폭 | 업데이트 행렬의 최대 랭크. 작을수록 파라미터가 적음 |
| 병합(merge) | 덧댄 천을 박음질 | 학습 후 `W0 + (α/r)BA`를 하나로 합쳐 추론 지연 없음 |
| 양자화(quantization) | 사진 압축 | 가중치를 적은 비트로 저장. 계산할 때는 BF16으로 풀어서 곱함 |
| NF4 | 정규분포에 맞춘 16칸 눈금 | 가중치가 정규분포라고 보고 만든 4비트 데이터 타입 |
| 이중 양자화 | 압축 설정값도 압축 | 블록마다 붙는 양자화 상수(FP32)를 다시 8비트로 양자화 |
| 페이지드 옵티마이저 | 넘치면 창고로 | GPU 메모리가 모자랄 때 옵티마이저 상태를 CPU RAM으로 자동 이동 |
| SFT | 모범 답안 베끼기 | 사람이 쓴 시범 답변으로 다음 토큰 예측 학습 |
| 보상 모델(reward model) | 채점관 | 두 답 중 사람이 더 좋아한 쪽에 높은 점수를 주도록 학습한 모델 |
| PPO | 채점관 점수를 따라 연습 | 보상은 높이고 기준 모델에서 너무 멀어지지 않게(KL) 정책을 업데이트 |
| 기준 모델(reference) | 출발점 사진 | 정렬 학습 전 SFT 모델. KL·DPO 비율의 기준 |
| DPO | 채점관 없이 비교 답안으로 바로 학습 | 선호쌍의 정책/기준 로그 확률 비로 만든 손실 |
| 보상 악용(reward hacking) | 채점 기준의 허점 공략 | 보상 점수는 오르는데 실제 목표는 나빠지는 현상 |

## 2. 구조

**그림 2-1. 물리 구조: GPU 한 장에서 QLoRA 학습 메모리 배치**

```mermaid
flowchart TB
    subgraph HOST["학습 서버 (호스트)"]
        subgraph GPU["GPU 1장 (예: 48GB)"]
            W4[("얼린 기본 가중치<br/>NF4 4비트 + 양자화 상수")]
            LA[("LoRA 어댑터 A·B<br/>BF16, 학습 대상")]
            ACT[("활성값·그래디언트<br/>BF16")]
            K["행렬 곱 커널<br/>NF4 → BF16 풀어서 계산"]
        end
        RAM[("CPU RAM<br/>페이지드 옵티마이저 상태")]
        DISK[("디스크<br/>체크포인트·어댑터 파일")]
    end
    W4 -->|"블록 단위로 풀기"| K
    LA -->|"B·A·x 더하기"| K
    K -->|"저장"| ACT
    RAM -.->|"메모리 부족 시 자동 이동"| LA
    LA -->|"어댑터만 저장 (수십 MB)"| DISK
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class K proc
    class W4,LA,ACT,RAM,DISK store
```

**그림 2-2. 논리 구조: SFT·보상 모델·PPO·DPO의 데이터와 모델 관계**

```mermaid
flowchart LR
    DEMO[("시범 답변")] -->|"SFT"| SFT["SFT 모델"]
    PAIR[("선호쌍<br/>y_w > y_l")] -->|"쌍 비교 손실"| RM["보상 모델 r_φ"]
    SFT -->|"복사해 고정"| REF["기준 모델 π_ref"]
    SFT -->|"초기값"| PPO["PPO 정책 π_θ"]
    RM -->|"보상"| PPO
    REF -.->|"KL 제약"| PPO
    SFT -->|"초기값"| DPO["DPO 정책 π_θ"]
    PAIR -->|"로그 확률 비 손실"| DPO
    REF -.->|"기준 로그 확률"| DPO
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class SFT,RM,PPO,DPO proc
    class DEMO,PAIR store
    class REF ctrl
```

| 구성 요소 | 하는 일 | 크기·식 |
| --- | --- | --- |
| 얼린 `W0` | 원래 지식 보존, 그래디언트 없음 | `[d_out, d_in]`. QLoRA는 NF4 + 블록 64개당 상수 1개 |
| LoRA `A`, `B` | 업데이트만 학습 | `r(d_in + d_out)`개. A는 무작위, B는 0으로 시작 → 처음 업데이트는 0 |
| 스케일 `α/r` | 업데이트 크기 조절 | r을 바꿀 때 α를 고정하면 스케일도 바뀜 |
| 보상 모델 | 쌍 비교 확률 | `P(y_w > y_l) = sigmoid(r(x,y_w) − r(x,y_l))`. 상수를 더해도 확률 같음 |
| PPO 목표 | 보상 − KL | `E[r_φ(x,y)] − β·KL(π_θ ‖ π_ref)` |
| DPO 손실 | 보상 모델 없이 선호 학습 | `−log sigmoid(β·[(log π_θ(y_w) − log π_ref(y_w)) − (log π_θ(y_l) − log π_ref(y_l))])` |

논문이 보고한 규모: LoRA는 GPT-3 175B에서 학습 파라미터를 약 10,000분의 1, GPU 메모리를 약 3분의 1로 줄였고(P04 초록), QLoRA는 65B 모델을 48GB GPU 한 장에서 미세 조정했습니다(P05 초록). InstructGPT는 1.3B 모델의 출력이 175B GPT-3보다 사람 평가에서 선호됐다고 보고했습니다(P06 초록). 셋 다 각 논문의 모델·데이터·평가자 조건에서의 결과입니다.

## 3. 동작 흐름

<a id="m03"></a>

### 3-1. LoRA 순전파와 첫 그래디언트

`y = W0·x + (α/r)·B·(A·x)`. 시작할 때 B = 0이므로 업데이트는 0이고, A의 그래디언트도 0입니다(체인 룰에서 B가 곱해짐). B의 그래디언트는 0이 아니므로 첫 스텝에서 B부터 움직이고, 그다음 A가 움직입니다. A와 B를 모두 0으로 두면 둘 다 그래디언트가 0이어서 학습이 시작되지 않습니다.

<a id="m04"></a>

### 3-2. RLHF 세 단계

**그림 2-3. 동작 흐름: InstructGPT의 SFT → 보상 모델 → PPO**

```mermaid
sequenceDiagram
    autonumber
    participant H as 평가자 (사람)
    participant S as SFT 모델
    participant R as 보상 모델
    participant P as PPO 정책
    participant F as 기준 모델 (고정)
    H->>S: 프롬프트별 시범 답변으로 SFT
    S->>H: 프롬프트 하나에 답 여러 개 생성
    H->>R: 답 순위 → 선호쌍으로 쌍 비교 학습
    S->>P: 초기 가중치 복사
    loop PPO 반복
        P->>P: 프롬프트에 답 생성 (rollout)
        P->>R: 답 채점 요청
        R-->>P: 보상 r
        P->>F: 같은 답의 로그 확률 요청
        F-->>P: 기준 로그 확률 → KL 벌점
        P->>P: 보상 − β·KL을 키우도록 업데이트
    end
```

- InstructGPT 본문의 기본 모델은 PPO 그래디언트에 사전 학습 그래디언트를 섞은 **PPO-ptx**입니다. 공개 NLP 데이터셋 성능 하락을 줄이기 위해서입니다.
- 같은 프롬프트에서 나온 비교쌍은 서로 독립이 아닙니다. 프롬프트 20개 × 후보 3개면 쌍은 60개지만 독립 단위는 20개이고, split도 프롬프트 단위로 나눕니다.

<a id="m05"></a>

### 3-3. DPO 한 배치

**그림 2-4. 동작 흐름: DPO 손실 계산**

```mermaid
sequenceDiagram
    autonumber
    participant D as 선호쌍 (x, y_w, y_l)
    participant P as 정책 π_θ (학습)
    participant F as 기준 π_ref (고정)
    participant L as 손실
    D->>P: y_w, y_l의 토큰 로그 확률
    P-->>L: log π_θ(y_w|x), log π_θ(y_l|x) (토큰 합)
    D->>F: 같은 입력
    F-->>L: log π_ref(y_w|x), log π_ref(y_l|x)
    L->>L: z = β·[(정책−기준)_w − (정책−기준)_l]
    L->>L: loss = softplus(−z), dloss/dz = sigmoid(z) − 1
    L-->>P: 그래디언트 (기준 모델에는 흐르지 않음)
```

- 완성 답의 로그 확률은 토큰 로그 확률의 **합**입니다. 평균으로 바꾸면 길이에 대해 다른 목적 함수가 됩니다.
- 프롬프트·패딩 토큰 마스크, EOS 처리, 잘림(truncation) 뒤 chosen과 rejected가 같아진 쌍을 모두 검사해야 합니다.
- 정책 = 기준이면 z = 0, 손실은 `log 2 ≈ 0.693`입니다. 이것이 학습 시작점의 기준값입니다.

## 4. 기능 한눈에

| 기능 | 무엇을 하나 | 대표 식·명령 |
| --- | --- | --- |
| LoRA 분기·병합 | 같은 함수 두 계산 | `W0x + (α/r)BAx` = `(W0 + (α/r)BA)x` |
| 파라미터 장부 | 학습·저장 파라미터 분리 | base `d_out·d_in`, adapter `r(d_in+d_out)` |
| NF4 + 이중 양자화 | 얼린 가중치 저장량 축소 | 4 + 0.127 비트/파라미터 |
| 보상 모델 쌍 확률 | 선호 비교 | `sigmoid(r_w − r_l)` |
| PPO + KL | 보상 따라가되 기준 근처 유지 | `r − β·KL` |
| DPO 손실 | 보상 모델·PPO 없이 선호 학습 | `softplus(−z)` |
| 검사 명령 | 수치 확인 | `lab.py --lab lora`, `--lab dpo`, `paper_checks.py qlora-memory`, `reward` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　저랭크 가중치의 병합 여부 → 출력 오차와 초기 기울기

1. **Skydive에 요청** “이 실습에서 ‘저랭크 가중치의 병합 여부’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 2-1. LoRA 병합 동치와 첫 그래디언트’입니다.
3. **결과 확인** **출력 오차와 초기 기울기**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** LoRA에서 B를 0, A를 무작위로 초기화하는 이유와, 둘 다 0이면 생기는 문제는?

실행기 계획 · 출력 대조 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

준비: 저장소 루트, Python 3.10 이상, 설치 없음, 비용 $0.

### LAB 2-1. LoRA 병합 동치와 첫 그래디언트

`W[2,3]`, `A[1,3]`, `B[2,1]`(r=1, α/r=2)로 분기형과 병합형 출력을 비교하고, B=0에서 A·B 그래디언트를 수치 미분합니다.

```bash
python3 -B ai-models/llm-paper-lab/labs/lab.py --lab lora
```

예상 출력(판정 줄만 비교):

<!-- lab: expect -->
```text
"lab": "lora",
"status": "PASS",
"merge algebra"
"parameter counts"
"initial A/B finite-difference gradients"
```

- `merged_max_error`가 `0.0`: 병합해도 같은 함수입니다.
- `initial_B_zero_gradient_A`는 `[0.0, 0.0, 0.0]`, `initial_B_zero_gradient_B`는 해석해 `[0.16, −1.04]`와 소수 10자리까지 같습니다.
- `base_parameters` 6, `adapter_trainable_parameters` 5: 이 크기에서는 절감이 없습니다. 절감은 `d`가 클 때 `r(2d)` vs `d²`에서 나옵니다(LAB 2-2 마지막 줄).

### LAB 2-2. QLoRA 저장량 계산

65B 모델의 얼린 가중치를 BF16, NF4(블록 64, FP32 상수), NF4 + 이중 양자화(상수를 FP8 블록 256으로 다시 양자화)로 저장할 때 비트와 GB를 계산합니다.

```bash
python3 -B ai-models/llm-paper-lab/labs/paper_checks.py qlora-memory
```

예상 출력:

<!-- lab: expect -->
```text
BF16 가중치                          16.000    130.00
NF4 + FP32 상수(블록 64)               4.500     36.56
NF4 + 이중 양자화                       4.127     33.53
이중 양자화 절감: 0.373 비트/파라미터 = 3.03 GB
LoRA 어댑터 예(d=4096, 32층, q·v, r=8): 학습 파라미터 4,194,304개
PASS: 0.5 → 0.127 비트, 65B에서 약 3GB 절감(QLoRA 본문 수치와 같음)
```

- 상수 비트: FP32 상수 1개를 64개가 나눠 쓰면 `32/64 = 0.5`비트, 이중 양자화는 `8/64 + 32/(64·256) = 0.127`비트입니다. QLoRA 3절의 "0.373비트 절감, 65B에서 약 3GB"와 같습니다.
- 이 표는 얼린 가중치만입니다. 어댑터·옵티마이저 상태·활성값·할당자 여유분은 따로 측정해야 합니다(6절).

### LAB 2-3. 보상 모델의 쌍 비교와 보상 악용

정답 여부와 길이가 다른 후보 3개를 "길이 보상"과 "정답 보상"으로 채점합니다.

```bash
python3 -B ai-models/llm-paper-lab/labs/paper_checks.py reward
```

예상 출력:

<!-- lab: expect -->
```text
길이RM이 고른 답: 긴 오답  /  정답RM이 고른 답: 짧은 정답
쌍 비교 확률 sigmoid(r_w - r_l) = 0.952574, 두 점수에 +5 = 0.952574
프롬프트 20개 x 후보 3개 → 비교쌍 60개, 독립 단위는 프롬프트 20개
PASS: 길이 보상은 긴 오답을 고름(보상 악용), 쌍 확률은 상수 이동에 불변
```

- 보상 모델의 절대 점수는 의미가 없고 **차이**만 의미가 있습니다. 서로 다른 보상 모델의 "5점"을 비교하면 안 됩니다.
- 보상 점수가 오르는데 정답률이 떨어지면 보상 악용입니다. 보상과 함께 정답률·길이·반복·거절률을 따로 기록합니다.

### LAB 2-4. DPO 손실의 기준값과 방향

```bash
python3 -B ai-models/llm-paper-lab/labs/lab.py --lab dpo
```

예상 출력(판정 줄만 비교):

<!-- lab: expect -->
```text
"lab": "dpo",
"status": "PASS",
"reference-relative margin"
"log(2) baseline"
"gradient direction"
"extreme-margin stability"
```

- `policy_equals_reference_loss` = 0.6931…(`log 2`), chosen 로그 확률을 1 올리면 `improved_chosen_loss` = 0.598로 줄어듭니다.
- 그래디언트: chosen −0.1, rejected +0.1 = `∓β/2`(β=0.2, z=0에서 `sigmoid(0) − 1 = −0.5`).
- 차이 ±2000에서도 손실이 `0.0`과 `2000.0`으로 `nan` 없이 나옵니다. `log(sigmoid(z))`를 그대로 계산하면 넘칩니다.
- 직접 해 보기: `lab.py`의 `dpo_loss`에서 chosen과 rejected를 바꾸거나 기준 항을 지우면 어떤 검사가 실패하는지 [07강 LAB 7-1](07-research-capstone.md)에서 확인합니다.

### 확장 과제(선택, GPU)

| 비교 | 바꾸는 것 | 고정할 것 |
| --- | --- | --- |
| Base → LoRA | 어댑터 학습 유무 | 기본 모델·토크나이저, test, 디코딩 |
| 랭크 스윕 | r 또는 α/r 중 하나 | 대상 층, 토큰 예산, seed |
| BF16 LoRA → QLoRA | 기본 가중치 저장 방식 | 데이터, 어댑터 대상, 학습·평가 토큰 |
| SFT → SFT + DPO | 선호 학습 유무 | 같은 SFT 체크포인트에서 시작, 같은 held-out 프롬프트 |

기록: GPU 메모리 할당(allocated)·예약(reserved) 최댓값, 스텝 시간, 처리량, 검증 과제 품질. NaN·OOM·어댑터 미연결·기본 가중치가 학습된 실수·잘못된 챗 템플릿은 실패로 남깁니다. β는 test가 아닌 dev로 고릅니다.

통과 기준: 병합 동치와 얼린 가중치가 검증되고, 저장 dtype과 계산 dtype을 구분하며, 보상은 올랐는데 정답률이 떨어지는 반례를 잡아냅니다. 제출물은 파라미터·메모리 장부, 목적 함수 분해, 누출 검사, 보상 악용 반례, 수치 미분 결과입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 파라미터 감소율 ≠ VRAM 감소율 | 활성값·옵티마이저·임시 버퍼는 그대로 | 메모리를 항목별로 측정 |
| NF4 저장 ≠ 4비트 계산 | 곱하기 전에 BF16으로 풀어서 계산 | 저장 dtype과 계산 dtype을 따로 기록 |
| 단순 int4 반올림은 NF4가 아님 | NF4는 정규분포 분위수 눈금 | 직접 만든 양자화는 "uniform toy quantization"으로 표시 |
| 랭크만 바꾸면 스케일도 바뀜 | `α/r`에서 α를 고정했을 때 | α 고정 실험과 `α/r` 고정 실험은 다른 질문 |
| 페이지드 옵티마이저도 비용이 있음 | CPU↔GPU 페이지 이동 시간 | OOM이 사라져도 스텝 시간을 함께 기록 |
| 보상 점수 ≠ 실제 목표 | 보상 모델은 특정 평가자·프롬프트 분포의 근사 | 정답률·안전 테스트·분포 밖 프롬프트를 따로 평가 |
| 같은 프롬프트의 쌍은 독립이 아님 | 난이도·주제를 공유 | split과 신뢰구간을 프롬프트 단위로 |
| DPO의 β는 KL 상한 보장이 아님 | 목적 함수의 계수일 뿐 | 실제 정책/기준 로그 비를 측정해 기록 |
| 같은 평가자가 학습 라벨과 최종 평가를 다 만듦 | 독립 검증이 아님 | 사람이 검토한 표본이나 정답이 있는 과제 추가 |
| 사람 평가 데이터 수집 | 개인정보·보상·보관 정책 필요 | 기본 LAB은 외부 사람·데이터 전송 없음. 수집 전 방침 결정 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령·방법 |
| --- | --- | --- |
| 학습 첫 스텝에 손실이 전혀 안 변함 | A·B를 모두 0으로 초기화 | 초기화 코드, `lab.py --lab lora`의 B=0 그래디언트 |
| 병합 후 출력이 달라짐 | 병합을 두 번 적용, 스케일 누락 | 분기형·병합형 출력을 같은 입력으로 비교 |
| 기본 가중치 해시가 학습 후 바뀜 | 얼리기(`requires_grad=False`) 누락 | 학습 전후 기본 가중치 해시 비교 |
| QLoRA인데 OOM | 활성값·시퀀스 길이·배치가 큼 | 할당 최댓값을 항목별로, 그래디언트 체크포인팅 여부 |
| DPO 손실이 `nan` | `log(sigmoid(z))`를 직접 계산 | `softplus(−z)`로 계산하는지, `lab.py --lab dpo` 극단값 검사 |
| DPO 손실이 처음부터 `log 2`가 아님 | 정책과 기준이 다른 체크포인트, 템플릿 불일치 | 정책 = 기준에서 z = 0인지 확인 |
| 보상은 오르는데 답이 길어지기만 함 | 보상 악용(길이 편향) | `paper_checks.py reward` 반례처럼 길이·정답을 따로 집계 |

## 확인 문제

1. LoRA에서 B를 0, A를 무작위로 초기화하는 이유와, 둘 다 0이면 생기는 문제는?
2. QLoRA에서 "모든 학습을 4비트로 한다"는 설명이 틀린 이유는?
3. 보상 모델 두 개가 같은 답에 각각 5점과 2점을 줬습니다. 첫 번째 모델이 그 답을 더 좋게 본다고 말할 수 있나요?
4. DPO에서 완성 답의 로그 확률을 토큰 평균으로 계산하면 무엇이 달라지나요?

<details><summary>답 보기</summary>

1. 시작할 때 업데이트 `BA`가 0이라 사전 학습 모델과 같은 출력에서 출발합니다. B의 그래디언트는 0이 아니어서 학습이 시작됩니다. 둘 다 0이면 A·B 그래디언트가 모두 0이라 학습이 시작되지 않습니다.
2. 4비트(NF4)는 얼린 가중치의 **저장** 형식입니다. 행렬 곱은 BF16으로 풀어서 계산하고, 학습하는 어댑터도 BF16입니다.
3. 아닙니다. 쌍 비교 확률은 점수 차이에만 의존하므로 절대 점수는 모델마다 기준이 다릅니다.
4. 길이에 대해 다른 목적 함수가 됩니다. 합은 긴 답일수록 로그 확률이 작아지고, 평균은 그 효과를 지웁니다. 같은 구현의 수치 오차가 아니라 다른 실험입니다.

</details>

---

[← 01 Transformer와 스케일링](01-transformers-scaling.md) · [학습 순서](../learning-path.md) · [다음: 03 효율적 추론 →](03-efficient-inference.md)
