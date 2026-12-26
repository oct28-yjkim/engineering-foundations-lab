# 08. 주문 3번은 사라졌는데 다음 번호는 왜 4번일까?

[← 07강](07-operations.md) · [학습 순서](../learning-path.md) · [다음 강의 →](09-routing-and-replay.md)

[용어 사전](../glossary.md) · [참고 문서](https://www.postgresql.org/docs/18/ddl-partitioning.html)

요청 두 건을 저장한 뒤 세 번째 삽입을 취소합니다. 주문과 변경 이력은 각각 두 건으로 돌아가지만 번호 발급기는 3을 기억합니다. 이제 같은 표를 보는 두 뷰가 왜 서로 다른 행 수를 돌려주는지도 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 의미 |
|---|---|---|
| 시퀀스 | 접수 번호표 | IDENTITY가 부르는 번호 발급기. nextval에서 소비한 번호는 롤백해도 돌아오지 않습니다. |
| 도메인 | 입력 규격 | cents는 음수를 거부하고 stage 열은 열거형의 허용 상태만 받습니다. |
| 구체화 뷰 | 마감한 장부 | 일반 뷰는 조회 시 쿼리를 실행하고 구체화 뷰는 마지막 갱신 결과를 보관합니다. |

## 2. 구조

**그림 8-1. 물리 구조: PostgreSQL 18의 연결 관계**

```mermaid
flowchart LR
    A["주문 세션"]
    B["PostgreSQL 18"]
    C["small · big 파티션"]
    D["변경 이력과 daily 집계"]
    A --> B
    B --> C
    B --> D
```

**그림 8-2. 논리 구조: tenant가 1인가 10인가**

```mermaid
flowchart LR
    A["tenant가 1인가 10인가"]
    B["1은 small에 저장"]
    C["10은 big에 저장"]
    A --> B
    A --> C
```

## 3. 동작 흐름

**그림 8-3. 동작 흐름: 3번째 주문 삽입**

```mermaid
sequenceDiagram
    participant A as 작성자
    participant B as orders
    participant C as 변경 이력
    A->>B: 3번째 주문 삽입
    B->>C: 행 트리거로 이력 추가
    A->>B: 트랜잭션 롤백
    B->>C: 같은 트랜잭션의 이력 취소
    B-->>A: 두 테이블 모두 2행
```

먼저 1과 10을 입력해 경계 10이 어느 파티션에 들어가는지 봅니다. 금액은 수량과 단가로 계산합니다. pay 프로시저와 수량 수정은 각각 트리거를 한 번 실행합니다. 반면 daily에는 REFRESH 전까지 1,400이 보입니다. 고유 인덱스를 만든 뒤 동시 갱신을 요청하면 2,100이 됩니다.

## 4. 기능 한눈에

| 관찰 항목 | 명령 또는 확인할 값 |
|---|---|
| 번호와 물리 위치 | `SELECT tableoid::regclass,id,total FROM orders ORDER BY id` |
| 롤백 뒤 상태 | `SELECT last_value FROM orders_id_seq` |
| 구체화 뷰 갱신 | `REFRESH MATERIALIZED VIEW CONCURRENTLY daily` |
| 뷰 권한 | `SET ROLE reader` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　주문 행과 그 행을 담은 객체 → 삭제 전후의 물리 공간과 조회 결과

1. **Skydive에 요청** “이 실습에서 ‘주문 행과 그 행을 담은 객체’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** [공통 DB 실습](../../../databases/shared/db-practice/README.md)에서 해당 엔진의 전용 절차를 여세요. 조회할 주소와 명령을 짝지은 뒤 한 요청씩 결과를 기록하세요.
3. **결과 확인** **삭제 전후의 물리 공간과 조회 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 주문 수량만 바꾸면 daily가 바뀌나요?

실행기 계획 · 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비와 실행](../../shared/db-practice/README.md) · [비교 과제](../../shared/db-practice/workbook.md) · [실측 기록](../../shared/db-practice/validation.md)

저장소 루트에서 전용 환경을 활성화하고 아래 명령을 실행합니다. [실행 코드](../../shared/db-practice/lesson_pg.py)에서 입력과 검증 조건을 확인하세요. 한 번의 실행에 아래 세 단계가 포함됩니다. 표의 명령은 실행 중 어느 시점에 값을 읽는지 찾는 데 사용합니다.

<!-- lab: skip reason="공통 DB 실습의 전용 실행기로 별도 검증" -->
```bash
python3 databases/shared/db-practice/run.py pg
```

### LAB 8-1. 발급 이력과 업무 이력

변경 이력이 4건이 되는 과정을 세어 보세요. 최초 입력 2건에 결제와 수량 수정이 더해집니다. 취소된 삽입과 음수 단가는 남지 않습니다. 실행 결과의 sequence_after_rollback은 음수 입력을 시도하기 전에 읽습니다.

### LAB 8-2. 호출자와 소유자

reader로 bills와 private_bills를 각각 조회합니다. 이 예의 소유자는 슈퍼유저이고 reader에는 tenant=1만 보이는 정책이 있습니다. 일반 뷰는 2행, security_invoker 뷰는 1행입니다. 실제 서비스에서는 소유자와 호출자의 권한을 모두 검토하세요.

### LAB 8-3. 실행 계획과 원격 테이블

EXPLAIN에서 tenant=10이면 big만 남습니다. postgres_fdw는 같은 실험 서버로 새 연결을 열어 mirror에서 100을 읽습니다. 이후 독립 서버 sub로 연결을 바꿔 125를 읽고 Remote SQL의 WHERE 절을 확인합니다. 접속 불가 포트로 바꾸면 외부 조회가 실패해도 로컬 events에서는 여전히 100을 읽을 수 있습니다.

출력에서 대조할 값은 다음과 같습니다. 공백과 출력 순서는 달라질 수 있습니다.

```text
role_rows=2/1 totals=1400->2100 changes=4 sequence_after_rollback=3 pruned=small
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대응 |
|---|---|---|
| 고유성 범위 | 파티션 키가 tenant라서 기본 키는 (tenant,id)입니다. | 전역 주문 키가 필요하면 별도 원장을 설계합니다. |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
|---|---|---|
| 뷰를 통해 다른 고객의 행이 보임 | 소유자 권한과 행 정책 적용 대상이 다릅니다. | `SELECT current_user,session_user` |

## 확인 문제

1. 취소된 번호를 다시 쓰나요?

<details><summary>답</summary>

사용하지 않습니다. 연속 번호를 업무 건수로 쓰지 않습니다.

</details>

2. 주문 수량만 바꾸면 daily가 바뀌나요?

<details><summary>답</summary>

갱신하기 전에는 이전 합계가 남습니다.

</details>

3. 파티션 두 개는 장애 영역 두 개인가요?

<details><summary>답</summary>

한 서버에 있는 두 테이블입니다. 같은 서버 중단의 영향을 받습니다.

</details>

[← 07강](07-operations.md) · [학습 순서](../learning-path.md) · [다음 강의 →](09-routing-and-replay.md)
