# 03. 사용자 식별·세션 딥다이브 — 디바이스 ID, 사용자 ID, Amplitude ID

[← 02 SDK 전송](02-sdk-delivery.md) · [학습 순서](../learning-path.md) · [다음: 04 분석 정의 →](04-analysis-semantics.md)

[용어 사전](../glossary.md#사용자-식별) · [공식 문서: Amplitude ID 배정 규칙](https://amplitude.com/docs/data/sources/amplitude-id-assignment) · [고유 사용자 추적](https://amplitude.com/docs/data/sources/instrument-track-unique-users) · [세션](https://amplitude.com/docs/data/sources/instrument-track-sessions)

공용 기기에서 로그아웃한 뒤의 행동이 직전 사용자에게 기록될 수 있습니다. 사용자 ID만 지웠을 때와 `reset()`으로 기기 식별자까지 바꿨을 때 Amplitude가 누구의 행동으로 집계하는지 비교합니다.

이 강의를 마치면:

- 익명 → 로그인 → 로그아웃 → 다른 사람 순서에서 각 이벤트가 누구로 세어지는지 예측하고 확인합니다.
- `setUserId(undefined)`와 `reset()`의 차이를 실제 SDK 요청으로 비교합니다.
- 식별 정보가 **전송 시점이 아니라 SDK 처리 시점**에 붙는다는 것과, 세션이 30분 비활동으로 끊기는 것을 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 디바이스 ID(device_id) | 출입 카드 번호 | 브라우저를 구분하기 위해 만든 값. 기본적으로 `AMP_*` 쿠키에 저장되며 쿠키를 지우면 달라질 수 있습니다. |
| 사용자 ID(user_id) | 직원 번호 | 로그인한 사람을 구분하도록 앱에서 `setUserId()`로 지정하는 내부 ID |
| Amplitude ID | 분석상 한 사람 | 서버가 기기와 사용자 정보를 바탕으로 같은 사람의 행동을 묶을 때 쓰는 ID |
| 병합(merge) | 같은 사람으로 합치기 | 익명으로 쓰던 기기에서 로그인하면 이전 익명 이벤트가 그 사용자로 합쳐짐 |
| 마지막 사용자 귀속 | 마지막 출입자에게 기록 | 사용자 ID가 한 번 나온 기기의 이후 익명 이벤트는 마지막 사용자 것으로 셈 |
| `reset()` | 카드 반납·새 카드 | 사용자 ID 해제 + **새 디바이스 ID**. 세션은 새로 시작하지 않음 |
| 세션(session) | 한 번 방문 | 웹 기본은 **30분** 비활동이면 끊김. `session_id`는 세션 시작 시각(ms) |

## 2. 구조

| 구성 요소 | 위치 | 하는 일 |
| --- | --- | --- |
| 식별 저장소 | 브라우저 쿠키 `AMP_*`(기본), `localStorage`·`sessionStorage`·메모리 선택 | 디바이스 ID·사용자 ID·세션 ID·마지막 이벤트 시각 보관 |
| Context 플러그인 | SDK 타임라인 before 단계 | 이벤트에 현재 ID와 세션을 붙임 |
| ID 배정(비공개) | Amplitude 서버 | 디바이스 ID·사용자 ID → Amplitude ID, 병합 |
| User Lookup | Amplitude 화면 | 한 Amplitude ID의 이벤트·속성·연결된 디바이스 확인 |

**그림 3-1. 물리 구조: 식별 정보가 저장되는 곳**

```mermaid
flowchart TB
    subgraph BROWSER["사용자 브라우저"]
        SDK["SDK Context 플러그인<br/>이벤트에 ID 붙이기"]
        CK[("쿠키 AMP_키앞자리<br/>deviceId · userId · sessionId · lastEventTime")]
    end
    subgraph SAAS["Amplitude 서버 (비공개)"]
        ING["수집 엔드포인트"]
        MAP[("ID 대응표<br/>device_id · user_id → Amplitude ID")]
        LOOK["User Lookup"]
    end
    SDK -->|"읽기·쓰기"| CK
    SDK -->|"이벤트(user_id, device_id)"| ING
    ING -->|"배정·병합"| MAP
    MAP -->|"조회"| LOOK
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class SDK,ING proc
    class CK,MAP store
    class LOOK ext
```

**그림 3-2. 논리 구조: ID 세 종류의 관계**

```mermaid
flowchart LR
    D1["디바이스 ID<br/>노트북 브라우저"] -->|"로그인 전 익명 이벤트"| AID["Amplitude ID 6<br/>(user-a)"]
    D2["디바이스 ID<br/>휴대폰 앱"] -->|"같은 user_id"| AID
    U1["사용자 ID user-a"] -->|"우선 기준"| AID
    U2["사용자 ID user-b"] -->|"다른 사람"| AID2["Amplitude ID 7<br/>(user-b)"]
    D1 -.->|"user-b가 같은 노트북에서 로그인"| AID2
```

사용자 ID끼리는 병합되지 않습니다. 같은 사람이 이메일을 사용자 ID로 쓰다가 내부 번호로 바꾸면 **다른 사람 두 명**이 됩니다.

## 3. 동작 흐름

### 3-1. 로그인과 로그아웃

**그림 3-3. 동작 흐름: 같은 노트북을 A와 B가 차례로 쓸 때**

```mermaid
sequenceDiagram
    autonumber
    participant A as 앱 코드
    participant S as SDK
    participant I as Amplitude 서버
    Note over S: device_id = dev-a, user_id 없음
    A->>S: track(View) 익명
    A->>S: setUserId("user-a") 로그인
    A->>S: track(Checkout)
    I->>I: dev-a의 익명 View를 user-a로 병합
    alt 잘못된 로그아웃
        A->>S: setUserId(undefined)
        A->>S: track(View) — 실제로는 B
        I->>I: dev-a의 마지막 사용자 user-a에게 귀속
    else 올바른 로그아웃
        A->>S: reset()
        Note over S: user_id 해제, device_id 새 UUID
        A->>S: track(View) — B
        I->>I: 새 디바이스의 익명 사용자로 셈
    end
```

### 3-2. 세션

**그림 3-4. 상태 변화: 웹 세션**

```mermaid
stateDiagram-v2
    state "세션 없음" as NONE
    state "세션 진행" as ACTIVE
    [*] --> NONE
    NONE --> ACTIVE: 첫 이벤트 (session_id = 그 시각)
    ACTIVE --> ACTIVE: 30분 안에 다음 이벤트 (lastEventTime 갱신)
    ACTIVE --> ACTIVE: reset() (세션 유지)
    ACTIVE --> NONE: 마지막 이벤트 뒤 sessionTimeout 경과
```

## 4. 기능 한눈에

| 하고 싶은 것 | API | LAB 단계 |
| --- | --- | --- |
| 로그인 | `setUserId('user-a')` | `user:user-a` |
| 사용자 ID만 비우기(잘못된 로그아웃) | `setUserId(undefined)` | `user:` |
| 로그아웃 | `reset()` | `reset` |
| 현재 ID 읽기 | `getUserId()`, `getDeviceId()`, `getSessionId()` | `amp steps`의 `user=`·`device=`·`session=` |
| 세션 길이 | `sessionTimeout`(기본 1,800,000ms) | `st=1000` |
| 식별 저장 위치 | `identityStorage`: `cookie`(기본)·`localStorage`·`sessionStorage`·`none` | (LAB은 `none`) |
| 서버 귀속 계산(LAB) | — | `amp oracle`(Amplitude 규칙), `amp oracle --naive`(병합 없음) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　로그인 시점과 사용자 식별자 → 사용자 수와 세션 경계

1. **Skydive에 요청** “이 실습에서 ‘로그인 시점과 사용자 식별자’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 3-1. 사용자 ID만 비우면 다음 사람이 A로 세어진다’입니다.
3. **결과 확인** **사용자 수와 세션 경계**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** A가 로그인했다가 setUserId(undefined)만 하고 떠난 뒤 B가 같은 브라우저로 상품을 보면, 그 이벤트는 누구 것으로 세나?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source product-analytics/amplitude/labs/env.sh
lab_up >/dev/null
amp_mode ok >/dev/null
```

### LAB 3-1. 사용자 ID만 비우면 다음 사람이 A로 세어진다

익명 View → A 로그인 → Checkout → 사용자 ID만 비움 → (B의) View → `reset()` → (C의) View 순서입니다.

```bash
amp_sdk 'track:Product Viewed;user:lab-user-a;track:Checkout Started;user:;track:Product Viewed;reset;track:Product Viewed'
amp events --fields event_type,user_id,device_id
```

<!-- lab: expect -->
```text
 1. init                         user=- device=lab-device-a session=s1
 2. track:Product Viewed         user=- device=lab-device-a session=s1 -> 200 Event tracked successfully
 3. user:lab-user-a              user=lab-user-a device=lab-device-a session=s1
 4. track:Checkout Started       user=lab-user-a device=lab-device-a session=s1 -> 200 Event tracked successfully
 5. user:                        user=- device=lab-device-a session=s1
 6. track:Product Viewed         user=- device=lab-device-a session=s1 -> 200 Event tracked successfully
 7. reset                        user=- device=27a18e50-26e session=s1
 8. track:Product Viewed         user=- device=27a18e50-26e session=s1 -> 200 Event tracked successfully
req | status | event_type | user_id | device_id
#1 | 200 | Product Viewed | - | lab-device-a
#1 | 200 | Checkout Started | lab-user-a | lab-device-a
#1 | 200 | Product Viewed | - | lab-device-a
#1 | 200 | Product Viewed | - | 27a18e50-26ef-437f-803e-32a1411a8472
```

요청에는 사용자 ID가 Checkout 하나에만 있습니다. 서버가 이것을 누구로 세는지 Amplitude 규칙대로 계산합니다.

```bash
amp oracle
amp oracle --naive | sed -n 2p
```

<!-- lab: expect -->
```text
이벤트 4개
사용자 2명: device:27a18e50-26ef-437f-803e-32a1411a8472, lab-user-a
총수(totals): Product Viewed=3, Checkout Started=1
고유 사용자(uniques): Product Viewed=2, Checkout Started=1
사용자 3명: device:27a18e50-26ef-437f-803e-32a1411a8472, device:lab-device-a, lab-user-a
```

- Amplitude 규칙: 사용자 2명. 첫 익명 View(로그인 전)는 병합으로, 세 번째 View(사용자 ID만 비운 뒤)는 마지막 사용자 귀속으로 **둘 다 `lab-user-a`** 입니다. 실제로 B가 본 상품이 A의 기록이 됩니다.
- `reset()` 뒤의 View만 새 디바이스 ID라 다른 사람으로 셉니다.
- `--naive`(병합 없이 ID 그대로)는 3명입니다. 원본 이벤트를 직접 셀 때 Amplitude 차트와 숫자가 다른 이유입니다.

### LAB 3-2. ID는 전송 시점이 아니라 SDK 처리 시점에 붙는다

같은 단계를 **간격 없이**(`gap=0`, 같은 자바스크립트 턴에서 연달아) 실행합니다.

```bash
amp_sdk 'track:Product Viewed;user:lab-user-a;track:Checkout Started;user:;track:Product Viewed;reset;track:Product Viewed' gap=0 >/dev/null
amp events --fields event_type,user_id,device_id
```

<!-- lab: expect -->
```text
req | status | event_type | user_id | device_id
#1 | 200 | Product Viewed | - | 7e5c1dc4-5baf-4d31-8eef-8abcf0012f97
#1 | 200 | Checkout Started | - | 7e5c1dc4-5baf-4d31-8eef-8abcf0012f97
#1 | 200 | Product Viewed | - | 7e5c1dc4-5baf-4d31-8eef-8abcf0012f97
#1 | 200 | Product Viewed | - | 7e5c1dc4-5baf-4d31-8eef-8abcf0012f97
```

네 이벤트 모두 사용자 ID가 없고 `reset()` 뒤의 새 디바이스 ID를 갖습니다. SDK는 `track()` 호출 순간이 아니라 **타임라인이 다음 턴에 before 플러그인([context.ts](https://github.com/amplitude/Amplitude-TypeScript/blob/21b55e2576a33ca7b64d0136bc83e0389a9098ad/packages/analytics-browser/src/plugins/context.ts)의 `execute`)을 실행할 때** 그 순간의 `config.userId`·`config.deviceId`를 붙이기 때문입니다. 실제 앱에서 "구매 이벤트 → 바로 `reset()`" 같은 코드를 쓰면 구매가 로그아웃 뒤의 새 익명 사용자 것이 될 수 있습니다. `track(...).promise`를 기다린 뒤 `reset()`하거나, 이벤트 옵션에 `user_id`를 직접 넣습니다.

### LAB 3-3. 세션은 비활동 시간으로 끊긴다

`sessionTimeout`을 1초로 줄이고 0.5초, 2초 간격으로 이벤트를 보냅니다(헤드리스 Chrome의 가상 시간이라 실제로는 기다리지 않습니다).

```bash
amp_sdk 'track:A;wait:500;track:B;wait:2000;track:C;reset;track:D' st=1000 >/dev/null
amp events --fields event_type,device_id,session
```

<!-- lab: expect -->
```text
req | status | event_type | device_id | session
#1 | 200 | A | lab-device-a | s1
#1 | 200 | B | lab-device-a | s1
#2 | 200 | C | lab-device-a | s2
#2 | 200 | D | 8585d955-48bb-47e2-b5f3-5d3b30a66c68 | s2
```

B는 1초 안이라 같은 세션 `s1`, C는 2초를 쉬어 새 세션 `s2`입니다. `reset()`은 디바이스 ID를 바꾸지만 세션은 그대로(`s2`) 둡니다.

### LAB 3-4. 재시도해도 이벤트 시각은 그대로다

첫 요청을 500으로 실패시키고 두 요청의 `time`을 비교합니다.

```bash
amp_mode 500-once >/dev/null
amp_sdk 'track:A' >/dev/null
python3 - "$AMP_WORK/requests.jsonl" <<'PY'
import json, sys
reqs = [json.loads(l) for l in open(sys.argv[1])]
print("요청", len(reqs), "개, time 값 종류:", len({r["events"][0]["time"] for r in reqs}), "개")
PY
amp_mode ok >/dev/null
```

<!-- lab: expect -->
```text
요청 2 개, time 값 종류: 1 개
```

`time`은 `track()` 시각(이벤트 시각)이고, 서버가 받은 시각(`server_upload_time`)은 따로 기록됩니다. 오프라인으로 몇 시간 쌓였다 보내면 차트는 **이벤트 시각** 날짜에 넣으므로 이미 본 어제 숫자가 나중에 바뀔 수 있습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 사용자 ID만 비우면 마지막 사용자 귀속 | Amplitude ID 배정 규칙 | 로그아웃에서 `reset()` 호출 |
| 사용자 ID끼리는 병합 불가 | 사용자 ID가 최우선 기준 | 사용자 ID 체계를 처음부터 하나로(이메일 대신 내부 ID) |
| 사용자 ID·디바이스 ID 5자 이상 | 짧으면 서버가 지움 | `min_id_length`(HTTP) 대신 충분히 긴 ID |
| `"null"`·`"0"`·`"-1"`·`"anonymous"` 금지 | 서버가 400 | 익명은 사용자 ID를 아예 보내지 않음 |
| ID는 SDK 처리 시점에 붙음 | 타임라인이 비동기 | 식별 변경 전 `await track(...).promise` 또는 이벤트 옵션에 ID 명시 |
| 병합 후 사용자 속성 덮어쓰기 가능 | 서버 병합 규칙(예: 시작 버전, 첫 UTM) | 첫 유입 정보는 이벤트 속성으로도 기록 |
| 병합된 사용자 매핑은 차트에만 적용 | 원본 내보내기(Redshift 등)에는 미적용 | 원본으로 직접 셀 때 숫자 차이(문서상 DAU 평균 약 5%)를 감안 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 공용 PC에서 A의 기록에 다른 사람 행동이 섞임 | 로그아웃에서 사용자 ID만 비움 | `amp events --fields event_type,user_id,device_id` |
| 구매 이벤트가 익명 사용자로 잡힘 | `track()` 직후 같은 턴에 `reset()` | `amp_sdk '...' gap=0` 재현 |
| 고유 사용자가 갑자기 늘어남 | 쿠키 삭제·`identityStorage` 변경으로 디바이스 ID 재생성 | `amp steps`의 `device=` 변화 |
| 원본 데이터와 차트의 사용자 수가 다름 | 병합 규칙 적용 여부 차이 | `amp oracle`과 `amp oracle --naive` 비교 |
| 세션 수가 너무 많음 | `sessionTimeout`이 짧거나 탭마다 다른 저장소 | `amp events --fields event_type,session` |

## 확인 문제

1. A가 로그인했다가 `setUserId(undefined)`만 하고 떠난 뒤 B가 같은 브라우저로 상품을 보면, 그 이벤트는 누구 것으로 세나?
2. `reset()`이 바꾸는 것과 바꾸지 않는 것은?
3. 구매 직후 같은 함수 안에서 `reset()`을 부르면 어떤 일이 생길 수 있나?
4. 오프라인에서 어제 쌓인 이벤트가 오늘 전송되면 차트의 어느 날짜에 들어가나?

<details>
<summary>답</summary>

1. A입니다. 사용자 ID가 한 번 나온 디바이스의 이후 익명 이벤트는 마지막 사용자에게 귀속됩니다.
2. 사용자 ID를 비우고 새 디바이스 ID를 만듭니다. 세션은 새로 시작하지 않습니다. 과거 데이터나 병합도 되돌리지 않습니다.
3. SDK가 구매 이벤트를 처리하기 전에 식별이 바뀌어, 구매가 새 익명 디바이스의 이벤트로 나갈 수 있습니다.
4. 이벤트 시각(`time`)의 날짜, 즉 어제입니다. 그래서 지난 날짜 숫자가 나중에 바뀔 수 있습니다.

</details>
