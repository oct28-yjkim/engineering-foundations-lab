# 00. 개요 — 내 PC의 vLLM을 클라우드 GPU로 옮기면 생기는 일

[코스 홈](../README.md) · [환경 준비](../environment.md) · [다음: 01 EKS GPU 노드 →](01-eks-gpu-nodes.md)

[용어 사전](../glossary.md) · [튜토리얼: AI 인프라 의사결정 가이드](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/infra-decision-guide/)

내 컴퓨터에서 질문 하나에 곧잘 답하던 모델을 팀에 공개했다고 해 봅시다. 아침 회의가 끝나자 여러 사람이 동시에 접속해 답을 기다립니다. 모델을 하나 더 띄우기로 했는데, 정작 그 모델이 쓸 GPU는 누가 준비할까요?

클라우드에서는 모델을 실행할 프로그램을 하나 더 띄우는 일과 GPU가 달린 컴퓨터를 한 대 더 빌리는 일을 따로 처리합니다. 남는 GPU가 없으면 프로그램은 자리가 날 때까지 기다립니다. 두 번째 컴퓨터가 준비된 뒤에는 새 요청을 어느 쪽으로 보낼지도 정해야 합니다.

여기서 한 가지 더 궁금해집니다. **두 번째 컴퓨터를 얼마나 오래 켜 두게 될까요?** 이번에는 AWS 계정을 만들지 않고 파이썬으로 세 실습의 예상 비용부터 계산합니다. 01강에서 GPU를 붙이고, 02강에서 요청에 따라 수를 조절하고, 03강에서 요청을 나누는 순서로 이어집니다.

이 강의를 마치면:

- 클라우드 GPU 서빙의 층(용량 → 노드 → 서빙 엔진 → 스케일러 → 라우터)을 그립니다.
- "파드를 늘리는 스케일러"와 "노드를 늘리는 스케일러"가 왜 따로 있고 어떻게 맞물리는지 설명합니다.
- 튜토리얼이 Self-managed 추론에 EKS를 권하는 이유를 압니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| GPU 노드 | GPU가 달린 서버 한 대 | GPU가 달린 클라우드 서버입니다. g6.xlarge에는 L4 1장, g6e.xlarge에는 L40S 1장이 있습니다. |
| replica | 같은 가게의 지점 | 같은 모델을 실행하는 vLLM 파드 하나입니다. |
| 파드 오토스케일러 | 직원 수 조정 | KEDA와 HPA가 요청량 같은 지표를 보고 실행할 파드 수를 조절합니다. |
| 노드 오토스케일러 | 매장 임대 | 실행할 자리가 없는 파드가 생기면 Karpenter가 서버를 추가합니다. |
| 라우터 | 안내 데스크 | 요청을 어느 replica로 보낼지 정함 (round-robin, prefix/KV-aware) |

## 2. 구조

**그림 0-1. 물리 구조: EKS 클러스터 안 라우터·GPU 노드·오토스케일러**

```mermaid
flowchart TB
    C["클라이언트 (OpenAI API)"] --> RT
    subgraph EKS["EKS Auto Mode 클러스터"]
        RT["라우터<br/>round-robin · KV-aware (03)"]
        subgraph GPU1["GPU 노드 A (g6/g6e)"]
            W1["vLLM replica 1"]
        end
        subgraph GPU2["GPU 노드 B (필요할 때만)"]
            W2["vLLM replica 2"]
        end
        PROM["Prometheus<br/>vllm:* 지표 수집"]
        KEDA["KEDA (02)<br/>대기열 깊이 → replica 수"]
        KP["Karpenter / Auto Mode (01)<br/>Pending 파드 → GPU 노드"]
    end
    RT --> W1
    RT --> W2
    W1 -. 지표 .-> PROM
    W2 -. 지표 .-> PROM
    PROM --> KEDA
    KEDA -- "replica 1→2" --> W2
    KP -- "노드 기동" --> GPU2
```

**그림 0-2. 논리 구조: 부하가 GPU 노드 수로 이어지는 2단 스케일링**

```mermaid
flowchart LR
    REQ["요청 증가"] --> Q["replica 대기열 증가<br/>vllm:num_requests_waiting"]
    Q --> KEDA["KEDA·HPA<br/>replica 수 결정"]
    KEDA --> PEND["새 파드 Pending<br/>GPU 자리 없음"]
    PEND --> KP["Karpenter·Auto Mode<br/>GPU 노드 추가"]
    KP --> READY["모델 적재 후 Ready"]
    READY --> RT["라우터가 새 replica에도 분산"]
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class Q,KEDA,KP ctrl
    class REQ,PEND,READY,RT proc
```

## 3. 동작 흐름 — 부하가 몰렸을 때 (2단 스케일)

**그림 0-3. 동작 흐름: 부하가 몰렸을 때 (2단 스케일)**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자 트래픽
    participant V as vLLM replica 1
    participant P as Prometheus
    participant K as KEDA/HPA
    participant A as Auto Mode (Karpenter)
    participant N as 새 GPU 노드
    U->>V: RPS 증가
    V->>V: 배치 자리가 차서 대기열(num_requests_waiting) 증가
    P->>V: 5~15초마다 /metrics 수집
    K->>P: 쿼리: sum(vllm:num_requests_waiting)
    K->>K: 임계값 초과 → replica 1 → 2
    Note over K,A: 새 Pod는 GPU 자리가 없어 Pending
    A->>N: NodePool 규칙대로 GPU 인스턴스 기동 (1~3분)
    N->>N: 이미지 pull + 모델 로딩 + CUDA graph (2~10분)
    N-->>U: Ready 후 트래픽 분산
```

이 그림에서 중요한 숫자는 **새 replica가 실제로 일을 받기까지 걸리는 시간(수 분)**입니다. 그래서 GPU 서빙의 스케일 다운은 보수적으로(300초 이상 안정화), 스케일 업 기준은 포화 직전 값으로 잡습니다(02 강의).

## 4. 기능 — 어떤 운영 방식을 고르나

튜토리얼 [의사결정 가이드](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/infra-decision-guide/)의 요약입니다.

| 방식 | 언제 | 이 저장소에서 |
| --- | --- | --- |
| Amazon Bedrock (관리형) | 지원 모델로 충분, 운영 인력 없음 | 다루지 않음 |
| SageMaker 엔드포인트 | 관리형 + 내 모델 | 다루지 않음 |
| EKS Self-managed 추론 | 내 모델·엔진·라우팅을 직접 제어, 여러 모델 통합 | **이 코스** |
| EC2 단독 | 한두 대 고정 | [vLLM](../../vllm/README.md) 경로를 EC2에서 |

EKS를 쓰는 이유는 두 스케일러(KEDA, Karpenter)와 라우터를 표준 리소스로 조합할 수 있기 때문입니다.

## 5. LAB — 비용 감각 잡기 ($0)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　요청량과 GPU 사용 시간 → 요청당 비용 추정치

1. **Skydive에 요청** “이 실습에서 ‘요청량과 GPU 사용 시간’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 계산 가능한 값부터 손으로 구하세요. 실제 장비가 필요한 측정은 환경과 비용을 확인하고 추정값과 따로 기록하세요.
3. **결과 확인** **요청당 비용 추정치**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** KEDA만 있고 노드 오토스케일러가 없으면 replica를 늘릴 때 무슨 일이 생기나요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

AWS 계정 없이 이 코스의 요금 계산만 해 봅니다. 시간당 요금은 AWS Price List(us-east-2, 2026-12-01 적용) 값입니다.

```bash
python3 - <<'PY'
labs = {
    "01 GPU 노드 확인 (g6.xlarge 1대, 1시간)":       (0.805 + 0.10, 1.0),
    "02 EKS 오토스케일 (g6.xlarge 최대 2대, 1.5시간)": (0.805 * 2 + 0.10, 1.5),
    "03 Dynamo KV 라우팅 (g6e.xlarge 2대, 3시간)":     ((1.861 + 0.145) * 2 + 0.10, 3.0),
}
total = 0
for name, (rate, hours) in labs.items():
    cost = rate * hours
    total += cost
    print(f"{name:45s} ${rate:5.2f}/h × {hours}h = ${cost:5.2f}")
print(f"{'합계':45s} ${total:5.2f}  (Auto Mode 관리비 일부·EBS·EFS·NAT 제외)")
PY
```

예상 출력:

<!-- lab: expect -->
```text
01 GPU 노드 확인 (g6.xlarge 1대, 1시간)              $ 0.91/h × 1.0h = $ 0.91
02 EKS 오토스케일 (g6.xlarge 최대 2대, 1.5시간)         $ 1.71/h × 1.5h = $ 2.57
03 Dynamo KV 라우팅 (g6e.xlarge 2대, 3시간)         $ 4.11/h × 3.0h = $12.34
합계                                            $15.81  (Auto Mode 관리비 일부·EBS·EFS·NAT 제외)
```

합계보다 먼저 03강의 금액을 보세요. 이 예산에서 03강 하나가 약 12달러를 차지하는 건 단가가 높은 장비를 두 대씩 세 시간 쓰기 때문입니다. 표에 빠진 저장 공간과 네트워크 등의 비용도 있습니다. 실제로 빌리기 전에는 [환경 준비](../environment.md)에서 비용 항목과 종료 절차를 확인하세요.

## 6. 제약사항

| 제약 | 영향 | 대응 |
| --- | --- | --- |
| GPU 파드 기동이 수 분 | 스파이크에 늦게 반응 | 최소 replica 유지, 포화 직전 임계값 |
| GPU 노드는 비싸고 쿼터가 있음 | 신규 계정은 G·VT 한도 0일 수 있음 | `quota_check`, 미리 증설 요청 |
| 리전마다 GPU 종류·가격이 다름 | 서울은 us-east-2보다 23~38% 비쌈 | [GPU 용량 계획](../../../ai-mlops/gpu-capacity-planning/README.md) |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| replica는 늘었는데 계속 Pending | NodePool limits, 쿼터, AZ 용량 (01) |
| 스케일이 너무 늦음 | 쿼리 창 크기, pollingInterval, stabilizationWindow (02) |
| GPU를 늘려도 TTFT가 안 줄어듦 | 라우팅이 캐시를 깨뜨리는지 (03) |

## 8. 확인 문제

1. KEDA만 있고 노드 오토스케일러가 없으면 replica를 늘릴 때 무슨 일이 생기나요?
2. GPU 서빙에서 scale down 안정화 시간을 CPU 웹 서비스보다 길게 잡는 이유는?
3. round-robin 라우팅이 GPU를 늘릴수록 prefix cache 효율을 떨어뜨리는 이유를 설명하세요.
