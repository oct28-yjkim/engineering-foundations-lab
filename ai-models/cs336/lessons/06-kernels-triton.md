# 06. 커널과 Triton — 재고, 합치고, 다시 재기

[← 이전: 05 GPU와 TPU](05-gpus-tpus.md) · [학습 순서](../learning-path.md) · [다음: 07 병렬화 →](07-parallelism.md)

[용어 사전](../glossary.md#06-커널과-triton) · 원 강의 Lecture 6 "Kernels, Triton" · [강의 자료(실행형 코드)](https://cs336.stanford.edu/lectures/?trace=lecture_06) · [영상 재생목록](https://www.youtube.com/watch?v=JuoVZkPBiKk&list=PLoROMvodv4rMqXOcazWaTUHhq-yembLCV) · 과제 [A2 systems](https://github.com/stanford-cs336/assignment2-systems)

간단한 연산을 여럿 이어 붙이면 중간값을 메모리에 썼다가 바로 다시 읽기도 합니다. 먼저 프로파일러로 시간이 많이 드는 곳을 찾습니다. 이어 Triton으로 여러 연산을 한 함수에 합치고, 같은 입력으로 시간을 다시 잽니다.

이 강의를 마치면:

- GPU 벤치마크에서 워밍업과 `torch.cuda.synchronize()`가 왜 필수인지 말합니다.
- 직접 쓴 GeLU, 내장 GeLU, torch.compile GeLU의 속도 차이를 "커널 수 = HBM 왕복 수"로 설명합니다.
- Triton 커널의 뼈대(program_id, 오프셋, 마스크, load/store)를 읽고 쓰는 법을 압니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 커널 | GPU에 보내는 작업 지시서 한 장 | GPU에서 실행하는 함수입니다. 여러 데이터를 많은 스레드가 나눠 처리합니다. |
| 커널 합치기 | 심부름 여러 번을 한 번에 | 여러 원소별 연산을 한 커널로. 중간 결과는 레지스터에만 |
| 벤치마크 | 스톱워치 | 같은 연산을 여러 번 돌려 평균 시간 |
| 프로파일러 | 영수증 | 커널별 시간·호출 수. torch.profiler, Nsight Systems |
| 비동기 실행 | 주문만 넣고 바로 돌아옴 | CPU는 커널을 큐에 넣고 진행. 재기 전 synchronize 필요 |
| Triton | 블록 단위로 생각하는 GPU 파이썬 | 스레드 대신 "블록 하나가 처리할 벡터"를 프로그래밍 |
| torch.compile | 자동 커널 생성기 | 파이썬 코드를 추적해 합쳐진 Triton 커널을 생성 |

## 2. 구조

**그림 6-1. 논리 구조: 파이썬 코드가 GPU 기계어가 되는 경로**

```mermaid
flowchart LR
    PY["PyTorch 코드"] -->|"연산마다"| K1["내장 커널(cuBLAS 등)"]
    PY -->|"torch.compile"| IND["Inductor"] --> TR["생성된 Triton 커널"]
    PY -->|"직접 작성"| TRI["@triton.jit 커널"] --> PTX["PTX → GPU 기계어"]
    TR --> PTX
    CU["CUDA C++ 커널"] --> PTX
```

**그림 6-2. 물리 구조: 커널이 만들어지고 실행되는 곳**

```mermaid
flowchart TB
    subgraph HOST["호스트 (CPU)"]
        PY["python 프로세스<br/>PyTorch · Triton 컴파일러"]
        CACHE[("~/.triton/cache<br/>컴파일된 커널")]
        DRV["CUDA 드라이버"]
    end
    subgraph GPU["GPU"]
        SM["SM들<br/>커널 실행"]
        HBM[("HBM<br/>텐서")]
    end
    PY -->|"처음 호출 시 컴파일"| CACHE
    PY -->|"커널 실행 요청 (비동기)"| DRV
    DRV -->|"PCIe · 실행"| SM
    SM -->|"읽기·쓰기"| HBM
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class PY,DRV,SM proc
    class CACHE,HBM store
```

## 3. 동작 흐름: Triton GeLU 커널 한 번

**그림 6-3. 동작 흐름: Triton GeLU 커널 한 번**

```mermaid
sequenceDiagram
    autonumber
    participant C as CPU(호스트)
    participant G as GPU 그리드
    participant B as 블록 pid
    participant H as HBM
    C->>G: triton_gelu_kernel[(cdiv(n, 1024),)](x, y, n, BLOCK=1024)
    G->>B: 블록마다 pid = tl.program_id(0)
    B->>B: offs = pid*1024 + tl.arange(0, 1024), mask = offs < n
    B->>H: x = tl.load(x_ptr + offs, mask)
    B->>B: tanh 근사 GeLU를 레지스터에서 계산(중간 결과 HBM에 안 씀)
    B->>H: tl.store(y_ptr + offs, y, mask)
    C->>C: torch.cuda.synchronize() 후에야 시간 측정 끝
```

## 4. 기능 한눈에

| 방법 | 장점 | 단점 | 쓰는 곳 |
| --- | --- | --- | --- |
| 내장 연산 | 빠르고 검증됨 | 합치기 범위가 고정 | 기본 |
| torch.compile | 코드 그대로, 자동 합치기 | 컴파일 시간, 동적 모양에 약함 | 학습 루프 전체 |
| Triton | 파이썬으로 블록 단위 제어, 자동 메모리 병합 | 워프 수준 세부 제어는 제한 | FlashAttention, 새 연산 |
| CUDA | 완전한 제어 | 작성·디버깅 비용 | 최고 성능 라이브러리 |

| 강의 Triton 예제 | 배울 점 |
| --- | --- |
| GeLU | 기본 뼈대: 블록 오프셋·마스크·load/store |
| softmax | 행 하나를 블록 하나가 처리, 행 길이를 2의 거듭제곱으로 패딩 |
| 행 합계 | 블록 안 리덕션 |
| 행렬곱+ReLU | 2차원 타일, 누산기, 에필로그(ReLU)를 같은 커널에서 |

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　커널 구현 방식 → 같은 입력에서의 수치 오차와 실행 비용

1. **Skydive에 요청** “이 실습에서 ‘커널 구현 방식’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 6-1. GeLU 세 가지 비교’입니다.
3. **결과 확인** **같은 입력에서의 수치 오차와 실행 비용**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 원소별 연산 8개를 커널 8개로 실행하면 HBM 읽기·쓰기가 몇 번 일어나나요(입력·출력 텐서 크기 n 기준, 대략)?

실행기 계획 · 출력 대조 2 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

비용 0원. GPU가 없으므로 Triton 커널 자체는 실행하지 않고, 같은 원리(합치기)를 CPU에서 재 봅니다.

### LAB 6-1. GeLU 세 가지 비교

```bash
source ai-models/cs336/labs/env.sh
cs336 gelu
```

예상 출력:

<!-- lab: expect -->
```text
최대 차이 2.4e-07
  직접 식(연산 8개, 중간 텐서 여러 번 쓰기)             74.88 ms  (메모리    0.4 GB/s 기준)
  내장 gelu(커널 1개)                          9.83 ms  (메모리    3.4 GB/s 기준)
```

직접 쓴 식은 곱셈·덧셈·tanh 각각이 별도 연산이라 큰 중간 텐서를 여러 번 메모리에 쓰고 읽습니다. 결과는 같고(2.4e-07) 시간은 약 8배 차이입니다.

### LAB 6-2. torch.compile로 자동 합치기

컴파일러(gcc)가 필요하고 첫 실행은 컴파일 때문에 수십 초 걸립니다.

```bash
source ai-models/cs336/labs/env.sh
cs336 gelu --compile
```

예상 출력:

<!-- lab: expect -->
```text
  직접 식(연산 8개, 중간 텐서 여러 번 쓰기)             83.62 ms  (메모리    0.4 GB/s 기준)
  내장 gelu(커널 1개)                          9.00 ms  (메모리    3.7 GB/s 기준)
  torch.compile(직접 식)                    11.26 ms  (메모리    3.0 GB/s 기준)
```

같은 직접 식 코드가 컴파일만으로 내장 함수 근처까지 빨라집니다. GPU에서는 torch.compile이 Triton 커널을 만들어 같은 효과를 냅니다.

### LAB 6-3. 벤치마크 습관 점검(읽기)

과제 A2의 첫 문제는 모델 크기별(small~10B) 순전파·역전파 시간을 재는 것입니다. 측정 함수의 뼈대는 아래와 같습니다. GPU가 있다면 그대로 쓰세요.

```bash
cat <<'EOF' > /tmp/bench.py
import time, torch
def bench(fn, warmup=5, iters=20):
    for _ in range(warmup): fn()          # 컴파일·캐시·클럭 안정화
    if torch.cuda.is_available(): torch.cuda.synchronize()
    t0 = time.perf_counter()
    for _ in range(iters): fn()
    if torch.cuda.is_available(): torch.cuda.synchronize()  # 비동기 커널이 끝날 때까지 기다림
    return (time.perf_counter() - t0) / iters * 1000
x = torch.randn(2048, 2048)
print(f"matmul {bench(lambda: x @ x):.2f} ms")
EOF
py /tmp/bench.py
```

## 6. 제약사항

| 대상 | 제약 | 결과·대응 |
| --- | --- | --- |
| GPU 시간 재기 | 커널이 비동기 | synchronize 없으면 실행 큐잉 시간만 잼 |
| 첫 실행 | 컴파일·캐시 워밍업 | 워밍업 반복 후 측정 |
| Triton | 블록 크기는 컴파일 상수(tl.constexpr), 2의 거듭제곱 | 길이가 다르면 마스크와 패딩 |
| torch.compile | 동적 모양·파이썬 분기에서 그래프 끊김 | 모양 고정, `dynamic=True` 검토 |
| 이 LAB | CPU만 | Triton·Nsight는 GPU 필요(labs/README의 비용표 참고) |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| 측정 시간이 비현실적으로 짧음 | synchronize 누락 | 시작·끝에 synchronize |
| 첫 반복만 매우 느림 | 컴파일·cuBLAS 초기화 | 워밍업 |
| Triton 결과 끝부분이 쓰레기 값 | 마스크 누락 | `mask = offs < n`을 load/store에 |
| torch.compile이 더 느림 | 재컴파일 반복(모양 변화) | `TORCH_LOGS=recompiles`로 확인 |

## 8. 확인 문제

1. 원소별 연산 8개를 커널 8개로 실행하면 HBM 읽기·쓰기가 몇 번 일어나나요(입력·출력 텐서 크기 n 기준, 대략)?
2. GPU 벤치마크에서 synchronize를 빼면 무엇을 재게 되나요?
3. Triton이 CUDA보다 "블록 단위"라는 말의 뜻은?
4. softmax 커널에서 행 하나를 블록 하나가 맡을 때 생기는 제약은?
5. torch.compile 결과가 내장 gelu보다 조금 느린 이유를 추측해 보세요.

<details><summary>정답 보기</summary>

1. 커널마다 n 읽고 n 쓰므로 약 16n(입력이 둘인 연산은 더 많음). 합치면 n 읽기 + n 쓰기 = 2n.
2. CPU가 커널을 큐에 넣는 데 걸린 시간만 잽니다. 실제 GPU 실행 시간이 아닙니다.
3. 개별 스레드 대신 "블록이 처리할 벡터(타일)"를 단위로 코드를 쓰고, 스레드 배치·메모리 병합·공유 메모리 관리는 컴파일러가 합니다.
4. 행 전체가 SRAM·레지스터에 들어가야 하므로 행 길이(어휘 크기 등)가 크면 한 블록에 담기 어렵습니다(온라인 softmax로 나눠야 함).
5. 생성된 코드가 범용이라 손으로 최적화된 내장 커널보다 벡터화·근사식 선택이 덜 최적일 수 있고, 호출 오버헤드가 있습니다.

</details>
