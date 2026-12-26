# 02. SDK 내부 딥다이브 — 스코프, 처리 순서, 엔벌로프 직렬화

[← 01 데이터 모델](01-data-model.md) · [학습 순서](../learning-path.md) · [다음: 03 전송과 속도 제한 →](03-transport-rate-limits.md)

[용어 사전](../glossary.md) · [공식 문서: Node 비동기 문맥](https://docs.sentry.io/platforms/javascript/guides/node/configuration/async-context/) · [공식 문서: 엔벌로프](https://develop.sentry.dev/sdk/foundations/envelopes/)

두 요청을 동시에 처리하다가 한 사용자의 정보가 다른 사용자의 오류에 붙을 수 있습니다. SDK가 요청별 정보를 어느 범위에 보관하고 전송 직전에 무엇을 합치는지 확인합니다.

이 강의를 마치면:

- 같은 태그를 전역·격리·현재 스코프에 넣었을 때 어느 값이 이기는지 확인합니다.
- 전역 스코프에 사용자를 넣는 결함 코드로 요청 간 정보 섞임을 재현하고, `withIsolationScope`로 고칩니다.
- 처리 단계의 실행 순서와 `beforeSend`가 `null`을 돌려줄 때 남는 기록을 확인합니다.
- 엔벌로프의 `length`가 글자 수가 아니라 UTF-8 바이트 수라는 것을 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 스코프(scope) | 사건 기록지에 붙이는 메모 묶음 | 오류와 함께 보낼 사용자 정보, 태그, 직전 행동 기록 등을 모아 두는 범위 |
| 전역 스코프 | 회사 공지 | 실행 중인 프로세스 전체에서 공유하는 정보. `getGlobalScope()`로 접근합니다. |
| 격리 스코프 | 요청별 서류 봉투 | 각 요청의 사용자 정보가 다른 요청과 섞이지 않도록 나눈 범위. `withIsolationScope()`로 만듭니다. |
| 현재 스코프 | 지금 펼친 페이지 | 가장 좁은 범위. `withScope()` 블록 안에서만 |
| 통합(integration) | 기본 장착 부품 | 이벤트에 정보를 더하거나 자동 계측을 하는 플러그인. `processEvent` 훅 |
| 이벤트 프로세서 | 검수 담당자 | 이벤트를 고치거나 `null`로 버리는 함수. 스코프나 전역에 등록 |
| beforeSend | 마지막 출고 검사 | 모든 프로세서 뒤에 한 번 실행. 고치거나 `null`로 버림 |
| 브레드크럼(breadcrumb) | 사고 직전 발자국 | 오류 직전의 기록. 다음 이벤트에 붙어 나감 |
| 직렬화 | 상자 포장 | 엔벌로프를 줄바꿈으로 이은 바이트열로 바꾸기 |

## 2. 구조

**그림 2-1. 물리 구조: Node 프로세스 안의 SDK와 가짜 Relay**

```mermaid
flowchart TB
    subgraph HOST["호스트 (LAB: 클라우드 컨테이너·WSL2)"]
        subgraph PROC["Node 프로세스 (단일 스레드 이벤트 루프)"]
            REQA["요청 A 처리 흐름"]
            REQB["요청 B 처리 흐름"]
            ALS[("AsyncLocalStorage<br/>흐름별 격리 스코프")]
            CLIENT["Sentry 클라이언트<br/>프로세서·beforeSend"]
            TRANS["트랜스포트<br/>전송 대기열(기본 64개)"]
        end
        RELAY["가짜 Relay<br/>127.0.0.1:임의 포트"]
    end
    REQA -->|"setUser"| ALS
    REQB -->|"setUser"| ALS
    REQA -->|"captureException"| CLIENT
    REQB -->|"captureException"| CLIENT
    CLIENT -->|"흐름의 스코프 읽기"| ALS
    CLIENT -->|"엔벌로프"| TRANS
    TRANS -->|"HTTP POST"| RELAY
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class REQA,REQB,CLIENT,TRANS proc
    class ALS store
    class RELAY ext
```

요청 A와 B는 같은 프로세스·같은 스레드에서 번갈아 실행됩니다. 둘을 구분하는 것은 AsyncLocalStorage가 비동기 흐름마다 따로 들고 있는 격리 스코프입니다.

**그림 2-2. 논리 구조: 세 스코프가 합쳐져 이벤트가 되는 순서**

```mermaid
flowchart LR
    G["전역 스코프<br/>app=shop"] -->|"먼저 적용"| MERGE["합친 스코프"]
    I["격리 스코프<br/>user=alice"] -->|"덮어씀"| MERGE
    C["현재 스코프<br/>layer=current"] -->|"마지막에 덮어씀"| MERGE
    MERGE -->|"태그·사용자·브레드크럼"| EV["이벤트"]
    EV -->|"1"| INT["통합 processEvent"]
    INT -->|"2"| EP["이벤트 프로세서<br/>전역 → 스코프"]
    EP -->|"3"| BS["beforeSend"]
    BS -->|"4 직렬화"| ENV["엔벌로프"]
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class INT,EP,BS ctrl
```

| 구성 요소 | 하는 일 | 대표 API |
| --- | --- | --- |
| 전역 스코프 | 모든 이벤트에 공통으로 붙일 값(서비스 이름 등) | `Sentry.getGlobalScope().setTag()` |
| 격리 스코프 | 요청·작업 하나의 값(사용자, 요청 ID) | `Sentry.withIsolationScope(fn)`, `Sentry.setUser()` |
| 현재 스코프 | 코드 한 구간의 값 | `Sentry.withScope(fn)` |
| 통합 | 런타임 정보·자동 계측 | `integrations: [...]`, `defaultIntegrations` |
| 이벤트 프로세서 | 이벤트 고치기·버리기 | `scope.addEventProcessor(fn)` |
| beforeSend | 마지막 필터 | `beforeSend(event, hint)` |
| 트랜스포트 | 엔벌로프 전송, 속도 제한 기억 | `transport`, `makeNodeTransport` |

## 3. 동작 흐름

**그림 2-3. 동작 흐름: captureException 안에서 일어나는 일**

```mermaid
sequenceDiagram
    autonumber
    participant A as 앱 코드 (요청 A)
    participant H as SDK 진입점
    participant Sc as 스코프 (전역+격리+현재)
    participant P as 처리 단계
    participant T as 트랜스포트
    A->>H: captureException(err)
    H->>H: event_id 생성, 스택 파싱
    H-->>A: event_id 즉시 반환
    H->>Sc: 세 스코프 합치기
    Sc-->>H: 태그·사용자·브레드크럼
    H->>P: 통합 processEvent → 이벤트 프로세서
    P->>P: beforeSend(event)
    alt null 반환
        P->>T: 클라이언트 리포트에 before_send 1건 기록
    else 이벤트 반환
        P->>T: 엔벌로프 직렬화 후 전송 대기열에 넣기
    end
```

1. `captureException`은 `event_id`를 바로 돌려줍니다. 나머지 처리는 그 뒤에 일어납니다.
2. 스코프는 전역 → 격리 → 현재 순서로 합쳐집니다. 같은 키는 좁은 범위가 이깁니다(LAB 2-1).
3. 통합의 `processEvent`가 먼저, 이어서 전역·스코프의 이벤트 프로세서, 마지막에 `beforeSend`가 실행됩니다(LAB 2-3).
4. 어느 단계든 `null`을 돌려주면 이벤트는 버려지고, 버린 이유와 개수만 클라이언트 리포트로 남습니다.
5. 통과한 이벤트는 엔벌로프로 직렬화됩니다. JSON 항목은 줄바꿈으로 끝을 알리고, 첨부 같은 바이너리 항목은 헤더의 `length`(바이트 수)로 끝을 알립니다(LAB 2-4).

## 4. 기능 한눈에

| 하고 싶은 일 | 방법 | 주의 |
| --- | --- | --- |
| 모든 이벤트에 서비스 이름 | `getGlobalScope().setTag('service', 'shop')` | 요청별 값은 넣지 않음 |
| 요청마다 사용자 | 요청 처리 전체를 `withIsolationScope`로 감싸고 `setUser` | HTTP 통합(기본 켜짐)은 요청마다 자동으로 감쌈 |
| 일부 코드에만 태그 | `withScope(scope => { scope.setTag(...); ... })` | 블록 밖에서 잡힌 오류엔 안 붙음 |
| 특정 오류 버리기 | `beforeSend`에서 `null`, 또는 `ignoreErrors: [/패턴/]` | 버린 수는 클라이언트 리포트로만 보임 |
| 브레드크럼 고치기 | `beforeBreadcrumb(crumb)` | 브레드크럼이 기록되는 시점에 실행 |
| 첨부 파일 | `scope.addAttachment({ filename, data })` | 첨부는 `beforeSend`에서 JSON처럼 지울 수 없음(07강) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　요청별로 설정한 태그 → 실제로 이벤트에 남은 값

1. **Skydive에 요청** “이 실습에서 ‘요청별로 설정한 태그’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 준비 절차를 확인하고 첫 명령 묶음만 직접 실행하세요. 다음 단계의 조건을 적용하기 전에 기준값을 적어 두세요. 첫 실습은 ‘LAB 2-1. 세 스코프에 같은 태그를 넣으면’입니다.
3. **결과 확인** **실제로 이벤트에 남은 값**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 전역에 env=prod, 격리에 env=canary를 넣고 withScope 없이 capture하면 env는 무엇인가요?

실행기 계획 · 출력 대조 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 2-1. 세 스코프에 같은 태그를 넣으면

```bash
source observability/sentry/labs/env.sh
lab_up > /dev/null && cd "$SENTRY_SDK_DIR"
cat > scope.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { memoryTransport, itemsOf } from './kit.mjs';

const envelopes = [];
Sentry.init({ dsn: 'https://lab@127.0.0.1/1', defaultIntegrations: false, skipOpenTelemetrySetup: true,
  transport: memoryTransport(envelopes) });

Sentry.getGlobalScope().setTag('layer', 'global');
Sentry.getGlobalScope().setTag('app', 'shop');
Sentry.withIsolationScope(iso => {
  iso.setTag('layer', 'isolation');
  iso.setTag('request', 'r1');
  Sentry.withScope(cur => {
    cur.setTag('layer', 'current');
    Sentry.captureMessage('A: 세 스코프 안');
  });
  Sentry.captureMessage('B: 격리 스코프 안');
});
Sentry.captureMessage('C: 전역만');
await Sentry.close(2000);
for (const [, e] of itemsOf(envelopes)) console.log(e.message.padEnd(12), JSON.stringify(e.tags));
EOF
node scope.mjs
```

<!-- lab: expect -->
```text
A: 세 스코프 안   {"layer":"current","app":"shop","request":"r1"}
B: 격리 스코프 안  {"layer":"isolation","app":"shop","request":"r1"}
C: 전역만       {"layer":"global","app":"shop"}
```

`layer`는 가장 좁은 스코프의 값이 이깁니다. `app`은 전역에만 있으니 세 이벤트 모두에 붙고, `request`는 격리 스코프 블록 밖(C)에는 없습니다.

### LAB 2-2. 동시 요청의 사용자 정보 섞임 재현과 수리

두 요청이 거의 동시에 들어옵니다. alice 요청은 30ms, bob 요청은 10ms 기다린 뒤 오류를 냅니다. 사용자 정보를 **전역 스코프**에 넣으면(결함) 나중에 들어온 bob이 alice의 값을 덮어씁니다.

```bash
cat > leak.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { memoryTransport, itemsOf } from './kit.mjs';

const mode = process.argv[2];                       // shared(결함) | isolated(수리)
const envelopes = [];
Sentry.init({ dsn: 'https://lab@127.0.0.1/1', defaultIntegrations: false, skipOpenTelemetrySetup: true,
  transport: memoryTransport(envelopes) });
const sleep = ms => new Promise(r => setTimeout(r, ms));

async function handle(user, delayMs) {
  const work = async () => {
    const scope = mode === 'isolated' ? Sentry.getIsolationScope() : Sentry.getGlobalScope();
    scope.setUser({ id: user });
    await sleep(delayMs);                           // 이 사이에 다른 요청이 끼어듦
    Sentry.captureException(new Error(`fail-for-${user}`));
  };
  return mode === 'isolated' ? Sentry.withIsolationScope(work) : work();
}
await Promise.all([handle('alice', 30), handle('bob', 10)]);
await Sentry.close(2000);

const rows = itemsOf(envelopes).map(([, e]) => `${e.exception.values[0].value} → user=${e.user?.id}`);
const leaks = rows.filter(r => r.split(' → ')[0].slice(9) !== r.split('user=')[1]).length;
console.log(mode, '|', rows.sort().join(' | '), '| 섞임', leaks);
EOF
node leak.mjs shared
node leak.mjs isolated
```

<!-- lab: expect -->
```text
shared | fail-for-alice → user=bob | fail-for-bob → user=bob | 섞임 1
isolated | fail-for-alice → user=alice | fail-for-bob → user=bob | 섞임 0
```

결함 버전에서 `fail-for-alice` 오류에 `user=bob`이 붙었습니다. 화면에서 bob이 겪지 않은 오류를 bob에게 연락하게 되는 사고입니다. 실제 서버에서는 HTTP 통합이 요청마다 격리 스코프를 자동으로 만들어 주지만, 큐 소비자(consumer)·크론 작업·직접 만든 이벤트 루프는 직접 `withIsolationScope`로 감싸야 합니다.

### LAB 2-3. 처리 순서와 버린 이벤트의 흔적

```bash
cat > order.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { memoryTransport, itemsOf } from './kit.mjs';

const envelopes = [], trail = [];
Sentry.init({
  dsn: 'https://lab@127.0.0.1/1', defaultIntegrations: false, skipOpenTelemetrySetup: true,
  transport: memoryTransport(envelopes),
  integrations: [{ name: 'LabIntegration', processEvent(e) { trail.push('통합'); return e; } }],
  beforeSend(e) { trail.push('beforeSend'); return e.tags?.drop ? null : e; },
});
Sentry.getGlobalScope().addEventProcessor(e => { trail.push('전역 프로세서'); return e; });
Sentry.withScope(s => {
  s.addEventProcessor(e => { trail.push('스코프 프로세서'); return e; });
  Sentry.captureMessage('keep');
});
console.log('순서:', trail.join(' → '));
Sentry.withScope(s => { s.setTag('drop', 'yes'); Sentry.captureMessage('drop me'); });
await Sentry.close(2000);
for (const [h, p] of itemsOf(envelopes)) {
  console.log(h.type === 'event' ? `event: ${p.message}` : `${h.type}: ${JSON.stringify(p.discarded_events)}`);
}
EOF
node order.mjs
```

<!-- lab: expect -->
```text
순서: 통합 → 전역 프로세서 → 스코프 프로세서 → beforeSend
event: keep
client_report: [{"reason":"before_send","category":"error","quantity":1}]
```

버린 이벤트는 내용 없이 `reason=before_send` 개수만 클라이언트 리포트로 나갑니다. 서버의 사용량 통계(Stats)에서 "필터됨"으로 보이는 숫자의 출처입니다.

### LAB 2-4. 엔벌로프의 length는 바이트 수

한글과 이모지가 든 첨부를 붙여 가짜 Relay로 보내고, 받은 바이트를 그대로 읽습니다.

```bash
cat > envelope.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { startRelay } from './kit.mjs';

const relay = await startRelay();
Sentry.init({ dsn: relay.dsn, defaultIntegrations: false, skipOpenTelemetrySetup: true });
const note = '주문 메모 😀';
Sentry.withScope(scope => {
  scope.addAttachment({ filename: 'note.txt', data: note, contentType: 'text/plain' });
  Sentry.captureException(new Error('첨부 포함'));
});
await Sentry.close(2000);
await relay.close();

const lines = relay.requests[0].bytes.toString('utf8').split('\n');
console.log('줄 수:', lines.length);
lines.forEach((l, i) => { if (l.startsWith('{"type"')) console.log(`${i + 1}번 줄 항목 헤더:`, l); });
console.log('JS 문자열 길이:', note.length, '/ UTF-8 바이트:', Buffer.byteLength(note));
EOF
node envelope.mjs
```

<!-- lab: expect -->
```text
줄 수: 5
2번 줄 항목 헤더: {"type":"event"}
4번 줄 항목 헤더: {"type":"attachment","length":18,"filename":"note.txt","content_type":"text/plain"}
JS 문자열 길이: 8 / UTF-8 바이트: 18
```

- 1번 줄은 엔벌로프 헤더, 2·3번 줄은 이벤트 항목 헤더와 JSON 본문, 4·5번 줄은 첨부 헤더와 본문입니다.
- 이벤트 항목 헤더에는 `length`가 없습니다. JSON은 줄바꿈이 끝 표시입니다.
- 첨부의 `length: 18`은 UTF-8 바이트 수입니다. JS의 `length`(8, UTF-16 단위 수)로 엔벌로프를 만들면 Relay가 다음 항목 경계를 잘못 읽습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 전역 스코프에 요청별 값을 넣으면 섞임 | 프로세스 하나가 여러 요청을 번갈아 처리(LAB 2-2) | 요청·작업마다 `withIsolationScope` |
| 자동 격리는 HTTP 통합 등 계측된 진입점에만 | 직접 만든 큐 소비·타이머는 SDK가 경계를 모름 | 작업 시작점을 직접 감싸기 |
| `beforeSend`는 오류·메시지 이벤트에만 | 로그·스팬·메트릭은 각각 `beforeSendLog`·`beforeSendSpan`·`beforeSendMetric` | 신호별 훅을 모두 설정(07강) |
| 브레드크럼 최대 100개(`maxBreadcrumbs` 기본값) | 오래된 것부터 버림 | 중요한 단서는 태그나 컨텍스트로 |
| 트랜스포트 대기열 기본 64개 | 전송이 막히면 넘친 이벤트는 버림(`queue_overflow`) | 대량 오류 폭주 땐 `sampleRate`·`ignoreErrors` |
| 버린 이벤트는 내용이 남지 않음 | 클라이언트 리포트는 이유·개수만 | 버리는 규칙을 코드 리뷰 대상으로 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 오류에 다른 사용자가 붙음 | 전역 스코프에 사용자 설정 | 코드에서 `getGlobalScope().setUser` 검색, LAB 2-2 재현 |
| 태그가 일부 이벤트에만 없음 | `withScope` 블록 밖에서 capture | 이벤트 `tags`와 코드 위치 대조 |
| 특정 오류가 통째로 안 옴 | `beforeSend`·`ignoreErrors`가 버림 | 클라이언트 리포트의 `before_send`·`event_processor` 개수 |
| 첨부가 깨져 보임 | 직접 만든 엔벌로프에서 `length`를 글자 수로 계산 | `Buffer.byteLength(data)`와 헤더 `length` 비교 |

## 확인 문제

1. 전역에 `env=prod`, 격리에 `env=canary`를 넣고 `withScope` 없이 capture하면 `env`는 무엇인가요?
2. `beforeSend`에서 `null`을 돌려준 이벤트 10개는 서버에서 어떻게 보이나요?
3. 큐 소비자 함수에서 `Sentry.setUser()`를 부르면 어느 스코프에 들어가며, 왜 위험할 수 있나요?

<details>
<summary>답</summary>

1. `canary`입니다. 좁은 범위(격리)가 넓은 범위(전역)를 덮어씁니다.
2. 이벤트 내용은 없고, 클라이언트 리포트로 `reason=before_send, category=error, quantity=10`만 도착해 사용량 통계에 "버림"으로 집계됩니다.
3. 현재 격리 스코프에 들어갑니다. 소비자 루프 전체가 하나의 격리 스코프 안에서 돌면 메시지마다 사용자가 바뀌어도 앞 메시지의 값이 다음 오류에 남거나 섞일 수 있습니다. 메시지마다 `withIsolationScope`로 감쌉니다.

</details>
