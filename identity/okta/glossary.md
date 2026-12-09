# Okta 용어 사전 — 쉬운 말로

[전체 지도](../../STUDY_GUIDE.md) › [ID·접근 관리](../README.md) › [Okta](README.md) › 용어 사전

강의를 읽다 막히는 용어를 여기서 찾습니다. 첫 칸은 [용어 표준](../../foundations/terminology.md)의 한글 표기, "쉬운 말" 칸은 감을 잡기 위한 설명이고, 정확한 동작은 오른쪽 강의의 LAB으로 확인합니다. Okta 관리 콘솔의 메뉴 이름은 영어 그대로 적었습니다.

## 00 전체 구조

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| ID 공급자 | identity provider(IdP) | 사용자를 확인하고 토큰·어설션을 발급하는 쪽. Okta가 IdP | [00](lessons/00-overview-first-token.md) |
| 서비스 공급자 | service provider(SP) · relying party(RP) | IdP의 증명서를 받아 사용자를 들여보내는 앱. SAML은 SP, OIDC는 RP라고 부름 | [00](lessons/00-overview-first-token.md) |
| org | org | Okta 안의 회사 한 칸. `https://integrator-1234567.okta.com` 같은 주소 하나 | [00](lessons/00-overview-first-token.md) |
| 앱 통합 | app integration | Okta에 등록한 앱 하나. 프로토콜·리디렉션 주소·할당 사용자를 가짐 | [00](lessons/00-overview-first-token.md) |
| 인증 서버 | authorization server | 토큰을 발급하는 엔드포인트 묶음. org 인증 서버와 커스텀 인증 서버 | [00](lessons/00-overview-first-token.md) |
| 발견 문서 | discovery document | `/.well-known/openid-configuration`. 엔드포인트·지원 알고리즘 목록 | [00](lessons/00-overview-first-token.md) |
| 정책 | policy | 누가, 어떤 요소로, 얼마나 자주 인증하는지 정하는 규칙 | [00](lessons/00-overview-first-token.md) |
| 인증 요소 | authenticator | 비밀번호, Okta Verify, FIDO2, 이메일, 전화 같은 신분 확인 수단 | [00](lessons/00-overview-first-token.md) |
| Keycloak | Keycloak | 같은 표준을 구현한 오픈소스 IdP. 이 코스의 로컬 LAB에서 Okta 대신 씀 | [00](lessons/00-overview-first-token.md) |
| Integrator Free | Okta Integrator Free Plan | 개발·연동 시험용 무료 org. 활성 사용자 10명 | [00](lessons/00-overview-first-token.md) |

## 01 Universal Directory

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Universal Directory | Universal Directory(UD) | 사용자·그룹·프로필 속성을 저장하는 Okta 디렉터리 | [01](lessons/01-universal-directory.md) |
| 프로필 | profile | 사용자 속성 묶음. 기본 속성과 사용자 지정 속성 | [01](lessons/01-universal-directory.md) |
| 프로필 스키마 | profile schema | 속성의 타입·필수 여부·형식 규칙. 관리 콘솔의 Profile Editor | [01](lessons/01-universal-directory.md) |
| 로그인 이름 | login | 겹치지 않는 Okta 사용자 이름. 기본은 이메일 모양 | [01](lessons/01-universal-directory.md) |
| 그룹 | group | 사용자 묶음. 앱 할당·정책 대상·토큰 클레임에 씀 | [01](lessons/01-universal-directory.md) |
| 그룹 규칙 | group rule | 속성 식으로 그룹 소속을 자동으로 정함 | [01](lessons/01-universal-directory.md) |
| 프로필 원천 | profile sourcing | 속성의 원본 시스템(HR, AD, Okta). 원천이 아닌 곳에서 고친 값은 덮어써짐 | [01](lessons/01-universal-directory.md) |
| 프로필 매핑 | profile mapping | Okta 속성과 앱 속성의 대응. 프로비저닝·SAML 속성에 씀 | [01](lessons/01-universal-directory.md) |
| 사용자 상태 | user status | STAGED → PROVISIONED → ACTIVE, 그리고 LOCKED_OUT·SUSPENDED·DEPROVISIONED | [01](lessons/01-universal-directory.md) |
| 사용자 프로필(Keycloak) | user profile | Keycloak의 선언형 속성 스키마. Okta Profile Editor에 해당 | [01](lessons/01-universal-directory.md) |

## 02 OAuth 2.0·OIDC

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| OAuth 2.0 | OAuth 2.0 | API 접근 권한(액세스 토큰)을 위임하는 표준(RFC 6749) | [02](lessons/02-oauth-oidc.md) |
| OIDC | OpenID Connect | OAuth 2.0 위에 "누가 로그인했나"(ID 토큰)를 더한 표준 | [02](lessons/02-oauth-oidc.md) |
| 인가 코드 | authorization code | 브라우저로 돌아오는 1회용 번호표. 짧은 시간 안에 토큰으로 바꿈 | [02](lessons/02-oauth-oidc.md) |
| PKCE | Proof Key for Code Exchange | 처음에 해시(`code_challenge`)를 보내고 교환 때 원문(`code_verifier`)을 냄. 훔친 코드를 못 쓰게 함 | [02](lessons/02-oauth-oidc.md) |
| state | state | 요청과 응답이 같은 로그인 시도인지 확인하는 값. CSRF 방지 | [02](lessons/02-oauth-oidc.md) |
| nonce | nonce | ID 토큰에 그대로 돌아오는 값. 옛 ID 토큰 재전송을 막음 | [02](lessons/02-oauth-oidc.md) |
| ID 토큰 | ID token | 로그인한 사람 정보. 앱이 읽음(`aud`=client_id) | [02](lessons/02-oauth-oidc.md) |
| 액세스 토큰 | access token | API 호출 권한. API가 읽음 | [02](lessons/02-oauth-oidc.md) |
| 리프레시 토큰 | refresh token | 로그인 없이 새 액세스 토큰을 받는 재발급권. 교체와 재사용 감지로 보호 | [02](lessons/02-oauth-oidc.md) |
| 리프레시 토큰 교체 | refresh token rotation | 쓸 때마다 새 리프레시 토큰을 주고 옛것을 무효화. 옛것 재사용은 도난 신호 | [02](lessons/02-oauth-oidc.md) |
| 범위 | scope | 요청하는 권한 이름. `openid`가 있어야 ID 토큰이 나옴 | [02](lessons/02-oauth-oidc.md) |
| 클레임 | claim | 토큰 안의 키-값(`sub`, `iss`, `aud`, `exp`) | [02](lessons/02-oauth-oidc.md) |
| JWT | JSON Web Token | 헤더·본문·서명을 점으로 이은 토큰 형식 | [02](lessons/02-oauth-oidc.md) |
| JWKS | JSON Web Key Set | 서명 검증용 공개 키 목록. 토큰 헤더의 `kid`로 고름 | [02](lessons/02-oauth-oidc.md) |
| 기밀 클라이언트 · 공개 클라이언트 | confidential client · public client | 비밀값을 지킬 수 있는 서버 앱 · 지킬 수 없는 SPA·모바일(PKCE 필수) | [02](lessons/02-oauth-oidc.md) |
| 리디렉션 URI | redirect URI | 코드를 돌려받을 앱 주소. 등록한 값과 정확히 같아야 함 | [02](lessons/02-oauth-oidc.md) |

## 03 SAML 2.0

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| SAML | Security Assertion Markup Language 2.0 | 서명된 XML 어설션으로 로그인 결과를 전달하는 표준 | [03](lessons/03-saml.md) |
| 엔티티 ID | entity ID | IdP·SP 각각의 고유 이름(URI). Okta의 Audience URI = SP 엔티티 ID | [03](lessons/03-saml.md) |
| 메타데이터 | metadata | 엔티티 ID, SSO 주소, 서명 인증서를 담은 XML. 서로 교환해 신뢰를 설정 | [03](lessons/03-saml.md) |
| AuthnRequest | AuthnRequest | SP가 IdP에 보내는 인증 요청 XML. 고유 `ID`를 가짐 | [03](lessons/03-saml.md) |
| 어설션 | assertion | IdP가 발급하는 서명된 XML. NameID·Audience·유효 시간·속성 | [03](lessons/03-saml.md) |
| NameID | NameID | 어설션의 사용자 식별값. emailAddress·persistent·transient 형식 | [03](lessons/03-saml.md) |
| ACS | Assertion Consumer Service | 어설션을 POST로 받는 SP 주소. Okta의 Single sign-on URL | [03](lessons/03-saml.md) |
| 바인딩 | binding | 메시지 전달 방법. Redirect(쿼리, 압축)·POST(자동 제출 폼)·Artifact | [03](lessons/03-saml.md) |
| RelayState | RelayState | 로그인 뒤 돌아갈 페이지. IdP는 그대로 돌려줌 | [03](lessons/03-saml.md) |
| InResponseTo | InResponseTo | 응답이 어떤 AuthnRequest의 답인지 가리키는 값. IdP 시작 로그인에는 없음 | [03](lessons/03-saml.md) |
| SP 시작 · IdP 시작 | SP-initiated · IdP-initiated | 앱에서 요청해 시작 · Okta 대시보드 타일에서 바로 어설션을 보냄 | [03](lessons/03-saml.md) |
| XML 서명 | XML Signature | 어설션이 바뀌지 않았음을 IdP 인증서로 확인하는 서명. 값 하나만 바꿔도 다이제스트 불일치 | [03](lessons/03-saml.md) |

## 04 SSO 세션·인증 정책·MFA

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| SSO | single sign-on | IdP 세션이 있으면 다른 앱 로그인 때 화면 없이 토큰 발급 | [04](lessons/04-sso-session-mfa.md) |
| IdP 세션 | IdP session | Okta 쿠키로 유지되는 로그인 상태. 앱 세션과 따로 만료 | [04](lessons/04-sso-session-mfa.md) |
| 앱 세션 | app session | 앱이 토큰을 받은 뒤 만든 자기 세션 | [04](lessons/04-sso-session-mfa.md) |
| 글로벌 세션 정책 | global session policy | Okta에 로그인할 때의 요소·세션 최대 수명·유휴 시간 | [04](lessons/04-sso-session-mfa.md) |
| 인증 정책 | authentication policy(app sign-in policy) | 앱마다 하나. 요소 수·피싱 방지·재인증 주기 규칙 | [04](lessons/04-sso-session-mfa.md) |
| MFA | multi-factor authentication | 서로 다른 종류(아는 것·가진 것·생체)의 요소 두 개 이상 | [04](lessons/04-sso-session-mfa.md) |
| Okta Verify · FastPass | Okta Verify · FastPass | 푸시·TOTP 앱 · 기기에 묶인 키로 비밀번호 없이 로그인 | [04](lessons/04-sso-session-mfa.md) |
| 피싱 방지 요소 | phishing-resistant authenticator | 접속한 사이트 주소에 묶인 요소. FIDO2(WebAuthn)·FastPass | [04](lessons/04-sso-session-mfa.md) |
| 단계 인증 | step-up authentication | 세션이 있어도 요구 수준이 높은 앱에서 부족한 요소만 추가 요구 | [04](lessons/04-sso-session-mfa.md) |
| 인증 맥락 등급 | authentication context class reference(acr) | 이번 로그인의 확인 수준. LAB은 silver·gold | [04](lessons/04-sso-session-mfa.md) |
| TOTP | time-based one-time password | 공유 비밀값과 현재 시각으로 계산하는 6자리(RFC 6238) | [04](lessons/04-sso-session-mfa.md) |
| 잠금 | lockout | 비밀번호를 정해진 횟수 틀리면 일정 시간 로그인 정지 | [04](lessons/04-sso-session-mfa.md) |
| 로그아웃 | logout(RP-initiated logout) | 앱이 IdP의 `end_session_endpoint`로 보내 IdP 세션까지 끝냄 | [04](lessons/04-sso-session-mfa.md) |

## 05 API 보호

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 리소스 서버 | resource server | 액세스 토큰을 받아 API를 제공하는 서버. LAB은 보고서 API | [05](lessons/05-api-access-management.md) |
| 커스텀 인증 서버 | custom authorization server | 우리 API용 범위·클레임·정책을 정하는 인증 서버. 기본 이름 `default` | [05](lessons/05-api-access-management.md) |
| 대상 | audience(aud) | 이 토큰을 받아야 할 API. Okta `default`는 `api://default` | [05](lessons/05-api-access-management.md) |
| 액세스 정책 | access policy | 어떤 앱·사용자·grant type에 어떤 범위와 수명을 줄지 | [05](lessons/05-api-access-management.md) |
| 클라이언트 자격 증명 | client credentials grant | 사람 없이 앱 자신의 비밀값으로 토큰을 받는 방식 | [05](lessons/05-api-access-management.md) |
| 서비스 앱 | service app(API Services) | 클라이언트 자격 증명으로 토큰을 받는 무인 앱 | [05](lessons/05-api-access-management.md) |
| 위임 토큰 | delegated token | 사용자가 로그인한 앱이 사용자 권한 범위로 받은 토큰. `sub`가 사용자 | [05](lessons/05-api-access-management.md) |
| 토큰 조회 | token introspection | `/introspect`로 토큰이 지금도 유효한지(`active`) 묻기 | [05](lessons/05-api-access-management.md) |
| 폐기 | token revocation | `/revoke`로 토큰 무효화. 로컬 JWT 검사는 이를 모름 | [05](lessons/05-api-access-management.md) |
| private_key_jwt | private_key_jwt | 클라이언트 개인 키로 서명한 JWT로 인증. 비밀값을 서버에 두지 않음 | [05](lessons/05-api-access-management.md) |
| insufficient_scope | insufficient_scope | 토큰은 유효하지만 범위가 모자랄 때의 403 오류 코드(RFC 6750) | [05](lessons/05-api-access-management.md) |

## 06 프로비저닝·SCIM

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 프로비저닝 | provisioning | IdP가 앱에 계정을 만들고, 고치고, 끄는 것 | [06](lessons/06-provisioning-scim.md) |
| 디프로비저닝 | deprovisioning | 앱 계정 비활성화. Okta는 삭제 대신 `active:false`를 보냄 | [06](lessons/06-provisioning-scim.md) |
| Lifecycle Management | Lifecycle Management(LCM) | Okta 사용자 변화를 연결된 앱 계정에 SCIM으로 반영하는 기능 | [06](lessons/06-provisioning-scim.md) |
| SCIM | System for Cross-domain Identity Management | 사용자·그룹을 HTTP + JSON으로 다루는 표준(RFC 7643·7644) | [06](lessons/06-provisioning-scim.md) |
| SCIM 서버 | SCIM server | 앱이 제공하는 SCIM 엔드포인트. Okta가 클라이언트 | [06](lessons/06-provisioning-scim.md) |
| 할당 | assignment | Okta에서 사용자·그룹을 앱에 연결. 프로비저닝이 켜져 있으면 계정 생성 | [06](lessons/06-provisioning-scim.md) |
| 그룹 푸시 | push groups | Okta 그룹을 앱 그룹으로 만들고 구성원을 맞춤 | [06](lessons/06-provisioning-scim.md) |
| 가져오기 | import | 앱 → Okta 방향. 기존 앱 계정과 Okta 사용자를 짝지음 | [06](lessons/06-provisioning-scim.md) |
| externalId | externalId | Okta가 보내는 자기 쪽 ID. 앱은 자기 `id`를 따로 발급 | [06](lessons/06-provisioning-scim.md) |
| userName | userName | SCIM 사용자 키. Okta는 이 값으로 먼저 찾음 | [06](lessons/06-provisioning-scim.md) |
| PatchOp | PatchOp | 고칠 부분만 적은 부분 수정 요청 | [06](lessons/06-provisioning-scim.md) |

## 07 운영·장애 훈련

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| System Log | System Log | Okta의 인증·관리 이벤트 기록. 90일 보관, `/api/v1/logs`로 조회 | [07](lessons/07-operations-incidents.md) |
| 이벤트 유형 | eventType | `user.session.start`, `user.lifecycle.deactivate` 같은 이벤트 분류 | [07](lessons/07-operations-incidents.md) |
| 이벤트 훅 | event hook | 지정한 이벤트를 외부 HTTPS 주소로 POST. 비동기, 중복 전달 가능 | [07](lessons/07-operations-incidents.md) |
| 인라인 훅 | inline hook | 토큰 발급 같은 흐름 중간에 외부 응답으로 결과를 바꿈. 동기 | [07](lessons/07-operations-incidents.md) |
| 키 교체 | key rotation | 서명 키를 새것으로 바꿈. 새 키를 미리 JWKS에 공개 | [07](lessons/07-operations-incidents.md) |
| kid | key ID | JWT 헤더의 키 번호. 검사하는 쪽이 JWKS에서 같은 번호를 찾음 | [07](lessons/07-operations-incidents.md) |
| 시계 오차 | clock skew | 발급 서버와 검사 서버의 시각 차이. `exp`·`NotOnOrAfter` 판단을 틀어지게 함 | [07](lessons/07-operations-incidents.md) |
| 허용 오차 | leeway | 시각 비교에 더해 주는 여유 초. 증상을 가릴 뿐 원인은 NTP로 고침 | [07](lessons/07-operations-incidents.md) |
| 요청 한도 | rate limit | 엔드포인트·org별 한도. 넘으면 429와 `X-Rate-Limit-Reset` | [07](lessons/07-operations-incidents.md) |
| API 토큰 | API token(SSWS) | 만든 관리자 권한을 그대로 가진 긴 수명 토큰. 30일 미사용 시 만료 | [07](lessons/07-operations-incidents.md) |
| OAuth 서비스 앱(관리 API용) | OAuth for Okta | `okta.users.read` 같은 범위만 가진 짧은 수명 토큰. Okta 권장 | [07](lessons/07-operations-incidents.md) |
| 클라이언트 비밀값 교체 | client secret rotation | 새 비밀값을 만들고 옛것을 끔. 두 값을 겹쳐 두면 무중단 교체 | [07](lessons/07-operations-incidents.md) |
