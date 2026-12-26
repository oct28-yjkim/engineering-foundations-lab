# 09. 주문을 저장했는데 읽기 서버에는 왜 보이지 않을까?

[← 08강](08-objects-and-ownership.md) · [학습 순서](../learning-path.md) · [다음 비교 과제 →](../../shared/db-practice/workbook.md)

[용어 사전](../glossary.md) · [참고 문서](https://www.postgresql.org/docs/18/warm-standby-failover.html)

새 연결 12개가 두 서버로 6개씩 갔습니다. 주문 2번을 쓴 직후 한쪽은 두 건, 다른 쪽은 한 건을 돌려줍니다. 커밋 응답과 재생 위치 사이에서 생긴 차이를 직접 좁힙니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 의미 |
|---|---|---|
| 재생 위치 | 읽은 쪽수 | standby가 WAL을 적용한 지점입니다. 같은 타임라인에서 목표 LSN과 비교합니다. |
| 풀 모드 | 좌석 반납 시점 | PgBouncer가 서버 연결을 세션 종료 또는 트랜잭션 종료 때 돌려받습니다. |
| 펜싱 | 이전 창구 폐쇄 | 승격 전에 기존 쓰기 서버에 대한 접근을 차단해 동시 쓰기를 막습니다. |

## 2. 구조

**그림 9-1. 물리 구조: HAProxy · 별도 PgBouncer 시험의 연결 관계**

```mermaid
flowchart LR
    A["클라이언트"]
    B["HAProxy · 별도 PgBouncer 시험"]
    C["p 쓰기 서버"]
    D["s 물리 대기 서버"]
    A --> B
    B --> C
    B --> D
    C --> D
```

**그림 9-2. 논리 구조: 어떤 결과가 필요한가**

```mermaid
flowchart LR
    A["어떤 결과가 필요한가"]
    B["주문 직후에는 p 또는 재생 대기"]
    C["지연을 허용하면 s"]
    A --> B
    A --> C
```

## 3. 동작 흐름

**그림 9-3. 동작 흐름: 주문 2번 저장**

```mermaid
sequenceDiagram
    participant A as 주문 앱
    participant B as p
    participant C as s
    A->>B: 주문 2번 저장
    B->>C: WAL 전송
    A->>C: 재생을 멈춘 상태에서 조회
    C-->>A: 1행
    A->>C: 재생 재개와 LSN 확인
    C-->>A: 2행과 합계 300
```

HAProxy 6001과 6002는 각각 p와 s로 연결합니다. 6003은 새 연결만 순환시킵니다. 실습에서 각 포트는 컨테이너 내부 번호입니다. PgBouncer는 별도 두 프로세스에서 비교합니다. 쓰기와 읽기 주소 결정은 앱의 책임입니다. 트랜잭션 풀의 PID가 재사용돼도 세션 상태가 보존된다고 가정하면 안 됩니다.

## 4. 기능 한눈에

| 관찰 항목 | 명령 또는 확인할 값 |
|---|---|
| 서버 식별 | `SHOW cluster_name` |
| 적용 중지 | `SELECT pg_wal_replay_pause()` |
| 재생 목표 확인 | `SELECT pg_last_wal_replay_lsn()` |
| 승격 | `SELECT pg_promote(true,30)` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　쓰기와 읽기를 보낸 서버 → 복제 진행 위치와 새 주문의 가시성

1. **Skydive에 요청** “이 실습에서 ‘쓰기와 읽기를 보낸 서버’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** [공통 DB 실습](../../../databases/shared/db-practice/README.md)에서 해당 엔진의 전용 절차를 여세요. 조회할 주소와 명령을 짝지은 뒤 한 요청씩 결과를 기록하세요.
3. **결과 확인** **복제 진행 위치와 새 주문의 가시성**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 접속 수가 같으면 최신성도 같나요?

실행기 계획 · 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비와 실행](../../shared/db-practice/README.md) · [비교 과제](../../shared/db-practice/workbook.md) · [실측 기록](../../shared/db-practice/validation.md)

저장소 루트에서 전용 환경을 활성화하고 아래 명령을 실행합니다. [실행 코드](../../shared/db-practice/lesson_pg.py)에서 입력과 검증 조건을 확인하세요. 한 번의 실행에 아래 세 단계가 포함됩니다. 표의 명령은 실행 중 어느 시점에 값을 읽는지 찾는 데 사용합니다.

<!-- lab: skip reason="공통 DB 실습의 전용 실행기로 별도 검증" -->
```bash
python3 databases/shared/db-practice/run.py pg
```

먼저 복제 연결 전의 두 서버에 임시 테이블을 만듭니다. 주문 100건을 고객 키로 나누면 90건과 10건, 주문 번호의 홀짝으로 나누면 50건씩입니다. 서버별 처리 건수를 전체 전송 시간으로 나눠 초당 처리량을 계산합니다. p95에는 클라이언트 왕복 시간이 포함됩니다. 일반 테이블의 내구성이나 최대 처리량을 측정하는 단계는 아닙니다.

### LAB 9-1. 물리 복제와 논리 구독

독립 DB sub에서 pub을 구독합니다. 구독 중지 후 원본 금액만 101로 바꾸면 구독자는 100입니다. 다시 활성화하면 101에 도달합니다. 구독을 삭제하고 원본 값을 돌린 뒤 물리 대기 서버를 새로 만듭니다. DDL과 시퀀스 값은 별도 이관 대상으로 기록합니다.

### LAB 9-2. 읽기 직전의 기준

대기 서버의 재생을 멈추고 주문 2번을 저장합니다. p=2, s=1을 확인한 뒤 재생을 재개하고 목표 LSN 이상에서 300을 읽습니다. 다음 주문에는 동기 대기 서버와 remote_apply를 함께 설정해 응답 직후 3건을 확인합니다. 대기 상한은 10초입니다.

### LAB 9-3. 주소 전환과 재시도

p를 정지한 뒤 이전 주소로 새 연결이 실패해야 합니다. s를 승격하고 앱의 쓰기 대상을 s로 바꿉니다. 4번 주문을 두 번 보내도 PK 충돌 처리가 한 번만 반영합니다. 원래 p를 다시 켜기 전에는 새 타임라인 기준으로 재구축해야 합니다. 자동 장애 조치는 별도 범위입니다.

출력에서 대조할 값은 다음과 같습니다. 공백과 출력 순서는 달라질 수 있습니다.

```text
replay paused=1 primary=2 resumed=2 remote_apply=3
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대응 |
|---|---|---|
| 승격 뒤 타임라인 분기 | 다른 계보의 LSN 숫자만으로는 최신성을 알 수 없습니다. | 서버 식별자와 타임라인, 승인된 ID를 함께 대조합니다. |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
|---|---|---|
| 동기 커밋 지연 | 선택한 대기 서버가 응답하지 않습니다. | `SELECT state,sync_state,flush_lsn,replay_lsn FROM pg_stat_replication` |

## 확인 문제

1. 접속 수가 같으면 최신성도 같나요?

<details><summary>답</summary>

접속 분포는 재생 위치를 보장하지 않습니다.

</details>

2. PID가 같다는 건 무엇을 뜻하나요?

<details><summary>답</summary>

같은 서버 프로세스를 재사용했다는 뜻입니다. 역할이나 쓰기 자격은 따로 확인합니다.

</details>

3. 전환 시간은 언제 끝나나요?

<details><summary>답</summary>

새 쓰기와 재조회까지 통과한 시점입니다.

</details>

[← 08강](08-objects-and-ownership.md) · [학습 순서](../learning-path.md) · [다음 비교 과제 →](../../shared/db-practice/workbook.md)
