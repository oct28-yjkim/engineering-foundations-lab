# Sentry 용어 사전 — 쉬운 말로

[전체 지도](../../STUDY_GUIDE.md) › [관측](../README.md) › [Sentry](README.md) › 용어 사전

강의를 읽다 막히는 용어를 여기서 찾습니다. 각 강의 `1. 쉬운 말로 먼저` 표에서 모았고, 정확한 동작은 오른쪽 강의의 LAB으로 확인합니다. 표기는 [용어 표준](../../foundations/terminology.md)을 따릅니다.

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| SDK | SDK | 앱 프로세스 안에서 오류·스팬·로그를 만들고 보내는 라이브러리 (`@sentry/node`) | [00](lessons/00-overview-first-event.md) |
| DSN | DSN | `https://<공개 키>@<호스트>/<프로젝트 ID>`. 어디로 보낼지와 어느 프로젝트인지를 담음. 관리 권한은 없음 | [00](lessons/00-overview-first-event.md) |
| 이벤트 | event | 오류 한 번, 메시지 한 번을 구조화한 JSON. 고유 `event_id`를 가짐 | [00](lessons/00-overview-first-event.md) |
| 이슈 | issue | 서버가 비슷한 이벤트를 묶은 그룹. 화면에서 보는 목록의 한 줄 | [00](lessons/00-overview-first-event.md) |
| 엔벌로프 | envelope | 헤더 한 줄 + 항목(item) 여러 개를 줄바꿈으로 이은 전송 형식. 이벤트·로그·스팬·첨부를 담음 | [00](lessons/00-overview-first-event.md) |
| Relay | Relay | 엔벌로프를 받아 DSN·프로젝트 확인, 정규화, 속도 제한을 한 뒤 Kafka에 넣는 수집 서버 | [00](lessons/00-overview-first-event.md) |
| 프로젝트 | project | 앱 하나(또는 서비스 하나)의 데이터를 모으는 단위. DSN이 프로젝트마다 있음 | [00](lessons/00-overview-first-event.md) |
| self-hosted | self-hosted | [getsentry/self-hosted](https://github.com/getsentry/self-hosted) Docker Compose로 Sentry 서버 전체를 직접 띄우는 방식 | [00](lessons/00-overview-first-event.md) |
| 오류 이벤트 | error event | 예외 하나를 잡은 기록. 항목 type `event` | [01](lessons/01-data-model.md) |
| 메시지 이벤트 | message event | `captureMessage`로 남긴 기록. 같은 type `event`, `level`이 붙음 | [01](lessons/01-data-model.md) |
| 세션 | session | 앱 실행(또는 요청) 하나가 정상 종료됐는지, 오류가 있었는지. 항목 type `session` | [01](lessons/01-data-model.md) |
| 트레이스 | trace | 요청 하나가 여러 서비스를 지나는 전체 경로. 32자리 16진 `trace_id` | [01](lessons/01-data-model.md) |
| 스팬 | span | 이름·시작·끝·부모를 가진 작업 구간. 11.x 기본값은 항목 type `span`으로 묶어 스트리밍 | [01](lessons/01-data-model.md) |
| 트랜잭션 | transaction | 루트 스팬과 자식 스팬을 한 이벤트로 묶은 옛 형식. `traceLifecycle: 'static'`일 때만 | [01](lessons/01-data-model.md) |
| 구조화 로그 | log | 시각·레벨·본문·속성. 항목 type `log`, 한 항목에 여러 줄 | [01](lessons/01-data-model.md) |
| 메트릭 | metric | count·gauge·distribution. 항목 type `trace_metric` | [01](lessons/01-data-model.md) |
| 클라이언트 리포트 | client report | SDK가 버린 데이터의 개수와 이유. 항목 type `client_report`(03강) | [01](lessons/01-data-model.md) |
| 스코프 | scope | 태그·사용자·브레드크럼·첨부 등 이벤트에 붙일 정보 모음 | [02](lessons/02-sdk-pipeline.md) |
| 전역 스코프 | global scope | 프로세스 전체에 적용. `getGlobalScope()` | [02](lessons/02-sdk-pipeline.md) |
| 격리 스코프 | isolation scope | 요청 하나(비동기 흐름 하나)에 적용. `withIsolationScope()`, Node는 AsyncLocalStorage로 구분 | [02](lessons/02-sdk-pipeline.md) |
| 현재 스코프 | current scope | 가장 좁은 범위. `withScope()` 블록 안에서만 | [02](lessons/02-sdk-pipeline.md) |
| 통합 | integration | 이벤트에 정보를 더하거나 자동 계측을 하는 플러그인. `processEvent` 훅 | [02](lessons/02-sdk-pipeline.md) |
| 이벤트 프로세서 | event processor | 이벤트를 고치거나 `null`로 버리는 함수. 스코프나 전역에 등록 | [02](lessons/02-sdk-pipeline.md) |
| beforeSend | beforeSend | 모든 프로세서 뒤에 한 번 실행. 고치거나 `null`로 버림 | [02](lessons/02-sdk-pipeline.md) |
| 브레드크럼 | breadcrumb | 오류 직전의 기록. 다음 이벤트에 붙어 나감 | [02](lessons/02-sdk-pipeline.md) |
| 직렬화 | serialization | 엔벌로프를 줄바꿈으로 이은 바이트열로 바꾸기 | [02](lessons/02-sdk-pipeline.md) |
| 속도 제한 | rate limit | Relay가 할당량·남용 방지로 데이터를 거부하는 것. 범주별로 걸림 | [03](lessons/03-transport-rate-limits.md) |
| 데이터 범주 | category | `error`, `span`, `log_item`, `session`, `attachment` 등. 엔벌로프 항목 type과 이름이 다를 수 있음 | [03](lessons/03-transport-rate-limits.md) |
| `X-Sentry-Rate-Limits` | X-Sentry-Rate-Limits | `<초>:<범주;범주>:<범위>:<이유>` 형식의 응답 헤더. 200 응답에도 올 수 있음 | [03](lessons/03-transport-rate-limits.md) |
| `Retry-After` | Retry-After | 429인데 위 헤더가 없을 때 쓰는 값. 범주 구분 없이 전체 차단 | [03](lessons/03-transport-rate-limits.md) |
| 샘플링 | sampling | 오류 이벤트를 이 확률로만 보냄. 0.25면 평균 4개 중 1개 | [03](lessons/03-transport-rate-limits.md) |
| flush | flush | 대기 중인 전송이 끝날 때까지 기다림. 시간 초과면 `false` | [03](lessons/03-transport-rate-limits.md) |
| 전송 대기열 | transport buffer | 동시에 진행 중인 전송 최대 64개(`bufferSize`). 넘치면 버림 | [03](lessons/03-transport-rate-limits.md) |
| 그룹화 | grouping | 서버가 이벤트마다 핑거프린트를 계산해 같은 값끼리 이슈로 묶는 것 | [04](lessons/04-grouping-sourcemaps-releases.md) |
| 핑거프린트 | fingerprint | 그룹화 키. SDK가 지정하거나(`event.fingerprint`) 서버가 스택 등으로 계산 | [04](lessons/04-grouping-sourcemaps-releases.md) |
| `{{ default }}` | {{ default }} | 핑거프린트 배열에서 기본 계산값 자리. `['{{ default }}', 'tenant-a']`처럼 쪼갤 때 씀 | [04](lessons/04-grouping-sourcemaps-releases.md) |
| 앱 코드 프레임 | in-app | 스택 프레임 중 내 코드로 표시된 것. 그룹화는 이 프레임만 봄 | [04](lessons/04-grouping-sourcemaps-releases.md) |
| 축소 | minify | 변수 이름을 줄이고 줄을 합친 배포용 코드. 오류 위치가 `1줄 30열`처럼 나옴 | [04](lessons/04-grouping-sourcemaps-releases.md) |
| 소스 맵 | source map | 축소 코드의 줄·열 → 원본 파일·줄·열 대응 JSON(`.map`) | [04](lessons/04-grouping-sourcemaps-releases.md) |
| 디버그 ID | Debug ID | 번들과 그 소스 맵에 같이 새기는 UUID. 파일 이름 대신 이 값으로 짝을 찾음 | [04](lessons/04-grouping-sourcemaps-releases.md) |
| 심볼리케이션 | symbolication | 서버(Symbolicator 등)가 스택을 원본 위치로 되돌리는 작업 | [04](lessons/04-grouping-sourcemaps-releases.md) |
| 릴리스 | release | `shop@2.0.0`처럼 코드 버전을 가리키는 문자열 | [04](lessons/04-grouping-sourcemaps-releases.md) |
| dist | dist | 같은 릴리스 안의 빌드 구분(예: 모바일 빌드 번호) | [04](lessons/04-grouping-sourcemaps-releases.md) |
| 환경 | environment | `production`, `staging` 등 실행 환경 | [04](lessons/04-grouping-sourcemaps-releases.md) |
| 세그먼트 스팬 | segment span | 서비스 하나 안에서 부모가 없는 루트 스팬(`is_segment: true`). 옛 이름은 트랜잭션 | [05](lessons/05-tracing-sampling.md) |
| 자식 스팬 | child span | `parent_span_id`로 부모를 가리키는 스팬 | [05](lessons/05-tracing-sampling.md) |
| `sentry-trace` 헤더 | sentry-trace header | `<trace_id>-<부모 span_id>-<샘플링 1/0>` | [05](lessons/05-tracing-sampling.md) |
| `baggage` 헤더 | baggage header | `sentry-` 접두어 키로 릴리스·환경·샘플링 비율·`sample_rand`를 전달(W3C Baggage 형식) | [05](lessons/05-tracing-sampling.md) |
| 동적 샘플링 문맥 | DSC | baggage와 엔벌로프 헤더 `trace`에 실리는 같은 값. Relay가 본문 없이 샘플링 판단 | [05](lessons/05-tracing-sampling.md) |
| 헤드 샘플링 | head sampling | 트레이스 시작 때 남길지 정함. 버리면 아래 서비스도 버림 | [05](lessons/05-tracing-sampling.md) |
| `sample_rand` | sample_rand | 0~1 난수. `sample_rand < 비율`이면 남김. 아래 서비스도 같은 값으로 판단해 결정이 일관됨 | [05](lessons/05-tracing-sampling.md) |
| `tracesSampler` | tracesSampler | 스팬 이름 등으로 비율을 정함. `inheritOrSampleWith(기본값)`은 부모 결정을 우선 | [05](lessons/05-tracing-sampling.md) |
| `ignoreSpans` | ignoreSpans | 이름이 맞는 스팬을 버림(헬스 체크 등). 이유 `ignored` | [05](lessons/05-tracing-sampling.md) |
| 스팬 스트리밍 | span streaming | 11.x 기본값(`traceLifecycle: 'stream'`). 끝난 스팬을 묶어 `span` 항목으로 | [05](lessons/05-tracing-sampling.md) |
| 수집 컨슈머 | ingest consumer | `sentry run consumer ingest-events` 등. Kafka에서 원시 이벤트를 꺼내 전처리 작업을 시작 | [06](lessons/06-ingestion-pipeline.md) |
| taskbroker·taskworker | taskbroker · taskworker | Kafka 토픽에 쌓인 작업(전처리·저장·메일)을 나눠 실행. 26.x의 비동기 작업 실행기 | [06](lessons/06-ingestion-pipeline.md) |
| nodestore | nodestore | 이벤트 JSON 전문 저장소. 26.11.0 self-hosted 기본은 S3 호환 SeaweedFS | [06](lessons/06-ingestion-pipeline.md) |
| Snuba | Snuba | ClickHouse 앞의 쿼리·적재 서비스. 컨슈머가 Kafka에서 읽어 ClickHouse에 씀 | [06](lessons/06-ingestion-pipeline.md) |
| 후처리 포워더 | post-process-forwarder | Snuba가 저장을 마친 이벤트에 대해 이슈 갱신·알림 작업을 시작 | [06](lessons/06-ingestion-pipeline.md) |
| 커밋 로그 | commit log | Snuba 컨슈머가 어디까지 썼는지 기록하는 토픽. 후처리는 이 장부를 보고 따라감 | [06](lessons/06-ingestion-pipeline.md) |
| 백로그 | backlog | 토픽 끝 오프셋 - 컨슈머가 커밋한 오프셋. 컨슈머 랙(lag)이라고도 함 | [06](lessons/06-ingestion-pipeline.md) |
| 보존 | retention | Kafka는 3시간, 이벤트 데이터는 90일(`SENTRY_EVENT_RETENTION_DAYS`) | [06](lessons/06-ingestion-pipeline.md) |
| 프로필 | profile | `errors-only`(오류만, 프로필 없는 28개) 또는 `feature-complete`(53개 전부) | [06](lessons/06-ingestion-pipeline.md) |
| PII | PII | 이름·이메일·IP·카드 번호처럼 사람을 특정할 수 있는 정보 | [07](lessons/07-operations-privacy.md) |
| 스크러빙 | scrubbing | 보내기 전(SDK) 또는 받은 뒤(Relay·서버) 민감한 값을 지우는 것 | [07](lessons/07-operations-privacy.md) |
| 카나리 | canary | `CANARY_CARD_4111`처럼 새 나가면 바로 찾을 수 있는 가짜 값 | [07](lessons/07-operations-privacy.md) |
| `sendDefaultPii` | sendDefaultPii | IP·쿠키·요청 본문 등을 자동으로 붙일지. 기본 `false` | [07](lessons/07-operations-privacy.md) |
| 서버 측 데이터 스크러버 | server-side data scrubbing | Relay가 비밀번호·카드 번호 같은 패턴을 지우는 프로젝트 설정 | [07](lessons/07-operations-privacy.md) |
| 인증 토큰 | auth token | API로 프로젝트를 읽고 바꾸는 권한. 소스 맵 업로드에도 씀. 비밀 | [07](lessons/07-operations-privacy.md) |
| 독립 카운터 | independent counter | Sentry와 다른 경로(Prometheus 등)로 센 요청·오류 수. 손실을 찾는 기준 | [07](lessons/07-operations-privacy.md) |
| RPO / RTO | RPO / RTO | 마지막 백업 시점까지의 데이터 손실 허용치 / 서비스 재개까지 시간 | [07](lessons/07-operations-privacy.md) |
