# 09. 복제 대기가 끝나지 않으면 주문 조회를 어디로 보낼까?

[← 08강](08-objects-and-partitions.md) · [학습 순서](../learning-path.md) · [다음 비교 과제 →](../../shared/db-practice/workbook.md)

[용어 사전](../glossary.md) · [참고 문서](https://dev.mysql.com/doc/mysql-router/8.4/en/mysql-router-deploying-basic-routing.html)

복제본의 적용 스레드를 중단하고 원본에 세 번째 주문을 넣습니다. 1초 동안 기다려도 복제본에는 두 건만 있습니다. 최신 주문이 필요한 사용자를 위해 어느 주소로 다시 읽을지 결정합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 의미 |
|---|---|---|
| GTID | 거래 고유 번호 | 서버가 처리한 트랜잭션 집합을 비교하는 식별자입니다. |
| 적용 스레드 | 도착한 변경을 반영하는 작업자 | relay log를 읽고 실제 테이블에 적용합니다. |
| MySQL Router | 연결 안내 창구 | 이 구성에서는 클라이언트가 접속할 포트에 따라 서버가 정해집니다. |

## 2. 구조

**그림 9-1. 물리 구조: MySQL Router 8.4의 연결 관계**

```mermaid
flowchart LR
    A["주문 앱"]
    B["MySQL Router 8.4"]
    C["src · server_id 1"]
    D["rep · server_id 2"]
    A --> B
    B --> C
    B --> D
    C --> D
```

**그림 9-2. 논리 구조: 조회 정책**

```mermaid
flowchart LR
    A["조회 정책"]
    B["6101 원본으로 재조회"]
    C["6102 복제본에서 목표 집합 대기"]
    A --> B
    A --> C
```

## 3. 동작 흐름

**그림 9-3. 동작 흐름: 요청 12번 저장**

```mermaid
sequenceDiagram
    participant A as 앱
    participant B as src
    participant C as rep
    A->>B: 요청 12번 저장
    B->>C: 로그 전송, 적용 스레드는 이미 정지
    A->>C: 목표 GTID를 최대 1초 대기
    C-->>A: 시간 초과 1 반환
```

6101과 6102는 각각 한 서버를 가리키며 6103은 새 연결을 순환합니다. 6103은 분포 확인 전용입니다. 이 구성에서 SQL 문장별 자동 분기나 InnoDB Cluster의 자동 승격은 일어나지 않습니다.

## 4. 기능 한눈에

| 관찰 항목 | 명령 또는 확인할 값 |
|---|---|
| 연결 대상 | `SELECT @@server_id,@@server_uuid` |
| 적용 중단 | `STOP REPLICA SQL_THREAD` |
| 적용 확인 | `SELECT WAIT_FOR_EXECUTED_GTID_SET(@target,1)` |
| 불일치 조사 | `SELECT GTID_SUBTRACT(@replica,@source)` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　읽을 서버와 기다리는 GTID → 대기 종료 여부와 실제 조회한 주문

1. **Skydive에 요청** “이 실습에서 ‘읽을 서버와 기다리는 GTID’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** [공통 DB 실습](../../../databases/shared/db-practice/README.md)에서 해당 엔진의 전용 절차를 여세요. 조회할 주소와 명령을 짝지은 뒤 한 요청씩 결과를 기록하세요.
3. **결과 확인** **대기 종료 여부와 실제 조회한 주문**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 6103으로 쓰기를 보내도 될까요?

실행기 계획 · 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비와 실행](../../shared/db-practice/README.md) · [비교 과제](../../shared/db-practice/workbook.md) · [실측 기록](../../shared/db-practice/validation.md)

저장소 루트에서 전용 환경을 활성화하고 아래 명령을 실행합니다. [실행 코드](../../shared/db-practice/lesson_my.py)에서 입력과 검증 조건을 확인하세요. 한 번의 실행에 아래 세 단계가 포함됩니다. 표의 명령은 실행 중 어느 시점에 값을 읽는지 찾는 데 사용합니다.

<!-- lab: skip reason="공통 DB 실습의 전용 실행기로 별도 검증" -->
```bash
python3 databases/shared/db-practice/run.py my
```

먼저 복제 연결 전의 두 서버에 임시 테이블을 만듭니다. 주문 100건을 고객 키로 나누면 90건과 10건, 주문 번호의 홀짝으로 나누면 50건씩입니다. 서버별 처리 건수를 전체 전송 시간으로 나눠 초당 처리량을 계산합니다. p95에는 클라이언트 왕복 시간이 포함됩니다. 일반 테이블의 내구성이나 최대 처리량을 측정하는 단계는 아닙니다.

### LAB 9-1. 세 포트 비교

서버 두 대에 새 연결 12개를 순환하면 각 6건입니다. 같은 트랜잭션 중에는 연결을 갈아타지 않습니다. 읽기 전용 서버에는 쓰기 방지 설정을 둡니다.

### LAB 9-2. 적용 지연 재현

원본의 실험용 GTID 집합을 목표로 복제본에서 기다립니다. 1이면 시간 초과이므로 최신 읽기를 원본에 보냅니다. SQL_THREAD를 재개하면 0이 반환되고 세 행이 확인됩니다. 운영에서는 필요한 거래의 GTID를 추적해 관련 없는 변경을 기다리는 비용을 줄입니다.

### LAB 9-3. 쓰기 역할 전환

초기화 당시의 GTID와 원본 집합을 뺀 나머지가 없어야 합니다. 복제를 멈추고 원본을 정지해 이전 주소의 연결 실패를 확인합니다. 그 후 복제본에서 읽기 전용을 해제하고 13번을 두 번 전송합니다. 이력은 네 건의 합계 5,600입니다.

출력에서 대조할 값은 다음과 같습니다. 공백과 출력 순서는 달라질 수 있습니다.

```text
GTID timeout=1 resumed=0 writer=2 rows=4 total=5600
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대응 |
|---|---|---|
| 초기 GTID | 독립 초기화 때도 GTID가 존재할 수 있습니다. | 복제 전 집합을 따로 기록합니다. 이후의 추가 거래만 판별합니다. |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
|---|---|---|
| 지연이 계속 증가함 | 수신과 적용 중 하나가 멈췄습니다. | `SHOW REPLICA STATUS` |

## 확인 문제

1. 대기 결과 1은 성공인가요?

<details><summary>답</summary>

제한 시간 안에 적용이 끝나지 않았습니다.

</details>

2. 6103으로 쓰기를 보내도 될까요?

<details><summary>답</summary>

읽기 전용 서버도 후보라 실패할 수 있습니다.

</details>

3. 승격 직전 왜 기존 주소를 검사하나요?

<details><summary>답</summary>

이전 원본에도 계속 쓰는 상황을 막기 위해서입니다.

</details>

[← 08강](08-objects-and-partitions.md) · [학습 순서](../learning-path.md) · [다음 비교 과제 →](../../shared/db-practice/workbook.md)
