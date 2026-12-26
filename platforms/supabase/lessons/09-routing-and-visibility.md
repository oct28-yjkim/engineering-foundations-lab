# 09. 같은 API로 산 주문이 다른 주소에서 늦게 보이는 이유

[← 08강](08-operations.md) · [학습 순서](../learning-path.md) · [다음 비교 과제 →](../../../databases/shared/db-practice/workbook.md)

[용어 사전](../glossary.md) · [참고 문서](https://supabase.com/docs/guides/platform/read-replicas)

사용자에게 보이는 주문은 1번입니다. 3번 구매 요청을 두 번 보내면 쓰기 주소에는 1번과 3번, 재생을 멈춘 읽기 주소에는 1번만 보입니다. 다른 고객의 2번이 안 보이는 이유는 지연과 다릅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 의미 |
|---|---|---|
| 행 수준 보안 | 고객별 열람 범위 | shopper 역할은 tenant=1인 행만 읽고 쓸 수 있습니다. |
| RPC | 함수 호출 창구 | POST 요청으로 buy 함수를 실행합니다. 같은 요청 키의 중복 효과를 막습니다. |
| 풀 | 다시 쓰는 연결 | 서버 프로세스가 같아도 트랜잭션 안에서 바꾼 역할은 끝나면 돌아와야 합니다. |

## 2. 구조

**그림 9-1. 물리 구조: 쓰기 API · 읽기 API의 연결 관계**

```mermaid
flowchart LR
    A["HTTP 앱"]
    B["쓰기 API · 읽기 API"]
    C["원본 PostgreSQL"]
    D["물리 대기 서버"]
    A --> B
    B --> C
    B --> D
    C --> D
```

**그림 9-2. 논리 구조: 조회에 영향을 주는 두 조건**

```mermaid
flowchart LR
    A["조회에 영향을 주는 두 조건"]
    B["tenant 정책에 의한 제외"]
    C["WAL 적용 지연에 따른 이전 값"]
    A --> B
    A --> C
```

## 3. 동작 흐름

**그림 9-3. 동작 흐름: buy 3번을 두 번 호출**

```mermaid
sequenceDiagram
    participant A as 구매 앱
    participant B as 쓰기 API
    participant C as 읽기 API
    A->>B: buy 3번을 두 번 호출
    Note over B,C: 원본 DB에서 대기 DB로 WAL 전송, 재생 중지
    A->>C: 목록 조회
    C-->>A: 1번
    Note over B,C: 대기 DB 재생 재개
    A->>C: 목록 재조회
    C-->>A: 1번과 3번
```

호스팅 없이 두 PostgREST 인스턴스를 각각 원본과 복제본에 연결합니다. 양쪽에서 같은 익명 역할과 정책을 적용합니다. 재생이 멈춘 동안 결과가 다르면 원본에서 같은 역할로 먼저 읽고, 이어서 재생을 재개합니다.

## 4. 기능 한눈에

| 관찰 항목 | 명령 또는 확인할 값 |
|---|---|
| 쓰기 함수 | `POST /rpc/buy` |
| 사용자 조회 | `GET /purchases?select=rid&order=rid` |
| 풀에서 역할 변경 | `SET LOCAL ROLE shopper` |
| 서버 재사용 | `SELECT pg_backend_pid()` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　읽기와 쓰기에 사용한 주소 → 주문이 처음 보인 시점

1. **Skydive에 요청** “이 실습에서 ‘읽기와 쓰기에 사용한 주소’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** [공통 DB 실습](../../../databases/shared/db-practice/README.md)에서 해당 엔진의 전용 절차를 여세요. 조회할 주소와 명령을 짝지은 뒤 한 요청씩 결과를 기록하세요.
3. **결과 확인** **주문이 처음 보인 시점**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 2번이 계속 안 보이면 손실인가요?

실행기 계획 · 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비와 실행](../../../databases/shared/db-practice/README.md) · [비교 과제](../../../databases/shared/db-practice/workbook.md) · [실측 기록](../../../databases/shared/db-practice/validation.md)

저장소 루트에서 전용 환경을 활성화하고 아래 명령을 실행합니다. [실행 코드](../../../databases/shared/db-practice/lesson_su.py)에서 입력과 검증 조건을 확인하세요. 한 번의 실행에 아래 세 단계가 포함됩니다. 표의 명령은 실행 중 어느 시점에 값을 읽는지 찾는 데 사용합니다.

<!-- lab: skip reason="공통 DB 실습의 전용 실행기로 별도 검증" -->
```bash
python3 databases/shared/db-practice/run.py su
```

### LAB 9-1. 입력과 공개 행 구별

관리 권한으로 1번과 2번을 저장한 직후 사용자 조회에는 1번만 있어야 합니다. 2번은 다른 tenant 소속이라 재생이 끝난 뒤에도 보이지 않습니다.

### LAB 9-2. 재전송 검산

두 클라이언트가 3번 구매를 동시에 요청합니다. 다른 고객 명의로 요청한 삽입은 42501로 거절됩니다. 읽기 주소가 따라잡으면 양쪽에서 1과 3을 반환합니다. 전체 원장 합계는 700+900+500=2,100입니다. 같은 키에 다른 금액을 요청하는 경우는 공통 원장 모형에서 검사합니다.

### LAB 9-3. 연결 예산

API별 최대 2개로 설정합니다. 별도 Python 풀 하나에서 SET LOCAL ROLE과 반환 후 역할을 확인합니다. 같은 PID에서 두 번째 트랜잭션은 postgres여야 합니다. 호스팅의 직접 접속, 세션 풀, 트랜잭션 풀도 이 기준으로 비교합니다.

출력에서 대조할 값은 다음과 같습니다. 공백과 출력 순서는 달라질 수 있습니다.

```text
PostgREST RLS writer=[1,3] lagged=[1] recovered=[1,3] RPC attempts=2 effects=1 pool PID reused
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대응 |
|---|---|---|
| 로컬 두 주소 | 호스팅 Supavisor의 지역 선택이나 관리형 장애 조치는 포함하지 않습니다. | 직접 선택한 주소와 플랫폼이 자동 선택한 주소를 구분합니다. |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
|---|---|---|
| 복귀 뒤에도 주문이 보이지 않음 | 역할·tenant가 다르거나 다른 세션의 스냅샷을 보고 있습니다. | `SELECT current_user,pg_is_in_recovery()` |

## 확인 문제

1. 2번이 계속 안 보이면 손실인가요?

<details><summary>답</summary>

정책에 의해 제외되므로 관리 원장과 나란히 확인합니다.

</details>

2. 같은 키 재전송에서 가장 중요한 것은 무엇인가요?

<details><summary>답</summary>

실제 금액 변화가 한 번인지 확인합니다.

</details>

3. 이 실습에서 Supavisor가 실행되나요?

<details><summary>답</summary>

로컬 PostgREST와 Python 연결 풀을 사용합니다. 호스팅 동작은 별도입니다.

</details>

[← 08강](08-operations.md) · [학습 순서](../learning-path.md) · [다음 비교 과제 →](../../../databases/shared/db-practice/workbook.md)
