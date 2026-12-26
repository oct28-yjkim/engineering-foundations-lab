# 02. OAuth 2.0과 OIDC — 로그인 한 번에 토큰이 여러 개인 이유

[← 01 Universal Directory](01-universal-directory.md) · [학습 순서](../learning-path.md) · [다음: 03 SAML 2.0 →](03-saml.md)

앞에서 로그인 한 번에 토큰이 여러 개 돌아왔습니다. 이제 보고서 앱에서 두 가지 일을 해야 합니다. 화면에 로그인한 사람의 이름을 표시하고, 보고서 서버에 이번 달 자료를 요청합니다. 각자 어떤 토큰을 받아야 할까요?

앱은 누가 로그인했는지 **ID 토큰**으로 확인합니다. 보고서 서버는 이 요청에 어떤 작업을 허용할지 **액세스 토큰**을 보고 판단합니다. 두 토큰을 펼쳐서 각 토큰을 받도록 지정된 대상부터 찾아봅니다. 그다음에는 같은 내용이라도 누가 발급했는지, 서명이 맞는지 확인해야 하는 이유를 살펴봅니다.

[용어 사전](../glossary.md#02-oauth-20oidc) · [공식 문서: OAuth 2.0·OIDC 개요](https://developer.okta.com/docs/concepts/oauth-openid/) · [토큰 검사](https://developer.okta.com/docs/guides/validate-id-tokens/main/) · [리프레시 토큰 교체](https://developer.okta.com/docs/guides/refresh-tokens/refresh-token-rotation/) · [RFC 7636 PKCE](https://www.rfc-editor.org/rfc/rfc7636)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- PKCE `code_verifier`와 `code_challenge`의 관계를 직접 계산해 확인합니다.
- ID 토큰과 액세스 토큰의 `aud`·`typ`·`nonce` 차이를 읽고, 서명을 검사합니다.
- 클레임을 바꾼 위조 토큰이 서명 검사에서 걸리는 것을 봅니다.
- 리프레시 토큰 교체와 재사용 감지, 코드 재사용·PKCE 불일치·등록 안 된 리디렉션 URI 오류를 재현합니다.

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 인가 코드(authorization code) | 번호표 | `/authorize`가 브라우저로 돌려주는 1회용 값. 짧은 시간(LAB 60초) 안에 `/token`에서 토큰으로 바꿈 |
| PKCE | 번호표 뒷면의 비밀 문구 | 처음 인증을 요청한 앱만 코드를 토큰으로 바꾸도록, 먼저 보낸 해시(`code_challenge`)와 나중에 낸 원문(`code_verifier`)이 맞는지 검사합니다. |
| `state` | 주문 번호 | 요청과 응답이 같은 로그인 시도인지 앱이 확인. CSRF 방지 |
| `nonce` | 봉인 번호 | ID 토큰 안에 그대로 돌아오는 값. 옛 ID 토큰을 다시 끼워 넣는 공격(재전송)을 막음 |
| ID 토큰 | 신분증 사본 | 누가 로그인했는지 앱이 확인하는 토큰입니다. `aud`에 앱의 식별자(client_id)가 들어갑니다. |
| 액세스 토큰 | 출입 카드 | 앱이 API에 요청할 때 보내는 토큰입니다. 허용할 작업은 토큰을 받은 API 서버가 판단합니다. |
| 리프레시 토큰 | 출입 카드 재발급권 | 로그인 없이 새 액세스 토큰을 받음. 오래 살기 때문에 교체(rotation)와 재사용 감지로 보호 |
| 범위(scope) | 출입 가능한 층 | 요청하는 권한 이름. `openid`가 있어야 ID 토큰이 나옴 |
| 클레임(claim) | 신분증의 각 칸 | 토큰 안의 키-값(`sub`, `iss`, `aud`, `exp` …) |
| JWKS | 도장 견본집 | 발급자가 공개하는 서명 검증용 공개 키 목록. 토큰 헤더의 `kid`로 고름 |
| 클라이언트 유형 | 비밀을 지킬 수 있나 | 기밀(confidential, 서버 앱: 비밀값 보관 가능)과 공개(public, SPA·모바일: 비밀값을 못 숨김 → PKCE 필수) |

## 2. 구조

| 구성 요소 | Okta(커스텀 인증 서버 `default`) | LAB(realm `efl`) | 하는 일 |
| --- | --- | --- | --- |
| 인가 엔드포인트 | `/oauth2/default/v1/authorize` | `/protocol/openid-connect/auth` | 로그인 화면, 인가 코드 발급 |
| 토큰 엔드포인트 | `/oauth2/default/v1/token` | `/protocol/openid-connect/token` | 코드·리프레시·클라이언트 자격 증명 → 토큰 |
| 키 엔드포인트 | `/oauth2/default/v1/keys` | `/protocol/openid-connect/certs` | JWKS 공개 |
| 사용자 정보 | `/oauth2/default/v1/userinfo` | `/protocol/openid-connect/userinfo` | 액세스 토큰으로 프로필 조회 |
| 웹 앱(기밀) | OIDC Web Application | `web-app` (비밀값 + PKCE S256 필수) | 서버에서 코드 교환 |
| SPA·모바일(공개) | Single-Page App·Native App | `admin-console` (비밀값 없음, PKCE 필수) | 브라우저·기기에서 코드 교환 |

**그림 2-1. 물리 구조: 토큰이 지나가는 곳과 머무는 곳**

```mermaid
flowchart TB
    subgraph PC["사용자 PC"]
        BR["브라우저<br/>코드·state만 지나감"]
    end
    subgraph APPSRV["앱 서버 (web-app)"]
        APP["앱 백엔드<br/>client_secret 보관"]
        SESS[("앱 세션 저장소<br/>토큰 보관")]
    end
    subgraph IDP["Okta 인증 서버 (LAB: Keycloak :18080)"]
        AUTHZ["/authorize"]
        TOKEN["/token"]
        KEYS["/keys (JWKS)"]
    end
    BR -->|"1 리디렉션 · 로그인"| AUTHZ
    AUTHZ -->|"2 302 code·state"| BR
    BR -->|"3 code 전달"| APP
    APP -->|"4 code + verifier + 비밀값"| TOKEN
    APP -.->|"5 공개 키 받기·캐시"| KEYS
    APP -->|"6 토큰 저장"| SESS
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class APP,AUTHZ,TOKEN,KEYS proc
    class SESS store
    class BR ext
```

**그림 2-2. 논리 구조: 토큰 세 가지와 누가 읽는가**

```mermaid
flowchart LR
    LOGIN["로그인 1회<br/>(인가 코드 교환)"] -->|"발급"| IDT["ID 토큰<br/>aud = client_id, nonce"]
    LOGIN -->|"발급"| AT["액세스 토큰<br/>aud = API, scope"]
    LOGIN -->|"발급"| RT["리프레시 토큰<br/>불투명 값"]
    IDT -->|"읽고 검사"| APP["앱"]
    AT -->|"Bearer 헤더"| API["API (리소스 서버)"]
    RT -->|"/token grant_type=refresh_token"| NEW["새 액세스 토큰<br/>+ 새 리프레시 토큰"]
    JWKS["JWKS 공개 키"] -.->|"서명 검사"| APP
    JWKS -.->|"서명 검사"| API
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class JWKS ctrl
```

## 3. 동작 흐름

### 3-1. 인가 코드 + PKCE

**그림 2-3a. 동작 흐름: PKCE로 로그인하고 코드 받기**

```mermaid
sequenceDiagram
    autonumber
    participant A as 앱
    participant B as 브라우저
    participant O as 인증 서버
    A->>A: verifier = 무작위 32바이트, challenge = BASE64URL(SHA256(verifier))
    A->>B: 302 /authorize?code_challenge=challenge&code_challenge_method=S256
    B->>O: 로그인
    O->>O: 코드에 challenge 저장
    O-->>B: 302 redirect_uri?code=C
```

같은 코드를 받더라도 검증값을 가진 클라이언트만 토큰 교환을 마칠 수 있습니다.

**그림 2-3b. 동작 흐름: 검증값이 없을 때와 있을 때의 차이**

```mermaid
sequenceDiagram
    autonumber
    participant A as 앱
    participant O as 인증 서버
    participant X as 공격자
    X-->>X: 기록·악성 앱으로 code C를 가로챔
    X->>O: POST /token code=C (verifier 없음)
    O-->>X: 400 invalid_grant
    A->>O: POST /token code=C, code_verifier=verifier
    O->>O: SHA256(verifier) == 저장한 challenge 확인
    O-->>A: 토큰 발급
```

### 3-2. 토큰 검사 순서

앱과 API는 아래 순서를 지킵니다. 앞 단계가 실패하면 뒤는 볼 필요가 없습니다([Okta ID 토큰 검사 가이드](https://developer.okta.com/docs/guides/validate-id-tokens/main/)).

1. **형식·알고리즘**: 점 두 개로 나뉜 JWT인지, `alg`가 허용 목록(`RS256`)에 있는지. `none`·`HS256` 바꿔치기를 막습니다.
2. **서명**: 헤더 `kid`로 JWKS에서 키를 찾아 검사. 모르는 `kid`면 JWKS를 한 번 다시 받습니다(키 교체, [07 강의](07-operations-incidents.md)).
3. **발급자 `iss`**: 정확히 우리 인증 서버 주소.
4. **만료 `exp`·`nbf`**: 시계 오차 허용(보통 수십 초~5분) 안에서.
5. **대상 `aud`**: ID 토큰은 우리 `client_id`, 액세스 토큰은 우리 API.
6. **ID 토큰 `nonce`**: 로그인 시작 때 보낸 값과 같은지.

### 3-3. 리프레시 토큰 교체와 재사용 감지

**그림 2-4. 상태 변화: 리프레시 토큰을 교체한 뒤의 두 경우**

```mermaid
stateDiagram-v2
    state "R1 유효" as R1
    state "R2 유효" as R2
    state "R3 유효" as R3
    state "같은 계열의 토큰 무효" as STOP
    [*] --> R1: 로그인
    R1 --> R2: R1로 갱신
    R2 --> R3: R2 사용
    R2 --> STOP: 사용한 R1 재사용 감지
```

정상적으로 갱신하면 새 토큰을 받습니다. 이미 쓴 토큰의 재사용이 감지되면 다시 로그인해야 합니다.

Okta는 SPA 앱에서 교체가 기본이고, 직전 토큰을 잠깐 더 받아 주는 유예 시간이 기본 30초(0~60초)입니다. 유예 밖에서 쓴 토큰이 다시 오면 **가장 최근에 발급한 리프레시 토큰과 그 사이 발급한 액세스 토큰을 무효화**합니다([공식 문서](https://developer.okta.com/docs/guides/refresh-tokens/refresh-token-rotation/)). LAB은 유예 0초(`refreshTokenMaxReuse: 0`)입니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 요청 | LAB 명령 |
| --- | --- | --- |
| 로그인 시작 | `GET /authorize?response_type=code&code_challenge=…&state=…&nonce=…` | `oidp authorize --client web-app --user alice --out f.json` |
| 코드 교환 | `POST /token grant_type=authorization_code&code=…&code_verifier=…` | `token_code f.json` |
| 사용자 정보 | `GET /userinfo` + `Authorization: Bearer 액세스토큰` | `jcurl -H "Authorization: Bearer …" $OIDC/userinfo` |
| 갱신 | `POST /token grant_type=refresh_token&refresh_token=…` | 아래 LAB 2-5 |
| 토큰 풀어 보기 | — | `oidp jwt 토큰 --claims iss,aud` |
| 서명·클레임 검사 | 라이브러리(Okta JWT Verifier 등) | `oidp verify 토큰 --aud web-app` |
| 강제 재로그인·최대 경과 | `prompt=login`, `max_age=초` | `oidp authorize --prompt login`, `--max-age 0` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　발급된 토큰의 용도 → 대상 서비스와 허용한 작업

1. **Skydive에 요청** “이 실습에서 ‘발급된 토큰의 용도’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 2-1. PKCE 값 직접 계산’입니다.
3. **결과 확인** **대상 서비스와 허용한 작업**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** ID 토큰과 액세스 토큰은 각각 누가 읽습니까? aud가 어떻게 다릅니까?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 1 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source identity/okta/labs/env.sh
lab_up >/dev/null
T=$OKTA_LAB_RUN
```

### LAB 2-1. PKCE 값 직접 계산

`oidp authorize`가 저장한 `code_verifier`로 `code_challenge`를 다시 계산해 봅니다. 같은 값이 나와야 인증 서버가 코드를 내줍니다.

```bash
oidp authorize --client web-app --user alice --out $T/l02.json
V=$(jq -r .code_verifier $T/l02.json)
CALC=$(printf %s "$V" | openssl dgst -sha256 -binary | base64 | tr '+/' '-_' | tr -d '=')
echo "verifier 길이 ${#V}, challenge 길이 ${#CALC}, 저장한 challenge와 같음: $([ "$CALC" = "$(jq -r .code_challenge $T/l02.json)" ] && echo 예 || echo 아니오)"
```

<!-- lab: expect -->
```text
1. GET /auth (client_id=web-app, scope=openid profile email, PKCE S256)
2. 로그인 폼 → alice 비밀번호 제출
3. 302 → /callback?state=<STATE>&session_state=<SESSION_STATE>&iss=http://127.0.0.1:18080/realms/efl&code=<CODE>
state 일치: 예
저장: code·code_verifier·nonce → l02.json
verifier 길이 43, challenge 길이 43, 저장한 challenge와 같음: 예
```

### LAB 2-2. 코드를 토큰으로 바꾸고 ID 토큰·액세스 토큰 비교

```bash
token_code $T/l02.json > $T/l02-tok.json
jq '{token_type, expires_in, refresh_expires_in, scope: (.scope | split(" ") | sort | join(" "))}' $T/l02-tok.json
echo "== ID 토큰"; oidp jwt "$(jq -r .id_token $T/l02-tok.json)" --claims typ,aud,azp,acr,preferred_username
echo "== 액세스 토큰"; oidp jwt "$(jq -r .access_token $T/l02-tok.json)" --claims typ,aud,azp,scope
echo "nonce 일치: $([ "$(oidp jwt "$(jq -r .id_token $T/l02-tok.json)" --claims nonce | sed -n 's/^nonce: "\(.*\)"/\1/p')" = "$(jq -r .nonce $T/l02.json)" ] && echo 예 || echo 아니오)"
```

<!-- lab: expect -->
```text
{
  "token_type": "Bearer",
  "expires_in": 300,
  "refresh_expires_in": 1800,
  "scope": "email openid profile"
}
== ID 토큰
header: {"alg": "RS256", "typ": "JWT", "kid": "<KID>"}
typ: "ID"
aud: "web-app"
azp: "web-app"
acr: "silver"
preferred_username: "alice"
== 액세스 토큰
header: {"alg": "RS256", "typ": "JWT", "kid": "<KID>"}
typ: "Bearer"
aud: null
azp: "web-app"
scope: "email openid profile"
nonce 일치: 예
```

범위(`scope`)는 공백으로 나눈 집합이라 순서에 뜻이 없습니다([RFC 6749 3.3](https://www.rfc-editor.org/rfc/rfc6749#section-3.3)). IdP마다 순서가 달라서 LAB 출력은 정렬해 보여 줍니다.

- ID 토큰은 `aud`가 앱(`web-app`)이고 `typ`이 `ID`입니다. 앱은 이것으로 "누가 로그인했나"를 정합니다.
- 액세스 토큰은 `aud`가 없습니다. 어떤 API에도 쓰라고 만든 토큰이 아니라는 뜻이고, [05 강의](05-api-access-management.md)에서 `reports:read` 범위를 요청해 `aud=reports-api`를 받습니다. Okta 커스텀 인증 서버는 기본 대상이 `api://default`입니다.

### LAB 2-3. 서명 검사와 위조 토큰

```bash
ID=$(jq -r .id_token $T/l02-tok.json)
oidp verify "$ID" --aud web-app
oidp verify "$ID" --aud reports-api || true
FORGED=$(oidp tamper "$ID" preferred_username=admin groups='["admins"]')
oidp jwt "$FORGED" --claims preferred_username,groups
oidp verify "$FORGED" --aud web-app || true
```

<!-- lab: expect -->
```text
OK: 서명·iss·exp, aud 통과 (kid=<KID>… JWKS 다운로드)
FAIL: aud 불일치 (토큰 aud=web-app, 기대 reports-api)
header: {"alg": "RS256", "typ": "JWT", "kid": "<KID>"}
preferred_username: "admin"
groups: ["admins"]
FAIL: 서명 불일치
```

클레임을 읽는 것(`jwt`)은 누구나 할 수 있습니다. 위조 토큰도 내용은 그럴듯하게 보이지만, 서명은 원래 내용에 대해 만든 것이라 검사에서 걸립니다. **서명을 검사하지 않고 클레임만 읽는 코드가 가장 흔한 사고 원인**입니다.

### LAB 2-4. 사용자 정보 엔드포인트

```bash
jcurl -H "Authorization: Bearer $(jq -r .access_token $T/l02-tok.json)" "$OIDC/userinfo" \
  | jq -c '{preferred_username, email, groups, department}'
```

<!-- lab: expect -->
```text
{"preferred_username":"alice","email":"alice@example.com","groups":["engineering"],"department":"Engineering"}
```

### LAB 2-5. 리프레시 토큰 교체와 재사용 감지

```bash
R1=$(jq -r .refresh_token $T/l02-tok.json)
refresh() { jcurl -u web-app:web-app-secret -d grant_type=refresh_token -d "refresh_token=$1" "$OIDC/token"; }
refresh "$R1" > $T/l02-r2.json
echo "1차 갱신: $(jq -r 'if .access_token then "성공, 새 리프레시 토큰 받음" else .error end' $T/l02-r2.json)"
R2=$(jq -r .refresh_token $T/l02-r2.json)
echo "R1 재사용: $(refresh "$R1" | jq -r '.error + " / " + .error_description')"
echo "R2 사용:   $(refresh "$R2" | jq -r '.error + " / " + .error_description')"
```

<!-- lab: expect -->
```text
1차 갱신: 성공, 새 리프레시 토큰 받음
R1 재사용: invalid_grant / Maximum allowed refresh token reuse exceeded
R2 사용:   invalid_grant / Session doesn't have required client
```

이미 쓴 R1이 다시 오자 인증 서버는 도난으로 보고 세션을 끊었습니다. 그래서 정상 소유자가 가진 R2까지 무효가 됩니다. 사용자는 다시 로그인해야 합니다.

### LAB 2-6. 흔한 실패 세 가지

```bash
oidp authorize --client web-app --user alice --out $T/l02b.json >/dev/null
jq '.code_verifier = "wrong-verifier-0123456789-0123456789-0123456789"' $T/l02b.json > $T/l02-bad.json
echo "PKCE 불일치: $(token_code $T/l02-bad.json | jq -r '.error + " / " + .error_description')"
token_code $T/l02b.json >/dev/null
echo "코드 재사용: $(token_code $T/l02b.json | jq -r '.error + " / " + .error_description')"
oidp authorize --client web-app --user alice --redirect-uri http://evil.example/cb | tail -2
```

<!-- lab: expect -->
```text
PKCE 불일치: invalid_grant / PKCE verification failed: Code mismatch
코드 재사용: invalid_grant / Code not valid
2. HTTP 400 Invalid parameter: redirect_uri
결과: 실패 (HTTP 400)
```

| 실패 | 의미 | Okta 응답 |
| --- | --- | --- |
| PKCE 불일치 | 코드를 받은 쪽과 교환하는 쪽이 다름 | `invalid_grant` "PKCE verification failed." |
| 코드 재사용 | 코드는 1회용. 두 번째 사용은 도난 신호 | `invalid_grant` "The authorization code is invalid or has expired." |
| 등록 안 된 `redirect_uri` | 코드를 공격자 주소로 보내는 것을 막음. **정확히 일치**해야 함 | 브라우저 오류 화면 "The 'redirect_uri' parameter must be a Login redirect URI in the client app settings" |

### LAB 2-7. Okta에서 OIDC 앱 만들고 코드 교환 (선택)

<!-- lab: skip reason="Okta Integrator 무료 org, API 토큰, 브라우저 로그인 필요" -->
```bash
APP=$(okta POST /api/v1/apps '{"name":"oidc_client","label":"efl-web-app","signOnMode":"OPENID_CONNECT",
  "credentials":{"oauthClient":{"token_endpoint_auth_method":"client_secret_basic"}},
  "settings":{"oauthClient":{"application_type":"web","redirect_uris":["http://127.0.0.1:18090/callback"],
    "response_types":["code"],"grant_types":["authorization_code","refresh_token"]}}}')
CID=$(echo "$APP" | jq -r .credentials.oauthClient.client_id); SEC=$(echo "$APP" | jq -r .credentials.oauthClient.client_secret)
APPID=$(echo "$APP" | jq -r .id)
okta PUT "/api/v1/apps/$APPID/groups/$(okta GET '/api/v1/groups?q=engineering' | jq -r '.[0].id')" '{}' >/dev/null
V=$(openssl rand -base64 48 | tr '+/' '-_' | tr -d '=\n'); C=$(printf %s "$V" | openssl dgst -sha256 -binary | base64 | tr '+/' '-_' | tr -d '=')
echo "브라우저로 열기: $OKTA_ORG_URL/oauth2/default/v1/authorize?client_id=$CID&response_type=code&scope=openid%20profile%20offline_access&redirect_uri=http://127.0.0.1:18090/callback&state=s1&nonce=n1&code_challenge=$C&code_challenge_method=S256"
read -rp "주소창의 code= 값: " CODE
curl -s -u "$CID:$SEC" -d grant_type=authorization_code -d "code=$CODE" -d code_verifier="$V" \
  -d redirect_uri=http://127.0.0.1:18090/callback "$OKTA_ORG_URL/oauth2/default/v1/token" | jq 'keys'
```

**출력 예시**

```text
브라우저로 열기: https://integrator-1234567.okta.com/oauth2/default/v1/authorize?client_id=0oa…&response_type=code…
주소창의 code= 값: Ab3…
[
  "access_token",
  "expires_in",
  "id_token",
  "refresh_token",
  "scope",
  "token_type"
]
```

`127.0.0.1:18090`에는 서버가 없으므로 브라우저는 연결 오류를 보이지만, 주소창에 `code`가 남습니다. Okta는 `offline_access` 범위를 요청하고 앱의 grant type에 Refresh Token이 켜져 있어야 리프레시 토큰을 줍니다. 앱이 그룹에 할당되지 않은 사용자는 로그인 후 "User is not assigned to the client application" 오류를 받습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 암묵적 흐름(implicit)·비밀번호 흐름(ROPC)은 쓰지 않음 | 토큰이 주소창·앱 코드에 노출되고 MFA·정책을 우회 | 모든 앱 유형에서 인가 코드 + PKCE. LAB realm도 두 흐름을 끔 |
| `redirect_uri`는 등록값과 정확히 일치 | 와일드카드는 열린 리디렉션 공격 통로 | 환경별 주소를 모두 등록. Okta는 서브도메인 와일드카드만 제한적으로 허용 |
| 인가 코드는 짧게 삶 | 노출 시간을 줄임 | 받자마자 교환. LAB 60초, 넘기면 `Code not valid` |
| Okta 커스텀 인증 서버 액세스 토큰 5분~24시간, 리프레시 토큰 최소 10분(최대 제한 없음), org 인증 서버는 ID·액세스 60분·리프레시 90일 고정 | [공식 문서](https://support.okta.com/help/s/article/What-is-the-lifetime-of-the-JWT-tokens) | 액세스 토큰은 짧게(5~60분), 길게 필요한 것은 리프레시 토큰으로 |
| 액세스 토큰을 앱이 해석하지 않음 | 형식이 바뀔 수 있고 org 인증 서버 토큰은 검증 대상 아님 | 사용자 정보는 ID 토큰이나 `/userinfo`에서 |
| SPA에 리프레시 토큰을 둘 때는 교체 필수 | 브라우저 저장소는 XSS에 노출 | Okta SPA 기본값(교체 + 유예 30초) 유지, 가능하면 BFF(백엔드)에 토큰 보관 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `invalid_grant` PKCE | 교환 때 다른 `code_verifier`(새로 고침·탭 두 개로 덮어씀) | `oidp authorize --out f.json` 후 같은 파일로 `token_code f.json` |
| `invalid_grant` 코드 무효 | 코드 재사용 또는 만료 | 요청 로그에서 같은 코드가 두 번 왔는지 |
| `invalid_client` | 비밀값 오류, 공개 클라이언트에 비밀값을 보냄, 인증 방식 불일치 | Okta 앱의 Client authentication(`client_secret_basic`·`private_key_jwt`) |
| 로그인 화면 대신 오류 페이지 | `redirect_uri` 미등록 | Okta 앱 Sign-in redirect URIs와 요청 주소를 글자 단위로 비교 |
| ID 토큰 검사에서 `aud` 오류 | 다른 앱의 토큰이나 액세스 토큰을 ID 토큰으로 검사 | `oidp jwt 토큰 --claims aud,typ` |
| 리프레시 후 갑자기 전부 로그아웃 | 이미 쓴 리프레시 토큰 재사용(여러 탭이 동시에 갱신) | 갱신을 한 곳에서만. Okta 유예 시간 확인 |

## 확인 문제

1. 공격자가 인가 코드를 가로챘는데도 토큰을 받지 못하는 이유를 PKCE로 설명하세요.
2. ID 토큰과 액세스 토큰은 각각 누가 읽습니까? `aud`가 어떻게 다릅니까?
3. LAB 2-3의 위조 토큰을 `oidp jwt`로는 읽을 수 있었지만 `oidp verify`는 거부했습니다. 무엇이 다릅니까?
4. LAB 2-5에서 R2가 정상 토큰인데도 실패한 이유는 무엇입니까?

<details>
<summary>답</summary>

1. 인증 서버는 코드에 `code_challenge`(해시)를 묶어 두고, 교환 때 `code_verifier` 원문의 SHA-256이 같아야 토큰을 줍니다. 원문은 앱만 갖고 있어 코드만으로는 교환할 수 없습니다.
2. ID 토큰은 앱이 읽고 `aud`가 `client_id`입니다. 액세스 토큰은 API가 읽고 `aud`가 그 API(Okta 기본 `api://default`, LAB `reports-api`)입니다.
3. `jwt`는 base64만 풀고, `verify`는 JWKS 공개 키로 서명을 검사합니다. 내용을 바꾸면 서명이 맞지 않습니다.
4. 이미 쓴 R1이 다시 오자 인증 서버가 리프레시 토큰 가족(세션)을 무효화했기 때문입니다.

</details>
