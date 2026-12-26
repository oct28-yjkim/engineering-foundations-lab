# Azure 04. Azure Database for PostgreSQL — 생성·PITR 복원·파라미터·stop/start

[← Azure 03](03-aks.md) · [Azure 코스](../README.md) · [공통 강의 04](../../shared/lessons/04-database.md) · [다음: Azure 05 Monitor →](05-monitor.md)

테이블을 잘못 지웠다면 삭제한 시각을 먼저 확인합니다. Azure Database for PostgreSQL의 시점 복원 기능은 삭제 직전 상태로 **새 서버**를 만듭니다. Burstable B1ms Flexible Server에 데이터를 넣고 삭제한 뒤 복원 결과를 대조합니다. 무료 계정의 12개월 혜택은 실습 전에 적용 여부를 확인하세요.

## 1. Azure에서의 이름

| 공통 개념 | Azure Database for PostgreSQL |
| --- | --- |
| 인스턴스 | **Flexible Server** (옛 Single Server는 종료됨) |
| 크기 | 계층 Burstable(B) / General Purpose(D) / Memory Optimized(E) + SKU |
| 네트워크 노출 | 공용 액세스 + **방화벽 규칙** / 사설 액세스(VNet 통합, 위임 서브넷) / Private Endpoint |
| 자동 백업 | 매일 스냅샷 + WAL, 보존 7~35일 |
| 시점 복구 | `az postgres flexible-server restore` → **새 서버** |
| HA | 영역 중복 / 동일 영역 (`--zonal-resiliency`), **Burstable 불가** |
| 설정 | Server parameters |
| 멈추기 | `stop` (최대 7일, 이후 자동 시작) |

## 2. 구조와 실습 비용 {#2-실습-비용}

**그림 4-1. 물리 구조: Flexible Server와 백업 저장소**

```mermaid
flowchart LR
    ME["psql (방화벽: 내 IP)"] -- "efl...-pg.postgres.database.azure.com:5432" --> P[("efl...-pg<br/>B1ms, 32GB")]
    P -- "스냅샷 + WAL" --> BK[("백업 (보존 7일)")]
    BK -- "restore --restore-time" --> R[("efl...-pg-restored<br/>새 FQDN")]
```

**그림 4-2. 논리 구조: Flexible Server와 딸린 객체**

```mermaid
flowchart LR
    SRV["Flexible Server efl...-pg<br/>B1ms · 32GB"] -->|"규칙"| FW["방화벽 규칙<br/>내 IP"]
    SRV -->|"설정"| PARAM["서버 매개변수"]
    SRV -->|"가짐"| DBS["데이터베이스 · 관리자"]
    SRV -->|"자동"| BK["백업 보존 7일"]
    BK -->|"restore --restore-time"| NEW["새 서버 efl...-pg-restored"]
    SRV -->|"옵션"| HA["영역 중복 HA"]
```

### 실습 비용

| 리소스 | 요금 | 무료 혜택 | 공식 요금 |
| --- | --- | --- | --- |
| Burstable B1ms (1 vCore, 2GiB) | 시간당 약 2센트 안팎(리전별) | **무료 계정 12개월: B1ms 750시간 + 스토리지 32GB + 백업 32GB** | [PostgreSQL Flexible Server 요금](https://azure.microsoft.com/pricing/details/postgresql/flexible-server/) · [무료 서비스](https://azure.microsoft.com/pricing/free-services/) |
| 스토리지 32GB (Premium SSD) | GiB당 월 약 $0.115 | 위 무료 범위 | 같은 페이지 |
| 백업 스토리지 | 프로비저닝한 스토리지 크기까지 추가 요금 없음 | — | 같은 페이지 |

**복원 서버도 B1ms 시간을 씁니다.** 원본 + 복원본을 동시에 켜면 무료 750시간을 두 배 속도로 씁니다(한 달 750시간 = 서버 1대 상시). 무료 계정이 아니면 원본 + 복원 1시간에 약 $0.05입니다. 단가는 06 LAB의 Retail Prices API로 확인합니다.

## 3. 장애 전환 흐름과 준비 {#3-준비}

비용 없이 연습하려면 [관리형 DB 전환 기록](../../../databases/shared/db-practice/managed.md)을 사용합니다. 아래 시간은 합성 기록의 값입니다. 이 경로에서는 이후의 클라우드 생성 명령을 실행하지 않습니다.

**그림 4-3. 동작 흐름: 연결 복구와 주문 확인 시점**

```mermaid
sequenceDiagram
    participant A as 주문 앱
    participant B as Flexible Server 주소
    participant C as 새 주 서버
    Note over A,B: 시점 0, 기존 세션 단절
    A->>B: 서버 이름을 다시 해석하고 새 연결 요청
    B-->>A: 시점 2, 연결 성공
    A->>C: 새 세션으로 쓰기 역할과 요청 키 9 확인
    C-->>A: 시점 5, 주문 한 건과 금액 700 확인
```

영역 중복 구성과 같은 영역 구성을 비교합니다. 후자의 두 서버가 한 영역을 함께 잃는 상황에서는 그 영역 안에서 주 서버만 바꾸는 것으로 서비스를 복구할 수 없습니다.

연결 복구만 측정하면 업무가 복구되기까지의 3단위가 빠집니다. 주문 9번의 응답을 받지 못했다면 같은 키와 금액으로 원장을 먼저 대조하세요. 아래 유료 실습의 인스턴스 재시작·시점 복구와 이 기록의 장애 전환을 별도로 평가합니다.

### 클라우드 실습 준비

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/azure/labs/env.sh
command -v psql || sudo apt-get install -y postgresql-client
PG="$PREFIX-pg"; lab_save PG "$PG"
if [ -z "${PGPASS_LAB:-}" ]; then lab_save PGPASS_LAB "Efl-$(od -An -N10 -tx1 /dev/urandom | tr -d ' \n')"; fi
chmod 600 "$LAB_VARS"
az postgres flexible-server list-skus --location "$LOCATION" \
  --query "[0].supportedServerEditions[?name=='Burstable'].supportedServerSkus[].name | [0]" -o tsv | head -5
```

비밀번호는 대문자·소문자·숫자·특수문자 중 3종 이상이어야 해서 `Efl-` 접두를 붙였습니다.

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　DB 방화벽과 인증 조건 → 연결 여부와 쿼리 결과

1. **Skydive에 요청** “이 실습에서 ‘DB 방화벽과 인증 조건’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 4-1. 서버 만들기’입니다.
3. **결과 확인** **연결 여부와 쿼리 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 복원본과 원본을 한 달 내내 같이 켜 두면 무료 750시간으로 충분한가요?

실행기 계획 · 기본 제외 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 4-1. 서버 만들기

<!-- lab: paid tier=cloud -->
```bash
az postgres flexible-server create -g "$RG" -n "$PG" --location "$LOCATION" \
  --tier Burstable --sku-name Standard_B1ms --storage-size 32 --version 17 \
  --admin-user efladmin --admin-password "$PGPASS_LAB" \
  --public-access "$(myip)" --backup-retention 7 --zonal-resiliency Disabled \
  --tags $TAGS --yes                                         # 5~10분
PGHOST=$(az postgres flexible-server show -g "$RG" -n "$PG" --query fullyQualifiedDomainName -o tsv); lab_save PGHOST "$PGHOST"
az postgres flexible-server show -g "$RG" -n "$PG" \
  --query '{state:state, ver:version, sku:sku.name, backup:backup, ha:highAvailability.mode}' -o json
az postgres flexible-server firewall-rule list -g "$RG" -s "$PG" -o table
```

### LAB 4-2. 접속하고 데이터 넣기

<!-- lab: paid tier=cloud -->
```bash
export PGPASSWORD="$PGPASS_LAB" PGUSER=efladmin PGDATABASE=postgres PGSSLMODE=require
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
T_GOOD=$(date -u +%Y-%m-%dT%H:%M:%S+00:00); lab_save T_GOOD "$T_GOOD"; echo "복원 목표: $T_GOOD"
sleep 60
psql -h "$PGHOST" -c "drop table orders;"
```

### LAB 4-4. 시점 복원 (새 서버)

<!-- lab: paid tier=cloud -->
```bash
sleep 300                                                   # WAL이 백업 저장소로 올라갈 시간
az postgres flexible-server restore -g "$RG" -n "$PG-restored" --source-server "$PG" \
  --restore-time "$T_GOOD"                                  # 10분 안팎
RHOST=$(az postgres flexible-server show -g "$RG" -n "$PG-restored" --query fullyQualifiedDomainName -o tsv)
az postgres flexible-server firewall-rule list -g "$RG" -s "$PG-restored" -o table   # 원본 규칙이 복사됐는지
az postgres flexible-server firewall-rule create -g "$RG" -s "$PG-restored" -n myip \
  --start-ip-address "$(myip)" --end-ip-address "$(myip)" 2>/dev/null || true
psql -h "$RHOST" -c "select count(*), max(created_at) from orders;"      # 100
pg_dump -h "$RHOST" -t orders | psql -h "$PGHOST"
psql -h "$PGHOST" -c "select count(*) from orders;"
```

### LAB 4-5. 백업·파라미터·유지보수 창

<!-- lab: paid tier=cloud -->
```bash
az postgres flexible-server backup list -g "$RG" -s "$PG" -o table
az postgres flexible-server backup create -g "$RG" -s "$PG" -n efl-manual-1
az postgres flexible-server parameter set -g "$RG" -s "$PG" --name log_min_duration_statement --value 500
az postgres flexible-server parameter show -g "$RG" -s "$PG" --name log_min_duration_statement \
  --query '{value:value, source:source, restartRequired:isConfigPendingRestart}' -o json
az postgres flexible-server update -g "$RG" -n "$PG" --maintenance-window "Sun:19:0"
az postgres flexible-server show -g "$RG" -n "$PG" --query maintenanceWindow
```

유지보수 창 시각은 UTC입니다(일요일 19:00 UTC = 월요일 04:00 KST).

### LAB 4-6. 재시작과 멈추기

<!-- lab: paid tier=cloud -->
```bash
az postgres flexible-server restart -g "$RG" -n "$PG" &          # 재시작 동안 아래 루프로 끊김 관찰
sleep 10; for i in $(seq 1 30); do psql -h "$PGHOST" -tAc "select now()" 2>/dev/null && break || { echo "끊김 $i"; sleep 5; }; done; wait

az postgres flexible-server stop -g "$RG" -n "$PG"           # 컴퓨트 과금 중단 (스토리지는 과금)
az postgres flexible-server show -g "$RG" -n "$PG" --query state -o tsv   # Stopped
az postgres flexible-server start -g "$RG" -n "$PG"
```

멈춘 서버는 **7일 뒤 자동으로 시작**됩니다. 오래 안 쓰면 지우는 편이 확실합니다. HA를 켠 General Purpose 서버라면 `az postgres flexible-server restart --failover Forced`로 대기본 전환을 시험할 수 있습니다.

## 5. 정리

05 Monitor에서 이 서버를 보므로 05를 이어서 하면 **복원본만** 지웁니다.

<!-- lab: paid tier=cloud -->
```bash
az postgres flexible-server delete -g "$RG" -n "$PG-restored" --yes
# 05·07까지 끝난 뒤:
az postgres flexible-server delete -g "$RG" -n "$PG" --yes
az postgres flexible-server list -g "$RG" -o table
```

## 6. 제약·함정

| 함정 | 설명 |
| --- | --- |
| Burstable HA 불가 | HA 실습은 General Purpose 이상(요금 수 배) |
| 서버 이름 | `postgres.database.azure.com` 하위 이름이라 전 세계 유일 |
| 사설 ↔ 공용 전환 | 생성 후 네트워크 방식(공용/VNet 통합)은 바꿀 수 없음 |
| 무료 750시간 | 구독 전체 B1ms 합산. 복원본·두 번째 서버도 차감 |
| 스토리지 축소 불가 | 32GB로 시작 |

## 7. 문제 해결

| 증상 | 확인 |
| --- | --- |
| `psql` 타임아웃 | 방화벽 규칙의 IP(`myip`가 바뀌었나), 회사망 5432 차단 |
| 생성 `location is restricted` | 무료 구독 지역 제한 → `export LOCATION=eastus2` 등으로 바꾸고 재시도 |
| 복원 `restore time is invalid` | 너무 최근 시각(백업 반영 전) 또는 보존 기간 밖 |
| 파라미터가 안 바뀜 | 정적 파라미터는 재시작 필요(`isConfigPendingRestart`) |

## 8. 확인 문제

1. 복원본과 원본을 한 달 내내 같이 켜 두면 무료 750시간으로 충분한가요?
2. `stop`해 둔 서버가 8일 뒤 비용을 내고 있다면 왜인가요?
