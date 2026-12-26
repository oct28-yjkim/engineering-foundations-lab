# 08. 접수 서버는 균등한데 왜 한 샤드만 바쁠까?

[← 07강](07-operations.md) · [학습 순서](../learning-path.md) · [다음 비교 과제 →](../../shared/db-practice/workbook.md)

[용어 사전](../glossary.md) · [참고 문서](https://clickhouse.com/docs/engines/table-engines/special/distributed)

로드 밸런서에 12번 연결하면 네 대에 3번씩 도착합니다. 그런데 고객 키로 나눈 10,000건 중 9,000건은 a로 갑니다. 전송이 멈추면 성공 응답이 온 주문조차 목적지에서 보이지 않을 수 있습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 의미 |
|---|---|---|
| 샤드 | 담당 구역 | 분산 키로 고른 데이터 묶음입니다. 같은 샤드의 두 서버가 같은 행을 저장합니다. |
| Keeper | 합의 장부 | 세 프로세스가 복제 조정에 필요한 메타데이터를 관리합니다. 과반은 둘입니다. |
| 분산 DDL | 여러 지점에 보내는 변경 지시 | ON CLUSTER 작업의 노드별 상태를 확인하고 실제 열 정의도 대조합니다. |

## 2. 구조

**그림 8-1. 물리 구조: a1 · a2 및 b1 · b2의 연결 관계**

```mermaid
flowchart LR
    A["HAProxy"]
    B["a1 · a2 및 b1 · b2"]
    C["각 샤드의 복제 테이블"]
    D["Keeper k1 · k2 · k3"]
    A --> B
    B --> C
    B --- D
```

**그림 8-2. 논리 구조: Distributed가 tenant로 정한 목적지**

```mermaid
flowchart LR
    A["Distributed가 tenant로 정한 목적지"]
    B["a1과 a2에 동일한 9000행"]
    C["b1과 b2에 동일한 1000행"]
    A --> B
    A --> C
```

## 3. 동작 흐름

**그림 8-3. 동작 흐름: 10001번 입력**

```mermaid
sequenceDiagram
    participant A as 적재 앱
    participant B as a1 전송 큐
    participant C as b 샤드
    A->>B: 분산 전송 일시 정지
    A->>B: 10001번 입력
    B-->>A: 큐에 보관한 뒤 응답
    A->>C: b1을 직접 조회
    C-->>A: 도착 전 0행
    A->>B: 전송 재개와 FLUSH
    B->>C: 10001번 전달
```

논리 테이블 routed에 들어온 행은 tenant에 따라 orders로 전달됩니다. internal_replication을 켜서 한 사본에 보낸 뒤 ReplicatedMergeTree가 같은 샤드의 다른 사본에 반영합니다. 동기 전송부터 확인한 다음 마지막 한 행은 비동기 큐에 보류합니다.

## 4. 기능 한눈에

| 관찰 항목 | 명령 또는 확인할 값 |
|---|---|
| 스키마 전파 | `ALTER TABLE orders ON CLUSTER fleet ADD COLUMN arrived UInt8 DEFAULT 1` |
| 전송 대기 | `SELECT database,table,data_files FROM system.distribution_queue` |
| 복제 상태 | `SELECT is_readonly,queue_size FROM system.replicas` |
| 전송 재개 | `SYSTEM START DISTRIBUTED SENDS routed` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　요청을 받은 서버와 데이터를 담은 샤드 → 서버별 접수량과 샤드별 저장량

1. **Skydive에 요청** “이 실습에서 ‘요청을 받은 서버와 데이터를 담은 샤드’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** [공통 DB 실습](../../../databases/shared/db-practice/README.md)에서 해당 엔진의 전용 절차를 여세요. 조회할 주소와 명령을 짝지은 뒤 한 요청씩 결과를 기록하세요.
3. **결과 확인** **서버별 접수량과 샤드별 저장량**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 노드 4대에 3건씩 왔는데 왜 a가 더 클까요?

실행기 계획 · 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비와 실행](../../shared/db-practice/README.md) · [비교 과제](../../shared/db-practice/workbook.md) · [실측 기록](../../shared/db-practice/validation.md)

저장소 루트에서 전용 환경을 활성화하고 아래 명령을 실행합니다. [실행 코드](../../shared/db-practice/lesson_ch.py)에서 입력과 검증 조건을 확인하세요. 한 번의 실행에 아래 세 단계가 포함됩니다. 표의 명령은 실행 중 어느 시점에 값을 읽는지 찾는 데 사용합니다.

<!-- lab: skip reason="공통 DB 실습의 전용 실행기로 별도 검증" -->
```bash
python3 databases/shared/db-practice/run.py ch
```

### LAB 8-1. 네 서버와 두 샤드

DDL 결과 네 줄에서 예외 코드를 확인하고 모든 노드의 system.columns를 검사합니다. 행 수는 9,000과 1,000입니다. system.parts의 활성 바이트는 각 서버에서 읽으세요. 2사본의 실제 디스크와 논리 합계를 구분합니다.

### LAB 8-2. 서버 중단과 재합류

a2를 멈춘 뒤 late 열을 비동기로 추가합니다. system.distributed_ddl_queue에서 완료한 서버가 세 개인지 확인한 뒤 k3도 멈춥니다. 복귀하면 완료 수가 네 개가 되고 모든 서버에 열이 있어야 합니다. a1의 로컬 쓰기 한 건은 Keeper 둘이 살아 있는 조건에서 성공합니다. 복귀 후 a2에도 9,001행이 있어야 합니다. 처음 적재한 2사본 확인 조건과 이 로컬 쓰기의 성공 조건을 구분합니다.

### LAB 8-3. 응답과 도착 분리

분산 전송을 멈춘 뒤 10001번을 넣으면 큐에 파일이 있고 b1에는 0행입니다. 전송을 재개하고 FLUSH한 뒤 10,002행·고유 ID 10,002개·합계 100,020을 맞춥니다.

기존 서버 a1, b1, b2를 별도 3샤드·1사본 배치로 재사용합니다. 새 표는 0행입니다. 원본 쓰기를 멈춘 상태로 ID 10000 이상 두 건부터 넣고 이전 행을 복사하면 주문 번호 기준으로 각각 3,334행입니다. EXCEPT로 원본에만 있는 행이 없음을 확인하고 원래 경로로 다시 읽습니다. 온라인 이중 쓰기 중의 전환은 포함하지 않습니다.

Keeper 두 대를 중단한 단계에서는 읽기 전용 상태를 확인하고 복구 뒤 거부된 10002번이 남지 않았는지 검사합니다.

출력에서 대조할 값은 다음과 같습니다. 공백과 출력 순서는 달라질 수 있습니다.

```text
shards {'a': 9001, 'b': 1001} row/unique/sum 10002 10002 100020
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대응 |
|---|---|---|
| 한 호스트에서 프로세스 7개 | 한 장비가 꺼지면 모두 멈춥니다. | 샤드마다 사본을 나누고 세 투표자를 독립 장애 영역에 둔 배치표를 작성합니다. |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
|---|---|---|
| 전송이 끝났는데 합계가 두 배 | 같은 샤드의 사본을 각각 더했습니다. | `SELECT count(),uniqExact(id),sum(amount) FROM routed` |

## 확인 문제

1. 노드 4대에 3건씩 왔는데 왜 a가 더 클까요?

<details><summary>답</summary>

접수 연결은 순환해도 저장 위치는 tenant 키로 정합니다.

</details>

2. Keeper 하나만 남으면 어떻게 되나요?

<details><summary>답</summary>

세 투표자의 과반을 잃습니다. 세션이 만료된 후 복제 테이블이 읽기 전용으로 바뀌는지 봅니다.

</details>

3. 세 번째 샤드를 추가하면 기존 행도 이동하나요?

<details><summary>답</summary>

과거 행을 별도로 옮겨야 합니다. 새 테이블에 키 범위별로 복사한 뒤 전환 전후 ID를 비교합니다.

</details>

[← 07강](07-operations.md) · [학습 순서](../learning-path.md) · [다음 비교 과제 →](../../shared/db-practice/workbook.md)
