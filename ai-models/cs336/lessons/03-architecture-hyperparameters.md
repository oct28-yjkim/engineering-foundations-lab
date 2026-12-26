# 03. 구조와 하이퍼파라미터 — 다들 무엇을 똑같이 고르나

[← 이전: 02 자원 계산](02-resource-accounting.md) · [학습 순서](../learning-path.md) · [다음: 04 어텐션 대안과 MoE →](04-attention-alternatives-moe.md)

[용어 사전](../glossary.md#03-구조와-하이퍼파라미터) · 원 강의 Lecture 3 "Architectures, hyperparameters" (Tatsu Hashimoto) · [슬라이드 PDF](https://github.com/stanford-cs336/lectures/blob/main/lecture_03.pdf) · [영상 재생목록](https://www.youtube.com/watch?v=JuoVZkPBiKk&list=PLoROMvodv4rMqXOcazWaTUHhq-yembLCV) · 과제 [A1 basics](https://github.com/stanford-cs336/assignment1-basics)

언어 모델을 만들 때 층 수와 너비는 어디서부터 정하면 좋을까요? 2024~2025년에 나온 밀집 모델 20여 개를 비교해 정규화 층을 두는 위치와 입력 순서를 표시하는 방식에서 어떤 선택이 반복되는지 살펴봅니다.

이 강의를 마치면:

- 원조 트랜스포머(2017)와 현대 변형의 차이 4가지와 각각의 이유를 말합니다.
- d_ff, 헤드 수, 종횡비, 어휘 크기의 "관례 값"을 숫자로 기억합니다.
- 학습 불안정을 잡는 장치(z-loss, QK-norm, 로짓 소프트캡)가 무엇을 막는지 설명합니다.
- A1에서 이 구조를 처음부터 구현하고 CPU에서 학습해 문장을 생성합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 잔차 흐름 | 층마다 메모를 덧붙이는 공용 노트 | 블록의 계산 결과를 원래 입력에 더해 다음 층으로 보냅니다. `x ← x + 블록(x)` |
| 사전 정규화(pre-norm) | 노트는 건드리지 않고 읽을 때만 정리 | x + 블록(Norm(x)). 거의 모든 현대 LM |
| RMSNorm | 평균 빼기를 생략한 LayerNorm | x / RMS(x) · g. 계산·메모리 이동이 적음 |
| SwiGLU | 문지기가 달린 FFN | (SiLU(xW1) ⊙ xW3) W2. 게이트가 성능을 올림 |
| RoPE | 위치마다 벡터를 다른 각도로 돌리기 | 쿼리·키 쌍을 위치 비례 각도로 회전 → 내적이 상대 위치만 반영 |
| GQA | 질문자는 많고 사전은 몇 권만 | 쿼리 헤드 여러 개가 K·V 헤드 하나를 공유. 추론 KV 캐시 절감 |
| z-loss | 점수판 영점이 떠내려가지 않게 | 1e-4·(log Z)². softmax 정규화 상수를 0 근처로 |
| QK-norm | 점수가 폭주하지 않게 미리 눌러 두기 | 쿼리·키에 정규화를 걸고 내적. 어텐션 로짓 폭발 방지 |

## 2. 구조: A1에서 구현하는 블록

**그림 3-1. 논리 구조: A1에서 구현하는 블록**

```mermaid
flowchart TB
    IN["토큰 id"] --> E["임베딩"]
    E --> R0(("잔차 흐름 x"))
    R0 --> N1["RMSNorm"] --> ATT["인과 MHA + RoPE<br/>(편향 없음)"] --> ADD1(("+"))
    R0 --> ADD1
    ADD1 --> N2["RMSNorm"] --> FFN["SwiGLU FFN<br/>d_ff ≈ 8/3·d"] --> ADD2(("+"))
    ADD1 --> ADD2
    ADD2 -->|"층 수만큼 반복"| NF["마지막 RMSNorm"] --> LM["출력층(lm_head)"] --> SM["softmax → 다음 토큰 확률"]
```

**물리 구조: 해당 없음** — 모델 블록과 하이퍼파라미터 선택 강의입니다. 실행 위치는 [05 GPU·TPU](05-gpus-tpus.md)에서 다룹니다.

## 3. 동작 흐름: 한 번의 학습 스텝

**그림 3-2. 동작 흐름: 한 번의 학습 스텝**

```mermaid
sequenceDiagram
    autonumber
    participant D as 데이터(uint16 토큰 배열)
    participant M as 트랜스포머
    participant L as 교차 엔트로피
    participant O as AdamW
    D->>M: 무작위 위치에서 길이 T 조각 B개, 정답 = 한 칸 밀린 조각
    M->>L: 로짓 (B, T, 어휘)
    L->>M: 손실 = −log softmax(정답 로짓), logsumexp로 안정 계산
    M->>O: 역전파 기울기, 전체 노름 1.0으로 자르기
    O->>M: 코사인 학습률(워밍업 후 감소)로 갱신, 가중치 감쇠는 분리 적용
```

## 4. 기능 한눈에

| 선택 | 원조(2017) | 현대 다수 | 이유 |
| --- | --- | --- | --- |
| 정규화 위치 | 사후(post) | 사전(pre), 일부는 양쪽(double norm) | 기울기 흐름 안정, 워밍업 덜 민감 |
| 정규화 종류 | LayerNorm | RMSNorm | 성능 같고 빠름(FLOPs보다 메모리 이동이 절약) |
| 편향 | 있음 | 없음 | 메모리·안정성, 성능 차이 없음 |
| FFN 활성 | ReLU | SwiGLU·GeGLU | 게이트가 일관되게 조금 더 좋음 |
| 위치 | 사인·코사인 절대 | RoPE | 상대 위치, 길이 확장 기법과 궁합 |
| 어텐션 | MHA | GQA, 국소+전역 혼합, QK-norm | 추론 KV 캐시, 긴 문맥, 안정성 |

| 하이퍼파라미터 | 관례 값 | 비고 |
| --- | --- | --- |
| d_ff / d | ReLU 4, GLU 8/3(≈2.67) | GLU는 행렬이 3개라 파라미터를 맞추려고 줄임. T5 11B는 64배였지만 이후 회귀 |
| 헤드 수 x 헤드 차원 | = d (비율 1) | 대부분 지킴, 예외도 성능 문제 크지 않음 |
| 종횡비 d / 층 수 | 100~200 | 너무 깊으면 병렬화 불리, 너무 얕으면 성능 손해 |
| 어휘 | 단일 언어 3~5만, 다국어 10~25만 | 01강 압축률과 연결 |
| 드롭아웃 | 사전학습에선 0 | 데이터가 한 번만 지나가므로 과적합 적음 |
| 가중치 감쇠 | 0.1 근처 | 정규화 목적보다 학습률 스케줄과의 상호작용 때문 |

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　층 수와 은닉 차원 → 파라미터 수와 연산량

1. **Skydive에 요청** “이 실습에서 ‘층 수와 은닉 차원’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 3-1. 관례 값 확인’입니다.
3. **결과 확인** **파라미터 수와 연산량**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** SwiGLU에서 d&#95;ff를 4d가 아니라 8/3·d로 두는 이유는?

실행기 계획 · 출력 대조 3 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

비용 0원. LAB 3-3만 CPU 4코어에서 약 15분 걸립니다(자동 검사에서는 건너뜀).

### LAB 3-1. 관례 값 확인

```bash
source ai-models/cs336/labs/env.sh
cs336 arch
```

예상 출력:

<!-- lab: expect -->
```text
LLaMA-2 7B           d= 4096 d_ff/d=2.69    헤드x헤드차원/d=1.00 d/층=128
LLaMA-2 70B          d= 8192 d_ff/d=3.50    헤드x헤드차원/d=1.00 d/층=102
GPT-3 175B           d=12288 d_ff/d=4.00    헤드x헤드차원/d=1.00 d/층=128
관례: ReLU·GeLU는 d_ff=4d, SwiGLU는 8/3d(≈2.67), 헤드 수 x 헤드 차원 = d, d/층 수 = 100~200
```

### LAB 3-2. z-loss가 막는 것

```bash
source ai-models/cs336/labs/env.sh
cs336 zloss
```

예상 출력:

<!-- lab: expect -->
```text
로짓 평균   0: log Z 평균    7.41 → z-loss(1e-4·log²Z) 0.0055
로짓 평균  10: log Z 평균   17.40 → z-loss(1e-4·log²Z) 0.0303
로짓 평균  50: log Z 평균   57.39 → z-loss(1e-4·log²Z) 0.3294
```

교차 엔트로피는 로짓 전체를 같은 값만큼 옮겨도 변하지 않으므로 log Z가 표류할 수 있고, bf16에서 exp가 넘칩니다. z-loss는 그 표류에만 벌점을 줍니다.

### LAB 3-3. 트랜스포머를 처음부터 학습하고 생성하기(A1 축소판)

01강에서 만든 BPE 위에 데이터 준비 → 과적합 점검 → 본 학습 → 생성 순서로 갑니다.

```bash
source ai-models/cs336/labs/env.sh
py ai-models/cs336/labs/a1/train.py prepare --input $CS336_DATA/a1/tinystories_5M.txt --vocab-size 2000
py ai-models/cs336/labs/a1/train.py train --overfit --steps 200
```

예상 출력:

<!-- lab: expect -->
```text
train: 4,984,361 바이트 → 1,354,119 토큰 (3.68 바이트/토큰)
val: 258,506 바이트 → 70,299 토큰 (3.68 바이트/토큰)
...
비임베딩 파라미터 0.85M | 스텝당 4,096 토큰 | 총 0.8M 토큰
step   100 | train 0.01
step   200 | train 0.00
```

배치 하나에 손실이 0 근처로 떨어지면 모델·손실·옵티마이저 연결이 맞습니다(디버깅 1순위 습관). 이제 본 학습입니다.

<!-- lab: skip reason="CPU 4코어 약 15분 학습" -->
```bash
source ai-models/cs336/labs/env.sh
py ai-models/cs336/labs/a1/train.py train --preset cpu --steps 1500
py ai-models/cs336/labs/a1/train.py generate --prompt "Once upon a time"
py ai-models/cs336/labs/a1/train.py generate --prompt "Once upon a time" --no-cache
```

출력 예시:

```text
비임베딩 파라미터 0.85M | 스텝당 4,096 토큰 | 총 6.1M 토큰
step  1500 | train 2.216 | val 2.425 | ...      (4코어, 다른 작업과 경합해 975초)
저장 .../ckpt/a1.pt | 근사 학습 FLOPs 6ND = 3.14e+13
Once upon a time, there was a little girl named Lily. ...
--- 100토큰 생성, 531.0 토큰/초 (KV 캐시 사용)
--- 100토큰 생성, 195.6 토큰/초 (KV 캐시 끔)
```

과제 원판(어휘 1만, ctx 256, d 512, 4층, 16헤드, 3.28억 토큰)은 B200 1장으로 20~30분, 목표 val 손실 1.45입니다. CPU 권장 축소판은 4천만 토큰·목표 2.00(M4 Max CPU 1시간 22분)입니다. 학습률은 `--lr 1e-2`, `--lr 1e-3`으로 바꿔 발산·느린 수렴을 직접 보세요.

## 6. 제약사항

| 대상 | 제약 | 결과·대응 |
| --- | --- | --- |
| 아키텍처 비교 | 공개 모델은 통제된 비교가 거의 없음 | "다수가 고른 것"은 안전한 기본값이지 증명이 아님 |
| post-norm | 깊어지면 기울기 폭발·워밍업 의존 | pre-norm 또는 양쪽 정규화 |
| SwiGLU | 행렬 3개 | d_ff를 8/3·d로 줄여 파라미터 맞춤 |
| RoPE | 학습 길이를 넘으면 성능 급락 | 위치 보간·YaRN 등으로 확장(09강 추론과 연결) |
| 작은 모델 직관 | 큰 모델과 어텐션·MLP 비율이 다름 | 최종 결정은 스케일링 실험(08강)으로 |
| CPU LAB | 모델·데이터가 원판의 1/100 이하 | 손실 수치보다 곡선 모양과 디버깅 습관을 배움 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| 손실이 초반에 튀고 NaN | 학습률 과대, 워밍업 없음 | 워밍업, 기울기 클리핑 1.0, 학습률 낮추기 |
| 손실이 log(어휘)에서 안 내려감 | 정답을 한 칸 밀지 않음, 마스크 오류 | 과적합 점검으로 먼저 확인 |
| 생성이 같은 단어 반복 | 온도 0·탐욕 디코딩, 학습 부족 | top-p 0.9, 온도 0.8, 더 학습 |
| 어텐션 로짓 폭발(큰 모델) | 쿼리·키 노름 증가 | QK-norm, 로짓 소프트캡 |

## 8. 확인 문제

1. pre-norm이 post-norm보다 안정적인 이유를 잔차 흐름으로 설명하세요.
2. SwiGLU에서 d_ff를 4d가 아니라 8/3·d로 두는 이유는?
3. 사전학습에서 드롭아웃을 쓰지 않는데 가중치 감쇠는 쓰는 이유는?
4. GQA가 학습 FLOPs보다 추론에서 더 이득인 이유는?
5. 과적합 점검(배치 하나로 손실 0 만들기)이 확인해 주는 것과 확인해 주지 않는 것은?

<details><summary>정답 보기</summary>

1. 정규화가 잔차 경로 밖에 있어 원래 신호와 기울기가 층을 건너 그대로 흐릅니다. post-norm은 매 층 정규화가 잔차를 통과시키며 기울기 크기를 바꿉니다.
2. 행렬이 3개(W1, W3, W2)라 같은 파라미터 수를 맞추려면 2/3로 줄여야 합니다(4 x 2/3 = 8/3).
3. 데이터를 한 번만 보므로 과적합보다 과소적합이 문제입니다. 가중치 감쇠는 학습률 스케줄과 상호작용해 최종 손실을 낮추는 최적화 효과로 씁니다.
4. 추론은 KV 캐시를 매 토큰 읽는 메모리 병목이고, GQA는 KV 헤드 수를 줄여 캐시 크기와 읽기량을 줄입니다(09강).
5. 모델·손실·역전파·옵티마이저 배선이 맞는지는 확인합니다. 일반화, 학습률 적절성, 데이터 파이프라인 정상 여부는 확인하지 않습니다.

</details>
