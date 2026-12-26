# Okta 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 실습 안내](README.md)

## 2026-12-09 첫 실측 (Ubuntu 24.04)

`python3 scripts/lab_run.py identity/okta`로 `lab_up` → 강의 00~07([첫 강의](../lessons/00-overview-first-token.md)부터)의 bash 블록 66개 → `lab_check` → `lab_down`을 실행해 **통과**했습니다(1분 20초, Docker 29.9, Keycloak 26.8.2, Python 3.13, signxml 5.4.0). 강의마다 하나씩 있는 실제 Okta 블록 8개는 계정이 필요해 건너뛰었습니다. 도구 단위 테스트 11개(TOTP RFC 6238 시험 벡터, JWT 분해·위조, SCIM 서버 순서·409·429)도 통과했습니다.

| 강의 | 블록 | 실측으로 확인한 값 |
| --- | --- | --- |
| 00 전체 구조 | 5 | 발견 문서의 엔드포인트, 서비스 앱 토큰 수명 300초, 사용자 로그인 302 → 코드 → 토큰 |
| 01 Universal Directory | 9 | 사번 형식 규칙 위반 시 400 "사번은 숫자 4자리", 그룹이 `groups` 클레임에 들어감, 비활성 사용자 로그인 거부, 비밀번호 변경 요구 화면 |
| 02 OAuth 2.0·OIDC | 7 | PKCE S256 값 직접 계산 = IdP 계산, 위조 토큰 서명 검사 실패, 리프레시 토큰 재사용 시 `invalid_grant`, 코드 재사용·PKCE 불일치·리디렉션 불일치 오류 |
| 03 SAML 2.0 | 9 | 어설션 유효 구간 60초, 값 하나 바꾸면 InvalidDigest, 대상·시간 실패, 등록 안 된 SP는 HTTP 400, OIDC 세션으로 SAML 앱에 화면 없이 로그인 |
| 04 SSO·정책·MFA | 10 | 두 번째 앱 화면 없이 통과, silver 세션에서 gold 앱은 OTP만 추가 요구, 5분 안에는 다시 묻지 않음, 3회 실패 → 잠금(맞는 비밀번호도 거부) → 관리자 해제, 로그아웃 후 세션 0개 |
| 05 API 보호 | 7 | 범위대로 200·403(`insufficient_scope`), `aud` 없는 토큰 401, 허용 안 된 앱 `invalid_scope`, 폐기한 토큰은 로컬 검사 통과·토큰 조회는 401 |
| 06 프로비저닝·SCIM | 9 | 할당 = GET 필터 → POST, 변경 = PUT 전체, 해제 = PATCH `active:false`, 재할당 = 재활성화, 대소문자만 다른 중복 409 |
| 07 운영·장애 훈련 | 10 | 새 키 추가 직후 캐시된 JWKS에 없는 `kid`는 401, 다시 받으면 통과, 옛 키 제거 후에도 캐시가 남으면 옛 토큰 통과, 330초 시계 오차로 만료, 훅 중복 전달 무시, 429 후 `X-Rate-Limit-Reset`까지 기다렸다 재시도 |

## 실측에서 찾은 함정

| 함정 | 원인 | 대응 |
| --- | --- | --- |
| realm 가져오기 뒤 `web-origins` 등 기본 범위가 없다는 경고 | `clientScopes` 배열을 직접 넣으면 기본 범위가 만들어지지 않음 | 빈 realm에서 기본 범위를 내보내 realm 파일에 같이 넣음 |
| http인데도 "Restart login cookie not found" | Keycloak이 http에서도 `Secure` 쿠키를 내림 | 도구의 쿠키 정책이 127.0.0.1에서 `Secure` 쿠키를 보냄 |
| 실행마다 바뀌는 출력: `kid`, `session_state`, 429 대기 초 | 실행마다 새 키·세션 | `lab.yaml` 마스크로 가림. `scope` 순서는 도구가 정렬해 출력(RFC 6749 3.3: 순서 뜻 없음) |
| 키 교체 강의를 두 번 실행하면 결과가 달라짐 | API의 JWKS 캐시 파일이 남음 | 07강 시작 때 환경을 새로 띄우고 캐시 파일을 지움 |
| quay.io 이미지 받기 실패 | 이 환경의 프록시가 quay.io를 막음 | Docker Hub의 `keycloak/keycloak:26.8.2` 사용 |

## 실행하지 않은 것

각 강의의 "Okta에서 같은 작업" 블록(관리 API·Terraform)은 실제 org가 없어 실행하지 않았습니다. 명령은 [Okta Management API 문서](https://developer.okta.com/docs/api/)의 경로·본문 형식을 따랐습니다.
