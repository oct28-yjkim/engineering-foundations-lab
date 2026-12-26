# 04. Data API(PostgREST) 딥다이브 — URL이 SQL이 되는 과정

[← 03 RLS](03-rls.md) · [학습 순서](../learning-path.md) · [다음: 05 Realtime →](05-realtime.md)

[용어 사전](../glossary.md#data-api) · [공식 문서: REST API](https://supabase.com/docs/guides/api) · [PostgREST v14 문서](https://docs.postgrest.org/en/v14/) · [오류 코드](https://docs.postgrest.org/en/v14/references/errors.html)

앱이 `/notes`로 메모를 요청하면 PostgREST가 주소의 조건을 SQL로 바꾸고 사용자 역할로 실행합니다. DB 로그에서 실제 쿼리를 확인하고 한 번에 1,000행까지만 반환되는 이유를 살펴봅니다. `security definer` 함수를 공개하면 호출자의 권한을 넘어 데이터가 노출될 수 있습니다.

이 강의를 마치면:

- PostgREST가 실제로 보내는 SQL을 DB 로그에서 읽습니다.
- 필터·정렬·열 선택·외래 키 임베딩·개수 세기·upsert를 URL과 헤더로 씁니다.
- 최대 행 수 제한, 요청 단위 트랜잭션, 오류 코드(PGRST·SQLSTATE)를 재현합니다.
- `security invoker`와 `security definer` RPC의 차이로 생기는 데이터 노출을 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 리소스(resource) | 메뉴판 항목 | API 주소로 접근할 수 있는 테이블과 뷰(`/notes`), 함수(`/rpc/f`)입니다. |
| 노출 스키마(exposed schema) | 메뉴판에 올린 층 | API로 공개할 스키마입니다. 실습에서는 `PGRST_DB_SCHEMAS`에 `public`만 지정합니다. |
| 스키마 캐시(schema cache) | 외워 둔 메뉴판 | PostgREST가 요청을 처리할 때 참조하는 테이블, 열, 외래 키, 함수 목록입니다. DB 구조를 바꾸면 갱신해야 합니다. |
| 필터 연산자 | 주문 옵션 | `eq`, `neq`, `gt`, `gte`, `lt`, `in`, `like`, `ilike`, `is`, `or=(…)` |
| 임베딩(embedding) | 세트 메뉴 | `select=name,categories(name)`. 외래 키를 따라 JOIN한 결과를 중첩 JSON으로 |
| `Prefer` 헤더 | 요청 메모 | `return=representation`(바뀐 행 돌려받기), `count=exact`, `resolution=merge-duplicates`(upsert) |
| RPC | 주방에 특별 주문 | `POST /rpc/함수이름`으로 Postgres 함수를 호출 |
| `security invoker` / `definer` | 손님 권한으로 / 주인 권한으로 | 함수 안 쿼리를 호출자 역할로 실행할지, 함수 주인 역할로 실행할지 |
| 최대 행 수(max rows) | 한 접시 최대량 | `PGRST_DB_MAX_ROWS=1000`. 더 많으면 잘림 |

## 2. 구조

**그림 4-1. 물리 구조: rest 컨테이너 안의 PostgREST**

```mermaid
flowchart TB
    GW["gateway (Envoy)<br/>/rest/v1 → /"]
    subgraph RC["rest 컨테이너 (postgrest/postgrest:v14.18)"]
        HTTP["HTTP 서버<br/>:3000"]
        ADM["관리 서버<br/>localhost:3001 (/ready, /live)"]
        CACHE["스키마 캐시<br/>(메모리)"]
        POOL["커넥션 풀<br/>최대 10, authenticator"]
        LSN["LISTEN pgrst<br/>(스키마 변경 알림)"]
    end
    subgraph DBC["db 컨테이너"]
        PG[("Postgres<br/>public 스키마")]
        EVT["이벤트 트리거<br/>pgrst_ddl_watch"]
    end
    GW -->|"HTTP"| HTTP
    HTTP -->|"계획 참고"| CACHE
    HTTP -->|"요청당 트랜잭션 1개"| POOL
    POOL -->|"SQL"| PG
    EVT -.->|"NOTIFY pgrst"| LSN
    LSN -.->|"다시 읽기"| CACHE
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class GW,HTTP,ADM,POOL proc
    class PG,CACHE store
    class LSN,EVT ctrl
```

**그림 4-2. 논리 구조: 요청의 각 부분이 SQL의 어디로 가나**

```mermaid
flowchart LR
    PATH["경로 /products"] -->|"FROM"| SQL["SELECT … FROM public.products<br/>WHERE … ORDER BY … LIMIT …"]
    SEL["select=name,price,<br/>categories(name)"] -->|"열 목록 + 외래 키 JOIN"| SQL
    FLT["price=gt.100 · name=ilike.*pro*"] -->|"WHERE"| SQL
    ORD["order=price.desc · limit=2"] -->|"ORDER BY · LIMIT"| SQL
    JWT["Authorization: Bearer JWT"] -->|"SET LOCAL role · request.jwt.claims"| SQL
    PREF["Prefer: count=exact"] -->|"count(*) 추가 → Content-Range"| SQL
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class SQL store
```

| 구성 요소 | 하는 일 |
| --- | --- |
| HTTP 서버 | 요청 파싱, JWT 검증(`PGRST_JWT_SECRET`), 쿼리 생성 |
| 스키마 캐시 | 어떤 테이블·관계·함수가 있는지. 없는 리소스는 DB에 가기 전에 `PGRST205`로 거절 |
| 커넥션 풀 | `authenticator`로 열어 둔 접속. 요청마다 하나를 빌려 트랜잭션 하나를 실행 |
| `pgrst_ddl_watch` 이벤트 트리거 | Supabase 이미지에 들어 있음. DDL 실행 시 `NOTIFY pgrst`로 캐시 갱신을 알림 |

## 3. 동작 흐름

**그림 4-3. 동작 흐름: GET 요청 하나**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant P as PostgREST
    participant D as Postgres
    C->>P: GET /products?select=name&price=gt.100 (Bearer JWT)
    P->>P: JWT 서명·만료 검사, 스키마 캐시에서 products 확인
    P->>D: BEGIN ISOLATION LEVEL READ COMMITTED READ ONLY
    P->>D: set_config(search_path, statement_timeout, role, request.jwt.claims, request.method, request.path, request.headers …)
    P->>D: WITH pgrst_source AS (SELECT … WHERE price > $1 LIMIT $2) SELECT json_agg(…)
    D-->>P: JSON 본문 한 덩어리
    P->>D: COMMIT
    P-->>C: 200 + JSON (Content-Range)
```

GET은 `READ ONLY` 트랜잭션입니다. POST·PATCH·DELETE·RPC는 읽기·쓰기 트랜잭션이고, 중간에 오류가 나면 그 요청에서 한 일 전체가 롤백됩니다. 요청 두 개는 트랜잭션 두 개이므로, "주문 생성 + 재고 차감"처럼 함께 성공해야 하는 일은 RPC 함수 하나로 묶습니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 요청 |
| --- | --- |
| 열 고르기·이름 바꾸기 | `GET /products?select=name,won:price` |
| 필터 | `?price=gte.100&name=ilike.*pro*`, `?id=in.(1,2,3)`, `?or=(price.lt.50,stock.eq.0)` |
| 정렬·페이지 | `?order=price.desc,id&limit=10&offset=20` 또는 `Range: 0-9` 헤더 |
| 외래 키 따라 JOIN | `?select=name,categories(name)`, 반대 방향 `GET /categories?select=name,products(name)` |
| 전체 개수 | `Prefer: count=exact` → `Content-Range: 0-9/123` |
| 쓰고 결과 받기 | `POST /t` + `Prefer: return=representation` |
| 여러 행 한 번에 | `POST /t` + JSON 배열(전부 성공하거나 전부 실패) |
| upsert | `POST /t?on_conflict=sku` + `Prefer: resolution=merge-duplicates` |
| 함수 호출 | `POST /rpc/f {"arg":1}` (읽기 전용 함수는 `GET /rpc/f?arg=1`도 가능) |
| 단건 객체로 받기 | `Accept: application/vnd.pgrst.object+json` (0행·2행 이상이면 406) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　URL에 넣은 필터와 관계 → 응답에 담긴 열과 행 수

1. **Skydive에 요청** “이 실습에서 ‘URL에 넣은 필터와 관계’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 4-1. PostgREST가 실제로 보내는 SQL’입니다.
3. **결과 확인** **응답에 담긴 열과 행 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** GET /products?price=gt.100이 DB에서 어떤 트랜잭션 모드로, 어떤 역할로 실행되나요?

실행기 계획 · 출력 대조 11 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source platforms/supabase/labs/env.sh
lab_up >/dev/null
ALICE=$(sb_user alice@example.com alice-pw-1)
sbq <<'SQL'
drop table if exists public.products, public.categories cascade;
create table public.categories (id int primary key, name text not null);
create table public.products (id int primary key, sku text unique not null, name text not null,
  price int not null check (price >= 0), category_id int references public.categories);
insert into public.categories values (1, 'keyboard'), (2, 'mouse');
insert into public.products values
  (1, 'K-100', 'Basic Keyboard', 30, 1), (2, 'K-200', 'Pro Keyboard', 150, 1),
  (3, 'M-100', 'Basic Mouse', 20, 2), (4, 'M-200', 'Pro Mouse', 90, 2), (5, 'M-300', 'Travel Mouse', 45, 2);
alter table public.categories enable row level security;
alter table public.products enable row level security;
create policy "anyone reads" on public.categories for select to anon, authenticated using (true);
create policy "anyone reads" on public.products for select to anon, authenticated using (true);
create policy "members write" on public.products for insert to authenticated with check (true);
create policy "members update" on public.products for update to authenticated using (true);
SQL
sleep 1
```

### LAB 4-1. PostgREST가 실제로 보내는 SQL

`authenticator` 역할에만 문장 로그를 켜고, PostgREST가 새 접속을 열도록 재시작합니다.

```bash
sbqa -c "alter role authenticator set log_statement = 'all'" -c "alter role authenticator set log_min_messages = 'log'"
docker compose -f platforms/supabase/labs/compose.yaml restart rest >/dev/null 2>&1 && lab_up >/dev/null
TOKEN=$ALICE sbapi GET '/rest/v1/products?select=name&price=gt.100'; echo
sleep 1
docker compose -f platforms/supabase/labs/compose.yaml logs --no-log-prefix db 2>&1 | grep 'authenticator@postgres LOG:  execute' \
  | tail -4 | sed -E 's/.*execute [^:]*: //' | cut -c1-110
```

<!-- lab: expect -->
```text
[{"name":"Pro Keyboard"}]
BEGIN ISOLATION LEVEL READ COMMITTED READ ONLY
select set_config('search_path', $1, true), set_config($2, $3, true), set_config('role', $4, true), set_config
WITH pgrst_source AS ( SELECT "public"."products"."name" FROM "public"."products" WHERE  "public"."products"."
COMMIT
```

[그림 4-3](#3-동작-흐름) 그대로입니다. `set_config('role', …)`에 `authenticated`가, `request.jwt.claims`에 토큰 내용 전체가 들어갑니다(파라미터 값은 로그의 `DETAIL` 줄). 확인했으면 로그를 끕니다.

```bash
sbqa -c "alter role authenticator reset log_statement" -c "alter role authenticator reset log_min_messages"
docker compose -f platforms/supabase/labs/compose.yaml restart rest >/dev/null 2>&1 && lab_up >/dev/null && echo "로그 끔"
```

<!-- lab: expect -->
```text
로그 끔
```

### LAB 4-2. 필터·정렬·열 고르기

```bash
sbapi GET '/rest/v1/products?select=name,won:price&price=gte.45&order=price.desc'; echo
sbapi GET '/rest/v1/products?select=sku&name=ilike.*pro*&order=sku'; echo
sbapi GET '/rest/v1/products?select=id&or=(price.lt.25,price.gt.100)&order=id'; echo
```

<!-- lab: expect -->
```text
[{"name":"Pro Keyboard","won":150},
 {"name":"Pro Mouse","won":90},
 {"name":"Travel Mouse","won":45}]
[{"sku":"K-200"},
 {"sku":"M-200"}]
[{"id":2},
 {"id":3}]
```

### LAB 4-3. 외래 키를 따라 임베딩

```bash
sbapi GET '/rest/v1/products?select=name,categories(name)&id=in.(2,3)&order=id'; echo
sbapi GET '/rest/v1/categories?select=name,products(sku)&order=id&products.order=sku'; echo
```

<!-- lab: expect -->
```text
[{"name":"Pro Keyboard","categories":{"name": "keyboard"}},
 {"name":"Basic Mouse","categories":{"name": "mouse"}}]
[{"name":"keyboard","products":[{"sku": "K-100"}, {"sku": "K-200"}]},
 {"name":"mouse","products":[{"sku": "M-100"}, {"sku": "M-200"}, {"sku": "M-300"}]}]
```

`products.category_id → categories.id` 외래 키 하나로 양방향 JOIN이 됩니다. 관계가 스키마 캐시에 있어야 하므로, 외래 키가 없는 열끼리는 임베딩할 수 없습니다.

### LAB 4-4. 개수와 범위

```bash
sbapi GET '/rest/v1/products?select=id&order=id' -H 'Prefer: count=exact' -H 'Range: 0-1' -D - -o /dev/null \
  | grep -iE '^(HTTP|content-range)' | tr -d '\r'
```

<!-- lab: expect -->
```text
HTTP/1.1 206 Partial Content
content-range: 0-1/5
```

206(부분 응답)과 `Content-Range: 0-1/5`: 5행 중 0~1번을 받았습니다.

### LAB 4-5. 한 번에 최대 1,000행

```bash
sbq -c "drop table if exists public.big; create table public.big as select g as id from generate_series(1, 1500) g;
        alter table public.big enable row level security; create policy r on public.big for select using (true)"
sleep 1
sbapi GET '/rest/v1/big?select=id' | jq length
sbapi GET '/rest/v1/big?select=id' -H 'Prefer: count=exact' -D - -o /dev/null | grep -i '^content-range' | tr -d '\r'
sbapi GET '/rest/v1/big?select=id&offset=1000' | jq length
```

<!-- lab: expect -->
```text
1000
content-range: 0-999/1500
500
```

1,500행 중 1,000행만 오고 오류는 없습니다. 전부 필요하면 `offset`·`Range`로 나눠 받습니다. 집계가 목적이면 행을 내려받지 말고 DB에서 계산하는 RPC나 뷰를 씁니다.

### LAB 4-6. 쓰기: 배열 삽입은 전부 아니면 전무, upsert

```bash
TOKEN=$ALICE sbapi POST /rest/v1/products -H 'Content-Type: application/json' \
  -d '[{"id":6,"sku":"K-300","name":"Mini Keyboard","price":60,"category_id":1},
       {"id":7,"sku":"K-400","name":"Broken","price":-1,"category_id":1}]' | jq -c '{code, message}'
sbapi GET '/rest/v1/products?select=id&id=gte.6'; echo
TOKEN=$ALICE sbapi POST '/rest/v1/products?on_conflict=sku' -H 'Content-Type: application/json' \
  -H 'Prefer: resolution=merge-duplicates,return=representation' \
  -d '{"id":1,"sku":"K-100","name":"Basic Keyboard v2","price":35,"category_id":1}' | jq -c '.[] | {sku, name, price}'
TOKEN=$ALICE sbapi POST /rest/v1/products -H 'Content-Type: application/json' \
  -d '{"id":8,"sku":"K-100","name":"dup","price":1}' -o /tmp/sb-dup.json -w '%{http_code} '; jq -c '{code}' /tmp/sb-dup.json
```

<!-- lab: expect -->
```text
{"code":"23514","message":"new row for relation \"products\" violates check constraint \"products_price_check\""}
[]
{"sku":"K-100","name":"Basic Keyboard v2","price":35}
409 {"code":"23505"}
```

두 번째 행의 `price >= 0` 위반(23514)으로 첫 행도 들어가지 않았습니다. 같은 `sku` 삽입은 unique 위반(23505)이고 HTTP 409입니다.

### LAB 4-7. RPC: security invoker와 definer

"자기 행만" 정책이 걸린 일기 테이블에 alice와 bob이 한 줄씩 쓰고, 행 수를 세는 함수를 두 가지로 만듭니다.

```bash
BOB=$(sb_user bob@example.com bob-pw-1)
sbq <<'SQL'
drop table if exists public.diary cascade;
create table public.diary (id bigint generated always as identity primary key,
  owner_id uuid not null default auth.uid(), body text not null);
alter table public.diary enable row level security;
create policy "own diary" on public.diary for all to authenticated
  using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
create function public.count_diary_invoker() returns bigint language sql stable security invoker
  as $$ select count(*) from public.diary $$;
create function public.count_diary_definer() returns bigint language sql stable security definer set search_path = ''
  as $$ select count(*) from public.diary $$;
SQL
sleep 1
TOKEN=$ALICE sbapi POST /rest/v1/diary -H 'Content-Type: application/json' -d '{"body":"alice 비밀"}' -o /dev/null
TOKEN=$BOB sbapi POST /rest/v1/diary -H 'Content-Type: application/json' -d '{"body":"bob 비밀"}' -o /dev/null
echo "anon  invoker: $(sbapi POST /rest/v1/rpc/count_diary_invoker)"
echo "anon  definer: $(sbapi POST /rest/v1/rpc/count_diary_definer)"
echo "alice invoker: $(TOKEN=$ALICE sbapi POST /rest/v1/rpc/count_diary_invoker)"
```

<!-- lab: expect -->
```text
anon  invoker: 0
anon  definer: 2
alice invoker: 1
```

`security definer` 함수는 주인(`postgres`, BYPASSRLS) 권한으로 돌아 anon에게도 전체 개수를 알려 줍니다. `public`의 함수는 기본 권한으로 anon까지 EXECUTE가 열려 있으므로, 이런 함수는 곧바로 공개 API가 됩니다. 막는 방법은 EXECUTE를 거두는 것입니다.

```bash
sbq -c "revoke execute on function public.count_diary_definer() from anon, authenticated, public"
sbapi POST /rest/v1/rpc/count_diary_definer | jq -c '{code, message}'
```

<!-- lab: expect -->
```text
{"code":"42501","message":"permission denied for function count_diary_definer"}
```

### LAB 4-8. 요청 하나 = 트랜잭션 하나

```bash
sbq <<'SQL'
create or replace function public.add_two_products(a text, b text) returns void language plpgsql as $$
begin
  insert into public.products (id, sku, name, price) values (100, a, a, 10);
  insert into public.products (id, sku, name, price) values (101, b, b, -5);  -- check 위반
end $$;
SQL
sleep 1
TOKEN=$ALICE sbapi POST /rest/v1/rpc/add_two_products -H 'Content-Type: application/json' -d '{"a":"X-1","b":"X-2"}' | jq -r .code
sbapi GET '/rest/v1/products?select=sku&id=gte.100'; echo
```

<!-- lab: expect -->
```text
23514
[]
```

함수 안 첫 INSERT는 성공했지만 두 번째에서 실패해 요청 전체가 롤백됐습니다.

### LAB 4-9. 오류 코드 읽기와 스키마 캐시

```bash
sbapi GET '/rest/v1/no_such_table' | jq -c '{code, message}'
sbapi GET '/rest/v1/products?price=gtx.1' | jq -c '{code}'
sbq -c "create table public.brand_new (id int primary key); alter table public.brand_new enable row level security"
sleep 1
sbapi GET '/rest/v1/brand_new' -w ' %{http_code}\n'
sbq -At -c "select evtname from pg_event_trigger where evtname like 'pgrst%' order by 1"
```

<!-- lab: expect -->
```text
{"code":"PGRST205","message":"Could not find the table 'public.no_such_table' in the schema cache"}
{"code":"PGRST100"}
[] 200
pgrst_ddl_watch
pgrst_drop_watch
```

없는 테이블은 DB에 가기 전에 `PGRST205`, 잘못된 필터 문법은 `PGRST100`입니다. 새 테이블은 Supabase 이미지의 `pgrst_ddl_watch`·`pgrst_drop_watch` 이벤트 트리거가 `NOTIFY pgrst`를 보내 1초 안에 노출됐습니다. 이벤트 트리거가 없는 일반 Postgres라면 `notify pgrst, 'reload schema'`를 직접 보냅니다.

### 정리

```bash
sbq -c "drop table if exists public.big, public.brand_new; drop function if exists public.count_diary_invoker, public.count_diary_definer, public.add_two_products"
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 응답 최대 1,000행(`PGRST_DB_MAX_ROWS`), 잘려도 오류 없음 | 큰 응답으로 DB·네트워크가 막히는 것을 방지 | `Range`·`offset`으로 나눠 받기, `count=exact`로 전체 수 확인, 집계는 DB에서 |
| 요청 하나 = 트랜잭션 하나 | PostgREST 설계 | 여러 테이블을 함께 바꾸는 일은 RPC 함수로 |
| `public`의 함수는 anon까지 EXECUTE 기본 허용 | Supabase 기본 권한 | `security definer`는 꼭 필요할 때만, 만들면 `revoke execute … from anon, authenticated, public` 후 필요한 역할에만 GRANT |
| 노출 스키마의 모든 테이블·뷰·함수가 API가 됨 | 스키마 캐시가 자동 노출 | 내부용 객체는 노출 안 한 스키마에. 뷰는 `security_invoker = true` |
| 임베딩은 외래 키가 있어야 | 관계를 스키마 캐시의 FK로 추론 | 외래 키 선언, 여러 FK가 있으면 `categories!fk이름(name)`처럼 지정 |
| API 역할 statement_timeout(anon 3초, authenticated 8초) | 역할 설정 | 느린 쿼리는 인덱스·RPC 최적화. 정책 함수 비용 포함 |
| 커넥션 풀 10개(이 LAB) | `PGRST_DB_POOL` 기본값 | 동시 요청이 많으면 풀 대기 → 지연. DB `max_connections` 예산 안에서 조정([08](08-operations.md)) |
| 스키마 캐시 갱신은 이벤트 트리거·NOTIFY에 의존 | 캐시가 낡으면 `PGRST205`·`PGRST202` | DDL 뒤 `notify pgrst, 'reload schema'` |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `PGRST205` Could not find the table | 노출 안 된 스키마, 스키마 캐시 낡음, 이름 오타 | `notify pgrst, 'reload schema'`, `sblogs rest` |
| `PGRST202` Could not find the function | 인자 이름·타입 불일치, 캐시 낡음 | `\df public.함수`, 요청 JSON 키 이름 |
| `PGRST200` 관계를 못 찾음 | 외래 키 없음 | `\d 테이블`의 Foreign-key constraints |
| 결과가 딱 1,000행 | 최대 행 수에 잘림 | `Prefer: count=exact`의 `Content-Range` |
| 409 `23505` | unique 위반 | 충돌 열 확인, upsert(`on_conflict`) |
| 400 `23514` / `22P02` | check 위반 / 타입 변환 실패 | 요청 값과 제약 `\d+ 테이블` |
| 401 `PGRST301`·`PGRST303` | JWT 서명 불일치 / 만료 | [02 강의](02-auth-jwt.md) 7절 |

## 확인 문제

1. `GET /products?price=gt.100`이 DB에서 어떤 트랜잭션 모드로, 어떤 역할로 실행되나요?
2. 배열로 두 행을 POST했는데 두 번째 행만 제약을 어겼습니다. 첫 행은 저장되나요?
3. `security definer` RPC가 위험한 이유와 막는 방법은?

<details><summary>답 보기</summary>

1. `BEGIN ISOLATION LEVEL READ COMMITTED READ ONLY` 트랜잭션 안에서 `set_config('role', 'authenticated')`(토큰이 없으면 `anon`)로 실행됩니다(LAB 4-1).
2. 저장되지 않습니다. 요청 하나가 트랜잭션 하나라서 전체가 롤백됩니다(LAB 4-6).
3. 함수 주인 권한(대개 BYPASSRLS인 `postgres`)으로 실행되어 RLS를 건너뛰고, `public` 함수는 anon까지 EXECUTE가 열려 있어 그대로 공개 API가 됩니다. `revoke execute … from anon, authenticated, public`로 막고 필요한 역할에만 GRANT하거나, 노출 안 된 스키마에 둡니다(LAB 4-7).

</details>

---

[← 03 RLS](03-rls.md) · [학습 순서](../learning-path.md) · [다음: 05 Realtime →](05-realtime.md)
