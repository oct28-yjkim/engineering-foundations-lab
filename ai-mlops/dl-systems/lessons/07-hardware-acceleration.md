# 07. 하드웨어 가속: strides, 타일링, GPU

[← 06 NN 라이브러리와 정규화](06-nn-library-normalization.md) · [학습 순서](../learning-path.md) · [다음: 08 합성곱 신경망 →](08-convolutional-networks.md)

[용어 사전](../glossary.md#07-하드웨어-가속) · 원 강의 [Lecture 11 - Hardware Acceleration](https://www.youtube.com/watch?v=es6s6T1bTtI) (45분) · [Lecture 12 - GPU Acceleration](https://www.youtube.com/watch?v=jYCxVirq4d0) (44분) · [Lecture 13 - Hardware Acceleration Implementation](https://www.youtube.com/watch?v=XdhUZRXA7fg) (50분), 모두 Tianqi Chen

행렬의 행과 열을 바꾸려면 메모리 속 숫자도 모두 옮겨야 할까요? 숫자를 읽을 때 건너뛸 칸 수만 바꿔도 됩니다. 이어 행렬을 작게 나눠 한 번 읽은 값을 여러 계산에 재사용하는 방법을 살펴봅니다.

이 강의를 마치면:

- NDArray의 네 필드(shape, strides, offset, handle)로 reshape·permute·slice·broadcast를 설명합니다.
- 행렬곱의 레지스터 타일링·캐시 타일링에서 메모리 읽기 수를 계산하고, "피연산자에 없는 인덱스 = 재사용 기회" 원리를 말합니다.
- CUDA의 thread·block·grid와 shared memory를 쓰는 이유, CPU↔GPU 복사가 왜 병목인지 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| strides | 책장 칸 건너뛰기 규칙 | 행이나 열의 번호를 하나 늘릴 때 메모리에서 몇 칸 이동해야 하는지를 나타냅니다. |
| compact | 흩어진 책을 순서대로 다시 꽂기 | 연속(row-major) 메모리로 실제 복사 |
| 벡터화 | 한 손에 여러 개 집기 | SIMD로 float 4·8개를 한 명령에. 정렬된 연속 메모리 필요 |
| 타일링 | 자주 쓰는 재료를 작업대에 올려 두기 | 행렬을 블록으로 잘라 레지스터·캐시에서 재사용 |
| SIMT | 한 명의 지휘관, 수천 병사 | GPU: 모든 스레드가 같은 코드, threadIdx·blockIdx만 다름 |
| shared memory | 팀 공용 책상 | 같은 block 스레드가 공유하는 빠른 메모리(SM마다) |

## 2. 구조: NDArray와 메모리 계층

**그림 7-1. 물리 구조: NDArray handle과 메모리 계층**

```mermaid
flowchart LR
    subgraph ND["NDArray (원 과제 HW3)"]
        H["handle: 1차원 메모리<br/>CPU=AlignedArray, GPU=cudaMalloc 포인터"]
        S["shape · strides · offset"]
        DV["device: numpy / cpu / cuda 백엔드 모듈"]
    end
    subgraph MEM["메모리 계층 (지연 시간, Tianqi 슬라이드)"]
        R["레지스터 (즉시)"] --- L1["L1 캐시 ~0.5ns"] --- L2["L2 캐시 ~7ns"] --- DR["DRAM ~200ns"]
    end
    S -->|"A[i,j] = handle[offset + i*s0 + j*s1]"| H
```

**그림 7-2. 논리 구조: 같은 handle 위의 여러 뷰 (strides만 바뀜)**

```mermaid
flowchart LR
    H[("handle: 1차원 메모리 6칸<br/>0 1 2 3 4 5")]
    H --> R["reshape 2x3<br/>strides (3,1), offset 0"]
    H --> T["transpose 3x2<br/>strides (1,3), 비연속"]
    H --> SL["슬라이스 [:, 1:]<br/>strides (3,1), offset 1"]
    H --> BC["broadcast 2x3x4<br/>strides (3,1,0)"]
    T -- "커널이 연속 메모리를 요구하면" --> CP["compact<br/>새 handle로 복사"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class R,T,SL,BC proc
    class H store
    class CP ctrl
```

뷰 연산과 strides의 관계 (원소 단위, 6원소 배열 기준 강의 예):

| 연산 | shape | strides | offset | 복사 |
| --- | --- | --- | --- | --- |
| reshape 2×3 | (2,3) | (3,1) | 0 | 없음 |
| transpose | (3,2) | (1,3) | 0 | 없음(단, 비연속) |
| 슬라이스 `[:, 1:]` | (2,2) | (3,1) | 1 | 없음 |
| broadcast 2×3×4 | (2,3,4) | (3,1,0) | 0 | 없음(stride 0 = 반복) |
| compact | 그대로 | 연속 strides | 0 | **있음** |

## 3. 동작 흐름: GPU에서 `y = x + 1` 한 번

**그림 7-3. 동작 흐름: GPU에서 `y = x + 1` 한 번**

```mermaid
sequenceDiagram
    autonumber
    participant P as Python (NDArray)
    participant C as CPU 메모리
    participant G as GPU 메모리
    participant K as CUDA 커널
    P->>G: cudaMalloc (출력 먼저 할당)
    C->>G: cudaMemcpy H2D (처음 한 번)
    P->>K: ScalarAdd<<<grid, block>>>(x.compact().handle, 1, out)
    K->>K: i = blockIdx.x*blockDim.x + threadIdx.x, if i < n: out[i] = x[i] + 1
    Note over G: 다음 연산도 GPU 메모리에서 바로 읽음
    G->>C: cudaMemcpy D2H (결과를 볼 때만, .numpy())
```

## 4. 기능 한눈에

**CPU 행렬곱 최적화 (11강)**

| 기법 | 방법 | 메모리 읽기 |
| --- | --- | --- |
| 순진한 3중 루프 | C[i,j] += A[i,k]·B[k,j] | A·B 각 n³ |
| 레지스터 타일링 | C를 v₁×v₂ 블록, A는 v₁×v₃, B는 v₃×v₂ | A n³/v₂, B n³/v₁. 레지스터 v₁v₃ + v₂v₃ + v₁v₂ (보통 v₃=1) |
| 캐시 라인 타일링 | A 행 블록 b₁, B 열 블록 b₂ | A n², B n³/b₁. b₁ % v₁ == 0으로 정렬 |
| 둘을 계층마다 | L1·레지스터에 각각 | 실제 BLAS 구현 |

**재사용 원리:** C[i,j] += A[i,k]·B[k,j]에서 A에는 j가 없습니다 → j 방향으로 같은 A를 재사용할 수 있습니다. B에는 i가 없습니다 → i 방향 재사용. "피연산자에 빠진 인덱스가 타일링 후보"입니다.

**GPU (12강)**

| 개념 | 설명 |
| --- | --- |
| CPU vs GPU | CPU는 강한 제어 장치(분기·문맥 전환), GPU는 적은 제어 + 거대한 연산 장치. 10~100배 |
| 계층 | thread → block(shared memory 공유, 한 SM에 배치) → grid. 하드웨어의 SM·코어 2단 구조와 대응 |
| 데이터 병렬 | 원소별로 독립이어야 쉬움. C[i] = max(C[i−1], 0) + A[i] 같은 의존은 parallel scan 필요 |
| 공유 메모리 | 창 합(1D conv) 예: 스레드마다 5개 읽기 → 블록이 협력해 구간을 한 번 읽고 `__syncthreads()` |
| 행렬곱 | 스레드당 레지스터 V×V 타일 + 블록당 shared L×L 타일 → global→shared L배, shared→register V배 재사용 |
| 트레이드오프 | 스레드당 레지스터↑ → 동시 스레드↓ → 메모리 지연 숨기기(문맥 전환) 어려움. shared↑ → SM당 블록↓. 그래서 **자동 튜닝**으로 L, V 선택 |
| 추가 기법 | coalesced access, bank conflict 회피, software pipelining, warp 수준 연산, tensor core |

Tianqi의 실패담: 처음 쓴 CUDA 합성곱이 1.3배밖에 안 빨랐던 이유는 매번 CPU↔GPU를 복사했기 때문(PCIe 병목). **데이터는 GPU에 최대한 오래 두고** `.numpy()` 호출을 줄여야 합니다.

**NDArray 구현 (13강):** `__add__` → `ewise_or_scalar` → `device.scalar_add(self.compact()._handle, val, out._handle)`. 공통 패턴은 "출력을 먼저 할당하고 커널이 채운다"입니다. 원 과제는 항상 compact를 부르는 단순한 방식을 쓰고, PyTorch의 `contiguous()`도 같은 이유(matmul·conv는 연속 메모리를 선호)로 존재합니다.

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　배열 배치와 타일 크기 → 실제 메모리 접근 순서

1. **Skydive에 요청** “이 실습에서 ‘배열 배치와 타일 크기’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 7-1. strides로 뷰 만들기’입니다.
3. **결과 확인** **실제 메모리 접근 순서**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** shape (2,3,4), 연속 배열의 strides는? 이것을 (4,3,2)로 permute하면?

실행기 계획 · 출력 대조 3 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-mlops/dl-systems/labs/env.sh
```

### LAB 7-1. strides로 뷰 만들기

needle-mini의 `labs/needle/ndarray.py`(파이썬 축소판 NDArray)로 확인합니다.

```bash
dls strides
```

예상 출력:

<!-- lab: expect -->
```text
x            NDArray(shape=(3, 4), strides=(4, 1), offset=0)
  [[0, 1, 2, 3], [4, 5, 6, 7], [8, 9, 10, 11]]
x.T          NDArray(shape=(4, 3), strides=(1, 4), offset=0)  is_compact=False
x[::2, 1:]   NDArray(shape=(2, 3), strides=(8, 1), offset=1)
  [[1, 2, 3], [9, 10, 11]]
broadcast    NDArray(shape=(3, 4), strides=(0, 1), offset=0)  ← stride 0이 '같은 값을 반복'
compact() 호출로 실제 복사 1번. 뷰 연산 자체는 복사 0번.
x.T.reshape: 연속 메모리가 아니면 reshape 전에 compact()가 필요합니다
```

`x[::2, 1:]`은 offset += 1·1, 첫 축 stride 4×2 = 8. 슬라이스는 offset과 stride만 바꿉니다.

### LAB 7-2. 타일링과 메모리 읽기

```bash
dls matmul --n 64 --tile 16
dls matmul --n 64 --tile 32
```

예상 출력:

<!-- lab: expect -->
```text
  3중 루프(파이썬)             41.30 ms     0.013 GFLOP/s  최대 오차 5.7e-06
  타일 16x16                0.25 ms     2.122 GFLOP/s  최대 오차 7.6e-06
  numpy @ (BLAS)          0.01 ms    76.763 GFLOP/s  최대 오차 0.0e+00
메모리 읽기 횟수(원소): 순진 524,288 vs 타일 32,768 → 타일 크기 16배 감소
  3중 루프(파이썬)             41.31 ms     0.013 GFLOP/s  최대 오차 5.7e-06
  타일 32x32                0.07 ms     7.111 GFLOP/s  최대 오차 7.6e-06
  numpy @ (BLAS)          0.01 ms    73.071 GFLOP/s  최대 오차 0.0e+00
메모리 읽기 횟수(원소): 순진 524,288 vs 타일 16,384 → 타일 크기 32배 감소
```

주의할 점: 파이썬에서 순진한 루프가 느린 주된 이유는 인터프리터 비용입니다. 타일 버전도 블록 곱은 numpy가 합니다. 그래서 시간 차이는 "타일링 효과"의 증거가 아니고, **읽기 횟수 계산**이 이 LAB의 핵심입니다. numpy `@`는 OpenBLAS·MKL이 레지스터·캐시 타일링과 SIMD·멀티스레드를 모두 적용한 결과입니다(측정값은 기계마다 다름).

### LAB 7-3. CUDA 실행 모델 흉내

GPU가 없어도 인덱스 계산과 공유 메모리 효과는 숫자로 확인할 수 있습니다. 12강의 창 합(크기 5) 예제를 블록 단위로 시뮬레이션합니다.

```bash
dls gpu --block 4
dls gpu --block 256
```

예상 출력:

<!-- lab: expect -->
```text
원소 1024개, blockDim 4 → gridDim = ceil(1024/4) = 256
  첫 블록 스레드의 전역 인덱스 i = blockIdx*blockDim + threadIdx: [0, 1, 2, 3] ...
전역 메모리 읽기: naive 5,120회, 공유 메모리 2,048회 (스레드당 5.00 → 2.00), 결과 동일
→ 이웃 스레드가 같은 입력을 겹쳐 읽는 만큼을 공유 메모리로 재사용합니다. 블록이 클수록 스레드당 읽기가 1에 가까워집니다.
원소 1024개, blockDim 256 → gridDim = ceil(1024/256) = 4
  첫 블록 스레드의 전역 인덱스 i = blockIdx*blockDim + threadIdx: [0, 1, 2, 3, 4, 5, 6, 7] ...
전역 메모리 읽기: naive 5,120회, 공유 메모리 1,040회 (스레드당 5.00 → 1.02), 결과 동일
→ 이웃 스레드가 같은 입력을 겹쳐 읽는 만큼을 공유 메모리로 재사용합니다. 블록이 클수록 스레드당 읽기가 1에 가까워집니다.
```

블록 4개 스레드는 겹치는 구간 8개만 함께 읽으면 되므로 스레드당 5 → 2(강의의 "2/5 절약"), 블록 256이면 1.02까지 내려갑니다. 실제 CUDA에서는 블록이 클수록 SM당 블록 수가 줄어드는 트레이드오프가 있습니다.

## 6. 제약사항

| 대상 | 제약 | 결과·대응 |
| --- | --- | --- |
| 비연속 뷰 | 원소별 커널·matmul에 handle을 그대로 넘기면 틀린 결과(슬라이스 밖 원소까지 계산) | 연산 전 compact. 원 과제는 항상 compact |
| reshape | 비연속이면 뷰로 못 만듦 | compact 후 reshape(복사 발생) |
| GPU | CPU↔GPU 복사(PCIe)가 느림 | 데이터 상주, 연산을 GPU에서 이어서 |
| 데이터 의존 루프 | 원소 간 의존이 있으면 단순 병렬화 불가 | scan 같은 병렬 알고리즘 |
| 이 코스 | GPU·C++ 커널 없음, NDArray는 파이썬 | 개념·읽기 수 검증용. 실제 커널은 원 과제 HW3(Colab T4)·[GPU 용량 계획](../../gpu-capacity-planning/README.md) |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| transpose 후 더하기 결과가 이상함 | 비연속 handle을 1차원으로 처리 | compact 호출 |
| GPU 코드가 CPU보다 별로 안 빠름 | 매 연산 H2D·D2H 복사 | 텐서를 GPU에 두고 마지막에만 꺼내기 |
| 커널이 배열 끝을 넘어 씀 | 전체 스레드 수 > n인데 경계 검사 없음 | `if (i < n)` |
| 노트북에서 새 커널이 안 보임 | 빌드한 모듈이 이미 import되어 캐시됨 | 새 파이썬 프로세스로 테스트(강의에서 `python test.py`로 해결) |

## 8. 확인 문제

1. shape (2,3,4), 연속 배열의 strides는? 이것을 (4,3,2)로 permute하면?
2. C = AB에서 레지스터 타일 v₁=v₂=4, v₃=1이면 A·B 읽기는 각각 순진한 방법의 몇 분의 1인가요?
3. 같은 block의 스레드끼리 shared memory를 쓰는데 `__syncthreads()`를 빼먹으면?

<details><summary>정답 보기</summary>

1. (12, 4, 1). permute(2,1,0) → shape (4,3,2), strides (1, 4, 12).
2. 둘 다 1/4 (A n³/v₂, B n³/v₁).
3. 일부 스레드가 아직 공유 메모리를 다 채우기 전에 다른 스레드가 읽어 쓰레기 값으로 계산(경쟁 상태).

</details>
