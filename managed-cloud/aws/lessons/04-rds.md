# AWS 04. RDS for PostgreSQL — 생성·스냅샷·시점 복구(PITR)

[← AWS 03](03-eks.md) · [AWS 코스](../README.md) · [공통 강의 04](../../shared/lessons/04-database.md) · [다음: AWS 05 CloudWatch →](05-cloudwatch.md)

실수로 테이블을 지웠다면 원래 DB를 건드리지 않고 데이터를 되찾을 수 있을까요? 02강의 VPC에 RDS PostgreSQL(`db.t4g.micro`)을 만들고 데이터를 넣은 뒤 테이블을 삭제합니다. **삭제 직전 시점**으로 새 인스턴스를 복원해 원래 행이 있는지 확인합니다.

## 1. AWS에서의 이름

| 공통 개념 | RDS |
| --- | --- |
| 인스턴스 | DB instance (`db.t4g.micro` 등 클래스) |
| 배치 서브넷 | DB subnet group (2개 AZ 이상) |
| 네트워크 노출 | `--publicly-accessible` + 보안 그룹 |
| 자동 백업 | Backup retention period (0~35일), 매일 백업 창 |
| 수동 스냅샷 | DB snapshot |
| 시점 복구 | `restore-db-instance-to-point-in-time` → **새 인스턴스** |
| HA | Multi-AZ (대기 1개, 읽기 불가) / Multi-AZ DB cluster (읽기 가능 대기 2개) |
| 설정 | DB parameter group |
| 운영 기록 | RDS events, pending maintenance actions |

## 2. 구조와 실습 비용 {#2-실습-비용}

**그림 4-1. 물리 구조: RDS 인스턴스와 보이지 않는 백업 저장소**

```mermaid
flowchart LR
    ME["내 PC psql"] -- "5432 (SG: 내 IP만)" --> EP["efl...-pg.xxxx.rds.amazonaws.com"]
    EP --> P[("efl...-pg<br/>db.t4g.micro, AZ a")]
    P -- "매일 스냅샷 + 5분마다 WAL 업로드" --> S3[("RDS 백업 (S3, 보이지 않음)")]
    S3 -- "restore to point in time" --> R[("efl...-pg-restored<br/>새 엔드포인트")]
```

**그림 4-2. 논리 구조: RDS 인스턴스와 딸린 객체**

```mermaid
flowchart LR
    DB["DB 인스턴스 efl...-pg<br/>postgres · db.t4g.micro"] -->|"서브넷"| SNG["DB 서브넷 그룹<br/>AZ 2개 이상"]
    DB -->|"설정"| PG["파라미터 그룹"]
    DB -->|"방화벽"| SG["보안 그룹<br/>5432 내 IP만"]
    DB -->|"자동 백업 보존"| BK["자동 백업<br/>스냅샷 + WAL"]
    BK -->|"restore-db-instance-to-point-in-time"| NEW["새 인스턴스 efl...-pg-restored"]
    DB -->|"직접"| SNAP["수동 스냅샷"]
```

### 실습 비용

| 리소스 | 요금(us-east-1) | 무료 혜택 | 공식 요금 |
| --- | --- | --- | --- |
| db.t4g.micro PostgreSQL 단일 AZ | **$0.016/시간** (Multi-AZ $0.032) | 무료 플랜 크레딧 | [RDS PostgreSQL 요금](https://aws.amazon.com/rds/postgresql/pricing/) |
| gp3 스토리지 20GB | GB당 월 $0.115 → 시간당 약 $0.003 | — | 같은 페이지 |
| 백업 스토리지 | 할당 스토리지 크기까지 무료 | — | 같은 페이지 |
| 공인 IPv4 (publicly accessible) | $0.005/시간 | — | [VPC 요금](https://aws.amazon.com/vpc/pricing/) |
| CloudWatch Logs 내보내기 | 수집 GB당 $0.50 (실습량 미미) | — | [CloudWatch 요금](https://aws.amazon.com/cloudwatch/pricing/) |

원본 1개 + 복원 1개를 1시간씩 쓰면 약 **$0.05**입니다. 생성·복원 대기 시간(각 10분 안팎)도 과금 시간에 들어갑니다.

## 3. 장애 전환 흐름과 준비 {#3-준비}

비용 없이 연습하려면 [관리형 DB 전환 기록](../../../databases/shared/db-practice/managed.md)을 사용합니다. 아래 시간은 합성 기록의 값입니다. 이 경로에서는 이후의 클라우드 생성 명령을 실행하지 않습니다.

**그림 4-3. 동작 흐름: 연결 복구와 주문 확인 시점**

```mermaid
sequenceDiagram
    participant A as 주문 앱
    participant B as RDS 작성자 주소
    participant C as 승격된 DB
    Note over A,B: 시점 0, 기존 세션 단절
    A->>B: 작성자 주소에 다시 연결
    B-->>A: 시점 2, 연결 성공
    A->>C: 새 세션으로 쓰기 역할과 요청 키 9 확인
    C-->>A: 시점 5, 주문 한 건과 금액 700 확인
```

Multi-AZ DB 인스턴스 구성에서는 대기 서버로 평상시 읽기 부하를 보낼 수 없습니다. 읽을 수 있는 대기 서버가 둘인 Multi-AZ DB 클러스터라면 전환 뒤 작성자 주소와 읽기 주소가 가리키는 대상을 따로 확인합니다.

연결 복구만 측정하면 업무가 복구되기까지의 3단위가 빠집니다. 주문 9번의 응답을 받지 못했다면 같은 키와 금액으로 원장을 먼저 대조하세요. 아래 유료 실습의 인스턴스 재시작·시점 복구와 이 기록의 장애 전환을 별도로 평가합니다.

### 클라우드 실습 준비

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
echo "$VPC_ID $PUB_A $PUB_B $SG_DB"        # 02에서 만든 값
command -v psql || sudo apt-get install -y postgresql-client     # Amazon Linux: sudo dnf install -y postgresql17
DB="$PREFIX-pg"; lab_save DB "$DB"
if [ -z "${PGPASS_LAB:-}" ]; then lab_save PGPASS_LAB "$(od -An -N12 -tx1 /dev/urandom | tr -d ' \n')"; fi
chmod 600 "$LAB_VARS"
```

비밀번호는 상태 파일(권한 600)에 저장합니다. 운영에서는 `--manage-master-user-password`로 Secrets Manager가 생성·교체하게 합니다([비밀 관리 코스](../../../secrets-management/README.md)).

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　DB 접속 경로와 권한 → 연결 상태와 실제 쿼리 결과

1. **Skydive에 요청** “이 실습에서 ‘DB 접속 경로와 권한’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 4-1. 서브넷 그룹과 인스턴스 만들기’입니다.
3. **결과 확인** **연결 상태와 실제 쿼리 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 복원본에서 max(created&#95;at)이 T&#95;GOOD보다 늦은 행이 있을 수 있나요? 왜 그런가요?

실행기 계획 · 기본 제외 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 4-1. 서브넷 그룹과 인스턴스 만들기

<!-- lab: paid tier=cloud -->
```bash
aws rds describe-db-engine-versions --engine postgres --default-only \
  --query 'DBEngineVersions[0].EngineVersion' --output text     # 기본 버전 확인

aws rds create-db-subnet-group --db-subnet-group-name "$PREFIX-dbsubnet" \
  --db-subnet-group-description "efl lab" --subnet-ids "$PUB_A" "$PUB_B" --tags $TAGS_KV

aws rds create-db-instance --db-instance-identifier "$DB" \
  --engine postgres --db-instance-class db.t4g.micro \
  --allocated-storage 20 --storage-type gp3 \
  --master-username efladmin --master-user-password "$PGPASS_LAB" \
  --db-subnet-group-name "$PREFIX-dbsubnet" --vpc-security-group-ids "$SG_DB" \
  --publicly-accessible --no-multi-az \
  --backup-retention-period 1 --preferred-backup-window 18:00-18:30 \
  --preferred-maintenance-window sun:19:00-sun:19:30 \
  --enable-cloudwatch-logs-exports postgresql \
  --no-deletion-protection --tags $TAGS_KV
aws rds wait db-instance-available --db-instance-identifier "$DB"     # 5~10분

PGHOST=$(aws rds describe-db-instances --db-instance-identifier "$DB" \
  --query 'DBInstances[0].Endpoint.Address' --output text); lab_save PGHOST "$PGHOST"
```

`--backup-retention-period 1`이 **자동 백업과 PITR을 켭니다.** 0이면 PITR이 불가능합니다. 백업·유지보수 창은 UTC입니다(18:00 UTC = 03:00 KST).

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

### LAB 4-3. 사고 재현: 시각 기록 후 테이블 삭제

<!-- lab: paid tier=cloud -->
```bash
sleep 60
T_GOOD=$(date -u +%Y-%m-%dT%H:%M:%SZ); lab_save T_GOOD "$T_GOOD"; echo "복원 목표 시각: $T_GOOD"
sleep 60
psql -h "$PGHOST" -c "drop table orders;"
psql -h "$PGHOST" -c "select count(*) from orders;"      # ERROR: relation "orders" does not exist
```

### LAB 4-4. 시점 복구 (새 인스턴스)

복원 가능한 최신 시각(`LatestRestorableTime`)은 보통 현재보다 5분 정도 늦습니다. 목표 시각을 넘을 때까지 기다립니다.

<!-- lab: paid tier=cloud -->
```bash
until [ "$(aws rds describe-db-instances --db-instance-identifier "$DB" \
  --query 'DBInstances[0].LatestRestorableTime' --output text | cut -c1-19)Z" \> "$T_GOOD" ]; do
  echo "WAL 업로드 대기..."; sleep 30; done

aws rds restore-db-instance-to-point-in-time \
  --source-db-instance-identifier "$DB" --target-db-instance-identifier "$DB-restored" \
  --restore-time "$T_GOOD" --db-instance-class db.t4g.micro \
  --db-subnet-group-name "$PREFIX-dbsubnet" --vpc-security-group-ids "$SG_DB" \
  --publicly-accessible --no-multi-az --tags $TAGS_KV
aws rds wait db-instance-available --db-instance-identifier "$DB-restored"   # 10분 안팎

RHOST=$(aws rds describe-db-instances --db-instance-identifier "$DB-restored" \
  --query 'DBInstances[0].Endpoint.Address' --output text)
psql -h "$RHOST" -c "select count(*), max(created_at) from orders;"   # 100건 복구
```

복원 인스턴스는 **엔드포인트가 다릅니다.** 앱을 그대로 두고 테이블만 되돌리려면 덤프해서 원본에 넣습니다.

<!-- lab: paid tier=cloud -->
```bash
pg_dump -h "$RHOST" -t orders | psql -h "$PGHOST"
psql -h "$PGHOST" -c "select count(*) from orders;"      # 100
```

### LAB 4-5. 수동 스냅샷·이벤트·유지보수 확인

<!-- lab: paid tier=cloud -->
```bash
aws rds create-db-snapshot --db-instance-identifier "$DB" --db-snapshot-identifier "$DB-manual-1" --tags $TAGS_KV
aws rds wait db-snapshot-available --db-snapshot-identifier "$DB-manual-1"
aws rds describe-db-snapshots --db-instance-identifier "$DB" \
  --query 'DBSnapshots[].[DBSnapshotIdentifier,SnapshotType,AllocatedStorage,Status]' --output table   # automated + manual

aws rds describe-events --source-type db-instance --source-identifier "$DB" --duration 180 \
  --query 'Events[].[Date,Message]' --output table
aws rds describe-pending-maintenance-actions --filters "Name=db-instance-id,Values=$DB"
```

### LAB 4-6. 재시작 (07 장애 훈련 예고)

<!-- lab: paid tier=cloud -->
```bash
aws rds reboot-db-instance --db-instance-identifier "$DB"
for i in $(seq 1 20); do
  psql -h "$PGHOST" -tAc "select now()" 2>/dev/null && break || { echo "끊김 $i"; sleep 5; }
done
```

Multi-AZ 인스턴스면 `--force-failover`를 붙여 대기본으로 전환할 수 있습니다(요금 2배라 실습은 선택).

## 5. 정리

05 CloudWatch에서 이 DB의 지표·로그를 쓰므로 05를 이어서 하면 **복원본만** 지웁니다.

<!-- lab: paid tier=cloud -->
```bash
aws rds delete-db-instance --db-instance-identifier "$DB-restored" --skip-final-snapshot --delete-automated-backups
# 05·07까지 끝난 뒤:
aws rds delete-db-instance --db-instance-identifier "$DB" --skip-final-snapshot --delete-automated-backups
aws rds wait db-instance-deleted --db-instance-identifier "$DB"
aws rds delete-db-snapshot --db-snapshot-identifier "$DB-manual-1"
aws rds delete-db-subnet-group --db-subnet-group-name "$PREFIX-dbsubnet"
aws rds describe-db-instances --query 'DBInstances[].DBInstanceIdentifier'   # 비어 있으면 끝
```

**수동 스냅샷은 인스턴스를 지워도 남아 과금**됩니다. 마지막 줄까지 실행합니다.

## 6. 제약·함정

| 함정 | 설명 |
| --- | --- |
| `stop-db-instance` | 7일 뒤 자동으로 다시 켜짐 → 장기 보관은 스냅샷 후 삭제 |
| 복원 인스턴스 설정 | 파라미터 그룹·보안 그룹·백업 보존이 원본과 같다고 가정하지 말고 명시 |
| 공인 접근 | 실습 편의. 운영은 사설 서브넷 + 앱만 접근 |
| 버스트 크레딧 | t4g는 CPU 크레딧 소진 시 느려짐(무제한 모드면 추가 과금) |

## 7. 문제 해결

| 증상 | 확인 |
| --- | --- |
| `psql` 타임아웃 | SG의 내 IP(공유기 IP가 바뀌었나 `myip`), 서브넷이 공인 라우팅인가 |
| `no pg_hba.conf entry ... no encryption` | `PGSSLMODE=require` |
| 복원 `InvalidParameterValue ... restore time` | 목표 시각이 `LatestRestorableTime`보다 늦음 |
| 삭제 `InvalidDBInstanceState` | 아직 생성·백업 중 → 끝난 뒤 재시도 |

**로컬에서 이어서 실습하기** · [AWS 23 캐시 적중률과 DB 조회 수](../../aws-reliability/lessons/23-cache.md) · [26 주문 저장과 발송](../../aws-reliability/lessons/26-outbox.md)

## 8. 확인 문제

1. 복원본에서 `max(created_at)`이 `T_GOOD`보다 늦은 행이 있을 수 있나요? 왜 그런가요?
2. `--backup-retention-period 0`으로 만든 인스턴스에서 같은 사고가 나면 무엇으로 복구하나요?
