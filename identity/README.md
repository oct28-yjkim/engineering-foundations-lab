# ID·접근 관리 — 누가 로그인하고, 무엇에 접근하나

[전체 지도](../STUDY_GUIDE.md) › ID·접근 관리

처음 시작하면 [전체 학습 지도](../STUDY_GUIDE.md)에서 원하는 코스의 **순서·설명·실습·지원 범위**를 선택합니다.

이 경로는 **사람과 앱의 신원**을 다룹니다. 사용자 명부, 로그인(SSO·MFA), 앱에 신원을 전달하는 표준(OIDC·SAML), API 접근 범위, 앱 계정의 생성·회수(SCIM)를 한 흐름으로 봅니다. [비밀 관리](../secrets-management/README.md)가 "비밀값과 기계 신원을 어떻게 보관·발급하나"를 묻는다면, ID·접근 관리는 "이 사람이 누구이고 어떤 앱·API를 써도 되나"를 묻습니다. Okta는 CNCF Landscape에 없는 상용 SaaS IdP라 비밀 관리 범주와 나눴습니다.

| 코스 | 다루는 내용 | 첫 문서 |
| --- | --- | --- |
| [Okta](okta/README.md) | Universal Directory, OAuth 2.0·OIDC, SAML 2.0, SSO 세션·인증 정책·MFA, API 보호, SCIM 프로비저닝, 운영(키 교체·훅·요청 한도) | [학습 순서](okta/learning-path.md) |

## Okta 시작점

**명부 → 로그인 프로토콜 → 세션·정책 → API → 앱 계정 → 운영**을 강의 8개(00~07)로 나눠 보고, 같은 표준을 구현한 Keycloak과 앱 쪽 서버(SCIM·API·훅)를 로컬에 띄워 흐름마다 실측합니다. Okta 계정 없이 시작할 수 있고, 강의마다 무료 Integrator Free org에서 같은 일을 하는 선택 블록이 있습니다.

- [학습 순서](okta/learning-path.md) · [00 강의: 첫 토큰](okta/lessons/00-overview-first-token.md) · [용어 사전](okta/glossary.md)
- [실습 안내](okta/labs/README.md) · [검증 기록](okta/labs/validation.md)

## 다른 카테고리와의 연결

| 카테고리 | 연결되는 주제 |
| --- | --- |
| [비밀 관리](../secrets-management/README.md) | 클라이언트 비밀값·관리 API 토큰 보관과 교체, OIDC로 Vault·OpenBao에 로그인 |
| [프로비저닝](../provisioning/README.md) | Okta 앱·그룹·정책을 Terraform `okta/okta` 프로바이더로 코드 관리 |
| [서비스 네트워킹](../service-network/README.md) | 게이트웨이·메시에서 JWT를 검사해 API 앞단에서 막기 |
| [앱 백엔드 플랫폼](../platforms/README.md) | Supabase Auth의 JWT·RLS와 외부 IdP(SAML·OIDC) 연동 |
| [매니지드 클라우드 운영](../managed-cloud/README.md) | AWS IAM Identity Center·Entra ID 같은 클라우드 콘솔 SSO의 IdP로 Okta 연결 |

[전체 카테고리 지도](../STUDY_GUIDE.md#카테고리-지도)
