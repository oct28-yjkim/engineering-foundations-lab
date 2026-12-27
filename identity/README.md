# ID·접근 관리 — 누가 로그인하고, 무엇에 접근하나

[전체 지도](../STUDY_GUIDE.md) › ID·접근 관리

[워크로드 신원과 접근 회수](workload-identity/README.md)에서 배포 작업의 신원, 네임스페이스별 권한, 기존 세션 만료를 따로 확인합니다.

입사 첫날 회사 계정 하나를 받았습니다. 메일에 로그인한 다음 일정 앱을 열었더니 이번에는 비밀번호를 묻지 않습니다. 그렇다고 급여 관리 화면까지 열리지는 않습니다. 한 번 확인한 신원을 여러 앱이 어떻게 알아보고, 각 앱은 어디까지 허용할까요?

[Okta 첫 로그인](okta/lessons/00-overview-first-token.md)에서는 앱이 받은 **토큰**을 들여다봅니다. 로그인한 사람이 누구인지 알려 주는 값과 어떤 작업을 요청할 수 있는지 나타내는 값의 쓰임을 나란히 비교합니다. 기본 실습에서는 내 PC에 같은 통신 규칙을 쓰는 Keycloak을 띄웁니다. Okta 계정은 선택 실습에서만 씁니다.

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
