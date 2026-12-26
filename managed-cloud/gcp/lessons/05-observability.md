# GCP 05. Cloud Monitoring·Logging — 알림 정책, 로그 쿼리, 감사 로그

[← GCP 04](04-cloud-sql.md) · [GCP 코스](../README.md) · [공통 강의 05](../../shared/lessons/05-observability.md) · [다음: GCP 06 비용 →](06-cost.md)

04강에서 만든 Cloud SQL의 CPU 사용률은 기본 지표로 볼 수 있습니다. 오류가 몇 번 났는지는 DB 로그에서 해당 항목을 세는 **로그 기반 지표**로 만듭니다. CPU 알림을 이메일로 받고, 같은 시각에 설정이 바뀌었는지 Admin Activity 감사 로그에서 찾습니다.

## 1. GCP에서의 이름

| 공통 개념 | GCP |
| --- | --- |
| 지표 | Cloud Monitoring (지표 타입 예: `cloudsql.googleapis.com/database/cpu/utilization`) |
| 로그 | Cloud Logging (로그 버킷 `_Default` 30일, `_Required` 400일) |
| 로그 쿼리 | Logging query language (`resource.type=... AND severity>=ERROR`) |
| 로그 → 숫자 | Log-based metric (`logging.googleapis.com/user/<이름>`) |
| 경보 → 알림 | Alerting policy → Notification channel |
| 감사 | Cloud Audit Logs: Admin Activity(항상, 무료) / Data Access(기본 꺼짐) / System Event / Policy Denied |
| 로그 내보내기 | Log sink → BigQuery·Storage·Pub/Sub |

**그림 5-1. 논리 구조: 지표·로그·경보·감사 로그의 경로**

```mermaid
flowchart LR
    SQL[("Cloud SQL")] -- "cpu/utilization" --> MON[("Cloud Monitoring")]
    SQL -- "postgres.log" --> LOG[("Cloud Logging _Default")]
    LOG -- "ERROR 세기" --> LBM["log-based metric"] --> MON
    MON --> POL["Alerting policy"] --> CH["Email channel"]
    API["모든 관리 API"] --> AUD[("_Required: Admin Activity 감사 로그")]
```

**그림 5-2. 물리 구조: 프로젝트 안 관측 저장소**

```mermaid
flowchart TB
    subgraph PROJ["프로젝트"]
        SQL["Cloud SQL 인스턴스 (04)"]
        MON[("Cloud Monitoring<br/>지표 시계열")]
        subgraph LOGB["Cloud Logging 로그 버킷"]
            DEF[("_Default<br/>보존 30일")]
            REQ[("_Required<br/>감사 로그 400일")]
        end
        POLICY["알림 정책 평가"]
    end
    MAIL["이메일 채널"]
    SQL -->|"cpu/utilization"| MON
    SQL -->|"postgres.log"| DEF
    POLICY -->|"읽기"| MON
    POLICY -->|"발송"| MAIL
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class SQL,POLICY proc
    class MON,DEF,REQ store
    class MAIL ext
```

## 2. 실습 비용

| 리소스 | 요금 | 무료 혜택 | 공식 요금 |
| --- | --- | --- | --- |
| 로그 수집 | GiB당 $0.50 | **프로젝트당 월 50GiB 무료** | [Observability 요금](https://cloud.google.com/stackdriver/pricing) |
| Google Cloud 기본 지표 | 무료 | — | 같은 페이지 |
| 사용자 지정·로그 기반 지표 | 수집량 MiB 기준 (월 150MiB 무료) | 무료 범위 | 같은 페이지 |
| 알림 정책 | 공식 문서상 과금 개시는 2027-09-01 이후 예정 | 실행 전 최신 일정 확인 | [알림 요금](https://cloud.google.com/products/observability/pricing) |
| Admin Activity 감사 로그 | 무료 | — | [Cloud Audit Logs](https://cloud.google.com/logging/docs/audit) |

이 LAB의 추가 비용은 **0원~수 센트**입니다. 04 DB가 켜져 있는 동안의 요금은 별도입니다.

## 3. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　오류가 발생한 시각 → 지표 변화와 대응하는 로그

1. **Skydive에 요청** “이 실습에서 ‘오류가 발생한 시각’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 5-1. 지표 보기 (Monitoring API)’입니다.
3. **결과 확인** **지표 변화와 대응하는 로그**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** Admin Activity 감사 로그를 끌 수 없는 이유와, Data Access 로그를 켤 때의 비용 위험은?

실행기 계획 · 기본 제외 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/gcp/labs/env.sh
echo "$SQL $PGHOST"
EMAIL="${LAB_EMAIL:-you@example.com}"   # 본인 이메일: export LAB_EMAIL=... 또는 직접 바꿈
```

### LAB 5-1. 지표 보기 (Monitoring API)

<!-- lab: paid tier=cloud -->
```bash
NOW=$(date -u +%FT%TZ); AGO=$(date -u -d '-30 min' +%FT%TZ)
curl -s -H "Authorization: Bearer $(token)" -G \
  "https://monitoring.googleapis.com/v3/projects/$PROJECT/timeSeries" \
  --data-urlencode "filter=metric.type=\"cloudsql.googleapis.com/database/cpu/utilization\" AND resource.labels.database_id=\"$PROJECT:$SQL\"" \
  --data-urlencode "interval.startTime=$AGO" --data-urlencode "interval.endTime=$NOW" \
  | jq -r '.timeSeries[0].points[:5][] | [.interval.endTime, .value.doubleValue] | @tsv'
```

`database_id` 레이블은 `프로젝트:인스턴스` 형식입니다. 콘솔의 Metrics Explorer에서 같은 지표를 그래프로 볼 수 있습니다.

### LAB 5-2. 이메일 알림 채널

<!-- lab: paid tier=cloud -->
```bash
CHANNEL=$(curl -s -X POST -H "Authorization: Bearer $(token)" -H "Content-Type: application/json" \
  "https://monitoring.googleapis.com/v3/projects/$PROJECT/notificationChannels" \
  -d "{\"type\":\"email\",\"displayName\":\"efl-email\",\"labels\":{\"email_address\":\"$EMAIL\"}}" | jq -r .name)
lab_save CHANNEL "$CHANNEL"; echo "$CHANNEL"
```

`gcloud beta monitoring channels create`로도 만들 수 있습니다(beta 구성 요소 필요). 이메일 채널은 확인 절차 없이 바로 씁니다.

### LAB 5-3. CPU 알림 정책

<!-- lab: paid tier=cloud -->
```bash
cat > /tmp/policy.json <<EOF
{
  "displayName": "efl cloudsql cpu > 70%",
  "combiner": "OR",
  "conditions": [{
    "displayName": "cpu > 0.7 for 3m",
    "conditionThreshold": {
      "filter": "resource.type=\"cloudsql_database\" AND metric.type=\"cloudsql.googleapis.com/database/cpu/utilization\" AND resource.labels.database_id=\"$PROJECT:$SQL\"",
      "comparison": "COMPARISON_GT", "thresholdValue": 0.7, "duration": "180s",
      "aggregations": [{"alignmentPeriod": "60s", "perSeriesAligner": "ALIGN_MEAN"}]
    }
  }],
  "notificationChannels": ["$CHANNEL"],
  "alertStrategy": {"autoClose": "1800s"}
}
EOF
gcloud monitoring policies create --policy-from-file=/tmp/policy.json
gcloud monitoring policies list --format='table(name.basename(), displayName, enabled)'
```

부하를 걸어 알림을 받아 봅니다.

<!-- lab: paid tier=cloud -->
```bash
export PGPASSWORD="$PGPASS_LAB" PGUSER=postgres PGDATABASE=postgres PGSSLMODE=require
psql -h "$PGHOST" -c "select count(*) from generate_series(1,800000000);" >/dev/null &
sleep 300; wait
```

db-f1-micro는 공유 코어라 쿼리 하나로도 CPU 지표가 1.0 가까이 올라갑니다. 4~6분 뒤 "efl cloudsql cpu > 70%" 메일이 옵니다.

### LAB 5-4. 로그 쿼리와 로그 기반 지표

<!-- lab: paid tier=cloud -->
```bash
psql -h "$PGHOST" -c "select * from no_such_table;" 2>/dev/null
sleep 60
gcloud logging read "resource.type=\"cloudsql_database\" AND resource.labels.database_id=\"$PROJECT:$SQL\" AND severity>=ERROR" \
  --freshness=30m --limit=5 --format='table(timestamp, severity, textPayload)'

gcloud logging metrics create "$PREFIX-pg-errors" \
  --description="Cloud SQL ERROR log count" \
  --log-filter="resource.type=\"cloudsql_database\" AND severity>=ERROR"
gcloud logging metrics list --format='table(name, filter)'
```

로그 기반 지표는 **만든 이후의 로그만** 셉니다. 이 지표에도 5-3처럼 알림 정책을 걸 수 있습니다(`metric.type="logging.googleapis.com/user/<이름>"`).

### LAB 5-5. 감사 로그 — 누가 DB를 바꿨나

<!-- lab: paid tier=cloud -->
```bash
gcloud logging read \
  "logName=\"projects/$PROJECT/logs/cloudaudit.googleapis.com%2Factivity\" AND protoPayload.serviceName=\"cloudsql.googleapis.com\"" \
  --freshness=6h --limit=20 \
  --format='table(timestamp, protoPayload.methodName, protoPayload.authenticationInfo.principalEmail)'
```

`cloudsql.instances.create`, `cloudsql.instances.clone`, `cloudsql.instances.update`(플래그 변경)가 보입니다. SQL 문(`DROP TABLE`)은 감사 로그가 아니라 DB 로그(또는 `cloudsql.enable_pgaudit` 플래그)에서 찾습니다.

### LAB 5-6. 로그 보존 기간 확인

<!-- lab: paid tier=cloud -->
```bash
gcloud logging buckets list --location=global --format='table(name.basename(), retentionDays, locked)'
```

`_Default` 30일, `_Required` 400일(변경 불가)입니다. 더 오래 보관하려면 보존 기간을 늘리거나(추가 요금) 싱크로 Storage에 내보냅니다.

## 4. 정리

<!-- lab: paid tier=cloud -->
```bash
for p in $(gcloud monitoring policies list --filter='displayName~"^efl"' --format='value(name)'); do
  gcloud monitoring policies delete "$p" --quiet; done
curl -s -X DELETE -H "Authorization: Bearer $(token)" "https://monitoring.googleapis.com/v3/$CHANNEL?force=true"
gcloud logging metrics delete "$PREFIX-pg-errors" --quiet
```

## 5. 제약·함정

| 함정 | 설명 |
| --- | --- |
| Data Access 감사 로그 | 기본 꺼짐(BigQuery 제외). 켜면 양이 많아 비용 증가 |
| 지표 지연 | Cloud SQL 지표는 1~3분 늦음 |
| 로그 쿼리 문법 | `AND`·`OR`는 대문자, 문자열 비교는 따옴표, `:`는 포함(has) |
| 알림 정책 필터 | `resource.type`을 빼면 정책 생성이 거부될 수 있음 |

## 6. 문제 해결

| 증상 | 확인 |
| --- | --- |
| 정책 생성 `Field ... had an invalid value` | JSON의 지표 타입·필터 따옴표, `duration` 형식(`"180s"`) |
| 알림이 안 옴 | 채널이 정책에 연결됐나(`gcloud monitoring policies describe`), 스팸함 |
| 로그가 안 보임 | `resource.labels.database_id` 형식, `--freshness` |

## 7. 확인 문제

1. Admin Activity 감사 로그를 끌 수 없는 이유와, Data Access 로그를 켤 때의 비용 위험은?
2. 로그 기반 지표를 오늘 만들면 어제의 ERROR 수도 그래프에 나오나요?
