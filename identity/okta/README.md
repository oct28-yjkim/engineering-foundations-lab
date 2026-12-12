# Okta — 회사 계정 하나로 여러 앱에 로그인하는 과정

[전체 지도](../../STUDY_GUIDE.md) › [ID·접근 관리](../README.md) › Okta

아침에 사내 포털에 한 번 로그인했습니다. 메일을 열 때는 바로 받은편지함이 떴는데, 관리자 화면을 열자 휴대폰에서 인증 번호를 확인하라고 합니다. 포털에서 이미 본인 확인을 마쳤는데 왜 한 번 더 물어볼까요?

이 과정을 따라가려면 먼저 **앱이 내 로그인을 어떻게 알게 되는지** 봐야 합니다. [00강](lessons/00-overview-first-token.md)에서 앱이 돌려받은 응답을 읽어 보고, [04강](lessons/04-sso-session-mfa.md)에서는 같은 사용자가 앱을 바꿔 가며 어느 순간에 인증 화면이 다시 나오는지 확인합니다.

[준비물과 학습 순서](learning-path.md)부터 확인하세요. 기본 실습은 내 컴퓨터에서 Keycloak으로 로그인 절차를 재현합니다. 실제 Okta와 공통인 표준을 연습할 수 있고, 제품별로 설정이 다른 부분은 각 강의의 비교표에 표시했습니다. Okta 계정이 있는 분은 강의 끝의 선택 실습에서 직접 대조할 수 있습니다.

기준: 로컬 IdP **Keycloak 26.8.2**(Docker Hub `keycloak/keycloak:26.8.2`), SAML 서명 검사 **signxml 5.4.0**, 실제 Okta 블록은 Okta Management API v1과 Terraform `okta/okta` 프로바이더 8.x. [Okta 개발자 문서](https://developer.okta.com/docs/), [Keycloak 26.8 릴리스](https://www.keycloak.org/docs/latest/release_notes/index.html)

## 코스 지도

**그림 0-1. 논리 구조: 강의별로 다루는 Okta 구성 요소**

```mermaid
flowchart LR
    UD["01 Universal Directory<br/>사용자·그룹·프로필"]:::store
    subgraph AS["인증 서버"]
        OIDC["02 OIDC·OAuth 2.0<br/>ID·액세스 토큰"]:::proc
        SAML["03 SAML 2.0<br/>서명된 어설션"]:::proc
    end
    POL["04 세션·인증 정책·MFA"]:::ctrl
    API["05 API 보호<br/>범위·대상·폐기"]:::ext
    SCIM["06 프로비저닝·SCIM<br/>앱 계정 생성·비활성화"]:::ext
    OPS["07 운영<br/>System Log·키 교체·훅·429"]:::ctrl
    UD --> OIDC
    UD --> SAML
    POL -.-> OIDC
    POL -.-> SAML
    OIDC -- "액세스 토큰" --> API
    UD -- "할당" --> SCIM
    OPS -.-> AS
    OPS -.-> SCIM
    classDef proc fill:#e3f2fd,stroke:#1565c0
    classDef store fill:#fff3e0,stroke:#ef6c00
    classDef ctrl fill:#ede7f6,stroke:#5e35b1
    classDef ext fill:#e8f5e9,stroke:#2e7d32
```

실선은 데이터(토큰·계정)가 가는 방향, 점선은 정책과 운영이 영향을 주는 방향입니다.

## 읽는 순서

모든 강의가 [강의 표준](../../foundations/lesson-standard.md)의 여덟 칸(쉬운 말 → 구조(물리·논리 그림) → 동작 흐름 → 기능 → LAB → 제약 → 문제 해결 → 확인 문제)으로 되어 있습니다. [학습 순서](learning-path.md) · [쉬운 용어 사전](glossary.md)

| 강의 | 구성 요소 | 대표 LAB |
| --- | --- | --- |
| [00](lessons/00-overview-first-token.md) | 전체 구조 + 첫 토큰 | 발견 문서, 서비스 앱 토큰, 사용자 로그인 한 번 따라가기 |
| [01](lessons/01-universal-directory.md) | Universal Directory | 프로필 스키마에 속성 추가·검증 규칙, 그룹 → 토큰 클레임, 수명 상태별 로그인 결과 |
| [02](lessons/02-oauth-oidc.md) | OAuth 2.0·OIDC | PKCE 계산, ID·액세스 토큰 비교, 위조 토큰, 리프레시 토큰 재사용 감지, 흔한 실패 세 가지 |
| [03](lessons/03-saml.md) | SAML 2.0 | 메타데이터, SP 시작 로그인, 서명 검사와 변조·대상·시계 실패, OIDC → SAML SSO |
| [04](lessons/04-sso-session-mfa.md) | SSO 세션·인증 정책·MFA | 화면 없는 두 번째 앱, 단계 인증(OTP), 연속 실패 잠금, 로그아웃 |
| [05](lessons/05-api-access-management.md) | API 보호 | 범위별 200·403, 대상 불일치 401, 위임 토큰, 폐기 vs 토큰 조회 |
| [06](lessons/06-provisioning-scim.md) | 프로비저닝·SCIM | 할당 → 생성, 전체 교체(PUT), 그룹 푸시, 해제 = 비활성화, 정수 칸 실수 |
| [07](lessons/07-operations-incidents.md) | 운영·장애 훈련 | 이벤트 기록, 서명 키 교체, 시계 오차, 비밀값 교체 실수, 이벤트 훅, 429 재시도 |

## LAB 환경

강의의 bash 블록은 리포지토리 루트에서 실행합니다. [labs/env.sh](labs/env.sh)를 불러오면 `lab_up`(Keycloak + 앱 쪽 서버 3개)과 이 코스용 도구 `oidp`(로그인·토큰·SAML 검사), `token_cc`·`token_code`·`api_call`·`scim_users` 같은 함수가 생깁니다. 자세한 함수 목록은 [실습 안내](labs/README.md)에 있습니다.

```bash
source identity/okta/labs/env.sh
okta_setup      # 처음 한 번: lab-workspaces/okta-venv에 signxml 설치
lab_up          # Keycloak 26.8.2(:18080) + SCIM(:18081) + API(:18082) + 훅(:18083)
lab_check
```

강의 00~07의 블록을 차례로 실행하고 예상 출력과 비교하려면 공통 러너를 씁니다([LAB 표준](../../foundations/lab-standard.md)). 전체 실행은 약 1분 30초 걸리고 끝나면 `lab_down`까지 합니다.

```bash
python3 scripts/lab_run.py identity/okta              # 강의 00~07 전체 + lab_check
python3 scripts/lab_run.py identity/okta --mode smoke # lab_up → lab_check → lab_down
```

참고: [실습 안내](labs/README.md) · [검증 기록](labs/validation.md)

## 제공 환경과 실행 범위

| 범위 | 제공 | 이 환경이 보여 주지 않는 것 |
| --- | --- | --- |
| 로컬 IdP(Keycloak) | OIDC 인가 코드 + PKCE, 클라이언트 자격 증명, SAML 2.0, SSO, 단계 인증(OTP), 잠금, 키 교체, 이벤트 기록 | Okta 고유 기능: FastPass, Okta Verify 푸시, 기기 신뢰, ThreatInsight, 그룹 규칙 식 |
| 앱 쪽 서버 3개 | SCIM 2.0 서버, 범위를 검사하는 보고서 API, 이벤트 훅 수신기, Okta 흉내 SCIM 클라이언트 | Okta가 실제로 보내는 요청 순서의 세부(버전마다 다름) |
| 실제 Okta 블록(선택) | 강의마다 관리 API·콘솔로 같은 일을 하는 명령. `OKTA_ORG_URL`·`OKTA_API_TOKEN`이 있을 때만 의미 있음 | 러너는 건너뜀(계정 필요) |

LAB 서버는 모두 127.0.0.1에만 바인딩하고, 외부 IdP나 조직 계정에 자동으로 연결하지 않습니다.

## 비용

| 경로 | 비용 | 조건 |
| --- | --- | --- |
| 로컬 LAB | $0 | Docker로 Keycloak 실행. 메모리 약 700MB |
| Okta Integrator Free org | $0 | 개발·연동 시험용 무료 org. 활성 사용자 10명, Lifecycle Management·API Access Management·Adaptive MFA 포함. 90일 연속 아무도 로그인하지 않으면 비활성화 |
| Okta Workforce Identity(운영) | 사용자당 월 $6부터(Starter, 연간 청구), 연 $1,500 최소 계약 | Starter = SSO·MFA·Universal Directory. Lifecycle Management(06강)는 Essentials($17)부터 포함, API Access Management(05강)는 Enterprise 외에는 추가 상품 |

요금 근거(2026-12-09 확인): [Okta 요금표](https://www.okta.com/pricing/), [Integrator Free Plan 기본값](https://developer.okta.com/docs/reference/org-defaults/). 상품 묶음과 금액은 계약에 따라 달라지므로 실제 견적은 영업 문의로 확인합니다.

## 가장 중요한 구별

- **인증(누구인가)과 인가(무엇을 할 수 있나)**: ID 토큰은 앱이 읽는 신분증이고, 액세스 토큰은 API가 읽는 출입 카드입니다. 앱이 ID 토큰을 API에 보내거나, API가 `aud`·범위를 보지 않으면 막아야 할 호출이 통과합니다([02](lessons/02-oauth-oidc.md)·[05](lessons/05-api-access-management.md)).
- **IdP 세션과 앱 세션**: Okta에서 로그아웃해도 앱이 만든 세션은 그대로이고, 앱에서 로그아웃해도 IdP 세션이 남으면 다음 로그인은 화면 없이 통과합니다([04](lessons/04-sso-session-mfa.md)).
- **해제와 삭제**: Okta는 앱 할당을 해제할 때 SCIM으로 계정을 지우지 않고 `active:false`를 보냅니다. 앱이 비활성 계정의 기존 세션·API 키를 끊어야 퇴사 처리가 끝납니다([06](lessons/06-provisioning-scim.md)).

## 다른 코스와의 연결

| 코스 | 연결되는 주제 |
| --- | --- |
| [비밀 관리(Vault·OpenBao)](../../secrets-management/README.md) | 클라이언트 비밀값·API 토큰 보관, OIDC 인증 백엔드 |
| [Terraform](../../provisioning/terraform/README.md) | `okta/okta` 프로바이더로 앱·정책을 코드로 관리([07](lessons/07-operations-incidents.md) LAB 7-7) |
| [서비스 네트워크](../../service-network/README.md) | Envoy·Istio의 JWT 검사(`RequestAuthentication`)가 05강의 API 검사와 같은 일 |
