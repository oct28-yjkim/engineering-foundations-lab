# 00. Supabase 전체 구조 딥다이브 — 요청 하나가 Postgres까지 가는 길

[학습 순서](../learning-path.md) · [다음: 01 Postgres 역할·스키마 →](01-postgres-roles.md)

둘이 쓰는 메모 앱을 만들었습니다. 앨리스가 ‘첫 노트’를 쓰고 목록을 새로 고치면 제목이 잘 보입니다. 그런데 밥이 같은 주소로 목록을 요청하니 빈 배열 `[]`이 돌아옵니다. 방금 저장한 노트는 어디로 갔을까요?

메모 앱에서 이 결과는 오히려 반가울 수 있습니다. 각자 쓴 글을 본인만 읽게 하려고 했으니까요. 다만 화면에서 글을 숨긴 것인지, 서버가 애초에 그 글을 보내지 않은 것인지에 따라 이야기가 달라집니다. 그래서 이번에는 **앱 화면을 거치지 않고** 서버가 돌려주는 답을 직접 보겠습니다.

Supabase에는 요청을 받아들이는 입구인 게이트웨이와, 노트를 저장하는 PostgreSQL이 있습니다. 입구에서는 앱의 키를 확인합니다. 안에서는 로그인한 사람이 노트의 주인인지 한 행씩 확인합니다. 이 두 번째 규칙을 **행 수준 보안(RLS)**이라고 합니다.

실습에서는 먼저 키를 빼고 요청해서 거절되는 모습을 봅니다. 그다음 같은 키를 쓰되 로그인한 사람만 바꿔 봅시다. 요청이 거절된 경우와 목록이 비어 있는 경우를 구분할 수 있으면, 노트가 안 보일 때 어디부터 살펴야 할지도 알 수 있습니다.

[용어 사전](../glossary.md) · [공식 문서: Architecture](https://supabase.com/docs/guides/getting-started/architecture) · [공식 문서: Self-Hosting with Docker](https://supabase.com/docs/guides/self-hosting/docker)

이 강의를 마치면:

- 로컬 스택 7개 컨테이너를 띄우고 각각이 무엇을 하는지 말합니다.
- API 키(anon·service_role)가 JWT라는 것을 직접 풀어 봅니다.
- 가입 → 토큰 → Data API 요청 → RLS 적용까지 한 번에 따라가고, 게이트웨이·DB 기록에서 그 흔적을 찾습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 프로젝트 | 건물 한 채 | Postgres 데이터베이스 하나와 여기에 연결된 서비스의 묶음입니다. 이 실습에서는 URL 하나와 키 두 개를 씁니다. |
| 게이트웨이(API gateway) | 건물 정문 경비 | `:8000`으로 요청을 받아 `/auth/v1`, `/rest/v1` 등 경로에 맞게 전달합니다. 실습에서는 Envoy가 Auth·Data API·Realtime 요청의 `apikey`를 확인합니다. |
| API 키 | 출입증 종류 | `anon`(공개용)·`service_role`(서버 전용) 두 가지. 둘 다 `role` 클레임만 든 JWT |
| JWT | 위조 방지 도장이 찍힌 신분증 | `헤더.내용.서명` 세 덩어리. 서명이 맞으면 내용(누구, 어떤 역할, 언제 만료)을 믿음 |
| Auth (GoTrue) | 신분증 발급 창구 | 가입·로그인을 받고 사용자용 JWT(access token)와 refresh token을 발급 |
| Data API (PostgREST) | 통역사 | HTTP 요청(`GET /rest/v1/notes?id=eq.1`)을 SQL로 바꿔 실행 |
| RLS(행 수준 보안) | 서랍마다 붙은 자물쇠 | 사용자별로 테이블의 어느 행에 접근할 수 있는지 정하는 기능입니다. 같은 쿼리도 실행한 사람에 따라 결과가 달라집니다. |
| Realtime | 방송실 | WebSocket으로 DB 변경·메시지·접속자 목록을 밀어 줌 |
| Storage | 파일 창고 | 파일 바이트는 디스크(또는 S3)에, 파일 정보(메타데이터)는 DB에 |
| Edge Functions | 즉석 작업실 | Deno로 쓴 TypeScript 함수를 요청마다 격리된 워커에서 실행 |

## 2. 구조

**그림 0-1. 물리 구조: 로컬 스택 7개 컨테이너와 포트·볼륨**

```mermaid
flowchart TB
    CLIENT["클라이언트<br/>curl · 브라우저 · sbrt"]
    subgraph HOST["호스트 (Ubuntu · Amazon Linux)"]
        subgraph NET["Docker 네트워크 efl-supabase_default"]
            GW["gateway (Envoy)<br/>:8000"]
            AUTH["auth (GoTrue)<br/>:9999"]
            REST["rest (PostgREST)<br/>:3000"]
            RT["realtime (Elixir)<br/>:4000"]
            ST["storage (Node)<br/>:5000"]
            FN["functions (Edge Runtime)<br/>:9000"]
            DB["db (Postgres 17)<br/>:5432"]
        end
        V1[("볼륨 db-data<br/>/var/lib/postgresql/data")]
        V2[("볼륨 storage-data<br/>/var/lib/storage")]
    end
    CLIENT -->|"HTTP·WebSocket 127.0.0.1:8000"| GW
    CLIENT -->|"psql 127.0.0.1:54322"| DB
    GW -->|"/auth/v1"| AUTH
    GW -->|"/rest/v1"| REST
    GW -->|"/realtime/v1"| RT
    GW -->|"/storage/v1"| ST
    GW -->|"/functions/v1"| FN
    AUTH -->|"SQL"| DB
    REST -->|"SQL"| DB
    RT -.->|"WAL 읽기·SQL"| DB
    ST -->|"SQL"| DB
    DB -->|"파일 쓰기"| V1
    ST -->|"파일 쓰기"| V2
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class GW,AUTH,REST,RT,ST,FN proc
    class DB,V1,V2 store
    class CLIENT ext
```

Edge Functions는 DB에 직접 붙지 않고, 함수 코드가 게이트웨이(`http://gateway:8000`)를 다시 불러 Data API를 씁니다([07 강의](07-edge-functions.md)).

**그림 0-2. 논리 구조: 자격 증명이 DB 역할로 바뀌는 관계**

```mermaid
flowchart LR
    ANON["anon 키<br/>role=anon"] -->|"사용자 없음"| R_ANON["DB 역할 anon"]
    USER["사용자 access token<br/>role=authenticated, sub=UUID"] -->|"로그인한 사용자"| R_AUTH["DB 역할 authenticated"]
    SVC["service_role 키<br/>role=service_role"] -->|"서버 전용"| R_SVC["DB 역할 service_role<br/>BYPASSRLS"]
    R_ANON -->|"정책 검사"| RLS["RLS 정책"]
    R_AUTH -->|"정책 검사<br/>auth.uid()=sub"| RLS
    RLS -->|"허용된 행만"| TBL[("public.notes")]
    R_SVC -->|"정책 건너뜀"| TBL
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class TBL store
    class RLS ctrl
```

| 컨테이너 | 이미지 | 하는 일 | DB에 접속하는 역할 |
| --- | --- | --- | --- |
| gateway | `envoyproxy/envoy:v1.39.6` | 경로별 분기, Auth·Data API·Realtime의 `apikey` 확인, 접근 로그. Storage·Functions는 키 없이 통과(서비스가 JWT를 직접 검사) | 접속 안 함 |
| auth | `supabase/gotrue:v2.199.0` | 가입·로그인·토큰 발급, `auth` 스키마 관리 | `supabase_auth_admin` |
| rest | `postgrest/postgrest:v14.18` | HTTP → SQL, 요청마다 `SET ROLE` | `authenticator` |
| realtime | `supabase/realtime:v2.177.1` | Postgres 변경·Broadcast·Presence를 WebSocket으로 | `supabase_admin` |
| storage | `supabase/storage-api:v1.98.7` | 버킷·객체 API, 메타데이터는 `storage` 스키마 | `supabase_storage_admin` |
| functions | `supabase/edge-runtime:v1.79.2` | Deno 함수 실행, JWT 서명 검사 | 접속 안 함(게이트웨이 경유) |
| db | `supabase/postgres:17.12.0.006` | Supabase 확장·역할·스키마가 들어간 Postgres | — |

공식 self-hosted 구성에는 이 밖에 Studio(관리 화면), postgres-meta(Studio용 API), Supavisor(커넥션 풀러), imgproxy(이미지 변환), 로그 분석이 더 있습니다. 이 LAB은 요청 경로를 이해하는 데 필요한 7개만 띄웁니다.

## 3. 동작 흐름

**그림 0-3a. 동작 흐름: 가입 후 토큰 받기**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant G as 게이트웨이 (Envoy)
    participant A as Auth (GoTrue)
    participant D as Postgres
    C->>G: POST /auth/v1/signup (apikey=anon)
    G->>A: POST /signup
    A->>D: INSERT auth.users, auth.sessions
    A-->>C: access_token(JWT, sub=사용자) + refresh_token
```

가입 응답에서 받은 토큰을 다음 조회에 사용합니다.

**그림 0-3b. 동작 흐름: 토큰으로 내 노트만 조회**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant G as 게이트웨이 (Envoy)
    participant R as Data API (PostgREST)
    participant D as Postgres
    C->>G: GET /rest/v1/notes (apikey, Authorization: Bearer access_token)
    G->>R: GET /notes
    R->>R: JWT 서명·만료 검사
    R->>D: BEGIN · SET LOCAL role=authenticated · request.jwt.claims=...
    R->>D: SELECT ... FROM notes
    Note over D: RLS: auth.uid() = owner_id 인 행만 남김
    D-->>R: 내 행
    R->>D: COMMIT
    R-->>C: 200 JSON
```

핵심은 3단계와 8단계입니다. Auth가 서명한 JWT를 PostgREST가 같은 비밀로 검사하고, 그 안의 `role`과 `sub`를 Postgres 세션 설정으로 옮깁니다. 그 뒤 "누가 무엇을 볼 수 있나"는 Postgres가 정합니다.

## 4. 기능 한눈에

| 서비스 | 경로(게이트웨이 기준) | 대표 요청 | 다루는 강의 |
| --- | --- | --- | --- |
| Auth | `/auth/v1` | `POST /signup`, `POST /token?grant_type=password`, `GET /user` | [02](02-auth-jwt.md) |
| Data API | `/rest/v1` | `GET /notes?select=id,title&id=eq.1`, `POST /rpc/함수` | [03](03-rls.md), [04](04-data-api.md) |
| Realtime | `/realtime/v1` | WebSocket `/websocket?apikey=…` 후 채널 join | [05](05-realtime.md) |
| Storage | `/storage/v1` | `POST /object/버킷/경로`, `POST /object/sign/…` | [06](06-storage.md) |
| Edge Functions | `/functions/v1` | `POST /함수이름` | [07](07-edge-functions.md) |
| DB 직접 | `127.0.0.1:54322` | `psql`(관리 작업·마이그레이션) | [01](01-postgres-roles.md), [08](08-operations.md) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 주소로 요청한 사용자 → 사용자별로 보이는 메모 ID

1. **Skydive에 요청** “이 실습에서 ‘같은 주소로 요청한 사용자’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 0-1. 스택 띄우기’입니다.
3. **결과 확인** **사용자별로 보이는 메모 ID**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** anon 키와 service&#95;role 키는 무엇이 같고 무엇이 다른가요? 왜 service&#95;role 키는 브라우저에 두면 안 되나요?

실행기 계획 · 출력 대조 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

모든 명령은 저장소 루트에서 실행합니다. Docker, `curl`, `jq`, `python3`, Node.js 22 이상이 필요합니다. 첫 실행은 이미지 내려받기 때문에 몇 분 걸립니다(이미지 합계 약 5GB).

### LAB 0-1. 스택 띄우기

```bash
source platforms/supabase/labs/env.sh
lab_up
docker compose -f platforms/supabase/labs/compose.yaml ps --format '{{.Service}} {{.Status}}' | sort | sed 's/Up [^(]*/Up /'
```

<!-- lab: expect -->
```text
준비 완료: 게이트웨이 http://127.0.0.1:8000, DB 127.0.0.1:54322 (17.12)
auth Up (healthy)
db Up (healthy)
functions Up (healthy)
gateway Up (healthy)
realtime Up (healthy)
rest Up (healthy)
storage Up (healthy)
```

`env.sh`는 셸 함수(`sbq`, `sbapi`, `sb_user` 등)와 로컬 전용 비밀값을 정의합니다. 7개가 모두 `healthy`면 준비된 것입니다.

### LAB 0-2. API 키는 JWT다

```bash
echo "$SB_ANON_KEY" | cut -c1-40
jwt_claims "$SB_ANON_KEY"
jwt_claims "$SB_SERVICE_KEY"
```

<!-- lab: expect -->
```text
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ
{"exp": 4102444800, "iat": 1764979200, "iss": "supabase-efl-local", "role": "anon"}
{"exp": 4102444800, "iat": 1764979200, "iss": "supabase-efl-local", "role": "service_role"}
```

두 키는 `role` 클레임만 다른 JWT입니다. `env.sh`의 `sb_jwt`가 `SB_JWT_SECRET`으로 서명해 만들었고, Auth·PostgREST·Realtime·Storage·Functions는 같은 비밀로 서명을 검사합니다. 비밀을 아는 사람은 어떤 역할의 키든 만들 수 있으므로, 이 비밀이 프로젝트 전체의 열쇠입니다.

### LAB 0-3. 게이트웨이는 키 없는 요청을 막는다

주소는 그대로 두고 앱이 보내는 키만 바꿔 봅니다. 첫 요청은 키를 빼고, 다음은 틀린 키를 넣고, 마지막에는 이 실습의 공개용 키를 씁니다. 여기까지는 아직 누구도 로그인하지 않았습니다.

```bash
curl --noproxy '*' -s -w ' %{http_code}\n' "$SB_URL/rest/v1/"
curl --noproxy '*' -s -o /dev/null -w '%{http_code}\n' "$SB_URL/rest/v1/" -H "apikey: wrong"
curl --noproxy '*' -s -o /dev/null -w '%{http_code}\n' "$SB_URL/rest/v1/" -H "apikey: $SB_ANON_KEY"
```

<!-- lab: expect -->
```text
{"message":"No API key found in request"}
 401
401
200
```

처음 두 요청은 입구에서 거절됐고(`401`), 마지막 요청은 통과했습니다(`200`). 그렇다면 이 키를 아는 사람은 모두 같은 노트를 볼 수 있을까요? 사용자 두 명을 만들어 확인해 봅시다.

### LAB 0-4. 가입하고 첫 노트 쓰기·읽기

먼저 관리자(postgres)로 테이블을 만들고 "자기 행만" 정책을 겁니다. 정책의 뜻은 [03 강의](03-rls.md)에서 자세히 봅니다.

```bash
sbq <<'SQL'
drop table if exists public.notes cascade;
create table public.notes (
  id bigint generated always as identity primary key,
  owner_id uuid not null default auth.uid(),
  title text not null
);
alter table public.notes enable row level security;
create policy "own notes" on public.notes for all to authenticated
  using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
SQL
ALICE=$(sb_user alice@example.com alice-pw-1)
BOB=$(sb_user bob@example.com bob-pw-1)
TOKEN=$ALICE sbapi POST /rest/v1/notes -H 'Content-Type: application/json' -H 'Prefer: return=representation' \
  -d '{"title":"alice 첫 노트"}' | jq -c '.[0] | {id, title}'
TOKEN=$ALICE sbapi GET '/rest/v1/notes?select=id,title'; echo
TOKEN=$BOB sbapi GET '/rest/v1/notes?select=id,title'; echo
sbapi GET '/rest/v1/notes?select=id,title'; echo
```

<!-- lab: expect -->
```text
{"id":1,"title":"alice 첫 노트"}
[{"id":1,"title":"alice 첫 노트"}]
[]
[]
```

첫 줄은 노트를 쓴 직후의 결과입니다. 이어지는 세 줄은 차례로 alice, bob, 로그인하지 않은 사용자가 읽은 결과입니다. alice의 목록에는 방금 쓴 제목이 있고, 나머지 둘의 목록은 비어 있습니다.

이제 위의 SQL에서 `auth.uid() = owner_id`를 읽어 보세요. 왼쪽은 지금 요청한 사람, 오른쪽은 노트의 주인입니다. 둘이 일치하는 행만 보이도록 한 규칙 덕분에 bob은 요청을 보내고도 빈 목록을 받았습니다. 그래서 `[]`만 보고 노트가 지워졌다고 결론을 내릴 수 없습니다.

### LAB 0-5. 게이트웨이 접근 로그에서 경로 확인

```bash
sleep 1
docker compose -f platforms/supabase/labs/compose.yaml logs --no-log-prefix gateway | grep ' /rest/v1/' | tail -7
```

<!-- lab: expect -->
```text
GET /rest/v1/ -> - 401
GET /rest/v1/ -> - 401
GET /rest/v1/ -> rest 200
POST /rest/v1/notes -> rest 201
GET /rest/v1/notes?select=id,title -> rest 200
GET /rest/v1/notes?select=id,title -> rest 200
GET /rest/v1/notes?select=id,title -> rest 200
```

로그 형식은 `메서드 원래 경로 -> 보낸 클러스터 상태 코드`입니다(게이트웨이 설정 [envoy.template.yaml](../labs/gateway/envoy.template.yaml)). 키가 없거나 틀린 요청은 어느 서비스에도 가지 않고(`-`) 게이트웨이가 바로 401을 돌려줬고, 나머지는 `rest` 클러스터(PostgREST)로 갔습니다.

### LAB 0-6. 서비스마다 다른 DB 역할로 접속한다

```bash
sbq -At -c "select distinct usename from pg_stat_activity
  where backend_type = 'client backend' and (usename like 'supabase%' or usename = 'authenticator') order by 1"
```

<!-- lab: expect -->
```text
authenticator
supabase_admin
supabase_storage_admin
```

`authenticator`(PostgREST), `supabase_admin`(Realtime), `supabase_storage_admin`(Storage)이 커넥션을 열어 두고 있습니다. Auth(`supabase_auth_admin`)는 유휴 커넥션을 닫으므로 요청을 처리하는 순간에만 보일 수 있습니다. 서비스마다 역할이 다르기 때문에, DB 로그나 `pg_stat_activity`에서 "어느 서비스가 이 쿼리를 보냈나"를 역할 이름으로 가려낼 수 있습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 이 LAB은 공식 self-hosted 구성의 축소판 | Studio·Supavisor·imgproxy·로그 분석을 뺐음 | 전체 구성은 [Self-Hosting with Docker](https://supabase.com/docs/guides/self-hosting/docker), 개발용은 Supabase CLI `supabase start`([labs/local-lab.md](../labs/local-lab.md)) |
| 키는 옛 방식(대칭 HS256 JWT)만 | 호스팅 Supabase의 새 키(`sb_publishable_…`·`sb_secret_…`)와 비대칭 서명(JWKS)은 게이트웨이가 변환하는 구조라 축소판에서 뺐음 | 차이는 [02 강의](02-auth-jwt.md) 6절 |
| JWT 비밀 하나가 모든 서비스의 신뢰 근거 | 비밀을 알면 `service_role` 키를 만들 수 있음 | 운영에서는 비밀을 금고에 두고 키 교체 절차를 준비([08](08-operations.md)) |
| `service_role` 키는 RLS를 건너뜀 | 역할에 `BYPASSRLS` 속성 | 브라우저·앱 번들에 절대 넣지 않음. 서버·함수에서만 |
| 가입 즉시 확인(`GOTRUE_MAILER_AUTOCONFIRM=true`) | 메일 서버 없이 LAB을 돌리기 위해 | 운영에서는 이메일 확인을 켜고 SMTP 설정 |
| 호스팅 Supabase와 내부 배치가 다름 | 호스팅은 게이트웨이·풀러·버전이 관리형 | 운영 판단은 실제 프로젝트의 설정·버전을 기준으로 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `lab_up`이 `FAIL: compose up 실패` | 이미지 내려받기 실패, 포트 8000·54322 사용 중 | `docker compose -f platforms/supabase/labs/compose.yaml ps -a`, `ss -ltnp` |
| Auth·Data API 요청이 401 `No API key found` | `apikey` 헤더가 없거나 값이 틀림 | `echo ${#SB_ANON_KEY}`(183자), `source platforms/supabase/labs/env.sh` 다시 |
| `rest` 컨테이너 unhealthy | DB 준비 전 기동, 비밀번호 불일치 | `sblogs rest` |
| `auth`가 재시작 반복 | Auth 마이그레이션 실패(DB 초기화 스크립트 오류) | `sblogs auth 5` |
| 가입 응답의 `access_token`이 `null` | 같은 이메일로 이미 가입됨 | `sb_user`(가입 실패 시 로그인)를 사용 |

## 확인 문제

1. anon 키와 service_role 키는 무엇이 같고 무엇이 다른가요? 왜 service_role 키는 브라우저에 두면 안 되나요?
2. LAB 0-4에서 bob이 0행을 받은 것은 어느 컨테이너의 어떤 기능 때문인가요?
3. Edge Functions 컨테이너는 왜 DB에 직접 접속하지 않아도 사용자별 데이터를 다룰 수 있나요?

<details><summary>답 보기</summary>

1. 둘 다 같은 JWT 비밀로 서명한 JWT이고 `role` 클레임만 다릅니다. `service_role` 역할은 `BYPASSRLS`라 모든 행을 읽고 쓸 수 있으므로, 노출되면 RLS가 전부 무력해집니다.
2. db 컨테이너(Postgres)의 RLS입니다. PostgREST는 bob의 JWT에서 `sub`를 꺼내 세션 설정으로 넘겼을 뿐이고, `auth.uid() = owner_id` 정책이 alice의 행을 걸러냈습니다.
3. 함수가 받은 사용자 JWT를 그대로 Authorization에 실어 게이트웨이의 Data API를 부르면, PostgREST와 RLS가 그 사용자 기준으로 동작하기 때문입니다.

</details>

---

[학습 순서](../learning-path.md) · [다음: 01 Postgres 역할·스키마 →](01-postgres-roles.md)
