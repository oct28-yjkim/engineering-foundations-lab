# 04. 분석 정의 딥다이브 — 총수, 고유 사용자, 퍼널, 리텐션을 집합으로 세기

[← 03 사용자 식별·세션](03-identity-sessions.md) · [학습 순서](../learning-path.md) · [다음: 05 품질·동의 →](05-quality-governance.md)

[용어 사전](../glossary.md#분석-정의) · [공식 문서: 퍼널 계산 방식](https://amplitude.com/docs/analytics/charts/funnel-analysis/funnel-analysis-how-amplitude-computes) · [리텐션 FAQ](https://amplitude.com/docs/analytics/charts/retention-analysis/faq) · [Event Segmentation FAQ](https://amplitude.com/docs/analytics/charts/event-segmentation/faq)

한 사람이 두 번 구매하면 구매 건수는 둘이고 구매자는 한 명입니다. 같은 이벤트 10개에서 사람 수와 행동 횟수를 따로 세고, 구매 순서와 집계 기간을 바꿨을 때 전환율이 어떻게 달라지는지 확인합니다.

이 강의를 마치면:

- 총수(totals)와 고유 사용자(uniques), 단계별 사용자 집합으로 퍼널을 손 계산하고 `amp oracle`로 확인합니다.
- This order·Any order·전환 창이 같은 데이터의 퍼널을 어떻게 바꾸는지 비교합니다.
- Return On과 Return On or After, 시간대가 리텐션 분모·분자를 어떻게 바꾸는지 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 총수(Event Totals) | 계산대 영수증 장수 | 이벤트가 발생한 횟수. 한 사람이 두 번 구매하면 2건입니다. |
| 고유 사용자(Uniques) | 손님 수 | 해당 행동을 한 사람을 Amplitude ID 기준으로 중복 없이 센 수 |
| 퍼널(funnel) | 깔때기 | 첫 단계에 들어온 사람 중 다음 단계까지 도달한 사람이 얼마나 되는지 보여 주는 분석 |
| This order | 순서대로만 | 단계가 정한 순서로 일어나야 함. 사이에 다른 이벤트는 허용 |
| Any order | 순서 무관 | 전환 창 안에 모든 단계를 하면 됨 |
| 전환 창(conversion window) | 제한 시간 | 단계 1부터 마지막 단계까지 허용하는 시간 |
| 리텐션(retention) | 재방문율 | 시작 이벤트를 한 날(Day 0)의 코호트 중 N일째 복귀 이벤트를 한 비율 |
| Return On / Return On or After | 그날 왔나 / 그날 이후 언제든 왔나 | N일째 정확히 / N일째 또는 그 뒤 |
| 코호트(cohort) | 같은 날 입학한 반 | 조건으로 고른 사용자 집합. 계산 시점이 있음 |

## 2. 구조

| 구성 요소 | 하는 일 | 바꾸면 달라지는 것 |
| --- | --- | --- |
| 이벤트 선택·필터 | 어떤 이벤트를 셀지(이름, 속성 조건) | 분자·분모 전체 |
| 사용자 단위 | Amplitude ID(병합 적용) | 고유 사용자 수 |
| 측정 방식 | 총수 / 고유 / 퍼널 / 리텐션 | 숫자의 뜻 자체 |
| 시간 설정 | 기간, 프로젝트 시간대, 전환 창, Day 경계 | 어느 날짜·단계에 들어가는지 |

**물리 구조: 해당 없음** — 차트 계산은 Amplitude 서버 안(비공개)에서 일어나 실행 위치를 그릴 수 없습니다. 이벤트가 저장되는 위치는 [그림 0-1](00-overview-first-event.md#2-구조)을 봅니다. 이 강의는 차트 정의(논리)만 다룹니다.

**그림 4-1. 논리 구조: 차트 하나를 이루는 정의**

```mermaid
flowchart LR
    EV[("저장된 이벤트")] -->|"이름·속성 필터"| SEL["선택된 이벤트"]
    SEL -->|"Amplitude ID로 묶음"| USR["사용자별 이벤트 목록"]
    SEL -->|"건수"| TOT["총수"]
    USR -->|"집합 크기"| UNI["고유 사용자"]
    USR -->|"순서 · 전환 창"| FUN["퍼널 단계별 집합"]
    USR -->|"Day 0 코호트 · 시간대"| RET["리텐션 분자/분모"]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class EV store
```

## 3. 동작 흐름

**그림 4-2. 동작 흐름: 퍼널 차트를 열었을 때**

```mermaid
sequenceDiagram
    autonumber
    participant U as 분석가
    participant C as 차트 정의
    participant E as 이벤트 저장소
    participant M as ID 대응표
    U->>C: 단계 View → Checkout → Purchase, This order, 창 1일, 기간·시간대
    C->>E: 기간 안 세 이벤트 조회
    E-->>C: 이벤트 목록
    C->>M: 디바이스 ID·사용자 ID → Amplitude ID
    M-->>C: 사용자별 이벤트 목록
    C->>C: 사용자마다 단계 1 시각부터 창 안에서 순서대로 단계 찾기
    C-->>U: 단계별 사용자 수와 전환율
```

**그림 4-3. 상태 변화: This order 퍼널에서 사용자 한 명**

```mermaid
stateDiagram-v2
    state "단계 밖" as OUT
    state "1단계 도달" as S1
    state "2단계 도달" as S2
    state "전환 완료" as S3
    [*] --> OUT
    OUT --> S1: View
    OUT --> OUT: Checkout·Purchase만 먼저 (순서 위반)
    S1 --> S2: 창 안에서 Checkout
    S2 --> S3: 창 안에서 Purchase
    S1 --> S1: 창 초과 (다음 View부터 다시)
```

예: 사용자 C가 View 없이 Purchase만 했다면 This order 퍼널의 전환자가 아닙니다. 사용자 A가 Purchase를 두 번 해도 전환자는 1명입니다.

## 4. 기능 한눈에

| 하고 싶은 것 | Amplitude 차트 | `amp oracle` 옵션 |
| --- | --- | --- |
| 건수·사람 수 | Event Segmentation: Event Totals / Uniques | 기본 출력 |
| 퍼널 | Funnel Analysis, 순서·전환 창 설정 | `--funnel 'A>B>C' --window 초`, 순서는 `--order any` |
| 리텐션 | Retention Analysis: Return On / Return On or After | `--retention 시작,복귀 --days N` |
| 시간대 | 프로젝트·차트 시간대 | `--tz +09:00` |
| 중복 제거 | 수집 단계(`insert_id`) | `--dedup` |
| 병합 끄고 세기 | (원본 내보내기 데이터) | `--naive` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　전환 단계와 관측 기간 → 분모가 된 사용자와 최종 전환율

1. **Skydive에 요청** “이 실습에서 ‘전환 단계와 관측 기간’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 4-1. 총수와 고유 사용자’입니다.
3. **결과 확인** **분모가 된 사용자와 최종 전환율**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** View 고유 4명, Checkout 고유 3명, Purchase 고유 2명이면 전체 고유 사용자는 9명인가?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

이 강의의 LAB은 브라우저 없이 정답 데이터만 씁니다. [퍼널 데이터](../labs/fixtures/funnel.jsonl)는 사용자 A~E의 이벤트 10개입니다.

| id | 사용자 | 분(UTC 2026-11-02 00:0x) | 이벤트 |
| --- | --- | --- | --- |
| e1·e2·e3·e4 | A | 0·1·2·3 | View · Checkout · Purchase · Purchase |
| e5·e6 | B | 0·2 | View · Checkout |
| e7 | C | 1 | Purchase |
| e8 | D | 0 | View |
| e9·e10 | E | 0·1 | Checkout · View |

```bash
source product-analytics/amplitude/labs/env.sh
F=product-analytics/amplitude/labs/fixtures
STEPS='Product Viewed>Checkout Started>Purchase Completed'
```

### LAB 4-1. 총수와 고유 사용자

먼저 손으로 적습니다. View 총수 4(A·B·D·E), Purchase 총수 3(A 두 번 + C), Purchase 고유 2(A·C). 전체 사용자는 5명이지 단계별 고유 합(4+3+2=9)이 아닙니다.

```bash
amp oracle --input $F/funnel.jsonl
```

<!-- lab: expect -->
```text
이벤트 10개
사용자 5명: user-a, user-b, user-c, user-d, user-e
총수(totals): Product Viewed=4, Checkout Started=3, Purchase Completed=3
고유 사용자(uniques): Product Viewed=4, Checkout Started=3, Purchase Completed=2
```

### LAB 4-2. This order와 Any order

```bash
amp oracle --input $F/funnel.jsonl --funnel "$STEPS" --window 600 | tail -4
amp oracle --input $F/funnel.jsonl --funnel "$STEPS" --window 600 --order any | tail -4
```

<!-- lab: expect -->
```text
퍼널(this order, 전환 창 600초): 4 -> 2 -> 1, 전체 전환 1/4 = 25.0%
  Product Viewed: ['user-a', 'user-b', 'user-d', 'user-e']
  Checkout Started: ['user-a', 'user-b']
  Purchase Completed: ['user-a']
퍼널(any order, 전환 창 600초): 4 -> 3 -> 1, 전체 전환 1/4 = 25.0%
  Product Viewed: ['user-a', 'user-b', 'user-d', 'user-e']
  Checkout Started: ['user-a', 'user-b', 'user-e']
  Purchase Completed: ['user-a']
```

- This order: `{A,B,D,E}` → `{A,B}` → `{A}`. E는 Checkout을 View보다 **먼저** 해서 2단계에 못 갑니다. C는 1단계가 없습니다.
- Any order: E가 2단계에 들어갑니다(창 안에 View·Checkout 둘 다 있음). 전환율 계산의 분모(1단계 4명)는 같습니다.

### LAB 4-3. 전환 창

창을 10분에서 60초로 줄입니다.

```bash
amp oracle --input $F/funnel.jsonl --funnel "$STEPS" --window 60 | tail -4
```

<!-- lab: expect -->
```text
퍼널(this order, 전환 창 60초): 4 -> 1 -> 0, 전체 전환 0/4 = 0.0%
  Product Viewed: ['user-a', 'user-b', 'user-d', 'user-e']
  Checkout Started: ['user-a']
  Purchase Completed: []
```

B의 Checkout(2분 뒤)이 창 밖으로 나가고, A의 Purchase(View 2분 뒤)도 빠져 전환 0입니다. 데이터는 그대로인데 설정 하나로 전환율이 25%에서 0%가 됐습니다. 두 대시보드의 숫자가 다르면 **창부터** 비교합니다.

### LAB 4-4. HTTP 합성 원장 10건의 정답

[HTTP 보조 LAB](../labs/http-lab.md)의 고정 원장(사용자 4명, 10건)입니다. 실제 프로젝트에 보냈을 때 차트가 맞춰야 할 숫자입니다.

```bash
python3 -B product-analytics/amplitude/labs/http_lab.py --plan --run-id 0123456789abcdef0123456789abcdef \
  --start-time-ms 1793577600000 > /tmp/efl-amplitude-plan.json
amp oracle --input /tmp/efl-amplitude-plan.json --funnel "$STEPS" --window 1800
```

<!-- lab: expect -->
```text
이벤트 10개
사용자 4명: efl-amp-0123456789abcdef0123456789abcdef-user-a, efl-amp-0123456789abcdef0123456789abcdef-user-b, efl-amp-0123456789abcdef0123456789abcdef-user-c, efl-amp-0123456789abcdef0123456789abcdef-user-d
총수(totals): Product Viewed=5, Checkout Started=3, Purchase Completed=2
고유 사용자(uniques): Product Viewed=4, Checkout Started=3, Purchase Completed=2
퍼널(this order, 전환 창 1800초): 4 -> 3 -> 2, 전체 전환 2/4 = 50.0%
  Product Viewed: ['efl-amp-0123456789abcdef0123456789abcdef-user-a', 'efl-amp-0123456789abcdef0123456789abcdef-user-b', 'efl-amp-0123456789abcdef0123456789abcdef-user-c', 'efl-amp-0123456789abcdef0123456789abcdef-user-d']
  Checkout Started: ['efl-amp-0123456789abcdef0123456789abcdef-user-a', 'efl-amp-0123456789abcdef0123456789abcdef-user-b', 'efl-amp-0123456789abcdef0123456789abcdef-user-c']
  Purchase Completed: ['efl-amp-0123456789abcdef0123456789abcdef-user-a', 'efl-amp-0123456789abcdef0123456789abcdef-user-b']
```

### LAB 4-5. 리텐션과 시간대

[리텐션 데이터](../labs/fixtures/retention.jsonl): A·B·C가 2026-11-02(UTC) 10시·20시·23시 30분에 Start, A는 다음 날, B는 이틀 뒤 Return, C는 같은 날 20분 뒤 Return.

```bash
amp oracle --input $F/retention.jsonl --retention Start,Return --days 2 | tail -3
amp oracle --input $F/retention.jsonl --retention Start,Return --days 2 --tz +09:00 | tail -3
```

<!-- lab: expect -->
```text
리텐션(시작 Start, 복귀 Return, 기준일 2026-11-02, 시간대 UTC+00:00): 코호트 ['user-a', 'user-b', 'user-c']
  Day 1: Return On 1/3 ['user-a'] | Return On or After 2/3 ['user-a', 'user-b']
  Day 2: Return On 1/3 ['user-b'] | Return On or After 1/3 ['user-b']
리텐션(시작 Start, 복귀 Return, 기준일 2026-11-02, 시간대 UTC+09:00): 코호트 ['user-a']
  Day 1: Return On 1/1 ['user-a'] | Return On or After 1/1 ['user-a']
  Day 2: Return On 0/1 [] | Return On or After 0/1 []
```

- UTC 기준: 코호트 3명. Day 1 Return On은 A 1명(1/3), Return On or After는 A·B 2명(2/3). C는 Day 0에 돌아왔으므로 Day 1 이후 어디에도 없습니다.
- KST(UTC+9) 기준: B·C의 Start가 11월 3일로 넘어가 **코호트가 A 1명**이 됩니다. 같은 이벤트인데 시간대만 바꿔 분모가 3에서 1이 됐습니다.
- 아직 끝나지 않은 날(오늘)은 Amplitude 차트에 별표(*)로 표시되고 전체 계산에서 빠집니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 고유 사용자는 더할 수 없음 | 사람 집합의 합집합이 필요 | 기간·단계를 합친 고유 수는 차트에서 다시 계산 |
| This order에서 단계 1 이전 행동은 무시 | 순서 정의 | 순서가 중요하지 않으면 Any order |
| 퍼널은 전환 경로마다 사용자 1명 | 반복 이벤트는 한 번만 셈 | 반복 구매 수는 총수 차트로 |
| 홀드 속성(hold property constant)을 켜면 단위가 바뀜 | 사용자×속성 값 쌍을 따로 셈 | 일반 퍼널과 숫자를 직접 비교하지 않음 |
| 시간대가 날짜 경계를 바꿈 | Day 0·Day N은 프로젝트 시간대 날짜 | 비교하는 차트의 시간대를 맞춤 |
| 미완료 기간은 별표 | 그날이 아직 안 끝남 | 완료된 날짜만 비교 |
| 차트는 최대 12개월·365일 | 리텐션 차트 한도 | 긴 기간은 나눠서 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 두 대시보드의 전환율이 다름 | 순서·전환 창·기간·시간대 중 하나가 다름 | `amp oracle ... --window`·`--order`를 바꿔 같은 차이가 나는지 |
| 일별 고유 사용자 합이 월 고유보다 큼 | 같은 사람이 여러 날 등장 | 월 차트에서 다시 계산 |
| 리텐션 분모가 생각보다 작음 | 시간대가 달라 Day 0 코호트가 바뀜 | `amp oracle ... --tz +09:00` |
| 퍼널 1단계보다 2단계 이벤트 총수가 많음 | 2단계만 하거나 순서가 반대인 사용자 | 단계별 사용자 집합 출력 비교 |
| 원본 데이터 계산과 차트가 다름 | 병합 적용 여부 | `amp oracle --naive` 비교 |

## 확인 문제

1. View 고유 4명, Checkout 고유 3명, Purchase 고유 2명이면 전체 고유 사용자는 9명인가?
2. Checkout을 View보다 먼저 한 사용자는 This order 퍼널에서 몇 단계까지 가나?
3. 전환 창을 줄이면 1단계 사용자 수가 바뀌나?
4. 리텐션 차트의 시간대를 UTC에서 KST로 바꾸면 무엇이 바뀔 수 있나?

<details>
<summary>답</summary>

1. 아닙니다. 사람 집합의 합집합을 세야 하며 이 데이터에서는 5명입니다.
2. 이후에 View가 있으면 1단계까지, 그 뒤 창 안에 다시 Checkout이 있어야 2단계입니다. 이 데이터의 E는 1단계에서 멈춥니다.
3. 1단계는 그대로이고, 2단계 이후 사용자가 줄어듭니다.
4. 이벤트가 속하는 날짜가 바뀌어 Day 0 코호트(분모)와 Day N 복귀자(분자)가 모두 달라질 수 있습니다.

</details>
