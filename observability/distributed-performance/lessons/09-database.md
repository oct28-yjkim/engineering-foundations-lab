# 09. PostgreSQL 연결을 기다렸을까요, 쿼리가 늦었을까요?

← [08 부하 분배](08-balancing.md) · [분산 시스템 성능 분석](../README.md) · [10 Kafka 지연](10-kafka.md) →

주문 API를 세 배로 늘려도 결제 조회가 계속 밀립니다. DB 쿼리 로그에는 20ms만 남았는데 결제 서비스는 100ms를 썼습니다. DB로 요청을 보내기 전 80ms를 어디에서 측정할까요?

[용어 사전](../glossary.md) · [Psycopg 연결 풀](https://www.psycopg.org/psycopg3/docs/advanced/pool.html) · [PostgreSQL 통계와 복제 상태](https://www.postgresql.org/docs/current/monitoring-stats.html)

풀 획득과 SQL 왕복을 분리하고 복제본에서 쓰기 결과가 보이는지 별도 기준으로 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 연결 획득 대기 | 빈 창구가 날 때까지 줄서기 | 애플리케이션이 사용할 DB 연결을 얻는 데 걸린 시간 |
| WAL 위치 | 변경 기록의 책갈피 | PostgreSQL 변경 로그의 특정 위치를 나타내는 LSN |
| 재생 위치 | 사본에 반영한 마지막 페이지 | 대기 서버가 변경 기록을 읽어 실제 데이터에 어디까지 반영했는지 나타내는 위치 |

## 2. 구조

**그림 09-1. 물리 구조: 조회 경로와 별도 복제 연습**

```mermaid
flowchart TB
    A["결제 서비스"] --> P["연결 풀"]
    P --> D["주 DB"]
    D -.-> R["복제본은 기록으로 연습"]
```

**그림 09-2. 논리 구조: 서로 다른 질문**

```mermaid
flowchart TB
    A["응답 지연"] --> B["획득 전후"]
    B --> C["쿼리 시작과 종료"]
    D["최근 쓰기가 안 보임"] --> E["목표 LSN과 재생 위치"]
```

## 3. 동작 흐름

**그림 09-3. 동작 흐름: 한 연결에 두 작업이 경쟁**

```mermaid
sequenceDiagram
    participant A as 기존 작업
    participant B as 연결 풀
    participant C as 결제 요청
    participant D as DB
    A->>B: 연결 점유
    C->>B: 획득 요청
    A->>B: 80ms 뒤 반납
    B-->>C: 연결 전달
    C->>D: 쿼리
    D-->>C: 20ms 뒤 결과
```

다섯 작업이 동시에 도착해서 각각 20ms 동안 연결을 쓴다고 합시다. 연결이 하나면 다섯 번째는 80ms 뒤에 시작합니다. 두 개이면 앞의 네 작업이 두 차례에 끝나 40ms 후에 시작합니다. 실제 DB에서는 동시 쿼리가 늘면 실행 시간도 달라질 수 있습니다.

## 4. 기능 한눈에

| 확인할 것 | 도구 또는 필드 | 읽는 방법 |
| --- | --- | --- |
| 애플리케이션 | pool.acquire | 연결 대기와 생성 등 획득 비용 |
| DB 호출 | db.query와 pg_stat_activity | 왕복 지연과 서버 측 대기 대조 |
| 읽기 최신성 | replay_lsn | 같은 이력의 목표 위치에 도달했는지 확인 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　DB 연결 획득과 쿼리 시작 시각 → 연결 대기 시간과 SQL 실행 시간

1. **Skydive에 요청** “이 실습에서 ‘DB 연결 획득과 쿼리 시작 시각’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 9-1. 다섯 번째 작업과 복제본 읽기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 5줄입니다. 첫 줄이 `slots=1 last_wait_ms=80 last_done_ms=100`인지 확인하세요. “**연결 대기 시간과 SQL 실행 시간**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 연결 네 개에서 마지막 완료 시각은?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비](../README.md#실습-준비)를 마친 터미널에서 실행합니다. 새로 열었다면 저장소 루트에서 `source observability/distributed-performance/labs/env.sh`를 먼저 실행하세요.

### LAB 9-1. 다섯 번째 작업과 복제본 읽기

연결 1·2·4개일 때 마지막 작업을 비교합니다. 이어서 동일한 로그 이력에서 필요한 위치 1200과 두 재생 위치를 비교합니다. 숫자는 연습용 위치입니다. [연습 데이터와 계산 코드](../labs/study.py)

```bash
dp_lab pool
```

<!-- lab: expect match=exact -->
```text
slots=1 last_wait_ms=80 last_done_ms=100
slots=2 last_wait_ms=40 last_done_ms=60
slots=4 last_wait_ms=20 last_done_ms=40
commit=1200 replay=1180 reached=False
commit=1200 replay=1240 reached=True
```

1180에서는 아직 1200에 도달하지 않았습니다. 차이 20은 시간 단위가 아닙니다. 1240에서는 목표를 통과했습니다. 현재 읽는 복제본과 트랜잭션 스냅샷도 확인해야 합니다.

### LAB 9-2. 원인이 다른 실제 100ms 두 건 찾기

[Docker 실습](../labs/stack.md)에서 `dp_stack incident`를 실행합니다. `pool`과 `sql`에서 각각 `wait_ms`와 `sql_ms` 중 어느 쪽이 늘었나요? 앞에서는 별도 작업이 풀의 단일 연결을 점유합니다. 뒤에서는 PostgreSQL의 `pg_sleep`을 20ms에서 100ms로 바꿉니다. 복제는 [PostgreSQL 백업과 복제](../../../databases/postgresql/lessons/06-backup-replication.md)에서 이어 갑니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 여러 프로세스 | 각 풀 크기의 합만큼 DB 연결 증가 가능 | 전체 연결 예산부터 계산 |
| 실습 DB 한 대 | 복제 지연을 생성하지 않음 | 위치 비교는 예제 기록으로 한정 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 쿼리는 짧지만 결제가 늦음 | 풀 점유 또는 반환 누락 | 연결 보유 시간과 대기 수 확인 |
| 재생 위치가 충분해도 예전 값 | 오래된 스냅샷이나 캐시 | 새 읽기와 캐시 경로 대조 |

## 확인 문제

1. 연결 네 개에서 마지막 완료 시각은?
2. 획득 시간에 쿼리 실행도 들어가나요?
3. 위치 차이를 초로 환산해도 될까요?

<details markdown="1">
<summary>답과 해설</summary>

1. 20ms 대기하고 20ms를 실행해 40ms입니다.
2. 이 실습에서 획득 스팬은 연결을 받는 순간 닫힙니다.
3. 처리 속도가 달라지므로 차이만으로 경과 시간을 알 수 없습니다.

</details>

주문 응답 뒤에 남은 비동기 작업을 따라갑니다. [10 Kafka 지연](10-kafka.md) →
