# 04. Capacity Blocks와 가용량 확인 — 지금 실제로 살 수 있나

[코스 홈](../README.md) · [← 03 구매 옵션과 요금](03-purchase-options.md)

[용어 사전](../glossary.md) · [튜토리얼: Capacity Blocks 실전 가이드](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/capacity-blocks-guide/) · [CB/OD 가용량 모니터링](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/operations/cb-monitoring-system/)

원하는 날짜에 GPU를 몇 대까지 예약할 수 있을까요? AWS는 남은 수량을 직접 알려 주지 않습니다. 요청 수량을 바꿔 가며 예약 가능한 최대치를 추정하고 Spot은 배치 가능성 점수로 확인합니다. 두 조회 모두 무료이며 실제 구매는 하지 않습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 오퍼링 (offering) | 예약 사이트의 "예약 가능" 슬롯 | 특정 타입·수량·기간·시작일로 살 수 있는 Capacity Block 후보 |
| `describe-capacity-block-offerings` | 슬롯 검색 버튼 | 오퍼링 조회 API. 수량을 넣어야 하고 "있다/없다"와 가격만 답함 |
| 이진 탐색 | 숫자 맞히기 게임 (업·다운) | 1~64를 반씩 줄여 가며 "있음"이 나오는 최대 수량 찾기. 약 6회면 끝 |
| `purchase-capacity-block` | 결제 버튼 | 실제 구매. **선불·환불 불가.** 이 강의에서는 실행하지 않음 |
| Spot placement score | 일기 예보의 강수 확률 | 지정한 타입·수량을 Spot으로 받을 가능성을 리전·AZ별 1~10점으로 표시 |

## 2. 구조 — 조회와 구매의 경계

**그림 4-1. 논리 구조: 조회와 구매의 경계**

```mermaid
flowchart LR
    ME["나 / cb_probe.py"] -->|"조회 (무료)"| D["DescribeCapacity<br/>BlockOfferings"]
    ME -->|"조회 (무료)"| S["GetSpotPlacementScores"]
    ME -.->|"구매 (선불·환불 불가)<br/>이 강의에서 실행 안 함"| P["PurchaseCapacityBlock"]
    P --> R["Capacity Reservation<br/>(시작일에 활성화)"]
    R --> L["RunInstances / Karpenter / Slurm<br/>예약 ID 지정해 실행"]
```

**물리 구조: 해당 없음** — 이 강의는 조회·구매 API를 다룹니다. Capacity Block으로 받은 노드가 놓이는 UltraCluster 배치는 [분산 학습 04강](../../distributed-training/lessons/04-large-scale-stack.md)에서 봅니다.

## 3. 동작 흐름 — 이진 탐색

**그림 4-2. 동작 흐름: 이진 탐색**

```mermaid
sequenceDiagram
    autonumber
    participant C as cb_probe.py
    participant A as EC2 API
    C->>A: p5.48xlarge × 32대, 24시간?
    A-->>C: 없음
    C->>A: × 16대?
    A-->>C: 없음
    C->>A: × 8대?
    A-->>C: 있음 (선불 $X, 시작일 Y)
    C->>A: × 12대?
    A-->>C: 있음
    C->>A: × 14대?
    A-->>C: 없음
    C->>A: × 13대?
    A-->>C: 있음
    Note over C: 최대 13대, 6회 조회로 결론
```

튜토리얼의 [CB/OD 가용량 모니터링](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/operations/cb-monitoring-system/)은 이 탐색을 Lambda로 주기 실행해 리전·타입별 가용량 추이를 대시보드로 쌓습니다. 이 강의는 같은 원리를 스크립트 하나로 손에 익힙니다.

## 4. 기능 — 두 조회 비교

| 항목 | Capacity Block 오퍼링 | Spot placement score |
| --- | --- | --- |
| 알려 주는 것 | 특정 수량·기간 블록의 존재, 시작일, 선불 금액 | 성공 가능성 점수 1~10 |
| 수량 의미 | 정확 (있으면 그 수량을 살 수 있음) | 간접 (점수가 높을수록 받기 쉬움) |
| 범위 | 리전 1개, 타입 1개 | 여러 리전·타입을 한 번에 |
| 비용 | 무료 | 무료 (요청 수 제한 있음) |
| 필요 권한 | `ec2:DescribeCapacityBlockOfferings` | `ec2:GetSpotPlacementScores` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　예약 기간과 시작 시점 → 필요한 시간에 확보 가능한 용량

1. **Skydive에 요청** “이 실습에서 ‘예약 기간과 시작 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 계산 가능한 값부터 손으로 구하세요. 실제 장비가 필요한 측정은 환경과 비용을 확인하고 추정값과 따로 기록하세요. 첫 실습은 ‘5-1. 오프라인 연습 (계정 불필요, 비용 $0)’입니다.
3. **결과 확인** **필요한 시간에 확보 가능한 용량**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 가용량이 1~64 사이일 때 이진 탐색은 최대 몇 번 조회하나요?

실행기 계획 · 출력 대조 1 / 기본 제외 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 5-1. 오프라인 연습 (계정 불필요, 비용 $0)

가용량이 13대라고 가정하고 탐색 과정을 봅니다.

```bash
cd ai-mlops/gpu-capacity-planning/labs   # 저장소 루트에서
python3 cb_probe.py --mock 13 --type p5.48xlarge
```

예상 출력:

<!-- lab: expect -->
```text
  InstanceCount=32 → 없음
  InstanceCount=16 → 없음
  InstanceCount= 8 → 있음 (1개)
  InstanceCount=12 → 있음 (1개)
  InstanceCount=14 → 없음
  InstanceCount=13 → 있음 (1개)
p5.48xlarge 24시간: 최대 13대까지 예약 가능 (조회 6회)
  가장 싼 13대 블록: mock-1a 시작 mock 선불 $13,000.00 = 대당 시간당 $41.67
```

`--mock 0`, `--mock 64`로 바꿔 경계에서 몇 번 조회하는지도 확인해 보세요.

### 5-2. 실제 조회 (AWS 계정 필요, 조회만이라 비용 $0)

AWS CLI v2와 위 권한이 있는 자격 증명이 필요합니다. **구매 명령은 쓰지 않습니다.**

<!-- lab: skip reason="AWS 계정 자격 증명 필요" -->
```bash
aws sts get-caller-identity --query Account --output text

# 블록 하나 직접 조회: p5 2대, 24시간
aws ec2 describe-capacity-block-offerings --region us-east-2 \
  --instance-type p5.48xlarge --instance-count 2 --capacity-duration-hours 24 \
  --query 'CapacityBlockOfferings[].{az:AvailabilityZone,start:StartDate,fee:UpfrontFee}' --output table

# 최대 수량 추정
python3 cb_probe.py --type p5.48xlarge --hours 24 --region us-east-2
```

읽는 법: 선불 금액 ÷ 수량 ÷ 시간 = 대당 시간당 가격입니다. 03 강의 요금표의 온디맨드 $55.04와 비교하세요. Capacity Block 가격은 수요에 따라 바뀌어 온디맨드보다 쌀 때도 비쌀 때도 있습니다.

### 5-3. Spot placement score (AWS 계정 필요, 비용 $0)

<!-- lab: skip reason="AWS 계정 자격 증명 필요" -->
```bash
aws ec2 get-spot-placement-scores --region us-east-1 \
  --instance-types g6e.xlarge g6.xlarge --target-capacity 2 \
  --region-names us-east-1 us-east-2 us-west-2 ap-northeast-2 \
  --query 'SpotPlacementScores[].{region:Region,score:Score}' --output table

aws ec2 get-spot-placement-scores --region us-east-1 \
  --instance-types p5.48xlarge --target-capacity 1 \
  --region-names us-east-1 us-east-2 us-west-2 \
  --query 'SpotPlacementScores[].{region:Region,score:Score}' --output table
```

g 계열과 p5의 점수 차이를 비교해 보세요. 점수가 낮은 조합으로 Spot을 요청하면 대기하거나 곧 회수될 가능성이 큽니다.

## 6. 제약사항

| 제약 | 의미 |
| --- | --- |
| 오퍼링은 조회 순간의 값 | 몇 분 뒤 사라질 수 있음. 주기적으로 조회해 추이를 봐야 의미가 있음 |
| 이진 탐색은 단조성 가정 | "13대가 있으면 12대도 있다"고 가정. 시작일·AZ가 수량마다 다를 수 있음 |
| 기간 형식 | 24~336시간은 24시간 단위, 그 이상은 168시간(7일) 단위 |
| 예약 가능 시점 | 최대 8주 앞까지만 예약 가능 |
| placement score는 확률 | 10점이어도 보장 아님. 요청 수 제한이 있어 반복 조회는 간격을 둘 것 |
| 구매는 선불·환불 불가 | 이 코스의 어떤 LAB도 구매하지 않음 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| `UnauthorizedOperation` | IAM 권한 없음 | 위 두 권한을 정책에 추가 |
| 모든 수량에서 "없음" | 해당 리전에 그 타입이 없거나 블록 매진 | 03 prices.py로 리전 출시 여부 확인, 다른 리전·기간 조회 |
| `InvalidParameterValue` (duration) | 기간 형식 위반 | 24의 배수(≤336) 또는 168의 배수 사용 |
| 구매했는데 인스턴스가 안 뜸 | 시작일 전이거나 예약 ID 미지정 | 시작일 확인, `--capacity-reservation-specification`으로 예약 ID 지정 |

## 8. 확인 문제

1. 가용량이 1~64 사이일 때 이진 탐색은 최대 몇 번 조회하나요?
2. Capacity Block 오퍼링 조회와 Spot placement score 중 "정확한 수량"을 알려 주는 것은?
3. 결정표의 "리전 / 가용량" 칸을 채우고, 00 강의 결정표를 완성하세요.
