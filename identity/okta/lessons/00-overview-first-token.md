# 00. Okta 로그인 버튼을 누르면 앱에는 무엇이 돌아올까?

[학습 순서](../learning-path.md) · [다음: 01 Universal Directory →](01-universal-directory.md)

사내 보고서 앱에서 ‘회사 계정으로 로그인’을 누르면 주소창이 바뀝니다. 비밀번호를 입력하는 동안에는 회사 로그인 화면에 머물다가, 잠시 뒤 보고서 앱으로 돌아옵니다. 앱은 내 비밀번호를 받지 않았는데 어떻게 내 이름을 보여 줄까요?

로그인 화면을 맡은 곳이 **누가 로그인했는지 확인한 결과**를 앱에 전달하기 때문입니다. 여기서는 그 역할을 Okta가 맡는다고 생각해 보세요. 앱이 돌아오는 길에 받은 짧은 코드로 로그인 결과가 담긴 **ID 토큰**을 받아 검증하면 사용자를 구별할 수 있습니다.

그런데 매일 새벽에 보고서를 모으는 프로그램에는 로그인 버튼을 누를 사람이 없습니다. 이 프로그램에도 ID 토큰이 필요할까요? 아래에서는 [프로그램이 혼자 요청한 경우](#lab-0-3-서비스-앱-토큰-받기)와 [사용자가 로그인한 경우](#lab-0-4-사용자-로그인-한-번-따라가기)를 차례로 실행해 응답 항목을 비교합니다. 내 컴퓨터에서는 같은 표준을 지원하는 Keycloak을 사용합니다. 실제 Okta 설정은 별도로 표시했습니다.

[용어 사전](../glossary.md) · [공식 문서: Okta 개념](https://developer.okta.com/docs/concepts/) · [인증 서버](https://developer.okta.com/docs/concepts/auth-servers/) · [Integrator Free 기본값](https://developer.okta.com/docs/reference/org-defaults/)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- Okta의 부품(org, Universal Directory, 앱 통합, 인증 서버, 정책, 인증 요소, Lifecycle Management, System Log)이 각각 무엇을 하는지 말합니다.
- 로컬 LAB 환경을 띄우고 OIDC 발견 문서에서 엔드포인트 다섯 개를 찾습니다.
- 서비스 앱 토큰과 사용자 로그인 토큰을 하나씩 받아 클레임을 읽습니다.
- Okta 메뉴·API 이름과 LAB(Keycloak) 이름을 대응표로 바꿔 읽습니다.

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| IdP(ID 공급자, identity provider) | 사원증 발급 창구 | 사용자의 신원을 확인하고 로그인 결과를 토큰이나 어설션으로 발급합니다. 여기서는 Okta가 맡습니다. |
| 앱(서비스 공급자, SP·RP) | 사원증을 보고 문을 여는 건물 | 로그인 결과를 검증해 사용자를 확인하는 서비스입니다. OIDC에서는 RP, SAML에서는 SP라고 부릅니다. |
| org | Okta 안의 우리 회사 한 칸 | `https://integrator-1234567.okta.com` 같은 주소 하나. 사용자·앱·정책이 모두 org 안에 있음 |
| Universal Directory(UD) | 사원 명부 | 사용자·그룹·프로필 속성을 저장하는 Okta의 디렉터리 |
| 앱 통합(app integration) | 건물마다 등록한 출입 규칙 | Okta에 등록한 앱 하나. 프로토콜(OIDC·SAML)·리디렉션 주소·할당된 사용자를 가짐 |
| 인증 서버(authorization server) | 증명서 인쇄기 | OAuth 2.0·OIDC 토큰을 발급하는 엔드포인트 묶음. org 인증 서버와 커스텀 인증 서버(`default`) 두 종류 |
| 정책(policy) | 출입 심사 규칙 | 누가, 어떤 요소로, 얼마나 자주 인증해야 하는지. 글로벌 세션 정책과 앱별 인증 정책 |
| 인증 요소(authenticator) | 신분 확인 수단 | 비밀번호, Okta Verify(푸시·FastPass), FIDO2(WebAuthn), 이메일, 전화 |
| 토큰 | 유효기간 있는 출입증 | 앱은 ID 토큰으로 로그인한 사람을 확인하고, API는 액세스 토큰으로 요청 권한을 확인합니다. 리프레시 토큰은 재발급에 씁니다. |
| Lifecycle Management(LCM) | 입사·퇴사 처리 담당 | Okta에서 사용자가 생기거나 비활성화되면 연결된 앱 계정도 SCIM으로 만들고 끔 |
| System Log | 출입 기록부 | 로그인·관리 작업 이벤트. 90일 보관, API로 조회 |
| Keycloak | 연습용 사원증 창구 | Okta와 같은 로그인 표준(OIDC·SAML)을 지원하는 오픈소스 프로그램입니다. 로컬 실습에서 Okta 대신 사용합니다. |

## 2. 구조

Okta는 SaaS라 서버 배치를 볼 수 없습니다. 그래서 **Okta 쪽은 공개된 엔드포인트 단위로**, LAB 쪽은 실제 프로세스 단위로 그립니다.

| 구성 요소 | Okta에서 | LAB에서 | 하는 일 |
| --- | --- | --- | --- |
| org | `integrator-1234567.okta.com` | Keycloak realm `efl` | 사용자·앱·정책을 담는 경계 |
| Universal Directory | 관리 콘솔 Directory 메뉴, `/api/v1/users`·`/api/v1/groups` | realm의 사용자·그룹·사용자 프로필 | 명부와 속성 스키마 |
| 앱 통합 | Applications 메뉴, `/api/v1/apps` | 클라이언트 `web-app`·`admin-console`·`svc-reports`·SAML SP | 앱마다 프로토콜·주소·비밀값 |
| 인증 서버 | `https://{org}/oauth2/default` | `http://127.0.0.1:18080/realms/efl` | 토큰 발급·서명 키(JWKS) 공개 |
| 정책·인증 요소 | Security › Global Session Policy · Authentication Policies · Authenticators | 인증 흐름 `browser-stepup`, OTP | 로그인 단계와 요구 수준 |
| Lifecycle Management | 앱의 Provisioning 탭 | `servers.py okta-assign`(Okta 요청 순서 재현) → 앱의 SCIM 서버 | 앱 계정 생성·수정·비활성화 |
| System Log·이벤트 훅 | `/api/v1/logs`, `/api/v1/eventHooks` | Keycloak 이벤트, 훅 서버 | 기록과 외부 알림 |

**그림 0-1. 물리 구조: 로컬 LAB 배치(Okta org 자리에 Keycloak 컨테이너)**

```mermaid
flowchart TB
    USER["학습자 터미널<br/>idp.py (브라우저 대신 로그인)"]
    subgraph HOST["호스트 (Ubuntu · Amazon Linux · WSL2)"]
        subgraph KC["컨테이너 efl-okta-kc (Keycloak 26.8.2)"]
            IDP["realm efl<br/>:18080 (OIDC·SAML)"]
            HEALTH["관리 포트<br/>:19000 /health/ready"]
            H2[("내장 H2 DB<br/>사용자·세션·키")]
        end
        SCIM["SCIM 서버 servers.py scim<br/>:18081 (앱 계정)"]
        API["보고서 API servers.py api<br/>:18082 (리소스 서버)"]
        HOOK["훅 수신기 servers.py hook<br/>:18083"]
        REALM[("realm/efl-realm.json<br/>시작 시 가져오기")]
    end
    USER -->|"HTTP 로그인·토큰 요청"| IDP
    USER -->|"Bearer 토큰"| API
    USER -->|"Okta 형식 SCIM 요청"| SCIM
    API -.->|"JWKS 다운로드·캐시"| IDP
    IDP -->|"읽기·쓰기"| H2
    REALM -.->|"--import-realm"| IDP
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class IDP,SCIM,API,HOOK proc
    class H2,REALM store
    class HEALTH ctrl
    class USER ext
```

**그림 0-2. 논리 구조: Okta org 안의 객체 관계**

```mermaid
flowchart LR
    ORG["org"] -->|"1:N 가짐"| USER["사용자<br/>프로필 속성"]
    ORG -->|"1:N 가짐"| GROUP["그룹"]
    USER -->|"N:M 소속"| GROUP
    GROUP -->|"할당"| APP["앱 통합<br/>OIDC · SAML"]
    USER -->|"직접 할당"| APP
    ORG -->|"1:N 가짐"| AS["인증 서버<br/>org · default"]
    AS -->|"발급"| TOKEN["토큰<br/>ID · 액세스 · 리프레시"]
    APP -->|"요청"| AS
    POLICY["정책<br/>글로벌 세션 · 앱 인증"] -.->|"로그인 단계 결정"| APP
    AUTHN["인증 요소<br/>비밀번호 · Okta Verify · FIDO2"] -.->|"정책이 요구"| POLICY
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class POLICY,AUTHN ctrl
```

## 3. 동작 흐름

### 3-1. 사용자가 앱에 로그인할 때

**그림 0-3. 동작 흐름: 인가 코드 + PKCE 로그인 한 번**

```mermaid
sequenceDiagram
    autonumber
    participant B as 브라우저 (idp.py)
    participant A as 앱 (web-app)
    participant O as Okta (LAB: Keycloak)
    B->>A: 보호된 페이지 요청
    A-->>B: 302 Okta /authorize로 (client_id, redirect_uri, code_challenge, state)
    B->>O: GET /authorize
    O-->>B: 로그인 화면 (정책이 요구하는 요소)
    B->>O: 비밀번호 (필요하면 OTP)
    O-->>B: 302 redirect_uri?code=...&state=...
    B->>A: 인가 코드 전달
    A->>O: POST /token (code, code_verifier, 앱 비밀값)
    O-->>A: ID 토큰 + 액세스 토큰 (+ 리프레시 토큰)
    A->>A: ID 토큰 서명·iss·aud·nonce 검사 후 앱 세션 시작
```

1. 앱은 비밀번호를 받지 않습니다. 사용자를 Okta의 `/authorize`로 보냅니다.
2. Okta는 **정책**대로 화면을 고릅니다. 이미 Okta 세션이 있으면 화면 없이 바로 4번으로 갑니다(SSO).
3. 브라우저가 받는 것은 **1회용 인가 코드**뿐입니다. 토큰은 앱 서버가 `/token`에서 직접 받습니다.
4. 앱은 ID 토큰을 검사하고 자기 세션을 만듭니다. 이후 Okta 세션과 앱 세션은 따로 만료됩니다([04 강의](04-sso-session-mfa.md)).

### 3-2. 서비스끼리 호출할 때

사람이 없는 배치·서버는 **클라이언트 자격 증명** 흐름으로 `/token`에 직접 요청해 액세스 토큰을 받고, API는 그 토큰의 서명과 `aud`·`scp`(Okta)·`scope`(LAB)를 검사합니다([05 강의](05-api-access-management.md)).

## 4. 기능 한눈에

| 기능 | Okta에서 | LAB에서 | 강의 |
| --- | --- | --- | --- |
| 사용자·그룹·속성 | Directory, `/api/v1/users` | `kc POST /users` | [01](01-universal-directory.md) |
| OIDC 로그인 | OIDC 앱 통합 + `/oauth2/default/v1/authorize` | `oidp authorize` | [02](02-oauth-oidc.md) |
| SAML 로그인 | SAML 2.0 앱 통합 | `oidp saml` | [03](03-saml.md) |
| SSO·MFA·단계 인증 | 글로벌 세션 정책, 인증 정책, Authenticators | 흐름 `browser-stepup`, `acr` silver/gold | [04](04-sso-session-mfa.md) |
| API 보호 | API Access Management(커스텀 인증 서버·범위) | `svc-reports` + 보고서 API | [05](05-api-access-management.md) |
| 프로비저닝 | Lifecycle Management, SCIM 2.0 | `osrv okta-assign` → SCIM 서버 | [06](06-provisioning-scim.md) |
| 기록·알림·한도 | System Log, 이벤트 훅, 요청 한도 | Keycloak 이벤트, 훅 서버, 429 재현 | [07](07-operations-incidents.md) |

Okta와 LAB의 이름이 다른 곳은 아래 표로 바꿔 읽습니다.

| Okta | LAB(Keycloak) | 차이 |
| --- | --- | --- |
| org | realm | Okta org 하나에 커스텀 인증 서버 여러 개, Keycloak은 realm 하나가 인증 서버 하나 |
| 커스텀 인증 서버 `default` | realm `efl` | Okta 발급자 `https://{org}/oauth2/default`, LAB `http://127.0.0.1:18080/realms/efl` |
| 액세스 토큰 `scp` 클레임(배열) | `scope` 클레임(공백 구분 문자열) | 검사 코드는 둘 다 처리하게 작성 |
| 인증 정책의 "2개 요소 필요" | LoA(`acr`) `gold` = 비밀번호 + OTP | [04 강의](04-sso-session-mfa.md)에서 동작 비교 |
| API 토큰 `SSWS …` | `admin-cli` 액세스 토큰 | Okta 권장은 OAuth 서비스 앱([07 강의](07-operations-incidents.md)) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　로그인 요청을 시작한 앱 → 로그인 뒤 돌아온 정보의 대상

1. **Skydive에 요청** “이 실습에서 ‘로그인 요청을 시작한 앱’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 0-1. 환경 띄우기’입니다.
3. **결과 확인** **로그인 뒤 돌아온 정보의 대상**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 앱이 사용자 비밀번호를 직접 받지 않는데도 사용자가 누구인지 아는 방법은 무엇입니까?

실행기 계획 · 출력 대조 5 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

준비물은 Docker가 되는 Linux(Ubuntu·Amazon Linux 2023, Windows는 WSL2 Ubuntu), `curl`, `jq`, `python3`(venv)입니다. 비용은 $0입니다.

### LAB 0-1. 환경 띄우기

저장소의 `identity` 폴더가 보이는 위치에서 Bash 터미널을 엽니다. 첫 줄에서 실습 명령을 불러오고, 다음 줄에서 로그인 서버와 예제 앱을 시작합니다. 이후 명령도 여기에 이어서 실행하세요. 실습에 쓰는 계정과 비밀번호는 이 환경 전용입니다.

```bash
source identity/okta/labs/env.sh
lab_up
```

<!-- lab: expect -->
```text
준비 완료: IdP http://127.0.0.1:18080/realms/efl (Keycloak 26.8.2), SCIM :18081, API :18082, 훅 :18083
```

`lab_up`은 venv에 `cryptography`·`signxml`을 설치하고, Keycloak 컨테이너가 `realm/efl-realm.json`(사용자 3명, 그룹 3개, 앱 6개, 인증 흐름)을 가져오게 한 뒤, 앱 쪽 서버 3개를 띄웁니다. 처음에는 이미지 다운로드로 1~2분 걸립니다.

### LAB 0-2. 발견 문서에서 엔드포인트 찾기

로그인 버튼을 누르면 브라우저를 어디로 보내야 할까요? 로그인이 끝난 뒤 앱이 코드를 토큰으로 교환할 주소는 또 어디일까요? 로그인 서버는 이 주소들을 `/.well-known/openid-configuration`이라는 안내 문서에 모아 둡니다. 아래 출력에서는 먼저 `authorization_endpoint`와 `token_endpoint` 두 줄을 찾아보세요.

```bash
jcurl "$IDP/.well-known/openid-configuration" \
  | jq '{issuer, authorization_endpoint, token_endpoint, jwks_uri, userinfo_endpoint, end_session_endpoint}'
```

<!-- lab: expect -->
```text
{
  "issuer": "http://127.0.0.1:18080/realms/efl",
  "authorization_endpoint": "http://127.0.0.1:18080/realms/efl/protocol/openid-connect/auth",
  "token_endpoint": "http://127.0.0.1:18080/realms/efl/protocol/openid-connect/token",
  "jwks_uri": "http://127.0.0.1:18080/realms/efl/protocol/openid-connect/certs",
  "userinfo_endpoint": "http://127.0.0.1:18080/realms/efl/protocol/openid-connect/userinfo",
  "end_session_endpoint": "http://127.0.0.1:18080/realms/efl/protocol/openid-connect/logout"
}
```

같은 문서가 Okta 커스텀 인증 서버에서는 이렇게 생겼습니다. 경로만 다르고 칸 이름은 같습니다.

| 칸 | Okta `default` 인증 서버 |
| --- | --- |
| `issuer` | `https://{org}/oauth2/default` |
| `authorization_endpoint` | `https://{org}/oauth2/default/v1/authorize` |
| `token_endpoint` | `https://{org}/oauth2/default/v1/token` |
| `jwks_uri` | `https://{org}/oauth2/default/v1/keys` |
| `userinfo_endpoint` | `https://{org}/oauth2/default/v1/userinfo` |
| `end_session_endpoint` | `https://{org}/oauth2/default/v1/logout` |

### LAB 0-3. 서비스 앱 토큰 받기

사람 없이 서버가 토큰을 받는 클라이언트 자격 증명 흐름입니다. `svc-reports`는 Okta의 "API Services" 앱에 해당합니다.

```bash
jcurl -u svc-reports:svc-reports-secret -d grant_type=client_credentials -d scope=reports:read \
  "$OIDC/token" | jq 'del(.access_token)'
```

<!-- lab: expect -->
```text
{
  "expires_in": 300,
  "refresh_expires_in": 0,
  "token_type": "Bearer",
  "not-before-policy": 0,
  "scope": "reports:read"
}
```

출력에 토큰 자체가 안 보이는 건 마지막의 `del(.access_token)`으로 값을 가렸기 때문입니다. 토큰은 다른 사람이 그대로 사용할 수 있어 원문을 공유하면 안 됩니다. 여기서는 같은 방식으로 새 토큰을 받아 안쪽 항목만 읽어 봅니다. 이 예제의 토큰 형식은 JWT입니다.

```bash
oidp jwt "$(token_cc svc-reports reports:read)" --claims iss,aud,azp,scope,exp,iat
```

<!-- lab: expect -->
```text
header: {"alg": "RS256", "typ": "JWT", "kid": "<KID>"}
iss: "http://127.0.0.1:18080/realms/efl"
aud: "reports-api"
azp: "svc-reports"
scope: "reports:read"
exp: "<EXP>"
iat: "<IAT>"
(exp-iat): "300초"
```

`azp`의 `svc-reports`가 요청한 프로그램이고, `aud`의 `reports-api`는 이 토큰을 받을 서버입니다. `scope`의 `reports:read`까지 이어 읽으면 “보고서 수집 프로그램이 보고서 서버에서 자료를 읽을 수 있다”는 뜻입니다. 여기까지는 내용을 읽어 본 단계입니다. 실제 서버가 토큰을 받아들일 때 필요한 검사는 [02강](02-oauth-oidc.md)과 [05강](05-api-access-management.md)에서 다룹니다.

### LAB 0-4. 사용자 로그인 한 번 따라가기

`oidp authorize`가 브라우저 대신 그림 0-3의 1~6단계를 진행하고, 인가 코드와 PKCE `code_verifier`를 파일에 남깁니다. `token_code`가 7~8단계(코드 → 토큰 교환)입니다.

```bash
T=$OKTA_LAB_RUN
oidp authorize --client web-app --user alice --out $T/l00.json
token_code $T/l00.json | jq -r 'keys | join(" ")'
```

<!-- lab: expect -->
```text
1. GET /auth (client_id=web-app, scope=openid profile email, PKCE S256)
2. 로그인 폼 → alice 비밀번호 제출
3. 302 → /callback?state=<STATE>&session_state=<SESSION_STATE>&iss=http://127.0.0.1:18080/realms/efl&code=<CODE>
state 일치: 예
저장: code·code_verifier·nonce → l00.json
access_token expires_in id_token not-before-policy refresh_expires_in refresh_token scope session_state token_type
```

맨 위에서 본 주소창의 변화를 이 출력에서 다시 찾을 수 있습니다. 첫 줄의 `/auth`가 로그인 화면으로 가는 길이고, 3번 줄의 `/callback`이 앱으로 돌아오는 길입니다. 그때 주소에 붙은 `code`를 앱이 로그인 서버에 보내면 마지막 줄에 보이는 항목들을 받습니다.

아까 혼자 자료를 읽으러 간 프로그램과 달리 이번에는 `alice`가 로그인했습니다. 그래서 **로그인한 사용자를 확인할 ID 토큰**(`id_token`)도 있습니다. API에 보낼 `access_token`, 토큰을 갱신할 때 쓰는 `refresh_token`과 용도가 다릅니다. [02강](02-oauth-oidc.md)에서는 토큰들을 열어 그 차이를 직접 확인합니다.

### LAB 0-5. 실제 Okta org에서 같은 문서 보기 (선택, 무료 계정)

1. [developer.okta.com/signup](https://developer.okta.com/signup/)에서 **Okta Integrator Free Plan** org를 만듭니다. 회사 이메일이 필요하고, 같은 이메일로 org를 두 번 만들 수 없습니다.
2. 관리 콘솔 주소에서 `-admin`을 뺀 주소가 org URL입니다(`https://integrator-1234567.okta.com`).
3. 아래처럼 org URL을 넣고 발견 문서를 받습니다. 발견 문서는 토큰 없이 공개됩니다.

<!-- lab: skip reason="Okta Integrator 무료 org 필요" -->
```bash
export OKTA_ORG_URL="https://integrator-1234567.okta.com"
curl -s "$OKTA_ORG_URL/oauth2/default/.well-known/openid-configuration" \
  | jq '{issuer, token_endpoint, jwks_uri, scopes: (.scopes_supported | length)}'
curl -s "$OKTA_ORG_URL/.well-known/openid-configuration" | jq -r .issuer   # org 인증 서버
```

**출력 예시**

```text
{
  "issuer": "https://integrator-1234567.okta.com/oauth2/default",
  "token_endpoint": "https://integrator-1234567.okta.com/oauth2/default/v1/token",
  "jwks_uri": "https://integrator-1234567.okta.com/oauth2/default/v1/keys",
  "scopes": 8
}
https://integrator-1234567.okta.com
```

발급자가 두 개입니다. **org 인증 서버**(`https://{org}`)가 준 액세스 토큰은 Okta API 전용이라 우리 API가 검사하면 안 되고, 우리 API용 토큰은 **커스텀 인증 서버**(`/oauth2/default`)에서 받습니다([공식 비교표](https://developer.okta.com/docs/concepts/auth-servers/)).

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| Integrator Free org는 활성 사용자 10명, 워크플로 5개 | 개발·연동 시험용 org([기본값](https://developer.okta.com/docs/reference/org-defaults/)) | LAB 사용자는 3~4명으로 충분. 운영 데이터 금지 |
| Integrator Free org는 90일 동안 아무도 로그인하지 않으면 비활성화 | 같은 문서의 정책 | 쓰지 않을 때도 가끔 로그인하거나 다시 가입 |
| 운영용 Okta Workforce Identity는 연 $1,500 최소 계약, Starter $6·Essentials $17/사용자/월(연간 청구) | [가격표](https://www.okta.com/pricing/) 2026-12 기준 | 학습은 Integrator Free + 로컬 LAB. 30일 체험판은 Starter 기능 범위 |
| org 인증 서버 토큰은 우리 API가 검사하면 안 됨 | 발급 대상(Okta API)과 클레임·정책을 바꿀 수 없음 | API용 토큰은 커스텀 인증 서버에서. 운영 org는 API Access Management 구매 필요 |
| LAB은 Keycloak이라 Okta 화면·정책 엔진과 다름 | Okta 정책 평가는 비공개 SaaS 내부 | 프로토콜(OIDC·SAML·SCIM)과 토큰 검사는 같음. Okta 전용 기능은 각 강의의 Okta 블록으로 확인 |
| LAB 주소는 `http://127.0.0.1` | 로컬 실습용 | 운영 IdP·앱은 HTTPS 필수(쿠키 Secure, 토큰 노출 방지) |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `lab_up`이 `Keycloak이 준비되지 않음` | 이미지 다운로드 중이거나 포트 18080·19000 충돌 | `docker logs --tail 20 efl-okta-kc`, `ss -ltn 'sport = :18080'` |
| `pip install` 실패 | `python3-venv` 없음 또는 PyPI 차단 | `python3 -m venv /tmp/x`, `lab-workspaces/okta-venv` 삭제 후 다시 |
| 발견 문서 `issuer`가 다른 주소 | 다른 realm·포트로 띄움 | `echo $IDP`, `docker port efl-okta-kc` |
| Okta 발견 문서가 404 | 커스텀 인증 서버 ID가 `default`가 아님 | 관리 콘솔 Security › API › Authorization Servers에서 ID 확인 |

## 확인 문제

1. 앱이 사용자 비밀번호를 직접 받지 않는데도 사용자가 누구인지 아는 방법은 무엇입니까?
2. 브라우저 주소창을 지나가는 것은 토큰입니까, 인가 코드입니까? 왜 그렇게 설계했습니까?
3. Okta org 인증 서버가 준 액세스 토큰을 우리 API가 검사하면 안 되는 이유는 무엇입니까?
4. LAB에서 Okta의 `scp` 클레임에 해당하는 클레임 이름은 무엇입니까?

<details>
<summary>답</summary>

1. 사용자를 IdP(Okta)로 보내고, IdP가 서명한 ID 토큰(또는 SAML 어설션)을 받아 서명·발급자·대상을 검사합니다.
2. 인가 코드입니다. 브라우저 기록·로그에 남아도 1회용이고, 토큰으로 바꾸려면 앱 비밀값이나 PKCE `code_verifier`가 필요합니다.
3. org 인증 서버 토큰은 Okta API가 소비자이며 대상·클레임·정책을 바꿀 수 없습니다. Okta 문서가 앱·리소스 서버의 검증 용도를 지원하지 않는다고 밝힙니다.
4. `scope`(공백으로 구분한 문자열)입니다. Okta 커스텀 인증 서버는 `scp`(배열)를 씁니다.

</details>
