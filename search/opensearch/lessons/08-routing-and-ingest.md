# 08. 검색 결과 열두 건과 입력 오류 한 건을 어떻게 구별할까?

[← 07강](07-incident-drills.md) · [학습 순서](../learning-path.md) · [다음 비교 과제 →](../../../databases/shared/db-practice/workbook.md)

[용어 사전](../glossary.md) · [참고 문서](https://docs.opensearch.org/3.9/search-plugins/searching-data/search-shard-routing/)

주문 열세 건 중 하나에는 가격 대신 oops가 들어 있습니다. 정상 인덱스의 검색 결과가 열두 건이면 한 건을 잃었을까요? 실패 문서의 위치와 정상 문서가 지나간 샤드 수를 따로 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 의미 |
|---|---|---|
| ingest 파이프라인 | 입고 검사 | 저장 전에 price를 정수로 바꾸고 실패한 문서의 목적지를 바꿉니다. |
| 조정 노드 | 접수 창구 | coord는 데이터나 관리자 역할을 맡지 않고 요청과 응답을 조정합니다. |
| 영역 인식 | 서로 다른 보관 장소 | 샤드 사본을 배치할 때 zone 속성을 사용합니다. |

## 2. 구조

**그림 8-1. 물리 구조: 직접 · HAProxy · coord의 연결 관계**

```mermaid
flowchart LR
    A["검색 앱"]
    B["직접 · HAProxy · coord"]
    C["east 데이터 노드"]
    D["west 데이터 노드"]
    A --> B
    B --> C
    B --> D
```

**그림 8-2. 논리 구조: price 변환 결과**

```mermaid
flowchart LR
    A["price 변환 결과"]
    B["성공하면 orders"]
    C["실패하면 bad에 사유와 저장"]
    A --> B
    A --> C
```

## 3. 동작 흐름

**그림 8-3. 동작 흐름: price에 oops 전달**

```mermaid
sequenceDiagram
    participant A as 입력 앱
    participant B as 파이프라인
    participant C as bad 인덱스
    A->>B: price에 oops 전달
    B->>C: on_failure로 전달
    A->>C: 문서 12번 조회
    C-->>A: invalid_price 확인
```

주문 번호는 0부터 시작합니다. 0부터 11까지는 정수 가격이 되고 12번은 오류 인덱스로 갑니다. 모든 요청에 같은 vip 값을 써서 정상 문서가 한 샤드로 몰리게 합니다. 검색 대상 수와 반환 ID 수가 다른 것을 확인하세요.

## 4. 기능 한눈에

| 관찰 항목 | 명령 또는 확인할 값 |
|---|---|
| 처리기 | `PUT /_ingest/pipeline/price` |
| 저장 위치 | `GET /_cat/shards/orders?v` |
| 배치 거절 사유 | `POST /_cluster/allocation/explain` |
| 별칭 | `GET /_alias/live` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　적재와 조회를 실행한 시점 → 원본과 검색 결과에서 다른 ID

1. **Skydive에 요청** “이 실습에서 ‘적재와 조회를 실행한 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** [공통 DB 실습](../../../databases/shared/db-practice/README.md)에서 해당 엔진의 전용 절차를 여세요. 조회할 주소와 명령을 짝지은 뒤 한 요청씩 결과를 기록하세요.
3. **결과 확인** **원본과 검색 결과에서 다른 ID**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 검색 파이프라인으로도 입력 오류를 분리하나요?

실행기 계획 · 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비와 실행](../../../databases/shared/db-practice/README.md) · [비교 과제](../../../databases/shared/db-practice/workbook.md) · [실측 기록](../../../databases/shared/db-practice/validation.md)

저장소 루트에서 전용 환경을 활성화하고 아래 명령을 실행합니다. [실행 코드](../../../databases/shared/db-practice/lesson_os.py)에서 입력과 검증 조건을 확인하세요. 한 번의 실행에 아래 세 단계가 포함됩니다. 표의 명령은 실행 중 어느 시점에 값을 읽는지 찾는 데 사용합니다.

<!-- lab: skip reason="공통 DB 실습의 전용 실행기로 별도 검증" -->
```bash
python3 databases/shared/db-practice/run.py os
```

### LAB 8-1. 처리 결과 검산

bad에서 routing=vip를 지정해 12번의 reason을 읽습니다. orders의 각 샤드에는 east와 west에 한 벌씩 있어야 합니다. 사본까지 더해서 원본 문서를 24건으로 세지 않습니다.

### LAB 8-2. 여섯 조건 비교

직접 접속·공용 LB·조정 전용 노드에서 전체 검색과 vip 검색을 각각 20회 실행합니다. 전체는 2샤드, 지정 검색은 1샤드를 조회합니다. 두 경우 모두 ID 0`11, 실패 샤드 0, 시간 초과 없음이 통과 기준입니다. hits 출력의 키는 대상 샤드 수입니다.

세 경로마다 별도 인덱스를 만들고 Bulk 요청 5개에 8건씩 보냅니다. HTTP 응답과 함께 개별 항목의 201 상태도 확인합니다. 같은 라우팅 키를 사용해 기본 샤드의 문서 수는 0과 40입니다. 프록시의 연결 분배 수와 나란히 적습니다.

### LAB 8-3. 배치 실패와 전환

trial의 배치 영역을 east만 허용하면 주 샤드와 사본을 함께 둘 수 없어 yellow가 됩니다. 필터를 해제해 green을 확인합니다. 템플릿으로 archive-1을 만들고 쓰기를 멈춘 상태에서 재입력한 뒤 live를 전환하고 원복합니다. 매번 12건을 확인합니다.

출력에서 대조할 값은 다음과 같습니다. 공백과 출력 순서는 달라질 수 있습니다.

```text
ingest=12 bad=1 all/vip=2/1 trial=yellow->green alias=orders->archive-1->orders
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대응 |
|---|---|---|
| 같은 호스트의 두 zone | 실제 영역 장애를 재현하지 않습니다. | 정책 거절 사유와 실제 호스트 내성을 구분합니다. |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
|---|---|---|
| green인데 특정 검색이 느림 | 같은 routing 값에 입력이 집중됩니다. | `GET /orders/_search_shards?routing=vip` |

## 확인 문제

1. 검색 파이프라인으로도 입력 오류를 분리하나요?

<details><summary>답</summary>

입력 처리는 ingest 단계에 둡니다.

</details>

2. 오류 인덱스에 12번이 없으면 무엇을 보나요?

<details><summary>답</summary>

원래 요청의 routing 값과 on_failure 결과를 확인합니다.

</details>

3. 별칭만 바꾸면 복사 중 변경도 옮겨지나요?

<details><summary>답</summary>

추가 변경은 별도 수집해야 합니다. 이번에는 쓰기를 멈춰 경계를 고정합니다.

</details>

[← 07강](07-incident-drills.md) · [학습 순서](../learning-path.md) · [다음 비교 과제 →](../../../databases/shared/db-practice/workbook.md)
