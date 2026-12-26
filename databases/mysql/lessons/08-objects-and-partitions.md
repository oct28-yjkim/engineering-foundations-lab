# 08. 주문 이력의 10번은 어느 파티션에 들어갈까?

[← 07강](07-production-research.md) · [학습 순서](../learning-path.md) · [다음 강의 →](09-routing-and-gtid.md)

[용어 사전](../glossary.md) · [참고 문서](https://dev.mysql.com/doc/refman/8.4/en/stored-objects.html)

요청 번호 9와 10을 넣고 중간에 한 건을 취소합니다. 남은 두 주문의 내부 번호는 1과 3입니다. 요청 번호로 나눈 이력과 자동 발급 번호가 서로 다른 이유를 추적합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 의미 |
|---|---|---|
| 생성 열 | 자동 계산 칸 | 단가와 수량을 곱해 total을 저장합니다. |
| 트리거 | 행이 바뀔 때 작동하는 규칙 | 삽입에 성공하면 함수로 금액을 구해 이력에 적습니다. |
| 이벤트 | 예약 작업 | 서버 스케줄러가 정해진 시간에 SQL을 실행합니다. |

## 2. 구조

**그림 8-1. 물리 구조: 원본 MySQL의 연결 관계**

```mermaid
flowchart LR
    A["실습 클라이언트"]
    B["원본 MySQL"]
    C["ord · history"]
    D["복제 서버"]
    A --> B
    B --> C
    B --> D
```

**그림 8-2. 논리 구조: 요청 번호 ts**

```mermaid
flowchart LR
    A["요청 번호 ts"]
    B["10 미만은 old"]
    C["10 이상은 recent에서 mid로 이동"]
    A --> B
    A --> C
```

## 3. 동작 흐름

**그림 8-3. 동작 흐름: 요청 번호 10**

```mermaid
sequenceDiagram
    participant A as 호출자
    participant B as addrow
    participant C as history
    A->>B: 요청 번호 10
    B->>C: AFTER INSERT로 금액 1400 기록
    A->>C: 취소된 주문의 기록도 조회
    C-->>A: old와 mid 각 한 건
```

가격 계산은 순수 함수 charge에 두고 쓰기는 프로시저 addrow가 맡습니다. 트리거의 이력도 같은 트랜잭션에 속합니다. ts는 이 예제에서 시간 대신 순서를 나타내는 실험용 정수입니다. LESS THAN의 상한은 포함하지 않습니다.

## 4. 기능 한눈에

| 관찰 항목 | 명령 또는 확인할 값 |
|---|---|
| 프로시저 | `CALL addrow(10)` |
| 생성 열 | `SHOW CREATE TABLE ord` |
| 파티션별 조회 | `SELECT * FROM history PARTITION(mid)` |
| 예약 작업 | `SHOW EVENTS FROM lab` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　주문 이력의 키와 파티션 경계 → 주문 10번이 들어간 파티션

1. **Skydive에 요청** “이 실습에서 ‘주문 이력의 키와 파티션 경계’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** [공통 DB 실습](../../../databases/shared/db-practice/README.md)에서 해당 엔진의 전용 절차를 여세요. 조회할 주소와 명령을 짝지은 뒤 한 요청씩 결과를 기록하세요.
3. **결과 확인** **주문 10번이 들어간 파티션**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 번호 2가 비었다면 주문을 잃었나요?

실행기 계획 · 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비와 실행](../../shared/db-practice/README.md) · [비교 과제](../../shared/db-practice/workbook.md) · [실측 기록](../../shared/db-practice/validation.md)

저장소 루트에서 전용 환경을 활성화하고 아래 명령을 실행합니다. [실행 코드](../../shared/db-practice/lesson_my.py)에서 입력과 검증 조건을 확인하세요. 한 번의 실행에 아래 세 단계가 포함됩니다. 표의 명령은 실행 중 어느 시점에 값을 읽는지 찾는 데 사용합니다.

<!-- lab: skip reason="공통 DB 실습의 전용 실행기로 별도 검증" -->
```bash
python3 databases/shared/db-practice/run.py my
```

### LAB 8-1. 원본과 이력 맞추기

삽입 두 건과 롤백 한 건 뒤 MAX(id)는 3입니다. total 합계는 2,800이고 이력은 두 행입니다. 함수 계산과 생성 열을 비교합니다.

### LAB 8-2. 경계 바꾸기

recent를 20 미만 mid와 그 이상 recent로 재구성합니다. 10번의 위치는 mid가 됩니다. 19·20을 추가한다면 각각 어디로 갈지 먼저 써 보세요. 원래 FK가 있는 주문 모델과 분리된 이력 테이블을 씁니다.

### LAB 8-3. 예약 실행 검산

1초 간격으로 같은 키를 쓰는 이벤트를 만들고 첫 행을 확인한 뒤 비활성화합니다. 중복 무시가 있어 실행 횟수와 기록 건수는 다릅니다. 복제본에서 ticks가 1행임을 확인합니다.

출력에서 대조할 값은 다음과 같습니다. 공백과 출력 순서는 달라질 수 있습니다.

```text
MySQL ids=1,3 generated=2800 old/mid=1/1 event=1
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대응 |
|---|---|---|
| 파티션 테이블의 외래 키 | InnoDB 사용자 파티셔닝은 외래 키 참조와 함께 쓸 수 없습니다. | 별도 이력 테이블에서 경계와 유지 기간을 시험합니다. |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
|---|---|---|
| 이벤트 결과가 비어 있음 | 스케줄러 또는 이벤트가 꺼져 있습니다. | `SELECT @@event_scheduler` |

## 확인 문제

1. 번호 2가 비었다면 주문을 잃었나요?

<details><summary>답</summary>

롤백으로도 번호 공백이 생깁니다. 요청 키로 검증합니다.

</details>

2. 20은 mid에 포함될까요?

<details><summary>답</summary>

상한이 20 미만이라 recent에 남습니다.

</details>

3. 이력도 롤백되나요?

<details><summary>답</summary>

이 예제는 양쪽 모두 InnoDB라 같은 트랜잭션의 변경이 함께 취소됩니다.

</details>

[← 07강](07-production-research.md) · [학습 순서](../learning-path.md) · [다음 강의 →](09-routing-and-gtid.md)
