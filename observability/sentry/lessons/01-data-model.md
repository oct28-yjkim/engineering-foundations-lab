# 01. 데이터 모델 딥다이브 — 이벤트·이슈·세션·스팬·로그는 서로 다른 단위다

[← 00 개요](00-overview-first-event.md) · [학습 순서](../learning-path.md) · [다음: 02 SDK 내부 →](02-sdk-pipeline.md)

[용어 사전](../glossary.md) · [공식 문서: 엔벌로프 항목](https://develop.sentry.dev/sdk/foundations/envelopes/envelope-items/) · [공식 문서: 릴리스 헬스](https://docs.sentry.io/product/releases/health/)

같은 오류가 여러 번 발생해도 Sentry 화면에는 이슈가 하나만 보일 수 있습니다. 오류가 발생할 때마다 이벤트가 하나씩 쌓이고, Sentry는 관련 이벤트를 하나의 이슈로 묶습니다.

이 강의를 마치면:

- 한 번 실행으로 오류·메시지·로그·메트릭·스팬·세션을 보내고, 엔벌로프 항목 종류별 개수를 셉니다.
- 같은 오류를 3번 잡아도 세션의 `errors`는 1이라는 것을 직접 확인합니다.
- 오류·로그·스팬이 같은 `trace_id`로 연결되는 것을 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 오류 이벤트(error event) | 사고 보고서 한 장 | 앱에서 예외가 한 번 발생했을 때 남긴 기록. 항목 유형은 `event`입니다. |
| 메시지 이벤트 | 메모 한 장 | `captureMessage`로 남긴 기록. 항목 유형은 `event`이고 심각도(`level`)가 함께 기록됩니다. |
| 이슈(issue) | 같은 사고끼리 묶은 서류철 | Sentry 서버가 같은 원인으로 분류한 이벤트의 묶음 |
| 세션(session) | 출입 기록 | 앱 실행(또는 요청) 하나가 정상 종료됐는지, 오류가 있었는지. 항목 type `session` |
| 트레이스(trace) | 택배 운송장 번호 | 요청 하나가 여러 서비스를 지나는 전체 경로. 32자리 16진 `trace_id` |
| 스팬(span) | 운송 구간 하나 | 이름·시작·끝·부모를 가진 작업 구간. 11.x 기본값은 항목 type `span`으로 묶어 스트리밍 |
| 트랜잭션(transaction) | 운송 전체 요약서 | 루트 스팬과 자식 스팬을 한 이벤트로 묶은 옛 형식. `traceLifecycle: 'static'`일 때만 |
| 구조화 로그(log) | 업무 일지 한 줄 | 시각·레벨·본문·속성. 항목 type `log`, 한 항목에 여러 줄 |
| 메트릭(metric) | 계수기 | count·gauge·distribution. 항목 type `trace_metric` |
| 클라이언트 리포트 | 반송 기록 | SDK가 버린 데이터의 개수와 이유. 항목 type `client_report`(03강) |

## 2. 구조

물리 구조: 해당 없음 — 이 강의는 데이터 단위를 다루며 실행 위치는 [00강 그림 0-1](00-overview-first-event.md#2-구조)과 같습니다.

**그림 1-1. 논리 구조: 신호별 단위와 연결 키**

```mermaid
flowchart LR
    ENV["엔벌로프<br/>헤더 1줄 + 항목 N개"] -->|"담음"| EV["오류·메시지 이벤트<br/>event_id"]
    ENV -->|"담음"| SP["스팬 묶음<br/>span_id · parent_span_id"]
    ENV -->|"담음"| LG["로그 묶음"]
    ENV -->|"담음"| SE["세션 갱신<br/>sid · status · errors"]
    EV -->|"서버가 핑거프린트로 묶음"| IS["이슈<br/>issue ID"]
    EV -.->|"trace_id"| TR["트레이스"]
    SP -.->|"trace_id"| TR
    LG -.->|"trace_id"| TR
    EV -->|"release·environment"| REL["릴리스"]
    SE -->|"release·environment"| REL
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class IS store
```

점선은 "같은 값을 공유해 나중에 조인할 수 있다"는 뜻입니다. 오류 이벤트 안에 로그가 들어가는 것이 아닙니다.

| 단위 | 고유 키 | 무엇을 세나 | 바꿔 세면 안 되는 것 |
| --- | --- | --- | --- |
| 오류 이벤트 | `event_id` | 잡힌 오류 횟수 | 업무 실패 수(재시도·중복 capture 때문에 다름), 이슈 수 |
| 이슈 | issue ID(서버) | 서로 다르다고 판단된 문제 종류 | 오류 횟수, 원인 개수 |
| 세션 | `sid` | 실행·요청 단위의 건강 상태 | 오류 이벤트 수(세션당 `errors`는 0 또는 1로 기록, LAB 1-2) |
| 스팬 | `span_id` | 작업 구간 수 | 요청 수(요청 1개 = 스팬 여러 개) |
| 로그 | 항목 안의 줄 | 로그 줄 수 | 브레드크럼(이벤트에 붙는 직전 기록) |
| 메트릭 | 이름 + 속성 | 측정값 | 사용량 통계(Stats), 오류 수 |
| 엔벌로프 | 헤더의 `event_id`(있으면) | HTTP 요청 수 | 이벤트 수(한 엔벌로프에 여러 항목) |

## 3. 동작 흐름

**그림 1-2. 동작 흐름: 요청 하나가 만드는 신호들**

```mermaid
sequenceDiagram
    autonumber
    participant A as 앱 (POST /checkout)
    participant S as SDK
    participant T as 트랜스포트
    A->>S: startSpan("POST /checkout") — trace_id 생성
    A->>S: logger.warn("재고 부족")
    S->>S: 로그 버퍼에 쌓음 (같은 trace_id)
    A->>S: captureException(err)
    S->>T: 엔벌로프 #1 [event]
    A->>S: 스팬 종료
    S->>T: 엔벌로프 #2 [span x N]
    S->>T: 엔벌로프 #3 [log x N] (버퍼 비울 때)
    Note over S,T: 신호마다 따로 묶여 따로 전송, trace_id로만 연결
```

1. 스팬이 시작되면 트레이스 문맥(`trace_id`)이 생깁니다. 이후 같은 비동기 흐름의 신호는 이 값을 물려받습니다.
2. 로그와 메트릭은 버퍼에 모였다가 크기나 시간(기본 5초) 조건, 또는 `flush()` 때 한 엔벌로프로 나갑니다.
3. 오류 이벤트는 바로 엔벌로프 하나로 나갑니다.
4. 스팬은 11.x 기본값(`traceLifecycle: 'stream'`)에서 끝난 스팬들을 묶어 `span` 항목으로 보냅니다.
5. 세션은 시작·오류 발생·종료 때 갱신본을 보냅니다. 서버는 마지막 상태로 집계합니다.

## 4. 기능 한눈에

| 신호 | 만드는 API | 엔벌로프 항목 type | 켜는 설정 |
| --- | --- | --- | --- |
| 오류 | `captureException(err)` | `event` | 기본 켜짐 |
| 메시지 | `captureMessage('text', 'warning')` | `event` | 기본 켜짐 |
| 스팬 | `startSpan({ name }, fn)` | `span` (static이면 `transaction`) | `tracesSampleRate` 또는 `tracesSampler` |
| 로그 | `logger.info('text', { 속성 })` | `log` | `enableLogs: true` |
| 메트릭 | `metrics.count('name', 1)` | `trace_metric` | 기본 켜짐(11.x) |
| 세션 | `startSession()` / `endSession()` | `session` | 서버 SDK는 수동, `processSessionIntegration` |
| 첨부 | `scope.addAttachment({ filename, data })` | `attachment` | 기본 켜짐 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 오류가 반복된 횟수 → 이벤트·이슈·세션 각각의 수

1. **Skydive에 요청** “이 실습에서 ‘같은 오류가 반복된 횟수’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 준비 절차를 확인하고 첫 명령 묶음만 직접 실행하세요. 다음 단계의 조건을 적용하기 전에 기준값을 적어 두세요. 첫 실습은 ‘LAB 1-1. 여섯 가지 신호를 한 번에 보내고 항목 세기’입니다.
3. **결과 확인** **이벤트·이슈·세션 각각의 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 이슈 3개, 이벤트 300개, 세션 1,000개(그중 errors=1인 세션 40개)입니다. "세션 오류율"은 얼마이고, 이것이 요청 오류율과 같은가요?

실행기 계획 · 출력 대조 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 1-1. 여섯 가지 신호를 한 번에 보내고 항목 세기

```bash
source observability/sentry/labs/env.sh
lab_up > /dev/null && cd "$SENTRY_SDK_DIR"
cat > signals.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { memoryTransport, typesOf, countBy } from './kit.mjs';

const envelopes = [];
Sentry.init({
  dsn: 'https://lab@127.0.0.1/1', defaultIntegrations: false, skipOpenTelemetrySetup: true,
  transport: memoryTransport(envelopes),   // HTTP 대신 배열에 쌓기
  release: 'shop@1.0.0', environment: 'lab',
  enableLogs: true, tracesSampleRate: 1,
});
Sentry.startSession();
Sentry.startSpan({ name: 'POST /checkout', op: 'http.server' }, () => {
  Sentry.startSpan({ name: 'SELECT stock', op: 'db.query' }, () => {});
  Sentry.logger.info('주문 접수', { order: 7 });
  Sentry.logger.warn('재고 부족', { sku: 'A-1' });
  Sentry.metrics.count('orders', 1);
  Sentry.captureMessage('재고 경고', 'warning');
  Sentry.captureException(new Error('결제 실패'));
});
Sentry.endSession();
await Sentry.close(2000);

console.log('엔벌로프(HTTP 요청) 수:', envelopes.length);
const counts = countBy(typesOf(envelopes));
console.log('항목 종류별 개수:', Object.keys(counts).sort().map(k => `${k}=${counts[k]}`).join(' '));
const spans = envelopes.flatMap(([, items]) => items).filter(([h]) => h.type === 'span');
console.log('span 항목 안의 스팬 수:', spans.reduce((n, [h]) => n + h.item_count, 0));
EOF
node signals.mjs
```

<!-- lab: expect -->
```text
엔벌로프(HTTP 요청) 수: 7
항목 종류별 개수: event=2 log=1 session=2 span=1 trace_metric=1
span 항목 안의 스팬 수: 2
```

- 오류와 메시지는 둘 다 `event`입니다. 둘을 구분하려면 이벤트 안의 `exception`·`level`을 봐야 합니다.
- 스팬 2개는 `span` 항목 하나(`item_count: 2`)에 묶였습니다. "항목 수 = 스팬 수"가 아닙니다.
- `session=2`는 같은 세션의 갱신본 두 번(첫 오류 때와 종료 때)입니다. 세션이 2개인 것이 아닙니다.

### LAB 1-2. 같은 오류 3번 = 이벤트 3개, 세션 오류는 1

```bash
cat > session.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { memoryTransport, itemsOf } from './kit.mjs';

const envelopes = [];
Sentry.init({
  dsn: 'https://lab@127.0.0.1/1', defaultIntegrations: false, skipOpenTelemetrySetup: true,
  transport: memoryTransport(envelopes), release: 'shop@1.0.0', environment: 'lab',
});
Sentry.startSession();
const ids = [1, 2, 3].map(() => Sentry.captureException(new Error('결제 실패')));
Sentry.endSession();
await Sentry.close(2000);

const items = itemsOf(envelopes);
const events = items.filter(([h]) => h.type === 'event');
console.log('capture 횟수:', ids.length, '/ 서로 다른 event_id:', new Set(ids).size, '/ event 항목:', events.length);
console.log('핑거프린트(SDK가 정한 값):', events[0][1].fingerprint ?? '없음 — 서버가 결정');
for (const [h, s] of items.filter(([h]) => h.type === 'session')) {
  console.log(`session init=${s.init} status=${s.status} errors=${s.errors} release=${s.attrs.release}`);
}
EOF
node session.mjs
```

<!-- lab: expect -->
```text
capture 횟수: 3 / 서로 다른 event_id: 3 / event 항목: 3
핑거프린트(SDK가 정한 값): 없음 — 서버가 결정
session init=true status=ok errors=1 release=shop@1.0.0
session init=false status=exited errors=1 release=shop@1.0.0
```

- 같은 메시지·같은 스택의 오류라도 이벤트는 3개입니다. 서버가 이 셋을 이슈 1개로 묶을지는 04강의 그룹화 규칙이 정합니다.
- 세션의 `errors`는 "이 세션에 오류가 있었나"를 표시하는 값이라 3이 아니라 1입니다. 상태는 `exited`(정상 종료)이고, 서버는 `errors > 0`인 정상 종료 세션을 "오류 세션"으로 집계합니다. 비정상 종료(`crashed`)는 처리되지 않은 예외로 프로세스가 죽을 때입니다.
- 그래서 "세션 오류율"과 "요청 오류율"은 다른 질문입니다.

### LAB 1-3. 오류·로그·스팬을 잇는 것은 trace_id뿐

```bash
cat > link.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { memoryTransport, itemsOf } from './kit.mjs';

const envelopes = [];
Sentry.init({
  dsn: 'https://lab@127.0.0.1/1', defaultIntegrations: false, skipOpenTelemetrySetup: true,
  transport: memoryTransport(envelopes), enableLogs: true, tracesSampleRate: 1,
});
Sentry.startSpan({ name: 'POST /checkout', op: 'http.server' }, () => {
  Sentry.logger.warn('재고 부족', { sku: 'A-1' });
  Sentry.captureException(new Error('결제 실패'));
});
await Sentry.close(2000);

const traceIds = {};
for (const [h, p] of itemsOf(envelopes)) {
  traceIds[h.type] = h.type === 'event' ? p.contexts.trace.trace_id : p.items[0].trace_id;
}
console.log('항목:', Object.keys(traceIds).join(', '));
console.log('서로 다른 trace_id 개수:', new Set(Object.values(traceIds)).size);
console.log('trace_id 형식(32자리 16진):', Object.values(traceIds).every(t => /^[0-9a-f]{32}$/.test(t)));
EOF
node link.mjs
```

<!-- lab: expect -->
```text
항목: event, span, log
서로 다른 trace_id 개수: 1
trace_id 형식(32자리 16진): true
```

세 항목은 서로 다른 HTTP 요청으로 갔지만 `trace_id`가 같습니다. 화면에서 "이 오류의 트레이스 보기", "이 트레이스의 로그 보기"가 가능한 이유입니다. 스팬이 샘플링으로 빠지면(05강) 오류는 있어도 그 트레이스의 스팬은 비어 있을 수 있습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 이슈 수로 오류 횟수를 셀 수 없음 | 이슈는 이벤트 묶음. 1개 이슈에 이벤트 수천 개 가능 | 오류 횟수는 이벤트 수, 문제 종류는 이슈 수로 따로 셈 |
| 세션 `errors`는 0 또는 1 | SDK가 오류 발생 여부만 표시(LAB 1-2) | 오류 횟수는 이벤트에서, 세션은 비율 분모로만 |
| 11.x는 스팬을 `span` 항목으로 스트리밍(기본 `traceLifecycle: 'stream'`) | 10.x 이전 예제는 `transaction` 이벤트 기준 | 옛 예제의 `beforeSendTransaction`은 기본 설정에서 호출되지 않음(05강) |
| 로그·메트릭은 버퍼에서 늦게 나감 | 기본 5초 주기 또는 크기 기준 | 짧은 스크립트는 `close()`·`flush()` 필수 |
| 메시지 이벤트에도 스택이 붙음 | `attachStacktrace` 기본값 `true`(11.x) | 켜고 끄면 그룹화 결과가 바뀜(04강) |
| 엔벌로프에 넣을 수 있는 항목 조합이 정해져 있음 | 이벤트 하나당 첨부 등 규약 | 직접 엔벌로프를 만들 땐 [항목 규약](https://develop.sentry.dev/sdk/foundations/envelopes/envelope-items/) 확인 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 이슈는 1개인데 "이벤트 500" | 같은 문제가 500번 발생 | 이슈의 이벤트 탭, `event_id` 목록 |
| 로그 탭이 비어 있음 | `enableLogs` 미설정 또는 flush 전 종료 | `Sentry.getClient().getOptions().enableLogs` |
| 오류에 트레이스가 안 붙음 | 스팬 밖에서 capture, 또는 트레이싱 꺼짐 | 이벤트의 `contexts.trace.trace_id` 확인 |
| 릴리스 헬스가 비어 있음 | 서버 SDK에서 세션을 시작하지 않음, `release` 없음 | LAB 1-2처럼 `session` 항목이 나가는지 |

## 확인 문제

1. 이슈 3개, 이벤트 300개, 세션 1,000개(그중 `errors=1`인 세션 40개)입니다. "세션 오류율"은 얼마이고, 이것이 요청 오류율과 같은가요?
2. 스팬 10개가 엔벌로프 하나에 담겨 왔습니다. 요청은 몇 개인가요?
3. 오류 이벤트와 로그 줄을 연결하려면 어떤 값을 써야 하나요?

<details>
<summary>답</summary>

1. 40 / 1,000 = 4%입니다. 세션 하나에 요청이 여러 개일 수 있고 오류 횟수는 세지 않으므로 요청 오류율과 다릅니다. 요청 오류율은 요청 수를 따로 세야 합니다.
2. 알 수 없습니다. 스팬은 작업 구간이며, 루트 스팬(`is_segment: true`, 부모 없음)의 수를 세야 요청 수에 가까워집니다. 샘플링이 있으면 그것도 전체의 일부입니다.
3. `trace_id`입니다. 이벤트는 `contexts.trace.trace_id`, 로그·스팬은 항목 안의 `trace_id`에 있습니다.

</details>
