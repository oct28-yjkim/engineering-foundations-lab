# 00. Amplitude 한눈에 — 클릭 한 번이 차트의 숫자가 되기까지

[학습 순서](../learning-path.md) · [다음: 01 이벤트 계약 →](01-event-contracts.md)

한 사람이 상품을 보고, 결제를 시작하고, 구매를 마쳤습니다. 앱에서 행동을 기록하는 함수를 세 번 불렀는데 브라우저가 서버로 보낸 요청은 한 건뿐입니다. 그럼 두 번은 기록이 빠진 걸까요?

이 실습에서 Amplitude의 브라우저용 라이브러리(SDK)는 잠시 기다렸다가 여러 행동을 한 요청에 담아 보냅니다. 기록 서버가 받은 요청을 열어 보면 상품 조회부터 구매 완료까지 세 건의 **이벤트**가 모두 들어 있습니다.

먼저 `amp reqs`로 요청을 보고, `amp events`로 그 안의 이벤트를 펼쳐 봅시다. 이벤트마다 붙은 번호는 서로 다른데 사용자 번호는 모두 같습니다. 요청 수, 행동 횟수, 사람 수를 구분해야 차트에 적힌 숫자를 읽을 수 있는 이유입니다.

[용어 사전](../glossary.md) · [공식 문서: Amplitude 시작](https://amplitude.com/docs/data/data-get-started) · [Browser SDK 2](https://amplitude.com/docs/sdks/analytics/browser/browser-sdk-2)

이 강의를 마치면:

- 브라우저의 SDK부터 Amplitude 서버, 차트까지 이벤트가 지나는 길을 그림으로 설명합니다.
- 실제 Browser SDK를 로컬에서 실행해 첫 이벤트 3개가 HTTP 요청 하나로 나가는 것을 확인합니다.
- 코스 LAB 도구(`amp_sdk`, `amp`)로 요청·이벤트·SDK 결과를 읽습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 이벤트(event) | 일기 한 줄 | `event_type`(무엇) + 시각 + 사용자 ID 또는 디바이스 ID(누가) + 속성(어떻게) |
| 이벤트 속성(event property) | 그 줄에 붙인 메모 | 한 번의 행동에 함께 기록하는 정보. 상품을 구매했다면 가격(`price=12000`)이나 상품 번호(`product_id=p-01`)가 해당합니다. |
| 사용자 속성(user property) | 사람 카드의 현재 정보 | 사용자에게 붙는 값. `plan=pro`. 나중에 바뀔 수 있음 |
| SDK | 우체통 | 앱 안에서 이벤트를 받아 모았다가 HTTP로 보내는 라이브러리 |
| 프로젝트·API 키 | 우편함 번호 | 이벤트가 들어갈 Amplitude 프로젝트. API 키로 구분 |
| 리전(region) | 우체국 위치 | US(`api2.amplitude.com`) 또는 EU(`api.eu.amplitude.com`) |
| 차트(chart) | 일기장 통계 | 이벤트를 세는 규칙. 총수·고유 사용자·퍼널·리텐션 |
| 기록 서버(LAB) | 우체통 옆 CCTV | 이 코스의 `capture_server.py`. SDK가 보낸 요청을 그대로 저장만 함 |

## 2. 구조

| 구성 요소 | 하는 일 | 어디서 보나 |
| --- | --- | --- |
| 앱 코드 | 사용자 행동이 일어난 곳에서 `track()` 호출 | 소스 코드 |
| SDK 인스턴스 | 이벤트에 ID·시각·세션을 붙이고 큐에 모아 전송 | DevTools Network, SDK 결과 코드 |
| 수집 엔드포인트 | HTTP V2(`/2/httpapi`)·Batch(`/batch`) 요청을 받음 | 응답 코드, Ingestion Debugger |
| 식별·저장(비공개) | 디바이스 ID·사용자 ID를 Amplitude ID로 묶고 저장 | User Lookup |
| 차트 | 저장된 이벤트를 정의대로 계산 | 차트 화면 |

**그림 0-1. 물리 구조: 실제 서비스와 이 코스 LAB의 배치**

```mermaid
flowchart TB
    subgraph PC["사용자 PC·휴대폰"]
        subgraph TAB["브라우저 탭 (또는 모바일 앱 프로세스)"]
            APP["앱 코드<br/>track() 호출"]
            SDK["Amplitude SDK 인스턴스<br/>큐 · 재시도"]
            CK[("쿠키 AMP_*<br/>디바이스 ID · 세션")]
        end
    end
    subgraph SAAS["Amplitude SaaS (리전 US 또는 EU, 내부 비공개)"]
        API["수집 엔드포인트<br/>api2.amplitude.com<br/>/2/httpapi"]
        STORE[("이벤트 저장소")]
        UI["차트 · User Lookup"]
    end
    subgraph LAB["이 코스 LAB (한 PC 안)"]
        HC["헤드리스 Chrome<br/>같은 SDK 2.47.2"]
        CAP["capture_server.py<br/>127.0.0.1:18091"]
        LOG[("requests.jsonl<br/>/tmp/efl-amplitude")]
    end
    APP -->|"track"| SDK
    SDK -->|"ID 읽기·쓰기"| CK
    SDK -->|"HTTPS POST 배치"| API
    API -->|"저장"| STORE
    STORE -->|"계산"| UI
    HC -->|"HTTP POST 배치"| CAP
    CAP -->|"그대로 기록"| LOG
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class APP,SDK,API,HC,CAP proc
    class CK,STORE,LOG store
    class UI ext
```

LAB은 SDK부터 HTTP 요청까지를 **실물 그대로** 봅니다. 기록 서버는 요청을 저장하고 정해 둔 상태 코드만 돌려줍니다. 중복 제거·사용자 병합·차트 계산은 하지 않으며, 그 몫은 `amp oracle`(손 계산 정답기)과 실제 테스트 프로젝트가 맡습니다.

**그림 0-2. 논리 구조: 이벤트에서 차트까지 쌓이는 개념**

```mermaid
flowchart LR
    EV["이벤트<br/>event_type · time · insert_id"] -->|"누가"| ID["디바이스 ID · 사용자 ID"]
    ID -->|"서버가 묶음"| AID["Amplitude ID<br/>(분석상 한 사람)"]
    EV -->|"30분 비활동이면 끊김"| SES["세션 session_id"]
    EV -->|"가짐"| EP["이벤트 속성"]
    AID -->|"가짐"| UP["사용자 속성"]
    AID -->|"집합으로 셈"| CH["차트 정의<br/>총수 · 고유 · 퍼널 · 리텐션"]
    EV -->|"건수로 셈"| CH
```

## 3. 동작 흐름

**그림 0-3. 동작 흐름: 버튼 클릭부터 차트 숫자까지**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant A as 앱 코드
    participant S as SDK (큐)
    participant I as 수집 엔드포인트
    participant C as 차트
    U->>A: 상품 보기 버튼
    A->>S: track("Product Viewed", {product_id})
    Note over S: 디바이스 ID·사용자 ID·세션·insert_id를 붙여 큐에 넣음
    S->>S: 1초 기다리거나 30개가 차면 배치로 묶음
    S->>I: POST /2/httpapi (이벤트 N개)
    alt 200
        I-->>S: code 200, events_ingested N
        S-->>A: track 결과 code 200
    else 429·5xx·연결 끊김
        I-->>S: 오류
        S->>I: 같은 배치 재시도 (최대 5회 시도)
    end
    Note over I,C: 서버가 사용자별로 묶어 저장<br/>차트가 정의에 따라 집계
    C-->>U: 퍼널 1→1→1
```

- **5단계의 1초·30개**가 Browser SDK 2의 기본값입니다(`flushIntervalMillis=1000`, `flushQueueSize=30`). 그래서 `track()`이 끝났다고 바로 전송된 것은 아닙니다.
- **7단계의 code 200**은 "수집 엔드포인트가 받았다"까지입니다. 차트에 보이는 것과 사용자 병합 결과는 그 뒤의 일입니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 실제 서비스 | 이 코스 LAB |
| --- | --- | --- |
| 이벤트 보내기 | `amplitude.track('Product Viewed', {...})` | `amp_sdk 'track:Product Viewed'` |
| 로그인 사용자 지정 | `amplitude.setUserId('user-a')` | `amp_sdk 'user:user-a;...'` |
| 보낸 요청 보기 | DevTools Network | `amp reqs`, `amp events` |
| SDK 결과 코드 | `track(...).promise`의 `code`·`message` | `amp steps` |
| 서버가 받은 것 | Ingestion Debugger, User Lookup | (기록 서버는 받은 그대로만 저장) |
| 차트 정답 손 계산 | 차트 화면 | `amp oracle` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　사용자 행동의 순서 → 요청 하나에 묶인 이벤트 수

1. **Skydive에 요청** “이 실습에서 ‘사용자 행동의 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 0-1. 환경 올리기’입니다.
3. **결과 확인** **요청 하나에 묶인 이벤트 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** track()을 세 번 불렀는데 HTTP 요청이 하나인 이유는?

실행기 계획 · 출력 대조 4 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

저장소 루트에서 실행합니다. 필요한 것은 bash, python3, curl, Chrome(또는 Chromium)입니다. Amplitude 계정과 API 키는 필요 없습니다.

### LAB 0-1. 환경 올리기

`lab_up`은 npm 공식 레지스트리에서 `@amplitude/analytics-browser` 2.47.2 패키지를 받아 SHA-1을 확인하고, 기록 서버를 띄웁니다.

```bash
source product-analytics/amplitude/labs/env.sh
lab_up
```

<!-- lab: expect -->
```text
준비 완료: SDK 2.47.2, 기록 서버 127.0.0.1:18091
```

### LAB 0-2. 첫 이벤트 3개

합성 사용자로 로그인한 뒤 구매 흐름 이벤트 3개를 보냅니다. `amp_sdk`는 실제 SDK를 헤드리스 Chrome에서 실행하고, 단계마다 SDK 상태와 `track` 결과를 출력합니다.

```bash
amp_sdk 'user:lab-user-a;track:Product Viewed;track:Checkout Started;track:Purchase Completed'
```

<!-- lab: expect -->
```text
 1. init                         user=- device=lab-device-a session=s1
 2. user:lab-user-a              user=lab-user-a device=lab-device-a session=s1
 3. track:Product Viewed         user=lab-user-a device=lab-device-a session=s1 -> 200 Event tracked successfully
 4. track:Checkout Started       user=lab-user-a device=lab-device-a session=s1 -> 200 Event tracked successfully
 5. track:Purchase Completed     user=lab-user-a device=lab-device-a session=s1 -> 200 Event tracked successfully
```

`track` 세 번의 결과가 모두 200입니다. 이 200은 기록 서버의 응답을 SDK가 받은 결과입니다.

### LAB 0-3. 요청은 몇 개였나

```bash
amp reqs
amp events
```

<!-- lab: expect -->
```text
#1 status=200 events=3 : Product Viewed, Checkout Started, Purchase Completed
요청 1개, 이벤트 3개(상태 200 요청의 이벤트 3개)
req | status | event_type | user_id | device_id | session | insert
#1 | 200 | Product Viewed | lab-user-a | lab-device-a | s1 | i1
#1 | 200 | Checkout Started | lab-user-a | lab-device-a | s1 | i2
#1 | 200 | Purchase Completed | lab-user-a | lab-device-a | s1 | i3
```

`track`을 세 번 불렀지만 HTTP 요청은 **하나**입니다. SDK가 1초 동안 모아 배치 하나로 보냈기 때문입니다. 세 이벤트 모두 같은 사용자 ID·디바이스 ID·세션(`s1`)을 갖고, `insert_id`는 모두 다릅니다(`i1`~`i3`).

### LAB 0-4. 요청 본문 한 건 그대로 보기

```bash
head -1 "$AMP_WORK/requests.jsonl" | python3 -c 'import json,sys; e=json.load(sys.stdin)["events"][0]; print(sorted(e)); print(e["library"])'
```

<!-- lab: expect -->
```text
['device_id', 'event_id', 'event_properties', 'event_type', 'insert_id', 'library', 'session_id', 'time', 'user_id']
amplitude-ts/2.47.2
```

`library`가 `amplitude-ts/2.47.2`입니다. `time`·`session_id`는 밀리초 epoch, `insert_id`는 UUID입니다. 다음 강의부터 이 필드들을 하나씩 다룹니다.

### LAB 0-5. (선택) 실제 테스트 프로젝트로 보내기

계정이 있으면 [웹 SDK 앱](../labs/browser/index.html)으로 같은 3개를 본인 테스트 프로젝트에 보내고 User Lookup에서 확인합니다. Amplitude Free 플랜(월 이벤트 200만 건까지 무료)이면 비용은 0원입니다. 절차는 [기본 LAB](../labs/README.md#1-실제-테스트-프로젝트로-보내기)에 있습니다.

<!-- lab: skip reason="실제 Amplitude 테스트 프로젝트와 API 키, 브라우저 화면 필요" -->
```bash
python3 -m http.server 18765 --bind 127.0.0.1 --directory product-analytics/amplitude/labs/browser
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| `track()` 반환 ≠ 전송 완료 | 기본 1초(`flushIntervalMillis`) 또는 30개(`flushQueueSize`)를 모아 보냄 | 결과는 `track(...).promise`의 `code`로 확인 |
| HTTP 200 ≠ 차트에 보임 | 수집 뒤 사용자 병합·저장·차트 계산이 따로 있음 | User Lookup → 차트 순서로 확인 |
| 서버 내부는 볼 수 없음 | SaaS 비공개(저장 구조·병합 알고리즘) | 공개 문서 규칙과 실제 프로젝트 관측으로 판단 |
| 리전이 고정 | 프로젝트마다 US 또는 EU. 다른 리전 엔드포인트로 보내면 받지 않음 | 프로젝트 설정의 리전과 `serverZone` 일치 |
| Free 플랜 한도 | 월 이벤트 200만 건, HTTP V2는 요청당 이벤트 10개·초당 요청 100개 | LAB 전송은 한 번에 10개 이하 |
| 기록 서버는 Amplitude가 아님 | 중복 제거·병합·차트 없음 | 정답은 `amp oracle`, 실제 동작은 테스트 프로젝트에서 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `FAIL: Chrome 없음` | Chrome·Chromium 미설치 | `command -v google-chrome chromium` |
| `FAIL: SDK 패키지 다운로드 실패` | registry.npmjs.org 차단 | `curl -I https://registry.npmjs.org/` |
| `FAIL: 하네스 결과 없음` | 기록 서버가 꺼짐 또는 포트 충돌 | `curl --noproxy '*' http://127.0.0.1:18091/_health` |
| 요청 0개 | 같은 페이지에서 opt-out 상태이거나 큐가 아직 안 비움 | `amp steps`에서 `code 0` 여부 |

## 확인 문제

1. `track()`을 세 번 불렀는데 HTTP 요청이 하나인 이유는?
2. SDK가 `code 200`을 받았다면 차트에도 반드시 보이나?
3. LAB의 기록 서버가 하지 않는 일 두 가지는?

<details>
<summary>답</summary>

1. SDK가 첫 이벤트 뒤 1초(`flushIntervalMillis`) 동안 모은 뒤 배치 하나로 보내기 때문입니다.
2. 아닙니다. 200은 수집 엔드포인트가 받았다는 뜻이고, 사용자 병합·저장·차트 정의(기간·필터·시간대)를 거쳐야 숫자가 나옵니다.
3. `insert_id` 중복 제거, 디바이스 ID·사용자 ID 병합, 차트 계산 중 두 가지.

</details>
