# 14. 워커를 늘려도 마지막 조각이 늦는 이유

[← 13강](13-duckdb-yellowbrick-redshift.md) · [학습 순서](../learning-path.md) · [다음 비교 과제 →](../../shared/db-practice/workbook.md)

[용어 사전](../glossary.md) · [참고 문서](https://clickhouse.com/docs/engines/table-engines/special/distributed)

네 작업자에게 비용 8,1,1,1,8,1,1,1인 조각을 순서대로 나눠 줍니다. 작업자가 4명인데 가장 바쁜 한 명이 16단위를 쓰는 이유를 보고, 다음 작업을 가져오는 방식과 비교합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 의미 |
|---|---|---|
| 정적 배정 | 미리 정한 담당자 | 같은 순번의 작업자에게 비용 8짜리 조각 둘이 돌아갑니다. |
| 작업 가져오기 | 먼저 빈 작업자 | 완료 시각이 가장 빠른 작업자에게 다음 조각이 갑니다. |
| 브로드캐스트 | 작은 표 나눠 주기 | 조인에 필요한 작은 입력을 각 처리 노드에 전달합니다. |

## 2. 구조

**그림 14-1. 물리 구조: 쿼리 시작 서버의 연결 관계**

```mermaid
flowchart LR
    A["분석 앱"]
    B["쿼리 시작 서버"]
    C["a 샤드의 작업자"]
    D["b 샤드의 작업자"]
    A --> B
    B --> C
    B --> D
```

**그림 14-2. 논리 구조: 총 지연을 정하는 단계**

```mermaid
flowchart LR
    A["총 지연을 정하는 단계"]
    B["가장 늦은 작업의 완료"]
    C["마지막 결과 병합"]
    A --> B
    A --> C
```

## 3. 동작 흐름

**그림 14-3. 동작 흐름: 먼저 네 조각 배정**

```mermaid
sequenceDiagram
    participant A as 조정자
    participant B as 작업자 집합
    participant C as 대기열
    A->>B: 먼저 네 조각 배정
    B->>C: 작업을 마친 순서로 추가 요청
    C-->>B: 남은 조각 배정
    B-->>A: 작업 종료 시각 전달
    A->>A: 최장 완료 시각 비교
```

정적 방식은 같은 작업자에게 긴 조각이 몰립니다. 가져오기 방식은 한 단위 후 남은 세 작업자 중 한 명이 다음 긴 조각을 받아 완료 시각이 9가 됩니다. 비용 예측에는 통신과 캐시 손실을 포함하지 않았습니다.

## 4. 기능 한눈에

| 관찰 항목 | 명령 또는 확인할 값 |
|---|---|
| 정적 배정 | `costs[i::4]` |
| 다음 작업자 | `heapq.heapreplace(free,free[0]+work)` |
| 스레드 설정 | `SETTINGS max_threads=4` |
| 분산 조인 | `GLOBAL INNER JOIN` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　워커별 작업 배정 → 가장 늦은 워커의 누적 작업량

1. **Skydive에 요청** “이 실습에서 ‘워커별 작업 배정’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** [공통 DB 실습](../../../databases/shared/db-practice/README.md)에서 해당 엔진의 전용 절차를 여세요. 조회할 주소와 명령을 짝지은 뒤 한 요청씩 결과를 기록하세요.
3. **결과 확인** **가장 늦은 워커의 누적 작업량**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 16단위가 나온 이유는 무엇인가요?

실행기 계획 · 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비와 실행](../../shared/db-practice/README.md) · [비교 과제](../../shared/db-practice/workbook.md) · [실측 기록](../../shared/db-practice/validation.md)

저장소 루트에서 전용 환경을 활성화하고 아래 명령을 실행합니다. [실행 코드](../../shared/db-practice/lesson_model.py)에서 입력과 검증 조건을 확인하세요. 한 번의 실행에 아래 세 단계가 포함됩니다. 표의 명령은 실행 중 어느 시점에 값을 읽는지 찾는 데 사용합니다.

<!-- lab: skip reason="공통 DB 실습의 전용 실행기로 별도 검증" -->
```bash
python3 databases/shared/db-practice/run.py model
python3 databases/shared/db-practice/run.py ch
```

### LAB 14-1. 배정 비용 계산

정적 방식은 16,2,2,2입니다. 가져오기 방식의 최장 시간은 9입니다. 8짜리 두 작업을 뒤로 밀고 바뀐 완료 시각을 계산해 보세요. 전체 작업량은 같습니다.

### LAB 14-2. 동시 처리 예산

매 시점 적재와 검색이 두 개씩 들어옵니다. 슬롯 4개 중 적재에 1·2·4개를 주면 10단위 뒤 대기는 각각 (10,0), (0,0), (0,20)입니다. 미사용 슬롯을 상대편에 넘기지 않는 모형입니다.

### LAB 14-3. 실제 조인과 대조

공통 실행기에서 ch를 선택하면 작은 차원 표를 GLOBAL JOIN으로 보내고 max_threads를 1과 4로 바꿉니다. 두 경우 9,000건과 1,000건의 합계가 90,000과 10,000이어야 합니다. query_log에서 같은 initial_query_id에 대해 최초 요청과 원격 작업의 시간, 메모리, 송수신 바이트를 대조합니다. 최초 요청 시간에는 하위 작업을 기다리는 시간이 들어가므로 더하지 않습니다.

모형에서 ETL 네 조각(각 4)을 먼저 실행하면 시점 1에 도착한 두 대시보드의 대기는 15와 16입니다. 첫 조각 뒤에 두 요청을 끼우면 3과 4로 줄고 전체 종료는 18로 같습니다. 워커가 9,000건을 반환한 뒤 응답 확인을 잃어 같은 작업을 재실행하면 합산은 19,000건으로 틀립니다. 논리 작업별 최종 결과를 한 번씩 반영하면 10,000건입니다.

출력에서 대조할 값은 다음과 같습니다. 공백과 출력 순서는 달라질 수 있습니다.

```text
fixed/pull makespan 16 9
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대응 |
|---|---|---|
| 모형 시간 | 단위 비용을 실제 밀리초로 해석할 수 없습니다. | 실제 쿼리의 elapsed와 읽은 행 수를 따로 기록합니다. |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
|---|---|---|
| 스레드를 늘렸는데 지연이 비슷함 | 데이터가 한 샤드로 몰렸습니다. | `SELECT tenant,count() FROM routed GROUP BY tenant` |

## 확인 문제

1. 16단위가 나온 이유는 무엇인가요?

<details><summary>답</summary>

작업자 한 명이 8짜리 둘을 맡았습니다.

</details>

2. 브로드캐스트하면 항상 유리한가요?

<details><summary>답</summary>

차원 표가 크면 복제 전송량과 노드별 메모리가 증가합니다.

</details>

3. 워커 중단 후 먼저 볼 값은 무엇인가요?

<details><summary>답</summary>

결과의 고유 키와 금액을 대조해 부분 결과와 중복을 찾습니다.

</details>

[← 13강](13-duckdb-yellowbrick-redshift.md) · [학습 순서](../learning-path.md) · [다음 비교 과제 →](../../shared/db-practice/workbook.md)
