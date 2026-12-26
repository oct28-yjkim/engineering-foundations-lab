# 05. GPU와 TPU — 언제 느려지고 어떻게 빠르게 하나

[← 이전: 04 어텐션 대안과 MoE](04-attention-alternatives-moe.md) · [학습 순서](../learning-path.md) · [다음: 06 커널과 Triton →](06-kernels-triton.md)

[용어 사전](../glossary.md#05-gpu와-tpu) · 원 강의 Lecture 5 "GPUs, TPUs" (Tatsu Hashimoto) · [슬라이드 PDF](https://github.com/stanford-cs336/lectures/blob/main/lecture_05.pdf) · [영상 재생목록](https://www.youtube.com/watch?v=JuoVZkPBiKk&list=PLoROMvodv4rMqXOcazWaTUHhq-yembLCV) · 과제 [A2 systems](https://github.com/stanford-cs336/assignment2-systems)

GPU가 계산을 끝내고 다음 값을 기다리는 시간이 길다면 무엇을 바꿔야 할까요? 메인 메모리에서 한 번 읽은 값을 칩 안의 빠른 메모리에서 여러 번 쓰도록 계산 순서를 바꿉니다. FlashAttention이 이 방식으로 데이터 이동을 줄이는 과정을 따라갑니다.

이 강의를 마치면:

- SM·워프·블록·스레드와 레지스터·공유 메모리·L2·HBM의 관계를 그립니다.
- 루프라인으로 연산이 메모리 병목인지 계산 병목인지 판정합니다.
- 행렬 크기를 1 늘렸는데 느려지는 "웨이브 양자화"를 계산으로 설명합니다.
- FlashAttention의 타일링·온라인 softmax·재계산을 직접 구현해 일반 어텐션과 같음을 확인합니다(A2).

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| SM | 공장의 작업반 | GPU 안에서 여러 스레드의 명령을 실행하는 연산 장치입니다. 강의에서 비교한 H100은 132개, A100은 108개를 갖춥니다. |
| 워프 | 같은 동작을 하는 32명 조 | 연속된 스레드 32개가 같은 명령을 다른 데이터로(SIMT) |
| 블록 | 작업반 하나에 배정된 일감 | 스레드 묶음. 한 SM에서 실행, 공유 메모리 사용 |
| HBM | 먼 창고 | 전역 메모리 80GB. H100 3.35TB/s |
| SRAM(공유 메모리·L1) | 작업대 | SM 안의 작은 메모리. 약 100배 비싸고 약 8배 빠름 |
| 텐서 코어 | 행렬곱 전용 기계 | 저정밀 행렬곱이 일반 연산보다 10배 이상 빠름 |
| 루프라인 | 속도 상한 그래프 | min(최대 FLOP/s, 대역폭 x 산술 강도) |
| 웨이브 양자화 | 마지막 버스에 한 명만 탐 | 타일 수가 SM 수를 살짝 넘으면 두 번째 웨이브가 거의 빈 채로 돎 |

## 2. 구조

**그림 5-1. 물리 구조: GPU 한 장의 메모리 계층**

```mermaid
flowchart TB
    subgraph GPU["GPU 한 장"]
        subgraph SM1["SM (x132)"]
            REG["레지스터"]
            SH["공유 메모리/L1 (약 228KB)"]
            TC["텐서 코어"]
        end
        L2["L2 캐시 (칩 위, 수십 MB)"]
        HBM["HBM (80GB, 3.35TB/s)"]
        SM1 <--> L2 <--> HBM
    end
    CPU["CPU·호스트 메모리"] <-->|"PCIe"| HBM
```

**그림 5-2. 논리 구조: 커널 실행 단위와 하드웨어 대응**

```mermaid
flowchart LR
    KERNEL["커널 실행 1번"] -->|"나눔"| GRID["grid"]
    GRID -->|"여러 개"| BLOCK["thread block<br/>SM 하나에 배정"]
    BLOCK -->|"32개씩"| WARP["warp<br/>같은 명령 동시 실행"]
    WARP -->|"가짐"| THREAD["thread<br/>레지스터 사용"]
    BLOCK -->|"공유"| SMEM["공유 메모리 타일"]
    AI["산술 강도<br/>FLOPs ÷ 바이트"] -->|"루프라인으로 판정"| BOUND["계산 병목 · 메모리 병목"]
```

TPU도 큰 그림은 같습니다. 행렬곱 유닛(MXU)이 크고 단순한 대신 SM 수가 적고, 칩끼리 토러스 형태로 직접 연결됩니다.

## 3. 동작 흐름: FlashAttention 순전파(한 쿼리 타일)

**그림 5-3. 동작 흐름: FlashAttention 순전파(한 쿼리 타일)**

```mermaid
sequenceDiagram
    autonumber
    participant H as HBM
    participant S as SRAM(SM)
    H->>S: 쿼리 타일 Q_i (64 x d) 읽기
    Note over S: m = −∞, l = 0, O = 0
    loop 키 타일 j = 1..T/64
        H->>S: K_j, V_j 읽기
        S->>S: S_ij = Q_i K_jᵀ / √d (SRAM 안에서만)
        S->>S: m_new = max(m, rowmax S_ij), P = exp(S_ij − m_new)
        S->>S: l = e^(m−m_new)·l + rowsum P, O = e^(m−m_new)·O + P V_j
    end
    S->>H: O_i = O / l, 그리고 L_i = m + log l 만 저장
    Note over H: T x T 점수 행렬은 HBM에 한 번도 안 씀. 역전파는 L로 P를 재계산
```

## 4. 기능 한눈에

| 기법 | 줄이는 것 | 예 |
| --- | --- | --- |
| 연산 합치기(fusion) | 중간 텐서 HBM 왕복 | GeLU 8개 연산 → 커널 1개(06강) |
| 재계산 | 저장할 활성값 | 체크포인팅, FlashAttention 역전파 |
| 저정밀 | 바이트 수, 텐서 코어 사용 | bf16·fp8 |
| 타일링 | 같은 데이터 반복 읽기 | 행렬곱, FlashAttention |
| 메모리 병합(coalescing) | 트랜잭션 수 | 워프가 연속 주소를 읽게 배치 |
| 모양 맞추기 | 웨이브·타일 낭비 | 차원을 64·128 배수로(어휘 50257 → 50304) |

| 장치 | SM | bf16 밀집 TFLOP/s | HBM 대역폭 | 가속기 강도 |
| --- | --- | --- | --- | --- |
| A100 80GB | 108 | 312 | 2.0TB/s | 약 156 |
| H100 SXM | 132 | 989 | 3.35TB/s | 약 295 |
| B200 | 148 | 약 2,250 | 8TB/s | 약 280 |

B200 값은 NVIDIA 공개 사양 기준 근삿값입니다. 강의 코드는 B200의 밀집 bf16을 사양표 희소 값의 절반으로 계산합니다.

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　연산량 대비 메모리 이동량 → 계산과 전송 중 느린 쪽

1. **Skydive에 요청** “이 실습에서 ‘연산량 대비 메모리 이동량’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 5-1. 루프라인 판정’입니다.
3. **결과 확인** **계산과 전송 중 느린 쪽**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** GPU의 계산 성능이 메모리 대역폭보다 빨리 늘면 어떤 종류의 연산이 점점 손해를 보나요?

실행기 계획 · 출력 대조 3 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

비용 0원. A2 원판은 Triton으로 GPU 커널을 쓰지만, 여기서는 같은 알고리즘을 PyTorch float64로 구현해 수학이 맞는지 확인합니다.

### LAB 5-1. 루프라인 판정

```bash
source ai-models/cs336/labs/env.sh
cs336 intensity --hw A100
cs336 intensity --hw B200
```

장치가 바뀌어도 ReLU·GeLU·행렬-벡터는 메모리 병목, 큰 행렬곱만 계산 병목인 구도는 그대로입니다.

### LAB 5-2. 웨이브 양자화

```bash
source ai-models/cs336/labs/env.sh
cs336 wave --hw A100
cs336 wave
```

예상 출력:

<!-- lab: expect -->
```text
A100(108 SM) 1792x1792 행렬, 타일 256x128: 타일 98개 → 웨이브 1번, 마지막 웨이브 SM 사용률 91%
A100(108 SM) 1793x1793 행렬, 타일 256x128: 타일 120개 → 웨이브 2번, 마지막 웨이브 SM 사용률 11%
H100(132 SM) 1793x1793 행렬, 타일 256x128: 타일 120개 → 웨이브 1번, 마지막 웨이브 SM 사용률 91%
```

강의 그래프의 "1792는 빠르고 1793은 느리다"가 A100에서는 타일 수 108 경계를 넘는 문제였습니다. 같은 크기도 H100(132 SM)에서는 문제가 아닙니다.

### LAB 5-3. 타일링의 효과

```bash
source ai-models/cs336/labs/env.sh
cs336 tiling
```

예상 출력:

<!-- lab: expect -->
```text
타일    1: 입력 원소당 HBM 읽기    4096번, 총     256.0 GiB(bf16)
타일   64: 입력 원소당 HBM 읽기      64번, 총       4.0 GiB(bf16)
타일  128: 입력 원소당 HBM 읽기      32번, 총       2.0 GiB(bf16)
```

### LAB 5-4. FlashAttention-2 직접 구현(A2 문제)

```bash
source ai-models/cs336/labs/env.sh
py ai-models/cs336/labs/a2/flash.py check
py ai-models/cs336/labs/a2/flash.py memory
```

예상 출력:

<!-- lab: expect -->
```text
T=200, d=64, 타일 64x64, float64
순전파 최대 오차   8.88e-16
dQ 최대 오차      1.11e-15
dK 최대 오차      2.66e-15
dV 최대 오차      4.44e-15
결과: 일반 어텐션과 같음
B=4, 헤드=16, T=4096, fp32
일반 어텐션: 점수 행렬 T x T  =     4096.0 MiB (softmax 결과까지 저장하면 2배)
Flash      : 타일 64 x 64     =      1.000 MiB + L(T) 1.000 MiB
CPU 실측 T=1024 일반                  80.3 ms
CPU 실측 T=1024 타일(파이썬 루프)        4408.1 ms
```

T=200은 64로 나누어떨어지지 않아 마지막 타일 처리까지 검사합니다. CPU에서 타일 버전이 느린 것은 정상입니다. 이득은 GPU에서 타일이 SRAM에 머물 때 생깁니다. 과제 원판은 이 forward를 Triton 커널로 옮기고, 인과 마스크·역전파까지 Triton으로 작성해 PyTorch 구현과 속도를 비교합니다.

## 6. 제약사항

| 대상 | 제약 | 결과·대응 |
| --- | --- | --- |
| HBM 대역폭 | 계산보다 느리게 성장 | 메모리 이동 최소화가 알고리즘의 핵심 |
| SRAM | SM당 수백 KB | 타일 크기 상한, 헤드 차원이 크면 타일이 작아짐 |
| 워프 분기 | if 분기 시 두 경로 모두 실행 | 분기 없는 코드, 마스크 연산 |
| 모양 | 64·128 배수가 아니면 텐서 코어 효율↓ | 차원 패딩 |
| 웨이브 | 타일 수가 SM 배수를 살짝 넘으면 손해 | 타일 크기·배치 조정 |
| 이 LAB | CPU float64 | 정확성만 검증, 속도 수치는 GPU에서 다름 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| 행렬 크기를 조금 키웠더니 확 느려짐 | 웨이브·타일 경계 | 64 배수로 패딩 |
| 원소별 연산이 행렬곱보다 오래 걸림 | 메모리 병목, 커널 여러 개 | 합치기(torch.compile, Triton) |
| Flash 구현 출력이 조금 다름 | 온라인 softmax에서 이전 O를 재스케일하지 않음 | e^(m−m_new) 곱하기 |
| 역전파가 틀림 | P 재계산에 L 대신 다른 값 사용 | P = exp(S − L) |

## 8. 확인 문제

1. GPU의 계산 성능이 메모리 대역폭보다 빨리 늘면 어떤 종류의 연산이 점점 손해를 보나요?
2. A100에서 1793x1793 행렬곱이 1792보다 느린 이유를 타일 수로 설명하세요.
3. FlashAttention이 FLOPs는 오히려 늘리는데(재계산) 더 빠른 이유는?
4. 온라인 softmax에서 m(최댓값)을 갱신할 때 이전 누적값에 e^(m−m_new)를 곱하는 이유는?
5. 어휘 50257을 50304로 늘리는 관행의 목적은?

<details><summary>정답 보기</summary>

1. 산술 강도가 낮은 연산(원소별 연산, 정규화, softmax)입니다. 메모리 병목이라 계산 성능 향상의 혜택을 못 받습니다.
2. 타일 256x128 기준 1792는 98개(108 SM에 1웨이브), 1793은 경계를 넘어 120개가 되어 2웨이브가 필요한데 두 번째 웨이브는 12개뿐이라 SM 대부분이 놉니다.
3. 병목이 계산이 아니라 HBM 왕복이기 때문입니다. T x T 행렬을 HBM에 쓰고 읽는 비용이 재계산 비용보다 훨씬 큽니다.
4. 이전 블록의 exp는 옛 최댓값 기준이라, 새 최댓값 기준으로 맞추려면 e^(m−m_new)만큼 줄여야 합니다.
5. 64(또는 128)의 배수로 맞춰 텐서 코어와 타일이 낭비 없이 돌게 합니다.

</details>
