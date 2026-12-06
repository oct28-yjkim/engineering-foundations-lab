# llm-d 기능 심화 실습

[기본 과정](curriculum.md) · [실모델](gpt2.md)

기본 설치를 통과한 뒤 필요한 기능을 하나씩 추가합니다. hardware-specific 기능은 작은 simulator의 결과로 대신 검증하지 않습니다. upstream의 **v1.0.0 고정 guide**를 별도 checkout에서 사용합니다.

```bash
git clone --depth 1 --branch v1.0.0 https://github.com/llm-d/llm-d.git ai/inference/llm-d/runs/upstream
git -C ai/inference/llm-d/runs/upstream rev-parse HEAD
# 기대 commit: 378b42d18dabe0b9c4ced4e6f3670d93b52db08e
```

## A. Prefix/load calibration

2개 실제 model replica에서 공통 prefix·cold unique prefix·긴/짧은 prompt를 나눠 3회 반복합니다. [calibration recipe](https://github.com/llm-d/llm-d/tree/v1.0.0/guides/recipes/router/calibration)를 따라 대상 model/장치의 prefill 처리량을 측정하고 `values/prefix.yaml`의 `peakPrefillThroughput` placeholder를 교체합니다. random 설정·기본 prefix 설정·보정 설정의 tail/오류·hit/query·Pod별 부하를 비교합니다. H100/Qwen3-32B용 수치를 RTX/GPT-2에 복사하지 않습니다.

## B. Gateway 모드

standalone의 Envoy sidecar와 외부 Gateway API 모드는 배포 경로가 다릅니다. 별도 namespace에서 [고정 optimized-baseline guide](https://github.com/llm-d/llm-d/blob/v1.0.0/guides/optimized-baseline/README.md)의 Gateway 절차를 선택합니다. Gateway API CRD·선택 provider controller를 먼저 설치하고 `llm-d-router-gateway` chart 1.0.0과 HTTPRoute를 연결합니다.

완료 기준: GatewayClass/Gateway/HTTPRoute의 Accepted·Programmed/ResolvedRefs를 확인하고, 잘못된 host/path 또는 backendRef를 하나씩 주입해 router/backend 직접 요청과 비교합니다. HTTPS·인증·quota 정책을 추가하면 허용/거부 사례를 모두 검증합니다. standalone chart에 HTTPRoute만 붙여 외부 Gateway가 설치됐다고 기록하지 않습니다.

## C. 정확한 KV events·tiered cache

[Precise prefix guide](https://github.com/llm-d/llm-d/tree/v1.0.0/guides/precise-prefix-cache-routing)와 [공식 기능 지도](https://llm-d.ai/docs/well-lit-paths)를 기준으로 지원 모델/engine·KV connector·tokenizer·event transport 조합을 선택합니다. producer event의 block 생성/eviction, consumer 반영 지연, cache state 재동기화를 관측합니다.

완료 기준: approximate/precise 구분, cache 이벤트 수신 증거, eviction 후 routing 변화, event 경로 장애/복구. CPU/disk offload는 VRAM→host memory→storage 전송 비용과 여유 용량을 각각 측정합니다. 기본 GPT-2 manifest에는 이 설정이 없으며 모든 connector의 GPT-2 지원을 보장하지 않습니다.

## D. Prefill/decode disaggregation

[v1.0.0 P/D guide](https://github.com/llm-d/llm-d/tree/v1.0.0/guides/pd-disaggregation)의 검증된 model/accelerator 조합을 선택합니다. LeaderWorkerSet/DisaggregatedSet 버전, P/D worker 수·TP, transport·KV layout·네트워크 요구를 먼저 확인합니다. 이 판본은 LWS 0.11.1+와 DisaggregatedSet이 필요하며 1.0.0 사용을 권고합니다.

실험 순서: colocated 기준선 → 같은 자원 예산의 P/D → 긴 입력·짧은 출력 / 짧은 입력·긴 출력 → KV 전송 경로 장애 → 복구. TTFT·decode 지연·전송량·오류율·goodput을 함께 봅니다. GPT-2가 vLLM에서 돌아간다는 이유로 동일 모델이 NIXL/모든 connector에서 지원된다고 추정하지 않습니다. GPT-2는 기본 서빙/모델 계약 코스, P/D는 upstream이 검증한 별도 모델 실습입니다.

## E. Autoscaling·flow control·HA

[고정 workload autoscaling guide](https://github.com/llm-d/llm-d/tree/v1.0.0/guides/workload-autoscaling)를 사용해 queue 기반 신호와 Pod/GPU provisioning 지연을 관측합니다. 최소/최대 replica와 GPU budget을 정하고 ramp-up·burst·idle·cold-start를 순서대로 시험합니다. GPU utilization 하나로 scale 결정이 충분한지 반례를 찾습니다.

flow control은 admission·fairness·priority·load shedding의 계층입니다. tenant별 정상/과부하 입력에서 거부·대기·고우선순위 지연을 측정합니다. HA는 EPP/proxy/backend 각 계층의 failure domain을 따로 검증하며 replica 숫자만으로 통과하지 않습니다. 이 심화들은 별도 controller/자원·metric pipeline이 필요하고 기본 자동 설치에 포함되지 않습니다.
