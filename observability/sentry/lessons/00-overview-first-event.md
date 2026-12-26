# 00. Sentry 개요 딥다이브 — 오류 하나가 화면에 뜨기까지

[학습 순서](../learning-path.md) · [다음: 01 데이터 모델 →](01-data-model.md)

결제 버튼을 누르자 ‘결제 실패’라는 오류가 났습니다. 앱은 오류를 기록하면서 긴 번호까지 돌려줬는데, 정작 개발자가 보고 있는 Sentry 화면에서는 그 번호를 찾을 수 없습니다. 번호를 받았으면 접수가 끝난 걸까요?

이 번호는 앱 안에서 오류를 수집하는 라이브러리인 **SDK**가 붙입니다. 번호가 생긴 뒤에도 기록을 전송하고, 서버가 받아서 저장하고, 비슷한 오류끼리 묶어 화면에 보여 주는 일이 남아 있습니다. 한 번에 전부 확인하려고 하면 어디에서 기록이 사라졌는지 알기 어렵습니다.

그래서 첫 실습에서는 Sentry 계정을 만들 필요가 없습니다. 먼저 앱이 보내려는 내용을 메모리에 담아 봅니다. 그다음 내 컴퓨터에 작은 수신 서버를 띄우고 ‘결제 실패’ 오류를 보내 봅니다. 이번에는 **받은 쪽에서도 같은 번호가 보이는지** 확인할 차례입니다.

[용어 사전](../glossary.md) · [공식 문서: 아키텍처 개요](https://develop.sentry.dev/application-architecture/overview/) · [공식 문서: Node SDK 옵션](https://docs.sentry.io/platforms/javascript/guides/node/configuration/options/)

이 강의를 마치면:

- SDK, Relay, 처리 소비자, 저장소, 웹 UI가 각각 하는 일을 한 줄씩 말합니다.
- DSN이 "어느 서버의 어느 프로젝트로 보낼지"를 정하는 주소라는 것을 요청 URL로 확인합니다.
- 가짜 Relay(127.0.0.1)로 SDK가 보내는 HTTP 요청 한 건을 직접 받아 내용을 읽습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| SDK | 현장 기록원 | 앱에 추가해 오류가 발생한 시점과 관련 정보를 기록하고 Sentry로 보내는 라이브러리. 이 실습에서는 `@sentry/node`를 씁니다. |
| DSN | 택배 송장 주소 | `https://<공개 키>@<호스트>/<프로젝트 ID>`. 어디로 보낼지와 어느 프로젝트인지를 담음. 관리 권한은 없음 |
| 이벤트(event) | 사건 기록지 한 장 | 오류 한 번, 메시지 한 번을 구조화한 JSON. 고유 `event_id`를 가짐 |
| 이슈(issue) | 같은 사건끼리 묶은 서류철 | 서버가 비슷한 이벤트를 묶은 그룹. 화면에서 보는 목록의 한 줄 |
| 엔벌로프(envelope) | 택배 상자 | 헤더 한 줄 + 항목(item) 여러 개를 줄바꿈으로 이은 전송 형식. 이벤트·로그·스팬·첨부를 담음 |
| Relay | 물류 센터 입구 | 엔벌로프를 받아 DSN·프로젝트 확인, 정규화, 속도 제한을 한 뒤 Kafka에 넣는 수집 서버 |
| 프로젝트(project) | 서류함 하나 | 앱 하나(또는 서비스 하나)의 데이터를 모으는 단위. DSN이 프로젝트마다 있음 |
| self-hosted | 직접 차린 물류 센터 | [getsentry/self-hosted](https://github.com/getsentry/self-hosted) Docker Compose로 Sentry 서버 전체를 직접 띄우는 방식 |

## 2. 구조

**그림 0-1. 물리 구조: 앱 호스트와 self-hosted Sentry 호스트**

```mermaid
flowchart TB
    subgraph APPHOST["앱 호스트"]
        APP["Node 프로세스<br/>앱 코드 + @sentry/node"]
    end
    subgraph SHOST["Sentry 호스트 (Docker Compose 26.11.0)"]
        NGINX["nginx<br/>:9000"]
        RELAY["relay<br/>:3000"]
        KAFKA["kafka"]
        CONS["처리 소비자·taskworker"]
        WEB["web (Django UI·API)"]
        PG[("postgres<br/>프로젝트·이슈 메타데이터")]
        CH[("clickhouse<br/>이벤트 검색용 열 저장")]
        S3[("seaweedfs<br/>이벤트 원문 nodestore")]
    end
    USER["개발자 브라우저"]
    APP -->|"HTTPS POST /api/1/envelope/"| NGINX
    NGINX -->|"/api/숫자/ 경로"| RELAY
    RELAY -->|"produce"| KAFKA
    KAFKA -->|"consume"| CONS
    CONS -->|"쓰기"| PG
    CONS -->|"쓰기"| CH
    CONS -->|"원문 저장"| S3
    USER -->|"HTTPS"| NGINX
    NGINX -->|"그 밖의 경로"| WEB
    WEB -->|"조회"| CH
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class APP,NGINX,RELAY,KAFKA,CONS,WEB proc
    class PG,CH,S3 store
    class USER ext
```

SaaS(sentry.io)도 같은 역할의 구성 요소를 쓰지만 내부 배치는 공개되지 않습니다. 이 코스에서 서버 내부를 읽을 때는 self-hosted 26.11.0의 `docker-compose.yml`을 기준으로 합니다(06강).

**그림 0-2. 논리 구조: 조직·프로젝트·이슈·이벤트의 관계**

```mermaid
flowchart LR
    ORG["조직<br/>Organization"] -->|"1:N"| TEAM["팀"]
    ORG -->|"1:N"| PROJ["프로젝트"]
    TEAM -.->|"접근 권한"| PROJ
    PROJ -->|"1:N 발급"| KEY["클라이언트 키<br/>DSN"]
    PROJ -->|"1:N"| ISSUE["이슈"]
    ISSUE -->|"1:N 묶음"| EVENT["이벤트<br/>event_id"]
    EVENT -->|"태그"| REL["릴리스·환경"]
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class TEAM ctrl
```

| 구성 요소 | 하는 일 | 이 코스에서 다루는 강의 |
| --- | --- | --- |
| SDK | 이벤트 생성, 스코프 정보 붙이기, 훅 실행, 엔벌로프 직렬화, 전송 | 01·02·03 |
| Relay | DSN·프로젝트 확인, 정규화, 속도 제한, PII 규칙, Kafka로 전달 | 03·06 |
| Kafka | 수집과 처리를 떼어 놓는 로그. 처리 소비자가 밀려도 수집은 계속됨 | 06 |
| 처리 소비자·taskworker | 전처리, 심볼리케이션 요청, 그룹화, 저장, 알림 작업 | 04·06 |
| Symbolicator | 네이티브·JS 스택을 원본 위치로 되돌림 | 04 |
| Snuba + ClickHouse | 이벤트·스팬·로그 검색과 집계 | 06 |
| PostgreSQL | 조직·프로젝트·이슈·릴리스 같은 메타데이터 | 06·07 |
| web | UI와 API. 조회는 Snuba를 거쳐 ClickHouse에서 | 06 |

강의 지도는 다음과 같습니다.

| 강의 | 질문 | 실행해 보는 것 |
| --- | --- | --- |
| 00 개요 | 오류 하나는 어떤 길로 가나 | 메모리 transport, 가짜 Relay로 첫 요청 |
| [01 데이터 모델](01-data-model.md) | 이벤트·이슈·세션·스팬·로그는 무엇이 다른가 | 한 번에 여러 신호를 보내 항목 종류 세기 |
| [02 SDK 내부](02-sdk-pipeline.md) | 스코프와 훅은 어떤 순서로 붙나 | 요청 간 정보 섞임 재현, 처리 순서, 바이트 길이 |
| [03 전송과 속도 제한](03-transport-rate-limits.md) | 보냈는데 왜 안 들어왔나 | 429·속도 제한·샘플링·flush 시간 초과 |
| [04 그룹화·소스 맵·릴리스](04-grouping-sourcemaps-releases.md) | 어떤 오류가 한 이슈가 되나 | 핑거프린트, 축소 코드 → 원본 줄 되돌리기 |
| [05 트레이싱·샘플링](05-tracing-sampling.md) | 서비스 사이를 어떻게 잇나 | 스팬 트리, 트레이스 이어받기, 샘플러 |
| [06 서버 파이프라인](06-ingestion-pipeline.md) | Relay 뒤에서 무슨 일이 일어나나 | self-hosted 구성 읽기, 백로그 계산 |
| [07 운영·개인정보](07-operations-privacy.md) | 무엇이 새 나가고 어떻게 지키나 | 신호별 개인정보 누출 검사, 복구 |

## 3. 동작 흐름

**그림 0-3. 동작 흐름: 오류 하나가 이슈 화면에 보이기까지**

```mermaid
sequenceDiagram
    autonumber
    participant A as 앱 코드
    participant S as SDK (@sentry/node)
    participant R as Relay
    participant K as Kafka
    participant C as 처리 소비자
    participant U as web UI
    A->>S: captureException(err)
    S->>S: 스코프 정보·훅(beforeSend) 적용
    S->>R: POST /api/<프로젝트>/envelope/
    R->>R: DSN·프로젝트 확인, 정규화, 속도 제한
    R-->>S: 200 (받음) 또는 429 (제한)
    R->>K: ingest 토픽에 기록
    K->>C: 이벤트 소비
    C->>C: 심볼리케이션, 그룹화(이슈 결정), 저장
    U->>C: 이슈 목록 조회 (Snuba 경유)
    Note over S,R: 200은 "받았다"일 뿐 검색 가능하다는 뜻이 아님
```

1. 앱이 `captureException`을 부르면 SDK는 오류 객체를 이벤트 JSON으로 바꾸고 고유 `event_id`를 돌려줍니다. 이 시점엔 아직 아무것도 보내지 않았습니다.
2. SDK는 현재 스코프의 태그·사용자·브레드크럼을 붙이고, `beforeSend` 같은 훅을 실행합니다. 훅이 `null`을 돌려주면 여기서 버려집니다(02강).
3. 트랜스포트(transport)가 엔벌로프를 HTTP로 보냅니다. 주소는 DSN에서 만듭니다.
4. Relay는 공개 키와 프로젝트를 확인하고, 속도 제한에 걸리면 429를 돌려줍니다(03강).
5. 받은 데이터는 Kafka에 기록되고, 처리 소비자가 꺼내 심볼리케이션·그룹화·저장을 합니다(04·06강).
6. 저장이 끝난 뒤에야 UI에서 검색됩니다. 2단계의 응답 200과 6단계의 "보인다" 사이에는 몇 초에서 몇 분의 차이가 있을 수 있습니다.

## 4. 기능 한눈에

| 기능 | 무엇을 보나 | 대표 API·설정 (Node SDK 11.23.0) |
| --- | --- | --- |
| 오류 추적 | 예외, 스택, 브레드크럼, 이슈 | `Sentry.captureException(err)` |
| 메시지 | 예외가 아닌 기록 | `Sentry.captureMessage('text')` |
| 트레이싱 | 요청 하나의 구간별 시간 | `tracesSampleRate`, `Sentry.startSpan()` |
| 로그 | 구조화된 로그 줄 | `enableLogs: true`, `Sentry.logger.info()` |
| 메트릭 | 카운터·게이지·분포 | `Sentry.metrics.count()` |
| 릴리스 헬스 | 버전별 세션 비정상 종료 비율 | `release`, `Sentry.startSession()` |
| 첨부 | 이벤트에 붙는 파일 | `scope.addAttachment()` |
| 필터·개인정보 | 보내기 전 수정·삭제 | `beforeSend`, `beforeSendLog`, `beforeSendSpan` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　이벤트를 생성하고 전송한 시점 → 수신 기록에 남은 이벤트 ID

1. **Skydive에 요청** “이 실습에서 ‘이벤트를 생성하고 전송한 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 준비 절차를 확인하고 첫 명령 묶음만 직접 실행하세요. 다음 단계의 조건을 적용하기 전에 기준값을 적어 두세요. 첫 실습은 ‘LAB 0-1. 작업 폴더 준비’입니다.
3. **결과 확인** **수신 기록에 남은 이벤트 ID**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** captureException이 event&#95;id를 돌려줬다면 서버에 저장된 것인가요?

실행기 계획 · 출력 대조 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

모든 LAB은 저장소 루트의 bash(Ubuntu·Amazon Linux·WSL2)에서 실행합니다. Node.js 20.19 이상과 npm이 필요하고, Sentry 계정·DSN·서버는 쓰지 않습니다. 비용은 0원이며 npm 패키지 다운로드(약 30MB)만 일어납니다.

### LAB 0-1. 작업 폴더 준비

[env.sh](../labs/env.sh)의 `lab_up`이 `lab-workspaces/sentry-sdk`에 `@sentry/node` 11.23.0과 esbuild를 고정 버전으로 설치하고, 공용 도구 [kit.mjs](../labs/kit.mjs)와 예제를 복사합니다. 두 번 실행해도 안전합니다.

```bash
source observability/sentry/labs/env.sh
lab_up > /dev/null
cd "$SENTRY_SDK_DIR"
node -p "'@sentry/node ' + require('@sentry/node/package.json').version"
ls kit.mjs sdk-memory.mjs
```

<!-- lab: expect -->
```text
@sentry/node 11.23.0
kit.mjs
sdk-memory.mjs
```

### LAB 0-2. 메모리 트랜스포트로 첫 이벤트

[sdk-memory.mjs](../labs/sdk-memory.mjs)는 HTTP 대신 배열에 엔벌로프를 쌓는 트랜스포트를 씁니다. 두 스코프(alpha·beta)에서 오류를 하나씩 잡고, `beforeSend`가 합성 비밀 표식을 지우는지 확인합니다.

```bash
node sdk-memory.mjs
```

<!-- lab: expect -->
```text
{
  "status": "SDK_MEMORY_PASS",
  "sdk": "11.23.0",
  "events": 2,
  "checks": {
    "flushed": true,
    "countOK": true,
    "idsOK": true,
    "scopesOK": true,
    "scrubbed": true
  },
  "serverIngestionVerified": false
}
```

처음 보면 맨 아래의 `false`가 걸립니다. 위에서는 성공이라고 했는데 다시 실행해야 할까요?

여기서 `events: 2`는 배열에 들어온 오류 기록 두 건을 셌다는 뜻입니다. `scrubbed: true`는 미리 심어 둔 가짜 비밀 값이 발송 전에 지워졌다는 뜻이고요. 아직 서버에는 한 건도 보내지 않았으니 서버가 받았는지는 확인할 수 없습니다. 그래서 `serverIngestionVerified`는 `false`로 남겨 둡니다.

다음에는 배열 대신 내 컴퓨터에서 요청을 받는 작은 서버를 두고, 앱이 붙인 번호와 그 서버가 받은 번호가 같은지 비교해 보겠습니다.

### LAB 0-3. 가짜 Relay로 실제 HTTP 요청 받기

이번에는 진짜 HTTP 트랜스포트를 씁니다. `kit.mjs`의 `startRelay()`가 127.0.0.1의 빈 포트에 HTTP 서버를 열고, DSN을 그 주소로 만들어 줍니다. SDK가 보내는 요청을 그대로 받아 읽습니다.

```bash
cat > first-relay.mjs <<'EOF'
import * as Sentry from '@sentry/node';
import { startRelay } from './kit.mjs';

const relay = await startRelay();                 // 127.0.0.1:<빈 포트>
Sentry.init({
  dsn: relay.dsn,                                 // http://labpublickey@127.0.0.1:<포트>/1
  defaultIntegrations: false,
  skipOpenTelemetrySetup: true,
  release: 'shop@1.0.0',
  environment: 'lab',
});
const id = Sentry.captureException(new Error('결제 실패'));
await Sentry.flush(2000);                         // 보낼 때까지 기다림
await Sentry.close();
await relay.close();

const req = relay.requests[0];
console.log('요청 수:', relay.requests.length);
console.log('경로:', req.path);
console.log('쿼리 키:', Object.keys(req.query).join(', '));
console.log('sentry_key:', req.query.sentry_key);
const [header, items] = req.envelope;
console.log('엔벌로프 헤더 키:', Object.keys(header).join(', '));
console.log('항목 종류:', items.map(([h]) => h.type).join(', '));
const event = items[0][1];
console.log('capture가 돌려준 ID와 같음:', event.event_id === id);
console.log('release/environment:', event.release, event.environment);
console.log('예외:', event.exception.values[0].type, event.exception.values[0].value);
EOF
node first-relay.mjs
```

<!-- lab: expect -->
```text
요청 수: 1
경로: /api/1/envelope/
쿼리 키: sentry_version, sentry_key, sentry_client
sentry_key: labpublickey
엔벌로프 헤더 키: event_id, sent_at, sdk, trace
항목 종류: event
capture가 돌려준 ID와 같음: true
release/environment: shop@1.0.0 lab
예외: Error 결제 실패
```

- 경로 `/api/1/envelope/`의 `1`이 DSN 끝의 프로젝트 ID입니다.
- 공개 키는 쿼리 문자열 `sentry_key`로 갑니다. 이 키만으로는 데이터를 읽을 수 없습니다(07강).
- 엔벌로프 헤더의 `trace`는 이 이벤트가 속한 트레이스 정보로, 05강에서 다룹니다.

### LAB 0-4. DSN을 뜯어보기

DSN 문자열 하나에서 전송 주소가 어떻게 만들어지는지 `@sentry/core`의 함수로 확인합니다. 예시 DSN은 실제 프로젝트가 아닙니다.

```bash
node --input-type=module -e "
import { makeDsn, getEnvelopeEndpointWithUrlEncodedAuth } from '@sentry/core';
const dsn = makeDsn('https://abc123@o4500.ingest.us.sentry.io/4501');
console.log(dsn.publicKey, dsn.host, dsn.projectId);
console.log(getEnvelopeEndpointWithUrlEncodedAuth(dsn, undefined, { name: 'sentry.javascript.node', version: '11.23.0' }));
"
```

<!-- lab: expect -->
```text
abc123 o4500.ingest.us.sentry.io 4501
https://o4500.ingest.us.sentry.io/api/4501/envelope/?sentry_version=7&sentry_key=abc123&sentry_client=sentry.javascript.node%2F11.23.0
```

호스트 앞부분 `o4500`은 조직 ID입니다. SDK는 트레이스를 이어받을 때 이 값으로 같은 조직인지 확인할 수 있습니다(`strictTraceContinuation`, 05강).

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| DSN이 없으면 SDK가 아무것도 보내지 않음 | `dsn` 미설정 시 클라이언트가 비활성 | "필터가 잘 막았다"로 오해하지 말고 `Sentry.getClient()?.getDsn()`부터 확인 |
| 응답 200은 저장 완료가 아님 | Relay는 받은 뒤 Kafka에 넣고 바로 응답. 처리·저장은 그 뒤 | 검색 가시성은 별도로 시간을 재서 확인(06강) |
| 프로세스가 바로 끝나면 이벤트가 사라짐 | 전송은 비동기. 끝나기 전에 보낼 시간이 필요 | 짧은 스크립트·서버리스는 `await Sentry.flush(2000)` |
| self-hosted 최소 사양: 4코어·Docker 메모리 14,000MB 이상 | `install/_min-requirements.sh`가 검사(errors-only 프로필은 2코어·7,000MB) | 학습용 노트북에선 06강처럼 구성 파일 분석으로 대신 |
| self-hosted 이벤트 보존 기본 90일 | `.env`의 `SENTRY_EVENT_RETENTION_DAYS=90`, 매일 `sentry cleanup` | 더 길게 두려면 디스크 계획과 함께 변경 |
| SaaS 내부 구성은 공개되지 않음 | 공개 코드는 self-hosted와 각 저장소의 `main`뿐 | 서버 내부 주장은 self-hosted 기준임을 밝힘 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 이벤트가 하나도 안 보임 | DSN 없음, 잘못된 DSN(공개 키에 `-` 등) | `node -e "require('@sentry/core').makeDsn(process.env.SENTRY_DSN)"` — `Invalid Sentry Dsn` 출력 확인 |
| 스크립트에서만 안 보임 | flush 전에 종료 | 마지막에 `console.log(await Sentry.flush(2000))` → `true`인지 |
| 일부만 보임 | `sampleRate` < 1, 속도 제한 | 03강 LAB의 클라이언트 리포트 확인 |
| 로컬에선 보이는데 서버엔 없음 | 방화벽·프록시, 다른 프로젝트 DSN | 요청 URL의 프로젝트 ID와 화면의 프로젝트 ID 비교 |

## 확인 문제

1. `captureException`이 `event_id`를 돌려줬다면 서버에 저장된 것인가요?
2. DSN `https://k1@o7.ingest.sentry.io/99`로 보낼 때 요청 경로는 무엇인가요?
3. Relay와 web은 각각 어떤 요청을 받나요?

<details>
<summary>답</summary>

1. 아닙니다. SDK 안에서 만든 ID일 뿐입니다. 훅이 버릴 수도, 전송이 실패할 수도, 속도 제한에 걸릴 수도 있습니다. LAB 0-3처럼 받은 쪽에서 같은 ID를 확인해야 합니다.
2. `/api/99/envelope/`입니다. 공개 키 `k1`은 쿼리 `sentry_key=k1`로 붙습니다.
3. nginx가 `/api/<숫자>/` 경로(SDK 전송)는 Relay로, 그 밖의 경로(UI·관리 API)는 web으로 보냅니다.

</details>
