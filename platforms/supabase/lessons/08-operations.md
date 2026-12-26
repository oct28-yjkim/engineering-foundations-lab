# 08. 운영 딥다이브 — 마이그레이션·연결·백업·관측·키 교체

[← 07 Edge Functions](07-edge-functions.md) · [학습 순서](../learning-path.md) · [강의 목록 →](../README.md#읽는-순서)

[용어 사전](../glossary.md#운영) · [공식 문서: Database Migrations](https://supabase.com/docs/guides/deployment/database-migrations) · [Backups](https://supabase.com/docs/guides/platform/backups) · [Connection management](https://supabase.com/docs/guides/database/connection-management) · [Rotating keys](https://supabase.com/docs/guides/api/api-keys)

DB를 복원했는데 첨부 파일은 왜 열리지 않을까요? 파일 정보와 내용이 따로 저장되므로 DB와 Storage를 같은 시점에 백업해야 합니다. 복원에 필요한 자료와 함께 스키마 변경 기록, 서비스별 DB 연결 수, JWT 키 교체 절차를 점검합니다.

이 강의를 마치면:

- 버전 기록 테이블을 쓰는 마이그레이션을 두 번 실행해 "이미 적용된 것은 건너뜀"을 확인합니다.
- 서비스별 연결 수와 `max_connections`로 남은 연결 예산을 계산합니다.
- Data API 요청을 `pg_stat_statements`에서 찾아 호출 수를 셉니다.
- 테이블을 지웠다가 `pg_dump`로 복구하고, Storage 바이트를 따로 백업합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 마이그레이션(migration) | 리모델링 설계도 한 장 | DB 구조를 바꿀 SQL을 기록한 파일입니다. 파일명 앞에 시각을 붙여 순서대로 한 번씩 적용합니다. |
| 마이그레이션 기록 | 공사 완료 도장 | 어떤 변경을 이미 적용했는지 기록합니다. Supabase CLI는 `supabase_migrations.schema_migrations` 테이블을 씁니다. |
| 커넥션 풀(connection pool) | 공용 택시 대기열 | 미리 열어 둔 DB 연결을 요청끼리 돌려 씀. PostgREST·Auth·Storage가 각자 가짐 |
| 풀러(pooler) | 택시 배차 센터 | 클라이언트 연결 여러 개를 DB 연결 몇 개로 묶는 중간 서버. Supabase는 Supavisor(이 LAB에는 없음) |
| `max_connections` | 택시 총 대수 | Postgres가 받는 최대 연결 수. 넘으면 새 연결 거절 |
| 논리 백업(logical backup) | 장부 사본 | `pg_dump`가 만든 SQL·아카이브. 테이블 단위 복구 가능 |
| PITR(시점 복구) | 장부를 특정 시각으로 되감기 | 기본 백업 + WAL 보관으로 원하는 시각까지 복구. 호스팅 유료 기능 |
| 키 교체(key rotation) | 도장 바꾸기 | JWT 서명에 쓰는 비밀 값이나 API 키를 새 값으로 바꾸고 이전 값을 폐기하는 작업입니다. |

## 2. 구조

**그림 8-1. 물리 구조: 무엇이 어디에 있고 어떻게 백업하나**

```mermaid
flowchart TB
    subgraph HOST["호스트"]
        subgraph VOLS["Docker 볼륨"]
            V1[("efl-supabase_db-data<br/>public · auth · storage 메타데이터 · realtime")]
            V2[("efl-supabase_storage-data<br/>객체 바이트")]
        end
        subgraph REPO["Git 리포지토리"]
            MIG[("마이그레이션 SQL")]
            FN[("함수 코드 labs/functions")]
            CFG[("compose.yaml · env.sh<br/>(비밀은 운영에서 금고로)")]
        end
        BK[("백업 위치<br/>pg_dump 아카이브 · tar")]
    end
    V1 -->|"pg_dump (논리 백업)"| BK
    V2 -->|"tar (파일 백업)"| BK
    MIG -->|"psql로 순서대로 적용"| V1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class V1,V2,MIG,FN,CFG,BK store
```

호스팅 Supabase에서는 DB 백업(일 단위, 요금제에 따라 PITR)을 플랫폼이 하지만, **Storage 객체 바이트는 DB 백업에 들어 있지 않습니다**. 메타데이터만 되돌리면 [06 강의](06-storage.md)의 "행은 있는데 파일 없음"이 생깁니다.

**그림 8-2. 논리 구조: 마이그레이션 파일과 기록 테이블**

```mermaid
flowchart LR
    F1["20261206000001_<br/>create_projects.sql"] -->|"적용"| H["기록 테이블<br/>efl_migrations.history(version, name)"]
    F2["20261206000002_<br/>add_rls.sql"] -->|"적용"| H
    F3["20261206000003_<br/>add_index.sql"] -->|"적용"| H
    H -->|"이미 있는 version은 건너뜀"| S["현재 스키마"]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class H,S store
```

| 운영 대상 | 이 LAB에서 보는 곳 | 호스팅에서 보는 곳 |
| --- | --- | --- |
| 스키마 변경 | 마이그레이션 SQL + 기록 테이블 | `supabase db push`, 브랜치(Branching) |
| 연결 | `pg_stat_activity`, 서비스별 풀 설정 | 대시보드 Database → Connections, Supavisor |
| 쿼리 비용 | `pg_stat_statements` | 대시보드 Query Performance(같은 확장) |
| 요청·오류 | 게이트웨이 접근 로그, 서비스 로그 | 대시보드 Logs Explorer |
| Realtime 지연 | `pg_replication_slots` | Realtime 리포트 |
| 백업 | `pg_dump`, 볼륨 tar | 일일 백업·PITR, Storage는 별도 |

## 3. 동작 흐름

**그림 8-3. 동작 흐름: 마이그레이션 배포**

```mermaid
sequenceDiagram
    autonumber
    participant DEV as 개발자
    participant GIT as Git
    participant CI as CI 작업
    participant DB as 운영 DB
    participant R as PostgREST
    DEV->>GIT: 새 마이그레이션 파일 커밋(테이블 + RLS를 한 파일에)
    CI->>DB: 기록 테이블에서 적용된 버전 조회
    loop 아직 안 된 파일마다
        CI->>DB: BEGIN · 파일 실행 · 기록 INSERT · COMMIT
    end
    DB-->>R: 이벤트 트리거 → NOTIFY pgrst
    R->>R: 스키마 캐시 다시 읽기
    Note over CI,DB: 실패한 파일은 롤백되고 기록도 남지 않음 → 고쳐서 다시 실행
```

테이블을 만드는 파일과 RLS를 켜는 파일을 나누면, 둘 사이 시간 동안 새 테이블이 anon에게 열립니다([01 LAB 1-4](01-postgres-roles.md#lab-1-4-rls를-안-켠-새-테이블은-anon에게-열려-있다)). 같은 트랜잭션(같은 파일)에 넣습니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 명령 |
| --- | --- |
| 마이그레이션 적용(CLI) | `supabase migration new 이름` → `supabase db push` / 로컬 `supabase db reset` |
| 마이그레이션 적용(직접) | `psql -1 -v ON_ERROR_STOP=1 -f 파일` + 기록 INSERT |
| 지금 연결 보기 | `select usename, state, count(*) from pg_stat_activity group by 1, 2` |
| 연결 한도 | `show max_connections`, `select rolname, rolconnlimit from pg_roles` |
| 비싼 쿼리 | `select calls, mean_exec_time, query from extensions.pg_stat_statements order by total_exec_time desc` |
| 테이블 백업·복구 | `pg_dump -Fc -t public.t` → `pg_restore -d postgres` |
| Storage 바이트 백업 | 이 LAB: `tar`(볼륨), S3 백엔드: 버킷 복제·버전 관리 |
| 슬롯 지연 | `pg_wal_lsn_diff(pg_current_wal_lsn(), confirmed_flush_lsn)` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　연결과 스키마 변경 시점 → 기존 요청과 변경 후 요청의 결과

1. **Skydive에 요청** “이 실습에서 ‘연결과 스키마 변경 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 8-1. 버전 기록을 남기는 마이그레이션’입니다.
3. **결과 확인** **기존 요청과 변경 후 요청의 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 테이블 생성 마이그레이션과 RLS 활성화 마이그레이션을 다른 날 배포하면 어떤 일이 생기나요?

실행기 계획 · 출력 대조 7 / 실행 후 직접 확인 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source platforms/supabase/labs/env.sh
lab_up >/dev/null
sb_ensure_notes
ALICE=$(sb_user alice@example.com alice-pw-1)
MIG=/tmp/sb-migrations; rm -rf "$MIG"; mkdir -p "$MIG"
```

### LAB 8-1. 버전 기록을 남기는 마이그레이션

마이그레이션 파일 세 개와, 기록 테이블을 보고 안 된 것만 적용하는 작은 함수를 만듭니다.

```bash
cat > "$MIG/20261206000001_create_projects.sql" <<'SQL'
create table public.projects (id bigint generated always as identity primary key,
  owner_id uuid not null default auth.uid(), name text not null);
alter table public.projects enable row level security;   -- 만드는 파일 안에서 바로
create policy "own projects" on public.projects for all to authenticated
  using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
SQL
cat > "$MIG/20261206000002_add_archived.sql" <<'SQL'
alter table public.projects add column archived boolean not null default false;
SQL
cat > "$MIG/20261206000003_index_owner.sql" <<'SQL'
create index projects_owner_idx on public.projects (owner_id);
SQL
sbq -c "drop table if exists public.projects; drop schema if exists efl_migrations cascade;
  create schema efl_migrations; create table efl_migrations.history (version text primary key, name text, applied_at timestamptz default now())"

migrate() {
  local f v n
  for f in "$MIG"/*.sql; do
    n=$(basename "$f" .sql); v=${n%%_*}
    if [ "$(sbq -At -c "select count(*) from efl_migrations.history where version = '$v'")" = 1 ]; then
      echo "skip  $n"; continue
    fi
    { cat "$f"; echo "insert into efl_migrations.history (version, name) values ('$v', '${n#*_}');"; } \
      | sbq -1 -f - >/dev/null && echo "apply $n" || { echo "FAIL  $n (롤백됨)"; return 1; }
  done
}
migrate
echo "--- 두 번째 실행"
migrate
sbq -c "select version, name from efl_migrations.history order by version"
```

<!-- lab: expect -->
```text
apply 20261206000001_create_projects
apply 20261206000002_add_archived
apply 20261206000003_index_owner
--- 두 번째 실행
skip  20261206000001_create_projects
skip  20261206000002_add_archived
skip  20261206000003_index_owner
    version     |      name
----------------+-----------------
 20261206000001 | create_projects
 20261206000002 | add_archived
 20261206000003 | index_owner
(3 rows)
```

`psql -1 -f -`(표준 입력을 한 트랜잭션으로)은 파일 전체와 기록 INSERT를 한 트랜잭션으로 묶습니다. 실패하면 둘 다 롤백되어, 다음 실행에서 같은 파일을 다시 시도합니다.

```bash
cat > "$MIG/20261206000004_bad.sql" <<'SQL'
alter table public.projects add column priority int not null default 0;
alter table public.projects add constraint broken check (no_such_column > 0);
SQL
migrate
sbq -At -c "select count(*) || ' columns named priority' from information_schema.columns where table_name = 'projects' and column_name = 'priority'"
rm "$MIG/20261206000004_bad.sql"
```

<!-- lab: expect -->
```text
skip  20261206000001_create_projects
skip  20261206000002_add_archived
skip  20261206000003_index_owner
psql:<stdin>:2: ERROR:  column "no_such_column" does not exist
FAIL  20261206000004_bad (롤백됨)
0 columns named priority
```

첫 줄(`priority` 열 추가)은 성공했지만 둘째 줄에서 실패해 파일 전체가 롤백됐습니다. 반쯤 적용된 스키마가 남지 않습니다.

### LAB 8-2. 연결 예산

```bash
sbq -At -c "show max_connections"
sbq -At -c "select 'free > 50: ' || (current_setting('max_connections')::int
  - current_setting('superuser_reserved_connections')::int
  - (select count(*) from pg_stat_activity where backend_type = 'client backend') > 50)"
```

<!-- lab: expect -->
```text
100
free > 50: true
```

지금 누가 연결을 쓰는지 역할별로 봅니다. 숫자는 앞 강의에서 무엇을 했는지에 따라 달라집니다.

```bash
sbq -c "select coalesce(usename, '(내부 프로세스)') as role, count(*) from pg_stat_activity group by 1 order by 2 desc, 1"
```

출력 예시:

```text
          role          | count
------------------------+-------
 supabase_admin         |     7
 (내부 프로세스)        |     5
 postgres               |     2
 authenticator          |     1
 supabase_storage_admin |     1
(5 rows)
```

연결 예산은 "서비스별 풀 최대치의 합 + 관리자·마이그레이션 + 예비"로 셉니다. 이 LAB은 PostgREST 10, Auth 10, Storage·Realtime 각자 풀이 있고, 호스팅의 작은 인스턴스는 `max_connections`가 60(Nano·Micro)~90(Small)이라([Compute and Disk](https://supabase.com/docs/guides/platform/compute-and-disk)) 앱 서버가 직접 붙으면 금방 찹니다. 서버리스·다수 인스턴스 앱은 Supavisor(트랜잭션 모드, 포트 6543)를 거칩니다. 트랜잭션 모드에서는 연결이 트랜잭션마다 바뀌므로 세션 상태(`SET`, prepared statement, advisory lock)에 기대면 안 됩니다.

### LAB 8-3. Data API 요청을 pg_stat_statements에서 찾기

```bash
# 마이그레이션 직후라 PostgREST 스키마 캐시가 새 열을 알 때까지 기다린다
for i in $(seq 1 30); do
  [ "$(TOKEN=$ALICE sbapi GET '/rest/v1/projects?select=id,name&archived=is.false' -o /dev/null -w '%{http_code}')" = 200 ] && break; sleep 1
done
sbqa -At -c "create extension if not exists pg_stat_statements with schema extensions" -c "select extensions.pg_stat_statements_reset()" >/dev/null
for i in $(seq 1 20); do TOKEN=$ALICE sbapi GET '/rest/v1/projects?select=id,name&archived=is.false' -o /dev/null; done
sbqa -c "select r.rolname as role, calls, rows, left(query, 60) as query
  from extensions.pg_stat_statements s join pg_roles r on r.oid = s.userid
  where query like '%pgrst_source%projects%' order by calls desc limit 3"
```

<!-- lab: expect -->
```text
     role      | calls | rows |                            query
---------------+-------+------+--------------------------------------------------------------
 authenticated |    20 |   20 | WITH pgrst_source AS ( SELECT "public"."projects"."id", "pub
(1 row)
```

같은 URL 모양의 요청 20번이 쿼리 하나(`calls = 20`)로 모였습니다. 실행 역할은 접속 역할 `authenticator`가 아니라 요청마다 바꿔 입은 `authenticated`로 기록됩니다. 그래서 "API 사용자 쿼리"와 "관리자·서비스 쿼리"를 역할로 나눠 볼 수 있습니다. 운영에서는 `total_exec_time` 순으로 보고, 느린 쿼리를 [03 LAB 3-7](03-rls.md#lab-3-7-psql로-사용자-흉내-내고-explain-보기)처럼 사용자 역할로 `explain`합니다.

### LAB 8-4. 테이블을 지웠다가 pg_dump로 되살리기

```bash
TOKEN=$ALICE sbapi POST /rest/v1/projects -H 'Content-Type: application/json' -d '[{"name":"alpha"},{"name":"beta"}]' -o /dev/null
docker compose -f platforms/supabase/labs/compose.yaml exec -T db pg_dump -U postgres -d postgres -Fc -t public.projects > /tmp/sb-projects.dump
ls -l /tmp/sb-projects.dump | awk '{print ($5 > 1000 ? "dump ok" : "dump too small")}'
sbq -c "drop table public.projects"
TOKEN=$ALICE sbapi GET '/rest/v1/projects' | jq -r .code
docker compose -f platforms/supabase/labs/compose.yaml exec -T db pg_restore -U postgres -d postgres < /tmp/sb-projects.dump
sleep 1
TOKEN=$ALICE sbapi GET '/rest/v1/projects?select=name&order=id'; echo
sbq -At -c "select count(*) || ' policies' from pg_policies where tablename = 'projects'"
```

<!-- lab: expect -->
```text
dump ok
42P01
[{"name":"alpha"},
 {"name":"beta"}]
1 policies
```

`-t` 테이블 덤프에는 데이터·인덱스·RLS 설정·정책이 함께 들어 있어, 복구 직후에도 alice만 자기 행을 봅니다. `owner_id`가 가리키는 `auth.users` 행은 이 덤프에 없으므로, 사용자까지 지워졌다면 `auth` 스키마도 같은 시점으로 복구해야 합니다.

### LAB 8-5. Storage 바이트는 따로 백업한다

```bash
APIKEY=$SB_SERVICE_KEY sbapi POST /storage/v1/bucket -H 'Content-Type: application/json' -d '{"id":"backups-demo","name":"backups-demo"}' -o /dev/null
UA=$(sb_uid "$ALICE")
APIKEY=$SB_SERVICE_KEY sbapi POST "/storage/v1/object/backups-demo/$UA/a.txt" -H 'Content-Type: text/plain' -d 'object bytes' -o /dev/null
docker compose -f platforms/supabase/labs/compose.yaml exec -T storage tar -C /var/lib/storage -cf - . > /tmp/sb-storage.tar
tar -tf /tmp/sb-storage.tar | grep -c 'backups-demo/.*/a.txt/'
sbq -At -c "select count(*) || ' row(s) in storage.objects' from storage.objects where bucket_id = 'backups-demo'"
```

<!-- lab: expect -->
```text
2
1 row(s) in storage.objects
```

같은 객체가 tar(바이트)와 `storage.objects`(메타데이터) 두 곳에 있습니다. 복구할 때는 두 백업이 같은 시점이어야 합니다.

### LAB 8-6. Realtime 복제 슬롯 지연 보기

슬롯은 Realtime이 처음 구독을 받을 때 만들어지므로, 짧게 구독을 하나 열고 확인합니다.

```bash
sbq -At -c "select count(*) from pg_publication_tables where pubname = 'supabase_realtime' and tablename = 'notes'" | grep -q 1 \
  || sbq -c "alter publication supabase_realtime add table public.notes"
TOKEN=$ALICE sbrt listen ops --table notes --seconds 60 > /dev/null 2>&1 &
PL=$!
sb_rt_wait
sbq -c "select slot_name, plugin, active,
  pg_wal_lsn_diff(pg_current_wal_lsn(), confirmed_flush_lsn) < 1024 * 1024 as lag_under_1mb
  from pg_replication_slots order by slot_name"
kill $PL; wait $PL 2>/dev/null || true
```

<!-- lab: expect -->
```text
                  slot_name                   |  plugin  | active | lag_under_1mb
----------------------------------------------+----------+--------+---------------
 supabase_realtime_messages_replication_slot_ | pgoutput | t      | t
 supabase_realtime_replication_slot_          | wal2json | t      | t
(2 rows)
```

`pg_wal_lsn_diff(현재 WAL, confirmed_flush_lsn)`이 그 슬롯이 아직 안 읽은 WAL 크기입니다. 이 값이 계속 커지거나 `active = f`로 오래 남으면 Realtime 장애이고, 그동안 WAL이 지워지지 않아 디스크가 찹니다. 경보 대상으로 둡니다.

### 정리

```bash
APIKEY=$SB_SERVICE_KEY sbapi DELETE /storage/v1/object/backups-demo -H 'Content-Type: application/json' -d "{\"prefixes\":[\"$UA/a.txt\"]}" -o /dev/null
APIKEY=$SB_SERVICE_KEY sbapi DELETE /storage/v1/bucket/backups-demo -o /dev/null
sbq -c "drop table public.projects; drop schema efl_migrations cascade"
rm -rf "$MIG" /tmp/sb-projects.dump /tmp/sb-storage.tar
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 대시보드·psql에서 직접 바꾼 스키마는 기록이 없음 | 마이그레이션 파일과 실제 스키마가 어긋남 | 모든 변경을 파일로. 어긋났으면 `supabase db diff`로 차이를 파일로 만듦 |
| 테이블 생성과 RLS 활성화를 다른 배포에 나누면 노출 구간 | 기본 권한으로 즉시 API에 열림 | 한 파일·한 트랜잭션 |
| `max_connections`는 인스턴스 크기에 묶임(호스팅 소형 60~90 수준) | 메모리당 연결 비용 | 앱은 풀러(Supavisor) 경유, 서비스별 풀 크기 합으로 예산 |
| 트랜잭션 모드 풀러에서는 세션 상태가 사라짐 | 트랜잭션마다 다른 서버 연결 | `SET`은 `SET LOCAL`로, prepared statement 끄기, advisory lock은 세션 모드(5432)에서 |
| DB 백업에 Storage 바이트 없음 | 바이트는 파일·S3에 | Storage 백엔드를 따로 백업(S3 버전 관리·복제), 같은 시점 기준 |
| 테이블 단위 `pg_dump`는 `auth.users` 등 참조 대상 미포함 | `-t`는 그 테이블만 | 사용자까지 복구하려면 `auth` 스키마 포함 덤프 또는 PITR |
| JWT 비밀 교체 = 모든 키·토큰 무효 | 대칭 서명 하나에 모두 묶임 | 새 비밀로 anon·service_role 키 재발급 → 모든 서비스 환경 변수 동시 교체 → 앱 배포. 호스팅은 비대칭 서명 키로 옛 키·새 키를 겹쳐 두고 단계적으로 교체 가능 |
| `service_role` 키 유출 | RLS 전체 우회 | 즉시 교체. 새 API 키 체계(`sb_secret_…`)는 개별 폐기 가능 |
| 이 LAB에는 Supavisor·PITR·로그 분석이 없음 | 축소 구성 | 공식 self-hosted 구성 또는 호스팅에서 확인 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `remaining connection slots are reserved` / `too many clients` | 연결 예산 초과 | LAB 8-2 쿼리, 서비스별 풀 설정, 유휴 연결(`state = 'idle'`) |
| 배포 뒤 API가 `PGRST205`(새 테이블 못 찾음) | 스키마 캐시 미갱신 | `notify pgrst, 'reload schema'`, 이벤트 트리거 존재 |
| 마이그레이션이 반쯤 적용된 것 같음 | 트랜잭션 없이 실행 | `psql -1` 사용, 기록 테이블과 실제 스키마 비교 |
| 복구 후 파일 다운로드 실패 | Storage 바이트와 DB 메타데이터 시점 불일치 | `storage.objects`의 `name`·`version`과 백엔드 파일 |
| DB 디스크 급증 | 비활성 복제 슬롯의 WAL 보존 | LAB 8-6, 필요 없으면 `select pg_drop_replication_slot('…')` |
| 특정 API만 느림 | 정책 함수 비용, 인덱스 없음 | `pg_stat_statements`(LAB 8-3) → 사용자 역할로 `explain` |

## 확인 문제

1. 테이블 생성 마이그레이션과 RLS 활성화 마이그레이션을 다른 날 배포하면 어떤 일이 생기나요?
2. 호스팅 Supabase의 일일 DB 백업만으로 사용자가 올린 사진을 되살릴 수 있나요?
3. JWT 비밀을 교체할 때 순서를 잘못 잡으면 어떤 증상이 나오나요?

<details><summary>답 보기</summary>

1. 그 사이 새 테이블은 기본 권한으로 anon·authenticated에게 모든 권한이 열린 채 RLS 없이 노출됩니다. 생성과 RLS를 같은 파일·트랜잭션에 넣습니다.
2. 안 됩니다. DB 백업에는 `storage.objects` 메타데이터만 있고 바이트는 Storage 백엔드에 있습니다. 바이트를 따로 백업해야 합니다.
3. 서비스 일부만 새 비밀을 쓰면, 예를 들어 Auth가 새 비밀로 서명한 토큰을 PostgREST가 옛 비밀로 검사해 모든 로그인 사용자 요청이 `401 PGRST301`이 됩니다. 모든 서비스의 비밀과 앱의 키를 함께 바꿔야 합니다.

</details>

---

[← 07 Edge Functions](07-edge-functions.md) · [학습 순서](../learning-path.md) · [강의 목록 →](../README.md#읽는-순서)

다음 강의는 [같은 API로 산 주문이 다른 주소에서 늦게 보이는 이유](09-routing-and-visibility.md)입니다.
