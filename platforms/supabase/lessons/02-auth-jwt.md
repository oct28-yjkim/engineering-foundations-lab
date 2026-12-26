# 02. Auth·JWT 딥다이브 — 토큰이 증명하는 것과 증명하지 못하는 것

[← 01 Postgres 역할·스키마](01-postgres-roles.md) · [학습 순서](../learning-path.md) · [다음: 03 RLS →](03-rls.md)

[용어 사전](../glossary.md#인증) · [공식 문서: Auth](https://supabase.com/docs/guides/auth) · [JWT](https://supabase.com/docs/guides/auth/jwts) · [Sessions](https://supabase.com/docs/guides/auth/sessions) · [API keys](https://supabase.com/docs/guides/api/api-keys)

로그아웃했는데 조금 전에 받은 토큰으로 메모를 읽을 수 있습니다. 이미 발급한 **액세스 토큰**은 만료 전까지 유효할 수 있기 때문입니다. 토큰을 새로 발급받는 **리프레시 토큰**과 비교하고, 접근을 즉시 막으려면 무엇을 확인해야 하는지 알아봅니다.

이 강의를 마치면:

- 가입·로그인·갱신·로그아웃을 HTTP로 직접 하고 `auth` 스키마에 남는 행을 찾습니다.
- access token 클레임(`sub`, `role`, `aud`, `exp`, `session_id`, `aal`, `is_anonymous`)을 읽습니다.
- 로그아웃 뒤에도 Data API가 같은 토큰을 받아 주는 것을 재현하고, 그 이유를 설명합니다.
- 서명을 위조한 토큰이 어디서 거절되는지 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| access token | 1시간짜리 일일 출입증 | 사용자가 API를 호출할 때 보내는 JWT입니다. 실습에서는 `GOTRUE_JWT_EXP=3600`으로 유효 시간을 1시간으로 설정합니다. |
| refresh token | 출입증 재발급 쿠폰 | 새 액세스 토큰을 받을 때 쓰는 약 12자의 값입니다. 실습에서는 `auth.refresh_tokens`에 저장하고 사용할 때마다 교체합니다. |
| 세션(session) | 출입 기록 장부의 한 줄 | 로그인 상태를 `auth.sessions`의 한 행에 기록합니다. 액세스 토큰의 `session_id`로 이 행을 찾습니다. |
| `sub` | 신분증 번호 | 사용자 UUID(`auth.users.id`). RLS의 `auth.uid()`가 이 값을 읽음 |
| `role` | 출입증 등급 | `authenticated`(로그인), `anon`, `service_role`. PostgREST가 이 이름으로 `SET ROLE` |
| `aal` | 인증 강도 | `aal1`=비밀번호 등 1단계, `aal2`=MFA 통과 |
| `app_metadata` / `user_metadata` | 회사가 적는 칸 / 본인이 적는 칸 | `user_metadata`는 사용자가 직접 바꿀 수 있으므로 권한 판단에 쓰면 안 됨 |
| 익명 로그인(anonymous sign-in) | 이름 없는 임시 출입증 | 이메일 없이 사용자 행을 만듦. 역할은 `authenticated`, 클레임 `is_anonymous=true` |
| JWT 비밀(JWT secret) | 도장 | HS256 서명 키. Auth가 찍고, 나머지 서비스가 같은 키로 확인 |

## 2. 구조

**그림 2-1. 물리 구조: Auth 컨테이너와 auth 스키마**

```mermaid
flowchart TB
    CLIENT["클라이언트"]
    subgraph NET["Docker 네트워크"]
        GW["gateway (Envoy)<br/>:8000 /auth/v1"]
        AUTH["auth (GoTrue, Go)<br/>:9999"]
        REST["rest (PostgREST)"]
        subgraph DBC["db 컨테이너"]
            AS[("스키마 auth<br/>users · identities · sessions<br/>refresh_tokens · audit_log_entries")]
        end
    end
    SECRET["JWT 비밀<br/>환경 변수 GOTRUE_JWT_SECRET<br/>= PGRST_JWT_SECRET"]
    CLIENT -->|"POST /auth/v1/token"| GW
    GW -->|"접두사 떼고 전달"| AUTH
    AUTH -->|"supabase_auth_admin으로 SQL"| AS
    SECRET -.->|"서명"| AUTH
    SECRET -.->|"검증"| REST
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class GW,AUTH,REST proc
    class AS store
    class SECRET ctrl
    class CLIENT ext
```

**그림 2-2. 논리 구조: 사용자·세션·토큰의 관계**

```mermaid
flowchart LR
    U["auth.users<br/>id · email · encrypted_password<br/>raw_app_meta_data"] -->|"1:N 로그인 수단"| I["auth.identities<br/>provider=email"]
    U -->|"1:N 로그인마다"| S["auth.sessions<br/>id · aal · not_after"]
    S -->|"1:N 갱신마다 새 행"| RT["auth.refresh_tokens<br/>token · revoked · parent"]
    S -.->|"session_id 클레임"| AT["access token (JWT)<br/>DB에 저장 안 됨"]
    U -.->|"sub 클레임"| AT
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class U,I,S,RT store
```

access token은 어디에도 저장되지 않습니다. 서명만 맞으면 믿는 "자기 완결형" 증명서라서 빠르지만, 발급 뒤에는 취소할 장부가 없습니다.

| 구성 요소 | 하는 일 |
| --- | --- |
| GoTrue 서버 | 가입·로그인·토큰 발급·갱신·로그아웃, 이메일·OAuth·OTP·MFA, 관리 API(`/admin/*`) |
| `auth.users` | 사용자 한 명 = 한 행. 비밀번호는 bcrypt 해시(`encrypted_password`) |
| `auth.sessions` / `auth.refresh_tokens` | 로그인 상태와 재발급 쿠폰. 로그아웃하면 지워짐 |
| `auth.uid()`·`auth.jwt()` | SQL에서 현재 요청의 클레임을 읽는 함수(PostgREST가 `request.jwt.claims`에 넣은 값) |

## 3. 동작 흐름

**그림 2-3a. 동작 흐름: 로그인과 토큰 갱신**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant A as Auth (GoTrue)
    participant D as auth 스키마
    C->>A: POST /token?grant_type=password
    A->>D: 비밀번호 해시 비교, sessions·refresh_tokens INSERT
    A-->>C: access token AT1 (exp=+1h) + refresh token RT1
    C->>A: POST /token?grant_type=refresh_token (RT1)
    A->>D: RT1 revoked=true, RT2 INSERT
    A-->>C: AT2 + RT2
```

갱신한 토큰으로 로그아웃을 요청합니다.

**그림 2-3b. 동작 흐름: 로그아웃으로 세션 종료**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant A as Auth (GoTrue)
    participant D as auth 스키마
    C->>A: POST /logout (Bearer AT2)
    A->>D: 세션과 refresh token 삭제
    A-->>C: 204
```

로그아웃 직후에도 기존 액세스 토큰을 어디에서 검사하는지에 따라 결과가 달라집니다.

**그림 2-3c. 동작 흐름: 남은 토큰으로 두 API를 호출한 결과**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant A as Auth (GoTrue)
    participant D as auth 스키마
    participant R as Data API (PostgREST)
    C->>R: GET /notes (Bearer AT2)
    R->>R: 서명·만료만 검사 → 통과
    R-->>C: 200 (데이터 반환)
    C->>A: GET /user (Bearer AT2)
    A->>D: session_id 조회 → 없음
    A-->>C: 403 session_not_found
```

같은 AT2를 두고 Auth는 거절하고 Data API는 받아 줍니다. Auth는 세션 테이블을 확인하지만 PostgREST는 DB의 세션을 보지 않기 때문입니다. 이 간격(최대 `exp`까지)을 줄이려면 만료 시간을 짧게 두거나, RLS 정책에서 `auth.sessions`·멤버십 테이블 같은 현재 상태를 함께 확인합니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 요청(게이트웨이 `/auth/v1` 기준) |
| --- | --- |
| 이메일 가입 | `POST /signup {"email","password"}` |
| 비밀번호 로그인 | `POST /token?grant_type=password` |
| 토큰 갱신 | `POST /token?grant_type=refresh_token {"refresh_token"}` |
| 내 정보 | `GET /user` (Bearer access token) |
| 메타데이터 수정 | `PUT /user {"data":{…}}` → `user_metadata` |
| 로그아웃 | `POST /logout` (기본 scope=global: 그 사용자의 모든 세션) |
| 익명 로그인 | `POST /signup {}` (`GOTRUE_EXTERNAL_ANONYMOUS_USERS_ENABLED=true`일 때) |
| 사용자 관리(서버 전용) | `GET/POST /admin/users` (service_role 키) |
| 설정 확인 | `GET /settings` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　로그아웃과 토큰 만료 시각 → 세션 상태와 API의 허용 여부

1. **Skydive에 요청** “이 실습에서 ‘로그아웃과 토큰 만료 시각’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 2-1. access token 클레임 읽기’입니다.
3. **결과 확인** **세션 상태와 API의 허용 여부**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 로그아웃한 사용자의 access token이 Data API에서는 통하고 /auth/v1/user에서는 막히는 이유는?

실행기 계획 · 출력 대조 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source platforms/supabase/labs/env.sh
lab_up >/dev/null
sb_ensure_notes          # 00 강의의 notes 테이블(자기 행만 정책)이 없으면 만듦
CAROL=$(sb_user carol@example.com carol-pw-1)
[ "${#CAROL}" -gt 500 ] && echo "carol 토큰 받음"
```

<!-- lab: expect -->
```text
carol 토큰 받음
```

### LAB 2-1. access token 클레임 읽기

```bash
jwt_claims "$CAROL" | jq -c '{role, aud, aal, is_anonymous, email, iss, provider: .app_metadata.provider}'
jwt_claims "$CAROL" | jq '.exp - .iat'
```

<!-- lab: expect -->
```text
{"role":"authenticated","aud":"authenticated","aal":"aal1","is_anonymous":false,"email":"carol@example.com","iss":"http://127.0.0.1:8000/auth/v1","provider":"email"}
3600
```

`exp - iat = 3600`초. 이 토큰은 1시간 동안 서명만으로 통합니다.

### LAB 2-2. auth 스키마에 남은 행

```bash
UID_C=$(sb_uid "$CAROL")
sbq -c "select email, encrypted_password like '\$2a\$%' as bcrypt, email_confirmed_at is not null as confirmed
  from auth.users where id = '$UID_C'"
sbq -At -c "select 'identities=' || (select count(*) from auth.identities where user_id = '$UID_C')
  || ' has_session=' || exists (select 1 from auth.sessions where user_id = '$UID_C')"
```

<!-- lab: expect -->
```text
       email       | bcrypt | confirmed
-------------------+--------+-----------
 carol@example.com | t      | t
(1 row)

identities=1 has_session=true
```

비밀번호는 bcrypt 해시로만 남습니다. 이메일 가입이라 로그인 수단(`identities`)이 하나 있고, 가입 응답으로 토큰을 받는 순간 세션 행이 생겼습니다. 로그인할 때마다 세션 행이 하나씩 늘어납니다.

### LAB 2-3. 갱신하면 refresh token이 바뀐다

```bash
R1=$(sbapi POST '/auth/v1/token?grant_type=password' -H 'Content-Type: application/json' \
  -d '{"email":"carol@example.com","password":"carol-pw-1"}')
AT1=$(jq -r .access_token <<<"$R1"); RT1=$(jq -r .refresh_token <<<"$R1")
R2=$(sbapi POST '/auth/v1/token?grant_type=refresh_token' -H 'Content-Type: application/json' -d "{\"refresh_token\":\"$RT1\"}")
AT2=$(jq -r .access_token <<<"$R2"); RT2=$(jq -r .refresh_token <<<"$R2")
echo "RT1 길이 ${#RT1}, RT2 길이 ${#RT2}, 같은가: $([ "$RT1" = "$RT2" ] && echo 예 || echo 아니오)"
echo "같은 세션인가: $([ "$(jwt_claims "$AT1" | jq -r .session_id)" = "$(jwt_claims "$AT2" | jq -r .session_id)" ] && echo 예 || echo 아니오)"
SID=$(jwt_claims "$AT2" | jq -r .session_id)
sbq -c "select revoked, parent is null as first from auth.refresh_tokens where session_id = '$SID' order by id"
```

<!-- lab: expect -->
```text
RT1 길이 12, RT2 길이 12, 같은가: 아니오
같은 세션인가: 예
 revoked | first
---------+-------
 t       | t
 f       | f
(2 rows)
```

갱신은 같은 세션 안에서 refresh token을 새것으로 바꾸고(이전 것은 `revoked=t`), access token도 새로 줍니다. 탈취된 옛 refresh token을 다시 쓰면 재사용 감지로 세션 전체가 끊깁니다(재사용 허용 간격 `GOTRUE_SECURITY_REFRESH_TOKEN_REUSE_INTERVAL` 기본 10초).

### LAB 2-4. 로그아웃해도 access token은 Data API에서 통한다

```bash
TOKEN=$AT2 sbapi POST /auth/v1/logout -o /dev/null -w 'logout %{http_code}\n'
TOKEN=$AT2 sbapi GET '/rest/v1/notes?select=id' -o /dev/null -w 'rest   %{http_code}\n'
TOKEN=$AT2 sbapi GET /auth/v1/user -w ' user %{http_code}\n'
sbapi POST '/auth/v1/token?grant_type=refresh_token' -H 'Content-Type: application/json' \
  -d "{\"refresh_token\":\"$RT2\"}" -w ' refresh %{http_code}\n'
```

<!-- lab: expect -->
```text
logout 204
rest   200
{"code":403,"error_code":"session_not_found","msg":"Session from session_id claim in JWT does not exist"} user 403
{"code":400,"error_code":"refresh_token_not_found","msg":"Invalid Refresh Token: Refresh Token Not Found"} refresh 400
```

로그아웃 직후에도 Data API는 200입니다. Auth의 `/user`와 갱신은 세션이 사라졌으니 거절합니다. 앱 화면에서 로그아웃 버튼을 눌러도, 그 전에 유출된 access token은 최대 1시간 동안 데이터를 읽을 수 있습니다.

### LAB 2-5. 위조한 토큰은 어디서 막히나

내용(payload)의 `role`을 `service_role`로 바꾸고 서명은 그대로 둔 토큰, 그리고 다른 비밀로 서명한 토큰을 만듭니다.

```bash
FORGED=$(python3 - "$CAROL" <<'PY'
import base64, json, sys
h, p, s = sys.argv[1].split(".")
c = json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4)))
c["role"] = "service_role"
p2 = base64.urlsafe_b64encode(json.dumps(c).encode()).rstrip(b"=").decode()
print(f"{h}.{p2}.{s}")
PY
)
OTHER=$(SB_JWT_SECRET="someone-elses-secret-with-32-chars-long!!" sb_jwt service_role)
TOKEN=$FORGED sbapi GET /rest/v1/notes; echo
TOKEN=$OTHER sbapi GET /rest/v1/notes; echo
TOKEN=$OTHER sbapi GET /auth/v1/user -w ' %{http_code}\n'
```

<!-- lab: expect -->
```text
{"code":"PGRST301","details":"None of the keys was able to decode the JWT","hint":null,"message":"No suitable key or wrong key type"}
{"code":"PGRST301","details":"None of the keys was able to decode the JWT","hint":null,"message":"No suitable key or wrong key type"}
{"code":403,"error_code":"bad_jwt","msg":"invalid JWT: unable to parse or verify signature, token signature is invalid: signature is invalid"} 403
```

PostgREST는 `PGRST301`(서명 불일치)로 거절합니다. 비밀을 모르는 한 역할을 바꿀 수 없습니다. 반대로 말하면, 비밀이 새면 누구든 `service_role` 토큰을 만들 수 있습니다.

### LAB 2-6. 사용자가 고칠 수 있는 칸, 없는 칸

LAB 2-4의 로그아웃은 기본값 `scope=global`이라 carol의 **모든** 세션을 끝냈습니다. 처음 받은 `$CAROL` 토큰도 Auth에서는 더 이상 통하지 않으므로 다시 로그인합니다.

```bash
TOKEN=$CAROL sbapi GET /auth/v1/user | jq -r .error_code
CAROL=$(sb_login carol@example.com carol-pw-1)
TOKEN=$CAROL sbapi PUT /auth/v1/user -H 'Content-Type: application/json' -d '{"data":{"role":"admin"}}' \
  | jq -c '{user_metadata: .user_metadata.role, app_metadata: .app_metadata}'
APIKEY=$SB_SERVICE_KEY sbapi PUT "/auth/v1/admin/users/$UID_C" -H 'Content-Type: application/json' \
  -d '{"app_metadata":{"tenant":"t1"}}' | jq -c '.app_metadata'
sbapi GET "/auth/v1/admin/users/$UID_C" -w ' %{http_code}\n'
```

<!-- lab: expect -->
```text
session_not_found
{"user_metadata":"admin","app_metadata":{"provider":"email","providers":["email"]}}
{"provider":"email","providers":["email"],"tenant":"t1"}
{"code":403,"error_code":"not_admin","msg":"User not allowed"} 403
```

사용자는 자기 `user_metadata`에 `role: admin`을 써 넣을 수 있습니다. 권한 판단에는 서버만 쓰는 `app_metadata`(관리 API, service_role 키 필요)나 DB 테이블을 씁니다. anon 키로 관리 API를 부르면 403입니다. 단, `app_metadata`도 **토큰을 새로 받을 때까지** 옛 값이 클레임에 남습니다.

### LAB 2-7. 익명 로그인

```bash
ANONU=$(sbapi POST /auth/v1/signup -H 'Content-Type: application/json' -d '{}' | jq -r .access_token)
jwt_claims "$ANONU" | jq -c '{role, is_anonymous, email}'
TOKEN=$ANONU sbapi POST /rest/v1/notes -H 'Content-Type: application/json' -d '{"title":"익명 메모"}' -w '%{http_code}\n'
```

<!-- lab: expect -->
```text
{"role":"authenticated","is_anonymous":true,"email":""}
201
```

익명 사용자도 역할은 `authenticated`이고 `sub`가 있으므로 "자기 행만" 정책을 통과해 쓸 수 있습니다. 익명 사용자를 막으려면 정책에 `(auth.jwt() ->> 'is_anonymous')::boolean is false`를 더합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 로그아웃·사용자 삭제 뒤에도 access token은 `exp`까지 Data API에서 유효 | 서비스들이 서명·만료만 검사(세션 조회 없음) | JWT 만료 짧게(기본 3600초, 너무 짧으면 갱신 부하). 즉시 철회가 필요한 권한은 RLS에서 DB 상태 확인 |
| `user_metadata`는 사용자가 바꿈 | `PUT /user`로 누구나 수정 | 권한은 `app_metadata` 또는 DB 테이블로 |
| `app_metadata` 변경은 다음 토큰부터 반영 | 클레임은 발급 순간의 사본 | 중요한 변경 뒤 클라이언트가 `refreshSession` 하게 하거나 DB 조회로 판단 |
| JWT 비밀 하나로 모든 역할 토큰 생성 가능 | 대칭 서명(HS256) | 호스팅 Supabase는 비대칭 서명 키(ES256, JWKS 공개 키로 검증)와 새 API 키로 전환 중. 비밀 교체 시 모든 토큰·키 재발급 |
| 새 API 키(`sb_publishable_…`·`sb_secret_…`)는 이 LAB에 없음 | 게이트웨이가 새 키를 내부 JWT로 바꾸는 구조, 축소판에서 생략 | 호스팅·공식 self-hosted에서 확인. 새 키는 JWT가 아니라 교체·폐기가 독립적 |
| 가입 즉시 확인(LAB 설정) | 메일 서버 없이 실습 | 운영은 `GOTRUE_MAILER_AUTOCONFIRM=false` + SMTP, 가입 남용 방지(CAPTCHA, 속도 제한) |
| 속도 제한 | GoTrue 기본: 이메일 발송·토큰 갱신 등에 시간당 한도 | 부하 시험 전 한도 확인(`GOTRUE_RATE_LIMIT_*`) |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| Data API `401 PGRST301` / `JWSError` | 서명 비밀 불일치, 토큰 잘림 | `jwt_claims "$TOKEN"`, Auth와 PostgREST의 비밀이 같은지 |
| Data API `401 PGRST303` "JWT expired" | access token 만료 | `jwt_claims "$TOKEN"`의 `exp`와 `date +%s` 비교, 갱신 |
| `/auth/v1/user` 403 `session_not_found` | 로그아웃·세션 만료로 세션 행이 없음 | `select * from auth.sessions where id = '<session_id>'` |
| 갱신 400 `refresh_token_not_found` / `already_used` | 이미 쓴 refresh token, 로그아웃됨 | `auth.refresh_tokens`의 `revoked` |
| 가입 응답 `user_already_exists` | 같은 이메일 | 로그인으로 전환(`sb_user`) |

## 확인 문제

1. 로그아웃한 사용자의 access token이 Data API에서는 통하고 `/auth/v1/user`에서는 막히는 이유는?
2. "관리자만 수정" 정책을 `auth.jwt() -> 'user_metadata' ->> 'role' = 'admin'`으로 쓰면 무엇이 문제인가요?
3. 퇴사자의 권한을 즉시 막아야 합니다. 토큰 만료를 기다리지 않으려면 정책을 어떻게 짜야 하나요?

<details><summary>답 보기</summary>

1. PostgREST는 JWT의 서명과 `exp`만 검사하고 `auth.sessions`를 보지 않습니다. Auth의 `/user`는 `session_id`로 세션 행을 조회하므로 로그아웃 뒤에는 403입니다.
2. `user_metadata`는 사용자가 `PUT /user`로 직접 바꿀 수 있어, 누구나 자기를 admin으로 만들 수 있습니다(LAB 2-6).
3. 정책에서 토큰 클레임 대신 DB의 현재 멤버십 테이블(예: `members.active = true`)이나 `auth.sessions` 존재를 확인합니다. 행을 바꾸는 즉시 다음 요청부터 막힙니다.

</details>

---

[← 01 Postgres 역할·스키마](01-postgres-roles.md) · [학습 순서](../learning-path.md) · [다음: 03 RLS →](03-rls.md)
