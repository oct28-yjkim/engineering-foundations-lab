# 07. Okta 장애 훈련 — 로그인에 성공했는데 앱이 열리지 않을 때

[← 06 SCIM 프로비저닝](06-provisioning-scim.md) · [학습 순서](../learning-path.md)

어제까지 잘되던 로그인이 갑자기 실패합니다. 회사 로그인 기록에는 성공으로 남는데, 앱에서는 토큰을 확인할 수 없다고 합니다. 두 기록이 동시에 맞을 수 있을까요?

예를 들어 로그인 서버가 새 키로 토큰에 서명했는데 앱이 아직 예전 공개 키만 가지고 있다면, 본인 확인이 끝나도 앱은 새 서명을 검증할 수 없습니다. 이번에는 양쪽 기록을 같은 시간대에 놓고 어디까지 성공했는지 찾습니다. 이어서 서버 시계가 어긋난 경우에도 같은 증상이 나타나는지 실습 환경에서 비교해 봅니다.

[용어 사전](../glossary.md#07-운영장애-훈련) · [공식 문서: 키 교체](https://developer.okta.com/docs/concepts/key-rotation) · [System Log와 모니터링](https://developer.okta.com/docs/concepts/monitor) · [이벤트 훅](https://developer.okta.com/docs/concepts/event-hooks/) · [요청 한도 모범 사례](https://developer.okta.com/docs/reference/rl-best-practices) · [API 토큰](https://developer.okta.com/docs/guides/create-an-api-token/main/) · [Terraform Okta 공급자](https://registry.terraform.io/providers/okta/okta/latest/docs)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- 로그인 성공·실패와 관리 작업을 이벤트 기록에서 찾고 Okta System Log 이벤트 이름과 대응합니다.
- 서명 키 교체 중 JWKS 캐시가 있는 API가 실패하는 순서를 재현하고, "모르는 kid면 다시 받기"로 복구합니다.
- 시계 오차로 생기는 만료 오류를 허용 오차로 다루고, 비밀값 교체 실수를 재현합니다.
- Okta 형식 이벤트 훅의 검증 요청·중복 이벤트·인증 실패, 요청 한도 429와 재시도를 확인합니다.

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| System Log | 출입 기록부 | Okta의 로그인과 관리 작업을 기록합니다. 90일간 보관하며 `/api/v1/logs`에서 조회하거나 내보낼 수 있습니다. |
| 이벤트 유형(eventType) | 기록 분류 | `user.session.start`, `user.authentication.auth_via_mfa`, `user.lifecycle.deactivate`, `application.user_membership.add` 등 |
| 이벤트 훅(event hook) | 기록이 생기면 알려 주는 전화 | 지정한 이벤트를 외부 HTTPS 주소로 POST. 비동기, 최소 1회 전달(중복 가능) |
| 인라인 훅(inline hook) | 처리 도중 물어보는 전화 | 토큰 발급·등록 같은 흐름 중간에 외부 서비스 응답으로 결과를 바꿈. 동기 |
| 키 교체(key rotation) | 도장 바꾸기 | 토큰 서명에 쓸 키를 바꾸는 일입니다. Okta는 통상 연 4회 교체하며 새 공개 키를 몇 주 전에 JWKS에 올립니다. 일정은 변경될 수 있습니다. |
| `kid` | 도장 번호 | 토큰 서명에 사용한 키의 식별자입니다. 앱은 JWT 헤더의 이 값과 일치하는 공개 키를 JWKS에서 찾습니다. |
| 시계 오차(clock skew) | 서로 다른 시계 | 발급 서버와 검사 서버의 시각 차이. `exp`·`nbf`·SAML `NotOnOrAfter` 판단을 틀어지게 함 |
| 요청 한도(rate limit) | 창구별 분당 처리 수 | 엔드포인트·org별 한도. 넘으면 429, 헤더 `X-Rate-Limit-Limit`·`-Remaining`·`-Reset` |
| API 토큰(SSWS) | 관리자 도장 사본 | 만든 관리자 권한을 그대로 가진 긴 수명 토큰. 30일 미사용 시 만료 |
| OAuth 서비스 앱(Okta API용) | 업무별 위임장 | `okta.users.read` 같은 범위만 가진 짧은 수명 토큰을 `private_key_jwt`로 받음. Okta 권장 |

## 2. 구조

| 구성 요소 | Okta | LAB | 장애 훈련 |
| --- | --- | --- | --- |
| 이벤트 기록 | System Log `/api/v1/logs` | Keycloak 로그인 이벤트 `/events`, 관리 이벤트 `/admin-events` | 7-1 |
| 서명 키 | 인증 서버 키(자동 교체, 커스텀 서버는 수동 모드 가능) | realm 키 공급자 `rsa-generated` + 새 공급자 | 7-2 |
| JWKS 캐시 | 앱·API의 검증 라이브러리 | 보고서 API `api-jwks.json`, `--no-refetch` 옵션 | 7-2 |
| 클라이언트 비밀값 | 앱의 Client secrets(두 개까지 활성화해 교체) | `svc-other` 비밀값 재발급 | 7-4 |
| 이벤트 훅 | `/api/v1/eventHooks`, 외부 HTTPS 수신기 | 훅 수신기 `:18083`(Okta 요청 형식) | 7-5 |
| 요청 한도 | org·엔드포인트별 버킷, Rate Limit Dashboard | SCIM 서버의 429 재현(Okta 헤더 형식) | 7-6 |

**그림 7-1. 물리 구조: 운영에서 보는 신호가 모이는 곳**

```mermaid
flowchart TB
    subgraph OKTA["Okta org"]
        LOG[("System Log<br/>90일")]
        AS["인증 서버<br/>서명 키 · JWKS"]
        HOOKS["이벤트 훅 발송기<br/>3초 제한 · 재시도 1회"]
    end
    subgraph OPS["운영 환경"]
        SIEM["SIEM·로그 저장소<br/>(장기 보관)"]
        RECV["훅 수신기<br/>HTTPS (LAB :18083)"]
        API["API·앱<br/>JWKS 캐시"]
        AUTO["자동화 스크립트·Terraform<br/>관리 API 호출"]
    end
    LOG -->|"API 폴링·로그 스트리밍"| SIEM
    HOOKS -->|"POST 이벤트"| RECV
    API -.->|"키 다시 받기"| AS
    AUTO -->|"관리 API (429 한도)"| OKTA
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class AS,HOOKS,RECV,API proc
    class LOG,SIEM store
    class AUTO ext
```

**그림 7-2. 논리 구조: 장애 유형과 진단 신호**

```mermaid
flowchart LR
    K["키 교체"] -->|"증상"| K1["401 모르는 kid"]
    C["시계 오차"] -->|"증상"| C1["발급 직후 만료·아직 유효 아님"]
    S["비밀값·인증서 교체"] -->|"증상"| S1["invalid_client · SAML 서명 오류"]
    H["이벤트 훅"] -->|"증상"| H1["중복 처리 · 순서 뒤바뀜"]
    R["요청 한도"] -->|"증상"| R1["429 · 동기화 지연"]
    K1 -.->|"확인"| JW["토큰 헤더 kid vs JWKS"]
    C1 -.->|"확인"| TM["date -u · exp/iat"]
    S1 -.->|"확인"| EV["System Log 실패 사유"]
    H1 -.->|"확인"| ID["이벤트 uuid · published"]
    R1 -.->|"확인"| HD["X-Rate-Limit-* 헤더"]
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class JW,TM,EV,ID,HD ctrl
```

## 3. 동작 흐름

### 3-1. 키 교체를 견디는 검사 로직

**그림 7-3. 동작 흐름: 새 키로 서명된 토큰이 처음 왔을 때**

```mermaid
sequenceDiagram
    autonumber
    participant AS as 인증 서버
    participant C as 클라이언트
    participant API as API (JWKS 캐시)
    Note over AS: 새 키 K2를 JWKS에 먼저 공개 (옛 키 K1도 유지)
    AS->>AS: 교체 시점부터 K2로 서명
    C->>API: 토큰 (kid=K2)
    API->>API: 캐시에 K2 없음
    alt 다시 받기 구현
        API->>AS: GET JWKS
        AS-->>API: K1, K2
        API-->>C: 200
    else 캐시만 사용
        API-->>C: 401 (모든 새 토큰 실패)
    end
    Note over AS: K1로 서명한 토큰이 모두 만료된 뒤 K1을 JWKS에서 제거
```

Okta는 새 키를 몇 주 전부터 JWKS에 올리고, 캐시는 응답의 `Cache-Control`을 따르라고 안내합니다. 키를 코드에 박아 두면 교체 날 앱이 멈춥니다([키 교체 문서](https://developer.okta.com/docs/concepts/key-rotation)).

### 3-2. 이벤트 훅 전달

**그림 7-4. 동작 흐름: 이벤트 훅 등록·검증·전달**

```mermaid
sequenceDiagram
    autonumber
    participant O as Okta
    participant R as 훅 수신기
    O->>R: GET (헤더 x-okta-verification-challenge) — 등록 때 한 번
    R-->>O: 200 {"verification": 같은 값}
    O->>R: POST 이벤트 묶음 (Authorization 헤더 = 등록한 비밀값)
    R-->>O: 200 또는 204 (3초 안에)
    alt 5xx 또는 시간 초과
        O->>R: 재시도 1회 (같은 이벤트 uuid)
    end
    R->>R: uuid로 중복 제거, published로 정렬 후 처리
```

## 4. 기능 한눈에

| 하고 싶은 것 | Okta | LAB 명령 |
| --- | --- | --- |
| 로그인 이벤트 | `GET /api/v1/logs?filter=eventType eq "user.session.start"` | `kc GET "/events?type=LOGIN"` |
| 관리 이벤트 | `GET /api/v1/logs?filter=eventType sw "user.lifecycle"` | `kc GET /admin-events` |
| 키 목록·교체 | `GET /api/v1/authorizationServers/default/credentials/keys`, `POST …/credentials/lifecycle/keyRotate` | `kc GET /keys`, `kc POST /components` |
| 비밀값 교체 | 앱 Client secrets: 새 비밀값 생성 → 배포 → 옛것 비활성화 | `kc POST /clients/{id}/client-secret` |
| 이벤트 훅 | `POST /api/v1/eventHooks` → `POST …/lifecycle/verify` | `jcurl -H "x-okta-verification-challenge: …" $HOOK/` |
| 한도 확인 | 응답 헤더 `X-Rate-Limit-*`, 관리 콘솔 Reports › Rate Limits | `scim_fault 429 2` |
| 설정을 코드로 | Terraform `okta/okta` 공급자 8.x | (선택 블록) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　로그인 성공 뒤의 처리 단계 → 앱 접근이 막힌 지점과 복구 결과

1. **Skydive에 요청** “이 실습에서 ‘로그인 성공 뒤의 처리 단계’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 7-1. 이벤트 기록에서 로그인 성공·실패·관리 작업 찾기’입니다.
3. **결과 확인** **앱 접근이 막힌 지점과 복구 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** LAB 7-2 2단계에서 새 토큰만 실패하고 옛 토큰은 통과한 이유는 무엇입니까? 3단계에서 무엇을 바꿔 복구했습니까?

실행기 계획 · 출력 대조 9 / 실행 후 직접 확인 1 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

키를 바꾸므로 깨끗한 realm으로 다시 시작합니다(약 30초).

```bash
source identity/okta/labs/env.sh
lab_down >/dev/null
rm -f "${OKTA_LAB_RUN:?}/api-jwks.json"
lab_up >/dev/null
T=$OKTA_LAB_RUN
```

### LAB 7-1. 이벤트 기록에서 로그인 성공·실패·관리 작업 찾기

```bash
oidp authorize --client web-app --user alice >/dev/null
oidp authorize --client web-app --user bob --password wrong >/dev/null
kc PUT "/users/$(kc_uid bob)" '{"firstName":"Bobby"}'
kc GET "/events?max=10" | jq -r '.[] | [.type, .clientId, .details.username, (.error // "-")] | @tsv' | sort -u
kc GET "/admin-events?max=1" | jq -r '.[] | [.operationType, .resourceType, (.resourcePath | sub("[0-9a-f-]{36}"; "<id>"))] | @tsv'
```

<!-- lab: expect -->
```text
LOGIN	web-app	alice	-
LOGIN_ERROR	web-app	bob	invalid_user_credentials
UPDATE	USER	users/<id>
```

| LAB 이벤트 | Okta System Log 이벤트 |
| --- | --- |
| `LOGIN` | `user.session.start`(결과 SUCCESS), 앱 SSO는 `user.authentication.sso` |
| `LOGIN_ERROR` `invalid_user_credentials` | `user.session.start`(결과 FAILURE, 사유 INVALID_CREDENTIALS) |
| `CODE_TO_TOKEN` | `app.oauth2.as.token.grant` 계열 |
| 관리 `UPDATE USER` | `user.account.update_profile` |

### LAB 7-2. 서명 키 교체 훈련

1단계: 지금 키로 받은 토큰 T0를 API에 보내 JWKS를 캐시하게 하고, API를 "캐시만 사용"(`--no-refetch`)으로 다시 띄웁니다.

```bash
T0=$(token_cc svc-reports reports:read)
api_call "$T0"
svc_restart api --no-refetch
kc GET /keys | jq -r '[.keys[] | select(.algorithm == "RS256")] | length | "RS256 키 \(.)개"'
```

<!-- lab: expect -->
```text
{"reports": ["2026-11 매출", "2026-11 비용"], "client": "svc-reports"} HTTP 200
RS256 키 1개
```

2단계: 인증 서버에 우선순위가 더 높은 새 키를 추가합니다(Okta의 자동 교체 시점과 같음). 새 토큰 T1은 새 `kid`로 서명됩니다.

```bash
RID=$(kc GET "" | jq -r .id)
kc POST /components "{\"name\":\"rsa-2027q1\",\"providerId\":\"rsa-generated\",\"providerType\":\"org.keycloak.keys.KeyProvider\",\"parentId\":\"$RID\",\"config\":{\"priority\":[\"200\"],\"keySize\":[\"2048\"],\"active\":[\"true\"],\"enabled\":[\"true\"],\"algorithm\":[\"RS256\"]}}"
T1=$(token_cc svc-reports reports:read)
echo "T0와 T1의 kid가 다름: $([ "$(oidp jwt "$T0" | sed -n 1p)" != "$(oidp jwt "$T1" | sed -n 1p)" ] && echo 예 || echo 아니오)"
api_call "$T1"
api_call "$T0"
```

<!-- lab: expect -->
```text
T0와 T1의 kid가 다름: 예
{"error": "invalid_token", "error_description": "모르는 kid (JWKS 캐시에 없음, 다시 받지 않음)"} HTTP 401
{"reports": ["2026-11 매출", "2026-11 비용"], "client": "svc-reports"} HTTP 200
```

새 토큰은 모두 401, 옛 토큰은 통과합니다. 교체 직후 "새로 로그인한 사용자만 API가 안 된다"는 신고가 오는 전형적인 모습입니다.

3단계: "모르는 kid면 JWKS를 한 번 다시 받기"를 켠 API로 바꿉니다.

```bash
svc_restart api
api_call "$T1"
api_call "$T0"
```

<!-- lab: expect -->
```text
{"reports": ["2026-11 매출", "2026-11 비용"], "client": "svc-reports"} HTTP 200
{"reports": ["2026-11 매출", "2026-11 비용"], "client": "svc-reports"} HTTP 200
```

4단계: 옛 키를 서명에서 빼고(검증용으로만 남김) 마지막에 완전히 제거합니다. 제거하면 옛 키로 서명된 토큰은 더 이상 검증할 수 없습니다.

```bash
P=$(kc GET "/components?type=org.keycloak.keys.KeyProvider&name=rsa-generated" | jq -c '.[0] | .config.active = ["false"]')
kc PUT "/components/$(echo "$P" | jq -r .id)" "$P"
echo "검증용(passive) 상태 JWKS: $(jcurl "$OIDC/certs" | jq '[.keys[] | select(.use == "sig")] | length')개"
api_call "$T0"
P=$(echo "$P" | jq -c '.config.enabled = ["false"]')
kc PUT "/components/$(echo "$P" | jq -r .id)" "$P"
echo "제거 후 JWKS: $(jcurl "$OIDC/certs" | jq '[.keys[] | select(.use == "sig")] | length')개"
rm -f "${OKTA_LAB_RUN:?}/api-jwks.json"
api_call "$T0"
api_call "$T1"
```

<!-- lab: expect -->
```text
검증용(passive) 상태 JWKS: 2개
{"reports": ["2026-11 매출", "2026-11 비용"], "client": "svc-reports"} HTTP 200
제거 후 JWKS: 1개
{"error": "invalid_token", "error_description": "모르는 kid (JWKS를 다시 받아도 없음)"} HTTP 401
{"reports": ["2026-11 매출", "2026-11 비용"], "client": "svc-reports"} HTTP 200
```

캐시 파일을 지우기 전에는 API가 옛 키를 여전히 가지고 있어 T0를 받아 줍니다. 그래서 캐시에는 **수명**(응답의 `Cache-Control` 또는 수 시간)을 두어야 제거된 키가 계속 살아 있지 않습니다. Okta의 org 인증 서버 키는 수동 교체가 안 되고, 커스텀 인증 서버는 `rotationMode`를 MANUAL로 바꿔 직접 교체할 수 있습니다.

### LAB 7-3. 시계 오차

토큰 수명은 300초입니다. 검사 서버 시계가 330초 빠르면 방금 받은 토큰도 만료로 보입니다.

```bash
T2=$(token_cc svc-reports reports:read)
oidp verify "$T2" --aud reports-api --clock-skew 330 | sed -E 's/exp가 [0-9]+초 지남/exp가 N초 지남/' || true
oidp verify "$T2" --aud reports-api --clock-skew 330 --leeway 60
```

<!-- lab: expect -->
```text
FAIL: 만료됨 (exp가 N초 지남, 허용 오차 0초)
OK: 서명·iss·exp, aud 통과 (kid=<KID>… JWKS 다운로드)
```

허용 오차는 증상을 가릴 뿐입니다. 원인은 NTP(chrony·systemd-timesyncd)로 고칩니다. SAML은 같은 문제로 `NotOnOrAfter` 오류가 납니다([03 강의](03-saml.md) LAB 3-3).

### LAB 7-4. 비밀값 교체 실수

`svc-other`의 비밀값을 재발급하면 옛 비밀값을 쓰는 배치가 즉시 실패합니다.

```bash
CID=$(kc GET "/clients?clientId=svc-other" | jq -r '.[0].id')
kc POST "/clients/$CID/client-secret" | jq -r '"새 비밀값 길이 \(.value | length)"'
jcurl -u svc-other:svc-other-secret -d grant_type=client_credentials "$OIDC/token" | jq -c '{error, error_description}'
kc PUT "/clients/$CID" '{"secret":"svc-other-secret"}'
echo "되돌린 뒤: $(token_cc svc-other | cut -c1-3)…"
```

<!-- lab: expect -->
```text
새 비밀값 길이 86
{"error":"unauthorized_client","error_description":"Invalid client or Invalid client credentials"}
되돌린 뒤: eyJ…
```

Okta 앱은 비밀값을 두 개까지 동시에 활성화할 수 있습니다. **새 비밀값 생성 → 모든 배포에 반영 → System Log에서 옛 비밀값 사용이 사라진 것 확인 → 옛 비밀값 비활성화·삭제** 순서로 무중단 교체합니다. SAML 서명 인증서도 같은 원리로 "새 인증서를 SP에 먼저 → Okta에서 활성화"입니다.

### LAB 7-5. 이벤트 훅: 검증·중복·인증

Okta가 훅을 등록할 때 보내는 검증 요청, 같은 이벤트의 두 번 전달, 비밀값이 틀린 요청을 차례로 보냅니다.

```bash
jcurl -H "x-okta-verification-challenge: chal-123" "$HOOK/"; echo
EV='{"eventType":"com.okta.event_hook","data":{"events":[{"uuid":"1f0c2b7e-0000-4000-8000-000000000001","eventType":"user.lifecycle.deactivate","published":"2026-12-09T07:00:00.000Z","target":[{"type":"User","alternateId":"carol@example.com"}]}]}}'
for i in 1 2; do jcurl -X POST -H "Authorization: hook-lab-secret" -H 'Content-Type: application/json' -d "$EV" -w "전달 $i: HTTP %{http_code}\n" "$HOOK/"; done
jcurl -X POST -H "Authorization: wrong" -d "$EV" -o /dev/null -w "잘못된 비밀값: HTTP %{http_code}\n" "$HOOK/"
hook_log 4
```

<!-- lab: expect -->
```text
{"verification": "chal-123"}
전달 1: HTTP 204
전달 2: HTTP 204
잘못된 비밀값: HTTP 401
GET 검증 요청 -> 200 verification 응답
이벤트 1f0c2b7e user.lifecycle.deactivate 대상=carol@example.com -> 처리
이벤트 1f0c2b7e user.lifecycle.deactivate -> 중복, 무시
POST -> 401 (Authorization 헤더 불일치)
```

Okta 이벤트 훅은 최소 1회 전달이라 같은 이벤트가 다시 올 수 있고, 순서도 보장하지 않습니다. 수신기는 `uuid`로 중복을 거르고 `published`로 정렬합니다. 3초 안에 200·204로 답하고, 무거운 처리는 큐에 넘깁니다. org당 활성 훅 25개, 24시간 40만 이벤트가 한도입니다([공식 문서](https://developer.okta.com/docs/concepts/event-hooks/)).

### LAB 7-6. 요청 한도 429와 재시도

Okta 관리 API는 한도를 넘으면 429와 `X-Rate-Limit-Reset`(UTC 초)을 줍니다. SCIM 서버가 같은 형식으로 두 번 429를 내게 하고, Okta 흉내 클라이언트가 Reset 시각까지 기다렸다 재시도하는 것을 봅니다.

```bash
scim_reset
scim_fault 429 2
jcurl -D - -o /dev/null -H "Authorization: Bearer $OKTA_LAB_SCIM_TOKEN" "$SCIM/Users" | grep -iE '^HTTP|^x-rate-limit-(limit|remaining)'
osrv okta-assign bob
scim_fault >/dev/null
```

<!-- lab: expect -->
```text
{"mode":"429","count":2}
HTTP/1.0 429 Too Many Requests
X-Rate-Limit-Limit: 10
X-Rate-Limit-Remaining: 0
  429 → X-Rate-Limit-Reset까지 3초 기다렸다 재시도 (1/3)
GET /Users?filter=userName eq "bob@example.com"&startIndex=1&count=100 -> 200  totalResults=0
POST /Users -> 201  id 발급 (앱 쪽 ID)
```

자동화 스크립트(사용자 일괄 생성, System Log 수집)는 이 헤더를 읽어 속도를 조절해야 합니다. 같은 org의 다른 자동화·관리 콘솔과 한도를 나눠 쓰므로, 한 스크립트의 폭주가 로그인과 무관한 관리 작업까지 막을 수 있습니다.

### LAB 7-7. Okta에서 System Log·한도 헤더·Terraform (선택)

<!-- lab: skip reason="Okta Integrator 무료 org와 API 토큰 필요" -->
```bash
SINCE=$(date -u -d '-1 hour' +%Y-%m-%dT%H:%M:%SZ)
okta GET "/api/v1/logs?since=$SINCE&limit=5&filter=eventType%20eq%20%22user.session.start%22" \
  | jq -r '.[] | [.published, .actor.alternateId, .outcome.result, (.outcome.reason // "-")] | @tsv'
curl -s -D - -o /dev/null -H "Authorization: SSWS $OKTA_API_TOKEN" "$OKTA_ORG_URL/api/v1/users?limit=1" | grep -i '^x-rate-limit'
okta GET /api/v1/authorizationServers/default/credentials/keys | jq -r '.[] | [.kid, .status] | @tsv'
```

**출력 예시**

```text
2026-12-09T07:01:12.345Z	alice@example.com	SUCCESS	-
2026-12-09T07:00:58.120Z	bob@example.com	FAILURE	INVALID_CREDENTIALS
x-rate-limit-limit: 600
x-rate-limit-remaining: 599
x-rate-limit-reset: 1796893260
abc123…	ACTIVE
def456…	NEXT
```

`NEXT` 키가 다음 교체 때 쓰일 키입니다. 같은 설정을 Terraform으로 관리하면 org 여러 개(개발·운영)를 같은 코드로 맞출 수 있습니다([Terraform 코스](../../../provisioning/terraform/README.md)).

<!-- lab: skip reason="Okta org와 Terraform 필요" -->
```hcl
terraform {
  required_providers {
    okta = { source = "okta/okta", version = "~> 8.0" }
  }
}
provider "okta" {
  org_name  = "integrator-1234567"
  base_url  = "okta.com"
  api_token = var.okta_api_token   # 운영은 private_key_jwt 서비스 앱 권장
}
resource "okta_group" "engineering" {
  name        = "engineering"
  description = "개발 조직"
}
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| System Log는 90일만 보관 | [공식 문서](https://developer.okta.com/docs/concepts/monitor) | SIEM으로 수집(API 폴링 또는 로그 스트리밍). 감사 기간이 더 길면 필수 |
| Okta 서명 키는 연 4회 자동 교체(일정 변경 가능) | 같은 문서 | 키를 코드에 넣지 않음. 모르는 kid면 JWKS 다시 받기 + 캐시 수명 |
| API 토큰은 만든 관리자 권한을 그대로 갖고, 30일 미사용 시 만료, 관리자 비활성화 시 함께 폐기 | [API 토큰 문서](https://developer.okta.com/docs/guides/create-an-api-token/main/) | 자동화는 OAuth 서비스 앱 + 최소 범위(`okta.users.read` 등) + `private_key_jwt` |
| 이벤트 훅 3초 제한, 재시도 1회(4xx는 재시도 안 함), 중복·순서 뒤바뀜 가능 | [이벤트 훅 문서](https://developer.okta.com/docs/concepts/event-hooks/) | 즉시 200 응답 후 큐 처리, `uuid` 중복 제거, `published` 정렬. 누락 대비 System Log로 대사 |
| 이벤트 훅·SCIM은 공개 HTTPS 주소 필요 | Okta 클라우드에서 호출 | 인증 헤더 검사, 송신 IP 제한, 터널은 실습에만 |
| 요청 한도는 org 전체가 공유 | 버킷 단위 한도 | 헤더 기반 속도 조절, 일괄 작업 분산, 경고 임계값(대시보드) |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 특정 시점부터 새 로그인만 API 401 | 키 교체 + JWKS 캐시만 사용 | `oidp jwt 토큰`의 `kid`와 `jcurl $OIDC/certs`의 kid 비교 |
| 발급 직후 토큰이 만료·SAML 만료 | 검사 서버 시계 오차 | `date -u`와 토큰 `iat` 비교, `chronyc tracking` |
| 배치가 갑자기 `invalid_client` | 비밀값 교체·만료, 앱 비활성화 | System Log `app.oauth2.as.token.grant` 실패 사유 |
| 훅이 등록 안 됨 | 검증 응답이 JSON이 아니거나 값이 다름 | `jcurl -H "x-okta-verification-challenge: x" 수신기주소` |
| 같은 이벤트가 두 번 처리됨 | 최소 1회 전달, 응답 지연으로 재시도 | 수신기 로그의 `uuid` |
| 자동화가 429로 멈춤 | 한도 초과, 다른 작업과 경합 | 응답 헤더 `x-rate-limit-*`, 관리 콘솔 Rate Limits 대시보드 |
| API 토큰이 어느 날 안 됨 | 30일 미사용 만료, 만든 관리자 비활성화·권한 변경 | Security › API › Tokens의 Last used |

## 확인 문제

1. LAB 7-2 2단계에서 새 토큰만 실패하고 옛 토큰은 통과한 이유는 무엇입니까? 3단계에서 무엇을 바꿔 복구했습니까?
2. LAB 7-2 4단계에서 캐시 파일을 지우기 전까지 제거된 키의 토큰이 통과한 것은 어떤 위험을 뜻합니까?
3. 이벤트 훅 수신기가 같은 이벤트를 두 번 받아도 안전하려면 무엇을 해야 합니까?
4. 자동화에 SSWS API 토큰 대신 OAuth 서비스 앱을 권장하는 이유 두 가지를 쓰세요.

<details>
<summary>답</summary>

1. API가 캐시한 JWKS에는 옛 키만 있어 새 `kid`를 찾지 못했고, 다시 받지 않도록 설정돼 있었습니다. 모르는 `kid`일 때 JWKS를 한 번 다시 받도록 바꿔 복구했습니다.
2. 인증 서버가 키를 폐기해도 캐시가 남아 있는 동안 그 키로 서명된(유출됐을 수 있는) 토큰을 계속 받아 준다는 뜻입니다. 캐시에 수명을 둬야 합니다.
3. 이벤트 `uuid`를 저장해 이미 처리한 것은 건너뛰고(멱등 처리), 순서는 `published`로 정렬합니다.
4. 범위로 권한을 최소화할 수 있고(관리자 권한 전체를 물려받지 않음), 토큰 수명이 짧으며 `private_key_jwt`로 비밀값을 서버에 두지 않아도 됩니다. 관리자 계정 변경·비활성화에 묶이지도 않습니다.

</details>
