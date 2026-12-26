# 07. 운영·개인정보 딥다이브 — 무엇이 새 나가고, 무엇이 조용히 사라지나

[← 06 서버 파이프라인](06-ingestion-pipeline.md) · [학습 순서](../learning-path.md) · [다음: 운영 실습 →](../operations.md)

[용어 사전](../glossary.md) · [공식 문서: 필터링](https://docs.sentry.io/platforms/javascript/configuration/filtering/) · [공식 문서: self-hosted 백업](https://develop.sentry.dev/self-hosted/backup/) · [공식 문서: 리플레이 개인정보](https://docs.sentry.io/platforms/javascript/session-replay/privacy/)

오류 메시지에서 이메일 주소를 지워도 로그나 첨부 파일에는 그대로 남을 수 있습니다. 가짜 식별값으로 각 전송 경로를 점검하고, 오류 기록 자체가 누락되는 경우는 앱에서 따로 센 건수와 대조합니다.

이 강의를 마치면:

- 같은 합성 카드 번호를 오류·브레드크럼·로그·스팬·메트릭·첨부에 넣고, `beforeSend`만 있을 때와 모든 훅이 있을 때 어디로 새는지 확인합니다.
- `beforeSend`가 표식을 남기는 결함을 진단하고 정상으로 되돌립니다.
- Relay가 일부 요청에 503을 돌려줄 때, 앱 카운터와 Relay 수신 수를 비교해 클라이언트 리포트에도 없는 손실을 찾습니다.
- DSN·인증 토큰·관리자 자격 증명의 권한 차이를 표로 정리합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| PII | 신상 정보 | 이름, 이메일 주소, IP 주소처럼 개인을 식별할 수 있는 정보 |
| 스크러빙(scrubbing) | 서류의 개인정보 먹칠 | 앱이 보내기 전이나 서버가 받은 뒤 기록에서 민감한 값을 지우는 작업 |
| 카나리(canary) | 시험용 표식 | 실제 개인정보 대신 넣어 두고 전송 기록에서 찾아보는 테스트 값. 예를 들어 `CANARY_CARD_4111`을 사용합니다. |
| `sendDefaultPii` | 신상 자동 첨부 스위치 | IP·쿠키·요청 본문 등을 자동으로 붙일지. 기본 `false` |
| 서버 측 데이터 스크러버 | 물류 센터의 먹칠 담당 | Relay가 비밀번호·카드 번호 같은 패턴을 지우는 프로젝트 설정 |
| 인증 토큰(auth token) | 관리실 열쇠 | API로 프로젝트를 읽고 바꾸는 권한. 소스 맵 업로드에도 씀. 비밀 |
| 독립 카운터 | 별도 출입 명부 | Sentry와 다른 경로(Prometheus 등)로 센 요청·오류 수. 손실을 찾는 기준 |
| RPO / RTO | 잃어도 되는 시간 / 복구에 걸리는 시간 | 마지막 백업 시점까지의 데이터 손실 허용치 / 서비스 재개까지 시간 |

## 2. 구조

**그림 7-1. 물리 구조: 데이터 유출 지점과 독립 감시 경로**

```mermaid
flowchart TB
    subgraph APPHOST["앱 호스트"]
        APP["앱 + SDK<br/>신호별 훅"]
        CNT["독립 카운터<br/>/metrics"]
    end
    subgraph SHOST["Sentry 호스트"]
        RELAY["relay<br/>서버 측 스크러버"]
        STORE[("postgres · clickhouse · seaweedfs<br/>볼륨")]
    end
    subgraph MON["감시 호스트"]
        PROM["Prometheus 등<br/>요청·오류 수"]
    end
    BK[("백업 저장소<br/>같은 시점의 볼륨 사본")]
    APP -->|"엔벌로프(스크러빙 후)"| RELAY
    RELAY -->|"저장"| STORE
    PROM -->|"수집"| CNT
    STORE -.->|"정지 후 사본"| BK
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class APP,RELAY proc
    class STORE,BK store
    class CNT,PROM ctrl
```

개인정보는 앱 호스트를 떠나기 전에 지우는 것이 원칙입니다. 서버 측 스크러버는 받은 뒤에 지우므로 네트워크와 Relay까지는 원문이 갑니다. 감시 경로는 Sentry와 다른 호스트·다른 저장소를 써야 Sentry가 멈췄을 때도 동작합니다.

**그림 7-2. 논리 구조: 신호별 스크러빙 훅**

```mermaid
flowchart LR
    DATA["카드 번호 같은 민감 값"] -->|"오류 메시지·extra·브레드크럼"| BS["beforeSend"]
    DATA -->|"로그 본문·속성"| BL["beforeSendLog"]
    DATA -->|"스팬 속성"| BP["beforeSendSpan"]
    DATA -->|"메트릭 속성"| BM["beforeSendMetric"]
    DATA -->|"첨부 파일 내용"| BA["beforeSend의<br/>hint.attachments"]
    DATA -->|"브레드크럼 기록 시점"| BB["beforeBreadcrumb"]
    BS -->|"통과"| OUT["엔벌로프"]
    BL -->|"통과"| OUT
    BP -->|"통과"| OUT
    BM -->|"통과"| OUT
    BA -->|"통과"| OUT
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class BS,BL,BP,BM,BA,BB ctrl
```

| 구성 요소 | 보호 범위 | 못 보호하는 것 |
| --- | --- | --- |
| `beforeSend` | 오류·메시지 이벤트 JSON(브레드크럼 포함) | 로그·스팬·메트릭·첨부 내용 |
| `beforeSendLog` / `beforeSendMetric` | 로그 / 메트릭(`null`이면 버림) | 다른 신호 |
| `beforeSendSpan` | 스팬 속성 수정(버리기 불가) | 스팬 제외는 `ignoreSpans` |
| `hint.attachments` | `beforeSend` 안에서 첨부 내용 수정·제거 | 이벤트 없는 첨부 경로 |
| 서버 측 스크러버 | 알려진 패턴(비밀번호·카드 등) | SDK→Relay 구간의 원문, 패턴에 없는 값 |
| 리플레이 마스킹 | 화면 텍스트·입력 기본 가림 | 설정에서 해제한 요소, 네트워크 본문 수집 옵션 |

## 3. 동작 흐름

**그림 7-3. 동작 흐름: 숨은 손실을 독립 카운터로 찾기**

```mermaid
sequenceDiagram
    autonumber
    participant A as 앱
    participant M as 독립 카운터
    participant S as SDK
    participant R as Relay
    A->>M: errors_total += 1 (항상)
    A->>S: captureException
    S->>R: POST 엔벌로프
    alt 200
        R-->>S: 받음
    else 503 (잠깐 장애)
        R-->>S: 실패, SDK는 재시도 안 함, 리포트에도 안 남음
    end
    Note over M,R: 비교: 카운터 20 vs Relay 수신 15 → 5건 유실
    M->>M: 경보 "Sentry 수신률 < 99%"
```

1. 앱은 오류마다 Sentry와 무관한 카운터를 올립니다. 이 카운터가 "실제로 일어난 일"의 기준입니다.
2. SDK 전송이 5xx로 실패하면 그 이벤트는 사라지고, 속도 제한이 아니므로 클라이언트 리포트에도 남지 않습니다(03강 LAB 3-2).
3. 카운터와 Sentry의 수신 수(사용량 통계·프로젝트 통계)를 시간대별로 비교하면 차이로 손실을 찾습니다.
4. 같은 방법으로 소비자 정지(06강)도 찾습니다. Sentry의 화면만으로는 "안 일어났다"와 "못 받았다"를 구별할 수 없습니다.

## 4. 기능 한눈에

| 운영 작업 | 방법 | 주의 |
| --- | --- | --- |
| SDK에서 지우기 | 신호별 훅(그림 7-2) | 훅 하나만 설정하고 끝내지 않기 |
| 자동 PII 끄기 | `sendDefaultPii: false`(기본) | 켜면 IP·쿠키·요청 본문이 붙을 수 있음 |
| 서버에서 한 번 더 | 프로젝트 설정의 데이터 스크러버·민감 필드 | SDK 스크러빙을 대신하지 못함 |
| 권한 분리 | DSN은 앱에, 인증 토큰은 CI 비밀 저장소에만 | 인증 토큰을 번들·리포지토리에 넣지 않기 |
| 수집 공백 감시 | 독립 카운터 vs Sentry 수신 수 | 감시도 Sentry로 하면 같이 멈춤 |
| self-hosted 백업 | 쓰기 멈춤 → 볼륨 사본(postgres·clickhouse·seaweedfs·data) → 재개 | `sentry export`(JSON)는 설정·사용자 일부만 |
| 업그레이드 | 백업 후 새 태그로 `./install.sh` | 스키마 마이그레이션 뒤 이미지만 되돌리기는 안 됨 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　개인정보 필터 설정 → 전송 직전 제거된 필드와 남은 진단 정보

1. **Skydive에 요청** “이 실습에서 ‘개인정보 필터 설정’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 준비 절차를 확인하고 첫 명령 묶음만 직접 실행하세요. 다음 단계의 조건을 적용하기 전에 기준값을 적어 두세요. 첫 실습은 ‘LAB 7-1. 같은 카드 번호, 여섯 갈래의 유출’입니다.
3. **결과 확인** **전송 직전 제거된 필드와 남은 진단 정보**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** 로그에 이메일이 남았습니다. beforeSend에 이메일 삭제 코드가 있는데 왜 그럴까요?

실행기 계획 · 출력 대조 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 7-1. 같은 카드 번호, 여섯 갈래의 유출

```bash
source observability/sentry/labs/env.sh
lab_up > /dev/null && cd "$SENTRY_SDK_DIR"
cat > pii.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { memoryTransport, itemsOf } from './kit.mjs';

const CANARY = 'CANARY_CARD_4111';                 // 가짜 카드 번호 표식
const scrub = v => JSON.parse(JSON.stringify(v).replaceAll(CANARY, '[삭제]'));
const mode = process.argv[2];                       // event-only | all
const envelopes = [];
Sentry.init({
  dsn: 'https://lab@127.0.0.1/1', defaultIntegrations: false, skipOpenTelemetrySetup: true,
  transport: memoryTransport(envelopes), enableLogs: true, tracesSampleRate: 1,
  beforeSend: (event, hint) => {
    if (mode === 'all') for (const a of hint.attachments ?? []) a.data = String(a.data).replaceAll(CANARY, '[삭제]');
    return scrub(event);
  },
  ...(mode === 'all' && { beforeSendLog: scrub, beforeSendSpan: scrub, beforeSendMetric: scrub }),
});
Sentry.startSpan({ name: 'checkout', attributes: { card: CANARY } }, () => {
  Sentry.addBreadcrumb({ message: `card=${CANARY}` });
  Sentry.logger.info(`charge card ${CANARY}`);
  Sentry.metrics.count('charge', 1, { attributes: { card: CANARY } });
  Sentry.withScope(scope => {
    scope.addAttachment({ filename: 'request.txt', data: `card=${CANARY}` });
    Sentry.captureException(new Error(`declined ${CANARY}`));
  });
});
await Sentry.close(2000);

const text = p => (typeof p === 'string' || p instanceof Uint8Array ? Buffer.from(p).toString() : JSON.stringify(p));
const result = itemsOf(envelopes).map(([h, p]) => `${h.type}=${text(p).includes(CANARY) ? '누출' : '없음'}`);
console.log(mode.padEnd(10), result.sort().join(' '));
EOF
node pii.mjs event-only
node pii.mjs all
```

<!-- lab: expect -->
```text
event-only attachment=누출 event=없음 log=누출 span=누출 trace_metric=누출
all        attachment=없음 event=없음 log=없음 span=없음 trace_metric=없음
```

`beforeSend`만 있으면 오류 이벤트(브레드크럼 포함)는 깨끗하지만 첨부·로그·스팬·메트릭 네 갈래로 카드 번호가 나갑니다. 10.x 이전 예제의 `beforeSendTransaction`은 11.x 기본값에서 호출되지 않으므로(05강) 스팬 쪽은 `beforeSendSpan`이어야 합니다. 이 LAB의 문자열 치환은 알려진 표식 하나만 지우는 시연이며, 실제 스크러버는 필드 이름·패턴·인코딩(URL 인코딩, JSON 이스케이프)을 함께 다뤄야 합니다.

### LAB 7-2. 스크러빙 결함 진단과 회복

[sdk-memory.mjs](../labs/sdk-memory.mjs)의 `--keep-marker`는 `beforeSend`가 표식을 그대로 두는 결함을 흉내 냅니다.

<!-- lab: expect-fail -->
```bash
node sdk-memory.mjs --keep-marker
```

<!-- lab: expect -->
```text
{
  "status": "SDK_MEMORY_FAIL",
  "sdk": "11.23.0",
  "events": 2,
  "checks": {
    "flushed": true,
    "countOK": true,
    "idsOK": true,
    "scopesOK": true,
    "scrubbed": false
  },
  "serverIngestionVerified": false
}
```

이벤트 2개는 정상으로 만들어지고 전송됐지만(`countOK`, `flushed`), `scrubbed: false`이고 종료 코드는 1입니다. "이벤트가 안 왔다"가 아니라 "왔는데 표식이 남았다"입니다. 원인을 고친 뒤(인자 없이 실행) 같은 입력으로 돌아왔는지 확인합니다.

```bash
node sdk-memory.mjs | grep -E '"status"|"scrubbed"'
```

<!-- lab: expect -->
```text
  "status": "SDK_MEMORY_PASS",
    "scrubbed": true
```

### LAB 7-3. 클라이언트 리포트에도 없는 손실을 찾기

가짜 Relay가 다섯 번째마다 503을 돌려줍니다. 앱은 오류마다 독립 카운터를 올립니다.

```bash
cat > gap.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { startRelay } from './kit.mjs';

const relay = await startRelay(n => (n % 5 === 0 ? { status: 503 } : { status: 200 }));
Sentry.init({ dsn: relay.dsn, defaultIntegrations: false, skipOpenTelemetrySetup: true });
let errorsTotal = 0;                                 // 독립 카운터 (실제로는 Prometheus 등)
for (let i = 0; i < 20; i++) {
  errorsTotal += 1;
  Sentry.captureException(new Error('order failed ' + i));
  await Sentry.flush(1000);                          // 요청 순서를 고정하려고 하나씩 보냄
}
await Sentry.close(2000);
await relay.close();

const accepted = relay.requests.filter((r, i) => (i + 1) % 5 !== 0)
  .flatMap(r => r.envelope[1]).filter(([h]) => h.type === 'event').length;
const reported = relay.requests.flatMap(r => r.envelope[1]).filter(([h]) => h.type === 'client_report').length;
console.log(`앱 카운터 ${errorsTotal} / Relay가 200으로 받은 오류 ${accepted} / 클라이언트 리포트 ${reported}건`);
console.log(`수신률 ${(100 * accepted / errorsTotal).toFixed(0)}% → 유실 ${errorsTotal - accepted}건은 카운터 비교로만 보임`);
EOF
node gap.mjs
```

<!-- lab: expect -->
```text
앱 카운터 20 / Relay가 200으로 받은 오류 16 / 클라이언트 리포트 0건
수신률 80% → 유실 4건은 카운터 비교로만 보임
```

503으로 실패한 4건은 SDK가 다시 보내지 않고, 속도 제한이 아니라서 클라이언트 리포트도 없습니다. 운영에서는 "독립 카운터 대비 Sentry 수신률"을 경보로 둡니다. 예를 들어 5분 창에서 99% 미만이면 Sentry 쪽 장애나 네트워크 문제를 의심합니다.

### LAB 7-4. 자격 증명별 권한 정리

아래 표를 자기 환경에 맞춰 채우고, 각 값이 실제로 어디에 저장돼 있는지 확인합니다.

**어디에 쓰고 무엇을 허용하나**

| 자격 증명 | 들어가는 곳 | 할 수 있는 일 |
| --- | --- | --- |
| DSN(공개 키) | 앱 설정, 브라우저 번들 | 해당 프로젝트로 이벤트 **보내기**만 |
| 조직 인증 토큰 | CI 비밀 저장소 | 소스 맵 업로드, 릴리스 생성(범위에 따라) |
| 사용자 인증 토큰 | 개인 도구 | 그 사용자 권한의 API 전부 |
| self-hosted 시스템 비밀 키 | `sentry/config.yml`의 `system.secret-key` | 세션·서명 |
| Relay 자격 증명 | `relay/credentials.json` | Relay가 web에 자신을 인증 |

**노출 시 영향과 보관 방법**

| 자격 증명 | 새면 생기는 일 | 보관 |
| --- | --- | --- |
| DSN(공개 키) | 가짜 이벤트·할당량 소모(읽기 불가) | 공개 전제. 남용 시 키 교체·속도 제한 |
| 조직 인증 토큰 | 아티팩트 위조·읽기 | CI 비밀, 최소 범위, 만료 |
| 사용자 인증 토큰 | 데이터 열람·설정 변경 | 개인 보관, 자주 교체 |
| self-hosted 시스템 비밀 키 | 세션 위조 | 서버 파일, 백업에 포함하되 암호화 |
| Relay 자격 증명 | 가짜 Relay 등록 | 서버 파일 |

앱 안의 `tenant_id` 태그는 권한 경계가 아닙니다. 같은 프로젝트를 볼 수 있는 사람은 모든 테넌트의 이벤트를 봅니다. 테넌트별로 숨겨야 하면 프로젝트를 나누고 팀 권한으로 막습니다.

실제 키 값을 읽지 않고 배포 설정의 변수 이름만 검사합니다. 브라우저에 공개할 변수 목록에 CI용 이름을 잘못 추가한 상황입니다.

```bash
node <<'JS'
const allowed = new Set(['SENTRY_DSN', 'SENTRY_RELEASE']);
for (const names of [['SENTRY_DSN', 'SENTRY_AUTH_TOKEN'], ['SENTRY_DSN', 'SENTRY_RELEASE']]) {
  const unexpected = names.filter(n => !allowed.has(n));
  console.log(unexpected.length ? 'exclude ' + unexpected.join(',') : 'OK');
}
JS
```

<!-- lab: expect match=exact -->
```text
exclude SENTRY_AUTH_TOKEN
OK
```

두 번째 목록처럼 공개 항목만 남기고, CI에서 사용하는 인증 토큰은 빌드 실행 환경에만 전달합니다. 이 예시는 변수 이름의 허용 목록만 검사하므로 빌드 결과물의 공개 범위도 별도로 확인합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| `beforeSend`는 오류 이벤트만 | 신호마다 처리 경로가 다름(LAB 7-1) | 신호별 훅 전부 + 첨부는 `hint.attachments` |
| `beforeSendSpan`은 스팬을 버리지 못함 | 반환 타입이 스팬 | 버리기는 `ignoreSpans` |
| 서버 측 스크러버는 받은 뒤에 동작 | SDK→Relay 구간에는 원문 | 금지 데이터는 SDK에서 지우기 |
| 해시는 익명화가 아님 | 값의 종류가 적으면 사전 대입으로 되돌림 | 꼭 필요할 때만, 솔트와 함께 |
| 5xx·소비자 손실은 Sentry 안에서 안 보임 | 클라이언트 리포트는 SDK가 버린 것만(LAB 7-3) | 독립 카운터와 수신률 경보 |
| `sentry export` JSON은 전체 백업이 아님 | 설정·사용자 등 일부만([공식 백업 문서](https://develop.sentry.dev/self-hosted/backup/)) | 볼륨 단위 사본을 같은 시점에 |
| 볼륨을 따로따로 복사하면 서로 어긋남 | PostgreSQL(이슈)과 ClickHouse(이벤트)·SeaweedFS(원문)가 다른 시점 | 쓰기를 멈추고 함께 복사, 복원은 격리 환경에서 먼저 시험 |
| 업그레이드 되돌리기 어려움 | 스키마 마이그레이션이 함께 실행됨 | 업그레이드 직전 백업, 복원으로 되돌림 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 로그·트레이스 화면에 개인정보 | `beforeSend`만 설정 | LAB 7-1처럼 카나리를 넣고 항목별 검사 |
| 스팬 개인정보 삭제가 안 먹음 | 스트리밍 모드에서 `beforeSendTransaction` | SDK 시작 경고 `beforeSendTransaction ... are ignored` 확인 |
| 첨부에 원문이 남음 | 이벤트 JSON만 치환 | `hint.attachments`에서 처리했는지 |
| Sentry 오류 수가 평소보다 갑자기 적음 | 실제 감소가 아니라 수집 손실일 수 있음 | 독립 카운터와 같은 시간대 비교 |
| 복원 후 이슈는 있는데 이벤트가 없음 | 볼륨 사본 시점 불일치 | 각 볼륨 사본의 시각 기록 비교 |

## 확인 문제

1. 로그에 이메일이 남았습니다. `beforeSend`에 이메일 삭제 코드가 있는데 왜 그럴까요?
2. 어제 14시~15시 Sentry 오류 수가 평소의 절반이었습니다. "오류가 줄었다"고 결론 내리기 전에 무엇을 확인하나요?
3. self-hosted를 복구 시험할 때 PostgreSQL만 복원하면 어떤 화면이 나올 수 있나요?

<details>
<summary>답</summary>

1. 로그는 `beforeSend`를 거치지 않습니다. `beforeSendLog`에서 지워야 합니다.
2. 같은 시간대의 독립 카운터(요청·오류 수)와 비교합니다. 카운터는 그대로인데 Sentry만 줄었다면 5xx 유실·속도 제한·소비자 정지를 의심하고, 클라이언트 리포트와 소비자 랙을 봅니다.
3. 이슈 목록은 보이지만 이벤트 상세(원문은 SeaweedFS)나 검색·그래프(ClickHouse)가 비어 있거나 어긋난 화면이 나올 수 있습니다.

</details>
