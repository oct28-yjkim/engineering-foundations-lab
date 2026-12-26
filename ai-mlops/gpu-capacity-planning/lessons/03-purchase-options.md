# 03. 구매 옵션과 요금 — 싸게, 그리고 확실하게

[코스 홈](../README.md) · [← 02 GPU 메모리 계산](02-memory-sizing.md) · [다음: 04 Capacity Blocks와 가용량 확인 →](04-capacity-blocks.md)

[용어 사전](../glossary.md) · [튜토리얼: 구매 옵션](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/purchase-options/) · [리전 선택 고려사항](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/self-hosted-llm-considerations/)

중간에 멈춰도 다시 시작할 수 있는 작업과 정해진 날에 시작해야 하는 학습에는 다른 구매 조건이 필요합니다. Spot은 작업이 도중에 멈출 수 있고, 온디맨드는 원하는 시점에 자리가 없을 수 있습니다. 이 두 방식과 미리 예약하는 방식의 비용을 비교합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| On-Demand (OD) | 택시 잡기 | 쓸 때 시작, 초 단위 과금. 재고가 없으면 `InsufficientInstanceCapacity` |
| ODCR | 식당 자리 예약 (노쇼 요금 있음) | 특정 가용 영역(AZ)에 서버를 확보합니다. 기간 약정은 없지만 쓰지 않아도 온디맨드 요금을 냅니다. |
| Capacity Blocks for ML | 콘도 기간 예약 | GPU 인스턴스를 정해진 날짜·기간만큼 선불 예약. 최소 1일, 환불 불가 |
| Spot | 남는 좌석 땡처리 | 크게 할인, 대신 AWS가 2분 예고 후 회수할 수 있음 |
| Savings Plans (SP) | 통신사 약정 | 1·3년 동안 시간당 사용 금액을 약정하고 할인. 용량을 보장하지는 않음 |

## 2. 구조 — 확실성 × 가격

**그림 3-1. 논리 구조: 용량 확실성 × 가격**

```mermaid
flowchart LR
    subgraph SURE["용량 확실"]
      ODCR["ODCR<br/>OD 요금 그대로"]
      CB["Capacity Blocks<br/>기간 선불"]
    end
    subgraph UNSURE["용량 불확실"]
      OD["On-Demand<br/>정가"]
      SP["OD + Savings Plans<br/>약정 할인"]
      SPOT["Spot<br/>최대 할인, 회수 가능"]
    end
    ODCR -->|"싸게"| CB
    OD -->|"싸게"| SP -->|"더 싸게"| SPOT
```

**물리 구조: 해당 없음** — 구매 방식은 계약 조건이라 놓이는 위치가 없습니다. 예약 용량이 실제로 쓰이는 노드 배치는 [분산 학습 04강](../../distributed-training/lessons/04-large-scale-stack.md)에서 봅니다.

ODCR과 Savings Plans는 함께 쓸 수 있습니다. ODCR로 자리를 잡고, 그 사용량에 SP 할인이 적용됩니다.

## 3. 동작 흐름 — 옵션 고르기

**그림 3-2. 동작 흐름: 구매 옵션 고르기**

```mermaid
flowchart TB
    Q1{"작업이 중간에 끊겨도 되나?<br/>(체크포인트 재시작 가능)"} -- 예 --> SPOT["Spot<br/>+ 여러 타입·AZ 분산"]
    Q1 -- 아니오 --> Q2{"기간이 정해져 있나?<br/>(며칠~몇 주 학습)"}
    Q2 -- 예 --> CB["Capacity Blocks<br/>(04 강의에서 수량 확인)"]
    Q2 -- "아니오 (상시)" --> Q3{"1년 이상 계속 쓰나?"}
    Q3 -- 예 --> SP["On-Demand + Savings Plans"]
    Q3 -- 아니오 --> OD["On-Demand"]
    SP --> Q4{"확장할 때 재고가 걱정되나?"}
    OD --> Q4
    Q4 -- 예 --> ODCR["ODCR 추가"]
```

## 4. 기능 — 옵션 비교

**얼마 동안 어떻게 과금하나**

| 옵션 | 과금 | 기간 |
| --- | --- | --- |
| On-Demand | 사용한 초만큼 | 없음 |
| ODCR | 예약한 동안 OD 요금 (사용 여부 무관) | 없음, 언제든 취소 |
| Capacity Blocks | 선불, 시간당 가격은 수요에 따라 변동 | 1~14일(1일 단위), 이후 7일 단위 |
| Spot | 시장 가격 | 없음 |
| Savings Plans | 약정 금액 할인 | 1년·3년 |

**용량 보장과 적합한 작업**

| 옵션 | 용량 보장 | 맞는 용도 |
| --- | --- | --- |
| On-Demand | 없음 | 실험, 변동 큰 서빙 |
| ODCR | 있음 (지정 AZ) | 상시 서빙의 최소 용량, 행사 대비 |
| Capacity Blocks | 있음 (클러스터 배치) | 기간이 정해진 대규모 학습 |
| Spot | 없음, 회수 가능 | 배치 추론, 체크포인트 있는 학습, 실습 |
| Savings Plans | 없음 | 상시 서빙 |

## 요금표

2026-12-03 게시 AWS Price List(온디맨드, Linux, 공유 테넌시) 기준입니다. 아래 LAB의 [prices.py](../labs/prices.py)로 다시 뽑을 수 있습니다.

| 인스턴스 | GPU | us-east-2 $/h | 서울 $/h | 하루(24h, us-east-2) |
| --- | --- | --- | --- | --- |
| g4dn.xlarge | T4 ×1 | 0.526 | 0.647 | $12.62 |
| g6.xlarge | L4 ×1 | 0.805 | 0.990 | $19.32 |
| inf2.xlarge | Inferentia2 ×1 | 0.758 | 0.910 | $18.19 |
| g5.xlarge | A10G ×1 | 1.006 | 1.237 | $24.14 |
| trn1.2xlarge | Trainium ×1 | 1.344 | 서울 없음 | $32.26 |
| g6e.xlarge | L40S ×1 | 1.861 | 2.288 | $44.66 |
| g4dn.12xlarge | T4 ×4 | 3.912 | 4.812 | $93.89 |
| g6.12xlarge | L4 ×4 | 4.602 | 5.658 | $110.45 |
| g5.12xlarge | A10G ×4 | 5.672 | 6.974 | $136.13 |
| g6e.12xlarge | L40S ×4 | 10.493 | 12.900 | $251.83 |
| trn1.32xlarge | Trainium ×16 | 21.500 | 서울 없음 | $516.00 |
| p4d.24xlarge | A100 40GB ×8 | 21.958 | 30.410 | $526.99 |
| g6e.48xlarge | L40S ×8 | 30.131 | 37.045 | $723.14 |
| p5.48xlarge | H100 ×8 | 55.040 | 75.955 | $1,320.96 |
| p5en.48xlarge | H200 ×8 | 63.296 | 87.348 | $1,519.10 |
| p6-b200.48xlarge | B200 ×8 | 113.933 | 서울 없음 | $2,734.39 |

함께 붙는 요금:

| 항목 | 요금 |
| --- | --- |
| EKS 클러스터 | $0.10/h |
| EKS Auto Mode 관리비 (인스턴스 요금에 추가) | g6e.xlarge $0.14516/h · g6e.12xlarge $0.81843/h · p5.48xlarge $2.64192/h |
| Capacity Block 예시 (튜토리얼 수치) | p5.48xlarge ×2, 8시간 약 $739 · 24시간 약 $1,993 |

서울은 us-east-2보다 g 계열 약 23%, p5 약 38% 비쌉니다. 데이터 위치 규정이 없다면 학습은 미국 리전이 유리하고, 지연이 중요한 서빙은 사용자와 가까운 리전을 고릅니다.

## 5. LAB — 요금표를 직접 만들고 월 비용 비교하기 (비용 $0)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　리전별 요금과 사용 시간 → 같은 작업의 총비용

1. **Skydive에 요청** “이 실습에서 ‘리전별 요금과 사용 시간’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 계산 가능한 값부터 손으로 구하세요. 실제 장비가 필요한 측정은 환경과 비용을 확인하고 추정값과 따로 기록하세요. 첫 실습은 ‘5-1. 두 리전 요금 뽑기’입니다.
3. **결과 확인** **같은 작업의 총비용**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** ODCR과 Capacity Block 모두 용량을 보장합니다. 상시 서빙에 Capacity Block이 맞지 않는 이유는?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 5-1. 두 리전 요금 뽑기

```bash
cd ai-mlops/gpu-capacity-planning/labs   # 저장소 루트에서
python3 prices.py --region us-east-2      > /tmp/prices-use2.txt
python3 prices.py --region ap-northeast-2 > /tmp/prices-icn.txt
join <(awk '$1 ~ /\./ {print $1, $2}' /tmp/prices-use2.txt | sort) \
     <(awk '$1 ~ /\./ {print $1, $2}' /tmp/prices-icn.txt  | sort) \
  | awk '{printf "%-18s %8.3f %8.3f  +%.0f%%\n", $1, $2, $3, ($3/$2-1)*100}' | sort -k2 -n
```

출처 URL과 게시 시각, 리전에 없는 타입은 화면(stderr)에 바로 보이고, 마지막 표는 리전 간 차이를 보여 줍니다.

예상 출력:

<!-- lab: expect match=lines -->
```text
# source: https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/20261203190139/us-east-2/index.csv
# "Publication Date","2026-12-03T19:01:39Z"
# 이 리전에 없음: trn2.48xlarge
# source: https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/20261203190139/ap-northeast-2/index.csv
# "Publication Date","2026-12-03T19:01:39Z"
# 이 리전에 없음: p6-b200.48xlarge, trn1.2xlarge, trn1.32xlarge, trn2.48xlarge
g4dn.xlarge           0.526    0.647  +23%
inf2.xlarge           0.758    0.910  +20%
g6.xlarge             0.805    0.990  +23%
g5.xlarge             1.006    1.237  +23%
g6e.xlarge            1.861    2.288  +23%
g4dn.12xlarge         3.912    4.812  +23%
g6.12xlarge           4.602    5.658  +23%
g5.12xlarge           5.672    6.974  +23%
g6e.12xlarge         10.493   12.900  +23%
p4d.24xlarge         21.958   30.410  +38%
g6e.48xlarge         30.131   37.045  +23%
p5.48xlarge          55.040   75.955  +38%
p5en.48xlarge        63.296   87.348  +38%
```

### 5-2. 상시 서빙 한 달 비용

결정표 예시(Llama 3.3 70B, 8K, 동시 32)는 02에서 BF16이면 p4d 이상, FP8이면 g6e.12xlarge가 후보였습니다.

```bash
python3 - <<'PY'
hours = 24 * 30
for name, rate in [("g6e.12xlarge (FP8)", 10.493), ("p4d.24xlarge (BF16)", 21.958), ("p5.48xlarge (BF16)", 55.040)]:
    print(f"{name:22s} 한 달 ${rate*hours:>10,.0f}")
PY
```

예상 출력:

<!-- lab: expect -->
```text
g6e.12xlarge (FP8)     한 달 $     7,555
p4d.24xlarge (BF16)    한 달 $    15,810
p5.48xlarge (BF16)     한 달 $    39,629
```

FP8로 바꾸는 결정 하나가 월 $8,000 이상 차이를 만듭니다. 정확도 평가 비용과 비교해 결정합니다.

### 5-3. Savings Plans 할인율 확인 (선택)

SP 요금은 별도 오퍼 파일(`AWSComputeSavingsPlan`)에 있습니다. 할인율은 타입·기간·선불 여부마다 달라 이 코스는 숫자를 고정하지 않습니다. [Savings Plans 요금 페이지](https://aws.amazon.com/savingsplans/compute-pricing/)에서 g6e.12xlarge, 1년, 선불 없음을 직접 조회해 결정표에 적어 보세요.

## 6. 제약사항

| 제약 | 의미 |
| --- | --- |
| Capacity Block은 선불·환불 불가 | 일정이 밀려도 돈은 나감. 종료 시각 30분 전부터 인스턴스 회수가 시작되므로 체크포인트를 미리 저장 |
| Capacity Block은 지정 타입만 | p·trn 계열 등 지원 타입만 ([지원 목록](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/capacity-blocks-using.html) 확인) |
| ODCR은 안 써도 과금 | 쓰지 않는 예약은 취소해야 비용이 멈춤 |
| Spot은 큰 GPU일수록 회수가 잦음 | p5 Spot은 사실상 확보가 어려움. 04의 placement score로 먼저 확인 |
| Savings Plans는 용량 보장 아님 | 할인만 해 줌. 재고가 없으면 여전히 못 띄움 |
| 요금 파일은 게시 시점 값 | 실제 청구는 Cost Explorer로 확인 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| `InsufficientInstanceCapacity` | 해당 AZ에 OD 재고 없음 | 다른 AZ·리전, 또는 ODCR·Capacity Block |
| `VcpuLimitExceeded` | GPU 인스턴스 vCPU 쿼터 부족 (G·VT는 L-DB2E81BA, P는 L-417A185B) | Service Quotas에서 증설 요청. 승인까지 며칠 걸릴 수 있음 |
| Spot 인스턴스가 자주 끊김 | 단일 타입·단일 AZ 요청 | 여러 타입·AZ를 섞고 capacity-optimized 할당 전략 사용 |

## 8. 확인 문제

1. ODCR과 Capacity Block 모두 용량을 보장합니다. 상시 서빙에 Capacity Block이 맞지 않는 이유는?
2. Savings Plans만 사 두면 재고 부족을 피할 수 있나요?
3. 결정표의 "구매 방식" 칸을 채우고, 한 달 비용을 적으세요.
