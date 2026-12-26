# 01. Universal Directory — 명부에 있는데 앱이 안 열릴 때

[← 00 전체 구조](00-overview-first-token.md) · [학습 순서](../learning-path.md) · [다음: 02 OAuth 2.0·OIDC →](02-oauth-oidc.md)

신입 동료의 이름이 회사 명부에 올라왔습니다. 부서에도 ‘개발팀’이라고 적혀 있습니다. 그런데 개발팀이 쓰는 앱에는 들어가지 못합니다. 명부에 부서를 입력하는 것만으로 앱을 쓸 수 있게 되는 걸까요?

**프로필**에 부서가 적혀 있는지, 앱을 쓸 수 있는 **그룹**에 속해 있는지, 지금 로그인할 수 있는 **상태**인지 따로 확인해 봅시다. 이 세 가지를 한곳에 관리하는 것이 Okta의 사용자 명부인 Universal Directory입니다. 실습에서는 그룹에 사용자를 넣고 새로 받은 토큰에 어떤 정보가 더해졌는지 살펴봅니다.

[용어 사전](../glossary.md#01-universal-directory) · [공식 문서: 사용자 계정 상태](https://help.okta.com/oie/en-us/content/topics/users-groups-profiles/usgp-end-user-states.htm) · [Users API](https://developer.okta.com/docs/api/openapi/okta-management/management/tag/User/) · [Groups API](https://developer.okta.com/docs/api/openapi/okta-management/management/tag/Group/) · [Schemas API](https://developer.okta.com/docs/api/openapi/okta-management/management/tag/Schema/)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- 프로필 스키마에 속성을 추가하고, 검증 규칙을 어긴 사용자 생성이 거부되는 것을 확인합니다.
- 그룹에 사용자를 넣고, 그 그룹이 토큰의 `groups` 클레임으로 나가는 것을 봅니다.
- 임시 비밀번호·비활성화·잠금이 로그인 화면에 어떻게 나타나는지 확인하고 Okta 상태 이름과 대응합니다.
- Okta Users·Groups API로 같은 작업을 하는 명령을 읽습니다.

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 프로필(profile) | 인사 카드 한 장 | 사용자 한 명의 정보입니다. `login`, `email`, `firstName`, `lastName` 등 기본 항목에 필요한 항목을 추가할 수 있습니다. |
| 프로필 스키마(schema) | 인사 카드 양식 | 프로필에 넣을 항목과 각 값의 형식, 필수 여부를 정합니다. 관리 콘솔의 Profile Editor에서 편집합니다. |
| `login` | 사번처럼 겹치지 않는 아이디 | Okta 사용자 이름. 기본 형식은 이메일 모양(`alice@example.com`) |
| 그룹(group) | 부서 명단 | 여러 사용자에게 같은 앱과 정책을 적용하기 위한 단위입니다. 그룹 이름을 토큰에 담을 수도 있습니다. |
| 그룹 규칙(group rule) | "개발부서면 개발 명단에 자동 등록" | 속성 식(`user.department=="Engineering"`)으로 그룹 소속을 자동으로 정함 |
| 프로필 원천(profile sourcing) | 인사 카드의 원본이 있는 곳 | 속성의 원본 시스템(HR 시스템, AD, Okta 자신). 원천이 아닌 곳에서 고친 값은 덮어써짐 |
| 프로필 매핑(mapping) | 양식 사이 칸 옮겨 적기 | Okta 속성 ↔ 앱 속성 대응. 프로비저닝·SAML 속성에 씀 |
| 사용자 상태(status) | 재직 상태 | STAGED, PROVISIONED, ACTIVE, RECOVERY, PASSWORD_EXPIRED, LOCKED_OUT, SUSPENDED, DEPROVISIONED |
| 사용자 프로필(user profile, Keycloak) | LAB의 인사 카드 양식 | Keycloak의 선언형 속성 스키마. Okta Profile Editor에 해당 |

## 2. 구조

| 구성 요소 | Okta | LAB(Keycloak) | 하는 일 |
| --- | --- | --- | --- |
| 사용자 저장소 | UD(Okta 관리, 비공개) | realm `efl`의 사용자(H2 DB) | 사용자·자격 증명·상태 |
| 프로필 스키마 | Profile Editor, `/api/v1/meta/schemas/user/default` | 사용자 프로필, `/admin/realms/efl/users/profile` | 속성 정의와 검증 |
| 그룹 | Directory › Groups, `/api/v1/groups` | 그룹 `engineering`·`sales`·`admins` | 소속과 할당 단위 |
| 그룹 규칙 | `/api/v1/groups/rules` | (해당 기능 없음, 관리 API로 대신) | 속성 기반 자동 소속 |
| 디렉터리 연동 | AD·LDAP 에이전트, HR 원천(Workday 등) | 사용자 연동(LDAP) | 다른 명부에서 사용자 가져오기 |

**그림 1-1. 물리 구조: 사용자 정보가 들어오고 나가는 곳**

```mermaid
flowchart TB
    subgraph SRC["원천 시스템"]
        HR["HR 시스템<br/>(Workday 등)"]
        AD["사내 AD·LDAP<br/>Okta AD 에이전트"]
    end
    subgraph OKTA["Okta org (SaaS)"]
        UD[("Universal Directory<br/>사용자·그룹·프로필")]
        ADMIN["관리 콘솔·관리 API<br/>/api/v1/users"]
    end
    subgraph APPS["앱"]
        A1["SAML·OIDC 앱<br/>토큰 클레임으로 받음"]
        A2["SCIM 앱<br/>계정을 미리 만들어 둠"]
    end
    HR -->|"가져오기·원천 속성"| UD
    AD -.->|"에이전트 동기화"| UD
    ADMIN -->|"생성·수정·상태 변경"| UD
    UD -->|"로그인 때 클레임·속성"| A1
    UD -.->|"SCIM 프로비저닝"| A2
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class A1,A2 proc
    class UD store
    class ADMIN ctrl
    class HR,AD ext
```

**그림 1-2. 논리 구조: 사용자 한 명을 이루는 것**

```mermaid
flowchart LR
    USER["사용자 alice"] -->|"1:1"| PROFILE["프로필<br/>login · email · department · employeeNumber"]
    USER -->|"1:1"| STATUS["상태<br/>ACTIVE"]
    USER -->|"1:N"| CRED["자격 증명<br/>비밀번호 · 등록한 인증 요소"]
    USER -->|"N:M 소속"| GROUP["그룹 engineering"]
    SCHEMA["프로필 스키마"] -.->|"속성 정의·검증"| PROFILE
    RULE["그룹 규칙<br/>user.department == Engineering"] -.->|"자동 소속"| GROUP
    GROUP -->|"할당"| APP["앱 통합"]
    GROUP -->|"groups 클레임"| TOKEN["토큰"]
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class SCHEMA,RULE ctrl
```

## 3. 동작 흐름

### 3-1. 사용자 수명 상태

Okta 사용자는 아래 상태를 오갑니다([공식 문서](https://help.okta.com/oie/en-us/content/topics/users-groups-profiles/usgp-end-user-states.htm)). 앱 계정 비활성화는 **DEPROVISIONED**(관리 콘솔 표시 "Deactivated")에서 일어나고, SUSPENDED는 로그인만 막습니다.

**그림 1-3a. 상태 변화: 계정을 만든 뒤 처음 활성화할 때**

```mermaid
stateDiagram-v2
    state "STAGED · 생성됨" as NEW
    state "PROVISIONED · 사용자 조치 대기" as WAIT
    state "ACTIVE · 사용 가능" as ACTIVE
    [*] --> NEW: activate=false
    NEW --> WAIT: 비밀번호 없이 활성화
    NEW --> ACTIVE: 비밀번호가 있음
    WAIT --> ACTIVE: 메일에서 비밀번호 설정
```

활성화한 계정으로 로그인할 수 없을 때는 사용자 상태를 먼저 확인합니다.

| 상태 | 원인 | 다시 사용하는 방법 |
| --- | --- | --- |
| `RECOVERY` | 관리자가 재설정 요청 | 새 비밀번호 설정 |
| `PASSWORD_EXPIRED` | 비밀번호 만료 | 새 비밀번호 설정 |
| `LOCKED_OUT` | 실패 횟수 초과 | 잠금 해제 또는 대기 |
| `SUSPENDED` | 관리자가 일시 정지(`suspend`) | `unsuspend` |

**그림 1-3b. 상태 변화: 계정을 비활성화하고 삭제할 때**

```mermaid
stateDiagram-v2
    state "ACTIVE · 사용 가능" as ACTIVE
    state "DEPROVISIONED · 앱 할당 해제" as OFF
    ACTIVE --> OFF: deactivate
    OFF --> [*]: delete로 영구 삭제
```

LAB의 Keycloak에는 상태 칸이 하나로 모여 있지 않습니다. 같은 효과를 이렇게 냅니다.

| Okta 상태 | LAB(Keycloak)에서 같은 효과 | 로그인 화면 |
| --- | --- | --- |
| ACTIVE | `enabled: true`, 필수 조치 없음 | 정상 |
| PROVISIONED·PASSWORD_EXPIRED·RECOVERY | 임시 비밀번호(`temporary: true`) 또는 필수 조치 `UPDATE_PASSWORD` | 비밀번호 변경 화면 |
| LOCKED_OUT | 무차별 대입 방지(3회 실패 시 60초 잠금) | 잠겨도 "Invalid username or password." (계정 존재를 숨김) |
| SUSPENDED·DEPROVISIONED | `enabled: false` | "Account is disabled" |

### 3-2. 그룹 규칙이 소속을 정하는 순서

**그림 1-4. 동작 흐름: 속성 변경 → 그룹 규칙 → 앱 할당**

```mermaid
sequenceDiagram
    autonumber
    participant HR as HR 원천
    participant UD as Universal Directory
    participant R as 그룹 규칙 엔진
    participant G as 그룹 engineering
    participant APP as 앱 (SCIM)
    HR->>UD: dave.department = Engineering
    UD->>R: 프로필 변경 이벤트
    R->>R: user.department == "Engineering" 평가
    R->>G: dave 추가
    G->>APP: 그룹 할당 앱에 dave 프로비저닝
    Note over R,G: 규칙이 넣은 소속은 규칙이 뺀다. 수동으로 빼도 다음 평가에서 다시 들어옴
```

## 4. 기능 한눈에

| 하고 싶은 것 | Okta API | LAB 명령 |
| --- | --- | --- |
| 사용자 목록 | `GET /api/v1/users?search=profile.department eq "Engineering"` | `kc GET "/users?q=department:Engineering"` |
| 생성(활성화 안 함) | `POST /api/v1/users?activate=false` | `kc POST /users '{"enabled":false,…}'` |
| 활성화 | `POST /api/v1/users/{id}/lifecycle/activate?sendEmail=false` | `kc PUT /users/{id} '{"enabled":true}'` |
| 일시 정지·해제 | `POST …/lifecycle/suspend`, `…/unsuspend` | `enabled` 끄기·켜기 |
| 비활성화·삭제 | `POST …/lifecycle/deactivate` → `DELETE /api/v1/users/{id}` | `kc DELETE /users/{id}` |
| 잠금 해제 | `POST …/lifecycle/unlock` | `kc DELETE /attack-detection/brute-force/users/{id}` |
| 속성 추가 | `POST /api/v1/meta/schemas/user/default` | `kc PUT /users/profile` |
| 그룹 소속 | `PUT /api/v1/groups/{gid}/users/{uid}` | `kc PUT /users/{uid}/groups/{gid}` |
| 그룹 규칙 | `POST /api/v1/groups/rules` → `…/lifecycle/activate` | (없음) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　명부 속성과 그룹 할당 → 앱을 사용할 수 있는 사용자

1. **Skydive에 요청** “이 실습에서 ‘명부 속성과 그룹 할당’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 1-1. 명부와 스키마 보기’입니다.
3. **결과 확인** **앱을 사용할 수 있는 사용자**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** 퇴사자를 처리할 때 SUSPENDED와 DEPROVISIONED 중 무엇을 써야 하고, 왜 그렇습니까?

실행기 계획 · 출력 대조 8 / 실행 후 직접 확인 1 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source identity/okta/labs/env.sh
lab_up >/dev/null
T=$OKTA_LAB_RUN
D=$(kc_uid dave); [ "$D" != null ] && kc DELETE "/users/$D"   # 다시 실행할 때를 위해 정리
true
```

### LAB 1-1. 명부와 스키마 보기

```bash
kc GET "/users?briefRepresentation=false" \
  | jq -r '.[] | [.username, .attributes.department[0], .attributes.employeeNumber[0], .enabled] | @tsv'
kc GET /users/profile | jq -r '.attributes[] | [.name, (.required.roles // [] | join(",") | if . == "" then "-" else . end), (.validations // {} | keys | join(",") | if . == "" then "-" else . end)] | @tsv'
```

<!-- lab: expect -->
```text
alice	Engineering	1001	true
bob	Sales	1002	true
carol	Security	1003	true
username	-	length,up-username-not-idn-homograph,username-prohibited-characters
email	user	email,length
firstName	user	length,person-name-prohibited-characters
lastName	user	length,person-name-prohibited-characters
department	-	-
employeeNumber	-	pattern
```

`department`·`employeeNumber`는 이 LAB이 스키마에 추가한 사용자 지정 속성입니다. `employeeNumber`에는 "숫자 4자리" 형식 규칙(`pattern`)이 걸려 있습니다.

### LAB 1-2. 스키마에 속성을 추가하고 검증 규칙 확인

Okta Profile Editor에서 "Add Attribute"를 누르는 것과 같은 작업입니다. `costCenter`(비용 부서)를 추가합니다.

```bash
kc GET /users/profile \
  | jq '.attributes += [{"name":"costCenter","displayName":"비용 부서","permissions":{"view":["admin","user"],"edit":["admin"]},"validations":{"length":{"max":10}}}]' \
  > $T/profile.json
kc PUT /users/profile "$(cat $T/profile.json)" | jq -r '[.attributes[].name] | join(" ")'
```

<!-- lab: expect -->
```text
username email firstName lastName department employeeNumber costCenter
```

규칙을 어긴 사용자는 만들어지지 않습니다. 사번 5자리로 `dave`를 만들어 봅니다.

<!-- lab: expect-fail -->
```bash
kc POST /users '{"username":"dave","email":"dave@example.com","firstName":"Dave","lastName":"Choi","enabled":true,
  "attributes":{"department":["Engineering"],"employeeNumber":["12345"],"costCenter":["CC-100"]}}'
```

<!-- lab: expect -->
```text
{"field":"employeeNumber","errorMessage":"사번은 숫자 4자리","params":["employeeNumber","^[0-9]{4}$"]}
HTTP 400
```

규칙에 맞게 다시 만들고, 같은 이름으로 한 번 더 만들어 409를 확인합니다. Okta도 같은 `login`이면 `E0000001`(login: An object with this field already exists) 오류를 냅니다.

```bash
kc POST /users '{"username":"dave","email":"dave@example.com","firstName":"Dave","lastName":"Choi","enabled":true,
  "attributes":{"department":["Engineering"],"employeeNumber":["1004"],"costCenter":["CC-100"]},
  "credentials":[{"type":"password","value":"Passw0rd!","temporary":false}]}' && echo created
kc POST /users '{"username":"dave","email":"dave2@example.com","firstName":"D","lastName":"C"}' || true
```

<!-- lab: expect -->
```text
created
{"errorMessage":"User exists with same username"}
HTTP 409
```

### LAB 1-3. 그룹에 넣고 토큰에서 확인

```bash
D=$(kc_uid dave)
G=$(kc GET "/groups?search=engineering&exact=true" | jq -r '.[0].id')
kc PUT "/users/$D/groups/$G"
kc GET "/groups/$G/members" | jq -r '[.[].username] | sort | join(" ")'
oidp authorize --client web-app --user dave --out $T/l01.json >/dev/null
oidp jwt "$(token_code $T/l01.json | jq -r .id_token)" --claims preferred_username,groups,department
```

<!-- lab: expect -->
```text
alice carol dave
header: {"alg": "RS256", "typ": "JWT", "kid": "<KID>"}
preferred_username: "dave"
groups: ["engineering"]
department: "Engineering"
```

`web-app`에는 그룹 소속을 `groups` 클레임으로 내보내는 매퍼가 걸려 있습니다. Okta에서는 OIDC 앱의 **Groups claim filter**(예: `groups` 이름, 정규식 `.*`) 또는 커스텀 인증 서버의 클레임으로 같은 일을 합니다.

### LAB 1-4. 수명 상태를 로그인 화면으로 확인

임시 비밀번호(Okta의 PROVISIONED·RECOVERY처럼 "사용자 조치 대기")로 바꾸면 로그인 뒤 비밀번호 변경 화면이 나옵니다.

```bash
kc PUT "/users/$D/reset-password" '{"type":"password","value":"Passw0rd!","temporary":true}'
oidp authorize --client web-app --user dave | tail -2
```

<!-- lab: expect -->
```text
3. 비밀번호 변경 화면 (임시 비밀번호 → 사용자가 새 비밀번호를 정해야 함)
결과: 실패 (password update required)
```

비활성화(Okta의 SUSPENDED·DEPROVISIONED처럼 로그인 차단)하면 비밀번호가 맞아도 막힙니다.

```bash
kc PUT "/users/$D" '{"enabled":false}'
oidp authorize --client web-app --user dave | tail -2
kc GET "/users/$D" | jq -c '{username, enabled, requiredActions}'
```

<!-- lab: expect -->
```text
3. 로그인 폼 다시 표시: Account is disabled, contact your administrator.
결과: 실패 (Account is disabled, contact your administrator.)
{"username":"dave","enabled":false,"requiredActions":["UPDATE_PASSWORD"]}
```

다시 켜고 필수 조치를 지우면 정상 로그인됩니다.

```bash
kc PUT "/users/$D" '{"enabled":true,"requiredActions":[]}'
kc PUT "/users/$D/reset-password" '{"type":"password","value":"Passw0rd!","temporary":false}'
oidp authorize --client web-app --user dave | grep '^state'
```

<!-- lab: expect -->
```text
state 일치: 예
```

### LAB 1-5. Okta에서 같은 작업 (선택, Integrator Free org)

관리 콘솔 **Security › API › Tokens**에서 API 토큰을 만들어 넣습니다. 토큰은 만든 관리자의 권한을 그대로 갖고 30일 동안 쓰지 않으면 만료됩니다([공식 문서](https://developer.okta.com/docs/guides/create-an-api-token/main/)). Integrator Free org는 활성 사용자 10명까지라 실습 후 삭제합니다.

<!-- lab: skip reason="Okta Integrator 무료 org와 API 토큰 필요" -->
```bash
export OKTA_ORG_URL="https://integrator-1234567.okta.com" OKTA_API_TOKEN="00a…"
# 1) 스키마에 costCenter 추가
okta POST /api/v1/meta/schemas/user/default \
  '{"definitions":{"custom":{"id":"#custom","type":"object","properties":{"costCenter":{"title":"Cost center","type":"string","maxLength":10}},"required":[]}}}' \
  | jq '.definitions.custom.properties | keys'
# 2) STAGED로 생성 → 활성화(비밀번호 없음 → PROVISIONED)
U=$(okta POST "/api/v1/users?activate=false" \
  '{"profile":{"firstName":"Dave","lastName":"Choi","email":"dave@example.com","login":"dave@example.com","department":"Engineering","costCenter":"CC-100"}}' | jq -r .id)
okta GET /api/v1/users/$U | jq -r .status
okta POST "/api/v1/users/$U/lifecycle/activate?sendEmail=false" | jq -r '.activationUrl | length > 0'
okta GET /api/v1/users/$U | jq -r .status
# 3) 그룹 + 규칙(department가 Engineering이면 자동 소속)
G=$(okta POST /api/v1/groups '{"profile":{"name":"engineering","description":"개발 조직"}}' | jq -r .id)
R=$(okta POST /api/v1/groups/rules "{\"type\":\"group_rule\",\"name\":\"eng-by-dept\",
  \"conditions\":{\"expression\":{\"type\":\"urn:okta:expression:1.0\",\"value\":\"user.department==\\\"Engineering\\\"\"}},
  \"actions\":{\"assignUserToGroups\":{\"groupIds\":[\"$G\"]}}}" | jq -r .id)
okta POST /api/v1/groups/rules/$R/lifecycle/activate
sleep 10; okta GET /api/v1/groups/$G/users | jq -r '.[].profile.login'
# 4) 일시 정지 → 해제 → 비활성화 → 삭제
okta POST /api/v1/users/$U/lifecycle/suspend;   okta GET /api/v1/users/$U | jq -r .status
okta POST /api/v1/users/$U/lifecycle/unsuspend; okta GET /api/v1/users/$U | jq -r .status
okta POST /api/v1/users/$U/lifecycle/deactivate; okta GET /api/v1/users/$U | jq -r .status
okta DELETE /api/v1/users/$U
```

**출력 예시**

```text
[
  "costCenter"
]
STAGED
true
PROVISIONED
dave@example.com
SUSPENDED
PROVISIONED
DEPROVISIONED
```

일시 정지를 풀면 정지 전 상태(여기서는 PROVISIONED)로 돌아갑니다. 비활성화(DEPROVISIONED)를 거쳐야 영구 삭제할 수 있습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| Okta `login`은 기본적으로 이메일 형식, org 안에서 유일 | 로그인 식별자이자 SAML NameID·SCIM `userName` 기본값 | 사람이 바뀌어도 재사용하지 않는 값. 이름 변경은 `login` 변경으로 앱 계정이 끊기지 않는지 [06 강의](06-provisioning-scim.md)에서 확인 |
| SUSPENDED는 앱 계정을 끄지 않음 | Okta는 정지 때 프로비저닝 이벤트를 보내지 않음([SCIM 가이드](https://developer.okta.com/docs/api/openapi/okta-scim/guides/scim-20/)) | 퇴사 처리는 deactivate. 정지는 휴직·조사용 |
| 비활성화하면 앱 할당이 사라지고 비밀번호가 영구 삭제 | [사용자 상태 문서](https://help.okta.com/oie/en-us/content/topics/users-groups-profiles/usgp-end-user-states.htm) | 재활성화 후 그룹 할당이 다시 계산되는지 확인 |
| 규칙이 넣은 그룹 소속은 수동으로 뺄 수 없음 | 다음 평가에서 다시 들어옴 | 예외는 규칙 식(`user.department=="Engineering" AND NOT …`)으로 |
| 원천(HR·AD)이 있는 속성을 Okta에서 고치면 다음 가져오기에 덮어써짐 | 프로필 원천이 우선 | 원천 시스템에서 고침. 매핑의 "Apply mapping on user create and update" 확인 |
| LAB Keycloak은 상태 칸이 하나가 아님 | 제품 모델 차이 | 3-1 대응표로 효과를 비교 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 사용자 생성 400, 필드 오류 | 스키마 검증(형식·길이·필수) 위반 | `kc GET /users/profile`, Okta `GET /api/v1/meta/schemas/user/default` |
| 사용자 생성 409(LAB)·`E0000001`(Okta) | 같은 사용자 이름·`login` | `kc GET "/users?exact=true&username=dave"`, Okta `GET /api/v1/users?filter=profile.login eq "dave@example.com"` |
| 사용자가 앱 목록에서 사라짐 | DEPROVISIONED로 할당 해제, 또는 규칙 그룹에서 빠짐 | Okta `GET /api/v1/users/{id}`의 `status`, `GET /api/v1/users/{id}/groups` |
| 토큰에 `groups`가 없음 | 그룹 클레임 매퍼·필터가 없거나 정규식이 안 맞음 | LAB `kc GET /clients?clientId=web-app`의 `protocolMappers`, Okta 앱 Sign On 탭 Groups claim |
| 사용자 지정 속성이 LAB에서 저장 안 됨 | 사용자 프로필에 정의 안 된 속성(기본 정책은 관리자 보기만) | `kc GET /users/profile`의 `unmanagedAttributePolicy` |

## 확인 문제

1. 퇴사자를 처리할 때 SUSPENDED와 DEPROVISIONED 중 무엇을 써야 하고, 왜 그렇습니까?
2. LAB 1-2에서 `dave` 첫 생성이 400으로 거부된 이유는 무엇입니까? Okta에서는 어디서 같은 규칙을 정합니까?
3. 그룹 규칙으로 들어간 사용자를 관리자가 그룹에서 손으로 빼면 어떻게 됩니까?
4. LAB에서 잠긴 사용자가 "Invalid username or password."를 보는 이유는 무엇입니까?

<details>
<summary>답</summary>

1. DEPROVISIONED(deactivate)입니다. 앱 할당이 해제되고 SCIM 앱에는 `active:false`가 전달됩니다. SUSPENDED는 로그인만 막고 프로비저닝 이벤트를 보내지 않습니다.
2. `employeeNumber`가 스키마의 `pattern`(숫자 4자리)에 맞지 않았습니다. Okta는 Profile Editor(Schemas API)에서 속성 타입·길이·필수·형식을 정합니다.
3. 수동으로 뺄 수 없거나, 빠지더라도 다음 규칙 평가에서 다시 들어옵니다. 예외는 규칙 식에서 처리합니다.
4. 잠김을 따로 알려 주면 공격자가 계정 존재와 잠금 상태를 알 수 있으므로, 실패 메시지를 같게 유지합니다.

</details>
