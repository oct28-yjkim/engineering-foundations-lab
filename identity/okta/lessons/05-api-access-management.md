# 05. API 접근 권한 — 조회는 되는데 저장하면 403이 뜰 때

[← 04 SSO 세션·MFA](04-sso-session-mfa.md) · [학습 순서](../learning-path.md) · [다음: 06 SCIM 프로비저닝 →](06-provisioning-scim.md)

같은 프로그램이 같은 토큰을 보냈습니다. 지난달 보고서 목록을 요청하니 `200`과 함께 자료가 돌아왔습니다. 새 보고서를 만들려고 하자 `403`이 나왔습니다. 토큰을 새로 받으면 해결될까요?

먼저 토큰에서 허용한 작업의 범위인 **scope**를 읽어 봅니다. 이 예제의 `reports:read`는 읽기를 뜻합니다. 같은 범위로 다시 발급받아도 쓰기는 거절됩니다. 이번에는 API가 토큰을 받아들이지 못한 경우와, 토큰을 확인하고도 작업을 허용하지 않은 경우를 응답에서 구분해 봅니다.

[용어 사전](../glossary.md#05-api-보호) · [공식 문서: 인증 서버](https://developer.okta.com/docs/concepts/auth-servers/) · [액세스 정책 구성](https://developer.okta.com/docs/guides/configure-access-policy/main/) · [서비스 앱(클라이언트 자격 증명)](https://developer.okta.com/docs/guides/implement-grant-type/clientcreds/main/) · [액세스 토큰 검사](https://developer.okta.com/docs/guides/validate-access-tokens/main/) · [RFC 7662 토큰 조회](https://www.rfc-editor.org/rfc/rfc7662)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- 서비스 앱이 클라이언트 자격 증명으로 받은 토큰이 API에서 200·403·401로 갈리는 이유를 클레임으로 설명합니다.
- 허용되지 않은 범위를 요청하면 토큰 자체가 거부되는 것을 확인합니다.
- 사용자 로그인(위임) 토큰과 서비스 토큰이 같은 API에서 어떻게 구분되는지 봅니다.
- 토큰을 폐기한 뒤 로컬 JWT 검사와 토큰 조회 검사의 결과 차이를 실측합니다.

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 리소스 서버 | 금고 | 액세스 토큰을 받아 API를 제공하는 서버. LAB은 보고서 API(`:18082`) |
| 커스텀 인증 서버 | 금고 전용 출입증 발급기 | 우리 API용 범위·클레임·정책을 정의하는 Okta 인증 서버. 기본 이름 `default` |
| 범위(scope) | 출입증에 찍힌 허용 층 | API가 허용한 작업을 가리키는 이름입니다. Okta 토큰의 `scp` 목록에 있는 `reports:read`는 보고서 읽기를 뜻합니다. |
| 대상(audience, `aud`) | 출입증의 발급 대상 건물 | 이 토큰을 받아야 할 API. Okta `default`의 기본값 `api://default`, LAB `reports-api` |
| 액세스 정책 | 발급 규칙 | 어떤 앱·사용자·grant type에 어떤 범위를 줄지, 토큰 수명은 얼마인지 |
| 서비스 앱 | 무인 배치 서버 | 사람의 로그인 없이 자체 자격 증명으로 토큰을 받는 프로그램입니다. Okta에서는 API Services 유형을 사용합니다. |
| 위임 토큰 | 사용자 대신 받은 출입증 | 사용자가 로그인한 앱이 사용자 권한 범위로 받은 토큰. `sub`가 사용자 |
| 토큰 조회(introspection) | 발급처에 전화해 확인 | `/introspect`에 토큰을 보내 지금도 유효한지(`active`) 묻는 것 |
| 폐기(revocation) | 출입증 무효 신고 | `/revoke`로 토큰을 무효화합니다. JWT의 서명과 만료 시각만 검사하는 서버는 폐기 사실을 바로 알 수 없습니다. |
| `private_key_jwt` | 비밀번호 대신 도장 | 클라이언트가 자기 개인 키로 서명한 JWT로 인증. 비밀값을 서버에 두지 않음 |

## 2. 구조

| 구성 요소 | Okta | LAB | 하는 일 |
| --- | --- | --- | --- |
| 인증 서버 | `/oauth2/default`(커스텀), Security › API › Authorization Servers | realm `efl` | 토큰 발급, JWKS |
| 범위 | 인증 서버 › Scopes `reports:read`·`reports:write` | 클라이언트 범위 `reports:read`·`reports:write` | 권한 이름 |
| 대상 | 인증 서버 › Settings › Audience | 범위의 audience 매퍼 → `reports-api` | 토큰 `aud` |
| 액세스 정책 | 인증 서버 › Access Policies(앱별 규칙: grant type, 범위, 수명) | 클라이언트별 선택 범위 목록(svc-reports만 reports 범위) | 누구에게 어떤 범위 |
| 서비스 앱 | API Services 앱 | `svc-reports`, `svc-other` | 클라이언트 자격 증명 |
| 리소스 서버 | 우리 API + Okta JWT Verifier 라이브러리 | `servers.py api`: `/reports`(로컬 JWT), `/reports-strict`(+ 토큰 조회) | 검사·인가 |

**그림 5-1. 물리 구조: API가 토큰을 검사할 때 닿는 곳**

```mermaid
flowchart TB
    subgraph BATCH["배치 서버"]
        SVC["svc-reports<br/>client_id · 비밀값"]
    end
    subgraph APIHOST["API 서버"]
        API["보고서 API<br/>:18082"]
        CACHE[("JWKS 캐시<br/>api-jwks.json")]
    end
    subgraph IDP["Okta 커스텀 인증 서버 (LAB: Keycloak)"]
        TOK["/token"]
        KEYS["/keys"]
        INTRO["/introspect"]
    end
    SVC -->|"1 client_credentials + scope"| TOK
    SVC -->|"2 Bearer 액세스 토큰"| API
    API -->|"3 서명 검사"| CACHE
    API -.->|"모르는 kid면 다시 받기"| KEYS
    API -.->|"4 민감 작업만 조회"| INTRO
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class API,TOK,KEYS,INTRO proc
    class CACHE store
    class SVC ext
```

**그림 5-2. 논리 구조: 앱·범위·대상·정책의 관계**

```mermaid
flowchart LR
    AS["커스텀 인증 서버<br/>aud = reports-api"] -->|"1:N 정의"| SCOPE["범위<br/>reports:read · reports:write"]
    AS -->|"1:N 가짐"| POLICY["액세스 정책<br/>대상 앱 · 규칙"]
    POLICY -->|"허용"| SVC["svc-reports<br/>read · write"]
    POLICY -.->|"허용 안 함"| OTHER["svc-other<br/>범위 없음"]
    SVC -->|"요청"| TOKEN["액세스 토큰<br/>aud · scope · azp"]
    TOKEN -->|"검사"| API["보고서 API<br/>GET=read, POST=write"]
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class POLICY ctrl
```

## 3. 동작 흐름

**그림 5-3. 동작 흐름: 서비스 토큰 발급과 API의 인가 판단**

```mermaid
sequenceDiagram
    autonumber
    participant S as svc-reports
    participant O as 인증 서버
    participant A as 보고서 API
    S->>O: POST /token grant_type=client_credentials, scope=reports:read
    O->>O: 액세스 정책: 이 앱에 이 범위 허용?
    alt 허용
        O-->>S: 액세스 토큰 (aud=reports-api, scope=reports:read)
    else 허용 안 함
        O-->>S: 400 invalid_scope
    end
    S->>A: GET /reports (Bearer)
    A->>A: 서명 → iss → exp → aud → scope
    alt GET이고 reports:read 있음
        A-->>S: 200
    else POST인데 reports:write 없음
        A-->>S: 403 insufficient_scope
    else aud가 다름
        A-->>S: 401 invalid_token
    end
```

- **401**은 "토큰을 믿을 수 없다"(서명·만료·대상 오류), **403**은 "믿지만 이 작업은 허락되지 않았다"(범위 부족)입니다. 응답 헤더 `WWW-Authenticate: Bearer error="…"`로 구분해 줍니다([RFC 6750](https://www.rfc-editor.org/rfc/rfc6750#section-3.1)).
- 범위는 토큰을 **발급할 때** 정책으로 한 번, API가 **사용할 때** 한 번 더 검사합니다. 둘 중 하나만 하면 정책 실수 하나로 권한이 새어 나갑니다.

## 4. 기능 한눈에

| 하고 싶은 것 | Okta | LAB 명령 |
| --- | --- | --- |
| 범위 만들기 | `POST /api/v1/authorizationServers/default/scopes` | `realm/efl-realm.json`의 `clientScopes` |
| 정책·규칙 | `POST …/default/policies`, `POST …/policies/{id}/rules` | 클라이언트 `optionalClientScopes` |
| 서비스 토큰 | `POST /oauth2/default/v1/token grant_type=client_credentials` | `token_cc svc-reports reports:read` |
| API 호출 | `Authorization: Bearer …` | `api_call 토큰 GET /reports` |
| 토큰 조회 | `POST /oauth2/default/v1/introspect` | `jcurl -u reports-api:… $OIDC/token/introspect` |
| 폐기 | `POST /oauth2/default/v1/revoke` | `jcurl -u svc-reports:… $OIDC/revoke` |
| 키 기반 클라이언트 인증 | 앱 Client authentication = Public key / Private key | (LAB 생략) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　읽기와 쓰기의 요청 범위 → 작업별 상태 코드와 거절 근거

1. **Skydive에 요청** “이 실습에서 ‘읽기와 쓰기의 요청 범위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 5-1. 범위대로 갈리는 응답’입니다.
3. **결과 확인** **작업별 상태 코드와 거절 근거**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** svc-other가 reports:read를 요청했을 때 API까지 가지도 못한 이유는 무엇입니까?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 1 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source identity/okta/labs/env.sh
lab_up >/dev/null
T=$OKTA_LAB_RUN
svc_restart api
```

### LAB 5-1. 범위대로 갈리는 응답

```bash
R=$(token_cc svc-reports reports:read)
oidp jwt "$R" --claims aud,azp,scope
api_call "$R"
api_call "$R" POST
```

<!-- lab: expect -->
```text
header: {"alg": "RS256", "typ": "JWT", "kid": "<KID>"}
aud: "reports-api"
azp: "svc-reports"
scope: "reports:read"
{"reports": ["2026-11 매출", "2026-11 비용"], "client": "svc-reports"} HTTP 200
{"error": "insufficient_scope", "error_description": "scope 부족 (필요 reports:write, 토큰 reports:read)"} HTTP 403
```

같은 토큰이 읽기는 200, 쓰기는 403입니다. 쓰기 범위까지 요청하면 쓰기도 됩니다.

```bash
W=$(token_cc svc-reports "reports:read reports:write")
oidp jwt "$W" --claims scope | tr ' ' '\n' | grep -c 'reports:'
api_call "$W" POST
```

<!-- lab: expect -->
```text
2
{"reports": "created", "client": "svc-reports"} HTTP 200
```

### LAB 5-2. 정책이 허용하지 않은 앱

`svc-other`에는 보고서 범위가 허용되지 않았습니다. 범위 없이 받은 토큰은 `aud`가 없어 API가 401로 거절하고, 범위를 요청하면 인증 서버가 토큰을 주지 않습니다.

```bash
api_call "$(token_cc svc-other)"
jcurl -u svc-other:svc-other-secret -d grant_type=client_credentials -d scope=reports:read "$OIDC/token" | jq -c '{error, error_description}'
```

<!-- lab: expect -->
```text
{"error": "invalid_token", "error_description": "aud 불일치 (토큰 aud=없음, 기대 reports-api)"} HTTP 401
{"error":"invalid_scope","error_description":"Invalid scopes: reports:read"}
```

### LAB 5-3. 사용자 위임 토큰

alice가 web-app에서 `reports:read`를 함께 요청해 로그인하면, web-app은 alice 대신 API를 부를 수 있는 토큰을 받습니다. `sub`가 사람이고 `azp`가 web-app입니다.

```bash
oidp authorize --client web-app --user alice --scope "openid reports:read" --out $T/l05.json >/dev/null
U=$(token_code $T/l05.json | jq -r .access_token)
oidp jwt "$U" --claims aud,azp,preferred_username,scope
api_call "$U"
```

<!-- lab: expect -->
```text
header: {"alg": "RS256", "typ": "JWT", "kid": "<KID>"}
aud: "reports-api"
azp: "web-app"
preferred_username: "alice"
scope: "email openid profile reports:read"
{"reports": ["2026-11 매출", "2026-11 비용"], "client": "web-app"} HTTP 200
```

서비스 토큰(`svc-reports`)에는 `preferred_username`이 없고, 위임 토큰에는 있습니다. API는 "어떤 앱이"(`azp`)와 "누구를 대신해"(`sub`)를 둘 다 보고 판단할 수 있습니다. Okta 액세스 토큰은 앱이 `cid`, 사용자가 `uid`·`sub` 클레임입니다.

### LAB 5-4. 폐기한 토큰: 로컬 검사 vs 토큰 조회

```bash
R=$(token_cc svc-reports reports:read)
echo "조회(폐기 전): $(jcurl -u reports-api:reports-api-secret -d "token=$R" "$OIDC/token/introspect" | jq -c '{active, client_id, scope}')"
jcurl -u svc-reports:svc-reports-secret -d "token=$R" -d token_type_hint=access_token "$OIDC/revoke" -w 'revoke HTTP %{http_code}\n'
echo "조회(폐기 후): $(jcurl -u reports-api:reports-api-secret -d "token=$R" "$OIDC/token/introspect" | jq -c '{active}')"
api_call "$R" GET /reports
api_call "$R" GET /reports-strict
```

<!-- lab: expect -->
```text
조회(폐기 전): {"active":true,"client_id":"svc-reports","scope":"reports:read"}
revoke HTTP 200
조회(폐기 후): {"active":false}
{"reports": ["2026-11 매출", "2026-11 비용"], "client": "svc-reports"} HTTP 200
{"error": "invalid_token", "error_description": "introspection active=false (폐기·세션 종료)"} HTTP 401
```

- `/reports`는 서명·만료만 보므로 폐기된 토큰을 **만료(LAB 5분)까지** 통과시킵니다.
- `/reports-strict`는 매 요청마다 인증 서버에 물어 거부합니다. 대신 요청마다 왕복이 생기고 인증 서버 요청 한도를 씁니다.
- 실무에서는 액세스 토큰을 짧게(5~15분) 두고 로컬 검사를 기본으로, 돈·권한을 바꾸는 작업만 토큰 조회를 겹칩니다.

API 쪽 판단 기록입니다.

```bash
api_log 6
```

<!-- lab: expect -->
```text
POST /reports -> 403 insufficient_scope (scope 부족 (필요 reports:write, 토큰 reports:read))
POST /reports -> 200 client=svc-reports
GET /reports -> 401 invalid_token (aud 불일치 (토큰 aud=없음, 기대 reports-api))
GET /reports -> 200 client=web-app
GET /reports -> 200 client=svc-reports
GET /reports-strict -> 401 invalid_token (introspection active=false (폐기·세션 종료))
```

### LAB 5-5. Okta에서 범위·정책·서비스 앱 (선택)

<!-- lab: skip reason="Okta Integrator 무료 org와 API 토큰 필요" -->
```bash
AS=default
okta POST /api/v1/authorizationServers/$AS/scopes '{"name":"reports:read","description":"보고서 읽기","consent":"IMPLICIT"}' | jq -r .name
APP=$(okta POST /api/v1/apps '{"name":"oidc_client","label":"efl-svc-reports","signOnMode":"OPENID_CONNECT",
  "credentials":{"oauthClient":{"token_endpoint_auth_method":"client_secret_basic"}},
  "settings":{"oauthClient":{"application_type":"service","response_types":["token"],"grant_types":["client_credentials"]}}}')
CID=$(echo "$APP" | jq -r .credentials.oauthClient.client_id); SEC=$(echo "$APP" | jq -r .credentials.oauthClient.client_secret)
POL=$(okta POST /api/v1/authorizationServers/$AS/policies "{\"type\":\"OAUTH_AUTHORIZATION_POLICY\",\"name\":\"reports\",\"status\":\"ACTIVE\",\"priority\":1,
  \"conditions\":{\"clients\":{\"include\":[\"$CID\"]}}}" | jq -r .id)
okta POST /api/v1/authorizationServers/$AS/policies/$POL/rules '{"name":"svc-read","type":"RESOURCE_ACCESS","priority":1,
  "conditions":{"grantTypes":{"include":["client_credentials"]},"scopes":{"include":["reports:read"]}},
  "actions":{"token":{"accessTokenLifetimeMinutes":15}}}' | jq -r .status
TOK=$(curl -s -u "$CID:$SEC" -d grant_type=client_credentials -d scope=reports:read "$OKTA_ORG_URL/oauth2/$AS/v1/token" | jq -r .access_token)
echo "$TOK" | cut -d. -f2 | tr '_-' '/+' | base64 -d 2>/dev/null | jq -c '{iss, aud, cid, scp, ttl: (.exp - .iat)}'
curl -s -u "$CID:$SEC" -d "token=$TOK" -d token_type_hint=access_token "$OKTA_ORG_URL/oauth2/$AS/v1/introspect" | jq -c '{active, scope}'
```

**출력 예시**

```text
reports:read
ACTIVE
{"iss":"https://integrator-1234567.okta.com/oauth2/default","aud":"api://default","cid":"0oa…","scp":["reports:read"],"ttl":900}
{"active":true,"scope":"reports:read"}
```

Okta 토큰은 `scp`가 배열이고 앱 ID가 `cid`입니다. 정책 규칙의 수명 15분이 `exp - iat = 900`으로 보입니다. Integrator Free org에는 API Access Management가 포함되지만, 운영 org에서는 별도 구매(상위 에디션 포함) 기능입니다([가격표](https://www.okta.com/pricing/)).

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| org 인증 서버 토큰은 우리 API 검사 대상이 아님 | 대상·범위·정책을 바꿀 수 없음 | 우리 API는 커스텀 인증 서버 토큰만 받고 `iss`를 그 주소로 고정 |
| 로컬 JWT 검사는 폐기를 모름 | 서명은 발급 때 고정 | 짧은 수명 + 민감 작업은 토큰 조회 |
| 토큰 조회는 요청마다 왕복과 요청 한도 소모 | 인증 서버 부하 | 짧은 캐시(수십 초), 조회 대상 경로 제한 |
| `aud` 검사를 빼면 다른 API용 토큰이 통과 | 같은 인증 서버가 여러 API 토큰을 발급 | API마다 고유 대상, 검사 필수 |
| 범위는 권한의 이름일 뿐, 행 단위 권한은 아님 | "reports:read"가 "모든 회사 보고서"를 뜻하지 않음 | 범위 + `sub`·그룹 클레임으로 데이터 단위 인가는 API가 |
| 클라이언트 비밀값은 유출·교체가 어려움 | 설정 파일·환경 변수에 남음 | `private_key_jwt`(키 쌍), 비밀 관리 도구([Vault·OpenBao 코스](../../../secrets-management/README.md))로 보관 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| API 401 `aud` 불일치 | 범위를 요청하지 않아 대상이 안 붙음, 다른 인증 서버 토큰 | `oidp jwt 토큰 --claims iss,aud` |
| API 403 범위 부족 | 요청한 범위가 작거나 정책이 일부만 허용 | `oidp jwt 토큰 --claims scope`, Okta 정책 규칙의 scopes |
| `/token`에서 `invalid_scope` | 범위가 인증 서버에 없거나 이 앱의 정책 규칙에 없음 | LAB 5-2, Okta 인증 서버 › Access Policies › Token Preview |
| `/token`에서 `invalid_client` | 비밀값 오류·인증 방식 불일치 | 앱의 Client authentication 설정 |
| 폐기했는데 API가 계속 받아 줌 | 로컬 JWT 검사만 함 | LAB 5-4 비교, 민감 경로에 토큰 조회 |
| Okta 토큰의 `scp`를 못 읽음 | 문자열 `scope`만 처리하는 코드 | 배열·문자열 둘 다 처리 |

## 확인 문제

1. LAB 5-1에서 같은 토큰이 GET은 200, POST는 403인 이유는 무엇입니까? 401이 아닌 이유도 설명하세요.
2. `svc-other`가 `reports:read`를 요청했을 때 API까지 가지도 못한 이유는 무엇입니까?
3. 서비스 토큰과 위임 토큰을 API가 구분하는 클레임은 무엇입니까?
4. 폐기된 토큰이 `/reports`에서는 통과하고 `/reports-strict`에서는 거부된 이유와 각 방식의 비용은 무엇입니까?

<details>
<summary>답</summary>

1. 토큰은 믿을 수 있지만(서명·대상·만료 통과) `reports:write` 범위가 없어 쓰기 권한이 없기 때문입니다. 믿을 수 없는 토큰이 401, 믿지만 권한이 없는 경우가 403입니다.
2. 인증 서버의 액세스 정책(LAB은 클라이언트의 허용 범위)이 그 앱에 해당 범위를 허용하지 않아 발급 단계에서 `invalid_scope`로 거부했습니다.
3. 위임 토큰은 `sub`가 사용자이고 사용자 클레임(`preferred_username`, Okta `uid`)이 있습니다. 서비스 토큰은 `sub`가 클라이언트(서비스 계정)이고 `azp`(Okta `cid`)만으로 앱을 식별합니다.
4. `/reports`는 서명·만료만 로컬에서 검사해 폐기를 모르고, `/reports-strict`는 매번 토큰 조회로 `active`를 확인합니다. 로컬 검사는 빠르지만 만료까지 폐기가 반영되지 않고, 토큰 조회는 즉시 반영되지만 요청마다 왕복과 요청 한도를 씁니다.

</details>
