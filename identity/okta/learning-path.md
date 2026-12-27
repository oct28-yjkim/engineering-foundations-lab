# Okta — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 퇴사 처리 뒤 기존 로그인은 언제까지 남을까?

**When does an existing login stop working?**

**해설 / Reading**　기초 / Basic

오후 2시에 계정을 비활성화했습니다. 2시 1분에 새 로그인이 거절돼도 1시 50분에 앱이 만든 세션의 상태는 별도로 확인해야 합니다.

The account is disabled at 2 pm. A rejected login at 2:01 tells us little about an app session created at 1:50.

앱의 세션 종료 기록과 마지막으로 허용된 요청을 대조합니다. 이 과정의 로컬 Keycloak 기록으로는 Okta의 실제 전파 시간을 측정할 수 없습니다.

Compare the app’s session end with the last accepted request. The local Keycloak trace cannot measure propagation time in Okta.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

사용자 상태와 세션·앱 접근 시각을 시간순으로 대조한다.

Build a timeline of the account, session and last successful request.

[과제 자료 / Exercise material](lessons/06-provisioning-scim.md) · [원리 더 읽기 / Further reading](lessons/00-overview-first-token.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

입사한 동료에게 보고서 앱을 열어 주는 상황을 떠올려 보세요. 회사 명부에 동료를 등록하고, 앱에서 회사 계정으로 로그인해 봅니다. 여기까지 됐는데도 보고서 수정 버튼을 누르면 거절당할 수 있습니다. 누가 접속했는지 알아도 그 사람에게 수정 권한이 있는지는 따로 확인해야 하니까요.

[00강](lessons/00-overview-first-token.md)에서는 로그인 결과를 먼저 봅니다. 01~03강에서 그 결과에 들어갈 사용자 정보와 앱에 전달되는 두 가지 형식을 살펴봅니다. 04~05강에서는 추가 본인 확인이 필요한 순간과 보고서 읽기·수정이 갈리는 이유를 확인합니다. 팀을 옮기거나 퇴사할 때 앱 계정에 생기는 변화는 06강, 잘 쓰던 앱이 갑자기 열리지 않는 상황은 07강에서 다룹니다.

모든 강의는 같은 틀입니다([강의 표준](../../foundations/lesson-standard.md)).

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 함께 표로 정리 |
| 2 | 구조 | 물리 구조(어디서 실행·저장되나)와 논리 구조(무엇이 무엇과 관계있나) 그림 |
| 3 | 동작 흐름 | 로그인·토큰 발급·프로비저닝 요청이 오가는 순서(시퀀스·상태 그림) |
| 4 | 기능 한눈에 | 주요 기능과 Okta 관리 콘솔 위치·API·LAB 대응 |
| 5 | LAB | 복사해서 실행하는 bash 명령과 실제로 실행해 확인한 예상 결과 |
| 6 | 제약사항 | 기본값·한도와 그 이유, 대처 |
| 7 | 문제 해결 | 증상별로 먼저 볼 것 |
| - | 확인 문제 | 접어 둔 답과 함께 |

막히는 용어는 [쉬운 용어 사전](glossary.md)에서 찾습니다.

## 2. 준비

| 항목 | 내용 |
| --- | --- |
| 실행 환경 | Ubuntu 24.04·Amazon Linux 2023(x86_64·arm64), Windows는 WSL2 Ubuntu. bash·docker·python3(venv)·curl·jq·openssl |
| 자원 | 메모리 여유 1GB(Keycloak 약 700MB), 디스크 600MB(이미지) |
| 비용 | 로컬 LAB $0. 선택 블록은 Okta Integrator Free org($0, 활성 사용자 10명) |
| 시작 | [00 강의 LAB 0-1](lessons/00-overview-first-token.md#lab-0-1-환경-띄우기) |

```bash
source identity/okta/labs/env.sh
okta_setup && lab_up
```

실제 Okta 블록을 따라 하려면 [developer.okta.com/signup](https://developer.okta.com/signup/)에서 Integrator Free org를 만들고, 관리 콘솔 **Security → API → Tokens**에서 API 토큰을 발급해 셸에 넣습니다. 토큰은 만든 관리자 권한을 그대로 가지므로 학습용 org에서만 씁니다.

```bash
export OKTA_ORG_URL="https://integrator-1234567.okta.com"   # 내 org 주소
export OKTA_API_TOKEN="00a…"                                  # 화면에서 복사, 파일에 저장하지 않음
okta GET /api/v1/users/me
```

## 3. 기본 트랙: 구성 요소별 딥다이브

| 강의 | 구성 요소 | 핵심 질문 | 대표 LAB | 예상 시간 |
| --- | --- | --- | --- | --- |
| [00](lessons/00-overview-first-token.md) | 전체 구조 | 로그인 한 번이 어떤 요청을 거쳐 토큰이 되나? | 발견 문서, 서비스 앱 토큰, 로그인 따라가기 | 40분 |
| [01](lessons/01-universal-directory.md) | Universal Directory | 사용자 속성은 어디가 원본이고, 상태에 따라 로그인이 어떻게 달라지나? | 스키마 속성 추가, 그룹 → 클레임, 수명 상태 | 50분 |
| [02](lessons/02-oauth-oidc.md) | OAuth 2.0·OIDC | 코드·PKCE·state·nonce는 각각 무엇을 막나? 토큰 세 가지는 누가 읽나? | PKCE 계산, 위조 토큰, 리프레시 재사용 감지 | 70분 |
| [03](lessons/03-saml.md) | SAML 2.0 | SP는 어설션의 무엇을 검사해야 하나? | 서명·대상·시간·InResponseTo 검사와 실패 | 60분 |
| [04](lessons/04-sso-session-mfa.md) | SSO 세션·인증 정책·MFA | 세션이 있는데 왜 어떤 앱은 OTP를 또 묻나? | SSO, 단계 인증, 잠금, 로그아웃 | 60분 |
| [05](lessons/05-api-access-management.md) | API 보호 | API는 토큰의 어떤 칸을 보고 막나? 폐기한 토큰은 언제 막히나? | 범위별 200·403, 대상 불일치, 토큰 조회 | 50분 |
| [06](lessons/06-provisioning-scim.md) | 프로비저닝·SCIM | 할당·변경·해제가 앱에 어떤 HTTP 요청으로 가나? | 생성·PUT·그룹 푸시·비활성화·재활성화 | 50분 |
| [07](lessons/07-operations-incidents.md) | 운영·장애 훈련 | 키 교체·시계 오차·비밀값 교체·429에서 무엇이 깨지나? | 키 교체 훈련, 시계 오차, 훅 중복, 429 재시도 | 70분 |

강의 하나를 끝내면 확인 문제를 풀고, 각 강의 마지막의 선택 블록으로 실제 Okta에서 같은 화면·API 응답을 비교합니다.

## 4. 한 번에 확인하기

강의 전체를 예상 출력과 비교하는 명령입니다. 약 1분 30초 걸리고 끝나면 컨테이너와 서버를 정리합니다.

```bash
python3 scripts/lab_run.py identity/okta
```

## 5. 다음 단계

| 다음 | 이유 |
| --- | --- |
| [비밀 관리(Vault·OpenBao)](../../secrets-management/README.md) | 클라이언트 비밀값·Okta API 토큰을 어디에 두고 어떻게 교체할지 |
| [Terraform](../../provisioning/terraform/README.md) | Okta 앱·그룹·정책을 `okta/okta` 프로바이더로 코드 관리 |
| [서비스 네트워크](../../service-network/README.md) | 게이트웨이(Envoy·Istio)에서 JWT를 검사해 API 앞단에서 막기 |
