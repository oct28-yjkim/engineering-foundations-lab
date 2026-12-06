# 02. 양자화 — 비트를 줄여 옮길 양을 줄인다

[← 01 프루닝](01-pruning.md) · [학습 순서](../learning-path.md) · [다음: 03 NAS와 증류 →](03-nas-distillation.md)

[용어 사전](../glossary.md#02-양자화) · 원 강의 [Lecture 5 - Quantization I](https://www.youtube.com/watch?v=Qg_3N8pdK9s) (68분), [Lecture 6 - Quantization II](https://www.youtube.com/watch?v=_sHTMuOQY5A) (62분)

**한 줄 요약:** FP32를 INT8로 바꾸면 옮길 바이트가 4배, INT4면 8배 줄어듭니다. 양자화는 **r = S·(q − Z)** 한 줄로 실수를 정수에 대응시키는 일이고, 품질은 **세분도(한 스케일을 몇 개 값이 공유하나)·범위(클리핑)·반올림** 세 가지로 결정됩니다.

이 강의를 마치면:

- FP32·FP16·BF16·FP8(E4M3/E5M2)·FP4(E2M1)의 비트 배치와 용도를 구분합니다.
- 선형 양자화의 S와 Z를 손으로 계산합니다.
- 텐서별·채널별·그룹별 스케일이 4bit·3bit에서 얼마나 차이 나는지 LAB으로 확인합니다.
- PTQ와 QAT, STE가 왜 필요한지 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 양자화 | 줄자 눈금을 굵게 | 연속값을 정해진 몇 개의 수준으로 대응 |
| 스케일 S | 눈금 한 칸의 길이 | 정수 1이 실수로 얼마인지 |
| 영점 Z | 눈금 0의 위치 | 실수 0에 대응하는 정수. 대칭이면 0 |
| 세분도 | 자를 몇 개 쓰나 | 텐서 하나 / 채널마다 / 32~128개 그룹마다 스케일 |
| 클리핑 | 너무 긴 건 끝을 자름 | 범위를 일부러 좁혀 나머지 값의 정밀도 확보 |
| PTQ | 완성품을 포장만 다시 | 학습 후 재학습 없이 양자화 |
| QAT | 포장된 상태로 연습 | 학습 중에 가짜 양자화를 넣어 적응 |
| STE | 계단을 경사로로 착각 | 반올림의 기울기(0)를 1로 통과시키는 트릭 |
| BF16 | 범위는 그대로, 정밀도만 낮춤 | 지수 8bit·가수 7bit. AI는 범위가 더 중요 |

## 2. 구조: 숫자 형식과 양자화 3종

**그림 2-1. 논리 구조: 숫자 형식과 양자화 3종**

```mermaid
flowchart TB
    subgraph 형식
      F32["FP32 = 부호1·지수8·가수23"] --- F16["FP16 = 1·5·10"] --- BF["BF16 = 1·8·7"]
      F8["FP8 E4M3(추론) / E5M2(기울기)"] --- F4["FP4 E2M1: 0, 0.5, 1, 1.5, 2, 3, 4, 6"]
      I8["INT8 −128~127"] --- I4["INT4 −8~7"]
    end
    subgraph 방식
      K["K-means: 정수 인덱스 + FP 코드북<br/>저장만 줄고 연산은 FP"]
      L["선형: r = S(q − Z)<br/>정수 저장 + 정수 연산"]
      B["이진·삼진: 부호만 / {−α,0,+α}<br/>곱셈 제거(XNOR+popcount)"]
    end
```

**그림 2-2. 물리 구조: INT8 행렬곱이 하드웨어를 지나는 길**

```mermaid
flowchart TB
    W[("INT8 가중치<br/>+ 스케일")] --> TC
    X[("INT8 활성값<br/>+ 스케일·영점")] --> TC
    TC["INT8 텐서코어<br/>곱셈"] --> ACC[("INT32 누산기<br/>오버플로 방지")]
    ACC --> RQ["재양자화<br/>스케일 곱해 INT8·FP16으로"]
    RQ --> NX["다음 층 입력"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class TC,RQ proc
    class W,X,ACC store
```

FP4(E2M1)는 0 근처가 촘촘하고 멀수록 성겨서 정규분포 가중치와 잘 맞습니다. Blackwell은 FP4 텐서코어가 FP16의 4배(18 vs 4.5 PFLOPS)입니다.

## 3. 동작 흐름: 정수 행렬곱 한 번

**그림 2-3. 동작 흐름: 정수 행렬곱 한 번**

```mermaid
sequenceDiagram
    autonumber
    participant W as 가중치(오프라인)
    participant X as 활성값(실행 중)
    participant C as 정수 연산기
    W->>W: 채널별 S_W 계산, Z_W = 0(대칭), INT8로 저장
    X->>X: 보정 데이터나 EMA로 범위 → S_X, Z_X
    W->>C: q_W
    X->>C: q_X
    C->>C: Σ q_W·q_X 를 32bit로 누산 (−Z_X·q_W 항은 미리 계산)
    C->>C: × (S_W·S_X / S_Y) = 2^−n·M0 고정소수점 곱 + 시프트
    C-->>X: + Z_Y 해서 다음 층 입력 q_Y
```

편향은 Z_b = 0, S_b = S_W·S_X로 두어 누산값에 바로 더합니다. 이렇게 하면 곱셈·덧셈이 전부 정수가 됩니다.

## 4. 기능 한눈에

### S와 Z 계산

S = (r_max − r_min) / (q_max − q_min), Z = round(q_min − r_min / S).

예: r_max 2.12, r_min −1.08, 2bit(−2~1)이면 S = 3.2/3 ≈ 1.07, Z = round(−2 + 1.01) = −1.

### K-means 양자화와 Deep Compression

4×4 FP32(512bit)를 2bit 인덱스(32bit) + 코드북 4×32bit로 저장하면 160bit, 3.2배입니다. 프루닝(9~13배) → 양자화(27~31배) → 허프만 코딩(35~49배)을 이어 붙인 것이 Deep Compression이고, SqueezeNet과 합치면 AlexNet보다 510배 작고 정확도는 같았습니다. 순서는 프루닝 먼저입니다.

### 세분도와 새 형식

- LLM은 채널별 범위가 최대 100배 차이 납니다("같은 자로 기린과 개미를 잰다"). 텐서별 → 채널별 → 그룹별로 갈수록 정확, 스케일 저장·연산은 늘어납니다.
- VS-Quant: INT4 + 16개당 INT4 스케일 = 4.25bit. MX4 = 부호1·가수2 + 2개당 공유 지수 + 16개당 E8M0 = 4bit. NVFP4도 블록 스케일 계열입니다.

### 범위·반올림

- 활성 범위: 학습 중 EMA, 또는 보정 배치. 클리핑 임계는 KL 최소화(TensorRT), MSE 최소화.
- AdaRound: 최근접 반올림이 최선이 아님. 올림/내림을 학습해 층 출력 오차를 최소화.

### PTQ vs QAT, 이진·삼진

- INT8 PTQ는 큰 모델이면 거의 무손실, MobileNet 같은 작은 모델은 떨어집니다. QAT는 FP 사본을 유지하고 가짜 양자화 + STE로 학습합니다.
- 이진: 메모리 32배, XNOR + popcount로 y = 2·popcount(XNOR(w,x)) − n. 삼진: Δ = 0.7·E\|W\| 임계로 {−α, 0, +α}. 혼합 정밀도는 층마다 비트를 다르게(HAQ, 하드웨어 피드백 RL).

## 5. LAB (복사해 실행)

```bash
source ai-inference/efficient-ai/labs/env.sh
```

### LAB 2-1. 비트·세분도별 품질

가중치만 가짜 양자화(양자화 → 역양자화)해 bpb를 잽니다. `awq`는 06강에서 다룰 활성 인지 스케일 탐색입니다.

```bash
eff quant --method tensor channel group awq
```

예상 출력:

<!-- lab: expect -->
```text
원본 FP32 bpb 1.891  (가중치만 양자화, 블록 Linear 대상)
  비트 방식                         bpb      증가
   8 tensor                   1.892  +0.000
   8 channel                  1.892  +0.000
   8 group32                  1.892  +0.000
   8 awq-group32              1.892  +0.000
   4 tensor                   1.987  +0.095
   4 channel                  1.929  +0.038
   4 group32                  1.916  +0.025
   4 awq-group32              1.920  +0.028
   3 tensor                   2.645  +0.754
   3 channel                  2.153  +0.262
   3 group32                  2.043  +0.152
   3 awq-group32              2.020  +0.129
```

- 8bit는 어떤 방식이든 무손실입니다.
- 4bit에서 텐서 하나짜리 스케일은 눈에 띄게 나쁘고, 채널별·그룹(32개)별로 갈수록 좋아집니다.
- 3bit에서는 차이가 극적입니다. 세분도가 품질을 좌우합니다.

### LAB 2-2. 그룹 크기와 비대칭

```bash
eff quant --bits 4 --method group group-asym awq --group 128
```

예상 출력:

<!-- lab: expect -->
```text
원본 FP32 bpb 1.891  (가중치만 양자화, 블록 Linear 대상)
  비트 방식                         bpb      증가
   4 group128                 1.927  +0.035
   4 group128-asym            1.918  +0.027
   4 awq-group128             1.929  +0.037
```

그룹을 128로 키우면 32보다 나빠집니다(스케일 하나가 더 많은 값을 덮음). 비대칭(영점 Z 사용)은 분포가 한쪽으로 치우친 그룹에서 조금 낫습니다.

### LAB 2-3. CPU에서 INT8은 실제로 빨라지나

`torch.ao.quantization.quantize_dynamic`으로 Linear를 INT8로 바꿔 FP32와 비교합니다(d=1024 → 4096 → 1024 MLP).

```bash
eff int8-speed
```

예상 출력:

<!-- lab: expect -->
```text
토큰     1: FP32    0.89 ms  INT8 동적    0.27 ms  (3.24배)  상대 오차 0.0204
토큰    32: FP32    3.11 ms  INT8 동적    0.87 ms  (3.59배)  상대 오차 0.0268
토큰   512: FP32   21.44 ms  INT8 동적    8.75 ms  (2.45배)  상대 오차 0.0298
가중치 크기: FP32 33.6 MB -> INT8 약 8.4 MB
```

가중치가 4배 작아지고 모든 토큰 수에서 빨라집니다. 배율은 실행마다 1.5~7배 사이로 흔들립니다(CPU 주파수·캐시 상태). 이 CPU는 AVX-512 VNNI 같은 정수 내적 명령이 있어 이득이 큽니다. 오차는 2~3% 수준입니다.

## 6. 제약사항

| 대상 | 제약 | 결과 |
| --- | --- | --- |
| 텐서별 스케일 | 채널 간 범위 차이를 못 따라감 | 4bit 이하에서 품질 급락 |
| 그룹 양자화 | 그룹마다 스케일 저장·역양자화 | 비트당 오버헤드(4.25bit 등), 커널이 복잡 |
| PTQ | 작은 모델·저비트에서 손실 | QAT나 AWQ·GPTQ 같은 보정 기법 필요 |
| INT8 동적 양자화(CPU) | 하드웨어 정수 명령 의존 | 구형 CPU·ARM은 이득이 작을 수 있음 |
| FP4·MX 형식 | 최신 GPU(Blackwell)만 텐서코어 지원 | 이전 세대는 메모리 절약만 |
| 이진·삼진 | 큰 정확도 손실 | 처음부터 그렇게 학습해야 함(BitNet류) |

## 7. 문제 해결

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| 4bit에서 bpb 급등 | 텐서별 스케일, 이상치 | 그룹 32~128, AWQ 스케일 탐색 |
| 3bit가 쓸 수 없는 수준 | 수준이 8개뿐 | 그룹을 더 작게, 중요 채널 보호, QAT |
| `quantize_dynamic` 경고 | PyTorch 버전별 API 이동 | 경고는 무시해도 됨, 결과는 동일 |
| INT8이 FP32보다 느림 | 정수 명령 없는 CPU, 작은 행렬 | `lscpu`로 vnni·avx512 확인, 큰 배치에서 재측정 |

## 8. 확인 문제

1. FP16 비트열 1 10001 1100000000은 십진수로 얼마인가요?
2. r_min = −1, r_max = 3, 4bit 비대칭(0~15)이면 S와 Z는?
3. INT4 + 16개당 INT4 스케일은 원소당 몇 bit인가요?
4. LAB 2-1에서 3bit 텐서별이 3bit 그룹별보다 훨씬 나쁜 이유는?
5. STE가 없으면 QAT에서 무슨 일이 생기나요?

<details><summary>정답 보기</summary>

1. 부호 1(음수), 지수 10001 = 17 − 15 = 2, 가수 1.11₂ = 1.75 → −1.75 × 4 = −7.
2. S = 4/15 ≈ 0.267, Z = round(0 − (−1)/0.267) = round(3.75) = 4.
3. 4 + 4/16 = 4.25bit.
4. 텐서 전체의 최댓값이 스케일을 정해, 작은 값이 많은 채널은 8개 수준 중 1~2개에 뭉개짐.
5. 반올림의 기울기가 거의 모든 곳에서 0이라 가중치가 갱신되지 않음.

</details>
