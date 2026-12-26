# 07. 파일을 하나 더 썼더니 매출이 왜 늘었을까?

[← 06강](06-python-operations.md) · [학습 순서](../learning-path.md) · [다음 비교 과제 →](../../shared/db-practice/workbook.md)

[용어 사전](../glossary.md) · [참고 문서](https://duckdb.org/docs/current/connect/concurrency)

첫 파일에는 두 주문의 합계 2,300이 있고 새 파일에는 주문 한 건을 추가한 누적 3,300이 있습니다. 폴더 전체를 읽으면 합계는 5,600입니다. 두 파일에 같은 주문이 들어 있기 때문입니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 의미 |
|---|---|---|
| 매크로 | 계산식 이름표 | gross에 가격과 수량을 주면 곱셈 식으로 펼쳐집니다. |
| 시퀀스 | 번호표 기계 | 41부터 시작합니다. 내보낸 시점의 다음 번호는 43입니다. |
| 파일 세대 | 판본 | 각 파일은 그때까지의 전체 목록을 담습니다. |

## 2. 구조

**그림 7-1. 물리 구조: base.duckdb의 연결 관계**

```mermaid
flowchart LR
    A["Python 세션"]
    B["base.duckdb"]
    C["v1 · v2 Parquet"]
    D["별도 복원 DB"]
    A --> B
    B --> C
    B --> D
```

**그림 7-2. 논리 구조: 파일 선택**

```mermaid
flowchart LR
    A["파일 선택"]
    B["두 세대 모두 읽기"]
    C["완료한 한 세대만 읽기"]
    A --> B
    A --> C
```

## 3. 동작 흐름

**그림 7-3. 동작 흐름: 두 주문과 뷰 저장**

```mermaid
sequenceDiagram
    participant A as 작성자
    participant B as 판매 DB
    participant C as 파일 보관함
    A->>B: 두 주문과 뷰 저장
    B->>C: 첫 누적 파일 기록
    A->>B: 세 번째 주문 입력
    B->>C: 누적 파일을 다시 내보내기
    A->>C: 두 파일을 함께 읽기
    C-->>A: 고유 키와 합계 비교
```

sales의 ID 기본값에 nextval을 연결합니다. 뷰에서 매크로를 호출하고 두 행 시점에 DB를 내보냅니다. 새 주문을 추가한 뒤 폴더 전체와 마지막 파일만 고른 경우를 비교합니다. 쓰기 연결을 닫은 뒤 두 프로세스에서 읽기 전용으로 엽니다.

## 4. 기능 한눈에

| 관찰 항목 | 명령 또는 확인할 값 |
|---|---|
| 계산식 | `CREATE MACRO gross(price,qty) AS price*qty` |
| 번호 발급 | `CREATE SEQUENCE ids START 41` |
| 복원 | `IMPORT DATABASE 'dump'` |
| 계획 확인 | `EXPLAIN SELECT * FROM sales WHERE id=41` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　파일을 추가한 뒤의 조회 대상 → 같은 주문이 집계된 횟수

1. **Skydive에 요청** “이 실습에서 ‘파일을 추가한 뒤의 조회 대상’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** [공통 DB 실습](../../../databases/shared/db-practice/README.md)에서 해당 엔진의 전용 절차를 여세요. 조회할 주소와 명령을 짝지은 뒤 한 요청씩 결과를 기록하세요.
3. **결과 확인** **같은 주문이 집계된 횟수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 고유 키가 3개면 금액도 맞나요?

실행기 계획 · 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비와 실행](../../shared/db-practice/README.md) · [비교 과제](../../shared/db-practice/workbook.md) · [실측 기록](../../shared/db-practice/validation.md)

저장소 루트에서 전용 환경을 활성화하고 아래 명령을 실행합니다. [실행 코드](../../shared/db-practice/lesson_du.py)에서 입력과 검증 조건을 확인하세요. 한 번의 실행에 아래 세 단계가 포함됩니다. 표의 명령은 실행 중 어느 시점에 값을 읽는지 찾는 데 사용합니다.

<!-- lab: skip reason="공통 DB 실습의 전용 실행기로 별도 검증" -->
```bash
python3 databases/shared/db-practice/run.py du
```

먼저 pending 디렉터리에 파일을 하나만 쓴 상태에서 2행과 2,300을 확인합니다. 나머지 한 파일을 쓰고 다시 읽으면 3행과 3,300입니다. 읽는 시점에 보이는 파일 목록이 변한 결과입니다.

### LAB 7-1. 중복 세기

와일드카드로 두 세대를 읽으면 전체 행 5개, 고유 ID 3개, 합계 5,600입니다. v2만 읽으면 3개, 3개, 3,300입니다. 운영 시에는 파일 목록과 완료 세대를 함께 기록합니다.

### LAB 7-2. 객체 복원

비어 있는 연결로 첫 내보내기 결과를 불러옵니다. 뷰 합계는 2,300이고 gross(9,3)은 27, 다음 번호는 43입니다. 두 세대가 같은 디렉터리에 있어도 복원 기준 시점은 하나입니다.

### LAB 7-3. 읽기 프로세스

두 번째 Python 프로세스도 read_only=True로 열어 같은 3건을 봅니다. ART 인덱스 후보가 있어도 작은 입력에서는 순차 스캔을 고를 수 있습니다. 01강의 정렬 조건과 함께 실제 계획을 비교합니다.

출력에서 대조할 값은 다음과 같습니다. 공백과 출력 순서는 달라질 수 있습니다.

```text
wildcard=5/3/5600 pinned=3/3/3300
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대응 |
|---|---|---|
| 동시 쓰기 | 내장 모드는 한 프로세스가 파일 쓰기를 맡습니다. | 여러 클라이언트가 필요하면 03강의 Quack 선택 경로와 비교합니다. |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
|---|---|---|
| 복원한 뷰가 원본보다 작음 | 백업 시점 뒤의 한 건이 없습니다. | `SELECT max(id),sum(total) FROM bills` |

## 확인 문제

1. 고유 키가 3개면 금액도 맞나요?

<details><summary>답</summary>

같은 키를 합계에 두 번 더할 수 있습니다.

</details>

2. 다음 번호 43은 어디 기준인가요?

<details><summary>답</summary>

주문 두 건 직후 내보낸 시점입니다.

</details>

3. 두 파일이 증분이었다면요?

<details><summary>답</summary>

키 범위와 중복 조건을 먼저 검증하고 필요한 세대만 합칩니다.

</details>

[← 06강](06-python-operations.md) · [학습 순서](../learning-path.md) · [다음 비교 과제 →](../../shared/db-practice/workbook.md)
