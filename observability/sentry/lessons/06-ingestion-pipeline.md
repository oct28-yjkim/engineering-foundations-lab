# 06. 서버 파이프라인 딥다이브 — Relay 뒤에서 일어나는 일 (self-hosted 26.11.0)

[← 05 트레이싱·샘플링](05-tracing-sampling.md) · [학습 순서](../learning-path.md) · [다음: 07 운영·개인정보 →](07-operations-privacy.md)

[용어 사전](../glossary.md) · [공식 문서: self-hosted 데이터 흐름](https://develop.sentry.dev/self-hosted/data-flow/) · [공식 문서: 아키텍처 개요](https://develop.sentry.dev/application-architecture/overview/) · [getsentry/self-hosted 26.11.0](https://github.com/getsentry/self-hosted/tree/26.11.0)

Sentry의 수집 서버인 Relay가 200을 응답해도 오류가 곧바로 검색되지는 않습니다. Kafka에 쌓인 이벤트가 저장과 검색 단계를 통과해야 합니다. 이 실습 환경에서는 처리가 3시간의 보존 기간보다 늦어지면 이벤트를 잃을 수 있습니다.

이 강의를 마치면:

- 고정 태그(26.11.0)의 `docker-compose.yml`에서 서비스 수와 프로필별 구성을 직접 셉니다.
- 오류 이벤트가 지나는 nginx 경로·Relay 설정·소비자 명령을 파일에서 찾아 경로 그림과 맞춰 봅니다.
- 원문·메타데이터·검색용 데이터가 각각 어느 저장소에 가는지 설정 파일로 확인합니다.
- 소비자가 멈췄을 때 따라잡는 시간과 Kafka 보존 3시간을 비교해 데이터 손실 여부를 계산합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 수집 소비자(ingest 소비자) | 물류 센터 분류 담당 | Kafka에서 새 오류 기록을 읽어 전처리를 시작하는 프로그램. 예를 들어 `sentry run consumer ingest-events`로 실행합니다. |
| taskbroker·taskworker | 작업 지시판과 작업자 | 전처리와 저장, 메일 발송 같은 작업을 전달하고 실행하는 구성 요소 |
| nodestore | 원본 서류 창고 | 오류 이벤트의 JSON 원문을 보관하는 저장소. 이 실습의 Sentry 26.11.0에서는 SeaweedFS를 사용합니다. |
| Snuba | 검색 창구 | ClickHouse 앞의 쿼리·적재 서비스. 소비자가 Kafka에서 읽어 ClickHouse에 씀 |
| 후처리 포워더(post-process-forwarder) | 알림 담당 | Snuba가 저장을 마친 이벤트에 대해 이슈 갱신·알림 작업을 시작 |
| 커밋 로그(commit log) | 저장 완료 장부 | Snuba 소비자가 어디까지 썼는지 기록하는 토픽. 후처리는 이 장부를 보고 따라감 |
| 백로그(backlog) | 밀린 일감 | 토픽 끝 오프셋 - 소비자가 커밋한 오프셋. 소비자 랙(lag)이라고도 함 |
| 보존(retention) | 보관 기간 | Kafka는 3시간, 이벤트 데이터는 90일(`SENTRY_EVENT_RETENTION_DAYS`) |
| 프로필(profile) | 장비 세트 | `errors-only`(오류만, 프로필 없는 28개) 또는 `feature-complete`(53개 전부) |

## 2. 구조

**그림 6-1. 물리 구조: self-hosted 단일 호스트의 주요 컨테이너**

```mermaid
flowchart TB
    SDK["앱의 SDK"]
    subgraph HOST["Docker 호스트 (4코어·메모리 14,000MB 이상)"]
        NGINX["nginx<br/>:9000"]
        RELAY["relay<br/>:3000"]
        KAFKA[("kafka 단일 노드<br/>KRaft, 보존 3시간")]
        ING["events-consumer<br/>ingest-events"]
        TW["taskbroker → taskworker<br/>preprocess·save"]
        SYM["symbolicator"]
        SNC["snuba-errors-consumer"]
        PPF["post-process-forwarder-errors"]
        CH[("clickhouse")]
        PG[("postgres + pgbouncer")]
        SW[("seaweedfs<br/>nodestore")]
        WEB["web + snuba-api"]
    end
    SDK -->|"HTTPS"| NGINX
    NGINX -->|"/api/숫자/"| RELAY
    RELAY -->|"produce"| KAFKA
    KAFKA -->|"ingest-events"| ING
    ING -->|"작업"| TW
    TW -->|"스택 해석 요청"| SYM
    TW -->|"원문"| SW
    TW -->|"이슈·그룹"| PG
    TW -->|"produce events"| KAFKA
    KAFKA -->|"events"| SNC
    SNC -->|"insert"| CH
    KAFKA -->|"events + 커밋 로그"| PPF
    WEB -->|"조회"| CH
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class NGINX,RELAY,ING,TW,SYM,SNC,PPF,WEB proc
    class KAFKA,CH,PG,SW store
    class SDK ext
```

선이 20개를 넘지 않도록 Redis·memcached와 스팬·로그·리플레이용 소비자는 생략했습니다. 모두 한 호스트의 컨테이너이므로 이 호스트가 죽으면 수집·처리·조회가 함께 멈춥니다. 고가용성(HA) 구성은 포함되어 있지 않습니다.

**그림 6-2. 논리 구조: 신호별 토픽·소비자·저장소**

```mermaid
flowchart LR
    RELAY["Relay"] -->|"오류"| T1[("ingest-events")]
    RELAY -->|"첨부"| T2[("ingest-attachments")]
    RELAY -->|"스팬"| T3[("스팬 수집 토픽")]
    RELAY -->|"버림·수락 결과"| T4[("outcomes")]
    T1 -->|"events-consumer"| PROC["전처리·그룹화·저장"]
    T2 -->|"attachments-consumer"| PROC
    PROC -->|"produce"| T5[("events")]
    T5 -->|"snuba-errors-consumer"| CHE[("ClickHouse errors")]
    T5 -->|"post-process-forwarder"| ALERT["이슈 갱신·알림"]
    T3 -->|"process-spans → snuba-eap-items"| CHS[("ClickHouse eap_items")]
    T4 -->|"snuba-outcomes-consumer"| CHO[("ClickHouse outcomes")]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class T1,T2,T3,T4,T5,CHE,CHS,CHO store
```

오류·스팬·버림 결과(outcomes)는 서로 다른 토픽과 소비자를 지납니다. "오류는 보이는데 스팬이 안 보인다"면 오류 경로가 아니라 스팬 경로의 소비자를 봐야 합니다. 스팬 수집 토픽의 정확한 이름은 Relay 설정 기본값에 있어 이 그림에는 역할로만 적었습니다.

| 구성 요소(컨테이너) | 하는 일 | 확인한 근거(26.11.0) |
| --- | --- | --- |
| nginx | `/api/<숫자>/`는 relay로, 나머지는 web으로 | `nginx.conf`의 `location` |
| relay | 검증·정규화·속도 제한 후 Kafka로 | `relay/config.example.yml`의 `processing.enabled: true`, `kafka:9092` |
| kafka | 단일 노드 KRaft, 메시지 최대 50MB, 보존 3시간 | `KAFKA_LOG_RETENTION_HOURS: "3"` |
| events-consumer | `ingest-events` 소비, 전처리 작업 시작 | `command: run consumer ingest-events` |
| taskbroker·taskworker | 비동기 작업 실행(동시성 4) | `SENTRY_TASKWORKER_CONCURRENCY=4` |
| snuba-errors-consumer | `events` → ClickHouse `errors` | `rust-consumer --storage errors` |
| post-process-forwarder-errors | Snuba 저장 완료 뒤 이슈·알림 | `--synchronize-commit-log-topic=snuba-commit-log` |
| seaweedfs | nodestore(이벤트 원문) | `SENTRY_NODESTORE = "sentry_nodestore_s3.S3PassthroughDjangoNodeStorage"` |
| postgres | 조직·프로젝트·이슈·릴리스 | `postgres:18.6-trixie` |
| sentry-cleanup | 매일 0시 90일 지난 데이터 삭제 | `sentry cleanup --days $SENTRY_EVENT_RETENTION_DAYS` |

[공식 데이터 흐름 문서](https://develop.sentry.dev/self-hosted/data-flow/)는 nodestore 기본값을 Postgres로 설명하지만, 26.11.0의 `sentry.conf.example.py`는 SeaweedFS(S3)를 씁니다. 문서와 고정 태그의 설정이 다를 때는 실제로 설치할 태그의 파일을 기준으로 합니다(LAB 6-3).

## 3. 동작 흐름

**그림 6-3a. 동작 흐름: SDK 응답과 이벤트 원문 저장**

```mermaid
sequenceDiagram
    autonumber
    participant R as Relay
    participant K as Kafka
    participant I as events-consumer + taskworker
    participant N as nodestore (seaweedfs)
    R->>K: ingest-events에 기록
    R-->>R: SDK에 200 응답 (이미 끝)
    K->>I: 소비 → preprocess_event 작업
    I->>I: 심볼리케이션, 정규화, 그룹화(이슈 결정)
    I->>N: 이벤트 원문 저장
    I->>K: events 토픽에 기록
```

SDK가 받은 성공 응답은 서버가 이벤트를 받았다는 뜻입니다. 검색과 알림에는 뒤의 처리가 더 필요합니다.

**그림 6-3b. 동작 흐름: 검색용 데이터 반영과 알림 처리**

```mermaid
sequenceDiagram
    autonumber
    participant R as Relay
    participant K as Kafka
    participant S as snuba-errors-consumer
    participant C as ClickHouse
    participant P as post-process-forwarder
    K->>S: 소비
    S->>C: 배치 insert (최대 750ms 모음)
    S->>K: snuba-commit-log에 "여기까지 저장"
    K->>P: events + 커밋 로그 확인 후 후처리
    P->>P: 이슈 갱신, 알림 규칙 평가
    Note over R,C: 3단계 이후 어디가 밀려도 SDK는 모름. 200은 2단계에서 이미 나감
```

1. Relay는 Kafka에 쓰고 바로 200을 돌려줍니다. 이후 단계의 실패는 SDK에 전달되지 않습니다.
2. 수집 소비자가 전처리 작업을 시작하고, taskworker가 심볼리케이션·그룹화·원문 저장을 합니다.
3. 처리된 이벤트는 `events` 토픽으로 다시 나갑니다. Snuba 소비자가 최대 750ms(`--max-batch-time-ms 750`)씩 모아 ClickHouse에 씁니다.
4. 후처리 포워더는 Snuba의 커밋 로그를 보고, 저장이 끝난 이벤트만 후처리합니다. 알림이 검색보다 먼저 오지 않게 하는 장치입니다.
5. 그래서 "알림이 늦다"는 Snuba 소비자 백로그, "검색에 안 보인다"는 ClickHouse 쓰기, "이벤트가 아예 없다"는 수집 소비자나 Kafka 보존을 먼저 봅니다.

## 4. 기능 한눈에

| 운영 작업 | 명령 (self-hosted 루트에서, 실제 설치 시) | 무엇을 보나 |
| --- | --- | --- |
| 설치 | `./install.sh` | 최소 사양 검사, 마이그레이션, Kafka 토픽 생성(`--create-kafka-topics`) |
| 오류만 띄우기 | `.env`에 `COMPOSE_PROFILES=errors-only` 후 `docker compose up -d` | 프로필 없는 28개만 실행 |
| 소비자 백로그 | `docker compose exec kafka kafka-consumer-groups --bootstrap-server kafka:9092 --describe --all-groups` | 그룹별 `LAG` |
| 소비자 상태 | `docker compose ps`, 컨테이너의 `/tmp/health.txt` | healthcheck 파일 갱신 여부 |
| 보존 기간 변경 | `.env`의 `SENTRY_EVENT_RETENTION_DAYS` | 매일 0시 정리 작업에 반영 |
| 업그레이드 | 새 태그 체크아웃 후 `./install.sh` | 스키마 마이그레이션 포함, 되돌리기는 백업 복원 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　수집 파이프라인의 처리 순서 → 어느 단계까지 도착한 이벤트인지

1. **Skydive에 요청** “이 실습에서 ‘수집 파이프라인의 처리 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 준비 절차를 확인하고 첫 명령 묶음만 직접 실행하세요. 다음 단계의 조건을 적용하기 전에 기준값을 적어 두세요. 첫 실습은 ‘LAB 6-1. 서비스 수와 프로필’입니다.
3. **결과 확인** **어느 단계까지 도착한 이벤트인지**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 수집 소비자가 5시간 멈췄다 살아났습니다. 어떤 이벤트가 사라지고, 그 사실을 SDK 쪽에서 알 수 있나요?

실행기 계획 · 출력 대조 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

이 강의의 LAB은 self-hosted를 **실행하지 않고** 26.11.0 태그의 구성 파일을 읽습니다. 실제로 띄우려면 4코어·Docker 메모리 14,000MB 이상이 필요하고 이미지가 ghcr.io에 있어, 학습용 노트북이나 이 저장소의 CI에서는 돌리지 않습니다. `git clone` 약 2.3MB만 받습니다.

### LAB 6-1. 서비스 수와 프로필

```bash
source observability/sentry/labs/env.sh
sh_fetch
cd "$SENTRY_SH_DIR"
echo "서비스 수: $(sh_services | wc -l)"
sh_services | awk '{print $2}' | sort | uniq -c | awk '{print "  " $2 ": " $1 "개"}'
grep -E '^(SENTRY|SNUBA|RELAY)_IMAGE=' .env
grep -E '^COMPOSE_PROFILES=|^SENTRY_EVENT_RETENTION_DAYS=' .env
sed -n '/errors-only/,/^fi/p' install/_min-requirements.sh | grep -E 'MIN_(RAM|CPU)_HARD'
```

<!-- lab: expect -->
```text
self-hosted 26.11.0
서비스 수: 53
  (항상): 28개
  feature-complete: 25개
SENTRY_IMAGE=ghcr.io/getsentry/sentry:26.11.0
SNUBA_IMAGE=ghcr.io/getsentry/snuba:26.11.0
RELAY_IMAGE=ghcr.io/getsentry/relay:26.11.0
COMPOSE_PROFILES=feature-complete
SENTRY_EVENT_RETENTION_DAYS=90
  MIN_RAM_HARD=7000 # MB
  MIN_CPU_HARD=2
  MIN_RAM_HARD=14000 # MB
  MIN_CPU_HARD=4
```

- 기본 프로필은 `feature-complete`라 53개가 모두 뜹니다. `errors-only`면 프로필 표시가 없는 28개만 뜹니다.
- 최소 사양은 프로필마다 다릅니다. 앞 두 줄이 `errors-only`(7,000MB·2코어), 뒤 두 줄이 기본(14,000MB·4코어)입니다.

### LAB 6-2. 오류 이벤트의 경로를 파일에서 찾기

```bash
echo "[nginx] SDK 경로 → relay, 나머지 → web"
grep -E 'location (~|\^~|/)' nginx.conf | grep -E 'api|location / ' | sed 's/^\s*//' | head -4
echo "[relay] Kafka에 쓰는 처리 모드"
grep -E 'enabled: true|bootstrap.servers' relay/config.example.yml | sed 's/^\s*//'
echo "[kafka] 보존"
grep -E 'KAFKA_LOG_RETENTION_HOURS|KAFKA_MESSAGE_MAX_BYTES' docker-compose.yml | sed 's/^\s*//; s/ *#.*//'
echo "[오류 경로 컨슈머]"
for s in events-consumer snuba-errors-consumer post-process-forwarder-errors; do
  printf '  %-30s ' "$s"
  sed -n "/^  $s:/,/command:/p" docker-compose.yml | grep -o 'command: .*' | cut -c10- | awk '{print $1, $2, $3, $4, $5}'
done
grep -o 'synchronize-commit-log-topic=[a-z-]*' docker-compose.yml | sort -u
```

<!-- lab: expect -->
```text
[nginx] SDK 경로 → relay, 나머지 → web
location /api/store/ {
location ~ ^/api/[1-9]\d*/ {
location ^~ /api/0/relays/ {
location / {
[relay] Kafka에 쓰는 처리 모드
enabled: true
- {name: "bootstrap.servers", value: "kafka:9092"}
[kafka] 보존
KAFKA_LOG_RETENTION_HOURS: "3"
KAFKA_MESSAGE_MAX_BYTES: "50000000"
[오류 경로 컨슈머]
  events-consumer                run consumer ingest-events --consumer-group ingest-consumer
  snuba-errors-consumer          rust-consumer --storage errors --consumer-group snuba-consumers
  post-process-forwarder-errors  run consumer post-process-forwarder-errors --auto-offset-reset=earliest --no-strict-offset-reset
synchronize-commit-log-topic=snuba-commit-log
synchronize-commit-log-topic=snuba-generic-events-commit-log
synchronize-commit-log-topic=snuba-transactions-commit-log
```

그림 6-3의 순서와 같습니다. `events-consumer`가 `ingest-events`를, Snuba의 `errors` 저장 소비자가 처리된 이벤트를, 후처리 포워더가 `snuba-commit-log`를 기준으로 따라갑니다.

### LAB 6-3. 데이터가 가는 저장소

```bash
echo "[nodestore: 이벤트 원문]"
grep -E '^SENTRY_NODESTORE =' sentry/sentry.conf.example.py
echo "[filestore: 첨부·아티팩트, 프로파일]"
grep -E "^filestore\.(backend|profiles-backend):" sentry/config.example.yml
echo "[저장소 이미지]"
grep -E 'image: "(postgres|confluentinc|valkey|memcached)' docker-compose.yml | sed 's/^\s*image: //'
sed -n '/^  clickhouse:/,/^  seaweedfs:/p' docker-compose.yml | grep -E 'image:|context:' | sed 's/^\s*//'
echo "[볼륨: 백업 대상]"
awk '/^volumes:/{v=1;next} v && /^  sentry-/{gsub(/[ :]/,""); printf "%s ", $0} END{print ""}' docker-compose.yml
```

<!-- lab: expect -->
```text
[nodestore: 이벤트 원문]
SENTRY_NODESTORE = "sentry_nodestore_s3.S3PassthroughDjangoNodeStorage"
[filestore: 첨부·아티팩트, 프로파일]
filestore.backend: 'filesystem'
filestore.profiles-backend: 's3'
[저장소 이미지]
"memcached:1.6.45-alpine"
"valkey/valkey:8.1.11-alpine"
"postgres:18.6-trixie"
"confluentinc/cp-kafka:7.6.14"
image: clickhouse-self-hosted-local
context: ./clickhouse
[볼륨: 백업 대상]
sentry-data sentry-postgres sentry-redis sentry-kafka sentry-clickhouse sentry-seaweedfs sentry-symbolicator sentry-nginx-www sentry-vroom sentry-taskbroker sentry-secrets sentry-smtp sentry-nginx-cache sentry-kafka-log sentry-smtp-log sentry-clickhouse-log
```

원문(SeaweedFS), 메타데이터(PostgreSQL), 검색용 행(ClickHouse), 첨부(로컬 파일 볼륨)가 서로 다른 볼륨에 있습니다. 백업은 이 볼륨들을 **같은 시점**으로 맞춰야 의미가 있습니다(07강).

### LAB 6-4. 소비자가 멈추면: 손실 여부와 최신화 시간

소비자가 `stopMin`분 멈췄다가 다시 돌 때 잃는 데이터가 있는지, 최신 상태로 돌아오는 데 얼마나 걸리는지 계산합니다. 단순 모델: 유입 λ(초당), 처리 능력 μ(초당), 백로그 B = λ × 멈춘 시간, 따라잡기 = B / (μ − λ). 소비자는 오래된 것부터 처리하므로 가장 오래 기다린 이벤트의 대기 시간은 멈춘 시간과 같고, 그 값이 보존(3시간)을 넘으면 넘은 만큼 지워집니다.

```bash
cat > backlog.mjs <<'EOF'
const RETENTION_MIN = 3 * 60;                       // KAFKA_LOG_RETENTION_HOURS: "3"
const cases = [
  { name: '평소 점검 10분', lambda: 50, mu: 200, stopMin: 10 },
  { name: '배포 실패 2시간', lambda: 50, mu: 200, stopMin: 120 },
  { name: '주말 밤 4시간', lambda: 50, mu: 200, stopMin: 240 },
  { name: '처리 능력 빠듯', lambda: 50, mu: 55, stopMin: 60 },
  { name: '처리 능력 미달', lambda: 50, mu: 45, stopMin: 60 },
];
const n = x => Math.round(x).toLocaleString('en-US');
for (const c of cases) {
  const backlog = c.lambda * c.stopMin * 60;        // 멈춘 동안 쌓인 건수
  let result;
  if (c.mu <= c.lambda) {
    // 맨 앞 이벤트의 대기 시간이 분당 (1 - μ/λ)분씩 늘어 결국 보존을 넘음
    const t = (RETENTION_MIN - c.stopMin) / (1 - c.mu / c.lambda);
    result = `따라잡지 못함 → 재시작 ${n(t)}분 뒤부터 손실 시작`;
  } else {
    const catchUpMin = Math.min(backlog, c.lambda * RETENTION_MIN * 60) / (c.mu - c.lambda) / 60;  // 지워진 만큼은 처리할 필요 없음
    const lostMin = Math.max(0, c.stopMin - RETENTION_MIN);
    result = `최신화까지 ${n(catchUpMin)}분 → ` +
      (lostMin > 0 ? `손실: 가장 오래된 ${lostMin}분치 ${n(c.lambda * lostMin * 60)}건` : '손실 없음');
  }
  console.log(`${c.name}: 백로그 ${n(backlog)}건, 가장 오래 기다린 이벤트 ${Math.min(c.stopMin, RETENTION_MIN)}분, ${result}`);
}
EOF
node backlog.mjs
```

<!-- lab: expect -->
```text
평소 점검 10분: 백로그 30,000건, 가장 오래 기다린 이벤트 10분, 최신화까지 3분 → 손실 없음
배포 실패 2시간: 백로그 360,000건, 가장 오래 기다린 이벤트 120분, 최신화까지 40분 → 손실 없음
주말 밤 4시간: 백로그 720,000건, 가장 오래 기다린 이벤트 180분, 최신화까지 60분 → 손실: 가장 오래된 60분치 180,000건
처리 능력 빠듯: 백로그 180,000건, 가장 오래 기다린 이벤트 60분, 최신화까지 600분 → 손실 없음
처리 능력 미달: 백로그 180,000건, 가장 오래 기다린 이벤트 60분, 따라잡지 못함 → 재시작 1,200분 뒤부터 손실 시작
```

- 2시간 멈춤은 보존 안이라 잃지 않지만, 다시 돌기 시작한 뒤 40분 동안은 화면이 최대 2시간 늦습니다. 알림도 그만큼 늦습니다.
- 4시간 멈춤이면 보존 3시간을 넘긴 가장 오래된 1시간치(18만 건)가 처리 전에 Kafka에서 지워집니다. Relay는 이미 200을 보냈으므로 SDK·클라이언트 리포트 어디에도 흔적이 없습니다.
- 처리 능력이 유입보다 조금만 크면(55 vs 50) 손실은 없어도 최신 상태로 돌아오는 데 10시간이 걸립니다.
- 처리 능력이 유입보다 작으면 백로그가 계속 늘어 결국 보존을 넘깁니다. 소비자를 늘리거나(파티션 수 안에서) 유입을 줄여야 합니다(샘플링·속도 제한).
- 실제 시스템은 배치 크기·재시도·파티션 쏠림 때문에 이 계산보다 느립니다. 이 모델은 "멈춘 시간이 보존을 넘는가", "처리 능력 여유가 얼마인가"를 감 잡는 용도입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 단일 호스트, HA 없음 | 공식 self-hosted는 한 대의 Docker Compose | 호스트 장애 = 수집 중단. 규모가 크면 SaaS나 별도 설계 |
| Kafka 보존 3시간, 복제 1 | `KAFKA_LOG_RETENTION_HOURS: "3"`, 단일 브로커 | 소비자 정지 3시간 안에 복구. 디스크 장애는 미처리 이벤트 유실 |
| 최소 4코어·메모리 14,000MB(전체), 2코어·7,000MB(오류만) | `install/_min-requirements.sh` | 작은 장비는 `errors-only` |
| Relay 200 이후의 실패는 SDK가 모름 | 2단계에서 이미 응답 | 수집 후 검색까지 걸리는 시간을 합성 이벤트로 감시(07강) |
| 이벤트 데이터 90일 뒤 삭제 | 매일 `sentry cleanup` | 더 오래 필요하면 보존 값과 디스크를 같이 늘림 |
| 문서와 실제 태그 설정이 다를 수 있음 | nodestore 기본값 예(Postgres 문서 vs SeaweedFS 설정) | 설치할 태그의 파일을 기준으로 |
| 이미지가 ghcr.io에 있음 | `ghcr.io/getsentry/*:26.11.0` | 사내망에선 미러 레지스트리 준비 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| SDK는 200, 화면엔 없음 | 수집 소비자 정지·백로그 | `kafka-consumer-groups --describe --group ingest-consumer`의 `LAG` |
| 검색엔 있는데 알림이 안 옴 | 후처리 포워더 정지, taskworker 밀림 | `docker compose logs post-process-forwarder-errors taskworker` |
| 스택이 축소된 채로 보임 | symbolicator 정지, 맵 미업로드 | `docker compose ps symbolicator`, 04강 디버그 ID 확인 |
| 몇 시간 치 이벤트가 통째로 없음 | 소비자가 Kafka 보존(3시간)보다 오래 멈춤 | 소비자 재시작 시각과 `LAG` 이력 |
| 오류는 되는데 스팬·로그만 없음 | 신호별 소비자(process-spans, snuba-eap-items-consumer) 문제 | 해당 컨테이너 상태와 로그 |
| 설치가 시작도 안 함 | 최소 사양 미달 | `./install.sh` 첫 출력의 `FAIL: Required minimum ...` |

## 확인 문제

1. 수집 소비자가 5시간 멈췄다 살아났습니다. 어떤 이벤트가 사라지고, 그 사실을 SDK 쪽에서 알 수 있나요?
2. 검색에는 오류가 보이는데 알림이 30분 늦게 왔습니다. 어느 소비자를 먼저 보나요?
3. `errors-only` 프로필로 띄우면 트레이싱 화면은 어떻게 되나요?

<details>
<summary>답</summary>

1. 멈춘 직후부터 약 2시간치(보존 3시간을 넘긴 앞부분)가 처리 전에 Kafka에서 지워집니다. Relay가 이미 200을 돌려줬으므로 SDK와 클라이언트 리포트에는 흔적이 없습니다. 앱 쪽 독립 카운터와 비교해야 압니다.
2. 후처리 포워더(`post-process-forwarder-errors`)와 taskworker입니다. 검색이 된다는 것은 Snuba 저장까지는 끝났다는 뜻입니다.
3. 스팬 처리 컨테이너(`process-spans`, `snuba-eap-items-consumer` 등)가 `feature-complete` 프로필이라 뜨지 않으므로 스팬은 저장되지 않습니다.

</details>
