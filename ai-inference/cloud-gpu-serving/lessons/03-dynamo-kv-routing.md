# 03. KV-aware 라우팅 — 캐시를 가진 GPU로 보내기 (NVIDIA Dynamo)

[← 02 오토스케일](02-autoscaling.md) · [코스 홈](../README.md)

[용어 사전](../glossary.md) · [튜토리얼: KV-Aware Routing (Dynamo)](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/orchestration/dynamo-kv-routing/) · [Dynamo 라우터 개요 (v1.4.0)](https://docs.dynamo.nvidia.com/dynamo/v1.4.0/knowledge-base/modular-components/router/overview) · [Dynamo KV-aware 라우팅 설정](https://docs.dynamo.nvidia.com/dynamo/kubernetes/kv-aware-routing/using-the-dynamo-frontend)

> **실습비:** g6e.xlarge(L40S 48GB) 2대 × ($1.861 + Auto Mode 관리비 $0.145) + EKS $0.10 = **약 $4.11/h** (us-east-2), 여기에 EFS 약 16GB와 Elastic Throughput 요금. 클러스터 생성 15분 + 준비 30분 + A/B 30분 + 정리 15분이면 **1회 약 $12~15**입니다.

같은 문서에 대해 두 번째 질문을 보낼 때, 첫 질문을 처리한 GPU에 계산 결과가 남아 있다면 문서 앞부분을 다시 계산할 필요가 없습니다. Dynamo는 각 GPU에 남은 **KV 캐시**와 현재 부하를 함께 보고 요청을 보낼 곳을 고릅니다.

이 강의를 마치면:

- round-robin이 GPU를 늘릴수록 캐시 효율을 떨어뜨리는 이유와, KV 라우터가 캐시를 "나눠 가지게" 만드는 원리를 설명합니다.
- 라우터의 비용식 `prefill_load_scale × (prompt_blocks − overlap_credit × cached_blocks) + active_decode_blocks`를 읽고 손으로 계산합니다.
- 같은 워커 2대 앞에 KV 라우터와 round-robin 프런트엔드를 두고 TTFT·캐시 적중률을 A/B로 비교합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| prefix caching | 지난번 계산 메모 재사용 | 이전 요청과 첫 토큰부터 일치하는 구간의 계산 결과를 다시 쓰는 방법입니다. |
| KV 블록 | 메모 한 장 | 토큰 16개 분량의 Key/Value 텐서 묶음 (vLLM 기본 블록 크기) |
| KV 이벤트 | "메모 추가/폐기" 알림 | 워커가 `BlockStored`/`BlockRemoved`를 ZMQ로 보냄 |
| radix tree | 블록 인덱스 | 블록 해시로 "이 앞부분을 어느 워커가 가졌나"를 찾는 트리 |
| frontend | 접수처 | OpenAI API를 받고, 토큰화·해시·라우팅을 하는 Dynamo 컴포넌트 |
| first-touch / repeat | 첫 방문 / 재방문 | 테넌트의 첫 요청(항상 캐시 없음) / 이후 요청(캐시 가능) |

## 2. 구조

**그림 3-1. 물리 구조: Dynamo 프런트엔드·워커가 놓인 노드**

```mermaid
flowchart TB
    C["클라이언트 / 벤치마크"] --> FE["Frontend :8000<br/>DYN_ROUTER_MODE=kv<br/>credit 4.0, load scale 1.0"]
    C --> FRR["FrontendRR :8000<br/>DYN_ROUTER_MODE=round-robin<br/>(비교용)"]
    subgraph CPU["Auto Mode 범용 노드"]
        FE
        FRR
        OPR["Dynamo operator · NATS"]
        MON["Prometheus · Grafana · DCGM"]
    end
    subgraph G1["g6e.xlarge #1 (L40S)"]
        W1["VllmWorker 1<br/>--enable-prefix-caching<br/>--kv-events-config (zmq)<br/>--num-gpu-blocks-override 2048"]
    end
    subgraph G2["g6e.xlarge #2 (L40S)"]
        W2["VllmWorker 2"]
    end
    FE --> W1
    FE --> W2
    FRR --> W1
    FRR --> W2
    W1 -. "KV 이벤트" .-> FE
    W2 -. "KV 이벤트" .-> FE
    EFS[("Amazon EFS /models/Qwen3-8B<br/>ReadWriteMany, 읽기 전용 마운트")] --- W1
    EFS --- W2
    EFS --- FE
```

**그림 3-2. 논리 구조: KV-aware 라우터가 워커를 고르는 기준**

```mermaid
flowchart LR
    REQ["요청 토큰"] --> HB["prefix 블록 해시"]
    EV["워커의 KV 이벤트<br/>저장·삭제된 블록"] --> IDX[("라우터의 블록 인덱스<br/>워커별 보유 블록")]
    HB --> OV["워커별 겹치는 블록 수"]
    IDX --> OV
    LD["워커별 부하<br/>진행 중 요청·KV 사용률"] --> SC
    OV --> SC["점수 = 재사용 이득 − 부하 비용"]
    SC --> PICK["가장 좋은 워커로 전달"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class HB,OV,SC,PICK proc
    class IDX store
    class EV,LD ctrl
```

| 구성 요소 | 하는 일 | 튜토리얼 원본 파일 |
| --- | --- | --- |
| AWS vLLM DLC (vLLM 0.26.0) | 워커·프런트엔드 공용 이미지. 시작 시 `ai-dynamo==1.4.0` 설치(약 15초) | `scripts/dlc-dynamo-entrypoint.sh` |
| EFS `model-cache` | 모든 파드가 같은 모델 파일을 읽음. Run:ai Model Streamer가 GPU로 직접 스트리밍 | `manifests/efs-model-storage.yaml`, `model-download-job.yaml` |
| DynamoGraphDeployment | 프런트엔드 2개 + 워커 2개를 한 리소스로 | `manifests/qwen3-8b-kv-router.yaml` |
| GPU NodePool | g6e.xlarge만, GPU 최대 2장, 비면 5분 뒤 반납 | `manifests/gpu-nodepool.yaml` |
| 벤치마크 | 테넌트 8개 × 약 5,500토큰 시스템 프롬프트, 번갈아 160요청 | `scripts/kv_routing_bench.py` |

`--num-gpu-blocks-override 2048`은 **실습용 장치**입니다. 워커당 KV cache를 2048 × 16 = 32,768토큰으로 줄여, 테넌트 8개(약 44K토큰)가 GPU 한 대에는 안 들어가고 두 대에는 나눠 들어가게 만듭니다. 원래 L40S는 Qwen3-8B KV를 약 17만 토큰 담을 수 있어 차이가 안 보입니다.

## 3. 동작 흐름 — 요청 하나가 워커를 고르기까지

**그림 3-3. 동작 흐름: 요청 하나가 워커를 고르기까지**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant F as Frontend (KV 라우터)
    participant W1 as Worker 1
    participant W2 as Worker 2
    W1-->>F: KV 이벤트: 테넌트 A 블록 340개 저장
    W2-->>F: KV 이벤트: 테넌트 B 블록 340개 저장
    C->>F: 테넌트 A 요청 (5,500토큰 ≈ 344블록)
    F->>F: 토큰화 → 블록 해시 → radix tree 조회
    F->>F: W1 겹침 340, W2 겹침 0
    F->>F: 비용 W1 = 1×(344 − 4×340) + 디코드 = 음수 → 최소
    F->>F: 비용 W2 = 1×(344 − 0) + 디코드 = 344
    F->>W1: 라우팅
    W1->>W1: 340블록 재사용, 4블록만 prefill (TTFT 약 70ms)
    W1-->>C: 응답
```

같은 요청이 round-robin으로 W2에 가면 344블록을 전부 prefill합니다(L40S에서 약 450ms). 그리고 W2도 테넌트 A를 캐시하게 되어, 두 GPU가 모든 테넌트를 각자 담으려다 32K 한도에서 서로 밀어냅니다.

## 4. 기능 — 라우터 설정과 효과

| 설정 | 기본 | LAB | 효과 |
| --- | --- | --- | --- |
| `DYN_ROUTER_MODE` | - | `kv` / `round-robin` | 라우팅 방식 |
| `DYN_ROUTER_KV_OVERLAP_SCORE_CREDIT` | 1.0 | 4.0 | 캐시 블록 하나가 prefill 비용을 몇 배로 깎는지. 1.0이면 바쁜 캐시 보유자보다 한가한 워커를 고르는 경우가 많아 적중률이 round-robin 근처로 떨어짐 |
| `DYN_ROUTER_PREFILL_LOAD_SCALE` | 1.0 | 1.0 | prefill 부하 가중치. 2.0이면 이미 prefill 중인 워커를 피함 |
| 벤치 `--concurrency 1` | - | 선택 | 부하 균형 요인을 없애 캐시 효과만 분리 |
| 벤치 `--pattern random` | turns | 선택 | 테넌트가 무작위로 오면 round-robin도 우연히 적중해 차이가 줄어듦 |

튜토리얼 실측(2× g6e.xlarge, 기본값): KV 라우터 prefix-cache 적중률 **85~87%** vs round-robin **60~70%**, 재방문 평균 TTFT **35~50% 감소**, p90 35~40% 감소, 같은 GPU로 **초당 요청 15~25% 증가**.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　요청 접두사의 중복 → 캐시를 재사용할 수 있는 라우팅 대상

1. **Skydive에 요청** “이 실습에서 ‘요청 접두사의 중복’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘5-1. 클러스터·EFS·모델 (약 40분, $0.10/h + EFS)’입니다.
3. **결과 확인** **캐시를 재사용할 수 있는 라우팅 대상**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** llm-d의 prefix-aware 스코어러와 Dynamo KV 라우터는 "캐시 상태를 아는 방법"이 어떻게 다른가요?

실행기 계획 · 기본 제외 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[run.sh](../labs/dynamo/run.sh)는 튜토리얼 원본(커밋 `f7ac3b2`)의 `dynamo-kv-routing` 폴더에서 명령을 실행합니다.

### 5-1. 클러스터·EFS·모델 (약 40분, $0.10/h + EFS)

<!-- lab: paid tier=gpu -->
```bash
export AWS_REGION=us-east-2
source ai-inference/cloud-gpu-serving/labs/dynamo/run.sh
step0_get            # 원본 받기, G·VT 쿼터 8 이상, g6e.xlarge 판매 AZ
step1_cluster        # eksctl (15분) + gp3 StorageClass + GPU NodePool
step2_efs            # EFS CSI 애드온(Pod Identity) + 파일 시스템 + AZ별 마운트 타깃
step3_model          # PVC + Qwen3-8B 다운로드 Job (5~10분, DOWNLOAD_COMPLETE로 끝남)
step4_monitoring     # kube-prometheus-stack 92.17.1 + dcgm-exporter 4.8.4 + 실습 대시보드
step5_dynamo         # Dynamo platform 1.4.0 (operator, NATS, CRD)
```

### 5-2. 그래프 배포 (여기부터 $4.11/h)

<!-- lab: paid tier=gpu skip reason="Ctrl+C로 끝내는 감시(-w) 명령" -->
```bash
step6_graph
kubectl get nodeclaims -w                       # g6e.xlarge 2대
kubectl get pods -n dynamo-system -o wide -w    # frontend 2 + worker 2 Running/Ready
kubectl logs -n dynamo-system -f \
  -l nvidia.com/dynamo-graph-deployment-name=qwen3-8b-kv,nvidia.com/dynamo-component-type=worker \
  --max-log-requests=4
```

워커 로그에서 볼 것: `[lab] versions: {'ai-dynamo': '1.4.0', ... 'vllm': '0.26.0'}`, `Loading safetensors using Runai Model Streamer`, `# GPU blocks: 2048`.

### 5-3. 스모크 테스트

<!-- lab: paid tier=gpu -->
```bash
smoke                # 두 프런트엔드 port-forward(8000, 8001), /v1/models, 짧은 채팅, 라우터 로그
```

### 5-4. A/B 측정

<!-- lab: paid tier=gpu -->
```bash
ab_test              # 클러스터 안 임시 Pod에서 벤치마크 2회(새 seed), 결과는 lab-workspaces/aws-gpu/out-*.txt
```

출력 예시(튜토리얼 실측 한 쌍):

```text
[kv-router] results  (wall 38.3s, 4.18 req/s, failures=0)
  TTFT first-touch         n=8    mean=    680 ms  p50=    736 ms  p90=    923 ms
  TTFT repeat (cacheable)  n=152  mean=    119 ms  p50=     74 ms  p90=    312 ms
  prefix-cache hit (all workers)       87.1%  (ceiling ~95%: first touches always miss)
[round-robin] results  (wall 47.6s, 3.36 req/s, failures=0)
  TTFT first-touch         n=8    mean=    666 ms  p50=    565 ms  p90=    930 ms
  TTFT repeat (cacheable)  n=152  mean=    240 ms  p50=     89 ms  p90=    520 ms
  prefix-cache hit (all workers)       60.0%  (ceiling ~95%: first touches always miss)
```

읽는 법:

- **first-touch**는 두 방식 모두 전체 prefill이라 비슷해야 정상입니다.
- **repeat**가 핵심입니다. 적중이면 약 70ms, 실패면 약 450~500ms입니다. p50은 둘 다 적중, **p90에서 round-robin은 실패(520ms), KV 라우터는 대부분 적중(312ms)**입니다.
- 적중률 상한이 약 95%인 이유: 160요청 중 8개는 첫 방문이라 무조건 실패입니다.

Grafana(`kubectl port-forward -n monitoring svc/kube-prometheus-stack-grafana 3000:80`, admin / dynamo-lab)의 **Dynamo KV-Aware Routing (lab)** 대시보드에서 두 실행의 적중률·계산된 prompt 토큰·tensor 활동을 나란히 봅니다.

### 5-5. 라우터 튜닝

<!-- lab: paid tier=gpu -->
```bash
tune 1.0 && sleep 60 && _bench qwen3-8b-kv-frontend kv-credit1 $RANDOM   # Dynamo 기본값: 적중률이 round-robin 쪽으로
tune 0.0 && sleep 60 && _bench qwen3-8b-kv-frontend kv-credit0 $RANDOM   # 캐시 무시, 부하만
tune 4.0                                                                  # 원래대로
```

프런트엔드만 재시작되고 워커와 캐시는 그대로 남습니다. seed는 매번 새로 써야 이전 실행의 캐시 덕을 보지 않습니다.

### 5-6. 정리 (꼭 끝까지)

<!-- lab: paid tier=gpu -->
```bash
cleanup              # 그래프·Dynamo·모니터링·PVC → EFS(클러스터보다 먼저) → 클러스터 → IAM 역할, 요금 합계, 남은 GPU·클러스터 확인
```

## 6. 제약사항

| 제약 | 영향 | 대응 |
| --- | --- | --- |
| 차이가 가장 큰 조건이 정해져 있음 | 작업 집합이 GPU 한 대 캐시보다 크고 두 대 합보다 작을 때, 테넌트가 번갈아 올 때 | 벤치 `--tenants`, `--prefix-words`로 설계점 유지 |
| 노트북에서 port-forward로 측정하면 네트워크 시간이 TTFT를 덮음 | 차이가 작게 보임 | 클러스터 안 파드에서 측정 (`ab_test`) |
| 노드가 PyPI에서 `ai-dynamo`를 받음 | 인터넷 없는 노드에서 실패 | 튜토리얼 `Dockerfile.dlc-dynamo`로 이미지에 굽기 |
| EFS 마운트 타깃이 클러스터 VPC 삭제를 막음 | 클러스터 삭제 실패 | EFS를 먼저 삭제 (`cleanup` 순서) |
| 이 저장소에서 AWS 실행은 못 해 봄 | 수치는 튜토리얼 실측 인용 | [validation.md](../labs/validation.md) |

## 7. 문제 해결 (튜토리얼 요약)

| 증상 | 원인 | 조치 |
| --- | --- | --- |
| 워커 `Pending`, NodeClaim 없음 | G·VT 쿼터(8 필요), NodePool 미준비 | `kubectl describe pod`, `quota_check` |
| `driver name efs.csi.aws.com not found` | EFS CSI 애드온 없음 | `aws eks describe-addon ... aws-efs-csi-driver` |
| `MountVolume.SetUp failed ... timed out` | 노드 AZ에 마운트 타깃 없음, TCP 2049 차단 | `aws efs describe-mount-targets` |
| 워커가 HF 저장소 오류로 종료 | 다운로드 미완료라 `/models/Qwen3-8B`가 없음 | 다운로드 Job 로그 |
| KV와 round-robin 결과가 같음 | 작업 집합이 GPU 한 대에 들어감, KV 이벤트 미수신 | `--num-gpu-blocks-override`, `--kv-events-config` 확인 |
| 결과에 `prefix-cache hit` 줄이 없음 | 워커 재시작으로 파드 IP 바뀜 | `_bench`가 매번 IP를 다시 읽음, 다시 실행 |

## 8. 확인 문제

1. 테넌트가 2개뿐이고 각자 5,500토큰이면 KV 라우터와 round-robin의 차이는 클까요? `--num-gpu-blocks-override 2048` 기준으로 계산해 보세요.
2. overlap credit이 1.0일 때 바쁜 캐시 보유자보다 한가한 워커가 선택되는 경우를 비용식으로 보이세요.
3. [llm-d](../../llm-d/README.md)의 prefix-aware 스코어러와 Dynamo KV 라우터는 "캐시 상태를 아는 방법"이 어떻게 다른가요?
4. 02 강의의 KEDA로 워커를 3개로 늘리면 KV 라우터의 적중률은 어떻게 변할까요?
