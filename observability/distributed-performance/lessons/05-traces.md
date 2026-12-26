# 05. 분산 트레이스에서 똑같은 120ms를 구별하는 법

← [04 OpenTelemetry](04-context.md) · [분산 시스템 성능 분석](../README.md) · [06 임계 경로](06-critical-path.md) →

X와 Y는 모두 120ms가 걸렸고 결제 서비스도 똑같이 100ms가 걸렸습니다. 쿼리를 개선할 담당자에게 먼저 보낼 사례는 어느 쪽일까요?

[용어 사전](../glossary.md) · [Tempo 조회 API](https://grafana.com/docs/tempo/latest/api_docs/) · [OTel과 Tempo 기초](../../onprem-monitoring/lessons/06-traces-otel-tempo.md)

지표로 시간대를 고르고 트레이스에서 느린 작업을 찾은 뒤 같은 ID의 로그로 입력과 결과를 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 메트릭 | 시간대별 매출 집계 | 시간에 따라 수집한 수치 |
| 구조화 로그 | 같은 양식의 영수증 | 발생 시각과 요청 ID처럼 항목에 이름을 붙여 나중에 조건별로 찾을 수 있게 남긴 기록 |
| 연결 풀 | 번갈아 쓰는 창구 | 여러 요청이 재사용하는 DB 연결의 집합 |

## 2. 구조

**그림 05-1. 물리 구조: 데이터가 쌓이는 세 곳**

```mermaid
flowchart TB
    A["주문과 하위 서비스"] --> C["OTel Collector"]
    C --> T["Tempo"]
    A --> L["Loki"]
    P["Prometheus"] --> A
```

**그림 05-2. 논리 구조: 조사할 범위를 바꾸는 열쇠**

```mermaid
flowchart TB
    A["서비스와 시간대"] --> B["느린 트레이스"]
    B --> C["같은 ID의 로그"]
    C --> D["원인 후보별 검증"]
```

## 3. 동작 흐름

**그림 05-3. 동작 흐름: 헤더에서 받은 ID로 확인**

```mermaid
sequenceDiagram
    participant A as 실습 도구
    participant B as Tempo
    participant C as Loki
    participant D as Prometheus
    A->>B: 같은 trace_id 조회
    B-->>A: 전체 작업과 세부 구간
    A->>C: 로그 본문에서 같은 ID 검색
    C-->>A: 세 서비스 기록
    A->>D: 주문 성공 누계 조회
    D-->>A: 수집 시점 기준 집계
```

결제는 두 경우 모두 10ms에 시작해 110ms에 끝납니다. X는 연결을 90ms 시점에 얻었고 Y는 20ms에 얻었습니다. SQL이 실행되기도 전에 지나간 시간과 SQL을 실행한 뒤의 시간을 분리해야 합니다.

## 4. 기능 한눈에

| 확인할 것 | 도구 또는 필드 | 읽는 방법 |
| --- | --- | --- |
| 동일 작업 | 트레이스 ID와 서비스 이름 | 작업 이름이 같아도 서비스별로 확인 |
| 연결 획득 | pool.acquire | 풀에서 연결을 얻기까지의 범위 |
| 쿼리 | db.query | 클라이언트에서 본 DB 호출 시간 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　두 요청이 기다린 위치 → 동일한 시간 안에서 달라진 하위 구간

1. **Skydive에 요청** “이 실습에서 ‘두 요청이 기다린 위치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 5-1. 같은 지연을 보인 두 기록 비교’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 10줄입니다. 첫 줄이 `X order start=0 end=120 duration=120`인지 확인하세요. “**동일한 시간 안에서 달라진 하위 구간**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** X에서 SQL만 줄일 수 있는 상한은?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비](../README.md#실습-준비)를 마친 터미널에서 실행합니다. 새로 열었다면 저장소 루트에서 `source observability/distributed-performance/labs/env.sh`를 먼저 실행하세요.

### LAB 5-1. 같은 지연을 보인 두 기록 비교

아래 기록의 시각은 하나의 연습용 시계 기준 ms입니다. order부터 query까지의 길이를 전부 더하면 어떤 구간이 두 번 포함될까요? [연습 데이터와 계산 코드](../labs/study.py)

```bash
dp_lab spans
```

<!-- lab: expect match=exact -->
```text
X order start=0 end=120 duration=120
X stock start=10 end=50 duration=40
X payment start=10 end=110 duration=100
X pool start=10 end=90 duration=80
X query start=90 end=110 duration=20
Y order start=0 end=120 duration=120
Y stock start=10 end=50 duration=40
Y payment start=10 end=110 duration=100
Y pool start=10 end=20 duration=10
Y query start=20 end=110 duration=90
```

X는 획득에 80ms, 쿼리에 20ms가 걸렸습니다. Y는 각각 10ms와 90ms입니다. Y부터 쿼리와 DB 대기를 조사합니다. 상위 스팬은 이미 하위 작업이 진행된 시간을 포함합니다.

### LAB 5-2. 실제 수집 결과를 세 곳에서 확인하기

[Docker 실습](../labs/stack.md)에서 `dp_stack signals`를 실행합니다. 출력된 ID로 Tempo에서 주문 1개, 송신 2개, 수신 2개, 내부 작업 3개를 찾아보세요. Loki에서는 세 서비스 이름을 확인합니다. Prometheus의 성공 수는 기간과 서비스가 일치하는지 확인하는 집계입니다. 개별 주문 ID를 지표 라벨로 만들면 시계열 수가 주문마다 늘어납니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 기기별 시계 차이 | 다른 호스트의 시작 시각이 뒤집힐 수 있음 | 부모 관계와 같은 시계에서 잰 소요 시간 확인 |
| 짧은 표본 | 한 건이 전체를 대표하기 어려움 | 여러 빠른 건과 느린 건을 나눠 비교 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| Tempo에 바로 안 보임 | 묶음 전송 대기 | 잠시 뒤 같은 ID로 조회 |
| 누계와 스팬 수가 다름 | 관측 단위와 수집 간격이 다름 | 주문 수와 작업 수를 따로 세기 |

## 확인 문제

1. X에서 SQL만 줄일 수 있는 상한은?
2. 어느 서비스 로그를 찾아야 하나요?
3. 긴 DB 호출은 CPU 사용량인가요?

<details markdown="1">
<summary>답과 해설</summary>

1. 다른 조건이 같을 때 기존 SQL 20ms가 최대입니다.
2. orders, stock, payment에서 동일한 트레이스 ID를 검색합니다.
3. 네트워크와 잠금 대기 등도 포함되므로 DB 측 자료가 필요합니다.

</details>

겹친 시간을 한 번만 계산해 개선 효과를 예상합니다. [06 임계 경로](06-critical-path.md) →
