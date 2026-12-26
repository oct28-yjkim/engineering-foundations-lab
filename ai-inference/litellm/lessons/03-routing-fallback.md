# 03. 라우팅·재시도·fallback·cooldown — 여러 모델을 하나처럼

[← 02 Proxy 구조와 설정](02-proxy-config.md) · [학습 순서](../learning-path.md) · [다음: 04 가상 키·예산·rate limit →](04-virtual-keys-budgets.md)

[용어 사전](../glossary.md#라우팅과-장애-대응) · [Router·부하 분산](https://docs.litellm.ai/docs/routing) · [Proxy 신뢰성(재시도·fallback)](https://docs.litellm.ai/docs/proxy/reliability) · [라우팅 전략](https://docs.litellm.ai/docs/routing#advanced---routing-strategies)

같은 모델을 제공하는 서버 중 한 곳이 응답하지 않으면 요청을 어디로 보낼까요? LiteLLM은 같은 이름의 서버를 한 그룹으로 묶습니다. 그룹 안에서 다시 시도하고 자주 실패하는 서버는 잠시 제외합니다. 그룹 전체가 실패하면 미리 정한 다른 그룹으로 넘깁니다.

이 강의를 마치면:

- `weight`로 트래픽을 3:1로 나누고 실제 분배를 셉니다.
- 배포 하나를 고장 내 재시도와 cooldown을 응답 헤더·백엔드 통계로 확인합니다.
- 그룹 전체가 고장 났을 때 fallback 그룹으로 넘어가는 것을 봅니다.
- 문맥 초과만 골라 큰 모델로 보내는 `context_window_fallbacks`를 씁니다.
- 지연 기반 라우팅이 느린 배포를 피하는 모습을 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 모델 그룹 | 같은 내선번호에 묶인 여러 회선 | 같은 `model_name`을 가진 배포들. 클라이언트는 그룹 이름만 앎 |
| 라우팅 전략 | 회선 고르는 규칙 | 요청 한 건을 어느 서버로 보낼지 고르는 규칙입니다. 무작위 선택(`simple-shuffle`)이나 부하가 가장 낮은 서버 선택(`least-busy`) 등이 있습니다. |
| `weight` | 회선 비중 | simple-shuffle에서 배포별 선택 확률. 3:1이면 75%:25% |
| 재시도(`num_retries`) | 다시 걸기 | 같은 그룹 안에서 다시 시도. 직전에 실패한 배포를 피함 |
| cooldown | 고장 회선 잠시 막기 | `allowed_fails`를 넘겨 실패한 배포를 `cooldown_time`초 동안 후보에서 뺌 |
| fallback | 다른 내선으로 돌리기 | 그룹이 끝내 실패하면 `fallbacks`에 적은 다른 그룹으로 |
| `context_window_fallbacks` | 큰 회의실로 옮기기 | 문맥 초과 오류일 때만 쓰는 fallback |
| `content_policy_fallbacks` | 다른 상담원에게 | 공급자의 콘텐츠 정책 거절일 때만 쓰는 fallback |

## 2. 구조: 이 강의의 설정 (`labs/configs/03-routing.yaml`)

**그림 3-1. 논리 구조: 모델 그룹·배포·fallback 관계**

```mermaid
flowchart LR
    C["요청 model=chat"] --> G
    subgraph G["모델 그룹 chat"]
        A["배포 mock-a<br/>weight 3"]
        B["배포 mock-b<br/>weight 1"]
    end
    G -->|"그룹 전체 실패<br/>fallbacks"| K
    subgraph K["모델 그룹 backup"]
        V["배포 vllm-mock<br/>hosted_vllm/lab-model"]
    end
    L["요청 model=long"] --> LG
    subgraph LG["모델 그룹 long"]
        V2["vllm-mock (문맥 128)"]
    end
    LG -->|"문맥 초과만<br/>context_window_fallbacks"| G
```

**그림 3-2. 물리 구조: 배포 이름이 가리키는 실제 서버**

```mermaid
flowchart TB
    subgraph LT["컨테이너 litellm"]
        R["Router<br/>배포별 상태 · cooldown"]
    end
    R -- "http://mock-a:8000" --> A["컨테이너 mock-a"]
    R -- "http://mock-b:8000" --> B["컨테이너 mock-b"]
    R -- "http://vllm-mock:8000" --> V["컨테이너 vllm-mock"]
    STOP["docker stop mock-a<br/>(LAB 장애 주입)"] -.-> A
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class R ctrl
    class A,B,V proc
    class STOP ext
```

| 설정 | 값 | 뜻 |
| --- | --- | --- |
| `routing_strategy` | `simple-shuffle` | weight 비율로 무작위 선택 |
| `num_retries` | 2 | 그룹 안에서 최대 2번 더 시도 |
| `allowed_fails` / `cooldown_time` | 1 / 30 | 1분에 1번을 넘겨 실패하면 30초 제외 |
| `fallbacks` | `chat → backup` | chat이 끝내 실패하면 backup 그룹 |
| `context_window_fallbacks` | `long → chat` | long이 문맥 초과면 chat 그룹 |

## 3. 동작 흐름: 배포 하나가 고장 났을 때

**그림 3-3a. 동작 흐름: 같은 모델의 다른 배포로 재시도**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant R as Router
    participant A as mock-a (고장)
    participant B as mock-b
    C->>R: model=chat
    R->>A: 1차 시도 (weight 3이라 자주 뽑힘)
    A-->>R: 500
    R->>R: 실패 기록 (allowed_fails 초과 → mock-a cooldown 30초)
    R->>B: 재시도 (실패한 배포 제외)
    B-->>R: 200
    R-->>C: 200, x-litellm-attempted-retries ≥ 1
    Note over R: 30초 동안 chat 요청은 mock-b 로만
```

다른 배포에서 성공하면 요청은 여기서 끝납니다. 같은 모델의 배포가 모두 실패한 경우만 다음 경로를 탑니다.

**그림 3-3b. 동작 흐름: 모든 배포가 실패하면 대체 모델 호출**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant R as Router
    participant B as mock-b
    participant V as vllm-mock (backup)
    C->>R: model=chat (mock-b 도 고장 난 뒤)
    R->>B: 시도·재시도 모두 실패
    R->>V: fallbacks: chat → backup
    V-->>R: 200
    R-->>C: 200, x-litellm-attempted-fallbacks: 1
```

**재시도 → (그룹 소진) → fallback** 순서입니다. cooldown은 "다음 요청들"을 위한 장치이고, 재시도·fallback은 "지금 이 요청"을 살리는 장치입니다.

## 4. 기능 한눈에

| 하고 싶은 일 | 설정 |
| --- | --- |
| 같은 모델을 여러 계정·리전에 분산 | 같은 `model_name`에 배포 여러 개 |
| 비율 조정 | `litellm_params.weight` |
| 빠른 곳으로 몰기 | `routing_strategy: latency-based-routing` |
| rpm/tpm 한도 안에서 분산 | 배포마다 `rpm`·`tpm` + `usage-based-routing-v2` |
| 재시도 | `num_retries`, 오류 종류별은 `retry_policy` |
| 고장 배포 제외 | `allowed_fails`, `cooldown_time`, 오류별은 `allowed_fails_policy` |
| 다른 모델로 넘기기 | `fallbacks`, `context_window_fallbacks`, `content_policy_fallbacks` |
| 기본 fallback | `default_fallbacks: ["backup"]` (모든 그룹 공통) |
| 요청마다 fallback 지정 | 요청 본문 `"fallbacks": ["backup"]` |
| 문맥 길이 사전 점검 | `enable_pre_call_checks: true` + `model_info.max_input_tokens` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　첫 호출의 실패 유형 → 재시도 횟수와 최종 경로

1. **Skydive에 요청** “이 실습에서 ‘첫 호출의 실패 유형’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 3-1. weight 3:1 분배 세기’입니다.
3. **결과 확인** **재시도 횟수와 최종 경로**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** LAB 3-4에서 백엔드를 고친 직후 요청이 backup으로 간 이유는?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 7 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-inference/litellm/labs/env.sh
ll_up 03-routing.yaml && mock_reset >/dev/null
```

### LAB 3-1. weight 3:1 분배 세기

```bash
for i in $(seq 40); do chat chat "분배 $i"; done | awk -F' [|] ' '{print $2}' | sort | uniq -c
```

출력 예시(무작위 분배):

```text
     34 http://mock-a:8000/v1
      6 http://mock-b:8000/v1
```

무작위이므로 정확히 30:10은 아니지만 대략 3:1입니다. 요청 수가 적을수록 비율이 흔들립니다.

### LAB 3-2. 배포 하나 고장: 재시도와 cooldown

```bash
mock a '{"status":500}'
for i in 1 2 3 4 5; do chat chat "A 고장 $i"; done
mock_stats
```

출력 예시(무작위 분배):

```text
{"backend":"mock-a","status":500,"latency_ms":0,"fail_every":1,"context":4096}
[mock-b #7] A 고장 1 | http://mock-b:8000/v1 | retries=2 fallbacks=0
[mock-b #8] A 고장 2 | http://mock-b:8000/v1 | retries=0 fallbacks=0
[mock-b #9] A 고장 3 | http://mock-b:8000/v1 | retries=0 fallbacks=0
[mock-b #10] A 고장 4 | http://mock-b:8000/v1 | retries=0 fallbacks=0
[mock-b #11] A 고장 5 | http://mock-b:8000/v1 | retries=0 fallbacks=0
{"backend":"mock-a","requests":36,"served":34,"failures":2,"status":500,"latency_ms":0}
{"backend":"mock-b","requests":11,"served":11,"failures":0,"status":0,"latency_ms":0}
{"backend":"vllm-mock","requests":0,"served":0,"failures":0,"status":0,"latency_ms":0}
```

첫 요청은 mock-a가 뽑혀 실패했고(재시도 때 다시 mock-a가 뽑혀 한 번 더 실패, mock-a `failures: 2`), 세 번째 시도에서 mock-b가 처리했습니다(`retries=2`). mock-a 실패가 `allowed_fails`(1)를 넘는 순간 cooldown에 들어갑니다. 이후 요청은 mock-a를 아예 부르지 않아 `retries=0`으로 mock-b가 바로 처리합니다. mock-a 통계의 `requests`가 더 늘지 않는 것으로 확인합니다.

### LAB 3-3. 그룹 전체 고장: fallback

```bash
mock b '{"status":500}'
chat chat "A, B 둘 다 고장"
mock_stats
```

예상 출력:

<!-- lab: expect -->
```text
{"backend":"mock-b","status":500,"latency_ms":0,"fail_every":1,"context":4096}
[vllm-mock #1] A, B 둘 다 고장 | http://vllm-mock:8000/v1 | retries=0 fallbacks=1
{"backend":"mock-a","requests":36,"served":34,"failures":2,"status":500,"latency_ms":0}
{"backend":"mock-b","requests":13,"served":11,"failures":2,"status":500,"latency_ms":0}
{"backend":"vllm-mock","requests":1,"served":1,"failures":0,"status":0,"latency_ms":0}
```

chat 그룹이 모두 실패하자 backup 그룹(vllm-mock)이 처리했고 `fallbacks=1`입니다. 클라이언트는 여전히 200을 받았습니다.

### LAB 3-4. 고쳐도 바로 안 돌아온다: cooldown의 함정

```bash
mock_reset >/dev/null
chat chat "방금 고쳤는데?"
echo "30초 기다림..."; sleep 31
chat chat "30초 뒤"
```

출력 예시(무작위 분배):

```text
[vllm-mock #1] 방금 고쳤는데? | http://vllm-mock:8000/v1 | retries=0 fallbacks=1
30초 기다림...
[mock-a #1] 30초 뒤 | http://mock-a:8000/v1 | retries=0 fallbacks=0
```

백엔드를 고친 직후에도 chat 그룹의 두 배포가 아직 cooldown 중이라 바로 backup으로 갔습니다. cooldown이 길면 복구가 늦고, 짧으면 고장 난 곳을 계속 두드립니다. 운영에서는 `cooldown_time`을 공급자 장애 패턴(보통 수십 초~수 분)에 맞춥니다.

### LAB 3-5. 문맥 초과만 큰 모델로: context_window_fallbacks

```bash
chat long "짧은 질문"
chat long "$(printf '아주 긴 문서 %.0s' $(seq 100))" | sed 's/아주 긴 문서 //g'
```

출력 예시(무작위 분배):

```text
[vllm-mock #2] 짧은 질문 | http://vllm-mock:8000/v1 | retries=0 fallbacks=0
[mock-b #1]  | http://mock-b:8000/v1 | retries=0 fallbacks=1
```

(두 번째 줄은 반복 문장을 `sed`로 지워 빈칸처럼 보입니다.) 짧은 질문은 long 그룹(vllm-mock, 문맥 128)이 처리하고, 긴 문서는 vllm-mock이 문맥 초과(400)를 내자 chat 그룹(mock-a·b, 문맥 4096)으로 넘어갔습니다. 일반 400(잘못된 요청)은 fallback하지 않습니다. 고쳐도 같은 오류가 날 요청이기 때문입니다.

### LAB 3-6. 지연 기반 라우팅: 느린 배포 피하기

```bash
ll_config 03-latency.yaml && mock_reset >/dev/null
mock a '{"latency_ms":800}'
for i in $(seq 20); do chat chat "지연 $i"; done | awk -F' [|] ' '{print $2}' | uniq -c
mock a reset
```

출력 예시(무작위 분배):

```text
LiteLLM 준비됨 (config: 03-latency.yaml)
{"backend":"mock-a","status":0,"latency_ms":800,"fail_every":1,"context":4096}
      1 http://mock-b:8000/v1
      1 http://mock-a:8000/v1
     18 http://mock-b:8000/v1
{"backend":"mock-a","status":0}
```

`latency-based-routing`은 배포별 최근 응답 시간을 기억해 빠른 곳을 고릅니다. 처음 한두 번 mock-a를 써 보고 800ms가 걸리자 이후는 mock-b로 몰렸습니다. weight는 이 전략에서는 쓰이지 않습니다. 단점은 느린 배포에 트래픽이 거의 안 가서 **회복을 늦게 알아챈다**는 점과, 한 곳에 몰려 그곳의 rate limit에 걸리기 쉽다는 점입니다. 공식 문서도 대부분의 경우 `simple-shuffle`을 권합니다.

```bash
ll_down
```

## 6. 제약사항

| 제약 | 무슨 일이 생기나 | 대비 |
| --- | --- | --- |
| 재시도는 지연을 곱함 | 배포마다 timeout 3초, 재시도 2회면 최악 9초 + fallback | `timeout` × (`num_retries`+1)이 클라이언트 timeout보다 작게 (08강 훈련 1) |
| cooldown은 인스턴스별 메모리 | Proxy가 여러 대면 각자 따로 고장 판단 | `router_settings.redis_host`로 공유 |
| 같은 그룹 = 같은 품질 가정 | 성능이 다른 모델을 한 그룹에 넣으면 답의 질이 들쭉날쭉 | 품질이 다른 모델은 그룹을 나누고 fallback으로만 연결 |
| fallback 모델의 문맥·기능 차이 | 도구 호출·이미지 입력을 못 하는 모델로 넘어가면 다른 오류 | fallback 대상도 같은 기능을 지원하는지 확인 |
| 스트리밍 중간 실패 | 첫 조각을 보낸 뒤 실패하면 재시도할 수 없음 | 클라이언트 쪽 재요청 처리 |
| 400은 fallback 안 함 | 잘못된 요청은 그대로 실패 (문맥 초과·정책 거절만 예외) | 요청 검증은 클라이언트에서 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `No deployments available for selected model` (429) | 그룹의 모든 배포가 cooldown 중. `ll_logs`, 06강 `litellm_deployment_cooled_down` 지표 |
| fallback이 안 일어남 | `fallbacks`의 그룹 이름 오타, 오류가 400(요청 오류)인지 |
| 분배가 한쪽으로 쏠림 | `weight`, 라우팅 전략, 한쪽이 cooldown 중인지 |
| 응답이 갑자기 느려짐 | `x-litellm-attempted-retries`가 0보다 큰지 → 재시도가 지연의 원인 |

## 8. 확인 문제

1. 재시도와 fallback의 차이를 "어디로 다시 보내나" 기준으로 설명하세요.
2. LAB 3-4에서 백엔드를 고친 직후 요청이 backup으로 간 이유는?
3. 배포 timeout 5초, `num_retries: 2`, fallback 1개(timeout 5초)일 때 모든 백엔드가 멈춰 있으면 클라이언트는 최대 몇 초 기다리나요?

<details>
<summary>답</summary>

1. 재시도는 같은 모델 그룹 안의 다른(또는 같은) 배포로, fallback은 다른 모델 그룹으로.
2. 직전 실패로 chat 그룹의 두 배포가 30초 cooldown 중이어서 Router가 후보 없음 → fallback으로 처리.
3. chat 그룹 3번 × 5초 = 15초 + backup 그룹 시도(backup에도 재시도가 적용되면 최대 15초 더). 그래서 08강처럼 Proxy 전체 상한(`request_timeout`)을 함께 둠.

</details>
