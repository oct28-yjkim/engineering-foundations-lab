# 02. vLLM 지표로 오토스케일 — 포화점을 재고 KEDA로 늘리기

[← 01 EKS GPU 노드](01-eks-gpu-nodes.md) · [코스 홈](../README.md) · [다음: 03 KV-aware 라우팅 →](03-dynamo-kv-routing.md)

[용어 사전](../glossary.md) · [튜토리얼: vLLM 모니터링](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/operations/monitoring-scaling/) · [AWS: 스케일링 임계값 찾기](https://docs.aws.amazon.com/eks/latest/userguide/ml-inference-autoscaling-thresholds.html) · [AWS: HPA·KEDA](https://docs.aws.amazon.com/eks/latest/userguide/ml-inference-autoscaling-hpa-keda.html) · [KEDA Prometheus scaler](https://keda.sh/docs/latest/scalers/prometheus/)

> **실습비:** 로컬 경로(kind + 가짜 vLLM) **$0**. 선택 EKS 경로는 01 강의 클러스터 + g6.xlarge 최대 2대 **약 $1.71/h**.

질문이 몰릴 때 모델을 언제 하나 더 띄워야 할까요? k6로 요청을 늘려 가며 vLLM에서 처리 순서를 기다리는 요청 수가 급증하는 지점을 찾습니다. 이 값을 바탕으로 KEDA와 HPA가 모델 복제본을 늘릴 기준을 정합니다.

이 강의를 마치면:

- 대기열 깊이(1차)와 p95 지연(2차)을 스케일 기준으로 쓰는 이유를 설명합니다.
- k6 계단식 부하로 포화점을 찾고, 그 직전 값을 임계값으로 정합니다.
- KEDA ScaledObject의 `threshold`, `activationThreshold`, `behavior`가 각각 무엇을 막는지 압니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 배치 자리 | 식당 테이블 수 | vLLM이 동시에 처리하는 요청 수 (KV cache 크기와 `max_num_seqs`가 정함) |
| `num_requests_running` | 앉아서 먹는 손님 | 현재 모델이 처리하고 있는 요청 수입니다. |
| `num_requests_waiting` | 줄 선 손님 | 처리할 자리가 나기를 기다리는 요청 수입니다. |
| 포화점 | 줄이 생기기 시작하는 손님 수 | 초당 요청 수(RPS)를 늘릴 때 대기열이 급격히 길어지기 시작하는 지점입니다. |
| ScaledObject | 자동 채용 규칙 | "줄이 replica당 4명을 넘으면 지점을 늘려라" |
| stabilizationWindow | 성급한 판단 방지 | 이 시간 동안의 추천값 중 가장 보수적인 값만 적용 |

## 2. 구조

**그림 2-1. 논리 구조: 대기열 지표에서 replica 수까지 KEDA·HPA 연결**

```mermaid
flowchart LR
    K6["k6<br/>계단식 RPS"] --> SVC["Service"]
    SVC --> P1["vLLM 파드 1<br/>/metrics"]
    SVC --> P2["vLLM 파드 2 (늘어난 것)"]
    PROM["Prometheus<br/>5초마다 수집"] -. scrape .-> P1
    PROM -. scrape .-> P2
    subgraph KEDA["KEDA"]
        OP["operator<br/>ScaledObject 감시"]
        MS["metrics-apiserver<br/>external metrics API"]
    end
    OP -- "쿼리" --> PROM
    HPA["HPA (KEDA가 생성)"] -- "외부 지표 조회" --> MS
    HPA -- "replicas" --> DEP["Deployment"]
    DEP --> P2
```

**그림 2-2. 물리 구조: 부하 생성기·관측·GPU 파드가 놓이는 곳**

```mermaid
flowchart TB
    K6["k6 (클러스터 밖)"] --> SVC["Service"]
    subgraph EKS["EKS 클러스터"]
        CP["관리형 컨트롤 플레인<br/>kube-controller-manager의 HPA"]
        subgraph CPU["범용 노드"]
            PROM["Prometheus"]
            KO["KEDA operator · metrics-apiserver"]
        end
        subgraph G1["GPU 노드 1"]
            P1["vLLM 파드 1"]
        end
        subgraph G2["GPU 노드 2 (스케일 아웃 때 추가)"]
            P2["vLLM 파드 2"]
        end
    end
    SVC --> P1
    SVC --> P2
    PROM -. "scrape" .-> P1
    CP -- "외부 지표 조회" --> KO
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class K6 ext
    class P1,P2 proc
    class PROM,KO,CP ctrl
```

KEDA는 직접 파드 수를 바꾸지 않습니다. ScaledObject를 보고 **HPA를 만들어 주고**, HPA가 묻는 외부 지표에 Prometheus 쿼리 결과를 대답합니다. 그래서 `kubectl get hpa`로 동작을 확인할 수 있습니다. KEDA만의 기능은 replica 0으로 줄이기(`minReplicaCount: 0`)와 `activationThreshold`입니다.

## 3. 동작 흐름

**그림 2-3. 동작 흐름: 부하가 포화점을 넘어 replica가 늘기까지**

```mermaid
sequenceDiagram
    autonumber
    participant L as k6 (RPS 증가)
    participant V as vLLM Pod
    participant P as Prometheus
    participant H as HPA (KEDA)
    participant D as Deployment
    L->>V: 8 RPS (자리 충분)
    V-->>P: waiting=0
    L->>V: 12 RPS (포화점 넘음)
    V->>V: 자리 8개 꽉 참 → waiting 증가
    P->>V: waiting=11
    H->>P: sum(waiting)=11, replica 1 → 평균 11 > 4
    H->>D: desired = ceil(11/4) = 3 (scaleUp 정책: 60초에 최대 2개 → 3)
    D->>V: 새 Pod 2개 (GPU면 노드 기동 + 모델 로딩 수 분)
    V-->>P: waiting=0
    Note over H,D: 부하가 줄어도 scaleDown 안정화 시간 동안은 유지
```

## 4. 기능 — 스케일 기준과 설정

| 트리거 | PromQL | 의미 | 임계값 정하는 법 |
| --- | --- | --- | --- |
| 1차: 대기열 | `sum(vllm:num_requests_waiting) or vector(0)` | 수요가 공급을 넘음 | k6 포화점 직전의 replica당 대기열 |
| 2차: p95 지연 | `histogram_quantile(0.95, sum(rate(vllm:e2e_request_latency_seconds_bucket[1m])) by (le))` | SLO 위반 직전 | SLO 값 (예: 5초) |

| ScaledObject 필드 | 튜토리얼 권장 | 막는 사고 |
| --- | --- | --- |
| `metricType: AverageValue` | 대기열 합 ÷ replica 수 | replica가 늘수록 기준이 자동으로 나뉨 |
| `activationThreshold: "1"` | 1 이상일 때만 스케일 시작 | 순간 스파이크에 GPU를 띄우는 낭비 |
| `scaleUp.stabilizationWindowSeconds: 30` | 빠르게 | 줄이 길어지는데 늦게 반응 |
| `scaleDown.stabilizationWindowSeconds: 300` 이상 | 느리게 | 내렸다가 바로 다시 올려 모델 로딩만 반복 |
| `scaleDown` 1개/120초 | 한 번에 하나씩 | 한꺼번에 줄여 남은 파드가 포화 |
| `maxReplicaCount` | NodePool `limits`와 맞춤 | Pending만 쌓이고 노드는 못 띄움 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　요청 대기와 처리량 → 포화 시점과 확장 신호

1. **Skydive에 요청** “이 실습에서 ‘요청 대기와 처리량’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 계산 가능한 값부터 손으로 구하세요. 실제 장비가 필요한 측정은 환경과 비용을 확인하고 추정값과 따로 기록하세요. 첫 실습은 ‘5-1. 포화점 재기 (로컬, Docker만, $0)’입니다.
3. **결과 확인** **포화 시점과 확장 신호**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** GPU 사용률(DCGM&#95;FI&#95;DEV&#95;GPU&#95;UTIL)을 스케일 기준으로 쓰면 안 되는 이유는?

실행기 계획 · 실행 후 직접 확인 1 / 기본 제외 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 5-1. 포화점 재기 (로컬, Docker만, $0)

[fake_vllm.py](../labs/local/fake_vllm.py)는 vLLM처럼 동작하는 가짜 서버입니다. 배치 자리 8개, 요청 하나에 prefill 80ms + 출력 32토큰 × 20ms = 0.72초가 걸리므로 이론상 최대 처리량은 8 ÷ 0.72 ≈ **11.1 RPS**입니다.

```bash
cd ai-inference/cloud-gpu-serving/labs/local
python3 fake_vllm.py --port 8000 --slots 8 --prefill-ms 80 --tpot-ms 20 &
bash watch_metrics.sh http://127.0.0.1:8000 > watch.log &
docker run --rm --network host -v "$PWD":/s grafana/k6:2.4.0 run -q \
  -e TARGET=http://127.0.0.1:8000 -e STEP_SECONDS=15 /s/saturation.js
kill %2 %1
cat watch.log
```

`--network host`는 Linux·WSL2에서 동작합니다. Docker Desktop(macOS)이면 `TARGET=http://host.docker.internal:8000`으로 바꿉니다.

출력 예시(2·4·6·8·10·12 RPS를 15초씩, 화살표 설명은 덧붙인 것):

```text
time      running  waiting       done    avg_e2e_s
05:02:24        5        0        189         0.72     ← 6~8 RPS: 자리 여유
05:02:49        8        0        405         0.72     ← 10 RPS: 자리 8개가 거의 다 참
05:02:59        8        2        509         0.72     ← 12 RPS: 줄이 생김
05:03:04        8        7        564         0.76
05:03:09        8       11        620         0.82     ← 대기열과 지연이 계속 증가
```

읽는 법: running이 자리 수(8)에 닿고 waiting이 0에서 늘기 시작하는 **10~12 RPS 사이가 포화점**입니다. 대기열은 포화점 위에서 시간이 갈수록 계속 커지므로, 임계값은 "포화점 직전 부하에서 잠깐씩 보이는 값"보다 조금 크게(여기서는 replica당 4) 잡습니다. 실제 vLLM에서는 AWS 문서 방법대로 워밍업 100회 후 10→70 RPS를 60초씩 올립니다.

### 5-2. KEDA 오토스케일 (로컬 kind, $0)

<!-- lab: skip reason="kind 클러스터와 Helm 차트 설치 필요(공통 러너에서 제외)" -->
```bash
source ai-inference/cloud-gpu-serving/labs/local/run.sh
up            # kind 클러스터 + serving·monitoring 네임스페이스
install       # Prometheus(어노테이션 기반 수집, 5초) + KEDA
deploy        # 가짜 vLLM Deployment·Service + ScaledObject
kubectl get scaledobject,hpa -n serving
```

`READY True`, HPA `TARGETS`에 `0/4 (avg)` 같은 값이 보이면 준비 완료입니다. 이제 부하를 겁니다.

<!-- lab: skip reason="kind 클러스터 필요, watch_scale은 Ctrl+C로 끝내는 감시 명령" -->
```bash
load          # k6 Job: 4→24 RPS, 60초씩
watch_scale   # 10초마다 replica 수와 HPA가 본 지표 (Ctrl+C로 종료)
promq 'sum(vllm:num_requests_waiting{model_name="fake-llm"})'
```

기대하는 모습: 12 RPS 구간에서 대기열이 4를 넘으면 replica가 1 → 3으로 늘고(60초에 최대 2개), 대기열이 다시 0으로 내려갑니다. replica 4개면 이론상 약 44 RPS까지 받습니다. k6 Job이 끝나면 2분(로컬 설정) 뒤부터 1분에 하나씩 줄어듭니다.

<!-- lab: skip reason="kind 클러스터와 Helm 차트 설치 필요(공통 러너에서 제외)" -->
```bash
down          # kind 클러스터 삭제
```

### 5-3. (선택) EKS에서 실제 vLLM으로 ($1.71/h)

01 강의 클러스터가 있어야 합니다.

<!-- lab: paid tier=gpu skip reason="kubectl get -w 감시 명령 포함" -->
```bash
source ai-inference/cloud-gpu-serving/labs/eks/run.sh
vllm_up       # Qwen3-0.6B, L4 한 장 (vllm/vllm-openai:v0.34.0)
keda_up       # Prometheus + KEDA + ScaledObject (대기열 replica당 10)
load          # 5→70 RPS 계단
kubectl get hpa -n serving -w
kubectl get nodeclaims -w     # replica 2가 되면 g6.xlarge 하나 더
down
```

먼저 `load` 결과로 포화점을 찾고 [scaledobject.yaml](../labs/eks/scaledobject.yaml)의 `threshold`를 고친 뒤 다시 적용하는 것이 순서입니다. 처음 값 10은 출발점일 뿐입니다.

## 6. 제약사항

| 제약 | 영향 | 대응 |
| --- | --- | --- |
| 가짜 vLLM은 KV cache·preemption·토큰 길이 분포가 없음 | 실제보다 포화가 깔끔함 | 실제 vLLM으로 5-3 |
| GPU 파드 기동이 2~10분 | 스케일 업이 늦어 그동안 대기열이 쌓임 | 최소 replica, 포화점보다 낮은 임계값 |
| `maxReplicaCount` > NodePool `limits` | Pending 파드만 늘어남 | 두 값을 맞춤 |
| `or vector(0)`이 없으면 파드가 0개일 때 쿼리 결과가 비어 KEDA 오류 | 스케일 판단 실패 | 쿼리에 항상 `or vector(0)` |

## 7. 문제 해결

| 증상 | 원인 | 확인·조치 |
| --- | --- | --- |
| ScaledObject `READY False` | Prometheus 주소 오류 | `kubectl describe scaledobject -n serving`, 서비스 이름 `prometheus-server.monitoring.svc:80` |
| HPA `TARGETS`가 `<unknown>` | 쿼리 결과 없음 | `promq '<쿼리>'`로 직접 실행, 파드 어노테이션 확인 |
| 부하가 끝났는데 안 줄어듦 | scaleDown 안정화 시간 | 정상. `behavior.scaleDown` 값 확인 |
| 늘었다 줄었다 반복 (flapping) | 임계값이 포화점과 너무 가까움, scaleDown 창이 짧음 | 임계값 조정, 창 300초 이상 |
| 대기열은 0인데 지연이 큼 | 긴 프롬프트·긴 출력 | 2차 트리거(p95)가 필요한 경우 |

## 8. 확인 문제

1. GPU 사용률(`DCGM_FI_DEV_GPU_UTIL`)을 스케일 기준으로 쓰면 안 되는 이유는?
2. 5-1에서 `--slots 16`으로 바꾸면 포화점은 몇 RPS 근처일까요? 직접 재 보세요.
3. `AverageValue` 대신 `Value`를 쓰면 replica가 늘어날 때 동작이 어떻게 달라지나요?
4. `minReplicaCount: 0`으로 두면 비용은 줄지만 어떤 사용자 경험 문제가 생기나요?
