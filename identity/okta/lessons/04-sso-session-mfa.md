# 04. SSO와 MFA — 관리자 화면에서만 인증 번호를 묻는 이유

[← 03 SAML 2.0](03-saml.md) · [학습 순서](../learning-path.md) · [다음: 05 API 보호 →](05-api-access-management.md)

아침에 비밀번호를 입력한 뒤 다른 앱은 바로 열렸는데, 관리 화면만 인증 번호를 요구합니다. 한 번 로그인하면 여러 앱을 쓸 수 있다는 **통합 로그인(SSO)**이 풀린 걸까요?

관리 화면에서는 비밀번호를 다시 묻지 않았다는 점에 주목하세요. 처음 본인 확인을 했다는 기록인 **세션**은 남아 있지만, 이 앱은 일회용 번호까지 확인해야 들어갈 수 있습니다. 실습에서는 `carol`이 같은 브라우저로 두 앱을 열고, 인증 번호를 입력한 직후 관리 화면에 다시 들어가 봅니다. 이번에는 어떤 화면이 생략될까요?

[용어 사전](../glossary.md#04-sso-세션인증-정책mfa) · [공식 문서: 로그인 정책 구성](https://developer.okta.com/docs/guides/configure-signon-policy/main) · [글로벌 세션 정책 평가](https://help.okta.com/oie/en-us/content/topics/identity-engine/policies/osop-evaluation.htm) · [피싱 방지 인증](https://help.okta.com/oie/en-us/Content/topics/identity-engine/authenticators/phishing-resistant-auth.htm) · [Policies API](https://developer.okta.com/docs/api/openapi/okta-management/management/tag/Policy/)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- 같은 브라우저에서 두 번째 앱에 화면 없이 들어가는 SSO를 확인하고, 세션 목록에서 앱 두 개를 봅니다.
- 비밀번호만 요구하는 앱과 비밀번호 + OTP를 요구하는 앱 사이에서 단계 인증(`acr` silver → gold)을 재현합니다.
- OTP를 등록하지 않은 사용자가 등록 화면으로 가는 것, 틀린 OTP, 연속 실패 잠금과 해제를 확인합니다.
- 로그아웃이 IdP 세션을 끝내는 것을 확인하고, Okta Policies·Authenticators API를 읽습니다.

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| SSO(통합 로그인) | 정문 한 번 통과하면 사내 건물 자유 출입 | 인증 서버에 남은 로그인 상태를 이용해 여러 앱에 접속하는 방식입니다. 앱의 정책에 따라 추가 인증이 필요할 수 있습니다. |
| IdP 세션 | 정문 출입 기록 | Okta 쿠키(`idx`)로 유지되는 로그인 상태. 앱 세션과 따로 만료 |
| 앱 세션 | 건물별 출입 카드 | 앱이 토큰을 받은 뒤 만든 자기 쿠키·세션 |
| 글로벌 세션 정책 | 정문 규칙 | Okta에 로그인할 때의 요소·세션 최대 수명·유휴 시간. 그룹·네트워크 조건별 규칙 |
| 인증 정책(앱 로그인 정책) | 건물별 추가 검문 | 앱 하나에 하나. "2개 요소", "피싱 방지 요소", "재인증 주기" 같은 규칙 |
| 인증 요소(authenticator) | 신분 확인 수단 | 아는 것(비밀번호), 가진 것(Okta Verify, 보안 키), 생체. MFA = 서로 다른 종류 두 개 이상 |
| Okta Verify·FastPass | 사원증 앱 | 푸시 승인·TOTP·FastPass(기기에 묶인 키로 비밀번호 없이 로그인) |
| 피싱 방지(phishing-resistant) | 가짜 정문에서는 작동하지 않는 열쇠 | 접속한 사이트 주소에 묶인 요소. FIDO2(WebAuthn)·FastPass. OTP·푸시는 해당 안 됨 |
| 단계 인증(step-up) | 금고실 앞에서 한 번 더 확인 | 앱이 요구하는 인증 수준에 도달하도록 이미 확인한 항목 외에 필요한 항목을 추가로 확인합니다. |
| `acr`(인증 맥락 등급) | 이번 출입의 확인 수준 | 토큰에 기록한 인증 수준입니다. 실습에서는 비밀번호만 확인하면 `silver`, OTP까지 확인하면 `gold`입니다. Okta는 `acr_values`(예 `urn:okta:loa:2fa:any`)로 수준을 요청합니다. |
| TOTP | 30초마다 바뀌는 숫자 | 공유 비밀값 + 현재 시각으로 계산하는 6자리. Google Authenticator·Okta Verify가 생성 |
| 잠금(lockout) | 비밀번호 여러 번 틀리면 출입 정지 | Okta는 비밀번호 정책의 실패 횟수, LAB은 3회 실패 → 60초 |

## 2. 구조

| 구성 요소 | Okta | LAB | 하는 일 |
| --- | --- | --- | --- |
| 글로벌 세션 정책 | Security › Global Session Policy (`type=OKTA_SIGN_ON`) | realm SSO 세션: 유휴 30분, 최대 10시간 | IdP 세션 수명 |
| 인증 정책 | Security › Authentication Policies (`type=ACCESS_POLICY`), 앱마다 하나 | 인증 흐름 `browser-stepup` + 클라이언트 `default.acr.values` | 앱별 요구 수준 |
| 인증 요소 | Security › Authenticators | 비밀번호, OTP(TOTP) | 확인 수단 |
| 등록 정책 | Authenticator enrollment policy | OTP 미등록이면 `CONFIGURE_TOTP` 필수 조치 | 요소 등록 강제 |
| 비밀번호 정책 | Security › Authenticators › Password (잠금 횟수 등) | 무차별 대입 방지 3회·60초 | 실패 잠금 |

**그림 4-1. 물리 구조: 세션이 저장되는 곳**

```mermaid
flowchart TB
    subgraph PC["사용자 PC"]
        BR["브라우저"]
        CK1[("IdP 쿠키<br/>Okta idx · LAB KEYCLOAK_IDENTITY")]
        CK2[("앱 쿠키<br/>web-app · admin-console")]
        AUTHAPP["인증 앱<br/>TOTP 비밀값"]
    end
    subgraph IDP["Okta (LAB: Keycloak)"]
        SESS[("IdP 세션<br/>사용자 · 인증 시각 · 사용한 요소 · 앱 목록")]
        POL["정책 엔진<br/>글로벌 세션 → 앱 인증 정책"]
    end
    subgraph APPS["앱 서버"]
        A1["web-app<br/>비밀번호만"]
        A2["admin-console<br/>비밀번호 + OTP"]
    end
    BR -->|"보관"| CK1
    BR -->|"보관"| CK2
    BR -->|"쿠키 제시"| POL
    POL -->|"조회·갱신"| SESS
    AUTHAPP -.->|"6자리 입력"| BR
    BR -->|"토큰 받은 뒤"| A1
    BR -->|"토큰 받은 뒤"| A2
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class A1,A2 proc
    class CK1,CK2,SESS store
    class POL ctrl
    class BR,AUTHAPP ext
```

**그림 4-2. 논리 구조: 정책 두 겹과 요구 수준**

```mermaid
flowchart LR
    REQ["로그인 요청<br/>앱 · 사용자 · 네트워크 · 기기"] -->|"1단계"| GSP["글로벌 세션 정책<br/>규칙: 그룹·네트워크 조건"]
    GSP -->|"세션 수명·1차 요소"| SESSION["IdP 세션<br/>사용한 요소 기록"]
    REQ -->|"2단계"| AP["앱 인증 정책<br/>규칙: 요소 수·종류·재인증 주기"]
    AP -->|"세션에 없는 요소만"| NEED["추가 요구<br/>예: OTP"]
    SESSION -.->|"이미 충족한 요소"| AP
    NEED -->|"충족"| TOKEN["토큰 발급<br/>acr = gold"]
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class GSP,AP ctrl
```

## 3. 동작 흐름

### 3-1. SSO 뒤 단계 인증

**그림 4-3a. 동작 흐름: 웹 앱에서 첫 로그인**

```mermaid
sequenceDiagram
    autonumber
    participant B as 브라우저 (carol)
    participant I as IdP (정책 엔진)
    participant W as web-app (silver)
    B->>I: /authorize client=web-app
    I->>I: 세션 없음 → 비밀번호 요구
    B->>I: 비밀번호
    I-->>B: 코드 (세션 LoA 1 기록)
    B->>W: 코드 → 토큰 (acr=silver)
```

웹 앱에서 만든 세션은 남아 있습니다. 관리자 화면은 이보다 높은 인증 수준을 요구합니다.

**그림 4-3b. 동작 흐름: 관리자 화면에서 추가 인증과 세션 재사용**

```mermaid
sequenceDiagram
    autonumber
    participant B as 브라우저 (carol)
    participant I as IdP (정책 엔진)
    participant C as admin-console (gold)
    B->>I: /authorize client=admin-console (기본 acr=gold)
    I->>I: 세션 LoA 1 < 요구 2 → OTP만 요구
    B->>I: TOTP 6자리
    I-->>B: 코드 (세션 LoA 2, 5분 유지)
    B->>C: 코드 → 토큰 (acr=gold)
    B->>I: 3분 뒤 다시 admin-console
    I-->>B: 화면 없이 코드 (재인증 주기 안)
```

Okta에서 같은 효과는 admin-console 앱의 인증 정책 규칙을 "Possession factor + 2 factor types, Re-authentication frequency 5 minutes"처럼 두는 것입니다. 글로벌 세션 정책이 비밀번호만 요구해도 앱 정책이 부족한 요소를 더 요구합니다.

### 3-2. 로그인 실패 잠금

**그림 4-4. 상태 변화: 연속 실패와 잠금(LAB 설정)**

```mermaid
stateDiagram-v2
    state "정상" as OK
    state "실패 1~2회" as FAILING
    state "잠김 60초" as LOCKED
    [*] --> OK
    OK --> FAILING: 비밀번호 틀림
    FAILING --> FAILING: 다시 틀림
    FAILING --> OK: 맞음 (실패 횟수 초기화)
    FAILING --> LOCKED: 3회째 틀림
    LOCKED --> LOCKED: 맞는 비밀번호도 거부
    LOCKED --> OK: 60초 경과 또는 관리자 해제
```

Okta의 LOCKED_OUT은 비밀번호 인증 요소 설정의 "Lock out user after N unsuccessful attempts"로 정하고, 자동 해제 시간을 따로 둘 수 있습니다. 관리자는 `POST /api/v1/users/{id}/lifecycle/unlock`으로 풉니다.

## 4. 기능 한눈에

| 하고 싶은 것 | Okta | LAB 명령 |
| --- | --- | --- |
| 세션 수명 보기 | `GET /api/v1/policies?type=OKTA_SIGN_ON` → 규칙의 `actions.signon.session` | `kc GET ""`의 `ssoSessionIdleTimeout` |
| 앱 인증 정책 보기 | `GET /api/v1/policies?type=ACCESS_POLICY`, `GET /api/v1/apps/{id}`의 `_links.accessPolicy` | `kc GET "/clients?clientId=admin-console"` |
| 인증 요소 목록 | `GET /api/v1/authenticators` | `kc GET /authentication/flows/browser-stepup/executions` |
| 사용자의 등록 요소 | `GET /api/v1/users/{id}/factors` | `kc GET /users/{id}/credentials` |
| 세션 목록·종료 | `DELETE /api/v1/users/{id}/sessions` | `kc GET /users/{id}/sessions`, `kc POST /users/{id}/logout` |
| 강제 재인증 | `prompt=login`, `max_age=0` | `oidp authorize --prompt login` |
| 단계 인증 요청 | `acr_values=urn:okta:loa:2fa:any` 등 | `oidp authorize --acr gold` |
| 잠금 해제 | `POST /api/v1/users/{id}/lifecycle/unlock` | `kc DELETE /attack-detection/brute-force/users/{id}` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　세션 상태와 추가 인증 정책 → 재인증이 요구된 경로

1. **Skydive에 요청** “이 실습에서 ‘세션 상태와 추가 인증 정책’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 4-1. 정책 설정 읽기’입니다.
3. **결과 확인** **재인증이 요구된 경로**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 글로벌 세션 정책과 앱 인증 정책은 각각 무엇을 정합니까?

실행기 계획 · 출력 대조 9 / 실행 후 직접 확인 1 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source identity/okta/labs/env.sh
lab_up >/dev/null
T=$OKTA_LAB_RUN
rm -f $T/carol.jar $T/alice04.jar
kc DELETE "/attack-detection/brute-force/users/$(kc_uid bob)" >/dev/null
kc POST "/users/$(kc_uid carol)/logout" >/dev/null
true
```

### LAB 4-1. 정책 설정 읽기

```bash
kc GET "" | jq '{ssoSessionIdleTimeout, ssoSessionMaxLifespan, bruteForceProtected, failureFactor, waitIncrementSeconds, otpPolicyPeriod, acr_loa_map: .attributes["acr.loa.map"]}'
kc GET "/clients?clientId=admin-console" | jq -c '.[0].attributes | {"default.acr.values"}'
kc GET /authentication/flows/browser-stepup/executions \
  | jq -r '.[] | [("  " * .level) + (.displayName // .alias), .requirement] | @tsv'
```

<!-- lab: expect -->
```text
{
  "ssoSessionIdleTimeout": 1800,
  "ssoSessionMaxLifespan": 36000,
  "bruteForceProtected": true,
  "failureFactor": 3,
  "waitIncrementSeconds": 60,
  "otpPolicyPeriod": 30,
  "acr_loa_map": "{\"silver\": 1, \"gold\": 2}"
}
{"default.acr.values":"gold"}
Cookie	ALTERNATIVE
browser-stepup-forms	ALTERNATIVE
  loa1-password	CONDITIONAL
    Condition - Level of Authentication	REQUIRED
    Username Password Form	REQUIRED
  loa2-otp	CONDITIONAL
    Condition - Level of Authentication	REQUIRED
    OTP Form	REQUIRED
```

흐름은 "쿠키가 충분하면 통과, 아니면 LoA 1 조건(비밀번호) → LoA 2 조건(OTP)"입니다. admin-console은 기본으로 gold(LoA 2)를 요청합니다.

### LAB 4-2. SSO: 두 번째 앱에 화면 없이

carol이 web-app에 비밀번호로 로그인합니다. 쿠키 파일 `carol.jar`가 브라우저 하나입니다.

```bash
oidp authorize --client web-app --user carol --jar $T/carol.jar --out $T/l04-w.json | grep -E '^[0-9]\.'
oidp jwt "$(token_code $T/l04-w.json | jq -r .id_token)" --claims azp,acr
```

<!-- lab: expect -->
```text
1. GET /auth (client_id=web-app, scope=openid profile email, PKCE S256)
2. 로그인 폼 → carol 비밀번호 제출
3. 302 → /callback?state=<STATE>&session_state=<SESSION_STATE>&iss=http://127.0.0.1:18080/realms/efl&code=<CODE>
header: {"alg": "RS256", "typ": "JWT", "kid": "<KID>"}
azp: "web-app"
acr: "silver"
```

### LAB 4-3. 단계 인증: 부족한 요소만 요구

같은 브라우저로 admin-console에 갑니다. 비밀번호 화면 없이 **OTP만** 요구합니다. 먼저 OTP 없이 시도해 화면을 확인하고, 다음에 TOTP를 계산해 제출합니다.

```bash
oidp authorize --client admin-console --jar $T/carol.jar | grep -E '^[0-9]\.|결과'
oidp totp carol | grep -cE '^[0-9]{6}$'
oidp authorize --client admin-console --user carol --mfa --jar $T/carol.jar --out $T/l04-c.json | grep -E '^[0-9]\.'
oidp jwt "$(token_code $T/l04-c.json | jq -r .id_token)" --claims azp,acr
```

<!-- lab: expect -->
```text
1. GET /auth (client_id=admin-console, scope=openid profile email, PKCE S256)
2. OTP 폼 표시 (두 번째 요소 필요)
결과: 실패 (otp required)
1
1. GET /auth (client_id=admin-console, scope=openid profile email, PKCE S256)
2. OTP 폼 → TOTP (계산값) 제출
3. 302 → /callback?state=<STATE>&session_state=<SESSION_STATE>&iss=http://127.0.0.1:18080/realms/efl&code=<CODE>
header: {"alg": "RS256", "typ": "JWT", "kid": "<KID>"}
azp: "admin-console"
acr: "gold"
```

5분(LoA 2 최대 경과 300초) 안에 다시 가면 OTP도 묻지 않습니다. IdP 세션에는 이제 앱 두 개가 붙어 있습니다.

```bash
oidp authorize --client admin-console --jar $T/carol.jar | grep -E '^[0-9]\.'
kc GET "/users/$(kc_uid carol)/sessions" | jq -c '.[] | {clients: ([.clients[]] | sort)}'
```

<!-- lab: expect -->
```text
1. GET /auth (client_id=admin-console, scope=openid profile email, PKCE S256)
2. 302 → /callback?state=<STATE>&session_state=<SESSION_STATE>&iss=http://127.0.0.1:18080/realms/efl&code=<CODE>
{"clients":["admin-console","web-app"]}
```

### LAB 4-4. 요소를 등록하지 않은 사용자, 틀린 OTP

alice는 OTP를 등록하지 않았습니다. admin-console에 가면 OTP 등록 화면으로 갑니다(Okta의 인증 요소 등록 정책이 요구하는 등록 화면에 해당).

```bash
oidp authorize --client admin-console --user alice --jar $T/alice04.jar | grep -E '^[0-9]\.|결과'
```

<!-- lab: expect -->
```text
1. GET /auth (client_id=admin-console, scope=openid profile email, PKCE S256)
2. 로그인 폼 → alice 비밀번호 제출
3. OTP 등록 화면 (등록된 두 번째 요소가 없어 등록부터 요구)
결과: 실패 (otp enrollment required)
```

carol이 새 브라우저에서 틀린 OTP를 내면 OTP 화면이 오류와 함께 다시 나옵니다.

```bash
oidp authorize --client admin-console --user carol --otp 000000 | tail -2
```

<!-- lab: expect -->
```text
4. OTP 폼 다시 표시: Invalid authenticator code.
결과: 실패 (Invalid authenticator code.)
```

### LAB 4-5. 연속 실패 잠금과 관리자 해제

```bash
for i in 1 2 3; do oidp authorize --client web-app --user bob --password wrong | tail -1; done
echo "== 맞는 비밀번호"; oidp authorize --client web-app --user bob | tail -1
kc GET "/attack-detection/brute-force/users/$(kc_uid bob)" | jq -c '{disabled, numFailures}'
echo "== 관리자 해제 후"; kc DELETE "/attack-detection/brute-force/users/$(kc_uid bob)"
oidp authorize --client web-app --user bob | grep '^state'
```

<!-- lab: expect -->
```text
결과: 실패 (Invalid username or password.)
결과: 실패 (Invalid username or password.)
결과: 실패 (Invalid username or password.)
== 맞는 비밀번호
결과: 실패 (Invalid username or password.)
{"disabled":true,"numFailures":2}
== 관리자 해제 후
state 일치: 예
```

잠긴 동안에는 맞는 비밀번호에도 같은 실패 메시지를 줍니다. 공격자에게 "비밀번호는 맞았다"를 알려 주지 않기 위해서입니다. 이벤트 기록에는 원인이 남습니다.

```bash
kc GET "/events?type=LOGIN_ERROR&user=$(kc_uid bob)&max=4" | jq -r '.[].error' | sort | uniq -c | sed 's/^ *//'
```

<!-- lab: expect -->
```text
2 invalid_user_credentials
2 user_temporarily_disabled
```

### LAB 4-6. 로그아웃이 IdP 세션을 끝냄

OIDC 로그아웃(RP 시작 로그아웃)은 `id_token_hint`와 등록된 `post_logout_redirect_uri`로 IdP 세션을 끝냅니다. 쿠키 파일이 아니라 IdP 쪽 세션이 사라지므로 같은 브라우저에서 다시 로그인 화면이 나옵니다.

```bash
oidp authorize --client web-app --jar $T/carol.jar --out $T/l04-w2.json >/dev/null
ID=$(token_code $T/l04-w2.json | jq -r .id_token)
jcurl -o /dev/null -w 'logout %{http_code} → %{redirect_url}\n' \
  "$OIDC/logout?id_token_hint=$ID&post_logout_redirect_uri=http://127.0.0.1:18090/"
echo "carol 세션 $(kc GET "/users/$(kc_uid carol)/sessions" | jq length)개"
oidp authorize --client web-app --jar $T/carol.jar | grep -E '^[0-9]\.|결과'
```

<!-- lab: expect -->
```text
logout 302 → http://127.0.0.1:18090/
carol 세션 0개
1. GET /auth (client_id=web-app, scope=openid profile email, PKCE S256)
2. 로그인 폼 표시 (세션 없음)
결과: 실패 (login required)
```

앱 쪽 세션(앱 쿠키)은 IdP가 지울 수 없습니다. 앱은 로그아웃 버튼에서 자기 세션을 지우고 IdP 로그아웃으로 보내야 하며, 다른 앱에 알리려면 백채널·프런트채널 로그아웃을 씁니다. Okta 엔드포인트는 `/oauth2/default/v1/logout`, 모든 세션을 끊으려면 관리 API `DELETE /api/v1/users/{id}/sessions`입니다.

### LAB 4-7. Okta에서 정책·인증 요소 보기 (선택)

<!-- lab: skip reason="Okta Integrator 무료 org와 API 토큰 필요" -->
```bash
okta GET "/api/v1/policies?type=OKTA_SIGN_ON" | jq -r '.[] | [.name, .priority, .status] | @tsv'
P=$(okta GET "/api/v1/policies?type=OKTA_SIGN_ON" | jq -r '.[0].id')
okta GET "/api/v1/policies/$P/rules" | jq -c '.[] | {name, session: .actions.signon.session}'
okta GET "/api/v1/policies?type=ACCESS_POLICY" | jq -r '.[] | [.name, .system] | @tsv'
okta GET /api/v1/authenticators | jq -r '.[] | [.key, .status] | @tsv'
```

**출력 예시**

```text
Default Policy	1	ACTIVE
{"name":"Default Rule","session":{"usePersistentCookie":false,"maxSessionIdleMinutes":120,"maxSessionLifetimeMinutes":0}}
Default Policy	true
Okta Dashboard	true
Okta Admin Console	true
okta_email	ACTIVE
okta_password	ACTIVE
okta_verify	ACTIVE
phone_number	INACTIVE
webauthn	ACTIVE
```

관리 콘솔에서 admin-console에 해당하는 앱에 새 인증 정책을 만들고, 규칙을 "User must authenticate with: Password + Another factor", "Re-authentication frequency: 5 minutes"로 두면 LAB 4-3과 같은 단계 인증을 Okta에서 볼 수 있습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 앱마다 인증 정책은 하나, 정책 하나는 여러 앱이 공유 가능 | [공식 문서](https://developer.okta.com/docs/guides/configure-signon-policy/main) | 공유 기본 정책을 고치면 그 정책을 쓰는 모든 앱이 바뀜. 민감한 앱은 전용 정책 |
| 앱을 추가하면 공유 기본 정책(2개 요소 허용 규칙 하나)이 붙음, API 서비스 앱은 기본 정책 없음 | 같은 문서 | 앱 추가 후 정책 할당을 점검 |
| 글로벌 세션 유휴 시간 최대 90일, 남은 5분부터 카운트다운 | 같은 문서 | 사무용 앱은 수 시간, 관리 콘솔은 짧게 |
| OTP·푸시는 피싱 방지가 아님 | 가짜 사이트가 사용자에게 받은 코드를 즉시 중계 가능 | 관리자·고위험 앱은 FIDO2(WebAuthn)·FastPass를 요구하는 "Phishing resistant" 규칙 |
| IdP 로그아웃이 앱 세션을 지우지 않음 | 앱 쿠키는 앱 도메인 소유 | 앱 로그아웃 처리 + 백채널·프런트채널 로그아웃 |
| 잠금은 서비스 거부 수단이 될 수 있음 | 공격자가 남의 계정으로 일부러 틀림 | 자동 해제 시간, 위치·기기 신호(Okta ThreatInsight), 비밀번호 없는 로그인 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| SSO가 안 되고 매번 비밀번호 | 쿠키 차단(서드파티 쿠키, SameSite), 다른 브라우저 프로필, 세션 유휴 만료 | LAB은 같은 `--jar` 파일인지. Okta는 System Log `user.session.start` 횟수 |
| MFA를 기대했는데 묻지 않음 | 세션에 이미 그 요소가 있고 재인증 주기 안, 또는 앱이 다른 정책을 씀 | LAB 4-3 두 번째 시도, Okta 앱 Sign On 탭의 정책 이름 |
| "등록하세요" 화면에서 막힘 | 요구 요소를 사용자가 등록하지 않음, 등록 정책이 비활성 | `kc GET /users/{id}/credentials`, Okta `GET /api/v1/users/{id}/factors` |
| 맞는 비밀번호인데 실패 | 잠금 상태 | `kc GET /attack-detection/brute-force/users/{id}`, Okta 사용자 `status` = LOCKED_OUT |
| TOTP가 계속 틀림 | 기기 시계가 30초 이상 어긋남 | `oidp totp carol --offset 30`으로 다음 구간 값과 비교, NTP 확인 |

## 확인 문제

1. 글로벌 세션 정책과 앱 인증 정책은 각각 무엇을 정합니까?
2. LAB 4-3에서 carol은 admin-console에 갈 때 비밀번호를 다시 입력하지 않았습니다. 왜 OTP만 요구했습니까?
3. OTP가 피싱 방지 요소가 아닌 이유는 무엇입니까? 어떤 요소가 피싱 방지입니까?
4. 잠긴 사용자에게 "계정이 잠겼습니다" 대신 일반 실패 메시지를 주는 이유는 무엇입니까?

<details>
<summary>답</summary>

1. 글로벌 세션 정책은 Okta 로그인 자체(누가, 1차 요소, 세션 최대 수명·유휴 시간)를 정하고, 앱 인증 정책은 특정 앱에 필요한 요소 수·종류·재인증 주기를 정합니다.
2. IdP 세션에 비밀번호(LoA 1)는 이미 기록돼 있었고, admin-console이 요구한 gold(LoA 2)에는 OTP가 더 필요했기 때문입니다. 정책 엔진은 부족한 요소만 요구합니다.
3. 6자리 코드는 사이트 주소와 묶여 있지 않아 가짜 사이트가 받아 즉시 진짜 사이트에 넣을 수 있습니다. FIDO2(WebAuthn) 보안 키·패스키, Okta FastPass는 접속한 출처에 묶여 피싱 방지입니다.
4. 비밀번호가 맞았는지, 계정이 있는지, 잠겼는지를 공격자에게 알려 주지 않기 위해서입니다.

</details>
