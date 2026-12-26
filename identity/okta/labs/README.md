# Okta 실습 안내

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 로그인이 확인됐을 때 앱이 사용자와 권한을 어떤 정보로 구분하는지 배웁니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 발급 대상과 허용 범위, 요청 결과를 비교합니다. 기본 실험은 로컬 Keycloak이며 실제 Okta 정책은 따로 확인합니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

| 칸 | 내용 |
| --- | --- |
| 목적 | 강의 00~07의 LAB 블록을 실행하는 로컬 IdP(Keycloak, Okta 대체)와 앱 쪽 서버 3개, 도구 `oidp`·`osrv`, 확인 명령 `lab_check`를 준비합니다 |
| 관련 강의 | [00 전체 구조](../lessons/00-overview-first-token.md) · [03 SAML](../lessons/03-saml.md) · [06 프로비저닝·SCIM](../lessons/06-provisioning-scim.md) · [07 운영](../lessons/07-operations-incidents.md) |
| 구조 | 컨테이너·서버 배치는 [그림 0-1](../lessons/00-overview-first-token.md#2-구조), SCIM 서버와 Okta 흉내 클라이언트는 [06강 구조](../lessons/06-provisioning-scim.md#2-구조) |
| 제약 | 한 컴퓨터의 127.0.0.1만 사용. 비용 $0, 강의 하나 5~15초, 전체 약 1분 30초. Okta 고유 기능(FastPass·푸시·기기 신뢰)은 재현하지 않음 |

## 1. 준비와 함수

```bash
source identity/okta/labs/env.sh
okta_setup      # 처음 한 번: lab-workspaces/okta-venv에 signxml·lxml·cryptography 설치
lab_up          # Keycloak 26.8.2 컨테이너(efl-okta-kc) + SCIM·API·훅 서버
```

| 구성 요소 | 주소 | 하는 일 |
| --- | --- | --- |
| Keycloak(realm `efl`) | `http://127.0.0.1:18080/realms/efl` | OIDC·SAML IdP. 시작할 때 [realm/efl-realm.json](realm/efl-realm.json)을 가져옴 |
| SCIM 서버 | `http://127.0.0.1:18081/scim/v2` | 앱 쪽 SCIM 2.0(Users·Groups, 메모리 저장). Bearer `scim-lab-token` |
| 보고서 API | `http://127.0.0.1:18082` | 액세스 토큰의 서명·`iss`·`exp`·`aud`·범위를 검사하는 리소스 서버 |
| 훅 수신기 | `http://127.0.0.1:18083/hook` | Okta 이벤트 훅 형식(검증 GET, 인증 헤더, 이벤트 ID 중복 제거) |

realm에 미리 넣은 것:

| 종류 | 이름 | 용도 |
| --- | --- | --- |
| 사용자 | alice(Engineering) · bob(Sales) · carol(Security, OTP 등록) | 비밀번호 모두 `Passw0rd!` |
| 그룹 | engineering · sales · admins | 그룹 클레임·SAML 속성 |
| OIDC 앱 | `web-app`(기밀, PKCE) · `admin-console`(공개, gold 등급 요구) | 02·04강 |
| 서비스 앱 | `svc-reports`(reports:read·write 허용) · `svc-other`(허용 안 됨) | 05강 |
| API | `reports-api`(토큰 조회용 클라이언트) | 05강 |
| SAML 앱 | `http://127.0.0.1:18092/saml/metadata` | 03강 |

| 함수 | 하는 일 |
| --- | --- |
| `lab_up` / `lab_down` / `lab_check` | 환경 시작 / 컨테이너·서버 종료 / 발견 문서·로그인·API·SCIM 확인 |
| `oidp authorize …` | 브라우저 없이 OIDC 인가 코드 흐름(+PKCE)을 따라가며 단계별로 출력. `--mfa`·`--acr`·`--prompt`·`--out` |
| `oidp jwt` · `verify` · `tamper` · `totp` | 토큰 보기 · 서명·`iss`·`exp`·`aud`·범위 검사 · 클레임만 바꾼 위조 토큰 · TOTP 계산 |
| `oidp saml` · `saml-verify` | SP 시작 SAML 로그인 · 어설션 서명·대상·시간·Recipient·InResponseTo 검사 |
| `token_cc 앱 [범위]` · `token_code 흐름.json` | 클라이언트 자격 증명 토큰 · 인가 코드를 토큰으로 교환 |
| `api_call 토큰 [메서드] [경로]` · `api_log` | 보고서 API 호출 · API가 판정한 기록 |
| `scim_req` · `scim_users` · `scim_log` · `scim_reset` · `scim_fault` | SCIM 직접 호출 · 계정 표 · 받은 요청 기록 · 비우기 · 429·문자열 정수 고장 주입 |
| `osrv okta-assign` · `okta-update` · `okta-unassign` · `okta-push-group` | Okta가 SCIM 서버에 보내는 요청 순서를 흉내 내는 클라이언트 |
| `kc 메서드 경로 [JSON]` · `kc_uid 사용자` | Keycloak 관리 API(관리 콘솔 대신) |
| `hook_log` · `svc_restart 이름` | 훅 수신 기록 · 앱 쪽 서버 하나 다시 시작 |
| `okta 메서드 경로 [JSON]` | 실제 Okta 관리 API(`OKTA_ORG_URL`·`OKTA_API_TOKEN` 필요) |

## 2. 전체 실행

```bash
python3 scripts/lab_run.py identity/okta               # 강의 00~07 + lab_check + lab_down
python3 scripts/lab_run.py identity/okta --mode smoke  # lab_up → lab_check → lab_down
python3 -B -m unittest discover -s identity/okta/labs -p 'test_*.py'   # 도구 단위 테스트 11개
```

각 강의의 "Okta에서 같은 작업" 블록은 계정이 필요해 러너가 건너뜁니다(`<!-- lab: skip -->`).

## 3. 정리

```bash
lab_down
```

컨테이너(`efl-okta-kc`)와 서버 3개를 끕니다. 실행 기록(`${TMPDIR:-/tmp}/efl-okta`의 서버 로그·흐름 JSON)과 venv(`lab-workspaces/okta-venv`)는 남겨 두므로, 다 쓴 뒤에는 그 두 폴더를 지워도 됩니다.
