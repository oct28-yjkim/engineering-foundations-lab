# 03. 전송과 속도 제한 딥다이브 — 보냈는데 왜 안 들어왔나

[← 02 SDK 내부](02-sdk-pipeline.md) · [학습 순서](../learning-path.md) · [다음: 04 그룹화·소스 맵·릴리스 →](04-grouping-sourcemaps-releases.md)

[용어 사전](../glossary.md) · [공식 문서: SDK 속도 제한 규약](https://develop.sentry.dev/sdk/foundations/transport/rate-limiting/) · [공식 문서: 클라이언트 리포트](https://develop.sentry.dev/sdk/telemetry/client-reports/)

앱에 오류가 기록됐는데 서버에 전송 요청이 남지 않았습니다. SDK가 앞선 응답에서 속도 제한을 받으면 제한이 풀릴 때까지 해당 종류의 데이터를 버릴 수 있습니다. 응답 헤더와 클라이언트 리포트를 대조합니다.

이 강의를 마치면:

- 가짜 Relay가 `429`와 `X-Sentry-Rate-Limits`를 돌려줄 때 오류만 막히고 로그는 계속 나가는 것을 확인합니다.
- 응답 네 가지(429+범주, 200+범주, 429만, 503)에서 SDK가 무엇을 막는지 비교합니다.
- `sampleRate: 0.25`로 400개를 잡았을 때 보낸 수 + 버린 수 = 400임을 클라이언트 리포트로 확인합니다.
- 느린 Relay에서 `flush(200)`이 `false`가 되는 것을 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 속도 제한(rate limit) | "오늘은 이 종류 택배 그만" 안내문 | 수집 서버가 일정 시간 특정 종류의 데이터를 더 받지 않도록 정한 제한 |
| 데이터 범주(category) | 택배 종류 | 오류, 로그, 첨부 파일 등 전송 한도를 적용하는 분류. 예를 들어 오류는 `error`, 첨부 파일은 `attachment`입니다. |
| `X-Sentry-Rate-Limits` | 안내문 내용 | `<초>:<범주;범주>:<범위>:<이유>` 형식의 응답 헤더. 200 응답에도 올 수 있음 |
| `Retry-After` | "몇 초 뒤에 다시" | 429인데 위 헤더가 없을 때 쓰는 값. 범주 구분 없이 전체 차단 |
| 클라이언트 리포트 | 반송 장부 | SDK가 버린 개수를 `reason`·`category`·`quantity`로 묶어 나중에 보내는 항목 |
| 샘플링(sampleRate) | 표본 추출 | 오류 이벤트를 이 확률로만 보냄. 0.25면 평균 4개 중 1개 |
| flush | 우체통 비우기 | 대기 중인 전송이 끝날 때까지 기다림. 시간 초과면 `false` |
| 전송 대기열 | 출고 대기 선반 | 동시에 진행 중인 전송 최대 64개(`bufferSize`). 넘치면 버림 |

## 2. 구조

**그림 3-1. 물리 구조: 앱 프로세스의 트랜스포트와 Relay 사이**

```mermaid
flowchart TB
    subgraph APPHOST["앱 호스트"]
        subgraph PROC["Node 프로세스"]
            CLIENT["Sentry 클라이언트<br/>샘플링·훅"]
            TRANS["트랜스포트<br/>전송 대기열 64"]
            LIMITS[("속도 제한 표<br/>범주 → 차단 종료 시각")]
            REPORT[("클라이언트 리포트 집계<br/>reason·category·개수")]
        end
    end
    subgraph SENTRY["Sentry 수집 계층"]
        RELAY["Relay<br/>할당량·남용 검사"]
    end
    CLIENT -->|"엔벌로프"| TRANS
    TRANS -->|"보내기 전 확인"| LIMITS
    TRANS -->|"HTTP POST"| RELAY
    RELAY -->|"200·429 + 헤더"| TRANS
    TRANS -->|"헤더로 갱신"| LIMITS
    CLIENT -.->|"샘플링·훅으로 버린 수"| REPORT
    TRANS -.->|"속도 제한으로 버린 수"| REPORT
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class CLIENT,TRANS proc
    class LIMITS,REPORT store
    class RELAY ext
```

속도 제한 표는 프로세스 메모리에만 있습니다. 프로세스를 다시 시작하면 비워지고, 같은 서버의 다른 프로세스는 각자 따로 배웁니다.

**그림 3-2. 논리 구조: 항목 type → 데이터 범주 → 차단 판단**

```mermaid
flowchart LR
    T1["항목 event"] -->|"범주"| C1["error"]
    T2["항목 span"] -->|"범주"| C2["span"]
    T3["항목 log"] -->|"범주"| C3["log_item"]
    T4["항목 session"] -->|"범주"| C4["session"]
    C1 -->|"조회"| TABLE[("속도 제한 표<br/>error: 60초 뒤<br/>all: 없음")]
    C2 -->|"조회"| TABLE
    C3 -->|"조회"| TABLE
    C4 -->|"조회"| TABLE
    TABLE -->|"차단 중"| DROP["버림 + ratelimit_backoff 기록"]
    TABLE -->|"통과"| SEND["전송"]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class TABLE store
```

| 구성 요소 | 하는 일 | 근거(11.23.0 구현) |
| --- | --- | --- |
| 속도 제한 표 | 범주별 차단 종료 시각 | 새 헤더가 와도 `Math.max`로 더 긴 시각을 유지(짧게 덮어쓰지 않음) |
| `Retry-After` 해석 | 범주 헤더가 없는 429일 때 `all` 범주 차단 | 값이 없으면 기본 60초(`DEFAULT_RETRY_AFTER`) |
| 전송 대기열 | 동시 전송 수 제한 | 기본 64(`bufferSize`), 넘치면 `queue_overflow` |
| 클라이언트 리포트 | 버린 개수 집계 후 다른 엔벌로프와 함께 전송 | `sendClientReports` 기본 `true` |

항목 type과 범주 이름이 다른 경우가 있습니다(로그 항목 `log` → 범주 `log_item`, 체크인 `check_in` → `monitor`). 헤더의 범주 이름은 항목 type이 아니라 범주로 읽어야 합니다.

## 3. 동작 흐름

**그림 3-3. 동작 흐름: 429로 오류 범주가 막힌 뒤**

```mermaid
sequenceDiagram
    autonumber
    participant A as 앱
    participant T as 트랜스포트
    participant R as Relay
    A->>T: 오류 1 (엔벌로프 [event])
    T->>R: POST
    R-->>T: 429, X-Sentry-Rate-Limits: 60:error:organization
    T->>T: 표에 error = 지금+60초 기록
    A->>T: 오류 2~6
    T->>T: error 차단 중이라 보내지 않음, ratelimit_backoff 5건 기록
    A->>T: 로그 1줄 (범주 log_item)
    T->>R: POST [log]
    R-->>T: 200
    T->>R: POST [client_report] (다음 기회에)
    Note over T,R: 오류 2~6은 서버에 도착하지 않음. 클라이언트 리포트가 유일한 흔적
```

1. 첫 오류는 정상적으로 나가지만 Relay가 429와 범주 헤더로 응답합니다.
2. 트랜스포트는 `error` 범주를 60초 동안 막습니다. 이 사이의 오류는 HTTP 요청조차 만들지 않습니다.
3. 다른 범주(로그·스팬)는 막히지 않습니다.
4. 버린 개수는 클라이언트 리포트로 모였다가 다음 전송 기회에 나갑니다. 범주 구분 없는 전체 차단(`all`)이면 리포트도 차단 시간 동안 나가지 못합니다(LAB 3-2).

## 4. 기능 한눈에

| 하고 싶은 일 | 방법 | 결과 확인 |
| --- | --- | --- |
| 오류 일부만 보내기 | `sampleRate: 0.25` | 클라이언트 리포트 `reason=sample_rate` |
| 특정 오류 버리기 | `ignoreErrors`, `beforeSend` → `null` | `reason=event_processor`·`before_send` |
| 끝나기 전에 다 보내기 | `await Sentry.flush(ms)` / `close(ms)` | 반환값 `true`면 대기열이 빔 |
| 전송 동시성 조절 | `transportOptions: { bufferSize }` | 넘치면 `reason=queue_overflow` |
| 버린 통계 끄기 | `sendClientReports: false` | 서버 사용량 통계에서 "클라이언트가 버림"이 사라짐 |
| 오프라인 보관 후 재전송 | `makeOfflineTransport` 감싸기 | 기본 Node 트랜스포트에는 재시도 저장이 없음 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　전송 제한과 재시도 시각 → 보낸 건수와 누락 사유

1. **Skydive에 요청** “이 실습에서 ‘전송 제한과 재시도 시각’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 준비 절차를 확인하고 첫 명령 묶음만 직접 실행하세요. 다음 단계의 조건을 적용하기 전에 기준값을 적어 두세요. 첫 실습은 ‘LAB 3-1. 429가 오류만 막고 로그는 통과시킨다’입니다.
3. **결과 확인** **보낸 건수와 누락 사유**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 첫 응답이 200 OK에 X-Sentry-Rate-Limits: 30:error:key였습니다. 이어지는 20초 동안의 오류는 어떻게 되나요?

실행기 계획 · 출력 대조 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 3-1. 429가 오류만 막고 로그는 통과시킨다

```bash
source observability/sentry/labs/env.sh
lab_up > /dev/null && cd "$SENTRY_SDK_DIR"
cat > ratelimit.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { startRelay, countBy } from './kit.mjs';

// 첫 요청에만 429 + error 범주 60초 차단, 이후는 200
const relay = await startRelay(n => n === 1
  ? { status: 429, headers: { 'X-Sentry-Rate-Limits': '60:error:organization:usage_exceeded' } }
  : { status: 200 });
Sentry.init({ dsn: relay.dsn, defaultIntegrations: false, skipOpenTelemetrySetup: true, enableLogs: true });

Sentry.captureException(new Error('first'));
await Sentry.flush(2000);
for (let i = 0; i < 5; i++) Sentry.captureException(new Error('more ' + i));
Sentry.logger.info('로그는 다른 범주');
await Sentry.close(2000);
await relay.close();

relay.requests.forEach((r, i) => {
  const items = r.envelope[1];
  console.log(`요청 ${i + 1}:`, items.map(([h]) => h.type).join(','));
  for (const [h, p] of items) if (h.type === 'client_report') console.log('  버림:', JSON.stringify(p.discarded_events));
});
EOF
node ratelimit.mjs
```

<!-- lab: expect -->
```text
요청 1: event
요청 2: log
요청 3: client_report
  버림: [{"reason":"ratelimit_backoff","category":"error","quantity":5}]
```

오류 6개를 잡았지만 서버에 도착한 오류는 1개뿐이고, 나머지 5개는 클라이언트 리포트의 숫자로만 남았습니다. 서버 쪽 사용량 통계에서 "속도 제한"으로 보이는 숫자가 이것입니다.

### LAB 3-2. 응답 종류별로 무엇이 막히나

같은 시나리오(오류 1 → 응답 → 오류 3 + 로그 1)를 첫 응답만 바꿔 네 번 실행합니다.

```bash
cat > responses.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { startRelay } from './kit.mjs';

const first = JSON.parse(process.argv[2]);
const relay = await startRelay(n => (n === 1 ? first : { status: 200 }));
Sentry.init({ dsn: relay.dsn, defaultIntegrations: false, skipOpenTelemetrySetup: true, enableLogs: true });
Sentry.captureException(new Error('first'));
await Sentry.flush(2000);
for (let i = 0; i < 3; i++) Sentry.captureException(new Error('more ' + i));
Sentry.logger.info('log');
await Sentry.close(2000);
await relay.close();
const show = ([h, p]) => (h.type === 'client_report'
  ? 'report(' + p.discarded_events.map(d => `${d.category} ${d.quantity}`).join('+') + ')' : h.type);
console.log(process.argv[3].padEnd(16), '→', relay.requests.map(r => r.envelope[1].map(show).join('+')).join(' | '));
EOF
node responses.mjs '{"status":429,"headers":{"X-Sentry-Rate-Limits":"60:error:project"}}' "429+범주헤더"
node responses.mjs '{"status":200,"headers":{"X-Sentry-Rate-Limits":"60:error:project"}}' "200+범주헤더"
node responses.mjs '{"status":429,"headers":{"Retry-After":"60"}}' "429+Retry-After"
node responses.mjs '{"status":503}' "503"
```

<!-- lab: expect -->
```text
429+범주헤더         → event | log | report(error 3)
200+범주헤더         → event | log | report(error 3)
429+Retry-After  → event
503              → event | event | event | event | log
```

| 첫 응답 | SDK 해석 | 결과 |
| --- | --- | --- |
| 429 + 범주 헤더 | `error`만 60초 차단 | 오류 3개는 버리고(리포트), 로그는 전송 |
| 200 + 범주 헤더 | 받기는 했지만 앞으로 `error` 차단 | 429와 똑같이 동작. "200이니 문제없음"이 아님 |
| 429 + Retry-After만 | 범주 없음 → `all` 차단 | 오류·로그·클라이언트 리포트까지 전부 안 나감 |
| 503 | 속도 제한 아님 | 첫 오류는 그대로 사라지고(재시도 없음), 이후는 정상 전송 |

마지막 줄이 중요합니다. 기본 Node 트랜스포트는 5xx를 다시 보내지 않으므로, Relay가 잠깐 죽어 있던 동안의 오류는 서버에도 클라이언트 리포트에도 남지 않습니다. 이런 공백은 앱 쪽 독립 지표(요청 수·오류 수 카운터)로만 찾을 수 있습니다(07강).

### LAB 3-3. sampleRate 0.25로 400개를 잡으면

```bash
cat > sample.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { memoryTransport, itemsOf } from './kit.mjs';

const envelopes = [];
Sentry.init({ dsn: 'https://lab@127.0.0.1/1', defaultIntegrations: false, skipOpenTelemetrySetup: true,
  transport: memoryTransport(envelopes), sampleRate: 0.25 });
for (let i = 0; i < 400; i++) Sentry.captureException(new Error('e' + i));
await Sentry.close(2000);

const items = itemsOf(envelopes);
const sent = items.filter(([h]) => h.type === 'event').length;
const discarded = items.filter(([h]) => h.type === 'client_report').flatMap(([, p]) => p.discarded_events);
const dropped = discarded.reduce((n, d) => n + d.quantity, 0);
console.log('보낸 수 + 버린 수 =', sent + dropped);
console.log('보낸 수가 60~140 사이(기대값 100):', sent >= 60 && sent <= 140);
console.log('버린 이유·범주:', [...new Set(discarded.map(d => `${d.reason}/${d.category}`))].join(', '));
EOF
node sample.mjs
```

<!-- lab: expect -->
```text
보낸 수 + 버린 수 = 400
보낸 수가 60~140 사이(기대값 100): true
버린 이유·범주: sample_rate/error
```

보낸 수는 실행마다 달라집니다(평균 100, 표준편차 약 8.7). 서버의 사용량 통계는 클라이언트 리포트 덕분에 "받은 100 + 버린 300"으로 원래 400을 복원할 수 있지만, **버린 300개가 어떤 오류였는지는 알 수 없습니다**. 드문 오류일수록 샘플링으로 통째로 빠질 확률이 큽니다.

### LAB 3-4. flush 시간 초과

가짜 Relay가 1.5초 늦게 응답하게 하고 `flush`의 반환값을 봅니다.

```bash
cat > flush.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { startRelay } from './kit.mjs';

const relay = await startRelay(() => ({ status: 200, delayMs: 1500 }));
Sentry.init({ dsn: relay.dsn, defaultIntegrations: false, skipOpenTelemetrySetup: true });
Sentry.captureException(new Error('slow'));
console.log('flush(200ms) =', await Sentry.flush(200));
console.log('flush(3000ms) =', await Sentry.flush(3000));
await Sentry.close();
await relay.close();
console.log('Relay가 받은 요청 수:', relay.requests.length);
EOF
node flush.mjs
```

<!-- lab: expect -->
```text
flush(200ms) = false
flush(3000ms) = true
Relay가 받은 요청 수: 1
```

`false`는 "아직 끝나지 않았다"이지 "실패했다"가 아닙니다. 서버리스 함수처럼 곧 얼어붙는 환경에서 `false`를 무시하고 끝내면 그 이벤트는 사라집니다. 반대로 `true`도 "Relay가 응답했다"까지일 뿐 저장 완료가 아닙니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 속도 제한 중 데이터는 보관하지 않고 버림 | 기본 트랜스포트에 저장소 없음 | 꼭 필요하면 `makeOfflineTransport`, 아니면 리포트로 손실량만 추적 |
| 5xx·연결 실패는 재시도하지 않음(기본 Node 트랜스포트) | LAB 3-2의 503 결과 | 앱 쪽 독립 카운터로 공백 감지 |
| 200 응답도 차단을 걸 수 있음 | 규약상 `X-Sentry-Rate-Limits`는 어떤 응답에도 올 수 있음 | 상태 코드만 보고 "정상"이라 판단하지 않기 |
| 범주 없는 429는 전부 막음(기본 60초) | `Retry-After`만 있거나 아무 헤더가 없으면 `all` | 할당량 소진 경보를 별도로 받기 |
| 클라이언트 리포트도 잃어버릴 수 있음 | 리포트 자체가 같은 경로로 전송됨 | 리포트를 완전한 회계 장부로 쓰지 않기 |
| 샘플링으로 버린 내용은 복원 불가 | 개수만 남음 | 드문 오류는 `beforeSend`에서 샘플링 예외로 처리 |
| 차단 표는 프로세스마다 따로 | 메모리에만 있음 | 인스턴스가 많으면 Relay 쪽 거부 수가 더 큼을 감안 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 특정 시각 이후 오류가 끊김, 로그는 계속 | `error` 범주 속도 제한 | 사용량 통계의 "속도 제한", 또는 LAB 3-1처럼 리포트의 `ratelimit_backoff` |
| 모든 신호가 같이 끊김 | 범주 없는 429(`all`) | 응답 헤더 확인: `curl -si`로 Relay 응답 보기 |
| 서버 수가 앱 로그보다 적고 리포트에도 없음 | 5xx·네트워크 오류로 유실 | 앱 쪽 오류 카운터와 시간대별 비교 |
| 서버리스에서 오류가 가끔 없음 | `flush` 시간 초과 | 핸들러 끝에서 `console.log(await Sentry.flush(2000))` |
| 이벤트 수가 정확히 1/4 정도 | `sampleRate` 설정 | `Sentry.getClient().getOptions().sampleRate` |

## 확인 문제

1. 첫 응답이 `200 OK`에 `X-Sentry-Rate-Limits: 30:error:key`였습니다. 이어지는 20초 동안의 오류는 어떻게 되나요?
2. 이미 `error`가 60초 차단 중일 때 `10:error:project` 헤더가 오면 차단은 언제 풀리나요?
3. `sampleRate: 0.1`이고 서버에 오류 50개가 보입니다. 클라이언트 리포트 없이 원래 개수를 말할 수 있나요?

<details>
<summary>답</summary>

1. 보내지 않고 버리며, 클라이언트 리포트에 `ratelimit_backoff`로 기록됩니다. 응답이 200이어도 차단 헤더는 적용됩니다.
2. 원래의 60초 뒤입니다. SDK는 범주마다 더 늦은 종료 시각을 유지합니다(`Math.max`).
3. 대략 500개라고 추정만 할 수 있습니다. 클라이언트 리포트의 `sample_rate` 개수가 있어야 실제로 버린 수를 알 수 있고, 그것도 리포트 전송이 성공했을 때만입니다.

</details>
