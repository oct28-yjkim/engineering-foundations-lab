# Azure 05. Azure Monitor — Log Analytics·진단 설정·KQL·Metric alert·Activity log

[← Azure 04](04-postgresql.md) · [Azure 코스](../README.md) · [공통 강의 05](../../shared/lessons/05-observability.md) · [다음: Azure 06 비용 →](06-cost.md)

PostgreSQL의 CPU 지표는 보이는데 Log Analytics에서 로그를 찾을 수 없다면 **진단 설정**부터 확인하세요. 04강의 서버 로그를 워크스페이스로 보내 KQL로 검색하고 CPU 경보를 이메일로 받아 봅니다. 서버 설정을 변경한 사람은 Activity log에서 찾습니다.

## 1. Azure에서의 이름

| 공통 개념 | Azure |
| --- | --- |
| 지표 | Azure Monitor Metrics (예: PostgreSQL `cpu_percent`, 플랫폼 지표는 기본 수집·93일) |
| 로그 저장소 | **Log Analytics workspace** |
| 로그 보내기 | **Diagnostic settings** (리소스별, 카테고리 선택) |
| 로그 쿼리 | **KQL** (Kusto Query Language) |
| 경보 → 알림 | Metric alert / Log search alert → **Action group** |
| 감사 | **Activity log** (구독 수준 컨트롤 플레인 작업, 90일) |
| K8s 관측 | Container insights, Azure Monitor managed Prometheus |

**그림 5-1. 논리 구조: 지표·로그·경보·Activity log의 경로**

```mermaid
flowchart LR
    PG[("PostgreSQL Flexible")] -- "cpu_percent (자동)" --> MET[("Metrics")]
    PG -- "진단 설정: PostgreSQLLogs" --> LAW[("Log Analytics<br/>efl...-law")]
    MET --> AL["Metric alert cpu>70%"] --> AG["Action group → 이메일"]
    LAW --> KQL["KQL 쿼리"]
    ARM["Azure Resource Manager 작업"] --> ACT[("Activity log")]
```

**그림 5-2. 물리 구조: 리소스 그룹 안 관측 저장소**

```mermaid
flowchart TB
    subgraph RG["리소스 그룹 efl...-rg (eastus)"]
        PG["PostgreSQL Flexible (04)"]
        DIAG["진단 설정"]
        LAW[("Log Analytics 작업 영역<br/>efl...-law")]
        AG["Action group"]
    end
    METRICS[("Azure Monitor 지표<br/>플랫폼 저장소")]
    ACTLOG[("Activity log<br/>구독 단위 90일")]
    MAIL["이메일"]
    PG -->|"cpu_percent 자동"| METRICS
    DIAG -->|"PostgreSQLLogs 전송"| LAW
    PG -.->|"설정 대상"| DIAG
    METRICS -->|"경보 규칙 일치"| AG
    AG -->|"발송"| MAIL
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class PG,DIAG,AG proc
    class LAW,METRICS,ACTLOG store
    class MAIL ext
```

## 2. 실습 비용

| 리소스 | 요금(미국 동부) | 무료 혜택 | 공식 요금 |
| --- | --- | --- | --- |
| Log Analytics 수집 (Analytics 로그, 종량제) | GB당 약 $2.3 | **결제 계정당 월 5GB 무료**, 보존 31일까지 무료 | [Azure Monitor 요금](https://azure.microsoft.com/pricing/details/monitor/) |
| 플랫폼 지표·Activity log 조회 | 무료 | — | 같은 페이지 |
| Metric alert | 지표 시계열당 월 약 $0.10 | — | 같은 페이지 |
| Action group 이메일 | 월 1,000건 무료 | — | 같은 페이지 |

PostgreSQL 로그 몇 시간 분량은 수 MB라 **무료 범위**입니다. Container insights(AKS 전체 로그)는 양이 많아 하루 수백 MB가 될 수 있어 선택으로 둡니다.

## 3. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　문제가 발생한 시각 → 지표와 로그에 함께 나타난 변화

1. **Skydive에 요청** “이 실습에서 ‘문제가 발생한 시각’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 5-1. 지표 보기’입니다.
3. **결과 확인** **지표와 로그에 함께 나타난 변화**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 새 리소스를 만들고 로그가 Log Analytics에 안 보입니다. 가장 먼저 확인할 것은?

실행기 계획 · 기본 제외 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/azure/labs/env.sh
echo "$PG $PGHOST"
EMAIL="${LAB_EMAIL:-you@example.com}"   # 본인 이메일: export LAB_EMAIL=... 또는 직접 바꿈
PG_ID=$(az postgres flexible-server show -g "$RG" -n "$PG" --query id -o tsv)
az extension add --name log-analytics --upgrade     # az monitor log-analytics query 명령은 확장에 있음
```

### LAB 5-1. 지표 보기

<!-- lab: paid tier=cloud -->
```bash
az monitor metrics list-definitions --resource "$PG_ID" --query '[].name.value' -o tsv | head -20
az monitor metrics list --resource "$PG_ID" --metric cpu_percent active_connections storage_percent \
  --interval PT1M --offset 30m --aggregation Average \
  --query 'value[].{metric:name.value, last:timeseries[0].data[-1].average}' -o table
```

### LAB 5-2. Log Analytics 워크스페이스와 진단 설정

<!-- lab: paid tier=cloud -->
```bash
LAW="$PREFIX-law"; lab_save LAW "$LAW"
az monitor log-analytics workspace create -g "$RG" -n "$LAW" --location "$LOCATION" \
  --retention-time 30 --tags $TAGS
LAW_ID=$(az monitor log-analytics workspace show -g "$RG" -n "$LAW" --query id -o tsv)
LAW_GUID=$(az monitor log-analytics workspace show -g "$RG" -n "$LAW" --query customerId -o tsv)
lab_save LAW_ID "$LAW_ID"; lab_save LAW_GUID "$LAW_GUID"

az monitor diagnostic-settings categories list --resource "$PG_ID" --query '[].{name:name, type:categoryType}' -o table
az monitor diagnostic-settings create -n to-law --resource "$PG_ID" --workspace "$LAW_ID" \
  --logs '[{"category":"PostgreSQLLogs","enabled":true}]' \
  --metrics '[{"category":"AllMetrics","enabled":false}]'
```

### LAB 5-3. 로그를 만들고 KQL로 찾기

<!-- lab: paid tier=cloud -->
```bash
export PGPASSWORD="$PGPASS_LAB" PGUSER=efladmin PGDATABASE=postgres PGSSLMODE=require
psql -h "$PGHOST" -c "select * from no_such_table;" 2>/dev/null
psql -h "$PGHOST" -c "select pg_sleep(1);"                 # 04에서 켠 log_min_duration_statement=500 → 느린 쿼리 로그
sleep 600                                                   # 첫 수집은 5~15분 걸림

az monitor log-analytics query -w "$LAW_GUID" --analytics-query '
AzureDiagnostics
| where ResourceProvider == "MICROSOFT.DBFORPOSTGRESQL" and Category == "PostgreSQLLogs"
| where errorLevel_s == "ERROR" or Message has "duration"
| project TimeGenerated, errorLevel_s, Message
| order by TimeGenerated desc
| take 10' -o table
```

리소스에 따라 `AzureDiagnostics`(공용 테이블) 또는 리소스 전용 테이블(예: `PGSQLServerLogs`)에 쌓입니다. 비어 있으면 `search "no_such_table" | take 5`로 어느 테이블에 들어갔는지 찾습니다.

### LAB 5-4. Action group과 Metric alert

<!-- lab: paid tier=cloud -->
```bash
az monitor action-group create -g "$RG" -n "$PREFIX-ag" --short-name efl \
  --action email me "$EMAIL" --tags $TAGS
AG_ID=$(az monitor action-group show -g "$RG" -n "$PREFIX-ag" --query id -o tsv)

az monitor metrics alert create -g "$RG" -n "$PREFIX-pg-cpu" --scopes "$PG_ID" \
  --condition "avg cpu_percent > 70" --window-size 5m --evaluation-frequency 1m \
  --severity 3 --action "$AG_ID" --description "efl lab cpu" --tags $TAGS

psql -h "$PGHOST" -c "select count(*) from generate_series(1,800000000);" >/dev/null &
sleep 420; wait
az monitor metrics alert show -g "$RG" -n "$PREFIX-pg-cpu" --query '{enabled:enabled, severity:severity}'
az monitor activity-log list --resource-group "$RG" --offset 30m \
  --query "[?category.value=='Alert'].{time:eventTimestamp, status:status.value, name:operationName.localizedValue}" -o table
```

Action group을 만들면 "Azure Monitor 작업 그룹에 추가됨" 메일이 오고, 경보가 발생하면 "Fired" 메일이 옵니다.

### LAB 5-5. Activity log — 누가 무엇을 바꿨나

<!-- lab: paid tier=cloud -->
```bash
az monitor activity-log list --resource-group "$RG" --offset 6h \
  --query "[?contains(operationName.value,'DBforPostgreSQL')].{time:eventTimestamp, op:operationName.localizedValue, status:status.value, caller:caller}" -o table
```

서버 생성·복원·파라미터 변경·재시작이 호출자와 함께 보입니다. `DROP TABLE` 같은 SQL은 Activity log가 아니라 5-3의 DB 로그(또는 pgaudit 확장)에 있습니다.

### LAB 5-6. (선택, 03 클러스터가 있을 때) Container insights

<!-- lab: paid tier=cloud -->
```bash
az aks enable-addons -g "$RG" -n "$CLUSTER" -a monitoring --workspace-resource-id "$LAW_ID"
sleep 600
az monitor log-analytics query -w "$LAW_GUID" --analytics-query '
KubePodInventory | where TimeGenerated > ago(15m)
| summarize pods=dcount(Name) by Namespace, PodStatus | order by pods desc' -o table
az aks disable-addons -g "$RG" -n "$CLUSTER" -a monitoring     # 수집량이 많으므로 끄기
```

## 4. 정리

<!-- lab: paid tier=cloud -->
```bash
az monitor metrics alert delete -g "$RG" -n "$PREFIX-pg-cpu"
az monitor action-group delete -g "$RG" -n "$PREFIX-ag"
az monitor diagnostic-settings delete -n to-law --resource "$PG_ID"
az monitor log-analytics workspace delete -g "$RG" -n "$LAW" --force --yes
```

## 5. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 진단 설정 없음 = 로그 없음 | 리소스 로그는 기본으로 아무 데도 저장되지 않음 |
| 첫 수집 지연 | 워크스페이스로 첫 로그가 오기까지 5~15분 |
| 워크스페이스 삭제 | 기본은 14일 일시 삭제(같은 이름 재생성 불가) → `--force`로 즉시 삭제 |
| Activity log 범위 | 컨트롤 플레인(생성·변경·삭제)만. 데이터 접근은 리소스 로그 |

## 6. 문제 해결

| 증상 | 확인 |
| --- | --- |
| KQL 결과 0 | 대기 시간, 테이블 이름(`search` 로 찾기), 진단 설정 카테고리 |
| 경보가 안 울림 | 지표 이름(`list-definitions`), 창 크기 vs 부하 시간, Action group 연결 |
| `'query' is misspelled or not recognized` | 확장 미설치 → `az extension add --name log-analytics` |

## 7. 확인 문제

1. 새 리소스를 만들고 로그가 Log Analytics에 안 보입니다. 가장 먼저 확인할 것은?
2. 서버를 누가 재시작했는지와 누가 테이블을 지웠는지는 각각 어디서 찾나요?
