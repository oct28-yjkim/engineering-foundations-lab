# 07. 운영 딥다이브 — 숫자가 틀렸을 때의 진단 순서, 장애 훈련, SDK 소스 읽기

[← 06 백필·한도 운영](06-backfill-operations.md) · [학습 순서](../learning-path.md) · [평가·완료 확인 →](../assessment.md)

[용어 사전](../glossary.md#운영과-진단) · [공식 문서: SDK 디버깅](https://amplitude.com/docs/sdks/sdk-debugging) · [Event Explorer](https://amplitude.com/docs/analytics/charts/event-explorer) · [SDK 소스(2.47.2 고정)](https://github.com/amplitude/Amplitude-TypeScript/tree/21b55e2576a33ca7b64d0136bc83e0389a9098ad)

전환율이 떨어졌다는 신고가 들어왔습니다. 앱에서 기록한 구매가 서버에 도착했는지, 올바른 사용자에게 연결됐는지, 차트의 집계 조건에 포함됐는지 순서대로 확인합니다.

이 강의를 마치면:

- 다섯 단계 진단 순서로 사건 세 가지(중복 계측, 전송 실패, 차트 정의 차이)를 구분합니다.
- 각 사건을 재현 → 원인 증거 → 복구 → 새 실행으로 검증까지 마칩니다.
- SDK 소스에서 큐·재시도·식별이 구현된 파일을 찾아 LAB 결과와 연결합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 관측 지점 | 검문소 | 이벤트를 기록하고 전송하고 집계하는 과정에서 건수나 내용을 직접 확인할 수 있는 곳 |
| Ingestion Debugger | 입고 기록부 | 서버에 도착한 요청과 이벤트 수, 요청별 오류를 보여 주는 화면 |
| User Lookup / User Activity | 손님 한 명의 기록 | 특정 Amplitude ID로 기록된 행동을 시간순으로 볼 수 있는 화면 |
| 정답 집합(oracle) | 채점표 | 작은 입력에서 손으로 구한 사람·이벤트 집합 |
| 기준선(baseline) | 평소 체온 | 정상일 때 같은 입력의 결과 |
| 새 실행으로 검증 | 재검사 | 고친 뒤 새 ID로 다시 보내 정답과 맞는지 확인. 과거 잘못된 데이터는 그대로 남음 |

## 2. 구조

| 관측 지점 | 볼 수 있는 것 | LAB에서 대신하는 것 |
| --- | --- | --- |
| 앱 로그 | 사용자 행동·`track` 호출 수·결과 code | `amp steps`, `amp ledger` |
| DevTools Network | 요청 수·상태 코드·본문 | `amp reqs`, `amp events` |
| Ingestion Debugger | 서버가 받은 요청·이벤트, 오류 종류 | (기록 서버의 상태 코드) |
| User Lookup | 사용자별 이벤트·디바이스·속성 | `amp oracle`의 사용자 목록 |
| 차트 | 정의대로 계산한 숫자 | `amp oracle --funnel ... --window ...` |

**그림 7-1. 물리 구조: 단계별 관측 지점이 있는 곳**

```mermaid
flowchart TB
    subgraph DEV["사용자·개발자 PC"]
        APPLOG[("앱 로그<br/>호출 · 결과 code")]
        NET["DevTools Network<br/>요청 · 상태 코드"]
    end
    subgraph SAAS["Amplitude 프로젝트"]
        IDBG["Ingestion Debugger<br/>받은 요청 · 오류"]
        LOOK["User Lookup<br/>사용자별 이벤트"]
        CHART["차트<br/>정의 · 기간 · 시간대"]
    end
    subgraph LAB["이 코스 LAB"]
        LEDGER["amp steps · ledger"]
        REQ["amp reqs · events"]
        ORA["amp oracle"]
    end
    APPLOG -->|"1 호출 수"| NET
    NET -->|"2 전송"| IDBG
    IDBG -->|"3 수락"| LOOK
    LOOK -->|"4 사용자 묶음"| CHART
    LEDGER -.->|"대신 확인"| APPLOG
    REQ -.->|"대신 확인"| NET
    ORA -.->|"정답 비교"| CHART
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class NET,IDBG,LOOK proc
    class APPLOG store
    class CHART ext
    class LEDGER,REQ,ORA proc
```

**그림 7-2. 논리 구조: 진단 갈림길**

```mermaid
flowchart LR
    S["숫자가 이상함"] -->|"앱 호출 수 = 행동 수?"| Q1{"호출"}
    Q1 -->|"많음"| D1["중복 계측<br/>핸들러 두 번 · 자동+수동"]
    Q1 -->|"맞음"| Q2{"요청·결과 code"}
    Q2 -->|"0·400·500"| D2["전송 단계<br/>opt-out · 잘못된 필드 · 서버 오류"]
    Q2 -->|"200"| Q3{"User Lookup"}
    Q3 -->|"다른 사람에게"| D3["식별<br/>로그아웃 · ID 체계"]
    Q3 -->|"맞음"| D4["차트 정의<br/>순서 · 창 · 기간 · 시간대 · 필터"]
```

## 3. 동작 흐름

### 3-1. 사건 대응

**그림 7-3. 동작 흐름: 전환율 하락 신고부터 검증까지**

```mermaid
sequenceDiagram
    autonumber
    participant R as 신고자
    participant O as 담당자
    participant A as 앱·SDK 관측
    participant P as 프로젝트 화면
    R->>O: 어제부터 구매 전환율 절반
    O->>O: 같은 기간·정의로 기준선과 비교 범위 고정
    O->>A: 호출 수·요청·결과 code 확인
    alt 앞 단계에서 차이
        A-->>O: 원인 단계 확인 (중복·누락·opt-out)
    else 앞 단계 정상
        O->>P: User Lookup·차트 정의 비교
        P-->>O: 정의·식별 차이 확인
    end
    O->>O: 원인 하나만 고침 (코드·설정·임시 차트)
    O->>A: 새 실행으로 같은 입력 재전송
    A-->>O: 정답 집합과 일치
    O->>R: 원인·영향 기간·남은 잘못된 데이터 보고
```

### 3-2. SDK 소스에서 LAB 결과 찾기

| LAB에서 본 것 | 소스(2.47.2 고정) | 확인할 곳 |
| --- | --- | --- |
| ID가 처리 시점에 붙음(LAB 3-2) | [analytics-browser/src/plugins/context.ts](https://github.com/amplitude/Amplitude-TypeScript/blob/21b55e2576a33ca7b64d0136bc83e0389a9098ad/packages/analytics-browser/src/plugins/context.ts) | `execute()`에서 `this.config.userId`를 읽음 |
| 다음 턴에 처리(LAB 3-2) | [analytics-core/src/timeline.ts](https://github.com/amplitude/Amplitude-TypeScript/blob/21b55e2576a33ca7b64d0136bc83e0389a9098ad/packages/analytics-core/src/timeline.ts) | `scheduleApply(0)`의 `setTimeout` |
| 재시도·413 절반·429(LAB 2-3~2-6, 6-1) | [analytics-core/src/plugins/destination.ts](https://github.com/amplitude/Amplitude-TypeScript/blob/21b55e2576a33ca7b64d0136bc83e0389a9098ad/packages/analytics-core/src/plugins/destination.ts) | `handleResponse`, `retryTimeout = 1000`, `throttleTimeout = 30000` |
| 세션 끊김(LAB 3-3) | [analytics-core/src/session.ts](https://github.com/amplitude/Amplitude-TypeScript/blob/21b55e2576a33ca7b64d0136bc83e0389a9098ad/packages/analytics-core/src/session.ts) | `sessionTimeout` 비교 |
| `track`·`reset`·`setOptOut`(LAB 3-1, 5-1) | [analytics-browser/src/browser-client.ts](https://github.com/amplitude/Amplitude-TypeScript/blob/21b55e2576a33ca7b64d0136bc83e0389a9098ad/packages/analytics-browser/src/browser-client.ts) | `reset()`이 새 디바이스 ID를 만드는 부분 |

더 넓은 소스 지도와 모바일 SDK는 [소스 읽기](../source-reading.md)를 봅니다.

## 4. 기능 한눈에

| 진단 질문 | 실제 서비스에서 | LAB 명령 |
| --- | --- | --- |
| 행동 수 대비 호출 수 | 앱 로그 | `amp ledger`의 1번 |
| 무엇을 보냈나 | DevTools Network | `amp events` |
| 받았나 | Ingestion Debugger | `amp reqs`의 status |
| 누구로 묶였나 | User Lookup | `amp oracle` 사용자 목록 |
| 정의 차이 | 차트 설정 비교 | `amp oracle --window`·`--order`·`--tz` |
| 소스 확인 | GitHub 고정 커밋 | 위 3-2 표의 링크 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　수집 장애의 발생 구간 → 복구 뒤 이벤트 누락과 중복 여부

1. **Skydive에 요청** “이 실습에서 ‘수집 장애의 발생 구간’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 7-1. 사건 A: 상품 조회가 두 배로 보인다’입니다.
3. **결과 확인** **복구 뒤 이벤트 누락과 중복 여부**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 총수 차트는 두 배인데 퍼널은 그대로다. 어느 단계부터 확인하나?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

사건마다 **재현 → 증거 → 복구 → 새 실행 검증** 순서입니다. 정상 기준선은 [LAB 0-2](00-overview-first-event.md#lab-0-2-첫-이벤트-3개)의 `1 → 1 → 1`입니다.

```bash
source product-analytics/amplitude/labs/env.sh
lab_up >/dev/null
amp_mode ok >/dev/null
STEPS='Product Viewed>Checkout Started>Purchase Completed'
```

### LAB 7-1. 사건 A: 상품 조회가 두 배로 보인다

재현: 화면이 다시 그려질 때 핸들러가 두 번 등록돼 View를 두 번 부릅니다.

```bash
amp_sdk 'user:lab-user-a;track:Product Viewed;track:Product Viewed;track:Checkout Started;track:Purchase Completed' >/dev/null
amp ledger | head -1
amp oracle --funnel "$STEPS" | sed -n '3,5p'
```

<!-- lab: expect -->
```text
1. 앱이 부른 track: 4
총수(totals): Product Viewed=2, Checkout Started=1, Purchase Completed=1
고유 사용자(uniques): Product Viewed=1, Checkout Started=1, Purchase Completed=1
퍼널(this order, 전환 창 86400초): 1 -> 1 -> 1, 전체 전환 1/1 = 100.0%
```

증거: 사용자는 상품을 한 번 봤는데 앱 호출은 4번(View 2번)이고, 두 View의 `insert_id`가 다르므로 Amplitude 중복 제거로도 지워지지 않습니다. View 총수가 2로 부풀었고, 퍼널(고유 사용자 기준)은 그대로 `1 → 1 → 1`이라 "총수 차트만 이상"한 것이 단서입니다.

복구와 검증: 핸들러를 한 번만 등록하도록 고친 뒤 새 실행에서 정답(총수 각 1)을 확인합니다. 이미 들어온 중복 View는 지워지지 않으므로 영향 기간을 기록합니다.

```bash
amp_sdk 'user:lab-user-a;track:Product Viewed;track:Checkout Started;track:Purchase Completed' >/dev/null
amp oracle --funnel "$STEPS" | sed -n '3,5p'
```

<!-- lab: expect -->
```text
총수(totals): Product Viewed=1, Checkout Started=1, Purchase Completed=1
고유 사용자(uniques): Product Viewed=1, Checkout Started=1, Purchase Completed=1
퍼널(this order, 전환 창 86400초): 1 -> 1 -> 1, 전체 전환 1/1 = 100.0%
```

### LAB 7-2. 사건 B: 구매가 0건이 됐다

재현: 수집 쪽 장애(LAB에서는 기록 서버 500)가 시도 5회보다 길게 이어집니다.

```bash
amp_mode 500 >/dev/null
amp_sdk 'user:lab-user-a;track:Product Viewed;track:Checkout Started;track:Purchase Completed' >/dev/null
amp ledger
```

<!-- lab: expect -->
```text
1. 앱이 부른 track: 3
2. SDK가 건너뜀(code 0, opt-out): 0
3. 전송한 이벤트(고유 insert_id): 3
   HTTP 요청 수(재시도 포함): 5
4. 수락된 이벤트(상태 200 요청): 0
5. 거부·버림(code 400·500): 3
6. 결과 미확정(아직 큐): 0
```

증거: 호출 3 → 전송 3 → 수락 0 → 버림 3. 사용자 행동은 정상이고 **전송 단계**에서 사라졌습니다. 실제 서비스라면 DevTools·앱 로그의 결과 code 500 "exceeded retry count"와 Ingestion Debugger의 오류 구간이 같은 시간대에 나타납니다.

복구와 검증: 수집이 정상화되면 새 이벤트는 다시 들어옵니다. 버려진 이벤트는 SDK가 다시 보내지 않으므로, 중요한 업무 이벤트(결제 등)는 서버 원장에서 백필([06 강의](06-backfill-operations.md))할지 결정합니다.

```bash
amp_mode ok >/dev/null
amp_sdk 'user:lab-user-a;track:Product Viewed;track:Checkout Started;track:Purchase Completed' >/dev/null
amp ledger | sed -n '4,5p'
```

<!-- lab: expect -->
```text
   HTTP 요청 수(재시도 포함): 1
4. 수락된 이벤트(상태 200 요청): 3
```

### LAB 7-3. 사건 C: 두 대시보드의 전환율이 다르다

재현: 같은 데이터([퍼널 데이터](../labs/fixtures/funnel.jsonl))로 팀 A는 전환 창 10분, 팀 B는 1분을 씁니다.

```bash
F=product-analytics/amplitude/labs/fixtures/funnel.jsonl
amp oracle --input $F --funnel "$STEPS" --window 600 | sed -n 5p
amp oracle --input $F --funnel "$STEPS" --window 60 | sed -n 5p
```

<!-- lab: expect -->
```text
퍼널(this order, 전환 창 600초): 4 -> 2 -> 1, 전체 전환 1/4 = 25.0%
퍼널(this order, 전환 창 60초): 4 -> 1 -> 0, 전체 전환 0/4 = 0.0%
```

증거: 수집·식별은 같고 **정의만** 다릅니다. 이 경우 SDK나 데이터를 건드리지 않고 두 차트의 설정(순서·창·기간·시간대·필터)을 표로 나란히 놓아 하나로 맞춥니다.

### LAB 7-4. 정리

```bash
lab_down
```

<!-- lab: expect -->
```text
정리 완료: 기록 서버 종료, /tmp/efl-amplitude 삭제(남은 리소스 없음)
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 저장된 이벤트는 고칠 수 없음 | 수집 데이터는 수정·삭제 불가(개인정보 삭제 API 제외) | 영향 기간을 기록하고 차트에 주석, 필요하면 새 이벤트 이름 |
| Ingestion Debugger는 요청 단위 | 이벤트 하나의 상세는 User Lookup | 요청 수와 이벤트 수를 다른 분모로 기록 |
| 서버 내부 상태는 안 보임 | SaaS 비공개 | 앞 단계 기록과 공개 문서 규칙으로 좁힘 |
| SDK 소스와 SaaS 동작은 다름 | 소스는 클라이언트까지만 | 서버 동작(병합·중복 제거)은 테스트 프로젝트로 확인 |
| 운영 프로젝트에서 재현 금지 | 데이터 오염은 되돌릴 수 없음 | 별도 테스트 프로젝트·합성 ID·작은 입력 |
| 한 번에 원인 하나만 바꿈 | 여러 개를 바꾸면 무엇이 고쳤는지 모름 | 바꾼 것과 검증 결과를 사건 기록에 남김 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 총수만 늘고 고유 사용자는 그대로 | 중복 계측(핸들러 두 번, 자동+수동) | `amp ledger`, `amp events`의 `insert` 열 |
| 특정 시간대 이벤트 0 | 수집 장애·잘못된 키·리전 불일치 | `amp reqs`의 status, 결과 code |
| 공용 기기 사용자 기록이 섞임 | 로그아웃에서 `reset()` 누락 | [LAB 3-1](03-identity-sessions.md#lab-3-1-사용자-id만-비우면-다음-사람이-a로-세어진다) |
| 같은 데이터, 다른 전환율 | 차트 정의 차이 | `amp oracle --window`·`--order`·`--tz` |
| 배포 뒤 이름이 다른 이벤트 등장 | 계약 위반 | `amp validate` ([01 강의](01-event-contracts.md)) |

## 확인 문제

1. 총수 차트는 두 배인데 퍼널은 그대로다. 어느 단계부터 확인하나?
2. 결과 code 500 "exceeded retry count"가 몇 시간 동안 보였다. 장애가 끝나면 그 이벤트들은 다시 들어오나?
3. 두 대시보드의 숫자가 다를 때 SDK 코드를 먼저 고치면 안 되는 이유는?

<details>
<summary>답</summary>

1. 앱 호출 수부터 확인합니다. 같은 행동에 `insert_id`가 다른 이벤트가 두 개면 중복 계측입니다.
2. 아닙니다. SDK는 시도 횟수를 넘긴 이벤트를 버립니다. 필요하면 서버 원장에서 백필합니다.
3. 수집·식별이 같고 정의만 다를 수 있기 때문입니다. 정의를 먼저 비교하고, 원인이 확인된 단계만 고칩니다.

</details>
