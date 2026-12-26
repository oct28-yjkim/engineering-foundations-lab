# 06. SCIM — 첫 로그인 전에 앱 계정 만들기

[← 05 API 보호](05-api-access-management.md) · [학습 순서](../learning-path.md) · [다음: 07 운영·장애 훈련 →](07-operations-incidents.md)

다음 주에 합류할 동료에게 오늘 미리 업무를 배정하려고 합니다. 이름을 검색해도 앱에 동료가 보이지 않습니다. 첫 로그인 때 계정을 만드는 앱이라면 출근하기 전까지는 업무를 배정할 수 없겠죠.

여기서 필요한 기능이 **프로비저닝**입니다. 관리자가 앱 사용자를 지정했을 때 회사 명부와 앱 사이에 계정 정보를 미리 맞춰 둡니다. 그때 쓰는 약속이 **SCIM**입니다. 실습에서는 앱이 받은 요청을 시간순으로 읽으며 계정을 만들기 전에 왜 먼저 검색하는지, 사용을 해제했다가 다시 할당하면 기존 계정은 어떻게 되는지 확인합니다.

[용어 사전](../glossary.md#06-프로비저닝scim) · [공식 문서: Okta SCIM 2.0 요청 형식](https://developer.okta.com/docs/api/openapi/okta-scim/guides/scim-20/) · [SCIM 개념](https://developer.okta.com/docs/concepts/scim/) · [RFC 7644 SCIM 프로토콜](https://www.rfc-editor.org/rfc/rfc7644)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- Okta가 보내는 SCIM 요청 순서를 앱의 SCIM 서버 기록으로 확인합니다.
- 이미 있는 사용자, 프로필 변경, 그룹 푸시, 할당 해제·재할당이 각각 어떤 요청이 되는지 봅니다.
- 409 충돌, 정수 칸을 문자열로 보내는 응답 같은 SCIM 서버 쪽 실수를 재현합니다.
- 실제 Okta org에서 SCIM 앱을 연결하는 절차를 따라갑니다.

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 프로비저닝(provisioning) | 입사자에게 각 시스템 계정 만들어 주기 | 회사 명부에 맞춰 앱의 사용자 계정을 만들고, 정보를 변경하고, 사용을 중지하는 과정입니다. |
| 디프로비저닝(deprovisioning) | 퇴사자 계정 회수 | 앱 계정 비활성화. Okta는 `active:false`로 보냄 |
| SCIM | 계정 처리 공통 서식 | 사용자와 그룹 정보를 HTTP와 JSON으로 주고받는 표준입니다(RFC 7643·7644). `/scim/v2/Users`, `/Groups` 등의 경로를 씁니다. |
| SCIM 서버 | 각 시스템의 인사 담당 창구 | 앱이 제공하는 SCIM 엔드포인트. Okta가 클라이언트 |
| 할당(assignment) | 이 사람에게 이 시스템 사용 허가 | Okta에서 사용자나 그룹이 쓸 앱을 지정합니다. 프로비저닝을 켜 두면 앱에 계정도 만듭니다. |
| 그룹 푸시(push groups) | 부서 명단을 그대로 복사 | Okta 그룹을 앱의 그룹으로 만들고 구성원을 맞춤 |
| 가져오기(import) | 기존 계정 명단 받아 오기 | 앱 → Okta 방향. 기존 앱 계정과 Okta 사용자를 짝지음 |
| `externalId` | 상대 시스템의 사번 | Okta가 보내는 자기 쪽 ID. 앱은 자기 `id`를 따로 발급 |
| `userName` | 겹치지 않는 아이디 | SCIM 사용자 키. Okta는 이 값으로 먼저 찾음(기본 Okta username) |
| PatchOp | 고칠 부분만 적은 쪽지 | `{"op":"replace","value":{"active":false}}` 같은 부분 수정 |

## 2. 구조

| 구성 요소 | Okta | LAB | 하는 일 |
| --- | --- | --- | --- |
| SCIM 클라이언트 | Okta Provisioning 엔진(앱의 Provisioning 탭) | `osrv okta-assign·okta-update·okta-unassign·okta-push-group` | Okta 요청 순서대로 보냄 |
| SCIM 서버 | 앱이 제공(인터넷에서 Okta가 닿아야 함) | `servers.py scim` `:18081/scim/v2` | 앱 계정 저장 |
| 인증 | 앱 설정의 HTTP Header(Bearer)·Basic·OAuth | `Authorization: Bearer scim-lab-token` | Okta → 앱 인증 |
| 기능 스위치 | To App: Create Users, Update User Attributes, Deactivate Users, Sync Password | (항상 켬) | 어떤 요청을 보낼지 |
| 매핑 | Profile Editor의 Okta → 앱 매핑 | `servers.py`의 `okta_user_body` | Okta 속성 → SCIM 속성 |

**그림 6-1. 물리 구조: Okta 클라우드에서 앱의 SCIM 서버로**

```mermaid
flowchart TB
    subgraph OKTA["Okta org (SaaS)"]
        UD[("Universal Directory")]
        PROV["프로비저닝 엔진<br/>할당·변경 이벤트 → 작업 큐"]
    end
    subgraph NET["인터넷"]
        TLS["HTTPS<br/>Okta 송신 IP"]
    end
    subgraph APPDC["앱 운영 환경"]
        SCIMSRV["SCIM 서버<br/>/scim/v2 (LAB :18081)"]
        APPDB[("앱 계정 DB")]
    end
    UD -->|"할당·프로필 변경"| PROV
    PROV -->|"SCIM 요청 + Bearer"| TLS
    TLS -->|"HTTPS"| SCIMSRV
    SCIMSRV -->|"쓰기"| APPDB
    SCIMSRV -.->|"201·200·409 응답"| PROV
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class SCIMSRV proc
    class UD,APPDB store
    class PROV ctrl
    class TLS ext
```

SCIM은 **Okta가 앱을 부르는** 방향입니다. 앱의 SCIM 서버가 사내망에만 있으면 Okta가 닿지 못하므로, 공개 HTTPS 주소나 Okta Provisioning Agent(사내 설치형, 온프레미스 앱용)가 필요합니다.

**그림 6-2. 논리 구조: SCIM 리소스와 Okta 객체의 대응**

```mermaid
flowchart LR
    OU["Okta 사용자<br/>login · profile · status"] -->|"매핑"| SU["SCIM User<br/>userName · name · emails · active · externalId"]
    OG["Okta 그룹 (푸시 대상)"] -->|"푸시"| SG["SCIM Group<br/>displayName · members"]
    SG -->|"members[].value"| SU
    ASSIGN["앱 할당"] -.->|"생성·재활성화"| SU
    STATUS["DEPROVISIONED 또는 할당 해제"] -.->|"active=false"| SU
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class ASSIGN,STATUS ctrl
```

## 3. 동작 흐름

### 3-1. 할당 → 생성

**그림 6-3. 동작 흐름: 앱 할당 때 Okta가 보내는 요청**

```mermaid
sequenceDiagram
    autonumber
    participant O as Okta 프로비저닝
    participant S as 앱 SCIM 서버
    O->>S: GET /Users?filter=userName eq "alice@example.com"&startIndex=1&count=100
    alt totalResults 0
        S-->>O: 200 ListResponse (Resources 빈 목록)
        O->>S: POST /Users (userName, name, emails, externalId, active=true, password 자리값)
        S-->>O: 201 Created (앱 id)
    else 이미 있음, active=false
        S-->>O: 200 ListResponse (1명)
        O->>S: PATCH /Users/{id} active=true
        S-->>O: 200
    else 이미 있음, active=true
        S-->>O: 200 ListResponse (1명)
        Note over O: 새로 만들지 않고 Okta 사용자와 연결
    end
```

### 3-2. 변경·해제·그룹

| Okta에서 일어난 일 | SCIM 요청 | 앱이 할 일 |
| --- | --- | --- |
| 프로필 변경(이름 등) | `GET /Users/{id}` → `PUT /Users/{id}`(전체) | 받은 속성으로 교체. 모르는 속성은 무시 |
| 할당 해제·사용자 비활성화 | `PATCH /Users/{id}` `{"op":"replace","value":{"active":false}}` | 로그인·세션 차단. 데이터는 보존 |
| 일시 정지(SUSPENDED) | **보내지 않음** | — |
| 그룹 푸시 시작 | `GET /Groups?filter=displayName eq "…"` → 없으면 `POST /Groups`(빈 members) | 그룹 생성 |
| 구성원 변경 | `PATCH /Groups/{id}` `add`·`remove`(부분), 전체 동기화는 `replace` | 구성원 반영 |

## 4. 기능 한눈에

| 하고 싶은 것 | LAB 명령 | 앱 SCIM 서버가 받는 것 |
| --- | --- | --- |
| 할당(생성) | `osrv okta-assign alice` | GET filter → POST |
| 프로필 변경 | `osrv okta-update alice --family-name Kang` | GET → PUT |
| 그룹 푸시 | `osrv okta-push-group engineering alice carol` | GET filter → POST Groups → PATCH members |
| 해제 | `osrv okta-unassign carol` | GET → PATCH active=false |
| 서버 상태 보기 | `scim_users`, `scim_log` | — |
| 직접 호출 | `scim_req GET "/Users?startIndex=1&count=2"` | — |
| 오류 재현 | `scim_fault 429 2`, `scim_fault string-ints` | 429 응답, 문자열 정수 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　사용자 등록과 비활성화 순서 → 앱 계정의 생성 및 변경 상태

1. **Skydive에 요청** “이 실습에서 ‘사용자 등록과 비활성화 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 6-1. SCIM 서버에 직접 묻기’입니다.
3. **결과 확인** **앱 계정의 생성 및 변경 상태**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** Okta가 사용자를 만들기 전에 GET filter를 먼저 보내는 이유는 무엇이고, SCIM 서버의 filter가 틀리면 무슨 일이 생깁니까?

실행기 계획 · 출력 대조 8 / 실행 후 직접 확인 1 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source identity/okta/labs/env.sh
lab_up >/dev/null
scim_reset
scim_fault >/dev/null
```

### LAB 6-1. SCIM 서버에 직접 묻기

Okta가 연결을 처음 설정할 때 보내는 연결 시험 요청과 인증 실패를 먼저 봅니다.

```bash
jcurl -w ' HTTP %{http_code}\n' "$SCIM/Users?startIndex=1&count=2"
scim_req GET "/Users?startIndex=1&count=2"
```

<!-- lab: expect -->
```text
{"schemas": ["urn:ietf:params:scim:api:messages:2.0:Error"], "status": "401", "detail": "인증 실패"} HTTP 401
{"schemas": ["urn:ietf:params:scim:api:messages:2.0:ListResponse"], "totalResults": 0, "startIndex": 1, "itemsPerPage": 0, "Resources": []} HTTP 200
```

### LAB 6-2. 할당: 찾고 → 없으면 만들기

```bash
osrv okta-assign alice carol
scim_users
```

<!-- lab: expect -->
```text
GET /Users?filter=userName eq "alice@example.com"&startIndex=1&count=100 -> 200  totalResults=0
POST /Users -> 201  id 발급 (앱 쪽 ID)
GET /Users?filter=userName eq "carol@example.com"&startIndex=1&count=100 -> 200  totalResults=0
POST /Users -> 201  id 발급 (앱 쪽 ID)
{"userName":"alice@example.com","active":true,"familyName":"Kim","groups":[]}
{"userName":"carol@example.com","active":true,"familyName":"Park","groups":[]}
```

같은 사용자를 다시 할당하면(예: 그룹 할당과 직접 할당이 겹침) 찾기만 하고 만들지 않습니다. 앱 쪽에 같은 `userName`으로 직접 만들면 409입니다.

```bash
osrv okta-assign alice
scim_req POST /Users '{"schemas":["urn:ietf:params:scim:schemas:core:2.0:User"],"userName":"alice@example.com","active":true}'
```

<!-- lab: expect -->
```text
GET /Users?filter=userName eq "alice@example.com"&startIndex=1&count=100 -> 200  totalResults=1
  이미 있음 → 새로 만들지 않고 연결만
{"schemas": ["urn:ietf:params:scim:api:messages:2.0:Error"], "status": "409", "detail": "User already exists in the database."} HTTP 409
```

Okta 문서는 생성 때 409를 받으면 그 작업이 멈춘다고 설명합니다. 그래서 SCIM 서버의 **filter 검색이 대소문자를 무시하고 정확히 동작해야** 합니다. 검색이 사용자를 못 찾으면 Okta는 POST를 보내고, 그 POST가 409로 실패합니다.

### LAB 6-3. 프로필 변경은 전체 교체(PUT)

```bash
osrv okta-update alice --family-name Kang
scim_users | grep alice
```

<!-- lab: expect -->
```text
GET /Users?filter=userName eq "alice@example.com"&startIndex=1&count=100 -> 200  totalResults=1
GET /Users/<id> -> 200
PUT /Users/<id> -> 200  프로필 전체를 다시 보냄 (familyName=Kang)
{"userName":"alice@example.com","active":true,"familyName":"Kang","groups":[]}
```

### LAB 6-4. 그룹 푸시

```bash
osrv okta-push-group engineering alice carol
scim_users
```

<!-- lab: expect -->
```text
GET /Groups?filter=displayName eq "engineering"&startIndex=1&count=100 -> 200  totalResults=0
POST /Groups -> 201  members 빈 목록으로 생성
GET /Users?filter=userName eq "alice@example.com"&startIndex=1&count=100 -> 200  totalResults=1
GET /Users?filter=userName eq "carol@example.com"&startIndex=1&count=100 -> 200  totalResults=1
PATCH /Groups/<id> -> 200  add members 2명
{"userName":"alice@example.com","active":true,"familyName":"Kang","groups":["engineering"]}
{"userName":"carol@example.com","active":true,"familyName":"Park","groups":["engineering"]}
```

### LAB 6-5. 해제는 삭제가 아니라 비활성화, 재할당은 재활성화

```bash
osrv okta-unassign carol
scim_users | grep carol
osrv okta-assign carol
scim_users | grep carol
```

<!-- lab: expect -->
```text
GET /Users?filter=userName eq "carol@example.com"&startIndex=1&count=100 -> 200  totalResults=1
GET /Users/<id> -> 200
PATCH /Users/<id> -> 200  active:false (삭제가 아니라 비활성화)
{"userName":"carol@example.com","active":false,"familyName":"Park","groups":["engineering"]}
GET /Users?filter=userName eq "carol@example.com"&startIndex=1&count=100 -> 200  totalResults=1
PATCH /Users/<id> -> 200  active:true (있던 비활성 사용자 재활성화)
{"userName":"carol@example.com","active":true,"familyName":"Park","groups":["engineering"]}
```

carol의 앱 계정은 지워지지 않았기 때문에 재할당 때 같은 계정(같은 `id`, 같은 그룹 소속)이 되살아났습니다. 앱 데이터(작성한 문서 등)의 소유자가 유지됩니다.

### LAB 6-6. 서버 응답 실수: 정수 칸을 문자열로

SCIM 목록 응답의 `totalResults`·`startIndex`·`itemsPerPage`는 정수여야 합니다. 문자열로 보내는 서버를 흉내 냅니다.

```bash
scim_fault string-ints >/dev/null
osrv okta-assign dave
scim_fault >/dev/null
```

<!-- lab: expect -->
```text
GET /Users?filter=userName eq "dave@example.com"&startIndex=1&count=100 -> 200  totalResults="0"
  경고: totalResults가 문자열 → Okta는 정수만 받음(가져오기 실패 원인)
POST /Users -> 201  id 발급 (앱 쪽 ID)
```

Okta 문서는 이 세 칸이 문자열이면 안 된다고 명시합니다. 사람이 curl로 보면 정상 응답처럼 보여 놓치기 쉬운 실수입니다.

### LAB 6-7. 앱 SCIM 서버가 받은 요청 전체

```bash
scim_log 30
```

<!-- lab: expect -->
```text
GET /scim/v2/Users?startIndex=1&count=2 -> 401 인증 실패
GET /scim/v2/Users?startIndex=1&count=2 -> 200 totalResults=0
GET /scim/v2/Users?filter=userName eq "alice@example.com"&startIndex=1&count=100 -> 200 totalResults=0
POST /scim/v2/Users -> 201 생성
GET /scim/v2/Users?filter=userName eq "carol@example.com"&startIndex=1&count=100 -> 200 totalResults=0
POST /scim/v2/Users -> 201 생성
GET /scim/v2/Users?filter=userName eq "alice@example.com"&startIndex=1&count=100 -> 200 totalResults=1
POST /scim/v2/Users -> 409 User already exists in the database.
GET /scim/v2/Users?filter=userName eq "alice@example.com"&startIndex=1&count=100 -> 200 totalResults=1
GET /scim/v2/Users/bf182456-6243-496c-804f-9e49f6f97e5b -> 200
PUT /scim/v2/Users/bf182456-6243-496c-804f-9e49f6f97e5b -> 200 전체 교체
GET /scim/v2/Groups?filter=displayName eq "engineering"&startIndex=1&count=100 -> 200 totalResults=0
POST /scim/v2/Groups -> 201 생성
GET /scim/v2/Users?filter=userName eq "alice@example.com"&startIndex=1&count=100 -> 200 totalResults=1
GET /scim/v2/Users?filter=userName eq "carol@example.com"&startIndex=1&count=100 -> 200 totalResults=1
PATCH /scim/v2/Groups/f4d69991-d80a-4d39-868c-3fa6a4dcbce5 -> 200 members +2
GET /scim/v2/Users?filter=userName eq "carol@example.com"&startIndex=1&count=100 -> 200 totalResults=1
GET /scim/v2/Users/93457903-6e01-429a-b33a-3fc3b53c9fb2 -> 200
PATCH /scim/v2/Users/93457903-6e01-429a-b33a-3fc3b53c9fb2 -> 200 replace {"active": false}
GET /scim/v2/Users?filter=userName eq "carol@example.com"&startIndex=1&count=100 -> 200 totalResults=1
PATCH /scim/v2/Users/93457903-6e01-429a-b33a-3fc3b53c9fb2 -> 200 replace {"active": true}
GET /scim/v2/Users?filter=userName eq "dave@example.com"&startIndex=1&count=100 -> 200 (정수 칸을 문자열로 보냄)
POST /scim/v2/Users -> 201 생성
```

경로의 사용자 `id`는 앱이 발급한 값이고, Okta는 이것을 저장해 두었다가 이후 요청에 씁니다. 그래서 SCIM 서버는 `id`를 절대 바꾸면 안 됩니다.

### LAB 6-8. Okta에서 SCIM 앱 연결 (선택)

Okta가 인터넷에서 SCIM 서버에 닿아야 하므로, 로컬 SCIM 서버를 쓰려면 HTTPS 터널(cloudflared, ngrok 등)로 `:18081`을 공개합니다. 터널 주소는 시험이 끝나면 바로 닫습니다.

<!-- lab: skip reason="Okta Integrator 무료 org, 관리 콘솔 화면, 공개 HTTPS 터널 필요" -->
```bash
cloudflared tunnel --url http://127.0.0.1:18081   # 출력의 https://….trycloudflare.com 주소를 복사
```

1. 관리 콘솔 **Applications › Browse App Catalog**에서 "SCIM 2.0 Test App (Header Auth)"을 추가하거나, **Create App Integration**에서 SAML·OIDC 앱을 만든 뒤 General 탭의 **Provisioning: SCIM**을 고릅니다.
2. Provisioning 탭 › Integration: SCIM connector base URL에 `https://….trycloudflare.com/scim/v2`, Unique identifier field `userName`, 지원 동작 Push New Users·Push Profile Updates·Push Groups, Authentication Mode `HTTP Header`, 값 `scim-lab-token`.
3. **Test Connector Configuration** → 터미널에서 `scim_log`로 `GET /scim/v2/Users?startIndex=1&count=…` 요청을 확인합니다.
4. Provisioning › To App에서 Create Users·Update User Attributes·Deactivate Users를 켭니다.
5. Assignments 탭에서 사용자를 할당하고 `scim_log`를 보면 LAB 6-2와 같은 GET filter → POST가 찍힙니다. 할당을 해제하면 PATCH `active:false`가 옵니다.
6. 실패는 관리 콘솔 Dashboard › Tasks와 System Log `app.user_management.*` 이벤트에 남습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| Okta는 사용자 DELETE를 보내지 않음 | [SCIM 가이드](https://developer.okta.com/docs/api/openapi/okta-scim/guides/scim-20/): 비활성화만 | 앱이 `active:false`를 로그인 차단으로 처리. 영구 삭제는 앱 보존 정책으로 |
| 일시 정지(SUSPENDED)는 프로비저닝 이벤트 없음 | 같은 문서 | 즉시 차단이 필요하면 deactivate 또는 앱 세션 종료 |
| 사용자 변경은 PUT(전체), 활성·비활성·비밀번호는 PATCH | 새 OIN 통합 기준, 직접 만든(AIW) 통합은 항상 PUT | SCIM 서버가 PUT·PATCH 둘 다 구현 |
| 생성 409는 작업을 멈춤 | 같은 문서 | filter 검색을 정확히(대소문자 무시) 구현 |
| 목록 응답 정수 칸, 일관된 정렬, 페이지당 100 | Okta는 `startIndex`를 100씩 올리며 읽음 | 정수 타입, 안정적 정렬(생성 순 등) |
| Okta가 SCIM 서버에 닿아야 함 | 클라우드 → 앱 방향 | 공개 HTTPS + 인증, 사내 앱은 Okta Provisioning Agent |
| 프로비저닝은 Lifecycle Management 기능 | 운영 org는 Essentials 이상 또는 별도 구매([가격표](https://www.okta.com/pricing/)), Integrator Free에는 포함 | 학습은 Integrator Free + LAB |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 할당했는데 계정이 안 생김 | To App의 Create Users 꺼짐, 인증 실패(401), SCIM 서버에 닿지 않음 | Okta Tasks, `scim_log`에 요청이 왔는지 |
| 생성이 409로 멈춤 | 앱에 이미 있는데 filter 검색이 못 찾음 | `scim_req GET "/Users?filter=userName%20eq%20%22alice@example.com%22"` |
| 이름 바꿨는데 앱에 반영 안 됨 | Update User Attributes 꺼짐, 매핑 없음, PUT 미구현 | LAB 6-3 요청 로그, Profile Editor 매핑 |
| 가져오기·연결 시험 실패 | 목록 응답 정수 칸이 문자열, 페이지 처리 오류 | LAB 6-6, `scim_req GET "/Users?startIndex=1&count=2"` |
| 퇴사자가 앱에 계속 로그인 | 앱이 `active:false`를 처리 안 함, 앱 세션 유지 | `scim_users`의 active, 앱 세션 만료 정책 |
| 일시적 429·5xx | SCIM 서버 과부하 | Okta는 실패 작업을 Tasks에 남기고 재시도 가능, 서버는 `Retry-After`·한도 헤더 제공 |

## 확인 문제

1. Okta가 사용자를 만들기 전에 GET filter를 먼저 보내는 이유는 무엇이고, SCIM 서버의 filter가 틀리면 무슨 일이 생깁니까?
2. 퇴사자를 앱에서 즉시 막으려면 Okta에서 무엇을 해야 하고, 앱은 어떤 요청을 받습니까?
3. LAB 6-5에서 재할당된 carol의 그룹 소속이 유지된 이유는 무엇입니까?
4. 목록 응답의 `totalResults`가 문자열이면 왜 문제가 됩니까?

<details>
<summary>답</summary>

1. 이미 있는 계정과 연결하고 중복 생성을 피하려고 `userName`으로 먼저 찾습니다. filter가 못 찾으면 Okta는 POST를 보내고, 앱이 409를 돌려 작업이 멈춥니다.
2. 사용자를 비활성화(deactivate)하거나 앱 할당을 해제합니다. 앱은 `PATCH /Users/{id}`에 `active:false`를 받습니다. 일시 정지는 이벤트를 보내지 않습니다.
3. 해제 때 계정을 삭제하지 않고 `active:false`로만 바꿨기 때문에, 재할당 때 같은 계정이 `active:true`로 돌아왔습니다.
4. Okta는 정수로 읽어 페이지 계산(`startIndex` + 100)을 하므로 문자열이면 가져오기·연결 시험이 실패합니다. 명세상 정수 칸입니다.

</details>
