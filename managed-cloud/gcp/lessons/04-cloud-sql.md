# GCP 04. Cloud SQL for PostgreSQL — 생성·백업·PITR 클론·재시작

[← GCP 03](03-gke.md) · [GCP 코스](../README.md) · [공통 강의 04](../../shared/lessons/04-database.md) · [다음: GCP 05 관측 →](05-observability.md)

실수로 지운 테이블을 복구하려면 Cloud SQL에서 **삭제 직전 상태의 복제본**을 만듭니다. `db-f1-micro` 인스턴스에 행을 넣고 테이블을 지운 뒤, 새 인스턴스에 그 행이 남아 있는지 확인합니다.

## 1. GCP에서의 이름

| 공통 개념 | Cloud SQL |
| --- | --- |
| 인스턴스 | Cloud SQL instance (에디션: Enterprise / Enterprise Plus) |
| 크기 | 공유 코어 `db-f1-micro`·`db-g1-small`(SLA 없음) / 전용 코어 `db-custom-CPU-MEM` |
| 네트워크 노출 | 공인 IP + **authorized networks** / 사설 IP(Private Service Access) / Cloud SQL Auth Proxy |
| 자동 백업 | 일일 백업 + 트랜잭션 로그 보존(PITR) |
| 시점 복구 | `gcloud sql instances clone --point-in-time` → **새 인스턴스** |
| HA | `--availability-type=REGIONAL` (다른 존 대기, 요금 2배) |
| 설정 | Database flags |
| 운영 기록 | `gcloud sql operations list` |

## 2. 구조와 실습 비용 {#2-실습-비용}

**그림 4-1. 물리 구조: Cloud SQL 인스턴스와 백업 저장소**

```mermaid
flowchart LR
    ME["psql (내 IP만 허용)"] -- "공인 IP:5432, TLS" --> P[("efl...-pg<br/>db-f1-micro, us-central1")]
    P -- "매일 백업 + WAL" --> BK[("백업 저장소")]
    BK -- "clone --point-in-time" --> C[("efl...-pg-clone<br/>새 IP")]
```

**그림 4-2. 논리 구조: Cloud SQL 인스턴스와 딸린 객체**

```mermaid
flowchart LR
    INST["인스턴스 efl...-pg<br/>POSTGRES · db-f1-micro"] -->|"설정"| FLAGS["데이터베이스 플래그"]
    INST -->|"접근 허용"| AN["승인된 네트워크<br/>내 IP/32"]
    INST -->|"가짐"| USERS["사용자 · 데이터베이스"]
    INST -->|"매일"| BK["자동 백업 + PITR 로그"]
    BK -->|"clone --point-in-time"| CLONE["새 인스턴스 efl...-pg-clone"]
    INST -->|"옵션"| HA["REGIONAL 가용성 (대기본)"]
```

### 실습 비용

| 리소스 | 요금(us-central1, Enterprise) | 무료 혜택 | 공식 요금 |
| --- | --- | --- | --- |
| db-f1-micro | **$0.0105/시간** (HA $0.021) | 체험 크레딧 | [Cloud SQL 요금](https://cloud.google.com/sql/pricing) |
| SSD 스토리지 10GB | GiB당 월 약 $0.17 → 시간당 약 $0.0023 | — | 같은 페이지 |
| 백업 | 사용량 기준 GiB당 월 약 $0.08 (실습량 미미) | — | 같은 페이지 |
| 유휴 IPv4 | $0.01/시간 | — | 같은 페이지 네트워크 항목 |

원본 + 클론을 1시간씩 쓰면 약 **$0.03**입니다. 생성(약 10분)·클론(약 10분) 시간도 과금됩니다.

## 3. 장애 전환 흐름과 준비 {#3-준비}

비용 없이 연습하려면 [관리형 DB 전환 기록](../../../databases/shared/db-practice/managed.md)을 사용합니다. 아래 시간은 합성 기록의 값입니다. 이 경로에서는 이후의 클라우드 생성 명령을 실행하지 않습니다.

**그림 4-3. 동작 흐름: 연결 복구와 주문 확인 시점**

```mermaid
sequenceDiagram
    participant A as 주문 앱
    participant B as Cloud SQL Auth Proxy
    participant C as 전환 후 기본 DB
    Note over A,B: 시점 0, 기존 세션 단절
    A->>B: 기존 애플리케이션 연결을 폐기하고 다시 접속
    B-->>A: 시점 2, 연결 성공
    A->>C: 새 세션으로 쓰기 역할과 요청 키 9 확인
    C-->>A: 시점 5, 주문 한 건과 금액 700 확인
```

프록시 프로세스가 동작해도 DB 세션이 끊길 수 있습니다. REGIONAL 구성에서 장애 전환이 일어난 경우와 별도 읽기 복제본이 최신 주문을 따라잡은 경우를 나눠 판정합니다.

연결 복구만 측정하면 업무가 복구되기까지의 3단위가 빠집니다. 주문 9번의 응답을 받지 못했다면 같은 키와 금액으로 원장을 먼저 대조하세요. 아래 유료 실습의 인스턴스 재시작·시점 복구와 이 기록의 장애 전환을 별도로 평가합니다.

### 클라우드 실습 준비

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/gcp/labs/env.sh
command -v psql || sudo apt-get install -y postgresql-client
SQL="$PREFIX-pg"; lab_save SQL "$SQL"
if [ -z "${PGPASS_LAB:-}" ]; then lab_save PGPASS_LAB "$(od -An -N12 -tx1 /dev/urandom | tr -d ' \n')"; fi
chmod 600 "$LAB_VARS"
gcloud sql tiers list --filter="tier~micro|small" --format='table(tier, RAM, DiskQuota)'
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　접속 주체와 DB 연결 경로 → 인증 결과와 조회한 행

1. **Skydive에 요청** “이 실습에서 ‘접속 주체와 DB 연결 경로’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 4-1. 인스턴스 만들기’입니다.
3. **결과 확인** **인증 결과와 조회한 행**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** activation-policy=NEVER로 멈춘 동안 나가는 비용은 무엇인가요?

실행기 계획 · 기본 제외 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 4-1. 인스턴스 만들기

<!-- lab: paid tier=cloud -->
```bash
gcloud sql instances create "$SQL" --region="$REGION" \
  --database-version=POSTGRES_17 --edition=ENTERPRISE --tier=db-f1-micro \
  --storage-type=SSD --storage-size=10 --no-storage-auto-increase \
  --root-password="$PGPASS_LAB" \
  --authorized-networks="$(myip)/32" --ssl-mode=ENCRYPTED_ONLY \
  --backup-start-time=18:00 --enable-point-in-time-recovery --retained-transaction-log-days=1 \
  --maintenance-window-day=SUN --maintenance-window-hour=19 \
  --availability-type=ZONAL                           # 5~12분

# GA gcloud sql 명령에는 라벨 옵션이 없어 Admin API로 붙입니다 (06 비용 집계용)
curl -s -X PATCH -H "Authorization: Bearer $(token)" -H "Content-Type: application/json" \
  "https://sqladmin.googleapis.com/v1/projects/$PROJECT/instances/$SQL" \
  -d "{\"settings\":{\"userLabels\":{\"project\":\"efl-managed-cloud\",\"labid\":\"$LAB_ID\"}}}" | jq -r .status

PGHOST=$(gcloud sql instances describe "$SQL" --format='value(ipAddresses[0].ipAddress)'); lab_save PGHOST "$PGHOST"
gcloud sql instances describe "$SQL" \
  --format='yaml(databaseVersion, settings.tier, settings.backupConfiguration, settings.ipConfiguration.authorizedNetworks, state)'
```

`--enable-point-in-time-recovery`가 있어야 PITR 클론이 됩니다. 시각은 UTC입니다.

### LAB 4-2. 접속하고 데이터 넣기

<!-- lab: paid tier=cloud -->
```bash
export PGPASSWORD="$PGPASS_LAB" PGUSER=postgres PGDATABASE=postgres PGSSLMODE=require
psql -h "$PGHOST" -c "select version();"
psql -h "$PGHOST" <<'SQL'
create table orders(id serial primary key, item text, created_at timestamptz default now());
insert into orders(item) select 'item-' || g from generate_series(1,100) g;
select count(*) from orders;
SQL
```

### LAB 4-3. 사고 재현

<!-- lab: paid tier=cloud -->
```bash
sleep 60
T_GOOD=$(date -u +%Y-%m-%dT%H:%M:%SZ); lab_save T_GOOD "$T_GOOD"; echo "복원 목표: $T_GOOD"
sleep 60
psql -h "$PGHOST" -c "drop table orders;"
```

### LAB 4-4. 시점 클론

<!-- lab: paid tier=cloud -->
```bash
gcloud sql instances clone "$SQL" "$SQL-clone" --point-in-time="$T_GOOD"    # 10분 안팎
CHOST=$(gcloud sql instances describe "$SQL-clone" --format='value(ipAddresses[0].ipAddress)')
psql -h "$CHOST" -c "select count(*), max(created_at) from orders;"           # 100
pg_dump -h "$CHOST" -t orders | psql -h "$PGHOST"                             # 원본에 되돌려 넣기
psql -h "$PGHOST" -c "select count(*) from orders;"
```

클론은 원본의 설정(티어·authorized networks·플래그)을 이어받지만 **IP가 다른 새 인스턴스**입니다.

### LAB 4-5. 백업·운영 기록·플래그

<!-- lab: paid tier=cloud -->
```bash
gcloud sql backups create --instance="$SQL" --description="efl manual"
gcloud sql backups list --instance="$SQL" --format='table(id, type, status, windowStartTime)'
gcloud sql operations list --instance="$SQL" --limit=10 --format='table(operationType, status, startTime)'

# 느린 쿼리 로그 켜기 (주의: --database-flags는 기존 플래그 전체를 대체)
gcloud sql instances patch "$SQL" --database-flags=log_min_duration_statement=500 --quiet
gcloud sql instances describe "$SQL" --format='value(settings.databaseFlags)'
```

### LAB 4-6. 재시작과 멈추기

[14강](../../gcp-reliability/lessons/14-recovery.md)에서 한 번의 성공과 안정적인 복구를 먼저 구분합니다. 재시작 직후 쿼리가 성공해도 아직 재시작이 시작되지 않았을 수 있습니다. [07강 D2](07-incident-drills.md)에서 재시작 전부터 측정하세요.

<!-- lab: paid tier=cloud -->
```bash
gcloud sql instances restart "$SQL" --async
for i in $(seq 1 30); do psql -h "$PGHOST" -tAc "select now()" 2>/dev/null && break || { echo "끊김 $i"; sleep 5; }; done

# 하루 이상 안 쓸 때: 멈추면 인스턴스 요금은 멈추고 스토리지·IP 요금만
gcloud sql instances patch "$SQL" --activation-policy=NEVER --quiet
gcloud sql instances patch "$SQL" --activation-policy=ALWAYS --quiet     # 다시 켜기
```

HA(`REGIONAL`) 인스턴스는 `gcloud sql instances failover "$SQL"`로 대기본 전환을 시험할 수 있습니다(요금 2배라 선택).

## 5. 정리

05 관측에서 이 DB 로그를 보므로 05를 이어서 하면 **클론만** 지웁니다.

<!-- lab: paid tier=cloud -->
```bash
gcloud sql instances delete "$SQL-clone" --quiet
# 05·07까지 끝난 뒤:
gcloud sql instances delete "$SQL" --quiet
gcloud sql instances list
```

Cloud SQL 인스턴스 이름은 **삭제 후 최대 1주일 재사용 불가**입니다. 다시 실습할 때 `LAB_ID`가 같으면 이름을 바꿉니다(`SQL=$PREFIX-pg2`).

## 6. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 공유 코어 | SLA·성능 보장 없음. 학습 전용 |
| `--database-flags` | 덮어쓰기. 기존 플래그를 같이 적어야 유지 |
| 스토리지 자동 증가 | 기본 켜짐 → 줄일 수 없으므로 실습은 끔 |
| 삭제 시 백업 | 인스턴스를 지우면 자동·수동 백업도 함께 사라짐(최종 백업 옵션 별도) |

## 7. 문제 해결

| 증상 | 확인 |
| --- | --- |
| `psql` 타임아웃 | authorized networks에 현재 IP(`myip`), 회사망 프록시 |
| `SSL connection is required` | `PGSSLMODE=require` |
| 클론 `point in time is not within the recovery window` | PITR 비활성 또는 로그 보존 기간 밖 |
| `instance name is already used` | 최근 삭제한 이름 → 다른 이름 |

## 8. 확인 문제

1. `activation-policy=NEVER`로 멈춘 동안 나가는 비용은 무엇인가요?
2. `--retained-transaction-log-days=1`이면 어제 아침으로 PITR이 가능한가요?
