# 02. SDK 전송 딥다이브 — 큐, 배치, 플러시, 재시도

[← 01 이벤트 계약](01-event-contracts.md) · [학습 순서](../learning-path.md) · [다음: 03 사용자 식별·세션 →](03-identity-sessions.md)

[용어 사전](../glossary.md#sdk-전송) · [공식 문서: Browser SDK 2 설정](https://amplitude.com/docs/sdks/analytics/browser/browser-sdk-2/reference#configuration-options) · [HTTP V2 API](https://amplitude.com/docs/apis/analytics/http-v2)

`track()`을 세 번 호출해도 브라우저에서는 전송 요청이 한 번만 보일 수 있습니다. SDK가 이벤트를 잠시 모았다가 한 요청에 담아 보내기 때문입니다. 전송이 실패하면 같은 묶음을 어떻게 다시 보내는지도 확인합니다.

이 강의를 마치면:

- `flushQueueSize`·`flushIntervalMillis`·`flushMaxRetries`가 요청 수와 결과를 어떻게 바꾸는지 실제 SDK로 확인합니다.
- 500·429·413·400·연결 끊김에서 SDK가 각각 어떻게 반응하는지 요청 기록으로 비교합니다.
- 재시도가 **같은 `insert_id`** 로 나가는 것을 보고, 중복 제거가 왜 그 ID에 기대는지 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 타임라인·플러그인 | 우체국 분류 라인 | SDK가 이벤트에 ID를 붙이고 속성을 보완한 뒤 전송하기까지 거치는 처리 단계 |
| 큐(queue) | 우편 자루 | 보내기 전 이벤트가 기다리는 메모리 목록. 기본 설정에서는 미전송분을 `localStorage`에도 저장합니다. |
| 배치(batch) | 자루 하나 | HTTP 요청 한 번에 보내는 이벤트 묶음. `flushQueueSize`의 기본값은 30개입니다. |
| `flushIntervalMillis` | 자루 마감 시간 | 첫 이벤트가 큐에 들어온 뒤 전송까지 기다리는 시간(기본 1,000ms) |
| 플러시(flush) | 지금 바로 발송 | `amplitude.flush()`. 기다리지 않고 큐를 비워 보냄 |
| `flushMaxRetries` | 재배달 횟수 | 이벤트 하나당 전송 **시도** 최대 횟수(기본 5). 넘으면 버림 |
| `keepalive` | 퇴근 후에도 배달 | 기본 `fetch` 전송은 `keepalive`라 페이지를 떠나도 요청이 이어질 수 있음 |
| 결과 코드 | 배달 영수증 | `track().promise`의 `code`. 200 성공, 0 opt-out으로 건너뜀, 400 거부, 500 재시도 초과 |

## 2. 구조

| 구성 요소 | 하는 일 | 관련 설정 |
| --- | --- | --- |
| before 플러그인(Context) | `user_id`·`device_id`·`session_id`·`insert_id`·`time`·`library`를 붙임 | `deviceId`, `sessionTimeout` |
| 미전송 저장소 | 큐의 이벤트를 새로고침 뒤에도 보내려고 저장 | `storageProvider`(기본 `localStorage`) |
| destination 플러그인 | 큐·배치·재시도·응답 해석 | `flushQueueSize`, `flushIntervalMillis`, `flushMaxRetries` |
| 전송기(transport) | HTTP 요청 | `transport`: `fetch`(기본)·`xhr`·`beacon`, `serverZone`, `serverUrl`, `useBatch` |

**그림 2-1. 물리 구조: 브라우저 탭 안의 SDK와 전송 경로**

```mermaid
flowchart TB
    subgraph TAB["브라우저 탭 (자바스크립트 스레드 하나)"]
        APP["앱 코드<br/>track()"]
        TL["타임라인<br/>before → enrichment → destination"]
        Q["메모리 큐"]
        LS[("localStorage<br/>미전송 이벤트")]
        TR["fetch keepalive<br/>또는 xhr·beacon"]
    end
    subgraph US["Amplitude US"]
        EP1["api2.amplitude.com<br/>/2/httpapi · /batch"]
    end
    subgraph EU["Amplitude EU"]
        EP2["api.eu.amplitude.com<br/>/2/httpapi · /batch"]
    end
    APP -->|"이벤트"| TL
    TL -->|"넣기"| Q
    Q -.->|"사본 저장"| LS
    Q -->|"1초 또는 30개"| TR
    TR -->|"HTTPS POST (serverZone=US)"| EP1
    TR -.->|"serverZone=EU일 때"| EP2
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class APP,TL,TR proc
    class Q,LS store
    class EP1,EP2 ext
```

LAB 하네스는 `identityStorage: 'none'`과 기본 저장소를 쓰고, `serverUrl`을 `http://127.0.0.1:18091/2/httpapi`로 바꿔 같은 SDK가 기록 서버로 보내게 합니다.

**그림 2-2. 논리 구조: 이벤트 한 건이 SDK 안에서 얻는 것**

```mermaid
flowchart LR
    T["track(이름, 속성, 옵션)"] -->|"before"| CTX["user_id · device_id<br/>session_id · insert_id · time"]
    CTX -->|"enrichment"| ENR["추가 속성<br/>(플러그인이 있을 때)"]
    ENR -->|"destination"| BATCH["배치<br/>최대 flushQueueSize개"]
    BATCH -->|"응답 해석"| RES["결과 code<br/>200 · 0 · 400 · 500"]
    BATCH -.->|"실패 시 같은 배치"| BATCH
```

## 3. 동작 흐름

### 3-1. 정상 전송과 재시도

**그림 2-3. 동작 흐름: 첫 요청이 500이면**

```mermaid
sequenceDiagram
    autonumber
    participant A as 앱 코드
    participant S as SDK destination
    participant I as 수집 엔드포인트
    A->>S: track(A), track(B)
    Note over S: 첫 이벤트 뒤 1초 대기
    S->>I: POST [A(i1), B(i2)] 시도 1
    I-->>S: 500
    S->>I: POST [A(i1), B(i2)] 시도 2 (같은 insert_id)
    I-->>S: 200 events_ingested 2
    S-->>A: A·B 결과 code 200
```

- 4~5단계의 재시도는 **같은 배치·같은 `insert_id`** 입니다. 서버가 첫 요청을 실제로 저장하고 응답만 잃었더라도 Amplitude는 같은 `insert_id`(+같은 디바이스 ID)를 7일 동안 한 번만 남깁니다.
- 앱 코드가 실패를 보고 `track()`을 **다시 부르면** 새 `insert_id`가 생겨 중복 제거가 되지 않습니다.

### 3-2. 응답 코드별 SDK 반응

| 응답 | SDK 반응(2.47.2 실측 + [destination.ts](https://github.com/amplitude/Amplitude-TypeScript/blob/21b55e2576a33ca7b64d0136bc83e0389a9098ad/packages/analytics-core/src/plugins/destination.ts)) | 최종 결과 code |
| --- | --- | --- |
| 200 | 성공 처리 | 200 |
| 500·연결 끊김 | 같은 배치를 다시 보냄. 대기 = 시도 횟수 × 1초 | 성공하면 200, 시도 5회를 다 쓰면 500 "exceeded retry count" |
| 429 | 일일 한도 초과 대상은 버리고, `throttled_events`는 30초 뒤, 나머지는 바로 다시 보냄 | 위와 같음 |
| 413 | `flushQueueSize`를 **절반으로 줄여** 다시 보냄. 이벤트 1개짜리도 413이면 포기 | 413 또는 시도 초과 500 |
| 400 | `missing_field`·잘못된 API 키면 전부 포기. 이벤트별 오류면 **그 이벤트만** 버리고 나머지는 다시 보냄 | 400 |

**그림 2-4. 상태 변화: SDK 안 이벤트 한 건의 수명**

```mermaid
stateDiagram-v2
    state "플러그인 처리" as PIPE
    state "큐 대기" as QUEUED
    state "전송 중" as SENDING
    state "성공" as DONE
    state "버림" as DROPPED
    [*] --> PIPE: track()
    PIPE --> DROPPED: opt-out (code 0)
    PIPE --> QUEUED: ID·시각 붙임
    QUEUED --> SENDING: 1초 경과·30개·flush()
    SENDING --> DONE: 200
    SENDING --> QUEUED: 5xx·429·413·끊김 (시도 횟수 남음)
    SENDING --> DROPPED: 400(잘못된 이벤트) 또는 시도 5회 초과
    DONE --> [*]
    DROPPED --> [*]
```

## 4. 기능 한눈에

| 하고 싶은 것 | 설정·API | LAB 쿼리 |
| --- | --- | --- |
| 배치 크기 바꾸기 | `flushQueueSize`(기본 30) | `qs=2` |
| 기다리는 시간 바꾸기 | `flushIntervalMillis`(기본 1000) | `iv=600000` |
| 지금 바로 보내기 | `amplitude.flush()` | 단계 `flush` |
| 재시도 횟수 | `flushMaxRetries`(기본 5) | `retries=3` |
| EU로 보내기 | `serverZone: 'EU'` | (LAB은 `serverUrl` 고정) |
| Batch API 쓰기 | `useBatch: true` → `/batch` | `batch=1` |
| 응답 결과 보기 | `await amplitude.track(...).promise` | `amp steps` |
| 서버 응답 바꾸기(LAB) | — | `amp_mode 500-once` 등 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　버퍼 크기와 전송 시점 → 기록 건수와 실제 요청 수

1. **Skydive에 요청** “이 실습에서 ‘버퍼 크기와 전송 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 2-1. 배치 크기가 요청 수를 정한다’입니다.
3. **결과 확인** **기록 건수와 실제 요청 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** track() 5번, flushQueueSize=2면 요청은 몇 개인가?

실행기 계획 · 출력 대조 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source product-analytics/amplitude/labs/env.sh
lab_up >/dev/null
amp_mode ok
```

<!-- lab: expect -->
```text
응답 모드: ok
```

### LAB 2-1. 배치 크기가 요청 수를 정한다

이벤트 5개를 `flushQueueSize=2`로 보냅니다.

```bash
amp_sdk 'track:A;track:B;track:C;track:D;track:E' qs=2 >/dev/null
amp reqs
```

<!-- lab: expect -->
```text
#1 status=200 events=2 : A, B
#2 status=200 events=2 : C, D
#3 status=200 events=1 : E
요청 3개, 이벤트 5개(상태 200 요청의 이벤트 5개)
```

같은 5개를 기본값(30)으로 보내면 요청 1개입니다. 모바일·느린 망에서는 요청 수가 곧 배터리·전송 비용입니다.

### LAB 2-2. 기다리는 동안은 아무것도 나가지 않는다 — flush()

`flushIntervalMillis`를 10분으로 늘리고, A 뒤에만 `flush`를 부릅니다.

```bash
amp_sdk 'track:A;flush;track:B' iv=600000
amp reqs
```

<!-- lab: expect -->
```text
 1. init                         user=- device=lab-device-a session=s1
 2. track:A                      user=- device=lab-device-a session=s1 -> 200 success
 3. flush                        user=- device=lab-device-a session=s1
 4. track:B                      user=- device=lab-device-a session=s1
#1 status=200 events=1 : A
요청 1개, 이벤트 1개(상태 200 요청의 이벤트 1개)
```

A는 `flush()` 덕분에 바로 나갔고, B는 10분 마감을 기다리는 중이라 요청이 없습니다(결과 코드도 아직 없음). 그 사이 탭을 닫으면 B는 `localStorage`에 남았다가 **다음 방문 때** 전송됩니다. 기본 저장소를 끄면(`storageProvider` 메모리) 그대로 사라집니다.

### LAB 2-3. 재시도는 같은 insert_id로 나간다

기록 서버가 첫 요청에만 500을 돌려주게 합니다.

```bash
amp_mode 500-once
amp_sdk 'track:A;track:B' >/dev/null
amp events
```

<!-- lab: expect -->
```text
응답 모드: 500-once
req | status | event_type | user_id | device_id | session | insert
#1 | 500 | A | - | lab-device-a | s1 | i1
#1 | 500 | B | - | lab-device-a | s1 | i2
#2 | 200 | A | - | lab-device-a | s1 | i1
#2 | 200 | B | - | lab-device-a | s1 | i2
```

요청 #1(500)과 #2(200)에 같은 `i1`·`i2`가 들어 있습니다. #1이 실은 서버에 저장되고 응답만 잃었다고 가정해 두 요청을 모두 세면(`--all-requests`) 4건, `insert_id`로 중복을 지우면(`--dedup`, Amplitude가 하는 일) 2건입니다.

```bash
amp oracle --all-requests | head -1
amp oracle --all-requests --dedup | head -1
```

<!-- lab: expect -->
```text
이벤트 4개
이벤트 2개 (insert_id 중복 2개 제거)
```

### LAB 2-4. 끝까지 실패하면 버린다

서버가 계속 500이면 SDK는 시도 5번 뒤 이벤트를 버리고 500을 돌려줍니다.

```bash
amp_mode 500
amp_sdk 'track:A'
amp reqs
amp_mode ok
```

<!-- lab: expect -->
```text
응답 모드: 500
 1. init                         user=- device=lab-device-a session=s1
 2. track:A                      user=- device=lab-device-a session=s1 -> 500 Event rejected due to exceeded retry count
#1 status=500 events=1 : A
#2 status=500 events=1 : A
#3 status=500 events=1 : A
#4 status=500 events=1 : A
#5 status=500 events=1 : A
요청 5개, 이벤트 5개(상태 200 요청의 이벤트 0개)
응답 모드: ok
```

5번은 "재시도 5번"이 아니라 **시도 5번**입니다(`retries=3`이면 요청 3개). 버린 이벤트는 SDK가 다시 보내지 않습니다. 앱이 이 500을 받아 무엇을 할지(사용자에게는 아무것도 하지 않음, 로그만 남김)를 정해 둡니다.

### LAB 2-5. 413은 배치를 반으로 나눈다

기록 서버를 "이벤트 2개 이상인 요청은 413"으로 바꿉니다.

```bash
amp_mode 413
amp_sdk 'track:A;track:B;track:C;track:D' >/dev/null
amp reqs
amp_mode ok
```

<!-- lab: expect -->
```text
응답 모드: 413
#1 status=413 events=4 : A, B, C, D
#2 status=413 events=4 : A, B, C, D
#3 status=413 events=4 : A, B, C, D
#4 status=413 events=4 : A, B, C, D
#5 status=413 events=2 : A, B
#6 status=413 events=2 : C, D
요청 6개, 이벤트 20개(상태 200 요청의 이벤트 0개)
응답 모드: ok
```

413을 받을 때마다 SDK는 `flushQueueSize`를 절반으로 줄입니다(30 → 15 → 7.5 → 3.75 …). 처음 몇 번은 줄어든 크기도 4보다 커서 4개짜리가 그대로 나가고, 4보다 작아진 뒤 2개씩 나뉩니다. 시도 횟수는 이벤트마다 계속 세므로 5번째 시도에서 끝나 결과는 500입니다. 실제 한도는 요청당 1MB·이벤트 2,000개(Free 플랜 10개)입니다.

### LAB 2-6. 400은 잘못된 이벤트를 버린다

```bash
amp_mode 400
amp_sdk 'track:A;track:B'
amp reqs
amp_mode ok
```

<!-- lab: expect -->
```text
응답 모드: 400
 1. init                         user=- device=lab-device-a session=s1
 2. track:A                      user=- device=lab-device-a session=s1 -> 400 Request missing required field
 3. track:B                      user=- device=lab-device-a session=s1 -> 400 Request missing required field
#1 status=400 events=2 : A, B
요청 1개, 이벤트 2개(상태 200 요청의 이벤트 0개)
응답 모드: ok
```

LAB 서버는 `missing_field`가 든 400을 돌려주므로 SDK가 배치 전체를 포기했습니다. 실제 서버가 이벤트별 오류(`events_with_invalid_fields` 등)를 돌려주면 그 이벤트만 버리고 나머지는 다시 보냅니다. 버려진 이벤트는 몇 번 보내도 결과가 같으므로 원인(필수 필드, 5자 미만 ID, `"null"` 같은 금지 값)을 고칩니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 기본 시도 5회 뒤 버림 | `flushMaxRetries=5` | 장애가 길면 이벤트 유실. 서버 측 중요 이벤트는 서버에서 보냄 |
| 앱의 재호출은 중복을 만듦 | `track()`마다 새 `insert_id` | 실패해도 `track()`을 다시 부르지 않음. 재전송은 SDK에 맡김 |
| `insert_id` 중복 제거는 7일 | HTTP V2 계약(같은 `insert_id`+`device_id`) | 7일 지난 재전송은 새 이벤트로 셈 |
| 디바이스·사용자당 초당 30이벤트(30초 평균) | HTTP V2 한도. 넘으면 429 | 한 사용자에게 이벤트를 몰아 보내지 않음 |
| Free 플랜은 요청당 10이벤트 | 플랜 한도 | Free 프로젝트에 직접 보낼 때 `flushQueueSize` ≤ 10 |
| 메모리 저장소면 새로고침 시 미전송분 유실 | 큐가 탭 메모리에만 있음 | 기본 `localStorage` 유지, 또는 중요 지점에서 `flush()` |
| `keepalive` 요청은 64KB 한도 | 브라우저 제약 | 페이지 이탈 직전에는 작은 배치만 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 마지막 클릭 이벤트만 자주 빠짐 | 1초 대기 중 페이지 이동, 메모리 저장소 | `amp_sdk 'track:A;flush;track:B' iv=600000` 재현, DevTools Network |
| 같은 이벤트가 두 개씩 | 앱이 실패 후 `track()` 재호출(새 `insert_id`) | `amp events`의 `insert` 열이 다른지 |
| 결과 code 500 "exceeded retry count" | 서버 5xx·429·망 단절이 시도 횟수 이상 지속 | `amp reqs`의 상태 코드 열 |
| 결과 code 400 | 필수 필드 없음·ID 5자 미만·금지 값·잘못된 API 키 | 요청 본문의 `user_id`·`device_id` 길이, 프로젝트 키 |
| 요청 수가 너무 많음 | `flushQueueSize`가 작음 | `amp reqs`의 `events=` 값 |

## 확인 문제

1. `track()` 5번, `flushQueueSize=2`면 요청은 몇 개인가?
2. 첫 요청이 500이고 두 번째가 200이면, Amplitude에 이벤트가 두 번 저장되나?
3. `flushMaxRetries=5`는 요청을 최대 몇 번 보내나?
4. 400 응답에서 SDK가 잘못된 이벤트를 다시 보내지 않는 이유는?

<details>
<summary>답</summary>

1. 3개(2 + 2 + 1).
2. 아닙니다. 재시도는 같은 `insert_id`로 나가고, Amplitude는 같은 `insert_id`와 디바이스 ID를 7일 동안 한 번만 남깁니다.
3. 5번입니다. 재시도 횟수가 아니라 시도 횟수입니다.
4. 요청 내용이 잘못됐다는 뜻이라 같은 요청을 다시 보내도 결과가 같기 때문입니다.

</details>
