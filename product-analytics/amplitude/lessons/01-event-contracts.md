# 01. 이벤트 계약 딥다이브 — 클릭보다 먼저 정하는 이름·속성·분모

[← 00 한눈에](00-overview-first-event.md) · [학습 순서](../learning-path.md) · [다음: 02 SDK 전송 →](02-sdk-delivery.md)

[용어 사전](../glossary.md#이벤트-계약) · [공식 문서: 데이터 계획 흐름](https://amplitude.com/docs/data/data-planning-workflow) · [사용자 속성과 이벤트 속성](https://amplitude.com/docs/data/user-properties-and-events)

같은 구매를 기록해도 이벤트 이름의 대소문자가 다르면 차트에서 두 항목으로 나뉩니다. 구매로 셀 시점, 이벤트 이름, 함께 보낼 값과 자료형을 미리 정해 둔 문서가 **이벤트 계약**입니다.

이 강의를 마치면:

- 이벤트 하나의 계약(정의·이름·속성·시각·소비 차트)을 표로 씁니다.
- 트래킹 플랜으로 실제 SDK가 보낸 이벤트를 검사해 이름·타입 위반을 찾습니다.
- 이벤트 속성과 사용자 속성이 차트에서 어느 시점 값으로 읽히는지 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 이벤트 계약 | 주문서 양식 | 어떤 행동을 언제, 어떤 이름과 속성으로 기록할지 정한 약속 |
| 트래킹 플랜(tracking plan) | 양식 모음집 | 프로젝트의 이벤트별 이름과 수집 규칙을 정리한 목록. Amplitude Data에서 관리합니다. |
| `event_type` | 양식 이름 | 이벤트 이름. 대소문자나 공백이 다르면 별개의 이벤트로 집계됩니다. |
| 이벤트 속성 | 주문서 칸 | 그 이벤트 순간의 값(`price`, `order_id`) |
| 사용자 속성 | 고객 카드 | 사용자에게 붙는 값(`plan`). 바뀐 뒤 **이후 이벤트에만** 적용 |
| `$identify` | 고객 카드 수정 요청 | 사용자 속성만 바꾸는 특수 이벤트. SDK `identify()`가 보냄 |
| `insert_id` | 주문서 일련번호 | 같은 이벤트를 다시 보내도 한 번만 남기려는 고유 ID |
| 소스(source) | 접수 창구 | 웹·iOS·Android·서버처럼 이벤트를 보내는 곳 |

## 2. 구조

| 구성 요소 | 하는 일 | 계약에서 정할 것 |
| --- | --- | --- |
| 호출 지점(앱 코드) | 업무 상태가 바뀐 곳에서 `track()` | "결제 성공 응답을 받은 뒤"처럼 정확한 지점 |
| 트래킹 플랜 | 이벤트·속성·타입 목록 | 필수/선택 속성, 허용 값, 버전 |
| 수집 스키마 설정 | 플랜 밖 이벤트·속성을 경고·차단 | 프로젝트의 Schema 설정(관측 경고 vs 거부) |
| 소비 차트 | 이벤트를 세는 곳 | 총수인지 고유 사용자인지, 어떤 퍼널의 몇 단계인지 |

**그림 1-1. 물리 구조: 한 프로젝트로 이벤트를 보내는 여러 소스**

```mermaid
flowchart TB
    subgraph CLIENT["사용자 기기"]
        WEB["브라우저 탭<br/>Browser SDK"]
        MOB["모바일 앱<br/>iOS·Android SDK"]
    end
    subgraph BACK["회사 서버"]
        SRV["백엔드<br/>HTTP V2 또는 서버 SDK"]
    end
    subgraph SAAS["Amplitude 프로젝트 (리전 하나)"]
        ING["수집 엔드포인트"]
        PLAN[("트래킹 플랜<br/>Amplitude Data")]
        EVS[("이벤트 저장소")]
    end
    WEB -->|"Product Viewed"| ING
    MOB -->|"Product Viewed"| ING
    SRV -->|"Purchase Completed"| ING
    ING -.->|"플랜과 대조"| PLAN
    ING -->|"저장"| EVS
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class WEB,MOB,SRV,ING proc
    class PLAN,EVS store
```

같은 이름의 이벤트를 웹과 모바일이 따로 보내면, 두 코드가 **같은 계약**을 지켜야 한 차트에서 합쳐 셀 수 있습니다. 결제처럼 서버만 확실히 아는 사실은 서버가 보내는 편이 정확합니다.

**그림 1-2. 논리 구조: 이벤트 계약의 구성**

```mermaid
flowchart LR
    BIZ["업무 정의<br/>결제 성공 응답 수신"] -->|"부르는 이름"| ET["event_type<br/>Purchase Completed"]
    ET -->|"필수"| REQ["order_id: string<br/>price: number<br/>currency: string"]
    ET -->|"선택"| OPT["lab_run_id · source"]
    ET -->|"한 건 식별"| INS["insert_id"]
    ET -->|"누구"| WHO["user_id · device_id"]
    WHO -.->|"이후 이벤트에 적용"| UP["사용자 속성 plan"]
    ET -->|"소비"| CH["퍼널 3단계 분자<br/>매출 차트"]
```

## 3. 동작 흐름

**그림 1-3a. 동작 흐름: 계약과 일치하는 이벤트의 집계**

```mermaid
sequenceDiagram
    autonumber
    participant A as 앱 코드
    participant S as SDK
    participant I as 수집 엔드포인트
    participant P as 트래킹 플랜·스키마
    participant C as 차트
    A->>S: track("Purchase Completed", {order_id, price: 12000})
    S->>I: 이벤트 전송
    I->>P: 이름·속성 대조
    P-->>I: 계약 일치
    I->>C: 퍼널 3단계에 포함
```

같은 구매라도 이벤트 이름의 대소문자가 바뀌면 집계 결과가 달라집니다.

**그림 1-3b. 동작 흐름: 이름이 다른 이벤트의 처리**

```mermaid
sequenceDiagram
    autonumber
    participant A as 앱 코드
    participant S as SDK
    participant I as 수집 엔드포인트
    participant P as 트래킹 플랜·스키마
    participant C as 차트
    A->>S: track("purchase completed", {price: "12000원"})
    S->>I: 이벤트 전송
    I->>P: 대조
    alt 스키마가 "경고"
        P-->>I: 플랜에 없는 이벤트로 표시, 저장은 함
    else 스키마가 "차단"
        P-->>I: 이벤트 또는 속성 거부
    end
    Note over C: 차트는 "Purchase Completed"만 세므로 소문자 이벤트는 빠짐
```

- 7~11단계: 이름이 다르면 Amplitude는 **다른 이벤트**로 저장합니다. 전송 오류는 없고 차트 숫자만 줄어듭니다.
- 스키마 설정(경고/차단)은 프로젝트마다 다릅니다. 경고와 거부는 다른 동작입니다. [Schema 설정](https://amplitude.com/docs/data/configure-schema)

## 4. 기능 한눈에

| 하고 싶은 것 | 실제 서비스 | 이 코스 LAB |
| --- | --- | --- |
| 속성과 함께 이벤트 보내기 | `track('Purchase Completed', {order_id, price})` | `amp_sdk 'track:Purchase Completed{order_id=o-1,price=12000}'` |
| 사용자 속성 바꾸기 | `identify(new Identify().set('plan','pro'))` | `amp_sdk 'identify:plan=pro'` |
| 계약 검사 | Amplitude Data의 트래킹 플랜, Observe | `amp validate labs/fixtures/tracking-plan.json` |
| 플랜 밖 데이터 막기 | Schema 설정(Block·Mark) | (기록 서버는 막지 않음) |
| 보낸 속성 보기 | User Lookup의 이벤트 상세 | `amp events --fields event_type,props` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　이벤트 이름과 필수 속성 → 계약을 어긴 이벤트와 원인

1. **Skydive에 요청** “이 실습에서 ‘이벤트 이름과 필수 속성’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 1-1. 계약대로 보내기’입니다.
3. **결과 확인** **계약을 어긴 이벤트와 원인**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** Purchase Completed와 purchase completed가 섞여 들어오면 전송 오류가 나나? 차트는?

실행기 계획 · 출력 대조 4 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-event.md#lab-0-1-환경-올리기)로 환경을 올린 셸에서 이어 합니다.

```bash
source product-analytics/amplitude/labs/env.sh
lab_up >/dev/null
PLAN=product-analytics/amplitude/labs/fixtures/tracking-plan.json
```

### LAB 1-1. 계약대로 보내기

[트래킹 플랜 파일](../labs/fixtures/tracking-plan.json)의 필수 속성을 지켜 세 이벤트를 보냅니다.

```bash
amp_sdk 'user:lab-user-a;track:Product Viewed{product_id=p-01};track:Checkout Started{order_id=o-1,product_id=p-01};track:Purchase Completed{order_id=o-1,price=12000,currency=KRW}' >/dev/null
amp events --fields event_type,props
amp validate "$PLAN"
```

<!-- lab: expect -->
```text
req | status | event_type | props
#1 | 200 | Product Viewed | {"product_id": "p-01"}
#1 | 200 | Checkout Started | {"order_id": "o-1", "product_id": "p-01"}
#1 | 200 | Purchase Completed | {"currency": "KRW", "order_id": "o-1", "price": 12000}
검사 이벤트 3개, 위반 0개
```

### LAB 1-2. 이름 하나, 타입 하나가 틀리면

새 코드가 이벤트 이름을 소문자로 보내고(`purchase completed`), 다른 곳은 가격을 문자열로 보냈다고 해 봅니다.

```bash
amp_sdk 'user:lab-user-a;track:Product Viewed{product_id=p-01};track:Checkout Started{order_id=o-2};track:purchase completed{order_id=o-2,price=12000,currency=KRW};track:Purchase Completed{order_id=o-3,price=12000원,currency=KRW}' >/dev/null
amp reqs
amp validate "$PLAN"
```

<!-- lab: expect -->
```text
#1 status=200 events=4 : Product Viewed, Checkout Started, purchase completed, Purchase Completed
요청 1개, 이벤트 4개(상태 200 요청의 이벤트 4개)
3. purchase completed: 플랜에 없는 이벤트
4. Purchase Completed: price 타입 str (플랜 number)
검사 이벤트 4개, 위반 2개
```

SDK와 기록 서버는 모두 200입니다. **전송은 성공했고 계약만 깨졌습니다.** 실제 Amplitude도 스키마가 "경고"면 그대로 저장합니다.

### LAB 1-3. 차트 숫자는 어떻게 갈라지나

```bash
amp oracle
```

<!-- lab: expect -->
```text
이벤트 4개
사용자 1명: lab-user-a
총수(totals): Product Viewed=1, Checkout Started=1, purchase completed=1, Purchase Completed=1
고유 사용자(uniques): Product Viewed=1, Checkout Started=1, purchase completed=1, Purchase Completed=1
```

`Purchase Completed`를 세는 차트에는 소문자 이벤트가 빠집니다. 문자열 가격은 "합계 매출" 같은 숫자 계산에서 빠지거나 0으로 처리됩니다.

### LAB 1-4. 사용자 속성은 이후 이벤트에만 붙는다

`plan=free`로 구매한 뒤 `plan=pro`로 바꾸고 다시 구매합니다.

```bash
amp_sdk 'user:lab-user-a;identify:plan=free;track:Purchase Completed{order_id=o-4,price=9000,currency=KRW};identify:plan=pro;track:Purchase Completed{order_id=o-5,price=29000,currency=KRW}' >/dev/null
amp events --fields event_type,user_id,user_props,props
```

<!-- lab: expect -->
```text
req | status | event_type | user_id | user_props | props
#1 | 200 | $identify | lab-user-a | {"$set": {"plan": "free"}} | {}
#1 | 200 | Purchase Completed | lab-user-a | {} | {"currency": "KRW", "order_id": "o-4", "price": 9000}
#1 | 200 | $identify | lab-user-a | {"$set": {"plan": "pro"}} | {}
#1 | 200 | Purchase Completed | lab-user-a | {} | {"currency": "KRW", "order_id": "o-5", "price": 29000}
```

SDK는 사용자 속성 변경을 별도의 `$identify` 이벤트(`$set`)로 보냅니다. Amplitude는 받은 시점부터 **이후 이벤트**에 새 값을 적용하고 과거 이벤트는 바꾸지 않습니다. 그래서 "구매 당시 plan"으로 나누면 `o-4`는 free, `o-5`는 pro로 나옵니다. "지금 plan" 코호트로 나누면 두 구매 모두 pro 사용자의 것이 됩니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 이름은 대소문자·공백까지 구분 | `event_type` 문자열이 그대로 키 | 이름 규칙(Title Case 등)을 플랜에 적고 코드 리뷰 |
| 문자열 최대 1,024자, 객체 깊이 40단계 | HTTP V2 한도 | 자유 입력·전체 URL은 넣지 않음 |
| 사용자 속성은 소급되지 않음 | 이벤트 수집 시점 값으로 기록 | 구매 당시 값이 필요하면 이벤트 속성에도 넣음 |
| 사용자 속성 갱신은 사용자당 시간당 1,800회 초과 시 제한 | 수집 한도 | 매 이벤트마다 `identify` 하지 않음 |
| 이름을 바꿔도 과거 이벤트는 그대로 | 저장된 이벤트는 수정되지 않음 | v1→v2 대응표를 만들고 차트에서 두 이름을 함께 선택 |
| 기록 서버는 스키마를 검사하지 않음 | LAB은 요청 기록만 함 | `amp validate`로 검사, 실제 차단 동작은 테스트 프로젝트에서 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 배포 뒤 퍼널 마지막 단계만 감소 | 이벤트 이름이 바뀜(대소문자·공백) | `amp reqs`, Amplitude Data의 이벤트 목록에서 비슷한 이름 |
| 매출 합계가 줄었는데 건수는 같음 | 가격 타입이 문자열로 바뀜 | `amp validate "$PLAN"` |
| 사용자 속성 필터 결과가 예상과 다름 | 속성 변경 전 이벤트에는 옛 값 | `amp events --fields event_type,user_props` |
| "플랜에 없는 속성" 경고가 많음 | 디버그용 속성이 운영 코드에 남음 | 플랜의 optional 목록과 코드 비교 |

## 확인 문제

1. `Purchase Completed`와 `purchase completed`가 섞여 들어오면 전송 오류가 나나? 차트는?
2. 구매 시점의 요금제로 매출을 나누려면 무엇을 이벤트 속성으로 보내야 하나?
3. 트래킹 플랜의 "경고"와 "차단"은 무엇이 다른가?

<details>
<summary>답</summary>

1. 전송 오류는 나지 않습니다. 두 이름이 서로 다른 이벤트로 저장되고, 한쪽 이름만 고른 차트는 숫자가 줄어듭니다.
2. 요금제(`plan`)를 구매 이벤트의 속성으로도 보냅니다. 사용자 속성도 이벤트 시점 값으로 기록되지만, `identify`가 구매보다 늦게 처리되면 옛 값이 붙습니다.
3. 경고는 저장하고 표시만 하고, 차단은 플랜 밖 이벤트나 속성을 받지 않습니다. 프로젝트의 Schema 설정에 따라 다릅니다.

</details>
