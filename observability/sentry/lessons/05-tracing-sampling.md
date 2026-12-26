# 05. 트레이싱·샘플링 딥다이브 — 서비스 사이를 잇고, 일부만 남긴다

[← 04 그룹화·소스 맵·릴리스](04-grouping-sourcemaps-releases.md) · [학습 순서](../learning-path.md) · [다음: 06 서버 파이프라인 →](06-ingestion-pipeline.md)

[용어 사전](../glossary.md) · [공식 문서: 분산 추적](https://docs.sentry.io/platforms/javascript/tracing/distributed-tracing/) · [공식 문서: 샘플링](https://docs.sentry.io/platforms/javascript/sampling/) · [공식 문서: 동적 샘플링 구조](https://develop.sentry.dev/application-architecture/dynamic-sampling/)

하나의 요청이 여러 서비스를 거칠 때 각 서비스는 요청을 식별하는 값과 기록을 남길지에 대한 결정을 다음 서비스로 전달합니다. 이 정보가 담긴 HTTP 헤더를 읽고 표본에서 빠진 요청이 분석에 미치는 영향을 살펴봅니다.

이 강의를 마치면:

- 11.x 기본 스팬 스트리밍(`span` 항목)과 `traceLifecycle: 'static'`(`transaction` 이벤트)의 차이를 확인합니다.
- 서비스 A가 만든 헤더로 서비스 B가 같은 트레이스를 이어받는 것을 확인합니다.
- `tracesSampler`·`inheritOrSampleWith`·`ignoreSpans`로 남길 스팬을 고르고, 버린 개수를 클라이언트 리포트로 셉니다.
- 층마다 남기는 비율이 다를 때 단순 집계가 얼마나 틀리는지 오프라인 계산으로 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 세그먼트 스팬(segment span) | 운송장의 첫 구간 | 한 서비스에서 처리한 작업 묶음의 시작점이 되는 스팬. `is_segment: true`로 표시합니다. |
| 자식 스팬 | 중간 구간 | 다른 작업 안에서 수행한 작업의 기록. `parent_span_id`로 상위 작업을 가리킵니다. |
| `sentry-trace` 헤더 | 운송장 번호표 | `<trace_id>-<부모 span_id>-<샘플링 1/0>` |
| `baggage` 헤더 | 운송장 부가 정보 | `sentry-` 접두어 키로 릴리스·환경·샘플링 비율·`sample_rand`를 전달(W3C Baggage 형식) |
| 동적 샘플링 문맥(DSC) | 부가 정보 묶음 | baggage와 엔벌로프 헤더 `trace`에 실리는 같은 값. Relay가 본문 없이 샘플링 판단 |
| 헤드 샘플링(head sampling) | 출발지에서 표본 결정 | 트레이스 시작 때 남길지 정함. 버리면 아래 서비스도 버림 |
| `sample_rand` | 트레이스마다 뽑은 주사위 값 | 0~1 난수. `sample_rand < 비율`이면 남김. 아래 서비스도 같은 값으로 판단해 결정이 일관됨 |
| `tracesSampler` | 표본 규칙 함수 | 스팬 이름 등으로 비율을 정함. `inheritOrSampleWith(기본값)`은 부모 결정을 우선 |
| `ignoreSpans` | 기록 제외 목록 | 이름이 맞는 스팬을 버림(헬스 체크 등). 이유 `ignored` |
| 스팬 스트리밍 | 구간마다 따로 발송 | 11.x 기본값(`traceLifecycle: 'stream'`). 끝난 스팬을 묶어 `span` 항목으로 |

## 2. 구조

**그림 5-1. 물리 구조: 두 서비스와 헤더 전달**

```mermaid
flowchart TB
    subgraph HOSTA["호스트 A"]
        SVCA["서비스 A (Node)<br/>GET /cart"]
    end
    subgraph HOSTB["호스트 B"]
        SVCB["서비스 B (Node)<br/>GET /stock"]
    end
    subgraph SENTRY["Sentry 수집 계층"]
        RELAY["Relay<br/>DSC로 샘플링 판단"]
    end
    SVCA -->|"HTTP + sentry-trace·baggage"| SVCB
    SVCA -->|"span 항목"| RELAY
    SVCB -->|"span 항목"| RELAY
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class SVCA,SVCB proc
    class RELAY ext
```

두 서비스는 서로의 스팬을 모릅니다. 각자 자기 스팬만 Relay로 보내고, 서버가 같은 `trace_id`로 모아 트리를 다시 그립니다. 한쪽이 보내지 않으면 트리에 빈 구간이 생깁니다. LAB은 두 서비스를 한 프로세스 안에서 흉내 냅니다.

**그림 5-2. 논리 구조: 트레이스·세그먼트·자식 스팬과 DSC**

```mermaid
flowchart LR
    TRACE["트레이스<br/>trace_id"] -->|"1:N"| SEGA["세그먼트 스팬<br/>A: GET /cart"]
    SEGA -->|"부모"| CHA["자식 스팬<br/>GET http://inventory/stock"]
    CHA -->|"부모 (헤더로 전달)"| SEGB["세그먼트 스팬<br/>B: GET /stock"]
    SEGB -->|"부모"| CHB["자식 스팬<br/>SELECT stock"]
    TRACE -->|"1:1"| DSC["DSC<br/>sample_rand · sample_rate<br/>release · environment"]
    DSC -.->|"baggage로 전파"| SEGB
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class DSC ctrl
```

| 구성 요소 | 하는 일 | 대표 API |
| --- | --- | --- |
| 스팬 생성 | 구간의 시작·끝·속성 기록 | `Sentry.startSpan({ name, op }, fn)` |
| 전파 헤더 만들기 | 나가는 요청에 붙일 값 | `Sentry.getTraceData()` → `sentry-trace`, `baggage` |
| 이어받기 | 들어온 헤더로 같은 트레이스 계속 | `Sentry.continueTrace({ sentryTrace, baggage }, fn)` |
| 샘플러 | 트레이스 시작 때 남길지 결정 | `tracesSampleRate`, `tracesSampler` |
| 제외 | 이름·속성으로 스팬 버리기 | `ignoreSpans: [/^GET \/health/]` |
| 수정 | 보내기 전 스팬 고치기(버리지는 못함) | `beforeSendSpan(span)` |
| 전파 대상 제한 | 헤더를 붙일 목적지 | `tracePropagationTargets` |

## 3. 동작 흐름

**그림 5-3. 동작 흐름: 샘플링 결정과 트레이스 이어받기**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant A as 서비스 A
    participant B as 서비스 B
    participant R as Relay
    U->>A: GET /cart (헤더 없음)
    A->>A: 새 trace_id, sample_rand 뽑기, sample_rand < 비율이면 남김
    A->>B: GET /stock + sentry-trace(…-1) + baggage(sample_rand, sample_rate)
    B->>B: continueTrace: 같은 trace_id, 부모 = A의 호출 스팬, 결정 물려받음
    alt 남기기로 결정(…-1)
        A->>R: A의 스팬들
        B->>R: B의 스팬들
    else 버리기로 결정(…-0)
        A->>A: 클라이언트 리포트 sample_rate
        B->>B: 클라이언트 리포트 sample_rate
    end
    Note over A,B: 결정은 출발지에서 한 번. 아래 서비스가 따로 뽑지 않음
```

1. 헤더 없이 들어온 요청은 새 트레이스를 시작합니다. SDK가 `sample_rand`를 뽑고, 샘플러가 정한 비율과 비교해 남길지 정합니다.
2. 나가는 요청에 `sentry-trace`(trace_id·호출 스팬 ID·결정)와 `baggage`(DSC)를 붙입니다.
3. 받는 쪽은 `continueTrace`로 같은 `trace_id`를 쓰고, 호출 스팬을 부모로 둡니다. `inheritOrSampleWith`를 쓰면 부모 결정과 `sample_rand`를 그대로 따릅니다.
4. 결정이 0이면 양쪽 모두 스팬을 보내지 않고 클라이언트 리포트에 개수만 남깁니다. 이 트레이스의 지연 시간은 서버에 존재하지 않습니다.

## 4. 기능 한눈에

| 하고 싶은 일 | 설정 | 결과 |
| --- | --- | --- |
| 전체 트레이스의 10%만 | `tracesSampleRate: 0.1` | 버린 수는 `sample_rate` 리포트 |
| 경로별 비율 | `tracesSampler: ({ name, inheritOrSampleWith }) => name.includes('/health') ? 0 : inheritOrSampleWith(0.2)` | 헬스 체크 0%, 이어받은 트레이스는 부모 결정 |
| 헬스 체크 스팬만 빼기 | `ignoreSpans: [/^GET \/health/]` | 리포트 `ignored` |
| 스팬 속성 지우기 | `beforeSendSpan: s => ({ ...s, attributes: {...} })` | 수정만 가능, 버리려면 `ignoreSpans` |
| 다른 조직의 트레이스는 이어받지 않기 | `strictTraceContinuation: true` | baggage의 `org_id`가 다르면 새 트레이스 |
| 내부 서비스에만 헤더 | `tracePropagationTargets: [/^https:\/\/api\.example\.com/]` | 외부 API로 trace_id 유출 방지 |
| 옛 트랜잭션 형식 | `traceLifecycle: 'static'` | `transaction` 이벤트, `beforeSendTransaction` 동작 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　표본 선택과 추적 ID → 저장된 트랜잭션의 구간

1. **Skydive에 요청** “이 실습에서 ‘표본 선택과 추적 ID’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 준비 절차를 확인하고 첫 명령 묶음만 직접 실행하세요. 다음 단계의 조건을 적용하기 전에 기준값을 적어 두세요. 첫 실습은 ‘LAB 5-1. 스팬 트리: 스트리밍과 static’입니다.
3. **결과 확인** **저장된 트랜잭션의 구간**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 헬스 체크를 tracesSampler로 0%로 만드는 것과 ignoreSpans로 빼는 것은 어떻게 다른가요?

실행기 계획 · 출력 대조 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 5-1. 스팬 트리: 스트리밍과 static

```bash
source observability/sentry/labs/env.sh
lab_up > /dev/null && cd "$SENTRY_SDK_DIR"
cat > spans.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { memoryTransport, itemsOf } from './kit.mjs';

const lifecycle = process.argv[2];                  // stream(기본) | static
const envelopes = [];
Sentry.init({ dsn: 'https://lab@127.0.0.1/1', defaultIntegrations: false, skipOpenTelemetrySetup: true,
  transport: memoryTransport(envelopes), tracesSampleRate: 1, traceLifecycle: lifecycle,
  beforeSendTransaction: e => { console.log('  (beforeSendTransaction 호출됨)'); return e; } });
Sentry.startSpan({ name: 'POST /checkout', op: 'http.server' }, () => {
  Sentry.startSpan({ name: 'SELECT orders', op: 'db.query' }, () => {});
  Sentry.startSpan({ name: 'POST payment-api', op: 'http.client' }, () => {});
});
await Sentry.close(2000);

for (const [h, p] of itemsOf(envelopes)) {
  if (h.type === 'span') {
    const root = p.items.find(s => !s.parent_span_id);
    console.log(`${lifecycle}: 항목 span (스팬 ${p.items.length}개)`);
    for (const s of p.items) console.log(`  ${s.name.padEnd(17)} 세그먼트=${s.is_segment} 부모=${s.parent_span_id ? (s.parent_span_id === root.span_id ? '루트' : '?') : '없음'}`);
  }
  if (h.type === 'transaction') console.log(`${lifecycle}: 항목 transaction "${p.transaction}" 안에 자식 스팬 ${p.spans.length}개`);
}
EOF
node spans.mjs stream
node spans.mjs static
```

<!-- lab: expect -->
```text
[Sentry] `beforeSendTransaction` and `ignoreTransactions` are ignored with `traceLifecycle: 'stream'` (enabled by default). Use `beforeSendSpan` and `ignoreSpans` instead, or set `traceLifecycle: 'static'`.
stream: 항목 span (스팬 3개)
  SELECT orders     세그먼트=false 부모=루트
  POST payment-api  세그먼트=false 부모=루트
  POST /checkout    세그먼트=true 부모=없음
  (beforeSendTransaction 호출됨)
static: 항목 transaction "POST /checkout" 안에 자식 스팬 2개
```

- 11.x 기본값은 스팬 3개를 `span` 항목 하나로 보냅니다. 루트가 세그먼트, 나머지는 루트를 부모로 둡니다.
- `static`이면 옛 방식대로 `transaction` 이벤트 하나에 자식 스팬 2개가 들어갑니다.
- `beforeSendTransaction`은 `static`에서만 호출됩니다. 기본 설정에서는 SDK가 시작할 때 첫 줄의 `[Sentry] ... are ignored with traceLifecycle: 'stream'` 경고 한 줄만 남기고 이 훅을 건너뜁니다. 10.x 예제를 그대로 옮기면 거기 넣은 개인정보 삭제가 동작하지 않습니다(07강).

### LAB 5-2. 서비스 B가 A의 트레이스를 이어받기

```bash
cat > propagate.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { memoryTransport, itemsOf } from './kit.mjs';

const envelopes = [];
Sentry.init({ dsn: 'https://lab@o42.ingest.example.com/1', defaultIntegrations: false, skipOpenTelemetrySetup: true,
  transport: memoryTransport(envelopes), tracesSampleRate: 1, release: 'shop@1.0.0' });

// 서비스 A: 재고 서비스를 부르기 직전에 전파 헤더를 만든다
let headers, caller;
Sentry.startSpan({ name: 'GET /cart', op: 'http.server' }, () =>
  Sentry.startSpan({ name: 'GET http://inventory/stock', op: 'http.client' }, span => {
    headers = Sentry.getTraceData();
    caller = span.spanContext();
  }));

// 서비스 B: 받은 헤더로 이어받는다 (startNewTrace로 A의 문맥과 분리)
Sentry.startNewTrace(() =>
  Sentry.continueTrace({ sentryTrace: headers['sentry-trace'], baggage: headers.baggage }, () =>
    Sentry.startSpan({ name: 'GET /stock', op: 'http.server' }, () => {})));
await Sentry.close(2000);

const [, parentId, sampled] = headers['sentry-trace'].split('-');
console.log('sentry-trace의 부모 = A의 호출 스팬:', parentId === caller.spanId, '/ 샘플링 결정:', sampled);
console.log('baggage 키:', headers.baggage.split(',').map(kv => kv.split('=')[0].replace('sentry-', '')).join(' '));
const b = itemsOf(envelopes).filter(([h]) => h.type === 'span').flatMap(([, p]) => p.items).find(s => s.name === 'GET /stock');
console.log('B의 trace_id = A:', b.trace_id === caller.traceId, '/ B의 부모 = A의 호출 스팬:', b.parent_span_id === caller.spanId);
EOF
node propagate.mjs
```

<!-- lab: expect -->
```text
sentry-trace의 부모 = A의 호출 스팬: true / 샘플링 결정: 1
baggage 키: environment release public_key trace_id org_id transaction sampled sample_rand sample_rate
B의 trace_id = A: true / B의 부모 = A의 호출 스팬: true
```

baggage에 `org_id`(DSN 호스트의 `o42`), `release`, `sample_rand`, `sample_rate`가 실립니다. 이 값은 외부로 나가는 요청에도 붙을 수 있으므로 `tracePropagationTargets`로 목적지를 좁힙니다. baggage에 개인정보를 넣지 않습니다.

### LAB 5-3. 샘플러·이어받은 결정·제외 목록

들어온 트레이스는 이미 남기기로 결정된 상태(`sampled=true`, `sample_rand=0.05`, `sample_rate=0.1`)입니다. 헬스 체크는 0%, 새 트레이스는 50%입니다.

```bash
cat > sampler.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { memoryTransport, itemsOf } from './kit.mjs';

const envelopes = [];
Sentry.init({
  dsn: 'https://lab@127.0.0.1/1', defaultIntegrations: false, skipOpenTelemetrySetup: true,
  transport: memoryTransport(envelopes),
  tracesSampler: ({ name, inheritOrSampleWith }) => (name.includes('/health') ? 0 : inheritOrSampleWith(0.5)),
  ignoreSpans: [/^SELECT 1$/],                       // 연결 확인 쿼리는 기록하지 않음
});
const traceId = '0123456789abcdef0123456789abcdef';
Sentry.continueTrace({
  sentryTrace: `${traceId}-89abcdef01234567-1`,
  baggage: `sentry-trace_id=${traceId},sentry-sampled=true,sentry-sample_rand=0.05,sentry-sample_rate=0.1`,
}, () => Sentry.startSpan({ name: 'GET /orders', op: 'http.server' }, () => {
  Sentry.startSpan({ name: 'SELECT 1', op: 'db' }, () => {});
  Sentry.startSpan({ name: 'SELECT orders', op: 'db' }, () => {});
}));
for (let i = 0; i < 4; i++) Sentry.startSpan({ name: 'GET /health', op: 'http.server' }, () => {});
await Sentry.close(2000);

for (const [h, p] of itemsOf(envelopes)) {
  if (h.type === 'span') for (const s of p.items) console.log(`보냄: ${s.name.padEnd(13)} 이어받은 trace=${s.trace_id === traceId}`);
  if (h.type === 'client_report') for (const d of p.discarded_events) console.log(`버림: ${d.reason} ${d.category} ${d.quantity}개`);
}
EOF
node sampler.mjs
```

<!-- lab: expect -->
```text
보냄: SELECT orders 이어받은 trace=true
보냄: GET /orders   이어받은 trace=true
버림: ignored span 1개
버림: sample_rate span 4개
```

- `GET /orders`는 들어온 결정을 물려받아 남았습니다(`inheritOrSampleWith`는 부모 비율 0.1과 `sample_rand` 0.05를 비교).
- `SELECT 1`은 `ignoreSpans`로 빠지고 `ignored`로 기록됩니다. 부모 트리는 유지됩니다.
- 헬스 체크 4개는 0%라 전부 `sample_rate`로 버려졌습니다.
- 들어온 baggage의 `sample_rand`가 비율보다 크면(예: 0.9와 0.1) 부모가 `sampled=true`라고 해도 버려집니다. 결정이 숫자로 일관되게 다시 계산되기 때문입니다.

### LAB 5-4. 남긴 표본으로 오류율을 계산하면

[sampling-oracle.mjs](../labs/sampling-oracle.mjs)는 SDK 없이 Node 내장 기능만 쓰는 계산입니다. 일반 요청 10,000개(실패 100)는 1/10만, 중요 요청 1,000개(실패 200)는 1/2을 남긴 표본에서 오류율을 셉니다.

```bash
node "$COURSE/labs/sampling-oracle.mjs" | grep -E '"(requests|errors|errorRate|assertions)"'
```

<!-- lab: expect -->
```text
    "requests": 11000,
    "errors": 300,
    "errorRate": 0.02727272727272727
    "requests": 1500,
    "errors": 110,
    "errorRate": 0.07333333333333333
    "requests": 11000,
    "errors": 300,
    "errorRate": 0.02727272727272727
    "requests": 10900,
    "errors": 200,
    "errorRate": 0.01834862385321101
  "assertions": "PASS"
```

| 계산 | 요청 | 실패 | 오류율 |
| --- | --- | --- | --- |
| 모집단(정답) | 11,000 | 300 | 2.73% |
| 남긴 표본 그대로 | 1,500 | 110 | 7.33% |
| 층별 비율로 가중(1/p) | 11,000 | 300 | 2.73% |
| 표본에서 일반 층 실패가 추가로 유실된 뒤 같은 가중 | 10,900 | 200 | 1.83% |

남긴 비율이 층마다 다르면 표본의 단순 오류율은 2.7배 부풀고, 비율을 알고 가중하면 정답으로 돌아옵니다. 하지만 샘플링 뒤에 비율을 모르는 손실(전송 실패 등)이 끼면 가중해도 틀립니다. 이 계산은 균형을 맞춘 교육용 데이터라 가중 결과가 정확히 맞는 것이며, 무작위 표본에서는 오차가 생깁니다. 자세한 설명은 [실습 준비 문서의 부록](../labs/local-lab.md#선택-원리-부록-오프라인-샘플링-계산)에 있습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 헤드 샘플링으로 버린 트레이스는 복원 불가 | SDK가 보내지 않음 | SLO는 샘플링 없는 요청 수·지연 시간 카운터로 따로 계산 |
| 11.x 기본은 스팬 스트리밍 | `traceLifecycle` 기본 `'stream'` | `beforeSendTransaction`은 `static`에서만, 평소엔 `beforeSendSpan`·`ignoreSpans` |
| `beforeSendSpan`은 스팬을 버릴 수 없음 | 반환 타입이 스팬(공식 타입 정의) | 버리기는 `ignoreSpans` |
| 아래 서비스가 비율을 바꿔도 결정은 출발지 기준 | `inheritOrSampleWith`가 부모 결정을 우선 | 서비스별 비율이 필요하면 트레이스 시작점에서 정함 |
| 전파 헤더가 외부로 새어 나갈 수 있음 | baggage에 릴리스·조직 ID 등 | `tracePropagationTargets`로 내부 주소만 |
| 다른 조직의 헤더를 받아도 기본은 이어받음 | `strictTraceContinuation` 기본 `false` | 공개 API 앞단은 `true` 고려 |
| 시계가 다른 호스트의 스팬은 순서가 어긋나 보일 수 있음 | 각 호스트 시각으로 기록 | NTP 동기화, 구간 길이 위주로 해석 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 트레이스가 서비스마다 끊겨 보임 | 헤더 미전파(`tracePropagationTargets` 불일치, 프록시가 헤더 제거) | 받는 쪽에서 `sentry-trace` 헤더 로그 |
| B의 스팬만 없음 | B가 부모 결정을 무시하고 따로 0%, 또는 B의 DSN 누락 | B의 `tracesSampler` 반환값, 클라이언트 리포트 |
| 일부 스팬이 빠짐 | `ignoreSpans` 패턴이 너무 넓음 | 리포트의 `ignored` 개수 |
| 트레이스 화면의 평균이 실제보다 큼 | 느린 요청을 더 많이 남기는 샘플러 | 샘플러 규칙과 층별 비율로 가중 |
| 개인정보 삭제 훅이 안 먹음 | 스트리밍 모드에서 `beforeSendTransaction` 사용 | `traceLifecycle` 값과 훅 이름 대조 |

## 확인 문제

1. `sentry-trace: 4bf9…ec9-00f0…2b7-0`을 받은 서비스가 `tracesSampleRate: 1`이면 스팬을 보내나요? (`inheritOrSampleWith` 사용)
2. 헬스 체크를 `tracesSampler`로 0%로 만드는 것과 `ignoreSpans`로 빼는 것은 어떻게 다른가요?
3. 트레이스를 20%만 남기는 서비스에서 "p95 지연 시간"을 트레이스로 구하면 무엇을 가정하는 것인가요?

<details>
<summary>답</summary>

1. 보내지 않습니다. 마지막 `0`은 부모가 버리기로 정했다는 뜻이고, `inheritOrSampleWith`는 그 결정을 따릅니다.
2. 샘플러 0%는 그 스팬에서 시작하는 트레이스 전체를 버립니다(`sample_rate`). `ignoreSpans`는 해당 스팬만 빼고 나머지 트리는 남깁니다(`ignored`).
3. 남긴 20%가 전체를 대표한다(모든 요청이 같은 확률로 남았다)고 가정합니다. 샘플러가 경로·오류 여부로 비율을 바꾸거나 전송 손실이 있으면 그 가정이 깨집니다.

</details>
