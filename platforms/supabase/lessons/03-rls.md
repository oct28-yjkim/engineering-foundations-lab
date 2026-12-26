# 03. RLS 딥다이브 — 같은 SQL, 다른 결과

[← 02 Auth·JWT](02-auth-jwt.md) · [학습 순서](../learning-path.md) · [다음: 04 Data API →](04-data-api.md)

[용어 사전](../glossary.md#행-수준-보안) · [공식 문서: Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security) · [PostgreSQL: Row Security Policies](https://www.postgresql.org/docs/17/ddl-rowsecurity.html)

메모를 고쳤는데 응답은 200이고 바뀐 행은 0개입니다. 행 수준 보안(RLS)에서 `USING`은 수정할 수 있는 기존 행을 고르고, `WITH CHECK`는 수정한 결과가 허용되는지 검사합니다. 조건에 따라 대상이 사라지는 경우와 오류가 나는 경우를 비교합니다.

이 강의를 마치면:

- 팀(테넌트) 단위 정책을 만들고 두 팀 사용자로 Data API를 불러 격리를 확인합니다.
- `USING`과 `WITH CHECK`가 각각 막는 요청을 구분해 재현합니다.
- 열 권한으로 "소유자 바꾸기"를 막고, `security definer` 함수로 정책 안의 조회를 감쌉니다.
- `EXPLAIN`으로 정책이 쿼리에 붙는 모습을 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 정책(policy) | 서랍에 붙인 출입 조건 | 특정 역할이 어떤 행을 읽거나 쓸 수 있는지 정합니다. `create policy 이름 on 테이블 for 명령 to 역할 using (…) with check (…)`로 작성합니다. |
| `USING` | "열어 볼 수 있는 서랍" | SELECT·UPDATE·DELETE가 접근할 기존 행을 고르는 조건입니다. 조건을 만족하지 않는 행은 대상에서 빠집니다. |
| `WITH CHECK` | "넣어도 되는 물건" | 새로 넣을 값(INSERT)이나 수정한 결과(UPDATE)가 지켜야 하는 조건입니다. 어기면 오류가 납니다. |
| 허용 정책(permissive) | 열쇠 여러 개 중 하나만 맞으면 됨 | 기본값. 같은 명령의 허용 정책들은 OR로 합쳐짐 |
| 제한 정책(restrictive) | 추가 잠금장치 | `as restrictive`. 허용 정책과 AND로 합쳐짐 |
| `auth.uid()` | 요청한 사람 번호 | `request.jwt.claims`의 `sub`를 UUID로. 로그인 안 했으면 NULL |
| 테넌트(tenant) | 입주 회사 | 데이터를 나누는 단위(팀·회사). 행마다 `team_id` 같은 열로 표시 |
| `security definer` 함수 | 관리인에게 대신 확인 부탁 | 함수 주인의 권한으로 실행. 정책 안에서 다른 테이블을 RLS 없이 조회할 때 씀 |
| 열 권한(column privilege) | 서랍 안 특정 칸만 잠금 | `grant update (title) on …` 처럼 열 단위 GRANT |

## 2. 구조

물리 구조: 해당 없음 — RLS는 별도 프로세스나 저장 위치가 없고, 쿼리를 실행하는 Postgres 백엔드 안에서 계획(plan)에 조건으로 붙습니다. 실행 위치는 [01 그림 1-1](01-postgres-roles.md#2-구조)과 같습니다. 정책 정의는 시스템 카탈로그 `pg_policy`에 저장됩니다.

**그림 3-1. 논리 구조: 이 강의의 팀 문서 모델과 정책**

```mermaid
flowchart LR
    U["auth.users<br/>(sub)"] -->|"속함"| M["members<br/>team_id · user_id · role"]
    T["teams<br/>id · name"] -->|"1:N"| M
    T -->|"1:N"| D["docs<br/>id · team_id · owner_id · title"]
    F["is_member(team_id)<br/>security definer"] -.->|"members 조회"| M
    P1["정책 docs_select<br/>USING is_member(team_id)"] -.->|"걸림"| D
    P2["정책 docs_insert<br/>WITH CHECK owner_id=auth.uid()<br/>AND is_member(team_id)"] -.->|"걸림"| D
    P3["정책 docs_update<br/>USING owner 또는 팀 admin"] -.->|"걸림"| D
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class U,M,T,D store
    class F,P1,P2,P3 ctrl
```

| 명령 | 쓰는 절 | 막히면 |
| --- | --- | --- |
| SELECT | `USING` | 그 행이 결과에서 빠짐(오류 없음) |
| INSERT | `WITH CHECK` | `new row violates row-level security policy`(42501) |
| UPDATE | `USING`(대상 행) + `WITH CHECK`(바뀐 행) | 대상이 아니면 0행, 바뀐 행이 조건을 어기면 42501 |
| DELETE | `USING` | 0행 |

UPDATE·DELETE에 `RETURNING`(Data API의 `Prefer: return=representation`)을 쓰면 SELECT 정책도 함께 통과해야 합니다.

## 3. 동작 흐름

**그림 3-2. 동작 흐름: 남의 팀 문서를 고치려는 UPDATE**

```mermaid
sequenceDiagram
    autonumber
    participant C as bob (팀 B)
    participant R as PostgREST
    participant P as 플래너·실행기
    participant T as docs 테이블
    C->>R: PATCH /docs?id=eq.1 {"title":"hacked"}
    R->>P: UPDATE docs SET title=… WHERE id=1 (role=authenticated, sub=bob)
    P->>P: WHERE에 UPDATE 정책의 USING 추가
    P->>T: id=1 AND (owner=bob OR bob이 팀 A admin)
    T-->>P: 조건 맞는 행 없음
    P-->>R: UPDATE 0
    R-->>C: 200 [] (Prefer: return=representation)
    Note over C,R: 오류가 아니라 "고친 행 0개"
```

INSERT는 반대로 오류가 납니다. 새 행은 "숨길" 대상이 없으므로 `WITH CHECK`를 어기면 바로 거절합니다.

## 4. 기능 한눈에

| 하고 싶은 것 | SQL |
| --- | --- |
| RLS 켜기 | `alter table t enable row level security` |
| 주인에게도 강제 | `alter table t force row level security` (단, `BYPASSRLS` 역할은 여전히 통과) |
| 명령별 정책 | `create policy p on t for select to authenticated using (…)` |
| 쓰기 조건 | `for insert … with check (…)`, `for update … using (…) with check (…)` |
| 추가 잠금 | `create policy p on t as restrictive for all using (…)` |
| 정책 목록 | `select policyname, cmd, roles, qual, with_check from pg_policies where tablename='t'` |
| 열 단위 쓰기 제한 | `revoke update on t from authenticated; grant update (title) on t to authenticated` |
| 정책 안에서 다른 테이블 조회 | `security definer` + `set search_path = ''` 함수 |
| 정책 비용 보기 | `explain` (역할·claims를 설정한 뒤) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 SQL을 실행하는 주체 → 읽기와 쓰기 정책이 허용한 행

1. **Skydive에 요청** “이 실습에서 ‘같은 SQL을 실행하는 주체’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 3-1. 팀 모델과 정책 만들기’입니다.
3. **결과 확인** **읽기와 쓰기 정책이 허용한 행**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** bob의 PATCH /docs?id=eq.1이 200 &#91;&#93;이고, POST /docs {"team&#95;id":1}은 403입니다. 왜 결과 모양이 다른가요?

실행기 계획 · 출력 대조 8 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source platforms/supabase/labs/env.sh
lab_up >/dev/null
ALICE=$(sb_user alice@example.com alice-pw-1)   # 팀 A admin
DAVE=$(sb_user dave@example.com dave-pw-1)      # 팀 A member
BOB=$(sb_user bob@example.com bob-pw-1)         # 팀 B member
UA=$(sb_uid "$ALICE"); UD=$(sb_uid "$DAVE"); UB=$(sb_uid "$BOB")
```

### LAB 3-1. 팀 모델과 정책 만들기

```bash
sbq <<SQL
drop table if exists public.docs, public.members, public.teams cascade;
drop function if exists public.is_member, public.is_admin;
create table public.teams (id int primary key, name text not null);
create table public.members (team_id int references public.teams, user_id uuid, role text not null default 'member',
  primary key (team_id, user_id));
create table public.docs (id bigint generated always as identity primary key,
  team_id int not null references public.teams, owner_id uuid not null default auth.uid(), title text not null);
insert into public.teams values (1, 'team-a'), (2, 'team-b');
insert into public.members values (1, '$UA', 'admin'), (1, '$UD', 'member'), (2, '$UB', 'member');
alter table public.teams enable row level security;
alter table public.members enable row level security;
alter table public.docs enable row level security;

-- 정책 안에서 members를 조회하는 함수. 주인(postgres) 권한으로 실행되어 members의 RLS에 걸리지 않음
create function public.is_member(t int) returns boolean language sql stable security definer set search_path = '' as
  \$\$ select exists (select 1 from public.members where team_id = t and user_id = (select auth.uid())) \$\$;
create function public.is_admin(t int) returns boolean language sql stable security definer set search_path = '' as
  \$\$ select exists (select 1 from public.members where team_id = t and user_id = (select auth.uid()) and role = 'admin') \$\$;

create policy docs_select on public.docs for select to authenticated using (public.is_member(team_id));
create policy docs_insert on public.docs for insert to authenticated
  with check (owner_id = (select auth.uid()) and public.is_member(team_id));
create policy docs_update on public.docs for update to authenticated
  using (owner_id = (select auth.uid()) or public.is_admin(team_id))
  with check (public.is_member(team_id));
create policy docs_delete on public.docs for delete to authenticated
  using (owner_id = (select auth.uid()) or public.is_admin(team_id));
create policy members_select on public.members for select to authenticated using (public.is_member(team_id));
SQL
sbq -c "select policyname, cmd from pg_policies where tablename = 'docs' order by policyname"
```

<!-- lab: expect -->
```text
 policyname  |  cmd
-------------+--------
 docs_delete | DELETE
 docs_insert | INSERT
 docs_select | SELECT
 docs_update | UPDATE
(4 rows)
```

### LAB 3-2. 쓰고 읽기: 팀 경계

```bash
TOKEN=$DAVE sbapi POST /rest/v1/docs -H 'Content-Type: application/json' -d '{"team_id":1,"title":"A팀 회의록"}' -w '%{http_code}\n'
TOKEN=$BOB sbapi POST /rest/v1/docs -H 'Content-Type: application/json' -d '{"team_id":2,"title":"B팀 계획"}' -w '%{http_code}\n'
for who in ALICE DAVE BOB; do
  echo "$who: $(TOKEN=${!who} sbapi GET '/rest/v1/docs?select=id,title&order=id')"
done
```

<!-- lab: expect -->
```text
201
201
ALICE: [{"id":1,"title":"A팀 회의록"}]
DAVE: [{"id":1,"title":"A팀 회의록"}]
BOB: [{"id":2,"title":"B팀 계획"}]
```

### LAB 3-3. USING이 막으면 200과 빈 배열

bob이 A팀 문서(id 1)를 고치고 지우려 합니다.

```bash
TOKEN=$BOB sbapi PATCH '/rest/v1/docs?id=eq.1' -H 'Content-Type: application/json' -H 'Prefer: return=representation' \
  -d '{"title":"hacked"}' -w ' %{http_code}\n'
TOKEN=$BOB sbapi DELETE '/rest/v1/docs?id=eq.1' -H 'Prefer: return=representation' -w ' %{http_code}\n'
APIKEY=$SB_SERVICE_KEY sbapi GET '/rest/v1/docs?select=id,title&id=eq.1'; echo
```

<!-- lab: expect -->
```text
[] 200
[] 200
[{"id":1,"title":"A팀 회의록"}]
```

둘 다 200과 `[]`입니다. 앱에서 "수정 성공"으로 오해하기 쉬우므로, 클라이언트는 돌아온 행 수로 성공을 판단합니다.

### LAB 3-4. WITH CHECK가 막으면 오류

bob이 A팀에 문서를 넣으려 하고, dave가 남의 이름(owner_id=alice)으로 넣으려 합니다.

```bash
TOKEN=$BOB sbapi POST /rest/v1/docs -H 'Content-Type: application/json' -d '{"team_id":1,"title":"끼워넣기"}' -w ' %{http_code}\n'
TOKEN=$DAVE sbapi POST /rest/v1/docs -H 'Content-Type: application/json' \
  -d "{\"team_id\":1,\"owner_id\":\"$UA\",\"title\":\"사칭\"}" -w ' %{http_code}\n'
```

<!-- lab: expect -->
```text
{"code":"42501","details":null,"hint":null,"message":"new row violates row-level security policy for table \"docs\""} 403
{"code":"42501","details":null,"hint":null,"message":"new row violates row-level security policy for table \"docs\""} 403
```

### LAB 3-5. 팀 admin은 남의 문서를 고칠 수 있다, 그런데 팀을 옮기면?

```bash
TOKEN=$ALICE sbapi PATCH '/rest/v1/docs?id=eq.1' -H 'Content-Type: application/json' -H 'Prefer: return=representation' \
  -d '{"title":"A팀 회의록(검토)"}' | jq -c '.[] | {id, title}'
TOKEN=$ALICE sbapi PATCH '/rest/v1/docs?id=eq.1' -H 'Content-Type: application/json' -d '{"team_id":2}' -w ' %{http_code}\n'
```

<!-- lab: expect -->
```text
{"id":1,"title":"A팀 회의록(검토)"}
{"code":"42501","details":null,"hint":null,"message":"new row violates row-level security policy for table \"docs\""} 403
```

`USING`(admin이라 대상 행)은 통과했지만, 바뀐 행이 `WITH CHECK is_member(2)`를 어겨 거절됐습니다. alice는 B팀 멤버가 아니기 때문입니다.

### LAB 3-6. 열 권한으로 owner_id 바꾸기 막기

정책은 "어떤 행"을 다루고, "어떤 열"은 GRANT가 다룹니다. dave가 자기 문서의 소유자를 alice로 바꾸는 것은 정책상 허용됩니다(바뀐 행도 A팀).

```bash
TOKEN=$DAVE sbapi PATCH '/rest/v1/docs?id=eq.1' -H 'Content-Type: application/json' -H 'Prefer: return=representation' \
  -d "{\"owner_id\":\"$UA\"}" -o /dev/null -w 'before revoke: %{http_code}\n'
sbq -c "revoke update on public.docs from authenticated; grant update (title) on public.docs to authenticated"
TOKEN=$ALICE sbapi PATCH '/rest/v1/docs?id=eq.1' -H 'Content-Type: application/json' -d "{\"owner_id\":\"$UD\"}" -w ' %{http_code}\n'
TOKEN=$ALICE sbapi PATCH '/rest/v1/docs?id=eq.1' -H 'Content-Type: application/json' -d '{"title":"제목만 수정"}' -w '%{http_code}\n'
```

<!-- lab: expect -->
```text
before revoke: 200
{"code":"42501","details":null,"hint":"Grant the required privileges to the current role with: GRANT UPDATE ON public.docs TO authenticated;","message":"permission denied for table docs"} 403
204
```

열 권한을 줄인 뒤에는 `owner_id` 수정이 `permission denied`(42501)로 막히고 `title` 수정만 됩니다.

### LAB 3-7. psql로 사용자 흉내 내고 EXPLAIN 보기

```bash
sbq <<SQL
begin;
set local role authenticated;
select set_config('request.jwt.claims', '{"sub":"$UB","role":"authenticated"}', true);
select count(*) as bob_sees from public.docs;
explain (costs off) select * from public.docs;
rollback;
SQL
```

<!-- lab: expect -->
```text
                              set_config
-----------------------------------------------------------------------
 {"sub":"3c0f658c-c06b-4993-b676-0d3d8fd240b8","role":"authenticated"}
(1 row)

 bob_sees
----------
        1
(1 row)

          QUERY PLAN
------------------------------
 Seq Scan on docs
   Filter: is_member(team_id)
(2 rows)
```

정책이 `Filter: is_member(team_id)`로 붙었습니다. 정책 안 함수는 행마다 불리므로, 행이 많은 테이블에서는 `team_id`에 인덱스를 두고 `(select auth.uid())`처럼 한 번만 계산되게 감쌉니다(그래서 위 정책들이 `auth.uid()`를 `select`로 감쌌습니다).

### LAB 3-8. 정책 없이 RLS만 켠 테이블 = 아무도 못 봄

```bash
TOKEN=$ALICE sbapi GET '/rest/v1/teams'; echo
APIKEY=$SB_SERVICE_KEY sbapi GET '/rest/v1/teams?select=name&order=id'; echo
```

<!-- lab: expect -->
```text
[]
[{"name":"team-a"},
 {"name":"team-b"}]
```

`teams`에는 정책을 만들지 않았으므로 로그인한 사용자도 0행입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 막힌 SELECT·UPDATE·DELETE는 오류가 아니라 0행 | RLS는 WHERE 조건으로 붙음 | 클라이언트는 영향받은 행 수로 성공 판단. 테스트에 "남의 행 수정 → 0행" 케이스 포함 |
| 정책 안에서 RLS 걸린 다른 테이블을 조회하면 재귀·누락 | 그 테이블의 정책도 적용됨(자기 참조면 무한 재귀 오류) | `security definer` + `set search_path = ''` 함수로 감싸고, 그 함수는 `public` 대신 노출 안 되는 스키마에 두는 것을 권장 |
| `security definer` 함수는 Data API `/rpc`로도 불릴 수 있음 | `public` 함수는 기본 EXECUTE 권한이 API 역할에 열림 | 내부용 함수는 노출 안 된 스키마에 두거나 `revoke execute … from anon, authenticated` |
| 정책은 "어떤 행"만, "어떤 열"은 못 막음 | 설계상 행 단위 | 열 권한(GRANT 열 목록) 또는 트리거로 불변 열 보호 |
| 정책 함수는 행마다 평가 | 큰 테이블에서 느려짐 | 정책 열에 인덱스, `(select auth.uid())`로 감싸 한 번만 계산, `to authenticated`로 대상 역할 한정 |
| 뷰는 기본적으로 뷰 주인 권한으로 실행 | Postgres 뷰 기본 동작(주인이 `postgres`면 RLS 우회) | `create view … with (security_invoker = true)` |
| `service_role`·`postgres`는 정책을 안 받음 | `BYPASSRLS` | 정책 시험은 반드시 사용자 토큰이나 `set role`로 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 200인데 아무것도 안 바뀜 | `USING`이 대상 행을 걸러냄 | `Prefer: return=representation`으로 돌아온 행 수 확인, LAB 3-7처럼 `set role`로 재현 |
| `new row violates row-level security policy` | `WITH CHECK` 위반(INSERT, UPDATE 결과) | 넣는 값의 `owner_id`·`team_id`, `pg_policies.with_check` |
| `infinite recursion detected in policy` | 정책이 자기 테이블(또는 서로)을 조회 | 조회를 `security definer` 함수로 분리 |
| `permission denied for table`/`column` | GRANT 부족(열 권한 포함) | `\dp 테이블`, `information_schema.column_privileges` |
| 정책 추가 후 쿼리가 느려짐 | 행마다 함수 호출, 인덱스 없음 | LAB 3-7의 `explain`, 정책 열 인덱스 |

## 확인 문제

1. bob의 `PATCH /docs?id=eq.1`이 200 `[]`이고, `POST /docs {"team_id":1}`은 403입니다. 왜 결과 모양이 다른가요?
2. LAB 3-5에서 alice의 팀 이동이 거절된 것은 `USING`과 `WITH CHECK` 중 어느 쪽 때문인가요?
3. 정책 안에서 `members`를 바로 조회하지 않고 `is_member()` 함수를 거친 이유는?

<details><summary>답 보기</summary>

1. UPDATE의 대상 행은 `USING`으로 걸러져 "고칠 행이 0개"가 되어 정상 응답입니다. INSERT는 새 행 자체가 `WITH CHECK`를 어겨 오류(42501 → HTTP 403)입니다.
2. `WITH CHECK`입니다. alice는 팀 A admin이라 `USING`은 통과했지만, 바뀐 행(team_id=2)이 `is_member(2)`를 만족하지 않습니다.
3. `members`에도 RLS가 걸려 있어 정책 안에서 조회하면 그 정책이 다시 적용되고(경우에 따라 재귀), 성능도 나빠집니다. `security definer` 함수는 주인 권한으로 실행되어 이 문제를 피합니다.

</details>

---

[← 02 Auth·JWT](02-auth-jwt.md) · [학습 순서](../learning-path.md) · [다음: 04 Data API →](04-data-api.md)
