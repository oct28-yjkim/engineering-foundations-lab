# 01. 가속기 선택 — 어떤 칩을 쓸 것인가

[코스 홈](../README.md) · [← 00 개요](00-overview.md) · [다음: 02 GPU 메모리 계산 →](02-memory-sizing.md)

[용어 사전](../glossary.md) · [튜토리얼: 가속기 선택 가이드](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/xc-selection-guide/)

같은 모델도 새로 학습할 때와 질문에 답할 때 필요한 장비가 다릅니다. 모델 크기와 숫자 하나를 저장하는 데 필요한 바이트 수로 메모리 요구량을 가늠한 뒤, 연산 속도와 메모리 대역폭을 비교해 가속기 후보를 좁힙니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| GPU 메모리 (HBM/GDDR) | 작업대 넓이 | 가중치·KV cache·학습 상태가 올라가는 곳. 부족하면 아예 실행 불가 |
| 메모리 대역폭 | 작업대와 손 사이 속도 | 메모리에서 1초에 옮길 수 있는 데이터 양입니다. 토큰을 하나씩 생성하는 속도에 영향을 줍니다. |
| 연산 성능 (TFLOPS) | 손 빠르기 | 초당 처리할 수 있는 부동소수점 연산 수를 조 단위로 표시합니다. |
| 데이터 타입 | 숫자를 적는 칸 크기 | BF16 2바이트, FP8 1바이트, FP4 0.5바이트. 작을수록 메모리·연산 절약 |
| NVLink | 같은 집 안 복도 | 한 인스턴스 안 GPU끼리 빠른 연결 (p4d·p5 계열). g6e.12xlarge 등은 PCIe |
| EFA | 집과 집 사이 고속도로 | 인스턴스 간 RDMA 네트워크. 멀티 노드 학습에 필요 |

## 2. 구조 — 인스턴스 계열 지도

**그림 1-1. 논리 구조: 용도별 인스턴스 계열 지도**

```mermaid
flowchart TB
    subgraph INF["추론·소규모 실험"]
      G4["g4dn — T4 16GB<br/>가장 쌈, FP8 없음"]
      G6["g6 — L4 24GB<br/>저전력 추론"]
      G5["g5 — A10G 24GB"]
      G6E["g6e — L40S 48GB<br/>FP8 지원, 중형 모델"]
    end
    subgraph TRN["대규모 학습·추론 (NVLink + EFA)"]
      P4["p4d — A100 40GB ×8"]
      P5["p5 — H100 80GB ×8<br/>FP8, EFA 3,200 Gbps"]
      P5E["p5en — H200 141GB ×8"]
      P6["p6-b200 — B200 179GB ×8<br/>FP4"]
    end
    subgraph AWS["AWS 칩 (Neuron SDK)"]
      INF2["inf2 — Inferentia2 32GB"]
      TRN1["trn1 — Trainium 32GB ×16"]
    end
```

**그림 1-2. 물리 구조: p5.48xlarge 한 대의 구성**

```mermaid
flowchart TB
    subgraph P5["p5.48xlarge"]
        subgraph GPUS["H100 80GB × 8 (HBM3 합계 640GB)"]
            G0["GPU 0"]
            G7["… GPU 7"]
        end
        NVS["NVSwitch<br/>GPU끼리 NVLink"]
        CPU["vCPU 192 · 메모리 2TiB"]
        NVME[("로컬 NVMe 3.84TB × 8")]
        EFA["EFA 3,200 Gbps"]
        G0 --- NVS
        G7 --- NVS
        CPU --- EFA
        CPU --- NVME
    end
    EFA <== "다른 p5 노드" ==> OUT["UltraCluster 네트워크"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class G0,G7,CPU proc
    class NVME store
    class NVS,EFA ctrl
```

## 3. 동작 흐름 — 선택 절차

**그림 1-3. 동작 흐름: 인스턴스 선택 절차**

```mermaid
flowchart TB
    Q1{"학습인가?"} -- 예 --> Q2{"모델이 GPU 1장에<br/>학습 상태째 들어가나?"}
    Q2 -- "예 (LoRA·소형)" --> A1["g6e / g5 단일 노드"]
    Q2 -- 아니오 --> Q3{"노드 1대(8 GPU)에 들어가나?"}
    Q3 -- 예 --> A2["p4d / p5 단일 노드"]
    Q3 -- 아니오 --> A3["p5 / p5en / p6 다중 노드 + EFA<br/>(분산 학습 코스)"]
    Q1 -- 아니오 --> Q4{"가중치+KV가 48GB 이하?"}
    Q4 -- 예 --> A4["g6 / g6e 1장<br/>(Neuron 지원 모델이면 inf2 검토)"]
    Q4 -- 아니오 --> Q5{"192GB 이하?"}
    Q5 -- 예 --> A5["g6e.12xlarge (L40S ×4, TP=4)"]
    Q5 -- 아니오 --> A6["p4d / p5 / p5en (TP=8)"]
```

## 4. 기능 — 데이터 타입별 지원

| 칩 | BF16 | FP8 | FP4 | 비고 |
| --- | --- | --- | --- | --- |
| T4 (g4dn) | 아니오 (FP16만) | 아니오 | 아니오 | 최신 모델 BF16 가중치는 FP16 변환 필요 |
| A10G (g5), A100 (p4d) | 예 | 아니오 | 아니오 | |
| L4 (g6), L40S (g6e) | 예 | 예 | 아니오 | Ada 세대 FP8 |
| H100 (p5), H200 (p5en) | 예 | 예 | 아니오 | Hopper Transformer Engine |
| B200 (p6-b200) | 예 | 예 | 예 | Blackwell |
| Inferentia2·Trainium | 예 | 예 | 아니오 | Neuron 컴파일 필요, 지원 모델 확인 |

## 5. LAB — 내 리전의 인스턴스 사양·요금 비교 (비용 $0)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　리전과 인스턴스 종류 → 선택 가능한 가속기와 제약

1. **Skydive에 요청** “이 실습에서 ‘리전과 인스턴스 종류’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 계산 가능한 값부터 손으로 구하세요. 실제 장비가 필요한 측정은 환경과 비용을 확인하고 추정값과 따로 기록하세요.
3. **결과 확인** **선택 가능한 가속기와 제약**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 추론 decode 속도를 주로 결정하는 사양은 무엇인가요? 학습은요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

AWS 계정 없이 공개 요금 파일에서 사양과 요금을 함께 뽑습니다. 파일 전체(수 GB)를 받지 않고 스트리밍으로 필요한 줄만 읽습니다.

```bash
cd ai-mlops/gpu-capacity-planning/labs   # 저장소 루트에서
python3 prices.py --region us-east-2
```

예상 출력:

<!-- lab: expect match=lines -->
```text
# source: https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/20261203190139/us-east-2/index.csv
# "Publication Date","2026-12-03T19:01:39Z"
instance               USD/h  GPU        GPU mem  vCPU    memory
g4dn.xlarge            0.526    1          16 GB     4    16 GiB
inf2.xlarge            0.758    1          32 GB     4    16 GiB
g6.xlarge              0.805    1          24 GB     4    16 GiB
g5.xlarge              1.006    1          24 GB     4    16 GiB
trn1.2xlarge           1.344    1          32 GB     8    32 GiB
g6e.xlarge             1.861    1          48 GB     4    32 GiB
g4dn.12xlarge          3.912    4          64 GB    48   192 GiB
g6.12xlarge            4.602    4          96 GB    48   192 GiB
g5.12xlarge            5.672    4          96 GB    48   192 GiB
g6e.12xlarge          10.493    4         192 GB    48   384 GiB
trn1.32xlarge         21.500   16         512 GB   128   512 GiB
p4d.24xlarge          21.958    8    320 GB HBM2    96  1152 GiB
g6e.48xlarge          30.131    8         384 GB   192  1536 GiB
p5.48xlarge           55.040    8    640 GB HBM3   192  2048 GiB
p5en.48xlarge         63.296    8   141 GB HBM3e   192  2048 GiB
p6-b200.48xlarge     113.933    8  1432 GB HBM3e   192  2048 GiB
# 이 리전에 없음: trn2.48xlarge
```

해 볼 것:

1. `GPU mem ÷ USD/h`로 "1달러당 GB"를 계산해 보세요. g6e.xlarge는 48 ÷ 1.861 ≈ 25.8 GB/$, p5.48xlarge는 640 ÷ 55.04 ≈ 11.6 GB/$입니다. 메모리만 필요하면 g6e가 2배 이상 효율적이고, p5는 NVLink·EFA·연산 성능 값을 함께 냅니다.
2. `--region ap-northeast-2`로 서울 리전을 뽑아 trn1·p6-b200이 없는 것을 확인하세요.
3. `--types g6e.xlarge,p5.48xlarge`처럼 원하는 타입만 뽑을 수 있습니다.

## 6. 제약사항

| 제약 | 의미 |
| --- | --- |
| Neuron 칩은 모델 지원 목록이 따로 있음 | inf2·trn1은 Neuron SDK로 컴파일. 지원 안 되는 구조면 쓸 수 없음 |
| g 계열은 EFA·NVLink가 없거나 제한적 | 멀티 노드 학습은 p 계열 전제 |
| p5en의 요금 파일 GPU 메모리 표기 | 요금 파일이 p5en은 GPU 1장 값(141 GB)으로 적어 둠. 실제 인스턴스 합계는 141 × 8 = 1,128 GB |
| 신규 계열은 리전·쿼터 제한 | p6·trn2는 출시 리전이 적고 기본 vCPU 쿼터가 0인 경우가 많음 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| T4에서 BF16 모델이 안 뜨거나 느림 | T4는 BF16 미지원 | `--dtype half`로 FP16 실행하거나 g6 이상 사용 |
| FP8로 바꿨는데 메모리가 안 줄어듦 | 가중치만 FP8, KV는 BF16 | 서빙 엔진에서 KV cache dtype도 FP8로 지정 |
| prices.py가 오래 걸림 | 오퍼 CSV가 큼 (스트리밍이라 수십 초) | `--types`로 범위를 줄여도 다운로드 양은 같음. 결과를 파일로 저장해 재사용 |

## 8. 확인 문제

1. 추론 decode 속도를 주로 결정하는 사양은 무엇인가요? 학습은요?
2. 70B 모델 BF16 추론을 g6e.xlarge 한 장으로 못 하는 이유를 숫자로 설명해 보세요.
3. 결정표의 "가속기" 칸을 채우세요. 예시 워크로드라면 후보는 무엇인가요?
