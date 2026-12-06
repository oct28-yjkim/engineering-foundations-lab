# llm-d 요청 경로와 내부 동작

[실행 LAB](labs/README.md) · [소스](references.md)

**그림 0-1. 논리 구조: Envoy·EPP·InferencePool 요청 라우팅 경로**

```mermaid
flowchart LR
  C["client completion·SSE"] --> P["standalone Envoy proxy"]
  P <-->|ext_proc| E["EPP request parsing·plugins"]
  I["InferencePool: labels·ports"] --> E
  M["backend metrics·prefix estimate"] --> E
  E --> D["destination endpoint"]
  D --> P
  P --> V["vLLM or simulator"]
  V --> C
```

**Discovery:** InferencePool은 label selector·backend target port·endpoint picker 참조를 선언합니다. EPP는 선택 대상과 상태를 읽습니다. Pod가 Running이어도 Ready가 아니거나 selector가 다르면 올바른 후보가 아닐 수 있습니다.

**Proxy와 EPP:** Envoy는 요청을 받아 ext_proc로 EPP와 통신합니다. EPP는 model/prompt 등 요청 정보를 해석하고 plugin pipeline에서 후보를 필터링·평가·선택합니다. proxy가 선택된 modelserver로 실제 HTTP body/stream을 전달합니다. EPP가 GPU 연산을 수행하거나 vLLM의 token scheduler를 대체하지 않습니다.

**Plugin 구성:** 기본 `random-picker`는 후보 중 하나를 선택해 경로의 기준선을 만듭니다. prefix 구성은 approximate prefix producer·inflight producer·affinity filter·token-load scorer를 연결합니다. 추정 prefix locality와 현재 부하가 모두 중요합니다. cache 친화도가 높아도 한 replica로 몰리면 지연이 커질 수 있어 saturation 조건을 조정해야 합니다.

**두 cache 지식의 차이:** approximate prefix는 관측한 요청 흐름에서 locality를 추정합니다. precise KV-events 방식은 backend가 내보낸 block 이벤트·tokenization·전송 경로가 필요합니다. 이름이 'prefix'라고 실제 GPU KV block의 현재 상태를 항상 정확히 알고 있는 것은 아닙니다. 이번 기본 설정은 ZMQ 기반 exact cache inventory를 구성하지 않습니다.

**P/D 분리:** prefill worker가 계산한 KV를 decode worker로 옮겨야 합니다. allocator layout·dtype·model·parallel topology·transport가 맞아야 하고 전송 실패를 처리해야 합니다. 두 일반 replica의 부하 분산과는 다른 배치입니다. GPT-2 지원 architecture 표가 특정 KV connector의 P/D 지원을 보증하지 않습니다.

## 소스 추적 LAB

```bash
git clone --depth 1 --branch v1.0.0 https://github.com/llm-d/llm-d-router.git ai-inference/llm-d/runs/router-source
cd ai-inference/llm-d/runs/router-source
git rev-parse HEAD
rg -n 'EndpointPickerConfig|single-profile-handler' pkg config
rg -n 'random-picker|token-load-scorer|prefix-cache-affinity-filter' pkg
rg -n 'destination|ext_proc' pkg/epp
```

1. chart의 InferencePool template에서 selector와 endpointPickerRef가 만들어지는 지점을 찾습니다.
2. 선택한 plugin 등록 코드→설정 parsing→filter/score/pick 호출자를 연결합니다.
3. 잘못된 selector 사건의 '후보 없음'이 반환되는 지점과 proxy가 관측한 HTTP 오류를 대조합니다.
4. GPU backend로 바꾼 뒤 vLLM의 request queue/scheduler까지 이어 그립니다. 실제 측정으로 확인한 부분과 코드로만 읽은 부분을 색이나 표로 나눕니다.

고정 router commit은 `b9393d1a9f1d5a72ecd86f8d2b643ab54c2a9b92`입니다. 같은 버전이라도 controller·proxy·engine은 서로 다른 binary이므로 image digest를 각각 남깁니다.
