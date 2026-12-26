# 13. 사전학습 모델 맞춤과 배포

[← 12 생성 모델(GAN)](12-generative-adversarial-networks.md) · [학습 순서](../learning-path.md) · [코스 처음으로](../README.md)

[용어 사전](../glossary.md#13-사전학습-모델-맞춤과-배포) · 원 강의 [Lecture 23 - Model Deployment](https://www.youtube.com/watch?v=jCBrUisBQ0A) (Tianqi Chen) · 슬라이드 [Customize Pretrained Models](https://dlsyscourse.org/slides/augment-pretrained-models.pdf)

이미 학습한 모델을 새 작업에 쓸 때는 먼저 어느 부분을 그대로 두고 어디를 더 학습할지 정합니다. 학습이 끝나면 실제 장비에서 더 빠르게 실행할 수 있도록 연산 순서와 숫자 표현 방식을 조정합니다.

이 강의를 마치면:

- 사전학습 모델에 개입하는 지점 5곳(임베딩·가중치·문맥·출력 처리·logits)과 LoRA의 원리를 설명합니다.
- 추론 엔진이 하는 일(그래프 해석, 메모리 계획, 연산 융합, 저정밀)과 ML 컴파일의 파이프라인을 말합니다.
- 일부만 학습·LoRA·전체 학습, int8·int4 양자화를 직접 비교합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 미세조정 | 경력직 재교육 | 사전학습 가중치에서 시작해 새 데이터로 조금 더 학습 |
| 머리만 학습 | 업무 매뉴얼만 바꾸기 | 몸통(특징 추출)은 고정, 마지막 층만 학습 |
| LoRA | 원본에 붙이는 얇은 메모지 | W는 고정, ΔW = A·B(랭크 r)만 학습 |
| 제약 디코딩 | 맞춤법 검사기를 단 받아쓰기 | 문법(JSON 등)에 안 맞는 토큰의 logits를 −∞로 |
| 추론 엔진 | 전용 조립 라인 | TensorRT·TFLite·Core ML·ARM Compute Library |
| 모델 포맷 | 설계도 + 부품 | ONNX·Core ML·TFLite = 연산 순서 + 가중치를 담은 그래프 |
| 연산 융합 | 공정 합치기 | matmul + add + relu를 커널 하나로, 메모리 왕복 감소 |
| 양자화 | 소수점 반올림 | FP32 가중치를 int8·int4 정수 + 스케일로 |
| ML 컴파일 | 장비별 코드 자동 작성 | TVM·MLC: 그래프 → 루프 IR → 변환 → C/CUDA 생성 |

## 2. 구조: 어디에 개입하고 어떻게 내보내나

**그림 13-1. 논리 구조: 어디에 개입하고 어떻게 내보내나**

```mermaid
flowchart LR
    subgraph C["맞춤 (22강 슬라이드)"]
    E["토큰 임베딩<br/>(이미지 토큰: LLaVA)"] --> M["가중치<br/>(전체·머리·LoRA)"]
    P["프롬프트·문맥"] --> M
    M --> LG["logits 후처리<br/>(반복 페널티, 문법 제약)"]
    LG --> OUT["출력 처리"]
    end
    subgraph D["배포 (23강)"]
    G["학습 프레임워크 그래프"] --> T["tracing → ONNX 등"]
    T --> ENG["추론 엔진<br/>TensorRT·TFLite·Core ML"]
    T --> MLC["ML 컴파일러<br/>TVM·MLC"]
    end
    C --> D
```

**그림 13-2. 물리 구조: 배포 대상 기기와 실행 엔진**

```mermaid
flowchart TB
    M["학습된 모델<br/>PyTorch·needle"] --> CMP["컴파일·변환<br/>ONNX · TVM · MLC"]
    subgraph SRV["서버"]
        G["데이터센터 GPU<br/>TensorRT"]
    end
    subgraph MOB["모바일"]
        N["휴대폰 NPU·GPU<br/>Core ML · TFLite"]
    end
    subgraph WEB["브라우저"]
        B["WebGPU<br/>WebLLM(MLC)"]
    end
    CMP --> G
    CMP --> N
    CMP --> B
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class M,CMP proc
    class G,N,B ext
```

## 3. 동작 흐름: ML 컴파일 파이프라인 (23강)

**그림 13-3. 동작 흐름: ML 컴파일 파이프라인 (23강)**

```mermaid
sequenceDiagram
    autonumber
    participant I as import (모델 → IRModule)
    participant H as 고수준 변환
    participant L as 루프 IR
    participant A as 자동 탐색
    participant CG as 코드 생성
    I->>H: 함수 + 텐서 데이터
    H->>H: 융합(matmul+add → dense_add), 정규화 → scale·shift,<br/>레이아웃 변환, 병렬 경로 합치기
    H->>L: lowering (loop nest)
    L->>L: split(x, 4) → xo, xi · reorder · bind(xo→blockIdx, xi→threadIdx)
    L->>A: 후보 변환 공간
    A->>A: 후보 생성 → 실제 장비 벤치마크(예: Raspberry Pi)<br/>→ ML 비용 모델 학습 → 탐색 축소
    A->>CG: 최적 스케줄
    CG-->>I: C/CUDA 코드 + 런타임
```

라이브러리 방식은 장비마다 큰 엔지니어링 팀이 필요합니다(TensorRT = NVIDIA, TFLite = Google, Core ML = Apple). ML 컴파일은 이 일을 자동 탐색으로 대신해 전문가 수준에 근접한다는 것이 Tianqi의 설명입니다. 07강의 타일링·루프 재배치가 여기서 "변환 API"가 됩니다.

## 4. 기능 한눈에

**사전학습 모델 맞춤 (22강 슬라이드)**

| 지점 | 예 | 핵심 |
| --- | --- | --- |
| 정렬된 인코더 | CLIP | 텍스트·이미지 인코더를 같은 공간에 정렬 |
| 조건부 생성 | latent diffusion ε_θ(x_t, τ(c), t) | 조건 c를 인코더 τ로 넣음 |
| 구조 추가 | ControlNet | 원 모델 사본 + zero conv. 시작 시 출력이 원 모델과 같아 안전 |
| 가중치 | LoRA | W 고정, 저랭크 A·B만 학습. diffusion에도 적용 |
| 임베딩 | MiniGPT-4, LLaVA | 이미지 인코더 → visual token 임베딩으로 LLM에 입력 |
| logits | 반복 페널티, JSON 문법 제약 | 난점: 큰 어휘, 무한한 문법 상태, CPU 마스크 생성이 GPU보다 느림. XGrammar: 99% 이상 토큰은 문맥 무관이라 미리 계산, 나머지만 런타임 검사 |

**배포의 어려움과 엔진 내부 (23강)**

| 어려움 | 엔진이 하는 일 |
| --- | --- |
| Python 없음, 앱 크기 제한(200MB 라이브러리 불가) | 그래프 인터프리터(위상 순서로 연산 실행) |
| 메모리 제한 | 버퍼 재사용 사전 계획(ReLU 출력과 softmax 출력이 같은 버퍼) |
| 로컬 가속기(모바일 GPU, AVX·ARM 명령, NPU) | 장비별 커널, 연산 융합 |
| 속도 | FP16 등 저정밀 |
| 동적 그래프(stochastic depth, MoE 분기) | 표현이 어려움. 대부분 실전 모델은 정적 그래프로 표현 가능 → tracing |

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　고정한 층과 학습할 층 → 갱신 대상과 배포 때 필요한 값

1. **Skydive에 요청** “이 실습에서 ‘고정한 층과 학습할 층’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 13-1. 머리만 vs LoRA vs 전체 학습’입니다.
3. **결과 확인** **갱신 대상과 배포 때 필요한 값**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 4096×4096 가중치에 랭크 8 LoRA를 붙이면 학습 파라미터는 원래의 몇 %인가요?

실행기 계획 · 출력 대조 2 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-mlops/dl-systems/labs/env.sh
```

### LAB 13-1. 머리만 vs LoRA vs 전체 학습

나선 3분류로 학습한 잔차 MLP(06강 구조)를 "라벨을 한 칸씩 돌린 새 과제"에 맞춥니다. 평가는 처음 보는 나선(seed 1).

```bash
dls finetune
```

예상 출력:

<!-- lab: expect -->
```text
head  학습 파라미터    195개 → 새 과제 정확도 1.000
lora  학습 파라미터    134개 → 새 과제 정확도 0.998
full  학습 파라미터  17539개 → 새 과제 정확도 0.998
```

- 머리(64×3 + 3 = 195)만, 또는 마지막 층에 랭크 2 LoRA(64×2 + 2×3 = 134)만 학습해도 전체(17,539개, 1%)와 같은 정확도입니다.
- 정직하게 말하면 이 새 과제는 "출력 이름표만 바뀐" 경우라 몸통의 특징이 그대로 쓸모 있습니다. 입력 분포 자체가 바뀌는 과제라면 머리만으로는 부족하고, 몸통의 여러 층에 LoRA를 붙이는 것이 일반적입니다.
- LoRA의 B를 0으로 초기화했으므로 학습 시작 시 출력이 원 모델과 정확히 같습니다(ControlNet의 zero conv와 같은 발상).

### LAB 13-2. 가중치 양자화

학습된 MLP 가중치 행렬을 출력 채널마다 스케일 하나로 정수화한 뒤(값은 다시 실수로 되돌려 계산) 정확도를 봅니다.

```bash
dls quantize
dls quantize --bits 4
dls quantize --bits 2
```

예상 출력:

<!-- lab: expect -->
```text
FP32 68,108 B, 정확도 1.000
int8 약 17,027 B(스케일 제외), 정확도 1.000, 가중치 최대 오차 0.0059
FP32 68,108 B, 정확도 1.000
int4 약 8,513 B(스케일 제외), 정확도 1.000, 가중치 최대 오차 0.1138
FP32 68,108 B, 정확도 1.000
int2 약 4,256 B(스케일 제외), 정확도 0.998, 가중치 최대 오차 0.7408
```

- int8은 크기 1/4, 정확도 변화 없음. 배포에서 int8이 기본 선택지인 이유입니다.
- int2는 수준이 {−1, 0, +1} × 스케일뿐인데도 0.998입니다. 이 과제가 쉬워서 그렇고, LLM 같은 큰 모델에서는 4비트 아래부터 품질 저하가 뚜렷합니다. "작은 장난감 모델의 결과를 큰 모델로 일반화하지 말 것"이 이 LAB의 두 번째 교훈입니다.
- 실제 엔진은 정수 그대로 행렬곱(int8 GEMM)을 해서 메모리 대역폭과 연산을 모두 줄입니다. 여기서는 정확도 영향만 봅니다.

## 6. 제약사항

| 대상 | 제약 | 결과·대응 |
| --- | --- | --- |
| 머리만 학습 | 몸통 특징이 새 과제에 안 맞으면 한계 | 여러 층에 LoRA, 일부 층 해제 |
| LoRA | 랭크 r이 표현력 상한 | r 키우기, 적용 층 늘리기. 배포 시 W + AB를 합쳐 추가 비용 0 |
| 모델 포맷 | 동적 분기·특이 연산 표현 어려움 | 정적 그래프로 재작성, 커스텀 연산 등록 |
| 추론 엔진 | 지원 연산·정적 shape 제한, 장비별 종속 | ONNX로 내보내 여러 엔진 시도, ML 컴파일 |
| 양자화 | 큰 모델·낮은 비트에서 품질 저하 | 채널별 스케일, 보정 데이터, 양자화 인식 학습 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| ONNX 변환 실패 | 데이터 의존 분기, 미지원 연산 | 분기를 텐서 연산으로, opset 확인, 커스텀 연산 |
| 변환 후 결과가 다름 | 학습 모드로 내보냄(dropout·BatchNorm) | `model.eval()` 후 tracing |
| 미세조정 후 원래 능력 상실 | 전체 학습으로 망각 | 학습률↓, LoRA·머리만 학습, 원 데이터 섞기 |
| int8 후 정확도 급락 | 텐서 전체에 스케일 하나, 이상치 | 채널별 스케일, 이상치 채널 FP16 유지 |
| JSON 제약 디코딩이 느림 | 매 토큰 어휘 전체 문법 검사 | 문맥 무관 토큰 마스크 사전 계산(XGrammar 방식) |

## 8. 확인 문제

1. 4096×4096 가중치에 랭크 8 LoRA를 붙이면 학습 파라미터는 원래의 몇 %인가요?
2. 추론 엔진이 ReLU 출력과 softmax 출력을 같은 버퍼에 둘 수 있는 조건은?
3. ML 컴파일에서 `split → reorder → bind`가 각각 무엇을 하는지 한 줄씩.

<details><summary>정답 보기</summary>

1. 4096·8 + 8·4096 = 65,536 / 16,777,216 ≈ 0.39%.
2. 두 값의 생존 구간이 겹치지 않을 때(ReLU 출력이 softmax 계산 전에 더 이상 쓰이지 않음). 엔진은 그래프를 미리 분석해 이런 재사용을 계획합니다.
3. split: 루프 하나를 바깥·안쪽 두 루프로 쪼갬. reorder: 루프 순서를 바꿔 지역성 확보(07강 타일링). bind: 바깥 루프를 GPU 블록, 안쪽을 스레드에 대응시켜 GPU 커널로 만듦.

</details>
