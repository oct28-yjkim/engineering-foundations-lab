# 05. 품질·동의 딥다이브 — 누락과 행동 감소를 가르고, 보내면 안 될 것을 막기

[← 04 분석 정의](04-analysis-semantics.md) · [학습 순서](../learning-path.md) · [다음: 06 백필·한도 운영 →](06-backfill-operations.md)

[용어 사전](../glossary.md#품질과-동의) · [공식 문서: Observe(이벤트 검증)](https://amplitude.com/docs/data/validate-events) · [Schema 설정](https://amplitude.com/docs/data/configure-schema) · [쿠키와 동의 관리](https://amplitude.com/docs/sdks/analytics/browser/cookies-and-consent-management)

구매 이벤트가 줄었을 때 실제 구매가 줄었는지, 기록이 빠졌는지부터 구분해야 합니다. 같은 기간에 앱에서 기록한 건수와 서버가 받은 건수를 대조하고, 수집 동의를 철회하기 전에 대기 중이던 이벤트도 확인합니다.

이 강의를 마치면:

- 품질 원장(앱 호출·건너뜀·전송·수락·거부)을 만들어 누락 지점을 찾습니다.
- opt-out 전후의 이벤트가 각각 어떻게 처리되는지 실제 SDK로 확인합니다.
- 트래킹 플랜 검사로 개인정보 같은 금지 속성이 섞인 것을 찾고, 숨김·차단·삭제의 차이를 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 품질 원장 | 택배 단계별 송장 | 같은 기간에 앱 호출부터 서버 수락과 차트 집계까지 단계별 건수를 적은 표 |
| Observe | 입고 검수대 | 수신한 이벤트가 수집 규칙에 맞는지 확인하는 기능. 아예 도착하지 않은 이벤트는 확인할 수 없습니다. |
| Schema 설정 | 입고 규칙 | 플랜 밖 이벤트·속성을 표시만 할지(Mark) 막을지(Block) |
| opt-out | 수신 거부 | `setOptOut(true)` 뒤의 새 이벤트를 SDK가 버림(code 0). 상태는 식별 저장소에 남음 |
| 동의 관리 도구(CMP) | 출입 동의서 | 사용자의 동의 상태를 정해 앱에 알려 주는 도구 |
| 개인정보(PII) | 주민번호 같은 것 | 이메일·전화번호·자유 입력처럼 사람을 특정하는 값. 이벤트에 넣지 않음 |
| 숨김·차단·삭제 | 진열 내림·입고 거부·폐기 | 숨김은 화면만, 차단은 앞으로 수집 안 함, 삭제(User Privacy API)는 저장된 데이터 제거 |

## 2. 구조

| 구성 요소 | 위치 | 품질·동의에서 하는 일 |
| --- | --- | --- |
| CMP | 브라우저 | 동의 상태 결정 → 앱이 SDK `init`·`setOptOut` 호출 |
| SDK opt-out | 브라우저(식별 저장소에 저장) | 새 이벤트 버림, 세션 시작 안 함 |
| Schema 설정 | Amplitude 서버 | 플랜 밖 데이터 표시·차단 |
| Observe | Amplitude 서버 | 들어온 이벤트의 계약 위반·양 변화 표시 |
| 품질 원장 | 우리 쪽(앱 로그·LAB `amp ledger`) | 서버가 볼 수 없는 앞 단계(호출·건너뜀·전송 실패) 기록 |

**그림 5-1. 물리 구조: 동의와 품질 검사가 일어나는 곳**

```mermaid
flowchart TB
    subgraph BROWSER["사용자 브라우저"]
        CMP["동의 관리 도구<br/>(CMP)"]
        APP["앱 코드"]
        SDK["SDK<br/>optOut 검사"]
        ST[("식별 저장소<br/>optOut 상태")]
        LOG[("앱 품질 로그<br/>호출·결과 code")]
    end
    subgraph SAAS["Amplitude 서버"]
        ING["수집 엔드포인트"]
        SCH["Schema 설정<br/>Mark · Block"]
        OBS["Observe<br/>위반·양 변화"]
        EVS[("이벤트 저장소")]
    end
    CMP -->|"동의 상태"| APP
    APP -->|"setOptOut · track"| SDK
    SDK -->|"상태 저장"| ST
    APP -.->|"결과 기록"| LOG
    SDK -->|"동의된 이벤트만"| ING
    ING -->|"규칙 적용"| SCH
    SCH -->|"통과분 저장"| EVS
    EVS -.->|"검사"| OBS
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class APP,SDK,ING proc
    class ST,LOG,EVS store
    class CMP,SCH,OBS ctrl
```

Observe는 서버에 **들어온** 이벤트만 봅니다. 앱이 호출하지 않았거나, opt-out으로 버렸거나, 전송에 실패한 이벤트는 Observe가 "정상"이어도 빠져 있을 수 있습니다. 그래서 앞 단계 기록(앱 품질 로그)을 우리 쪽에 둡니다.

**그림 5-2. 논리 구조: 품질 원장의 단계와 빠지는 이유**

```mermaid
flowchart LR
    OFF["1 앱 호출"] -->|"opt-out"| SKIP["2 건너뜀 code 0"]
    OFF -->|"큐에 들어감"| ATT["3 전송"]
    ATT -->|"200"| ACC["4 수락"]
    ATT -->|"400 · 시도 초과"| REJ["5 거부·버림"]
    ACC -->|"Schema Block"| BLK["차단"]
    ACC -->|"기간·필터·병합"| VIS["6 차트에 보임"]
```

## 3. 동작 흐름

**그림 5-3. 동작 흐름: 동의 철회 순간 큐에 이벤트가 남아 있으면**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant C as CMP
    participant A as 앱 코드
    participant S as SDK
    participant I as 수집 엔드포인트
    A->>S: track(A)
    Note over S: A는 1초 대기 큐에 있음
    U->>C: 분석 동의 철회
    C->>A: 동의 상태 변경 알림
    A->>S: setOptOut(true)
    A->>S: track(B)
    S-->>A: B 결과 code 0 (건너뜀)
    S->>I: 큐에 있던 A 전송
    I-->>S: 200
```

- 8단계: opt-out은 **새 이벤트**만 막습니다. 철회 직전 이벤트까지 막아야 하면, 동의 철회 처리에서 SDK를 멈추기 전에 큐를 어떻게 할지(보내고 끝낼지, 처음부터 동의 전에는 `init`하지 않을지) 정해야 합니다.
- 동의를 받기 전에는 SDK를 `init`하지 않거나 `optOut: true`로 시작하는 것이 기본입니다.

**그림 5-4. 상태 변화: 분석 동의**

```mermaid
stateDiagram-v2
    state "동의 전" as UNKNOWN
    state "동의" as GRANTED
    state "철회" as WITHDRAWN
    [*] --> UNKNOWN
    UNKNOWN --> GRANTED: 동의 (init 또는 setOptOut false)
    UNKNOWN --> WITHDRAWN: 거부 (init 안 함)
    GRANTED --> WITHDRAWN: 철회 (setOptOut true, 큐 처리 결정)
    WITHDRAWN --> GRANTED: 재동의 (새 이벤트부터, 공백 기간 백필 안 함)
```

## 4. 기능 한눈에

| 하고 싶은 것 | 실제 서비스 | 이 코스 LAB |
| --- | --- | --- |
| 수집 중단·재개 | `setOptOut(true)`·`setOptOut(false)` | 단계 `optout:1`·`optout:0` |
| 계약 위반 보기 | Observe, Amplitude Data | `amp validate PLAN` |
| 플랜 밖 데이터 막기 | Schema 설정의 Block | (기록 서버는 막지 않음) |
| 단계별 건수 | 앱 로그 + Ingestion Debugger + 차트 | `amp ledger` |
| 금지 값 찾기 | Observe의 플랜 밖 속성 | `amp validate PLAN --strict` |
| 저장된 개인 데이터 삭제 | User Privacy API(별도 권한) | (LAB 범위 밖) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　동의 전후의 수집 조건 → 남아 있는 이벤트와 누락된 속성

1. **Skydive에 요청** “이 실습에서 ‘동의 전후의 수집 조건’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 5-1. opt-out은 새 이벤트를 code 0으로 버린다’입니다.
3. **결과 확인** **남아 있는 이벤트와 누락된 속성**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** Observe 화면에 위반이 없으면 이벤트 누락도 없다고 할 수 있나?

실행기 계획 · 출력 대조 4 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source product-analytics/amplitude/labs/env.sh
lab_up >/dev/null
amp_mode ok >/dev/null
PLAN=product-analytics/amplitude/labs/fixtures/tracking-plan.json
```

### LAB 5-1. opt-out은 새 이벤트를 code 0으로 버린다

```bash
amp_sdk 'track:A;optout:1;track:B;optout:0;track:C'
amp reqs
```

<!-- lab: expect -->
```text
 1. init                         user=- device=lab-device-a session=s1
 2. track:A                      user=- device=lab-device-a session=s1 -> 200 Event tracked successfully
 3. optout:1                     user=- device=lab-device-a session=s1
 4. track:B                      user=- device=lab-device-a session=s1 -> 0 Event skipped due to optOut config
 5. optout:0                     user=- device=lab-device-a session=s1
 6. track:C                      user=- device=lab-device-a session=s1 -> 200 Event tracked successfully
#1 status=200 events=2 : A, C
요청 1개, 이벤트 2개(상태 200 요청의 이벤트 2개)
```

B는 SDK가 `code 0`으로 건너뛰어 요청에 없습니다. 재동의(`optout:0`) 뒤 C는 정상입니다. 철회 기간의 B를 나중에 다시 보내지 않습니다.

### LAB 5-2. 철회 직전 큐에 있던 이벤트는 나간다

A를 보낸 직후(1초 대기 중) opt-out을 켭니다.

```bash
amp_sdk 'track:A;optout:1'
amp reqs
```

<!-- lab: expect -->
```text
 1. init                         user=- device=lab-device-a session=s1
 2. track:A                      user=- device=lab-device-a session=s1 -> 200 Event tracked successfully
 3. optout:1                     user=- device=lab-device-a session=s1
#1 status=200 events=1 : A
요청 1개, 이벤트 1개(상태 200 요청의 이벤트 1개)
```

A의 `track` 결과가 200이고 요청에 A가 있습니다. opt-out을 켠 **뒤에** 전송된 것입니다(SDK 2.47.2 실측). 철회 시점의 큐까지 막아야 하는 서비스라면 opt-out만으로는 부족합니다.

### LAB 5-3. 품질 원장으로 누락 지점 찾기

서버가 계속 500을 돌려주는 상황에서 사용자가 이벤트 3개를 만들고, 중간에 한 번 동의를 철회했다고 해 봅니다.

```bash
amp_mode 500 >/dev/null
amp_sdk 'track:A;optout:1;track:B;optout:0;track:C' retries=2 >/dev/null
amp ledger
amp_mode ok >/dev/null
```

<!-- lab: expect -->
```text
1. 앱이 부른 track: 3
2. SDK가 건너뜀(code 0, opt-out): 1
3. 전송한 이벤트(고유 insert_id): 2
   HTTP 요청 수(재시도 포함): 2
4. 수락된 이벤트(상태 200 요청): 0
5. 거부·버림(code 400·500): 2
6. 결과 미확정(아직 큐): 0
```

차트에는 0건이 보이지만 "사용자가 아무것도 안 했다"가 아닙니다. 앱 호출 3 → 동의 철회로 1 건너뜀 → 전송 2 → 수락 0(서버 오류로 시도 초과 후 버림)입니다. 같은 0이라도 고칠 곳이 전혀 다릅니다.

### LAB 5-4. 보내면 안 되는 값 찾기

누군가 디버깅용으로 이메일을 이벤트 속성에 넣었다고 해 봅니다(가짜 값).

```bash
amp_sdk 'user:lab-user-a;track:Product Viewed{product_id=p-01,email=canary@example.invalid}' >/dev/null
amp validate "$PLAN" --strict; echo "exit=$?"
```

<!-- lab: expect -->
```text
1. Product Viewed: 플랜에 없는 속성 email
검사 이벤트 1개, 위반 1개
exit=1
```

`--strict`는 위반이 있으면 종료 코드 1을 냅니다. 배포 전 CI에서 테스트 이벤트를 이렇게 검사하면 금지 속성이 운영으로 나가기 전에 막을 수 있습니다. 이미 수집된 뒤라면 차트에서 숨기는 것은 **화면만** 가립니다. 앞으로의 수집은 Schema Block, 저장된 값 제거는 User Privacy API(별도 권한·승인)로 처리합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| Observe는 들어온 이벤트만 봄 | 서버 쪽 검사 | 앞 단계(호출·결과 code)는 앱에서 기록 |
| opt-out은 큐에 있던 이벤트를 막지 않음 | 새 `track`만 검사(2.47.2 실측) | 동의 전 `init` 안 함, 철회 시 큐 처리 방침을 정함 |
| opt-out 상태는 식별 저장소에 저장 | 쿠키·localStorage를 지우면 사라짐 | CMP 상태를 기준으로 매 로드 시 다시 적용 |
| Schema의 Mark와 Block은 다름 | 표시만 vs 거부 | 운영 프로젝트 설정을 실험으로 바꾸지 않음 |
| 숨김 ≠ 삭제 | 숨김은 화면 설정 | 개인정보는 수집 전 차단, 삭제는 User Privacy API |
| 자동 수집(autocapture)은 버전마다 기본값이 다름 | 생략하면 페이지 뷰·세션·폼 등이 켜짐(2.x) | `autocapture` 값을 명시하고 실제 요청으로 확인 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 배포 뒤 이벤트 급감, Observe는 정상 | 앱 호출 누락·opt-out 기본값·전송 실패 | `amp ledger`로 단계별 건수 |
| 동의 철회 사용자의 이벤트가 몇 건 보임 | 철회 직전 큐에 있던 이벤트 | `amp_sdk 'track:A;optout:1'` 재현 |
| 예상 밖 속성(email 등) 수집 | 디버그 코드·자동 수집·플러그인 | `amp validate "$PLAN" --strict` |
| 같은 클릭이 두 이벤트로 | 자동 수집과 수동 `track` 동시 사용 | `amp events`에서 이름·속성 비교 |
| 재동의 뒤 공백 기간 데이터가 없음 | 정상(철회 기간은 수집 안 함) | 공백을 백필하지 않음 |

## 확인 문제

1. Observe 화면에 위반이 없으면 이벤트 누락도 없다고 할 수 있나?
2. 사용자가 동의를 철회한 직후에도 이벤트 한 건이 서버에 들어왔다. 버그인가?
3. 이메일이 들어간 이벤트를 차트에서 숨기면 문제가 해결되나?

<details>
<summary>답</summary>

1. 아닙니다. Observe는 서버에 들어온 이벤트만 검사합니다. 호출 누락·opt-out·전송 실패는 보이지 않습니다.
2. SDK 동작으로는 정상일 수 있습니다. 철회 직전 큐에 있던 이벤트는 opt-out 뒤에도 전송됩니다. 막아야 한다면 동의 처리 설계를 바꿉니다.
3. 아닙니다. 숨김은 화면만 가립니다. 수집을 막고(코드 수정·Schema Block), 저장된 값은 User Privacy API로 삭제합니다.

</details>
