# 06. 백필·한도 운영 딥다이브 — Batch API, 429, 재개, 되돌릴 수 없는 가져오기

[← 05 품질·동의](05-quality-governance.md) · [학습 순서](../learning-path.md) · [다음: 07 장애 훈련·소스 연구 →](07-research-capstone.md)

[용어 사전](../glossary.md#백필과-한도) · [공식 문서: 백필 지침](https://amplitude.com/docs/data/data-backfill) · [Batch Event Upload API](https://amplitude.com/docs/apis/analytics/batch-event-upload) · [API 선택](https://amplitude.com/docs/faq/api-choice)

누락된 과거 이벤트를 나중에 채워 넣는 작업을 **백필**이라고 합니다. Amplitude에서는 가져오기를 취소할 수 없고 첫 방문 날짜까지 바뀔 수 있습니다. 전송 전에 중복을 막을 ID와 중단 후 다시 시작할 위치를 정합니다.

이 강의를 마치면:

- HTTP V2와 Batch API의 한도 차이를 표로 설명하고, SDK가 Batch 경로로 보내는 것을 확인합니다.
- 429·응답 유실 뒤 같은 `insert_id`로 다시 보내면 중복이 없고, 새 ID로 보내면 두 배가 되는 것을 정답 계산으로 확인합니다.
- 백필이 새 사용자 날짜·사용자 속성에 주는 영향과 `$skip_user_properties_sync`의 역할을 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 백필(backfill) | 밀린 장부 정리 | 예전에 발생한 이벤트를 원래 발생 시각과 함께 나중에 전송하는 일 |
| Batch API | 화물 트럭 | `POST /batch`. 요청 20MB·이벤트 2,000개, 사용자·디바이스당 초당 1,000이벤트 |
| HTTP V2 | 택배 | `POST /2/httpapi`. 1MB 이하, 사용자·디바이스당 초당 30이벤트 |
| 429 | 잠깐 멈춤 신호 | 특정 사용자·디바이스(또는 프로젝트)가 한도를 넘음. 응답에 대상 목록 |
| 파티션(partition) | 장부 나눔 | 겹치지 않는 작업 단위. 보통 `device_id`·`user_id` 기준 |
| 원장(ledger) | 송장 대장 | 파티션별 전송 시도·응답·확인 상태 기록 |
| 미확정(unknown) | 도착 여부 모름 | 요청은 보냈지만 응답을 못 받은 상태. 성공도 실패도 아님 |
| `$skip_user_properties_sync` | 고객 카드는 건드리지 않기 | 이벤트에만 속성을 남기고 사용자 속성 표를 갱신하지 않음 |

## 2. 구조

| 구성 요소 | 하는 일 | 정할 것 |
| --- | --- | --- |
| 원천 데이터 | 데이터 웨어하우스의 과거 이벤트 | 필드 대응(시각 단위, ID, 속성), 고정 `insert_id` 생성 규칙 |
| 파티셔너 | 겹치지 않는 묶음으로 나눔 | `device_id` 해시 등. 한 사용자는 한 워커에만 |
| 송신 워커 | Batch API로 전송, 429·413·5xx 처리 | 동시성, 재시도 간격(429면 그 대상만 약 15초 쉼) |
| 원장·체크포인트 | 파티션 상태 저장 | "전송함"과 "확인함"을 구분 |
| 테스트 프로젝트 | 며칠 치로 먼저 시험 | 운영 프로젝트에는 시험 데이터 금지 |

**그림 6-1. 물리 구조: 백필 송신기 배치**

```mermaid
flowchart TB
    subgraph CORP["회사 데이터 환경"]
        DW[("데이터 웨어하우스<br/>과거 이벤트")]
        subgraph JOB["백필 작업 서버"]
            PART["파티셔너<br/>device_id 해시"]
            W1["송신 워커 1"]
            W2["송신 워커 2"]
            LED[("원장·체크포인트<br/>파티션별 상태")]
        end
    end
    subgraph SAAS["Amplitude (프로젝트 리전)"]
        BAPI["api2.amplitude.com/batch"]
        TEST[("테스트 프로젝트")]
        PROD[("운영 프로젝트")]
    end
    DW -->|"읽기"| PART
    PART -->|"파티션 배정"| W1
    PART -->|"파티션 배정"| W2
    W1 -->|"POST 최대 2,000건"| BAPI
    W2 -->|"POST 최대 2,000건"| BAPI
    W1 -.->|"상태 기록"| LED
    W2 -.->|"상태 기록"| LED
    BAPI -->|"먼저 시험"| TEST
    BAPI -.->|"검증 후"| PROD
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class PART,W1,W2,BAPI proc
    class DW,LED,TEST,PROD store
```

**그림 6-2. 논리 구조: 원장이 연결하는 것**

```mermaid
flowchart LR
    SRC["원천 행<br/>업무 이벤트 ID"] -->|"고정 규칙"| INS["insert_id"]
    INS -->|"속함"| P["파티션 p-07"]
    P -->|"시도"| ATT["요청 시도 n회"]
    ATT -->|"응답"| ST["수락 · 거부 · 미확정"]
    ST -->|"확인"| VER["User Activity로 확인"]
    VER -->|"완료면 전진"| CK["체크포인트"]
```

## 3. 동작 흐름

**그림 6-3. 동작 흐름: 응답을 잃은 파티션 재개**

```mermaid
sequenceDiagram
    autonumber
    participant W as 송신 워커
    participant L as 원장
    participant B as Batch API
    W->>L: p-07 상태 = 전송 중
    W->>B: POST p-07 (insert_id 고정)
    Note over W,B: 연결 끊김, 응답 없음
    W->>L: p-07 상태 = 미확정
    W->>B: POST p-07 다시 (같은 insert_id)
    B-->>W: 200
    Note over B: 7일 안 같은 insert_id는 한 번만 저장
    W->>L: p-07 상태 = 수락
    W->>B: POST p-08
    B-->>W: 429 throttled_devices = dev-9
    W->>W: dev-9 이벤트만 약 15초 뒤 재시도, 나머지는 계속
```

**그림 6-4. 상태 변화: 백필 파티션**

```mermaid
stateDiagram-v2
    state "대기" as PENDING
    state "전송 중" as SENDING
    state "수락" as ACCEPTED
    state "미확정" as UNKNOWN
    state "거부" as REJECTED
    state "확인 완료" as VERIFIED
    [*] --> PENDING
    PENDING --> SENDING: 워커 배정
    SENDING --> ACCEPTED: 200
    SENDING --> UNKNOWN: 응답 유실·타임아웃
    SENDING --> PENDING: 429 (대상만 대기)
    SENDING --> REJECTED: 400 (필드 수정 필요)
    UNKNOWN --> SENDING: 같은 insert_id로 재전송
    ACCEPTED --> VERIFIED: User Activity 확인
    VERIFIED --> [*]
```

## 4. 기능 한눈에

| 하고 싶은 것 | API·설정 | LAB |
| --- | --- | --- |
| 대량 전송 | `POST /batch`, SDK는 `useBatch: true` | `amp_sdk '...' batch=1` |
| 사용자 속성 덮어쓰기 막기 | 이벤트에 `"$skip_user_properties_sync": true` | (요청 본문 확인) |
| 중복 없이 재전송 | 고정 `insert_id` | `amp oracle --dedup` |
| 429 대응 | 응답의 `throttled_devices`·`throttled_users`만 쉼 | `amp_mode 429-once` |
| 413 대응 | 배치를 반으로 나눔 | [LAB 2-5](02-sdk-delivery.md#lab-2-5-413은-배치를-반으로-나눈다) |
| 오래된 이벤트 확인 | User Activity(실시간). 30일 이상 지난 시각은 일부 화면에 최대 48시간 지연 | — |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　과거 데이터의 재전송 범위 → 중복 ID와 전송 제한 응답

1. **Skydive에 요청** “이 실습에서 ‘과거 데이터의 재전송 범위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 6-1. 429는 같은 배치로 다시 보낸다’입니다.
3. **결과 확인** **중복 ID와 전송 제한 응답**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 백필 도중 응답이 끊긴 파티션은 어떻게 다시 보내야 하나?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source product-analytics/amplitude/labs/env.sh
lab_up >/dev/null
amp_mode ok >/dev/null
```

### LAB 6-1. 429는 같은 배치로 다시 보낸다

```bash
amp_mode 429-once >/dev/null
amp_sdk 'track:A;track:B' >/dev/null
amp events
```

<!-- lab: expect -->
```text
req | status | event_type | user_id | device_id | session | insert
#1 | 429 | A | - | lab-device-a | s1 | i1
#1 | 429 | B | - | lab-device-a | s1 | i2
#2 | 200 | A | - | lab-device-a | s1 | i1
#2 | 200 | B | - | lab-device-a | s1 | i2
```

Browser SDK는 429 응답에 쉴 대상(`throttled_*`)이 비어 있으면 배치 전체를 같은 `insert_id`로 다시 보냅니다. 백필 송신기를 직접 만든다면 응답의 대상 목록을 읽어 **그 사용자·디바이스만** 늦추고 나머지 파티션은 계속 보냅니다.

### LAB 6-2. SDK를 Batch API 경로로

```bash
amp_sdk 'track:A;track:B' batch=1 >/dev/null
amp reqs
```

<!-- lab: expect -->
```text
#1 status=200 path=/batch events=2 : A, B
요청 1개, 이벤트 2개(상태 200 요청의 이벤트 2개)
```

`useBatch: true`면 같은 SDK가 `/batch`로 보냅니다. 본문 형식은 같고 한도가 다릅니다(위 1절 표).

### LAB 6-3. 재전송: 같은 insert_id면 그대로, 새 ID면 두 배

고정 원장 10건(LAB 4-4와 같은 run)을 만들고, 응답을 잃어 한 번 더 보낸 상황을 두 가지로 만듭니다.

```bash
python3 -B product-analytics/amplitude/labs/http_lab.py --plan --run-id 0123456789abcdef0123456789abcdef \
  --start-time-ms 1793577600000 > /tmp/efl-amplitude-plan.json
python3 - <<'PY'
import json, uuid
plan = json.load(open("/tmp/efl-amplitude-plan.json"))
same = plan["events"] * 2                                       # 같은 insert_id로 재전송
fresh = plan["events"] + [dict(e, insert_id=str(uuid.uuid4())) for e in plan["events"]]  # 새 ID로 재전송
for name, rows in (("same", same), ("fresh", fresh)):
    with open(f"/tmp/efl-amplitude-replay-{name}.jsonl", "w") as fh:
        fh.writelines(json.dumps(r) + "\n" for r in rows)
PY
amp oracle --input /tmp/efl-amplitude-replay-same.jsonl --dedup | sed -n '1p;3p'
amp oracle --input /tmp/efl-amplitude-replay-fresh.jsonl --dedup | sed -n '1p;3p'
```

<!-- lab: expect -->
```text
이벤트 10개 (insert_id 중복 10개 제거)
총수(totals): Product Viewed=5, Checkout Started=3, Purchase Completed=2
이벤트 20개 (insert_id 중복 0개 제거)
총수(totals): Product Viewed=10, Checkout Started=6, Purchase Completed=4
```

같은 `insert_id`는 Amplitude가 7일 안에서 한 번만 남겨 원래 10건 그대로입니다. 재시도 때마다 새 ID를 만들면 중복 제거가 동작하지 않아 **20건**이 되고, 백필은 취소할 수 없으므로 새 프로젝트로 다시 시작해야 할 수도 있습니다.

### LAB 6-4. 백필이 새 사용자 날짜를 바꾼다

한 사용자가 12월 1일에 처음 나타났는데, 11월 2일 이벤트를 백필한다고 해 봅니다.

```bash
cat > /tmp/efl-amplitude-backfill.jsonl <<'EOF'
{"user_id": "user-a", "device_id": "dev-a", "event_type": "Start", "at": "2026-12-01T09:00:00Z"}
{"user_id": "user-a", "device_id": "dev-a", "event_type": "Return", "at": "2026-12-02T09:00:00Z"}
EOF
amp oracle --input /tmp/efl-amplitude-backfill.jsonl --retention Start,Return --days 1 | tail -2
echo '{"user_id": "user-a", "device_id": "dev-a", "event_type": "Start", "at": "2026-11-02T09:00:00Z"}' >> /tmp/efl-amplitude-backfill.jsonl
amp oracle --input /tmp/efl-amplitude-backfill.jsonl --retention Start,Return --days 1 | tail -2
```

<!-- lab: expect -->
```text
리텐션(시작 Start, 복귀 Return, 기준일 2026-12-01, 시간대 UTC+00:00): 코호트 ['user-a']
  Day 1: Return On 1/1 ['user-a'] | Return On or After 1/1 ['user-a']
리텐션(시작 Start, 복귀 Return, 기준일 2026-11-02, 시간대 UTC+00:00): 코호트 ['user-a']
  Day 1: Return On 0/1 [] | Return On or After 1/1 ['user-a']
```

과거 Start 하나가 들어오자 기준일(Day 0)이 11월 2일로 옮겨 가고 12월 2일 복귀는 Day 30이 되어 Day 1 Return On에서 빠졌습니다(Return On or After에는 남음). Amplitude도 사용자별 **가장 이른 이벤트 시각**으로 새 사용자를 정하므로, 백필 뒤에는 새 사용자 수와 리텐션이 과거 날짜까지 바뀝니다.

### LAB 6-5. LAB 송신기의 안전장치

HTTP 보조 송신기(`http_lab.py`)는 미래 이벤트와 7일보다 오래된 이벤트를 **보내기 전에** 거절하고, 키를 읽거나 네트워크를 쓰지 않습니다. 이 7일은 LAB이 정한 보수적 한계이지 Amplitude의 한도가 아닙니다.

```bash
python3 -B product-analytics/amplitude/labs/http_lab.py --send-to-test-project --region us \
  --confirm-project-label lab-test --run-id 0123456789abcdef0123456789abcdef --start-time-ms 1793577600000; echo "exit=$?"
```

<!-- lab: expect -->
```text
{"automatic_retry_performed": false, "chart_funnel_dedup_verified": false, "error": "backfill_outside_recent_seven_days", "http_status": null, "requests": 0, "run_id": "0123456789abcdef0123456789abcdef", "start_time_ms": 1793577600000, "status": "ERROR", "upload_state": "not_sent"}
exit=1
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 가져오기는 취소 불가, 기록된 데이터 삭제 불가 | Amplitude 정책 | 테스트 프로젝트에서 며칠 치로 여러 번 시험 |
| 과거 사용자 속성이 현재 값을 덮어씀 | 백필 이벤트도 사용자 속성 갱신 | `$skip_user_properties_sync: true` |
| 새 사용자 날짜가 앞당겨짐 | 가장 이른 이벤트 시각 기준 | 백필 전후 새 사용자·리텐션 차트를 기록해 두고 공지 |
| `insert_id` 중복 제거는 7일 | 수집 계약 | 7일을 넘겨 재개하면 원장으로 이미 수락된 파티션을 건너뜀 |
| Batch: 요청 20MB·2,000건, 사용자·디바이스당 초당 1,000건(30초 평균), 하루 50만 건 | Batch API 한도 | 파티션을 사용자 기준으로, 429 대상만 대기 |
| HTTP V2 프로젝트 전체 초당 5만 건 | 프로젝트 한도 | 워커 수를 늘려도 한도는 그대로. 429면 60초 쉼 |
| 30일 이상 지난 이벤트는 일부 화면에 최대 48시간 지연 | 처리 경로 | 즉시 확인은 User Activity |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 백필 뒤 총수가 두 배 | 재시도마다 새 `insert_id`, 또는 7일 지난 재전송 | `amp oracle --input ... --dedup` 전후 비교 |
| 사용자의 현재 요금제가 옛 값으로 | 사용자 속성 동기화 | 요청 본문의 `$skip_user_properties_sync` |
| 새 사용자 수가 과거 날짜에서 급증 | 과거 이벤트로 첫 등장일 이동 | LAB 6-4처럼 백필 전후 기준일 비교 |
| 워커를 늘렸더니 429 증가 | 프로젝트·사용자 한도는 그대로 | 응답의 `throttled_*` 대상 분포 |
| 체크포인트는 끝인데 데이터 일부 없음 | "전송함"을 "확인함"으로 기록 | 원장의 미확정 파티션 목록 |

## 확인 문제

1. 백필 도중 응답이 끊긴 파티션은 어떻게 다시 보내야 하나?
2. 워커를 2배로 늘리면 429 문제가 풀리나?
3. 11월 이벤트를 12월에 백필하면 리텐션 차트에서 무엇이 바뀔 수 있나?
4. 과거 데이터를 넣으면서 사용자의 현재 속성을 지키려면?

<details>
<summary>답</summary>

1. "미확정"으로 기록하고 같은 `insert_id`로 다시 보냅니다. 7일 안이면 Amplitude가 중복을 지웁니다.
2. 아닙니다. 사용자·디바이스·프로젝트 한도는 워커 수와 무관합니다. 429 대상만 늦추고 파티션을 사용자 기준으로 나눕니다.
3. 사용자의 첫 등장일(Day 0)이 앞당겨져 코호트 구성과 Day N 값이 바뀝니다.
4. 각 이벤트에 `"$skip_user_properties_sync": true`를 넣습니다.

</details>
