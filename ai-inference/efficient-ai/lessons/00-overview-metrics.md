# 00. 개요와 효율 지표 — 무엇을 줄이고 무엇을 재나

[학습 순서](../learning-path.md) · [다음: 01 프루닝 →](01-pruning.md)

[용어 사전](../glossary.md#00-개요와-효율-지표) · 원 강의 [Lecture 1 - Introduction](https://www.youtube.com/watch?v=tY75czj43_4) (63분), [Lecture 2 - Basics of Neural Networks](https://www.youtube.com/watch?v=CzGTQseaM38) (58분)

채팅창에 긴 질문을 붙여 넣으면 잠시 후 답변이 조금씩 나타납니다. 모델이 질문을 한꺼번에 읽을 수 있다면, 답변도 한꺼번에 써 주면 좋을 텐데 왜 기다려야 할까요?

질문의 뒷부분은 이미 주어져 있습니다. 반면 답변의 다음 조각은 방금 어떤 말을 썼느냐에 따라 달라집니다. 모델이 다루는 글 조각을 **토큰**이라고 합니다. 질문을 한꺼번에 읽는 단계가 `prefill`, 지금까지 쓴 답변에 토큰을 하나씩 덧붙이는 단계가 `decode`입니다.

서로 다른 사람의 답변이라면 한 번에 한 조각씩 같이 만들 수 있습니다. 실습에서는 CPU로 작은 GPT를 학습한 뒤, 한 사람과 여덟 사람의 요청을 처리할 때 걸린 시간을 비교합니다. 전체가 초당 더 많은 글을 써도 내 답변이 더 빨라질지는 따로 확인해 보세요.

이 강의를 마치면:

- 지연(latency)과 처리량(throughput)이 왜 서로 환산되지 않는지 예로 설명합니다.
- FC·Conv 층의 파라미터 수와 MAC을 손으로 셉니다.
- 파라미터 수와 피크 활성값 메모리가 다른 문제임을 MobileNetV2 예로 설명합니다.
- LAB 모델을 학습하고 prefill과 decode의 속도 차이를 직접 잽니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 지연(latency) | 손님 한 명이 기다리는 시간 | 입력 하나가 들어와 결과가 나올 때까지 걸린 시간 |
| 처리량(throughput) | 가게가 한 시간에 받는 손님 수 | 단위 시간당 처리한 입력·토큰 수 |
| MAC | 곱하고 더하기 한 번 | 두 수를 곱해 기존 값에 더하는 연산입니다. `a ← a + b·c`를 한 번 수행하면 1 MAC, 2 FLOP입니다. |
| FLOPs / FLOPS | 총 작업량 / 작업 속도 | 연산 총량 / 초당 연산 |
| 파라미터 | 저장해 둔 레시피 | 가중치·편향. 저장 공간과 매 스텝 읽는 양을 결정 |
| 활성값 | 조리 중인 재료 | 층의 입력·출력. 피크(동시에 살아 있는 최대량)가 중요 |
| 메모리 bound | 장보기가 느려서 요리가 멈춤 | 연산 장치가 데이터를 기다리는 상태 |
| compute bound | 요리사 손이 모자람 | 데이터는 충분한데 연산이 한계 |
| bpb | 글자당 비트 | bits per byte. LAB 품질 지표, 낮을수록 좋음 |

## 2. 구조: 이 코스가 다루는 세 덩어리

**그림 0-1. 논리 구조: 이 코스가 다루는 세 덩어리**

```mermaid
flowchart LR
    A["효율 추론<br/>프루닝·양자화·NAS·증류"] --> D["배포 대상<br/>클라우드(수십~수백 GB)<br/>모바일(4~10 GB)<br/>MCU(수백 KB SRAM, 1 MB 플래시)"]
    B["효율 학습<br/>분산 학습·기울기 압축<br/>기기 내 학습"] --> D
    C["응용별 최적화<br/>LLM·장문맥·ViT·디퓨전·비디오"] --> D
    E["원칙: 알고리즘 ↔ 시스템 공동 설계<br/>계산은 싸고 데이터 이동은 비싸다"] -.-> A & B & C
```

**그림 0-2. 물리 구조: 연산 한 번과 데이터 이동 한 번의 에너지 (45nm, Horowitz)**

```mermaid
flowchart TB
    subgraph CHIP["칩 안"]
        ALU["연산기<br/>32bit 정수 덧셈 0.1pJ · FP 덧셈 0.9pJ · 정수 곱 3pJ"]
        SR[("온칩 SRAM·레지스터<br/>작고 가까움")]
    end
    DR[("DRAM<br/>32bit 읽기 640pJ")]
    SR -- "가까운 읽기" --> ALU
    DR -- "먼 읽기 = 연산의 수백 배 에너지" --> SR
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class ALU proc
    class SR,DR store
```

에너지 수치(45nm 기준, Horowitz)가 원칙의 근거입니다. 32bit 정수 덧셈 0.1pJ, FP 덧셈 0.9pJ, 정수 곱 3pJ인데 DRAM 읽기는 640pJ입니다. 두 자릿수 차이라서 "덜 계산"보다 "덜 옮기기"가 먼저입니다.

## 3. 동작 흐름: 지연은 어떻게 결정되나

**그림 0-3. 동작 흐름: 지연은 어떻게 결정되나**

```mermaid
sequenceDiagram
    autonumber
    participant M as 메모리(DRAM/HBM)
    participant P as 연산 장치
    M->>P: 가중치 읽기 (모델 크기 / 대역폭)
    M->>P: 입력 활성값 읽기
    P->>P: MAC 수행 (연산 수 / 초당 연산)
    P->>M: 출력 활성값 쓰기
    Note over M,P: 지연 ≈ max(T_연산, T_메모리). 둘을 겹치면(파이프라이닝) 큰 쪽이 지연이 됨
```

## 4. 기능 한눈에

### 지연 vs 처리량

엔진 1개가 50ms에 한 장을 처리하면 지연 50ms, 처리량 20장/s입니다. 엔진 4개를 묶어 100ms에 4장을 처리하면 지연 100ms, 처리량 40장/s입니다. 처리량은 늘었는데 지연은 나빠졌습니다. 배칭이 대표적인 예라서, 서빙에서는 둘을 따로 잽니다(06강의 TTFT·TPOT).

### 세는 공식

| 층 | 파라미터 | MAC |
| --- | --- | --- |
| FC(입력 Ci, 출력 Co) | Co·Ci (+Co 편향) | Co·Ci (입력 1개) |
| Conv(k×k, 그룹 g) | Co·Ci·k·k / g | Co·Ci·k·k·Ho·Wo / g |
| Depthwise conv | C·k·k | C·k·k·Ho·Wo |
| 행렬곱 m×n · n×k | - | m·n·k |

예: AlexNet은 61M 파라미터(FP32 224MB, INT8 61MB), 724M MAC = 1.4 GFLOP입니다. 14B 모델을 4bit로 저장하면 7GB입니다.

### 파라미터 vs 피크 활성값

ResNet50에서 MobileNetV2로 가면 파라미터는 4.6배 줄지만 피크 활성값은 1.8배 늘어납니다(1×1로 채널을 6배 확장하기 때문). 저장(플래시)과 실행 메모리(SRAM)는 다른 제약이고, 04강 TinyML에서 이 차이가 결정적이 됩니다.

### 활성 함수와 하드웨어

ReLU는 범위가 0~∞라 양자화가 어려워 ReLU6를 씁니다. Swish는 exp·나눗셈이 비싸서 hard-swish x·ReLU6(x+3)/6로 근사합니다. 설계 단계부터 하드웨어 비용을 봅니다.

## 5. LAB (복사해 실행)

PyTorch(CPU)가 필요합니다. 처음 한 번만 설치합니다(디스크 약 1~2GB).

```bash
python3 -c "import torch" 2>/dev/null || python3 -m pip install torch==2.15.0
```

저장소 루트에서 환경을 불러옵니다.

```bash
source ai-inference/efficient-ai/labs/env.sh
eff list
```

### LAB 0-1. 작은 GPT 학습

이 저장소의 `*.md` 약 20만 바이트(이 코스 폴더 제외)로 바이트 단위 GPT를 학습합니다. 4스레드 Xeon에서 약 3~4분, 검증 bpb 약 1.9가 나옵니다. 결과는 `lab-workspaces/efficient-ai/tiny.pt`(gitignore)에 저장되고 이후 모든 LAB이 이 모델을 씁니다.

```bash
eff train
```

저장소 내용이 바뀌면 말뭉치가 달라지므로 bpb가 소수 둘째 자리에서 조금 달라질 수 있습니다.

### LAB 0-2. 파라미터·메모리·prefill vs decode

```bash
eff profile
```

예상 출력:

<!-- lab: expect -->
```text
구성 layers=4 d=128 heads=4 ff=512 ctx=256
파라미터 854,400개 (블록 Linear 786,432개 = 92%)
  가중치 메모리 FP32         3.42 MB
  가중치 메모리 FP16/BF16    1.71 MB
  가중치 메모리 INT8         0.85 MB
  가중치 메모리 INT4         0.43 MB
토큰 1개당 MAC ≈ 2·파라미터 기준 1.71 MFLOP (어텐션 제외)

prefill 256토큰 한 번     8.35 ms  ->    30,647 토큰/s
decode 배치   1          1.05 ms/스텝 ->       955 토큰/s
decode 배치   8          1.76 ms/스텝 ->     4,556 토큰/s
decode 배치  32          2.74 ms/스텝 ->    11,669 토큰/s

읽는 법: decode는 스텝마다 가중치를 전부 읽지만 토큰은 배치 수만큼만 만든다. 배치를 키우면 같은 읽기로 더 많은 토큰.
```

위 예시에서 한 번에 처리하는 요청을 1건에서 8건으로 늘리자 초당 만든 토큰은 955개에서 4,556개로 늘었습니다. 그런데 각 요청이 다음 한 조각을 얻는 데 걸리는 계산 시간은 오히려 1.05ms에서 1.76ms로 길어졌습니다. 서버 전체의 처리량과 한 사람이 겪는 지연 시간을 따로 재는 이유입니다.

- 파라미터의 92%가 블록 안 Linear입니다. 프루닝·양자화가 이 부분을 대상으로 하는 이유입니다.
- prefill은 256토큰을 한 번에 처리해 초당 수만 토큰이지만, decode(배치 1)는 스텝마다 가중치 전체를 읽고 토큰 1개만 만들어 1천 토큰 안팎입니다. 배치를 8·32로 키우면 같은 읽기로 토큰을 더 만듭니다. 처리량은 오르지만 스텝당 시간(지연)도 늘어납니다.

## 6. 제약사항

| 대상 | 제약 | 결과 |
| --- | --- | --- |
| FLOPs 지표 | 메모리 이동·커널 호출을 반영하지 않음 | FLOPs가 적어도 느릴 수 있음(03강 NAS에서 실측 지연을 씀) |
| 배칭 | 다른 요청이 올 때까지 기다려야 함 | 처리량↑ 지연↑. 동적·연속 배칭으로 절충(06강) |
| 파라미터 수 | 실행 메모리(활성값)는 따로 | MCU에선 피크 활성값이 먼저 막힘(04강) |
| LAB 모델 | 85만 파라미터·바이트 단위 | 현상의 방향은 같지만 수치는 실제 LLM과 다름 |

## 7. 문제 해결

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| `PyTorch가 없습니다` 출력 | torch 미설치 | `python3 -m pip install torch==2.15.0`. PyTorch CPU 인덱스(download.pytorch.org)가 막힌 망이면 PyPI 기본 휠을 그대로 씀 |
| `externally-managed-environment` | Ubuntu 24.04의 시스템 pip 보호 | `python3 -m venv ~/venv && source ~/venv/bin/activate` 후 설치 |
| `체크포인트가 없습니다` | `eff train`을 아직 안 함 | LAB 0-1 실행 |
| 속도 수치가 문서와 다름 | CPU·스레드 수 차이 | `EFF_THREADS=8 eff profile`처럼 스레드 수를 바꿔 비교. 상대 비율을 볼 것 |

## 8. 확인 문제

1. 3×3 Conv, 입력 채널 64, 출력 채널 128, 출력 크기 56×56의 파라미터 수와 MAC은?
2. 같은 Conv를 depthwise(채널 64)로 바꾸면 MAC은 몇 배 줄어드나요?
3. 엔진 2개가 80ms에 2장을 처리합니다. 지연과 처리량은?
4. `eff profile`에서 decode 배치 32의 토큰/s가 배치 1의 32배가 안 되는 이유는?
5. 14B 모델을 INT4로 저장하면 몇 GB인가요?

<details><summary>정답 보기</summary>

1. 파라미터 3·3·64·128 = 73,728개, MAC 73,728 × 56 × 56 ≈ 2.31억.
2. depthwise MAC = 64·9·56·56 ≈ 181만 → 출력 채널 수인 128배 감소(채널을 섞는 1×1이 따로 필요).
3. 지연 80ms, 처리량 25장/s.
4. 배치가 커지면 어텐션·활성값 계산이 늘어 스텝 시간이 길어짐. 메모리 bound에서 compute bound 쪽으로 이동.
5. 14 × 10⁹ × 0.5바이트 = 7GB(스케일 값 제외).

</details>
