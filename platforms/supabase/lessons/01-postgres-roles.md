# 01. Postgres 역할·스키마 딥다이브 — Supabase 보안의 바닥

[← 00 전체 구조](00-overview-first-request.md) · [학습 순서](../learning-path.md) · [다음: 02 Auth·JWT →](02-auth-jwt.md)

[용어 사전](../glossary.md#역할) · [공식 문서: Postgres Roles](https://supabase.com/docs/guides/database/postgres/roles) · [PostgreSQL: Database Roles](https://www.postgresql.org/docs/17/user-manag.html)

메모 앱에 새 테이블을 만들었더니 로그인하지 않은 사람도 내용을 읽을 수 있습니다. 실습 환경의 `public` 스키마에서 기본 역할 십여 개 중 `anon`, `authenticated`, `service_role`에 어떤 권한이 주어지는지 살펴봅니다. 이어서 **행 수준 보안(RLS)**으로 사용자마다 볼 수 있는 행을 제한합니다.

이 강의를 마치면:

- Supabase 기본 역할을 로그인 가능 여부·`BYPASSRLS`·소속 관계로 나눠 설명합니다.
- 스키마별 주인(owner)과 어느 서비스가 그 스키마를 쓰는지 짝짓습니다.
- RLS를 안 켠 새 테이블이 anon 키 하나로 통째로 읽히는 것을 재현하고 막습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 역할(role) | 사원증 | Postgres에서 사용자나 그룹의 권한을 관리하는 단위입니다. 로그인(`LOGIN`), 슈퍼유저, `BYPASSRLS` 등의 속성을 지정합니다. |
| 멤버십(membership) | 사원증에 추가로 붙은 출입 권한 | 역할 A가 역할 B의 멤버면 `SET ROLE B`로 B가 될 수 있음 |
| `authenticator` | 대리 출입 담당 | PostgREST가 로그인하는 역할. 권한은 거의 없고 `anon`·`authenticated`·`service_role`로 바꿔 입는 일만 함 |
| `anon` | 방문객 | 로그인하지 않은 요청을 처리할 때 사용하는 DB 역할입니다. |
| `authenticated` | 직원 | 로그인한 사용자 요청이 실행되는 역할. 사용자 구분은 JWT의 `sub`로 |
| `service_role` | 경비실 마스터키 | 서버 전용. `BYPASSRLS`라 모든 정책을 건너뜀 |
| 스키마(schema) | 층 | `public`, `auth`, `storage`, `realtime`처럼 테이블과 함수를 구분해 관리하는 이름 공간입니다. |
| GRANT | 층 출입 허가 | 역할이 테이블·스키마에 무엇을 할 수 있나(SELECT·INSERT…) |
| 기본 권한(default privileges) | "새로 만든 방은 자동으로 열어 둠" 규칙 | 앞으로 만들 객체에 자동으로 붙일 GRANT. Supabase는 `public`에 세 API 역할을 걸어 둠 |
| `BYPASSRLS` | 자물쇠 무시 | 이 속성이 있는 역할(과 슈퍼유저, 테이블 주인)은 RLS 정책을 적용받지 않음 |

## 2. 구조

**그림 1-1. 물리 구조: db 컨테이너 안의 프로세스·데이터 디렉터리와 서비스별 접속**

```mermaid
flowchart TB
    subgraph NET["Docker 네트워크"]
        REST["rest (PostgREST)"]
        AUTH["auth (GoTrue)"]
        ST["storage"]
        RT["realtime"]
        subgraph DBC["db 컨테이너 (supabase/postgres:17.12.0.006)"]
            PM["postmaster<br/>:5432"]
            B1["백엔드 프로세스<br/>authenticator"]
            B2["백엔드 프로세스<br/>supabase_auth_admin"]
            B3["백엔드 프로세스<br/>supabase_storage_admin"]
            B4["백엔드 프로세스·WAL sender<br/>supabase_admin"]
            DATA[("PGDATA<br/>/var/lib/postgresql/data<br/>볼륨 db-data")]
        end
    end
    ADMIN["관리자 psql<br/>127.0.0.1:54322"]
    REST -->|"풀 10개 접속"| PM
    AUTH -->|"접속"| PM
    ST -->|"접속"| PM
    RT -->|"접속·논리 복제"| PM
    ADMIN -->|"postgres 역할"| PM
    PM -->|"fork"| B1
    PM -->|"fork"| B2
    PM -->|"fork"| B3
    PM -->|"fork"| B4
    B1 -->|"읽기·쓰기"| DATA
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class REST,AUTH,ST,RT,PM,B1,B2,B3,B4 proc
    class DATA store
    class ADMIN ext
```

Postgres는 접속 하나마다 백엔드 프로세스를 하나 띄웁니다. 그래서 "어느 서비스가 보낸 쿼리인가"는 그 백엔드의 역할 이름으로 구분됩니다([00 LAB 0-6](00-overview-first-request.md#lab-0-6-서비스마다-다른-db-역할로-접속한다)).

**그림 1-2. 논리 구조: 역할 소속 관계와 스키마 주인**

```mermaid
flowchart LR
    AU["authenticator<br/>LOGIN · NOINHERIT"] -->|"SET ROLE 가능"| ANON["anon"]
    AU -->|"SET ROLE 가능"| AUTHD["authenticated"]
    AU -->|"SET ROLE 가능"| SR["service_role<br/>BYPASSRLS"]
    PG["postgres<br/>관리자"] -->|"멤버"| ANON
    PG -->|"멤버"| AUTHD
    PG -->|"멤버"| SR
    SAA["supabase_auth_admin"] -->|"테이블 소유"| S_AUTH[("auth 테이블 27개")]
    SSA["supabase_storage_admin"] -->|"테이블 소유"| S_ST[("storage 테이블")]
    PG -->|"DB 주인 = public 주인"| S_PUB[("스키마 public")]
    SA["supabase_admin<br/>슈퍼유저"] -->|"스키마 소유"| S_RT[("스키마 auth·storage·realtime")]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class S_AUTH,S_ST,S_PUB,S_RT store
    class SA,PG ctrl
```

| 역할 | 로그인 | 특징 | 누가 쓰나 |
| --- | --- | --- | --- |
| `supabase_admin` | 예 | 슈퍼유저. 이미지 초기화·확장 설치 | Realtime, 플랫폼 내부 |
| `postgres` | 예 | 슈퍼유저 아니지만 `BYPASSRLS`. DB 주인(그래서 `public` 주인), 세 API 역할의 멤버 | 사람(대시보드 SQL 편집기, psql, 마이그레이션) |
| `authenticator` | 예 | `NOINHERIT`: 자기 권한은 없고 바꿔 입기만 | PostgREST |
| `anon` · `authenticated` | 아니오 | API 요청이 실제로 실행되는 역할 | PostgREST·Storage·Realtime이 요청마다 전환 |
| `service_role` | 아니오 | `BYPASSRLS` | 서버 코드, 관리 작업 |
| `supabase_auth_admin` | 예 | `auth` 테이블 소유(마이그레이션 실행) | Auth(GoTrue) |
| `supabase_storage_admin` | 예 | `storage` 테이블 소유 | Storage |

## 3. 동작 흐름

PostgREST·Storage가 요청을 처리할 때 DB 안에서 일어나는 일은 같은 모양입니다. 실제로 보내는 SQL은 [04 LAB 4-1](04-data-api.md#lab-4-1-postgrest가-실제로-보내는-sql)에서 로그로 확인합니다.

**그림 1-3. 동작 흐름: 접속 역할에서 요청 역할로 바꿔 입기**

```mermaid
sequenceDiagram
    autonumber
    participant R as PostgREST (authenticator로 접속)
    participant D as Postgres 백엔드
    R->>D: BEGIN
    R->>D: set_config('role', 'authenticated', true)
    R->>D: set_config('request.jwt.claims', '{"sub":"…","role":"authenticated"}', true)
    R->>D: SELECT … FROM public.notes
    D->>D: GRANT 검사 (authenticated에 SELECT가 있나)
    D->>D: RLS 검사 (정책 조건에 auth.uid() = owner_id 추가)
    D-->>R: 결과 행
    R->>D: COMMIT (role·claims 설정이 트랜잭션과 함께 사라짐)
```

검사는 두 겹입니다. **GRANT가 없으면 오류**(`permission denied`)이고, **GRANT는 있는데 정책이 막으면 행이 안 보일 뿐 오류는 없습니다.** Supabase는 기본 권한으로 GRANT를 미리 열어 두기 때문에, 실제로 일하는 것은 두 번째 겹(RLS)입니다.

## 4. 기능 한눈에

| 하고 싶은 것 | SQL |
| --- | --- |
| 역할 속성 보기 | `select rolname, rolcanlogin, rolbypassrls, rolinherit from pg_roles` |
| 소속 관계 보기 | `select pg_has_role('authenticator', 'anon', 'member')` |
| 스키마 주인 보기 | `select nspname, nspowner::regrole from pg_namespace` |
| 테이블 권한 보기 | `information_schema.role_table_grants`, psql `\dp 테이블` |
| 기본 권한 보기 | `pg_default_acl`, psql `\ddp` |
| 역할 바꿔 실행해 보기 | `begin; set local role authenticated; select set_config('request.jwt.claims', '{"sub":"…"}', true); …; rollback;` |
| 역할별 설정(타임아웃 등) | `select rolname, rolconfig from pg_roles where rolconfig is not null` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　역할과 스키마 권한 → 조회 가능한 객체 범위

1. **Skydive에 요청** “이 실습에서 ‘역할과 스키마 권한’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 1-1. 기본 역할의 속성’입니다.
3. **결과 확인** **조회 가능한 객체 범위**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** RLS를 켜고 정책을 하나도 만들지 않으면 anon·authenticated·service&#95;role은 각각 몇 행을 보나요?

실행기 계획 · 출력 대조 8 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의](00-overview-first-request.md)의 스택이 떠 있어야 합니다.

```bash
source platforms/supabase/labs/env.sh
lab_up >/dev/null
```

### LAB 1-1. 기본 역할의 속성

```bash
sbq -c "select rolname, rolcanlogin as login, rolsuper as super, rolbypassrls as bypassrls, rolinherit as inherit
  from pg_roles
  where rolname in ('supabase_admin','postgres','authenticator','anon','authenticated','service_role',
                    'supabase_auth_admin','supabase_storage_admin')
  order by rolname"
```

<!-- lab: expect -->
```text
        rolname         | login | super | bypassrls | inherit
------------------------+-------+-------+-----------+---------
 anon                   | f     | f     | f         | t
 authenticated          | f     | f     | f         | t
 authenticator          | t     | f     | f         | f
 postgres               | t     | f     | t         | t
 service_role           | f     | f     | t         | t
 supabase_admin         | t     | t     | t         | t
 supabase_auth_admin    | t     | f     | f         | f
 supabase_storage_admin | t     | f     | f         | f
(8 rows)
```

`anon`·`authenticated`·`service_role`은 로그인할 수 없습니다. 이 역할로는 접속이 아니라 **전환**만 됩니다. `postgres`는 슈퍼유저가 아니지만 `BYPASSRLS`를 가집니다.

### LAB 1-2. 누가 누구로 바꿔 입을 수 있나

```bash
sbq -c "select r.rolname as member, string_agg(g.rolname, ', ' order by g.rolname) as can_become
  from pg_auth_members m join pg_roles r on r.oid = m.member join pg_roles g on g.oid = m.roleid
  where r.rolname in ('authenticator','postgres') and g.rolname in ('anon','authenticated','service_role')
  group by 1 order by 1"
```

<!-- lab: expect -->
```text
    member     |            can_become
---------------+-----------------------------------
 authenticator | anon, authenticated, service_role
 postgres      | anon, authenticated, service_role
(2 rows)
```

### LAB 1-3. 스키마와 주인

```bash
sbq -c "select nspname as schema, nspowner::regrole as owner from pg_namespace
  where nspname in ('public','auth','storage','realtime','_realtime','extensions','graphql','vault')
  order by 1"
sbq -c "select schemaname, tableowner, count(*) as tables from pg_tables
  where schemaname in ('auth','storage') group by 1, 2 order by 1"
```

<!-- lab: expect -->
```text
   schema   |       owner
------------+-------------------
 _realtime  | supabase_admin
 auth       | supabase_admin
 extensions | postgres
 graphql    | supabase_admin
 public     | pg_database_owner
 realtime   | supabase_admin
 storage    | supabase_admin
 vault      | supabase_admin
(8 rows)

 schemaname |       tableowner       | tables
------------+------------------------+--------
 auth       | supabase_auth_admin    |     27
 storage    | supabase_storage_admin |     12
(2 rows)
```

스키마 주인은 대부분 슈퍼유저 `supabase_admin`이고, 그 안의 테이블은 각 서비스 역할이 가집니다. `auth` 테이블 27개는 Auth 컨테이너가 처음 뜰 때 마이그레이션으로 만든 것입니다. 서비스가 관리하는 스키마이므로 직접 구조를 바꾸지 않습니다. `public`의 주인 `pg_database_owner`는 "이 DB의 주인(`postgres`)"을 뜻하는 PostgreSQL 15 이후의 특수 역할입니다.

### LAB 1-4. RLS를 안 켠 새 테이블은 anon에게 열려 있다

관리자로 비밀 테이블을 만들고, 로그인도 하지 않은 anon 키로 읽어 봅니다.

```bash
sbq <<'SQL'
drop table if exists public.secrets;
create table public.secrets (id int primary key, value text);
insert into public.secrets values (1, 'db-password-backup');
SQL
sleep 1
sbapi GET '/rest/v1/secrets'; echo
sbq -At -c "select grantee || ': ' || string_agg(distinct privilege_type, ',' order by privilege_type)
  from information_schema.role_table_grants where table_name = 'secrets' and grantee <> 'postgres'
  group by grantee order by grantee"
```

<!-- lab: expect -->
```text
[{"id":1,"value":"db-password-backup"}]
anon: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE
authenticated: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE
service_role: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE
```

GRANT 한 줄 쓰지 않았는데 세 API 역할에 모든 권한이 붙었습니다. 원인은 기본 권한입니다.

```bash
sbq -At -c "select defaclrole::regrole || ' → ' || array_to_string(defaclacl, ' ')
  from pg_default_acl where defaclnamespace = 'public'::regnamespace and defaclobjtype = 'r' order by 1"
```

<!-- lab: expect -->
```text
postgres → postgres=arwdDxtm/postgres anon=arwdDxtm/postgres authenticated=arwdDxtm/postgres service_role=arwdDxtm/postgres
supabase_admin → postgres=arwdDxtm/supabase_admin anon=arwdDxtm/supabase_admin authenticated=arwdDxtm/supabase_admin service_role=arwdDxtm/supabase_admin
```

`postgres`나 `supabase_admin`이 `public`에 테이블(`r`)을 만들면 `anon`·`authenticated`·`service_role`에게 `arwdDxtm`(모든 권한)이 자동으로 붙습니다. 이제 RLS를 켭니다.

```bash
sbq -c "alter table public.secrets enable row level security"
sbapi GET '/rest/v1/secrets'; echo
APIKEY=$SB_SERVICE_KEY sbapi GET '/rest/v1/secrets'; echo
```

<!-- lab: expect -->
```text
[]
[{"id":1,"value":"db-password-backup"}]
```

정책이 하나도 없으면 RLS는 "전부 거부"입니다. anon은 0행, `BYPASSRLS`인 service_role은 그대로 읽습니다.

### LAB 1-5. psql에서 역할을 바꿔 입고 같은 쿼리 실행

PostgREST가 하는 일을 손으로 흉내 냅니다. `rollback`으로 끝내므로 아무것도 남지 않습니다.

```bash
sbq <<'SQL'
begin;
select current_user, (select count(*) from public.secrets) as rows_as_postgres;
set local role anon;
select current_user, (select count(*) from public.secrets) as rows_as_anon;
reset role;
set local role service_role;
select current_user, (select count(*) from public.secrets) as rows_as_service_role;
rollback;
SQL
```

<!-- lab: expect -->
```text
 current_user | rows_as_postgres
--------------+------------------
 postgres     |                1
(1 row)

 current_user | rows_as_anon
--------------+--------------
 anon         |            0
(1 row)

 current_user | rows_as_service_role
--------------+----------------------
 service_role |                    1
(1 row)
```

`postgres`는 `BYPASSRLS`라 1행이 보입니다. **관리자 SQL 편집기에서 보이는 결과는 사용자가 보는 결과가 아닙니다.** 정책을 시험할 때는 반드시 `set role`이나 실제 사용자 토큰으로 확인합니다.

### LAB 1-6. 역할별 설정: API 역할의 statement_timeout

```bash
sbq -At -c "select rolname || ' ' || array_to_string(rolconfig, ' ') from pg_roles
  where rolname in ('anon','authenticated','authenticator') and rolconfig is not null order by 1"
```

<!-- lab: expect -->
```text
anon statement_timeout=3s
authenticated statement_timeout=8s
authenticator session_preload_libraries=supautils, safeupdate statement_timeout=8s lock_timeout=8s
```

API로 들어온 쿼리는 역할에 걸린 `statement_timeout`(anon 3초, authenticated 8초)을 넘으면 취소됩니다. 관리자 psql에는 이 제한이 없으므로, psql에서 빨랐던 쿼리도 API에서는 시간 초과가 날 수 있습니다.

### 정리

```bash
sbq -c "drop table public.secrets"
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| `public`의 새 테이블·함수·시퀀스는 API 역할에 자동 GRANT | 기본 권한(`pg_default_acl`)이 걸려 있음 | 테이블을 만들면 같은 마이그레이션에서 `enable row level security`. 노출하면 안 되는 테이블은 별도 스키마에 |
| 정책 없는 RLS는 전부 거부, 오류 없이 0행 | RLS 기본값이 "허용 정책이 없으면 거부" | 빈 결과가 권한 때문인지 데이터 때문인지 service_role로 비교 |
| `postgres`·테이블 주인·`BYPASSRLS` 역할은 정책을 안 받음 | Postgres 규칙 | 시험은 `set role authenticated` + claims 또는 실제 토큰으로 |
| `auth`·`storage`·`realtime` 스키마 구조 변경 금지 | 서비스가 마이그레이션으로 관리, 업그레이드 때 충돌 | 확장이 필요하면 `public`에 테이블을 두고 FK·트리거로 연결 |
| API 역할 `statement_timeout`: anon 3초, authenticated 8초 | 역할 설정(`rolconfig`) | 무거운 작업은 인덱스로 줄이거나 서버 측 작업으로 분리. 값 변경은 `alter role … set` |
| `authenticator` 비밀번호 = DB 접근 열쇠 | PostgREST가 이 역할로 접속 | 운영 비밀번호는 금고에 보관, 주기적으로 교체 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| API 응답 `permission denied for table …`(42501) | GRANT가 없음(직접 `revoke`했거나 다른 역할이 만든 테이블) | `\dp 테이블`, `information_schema.role_table_grants` |
| API는 `[]`인데 psql에서는 행이 보임 | RLS가 켜졌고 맞는 정책이 없음, psql은 `BYPASSRLS` | `select relrowsecurity from pg_class where relname='…'`, `select * from pg_policies where tablename='…'` |
| 만들자마자 anon이 읽음 | RLS를 안 켬 | `select relname from pg_class where relnamespace='public'::regnamespace and relkind='r' and not relrowsecurity` |
| `canceling statement due to statement timeout` | API 역할의 시간 제한 | `select rolconfig from pg_roles where rolname='authenticated'` |

## 확인 문제

1. RLS를 켜고 정책을 하나도 만들지 않으면 anon·authenticated·service_role은 각각 몇 행을 보나요?
2. `authenticator`가 `NOINHERIT`인 것이 왜 중요한가요?
3. "SQL 편집기에서 잘 보이니 앱에서도 보일 것"이라는 판단이 틀리는 이유는?

<details><summary>답 보기</summary>

1. anon·authenticated는 0행(오류 없음), service_role은 `BYPASSRLS`라 전부 봅니다.
2. 멤버인 역할의 권한을 자동으로 물려받지 않으므로, PostgREST가 `SET ROLE`로 명시적으로 전환하기 전에는 아무 테이블도 읽을 수 없습니다. 전환하지 않은 실수가 권한 상승으로 이어지지 않습니다.
3. SQL 편집기는 `postgres`(BYPASSRLS)로 실행되어 정책을 적용받지 않기 때문입니다. 앱 요청은 anon·authenticated로 실행되고 정책과 statement_timeout이 걸립니다.

</details>

---

[← 00 전체 구조](00-overview-first-request.md) · [학습 순서](../learning-path.md) · [다음: 02 Auth·JWT →](02-auth-jwt.md)
