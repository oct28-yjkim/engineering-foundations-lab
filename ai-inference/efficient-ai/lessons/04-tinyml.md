# 04. TinyML — 320KB 안에서 돌리기

[← 03 NAS와 증류](03-nas-distillation.md) · [학습 순서](../learning-path.md) · [다음: 05 트랜스포머와 LLM →](05-transformer-llm.md)

[용어 사전](../glossary.md#04-tinyml) · 원 강의 [Lecture 10 - MCUNet and TinyML](https://www.youtube.com/watch?v=vyd1bFxPjL8) (63분), [Lecture 11 - TinyEngine and Parallel Processing](https://www.youtube.com/watch?v=EHsWS2OYk0g) (75분)

**한 줄 요약:** 마이크로컨트롤러(MCU)는 SRAM 수백 KB, 플래시 1MB, OS·GPU 없음입니다. 가중치는 플래시에, 활성값은 SRAM에 들어가야 하고 **둘 중 하나라도 넘으면 아예 못 돕니다**. MCUNet은 모델(TinyNAS)과 추론 엔진(TinyEngine)을 함께 설계해 이 벽을 넘었고, 핵심 무기는 **피크 활성 메모리 줄이기(패치 추론, in-place 연산)**입니다.

이 강의를 마치면:

- SRAM(활성값)과 플래시(가중치)의 역할을 구분하고 피크 메모리를 계산합니다.
- 모바일에 최적인 모델이 MCU에선 왜 안 맞는지 MobileNetV2로 설명합니다.
- 패치 단위 추론이 피크를 줄이는 원리와 대가(halo 중복 연산)를 설명합니다.
- 루프 재정렬·타일링·언롤링·SIMD·im2col·Winograd가 무엇을 줄이는지 말합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| MCU | 손목시계 속 컴퓨터 | 단일 칩, 저전력(mW), 수 달러 |
| SRAM | 작업대 | 읽고 쓰는 실행 메모리. 활성값이 여기에 |
| 플래시 | 서랍 | 읽기 위주 저장. 가중치·프로그램이 여기에 |
| 피크 메모리 | 작업대가 가장 붐빌 때 | 한 층의 입력 + 출력이 동시에 차지하는 최대 크기 |
| 패치 추론 | 큰 그림을 조각씩 처리 | 앞쪽 층을 공간 패치 단위로 여러 층 통과시킴 |
| halo | 조각 경계의 겹침 | 수용장 때문에 이웃 패치와 겹쳐 계산해야 하는 테두리 |
| 타일링 | 캐시 크기에 맞게 썰기 | 행렬을 작은 블록으로 나눠 캐시 안에서 재사용 |
| SIMD | 한 명령으로 여러 칸 | NEON vmulq_f32 = float 4개 동시 곱 |
| im2col | 콘볼루션을 행렬곱으로 | 수용장을 행으로 펼쳐 빠른 GEMM 재사용 |

## 2. 구조: MCUNet = TinyNAS + TinyEngine

**그림 4-1. 논리 구조: MCUNet = TinyNAS + TinyEngine**

```mermaid
flowchart LR
    subgraph 제약["MCU 제약"]
      S["SRAM 256~320KB<br/>활성값(동적, 피크가 중요)"]
      FL["플래시 1MB<br/>가중치(정적)"]
    end
    N["TinyNAS<br/>① 메모리 제약에 맞는 탐색 공간(해상도 R, 폭 W)<br/>② one-shot 슈퍼넷 + 진화 탐색"] --> M["모델"]
    E["TinyEngine<br/>패치 추론·in-place depthwise·연산별 레이아웃<br/>코드 생성(인터프리터 없음)"] --> M
    M --> S & FL
```

**그림 4-2. 물리 구조: STM32F746 마이크로컨트롤러에 모델이 놓이는 곳**

```mermaid
flowchart TB
    subgraph MCU["STM32F746 (Cortex-M7)"]
        CPU["Cortex-M7 코어<br/>TinyEngine 커널 실행"]
        SRAM[("SRAM 320KB<br/>활성값·패치 버퍼 (읽기·쓰기)")]
        FL[("플래시 1MB<br/>가중치·코드 (읽기 전용)")]
    end
    CAM["카메라 입력"] --> SRAM
    FL --> CPU
    SRAM <--> CPU
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class CPU proc
    class SRAM,FL store
    class CAM ext
```

규모 차이: 클라우드 대비 활성 메모리 1.3만 배, 저장 10만 배 작습니다. STM32F746 = SRAM 320KB·플래시 1MB, Arduino Nano 33 BLE Sense = 256KB·1MB.

## 3. 동작 흐름: 패치 단위 추론

**그림 4-3. 동작 흐름: 패치 단위 추론**

```mermaid
sequenceDiagram
    autonumber
    participant I as 입력 이미지(큰 특징맵)
    participant P as 패치 구간(앞쪽 층들)
    participant L as 일반 구간(뒤쪽 층들)
    I->>P: 왼쪽 위 패치 + halo만 꺼냄
    P->>P: 여러 층을 패치 단위로 통과 (작은 커널 위주)
    P-->>L: 출력 패치를 제자리에 저장
    I->>P: 다음 패치 ... 반복 (2×2면 4번)
    P->>L: 모든 패치 완료 → 작아진 특징맵
    L->>L: 층 단위로 일반 실행
    Note over I,L: 피크 메모리 약 4배 감소. 대가는 halo 중복 연산 → 앞쪽엔 작은 커널, 뒤쪽에 큰 커널(수용장 재분배)
```

## 4. 기능 한눈에

### 왜 모바일 모델이 MCU에 안 맞나

MobileNetV2는 ResNet18보다 파라미터가 훨씬 작지만 피크 활성값은 약간 더 크고, MCU 한도의 22배입니다(INT8로도 초과). 블록 간 메모리 사용이 들쭉날쭉해 피크가 평균의 2배입니다. TinyNAS가 찾은 모델은 블록 간 메모리가 고릅니다.

### TinyNAS의 탐색 공간 고르기

모바일 공간(R=224, W=1.0)을 그대로 쓰지 않고, 해상도·폭 배수 조합마다 "메모리 제약을 만족하는 모델들의 FLOPs 분포"를 비교해 FLOPs가 높은 공간을 고릅니다(같은 메모리에서 연산을 많이 쓰는 모델이 대체로 정확). SRAM이 고정이면 폭을 키울 때 해상도를 낮춥니다.

### 결과

MCU에서 ImageNet top-1 70%+를 처음 달성, MCUNetV2는 Visual Wake Words 90%를 약 30KB SRAM으로 유지(V1 대비 4배↓). 응용: 시각 웨이크워드(사람 유무), 마스크·사람 검출(해상도 민감, 160 사용), 키워드 스포팅(주파수 특징 + CNN), 오토인코더 이상 탐지, 256KB 안 기기 내 학습.

### 추론 엔진 최적화(모두 수학적으로 같은 결과)

| 기법 | 무엇을 줄이나 | 강의 수치 |
| --- | --- | --- |
| 루프 재정렬 i-k-j | 캐시 미스(B를 행 방향으로) | 약 12배 |
| 타일링 | 캐시 밖 왕복(작업 집합 ≈ 타일²) | 24s → 1.2s |
| 언롤링 | 분기·포인터 증가 오버헤드 | 4배 언롤 → 약 3배 |
| SIMD(SSE, NEON) | 명령 수 | 128bit = float 4개 |
| 멀티스레드(pthread, OpenMP) | 코어 유휴 | 행 구간 분배 |
| CUDA 공유 메모리 타일 | 글로벌 메모리 왕복 | 텐서코어는 CUDA 코어의 약 60배 |
| im2col / implicit GEMM | 콘볼루션 전용 코드 | 펼치면 메모리 중복 → 펼치지 않고 읽기 |
| in-place depthwise | 피크 활성 2·C·H·W → (1+C)·H·W | 약 절반 |
| 레이아웃 NHWC / NCHW | pointwise는 채널 연속, depthwise는 공간 연속 | 연산마다 선택 |
| Winograd F(2×2, 3×3) | 곱셈 36·C → 16·C | 2.25배 |

## 5. LAB (복사해 실행)

```bash
source ai-inference/efficient-ai/labs/env.sh
```

### LAB 4-1. MobileNetV2 층별 활성 메모리

학습 없이 계산만 합니다. 축약한 MobileNetV2 10개 단계의 입력+출력 활성값(INT8, 1바이트)을 더하고, 앞쪽 두 단계를 4×4 패치로 나눠 돌렸을 때의 피크를 함께 봅니다.

```bash
eff tinyml
```

예상 출력:

<!-- lab: expect -->
```text
입력 224x224, INT8(1바이트). 층별 동시 활성값 메모리:
  224x224x3    -> 112x112x32        539 KB
  112x112x32   -> 112x112x16        588 KB  <- 피크
  112x112x16   ->  56x56 x24        564 KB
   56x56 x24   ->  56x56 x24        588 KB  <- 피크
   56x56 x24   ->  28x28 x32        208 KB
   28x28 x32   ->  28x28 x32        196 KB
   28x28 x32   ->  14x14 x64         74 KB
   14x14 x64   ->  14x14 x96        104 KB
   14x14 x96   ->   7x7  x160        54 KB
    7x7  x160  ->   7x7  x320        69 KB
피크 588 KB. 앞쪽 두 단계를 4x4 패치로 나눠 돌리면 그 구간 피크 ≈ 92 KB
MCU 예: STM32F746 SRAM 320KB, 플래시 1MB. 피크가 SRAM보다 크면 아예 못 돌린다.
```

- 피크는 앞쪽(해상도가 큰) 층에서 납니다. 뒤로 갈수록 채널은 늘어도 해상도가 줄어 메모리는 작아집니다.
- 224 입력에서 피크 588KB는 STM32F746(320KB)에 아예 안 들어갑니다. 4×4 패치로 앞쪽을 돌리면 그 구간 피크가 90KB대로 떨어집니다.

### LAB 4-2. 해상도를 낮추면

```bash
eff tinyml --res 160
```

예상 출력:

<!-- lab: expect -->
```text
입력 160x160, INT8(1바이트). 층별 동시 활성값 메모리:
  160x160x3    ->  80x80 x32        275 KB
   80x80 x32   ->  80x80 x16        300 KB  <- 피크
   80x80 x16   ->  40x40 x24        288 KB
   40x40 x24   ->  40x40 x24        300 KB  <- 피크
   40x40 x24   ->  20x20 x32        106 KB
   20x20 x32   ->  20x20 x32        100 KB
   20x20 x32   ->  10x10 x64         38 KB
   10x10 x64   ->  10x10 x96         53 KB
   10x10 x96   ->   5x5  x160        27 KB
    5x5  x160  ->   5x5  x320        35 KB
피크 300 KB. 앞쪽 두 단계를 4x4 패치로 나눠 돌리면 그 구간 피크 ≈ 47 KB
MCU 예: STM32F746 SRAM 320KB, 플래시 1MB. 피크가 SRAM보다 크면 아예 못 돌린다.
```

해상도 224 → 160이면 픽셀 수가 약 절반이라 피크도 절반(300KB)으로, 320KB에 겨우 들어갑니다. TinyNAS가 해상도를 탐색 축으로 둔 이유입니다. 정확도와의 교환은 실제 학습으로 확인해야 합니다.

## 6. 제약사항

| 대상 | 제약 | 결과 |
| --- | --- | --- |
| SRAM | 피크 하나만 넘어도 실행 불가 | 평균이 아니라 최악 층을 봐야 함 |
| 플래시 | 가중치 + 코드 1MB | INT8·INT4 필수, 큰 룩업 테이블 불가 |
| 패치 추론 | halo 중복 연산, 제어 오버헤드 | 앞쪽 몇 층만, 작은 커널과 함께 |
| OS·동적 할당 없음 | 메모리 계획을 컴파일 시점에 | 인터프리터 대신 코드 생성(TinyEngine) |
| im2col | 펼친 행렬이 원본보다 큼 | 메모리 작은 기기에선 implicit GEMM |
| LAB 4-1 | 계산 모형(축약 구조, 정확도 없음) | 실제 배포는 TinyEngine·TFLite Micro로 측정 |

## 7. 문제 해결

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| 모델이 플래시엔 들어가는데 실행 중 멈춤 | 피크 활성값 > SRAM | 해상도·폭 축소, 패치 추론, in-place 연산 |
| 정확도가 해상도 축소로 급락 | 작은 물체(멀리 있는 사람) 소실 | 해상도는 지키고 폭을 줄이거나 패치 추론 |
| 행렬곱이 이론보다 느림 | 캐시 미스(열 방향 접근) | 루프 재정렬, 타일 크기를 캐시에 맞춤 |
| 패치 경계에 이상한 무늬 | halo를 안 넣음 | 수용장만큼 겹쳐서 잘라야 함 |

## 8. 확인 문제

1. 112×112×32 입력을 112×112×16으로 바꾸는 층의 피크 메모리(INT8)는?
2. 3×3 conv 3층을 패치 구간에 넣으면 패치 한 변에 얼마의 halo가 붙나요?
3. 행 우선 저장에서 i-j-k 루프가 느린 이유는?
4. in-place depthwise가 메모리를 절반 가까이 줄이는 원리는?
5. Winograd F(2×2, 3×3)에서 곱셈이 36·C에서 16·C로 줄어드는 이유는?

<details><summary>정답 보기</summary>

1. 112·112·32 + 112·112·16 = 401,408 + 200,704 ≈ 602KB(588KiB). LAB 출력의 피크와 같음.
2. 층마다 양쪽 1씩 → 3층이면 한 변 +6(양쪽 3씩).
3. 안쪽 루프 k가 B를 열 방향으로 건너뛰며 읽어 캐시 줄을 매번 새로 가져옴.
4. depthwise는 채널끼리 섞지 않아 채널 하나 크기의 임시 버퍼에 계산한 뒤 입력 채널 자리에 덮어쓸 수 있음.
5. 입력 4×4 타일과 필터를 변환한 공간에서 원소곱 16번으로 2×2 출력 4개를 한꺼번에 얻음. 변환 행렬은 0·±1·±1/2라 덧셈·시프트로 처리.

</details>
