# RAG 37. 선물로 받은 책에 어떤 판매자의 규정이 적용될까요?

[← 36편](36-sql.md) · [RAG 60편 목차](../README.md) · [38편 →](38-graph.md)

선물 받은 책의 포장에는 판매자 이름이 없습니다. 선물 번호 G7은 있는데 판매자별 반품 규정은 두 종류입니다. 바로 규정부터 검색하면 누구의 약관을 읽어야 할지 모릅니다.

**8부 · 여러 자료를 연결하는 검색　|　다단계 검색** · [실습 결과 바로 보기](#rag-results)

## 1. 한 단계의 결과가 다음 검색의 키가 됩니다 { #1-쉬운-말로-먼저 }

다단계 검색은 첫 질문을 작은 조회로 나누고 앞의 결과를 다음 입력으로 사용합니다. 여기서는 선물 번호로 원주문을 찾고 원주문에서 판매자와 규정 버전을 읽습니다. 이름이 같은 판매자가 있어도 고유 ID가 다르면 구별할 수 있습니다.

## 2. 구조

**그림 37-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["선물 조회 API"] --- Y["주문 저장소"]
    Y --- Z["판매자별 약관"]
    end
```

**그림 37-2. 논리 구조: 경로가 완성된 근거**

```mermaid
flowchart LR
    A["선물 번호"] --> B["원주문과 판매자 확인"]
    A --> C["판매자별 규정 버전 확인"]
    B --> D["경로가 완성된 근거"]
    C --> D
```

## 3. 동작 흐름

연결을 따라가며 사용한 키를 남깁니다. 어느 단계든 후보가 없거나 한 건으로 좁혀지지 않으면 멈춥니다. 여러 주문이 합쳐진 선물은 상품 행까지 특정해야 합니다.

**그림 37-3. 동작 흐름: 해당 조항만 선택**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 다단계 검색
    participant C as 결과
    A->>B: 선물에서 원주문 조회
    B->>B: 판매자와 버전 확인
    B->>C: 해당 조항만 선택
```

## 4. LAB

원주문 하나가 누락된 경우를 넣어 보세요.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
gift = {"G7": "O1", "G8": "O9"}
orders = {"O1": ("S2", 2)}
rules = {("S1", 2): 7, ("S2", 2): 3}
for g in gift:
    order = gift[g]
    seller_version = orders.get(order)
    print(g, order, seller_version, rules.get(seller_version, "보류"))
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
G7 O1 ('S2', 2) 3
G8 O9 None 보류
```

G7은 판매자 S2의 버전 2로 이어집니다. G8은 원주문을 확인하지 못합니다. 규정 저장소에 답이 존재해도 이 고객에게 적용할 근거는 아직 없습니다.

</details>

## 5. 제약과 점검 방법

중간 키가 틀리면 뒤의 조회가 모두 성공해도 틀린 답이 나옵니다. 단계별로 연결의 근거와 접근 범위를 검증하고 고객에게 원주문자의 개인정보가 보이지 않게 합니다.

## 확인 문제

<details>
<summary>이 문제에 그래프 DB가 꼭 필요할까요?</summary>
<p>관계가 고정되고 짧다면 SQL 조인이나 사전 조회로 충분합니다. 경로가 다양하고 길이가 달라지면 그래프 탐색과 비교해 보세요.</p>
</details>

## 더 읽기

[버전별 규정 검색](../../rag-evaluation/lessons/01-metadata.md) · [관계와 경로 탐색](../../../databases/neo4j/lessons/04-paths.md)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>선물의 원주문에서 찾은 판매자와 반품 기한</summary>

선물 번호로 원주문을 찾고, 원주문에서 판매자와 규정 버전을 읽어 기한을 확인합니다. 각 줄에 조회 경로를 순서대로 표시했습니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 선물 G7 | `G7 O1 ('S2', 2) 3` | O1이 가리키는 판매자 S2와 버전 2가 모두 맞아 3일을 찾았습니다. |
| 선물 G8 | `G8 O9 None 보류` | O9에 대응하는 주문 기록이 없어 판매자와 버전을 얻지 못했습니다. None은 이 연결이 끊긴 자리입니다. |

O9를 판매자 S1, 버전 2로 등록해 보세요. G8은 같은 버전이어도 판매자가 달라 7일이 나옵니다.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 36편](36-sql.md) · [RAG 60편 목차](../README.md) · [38편 →](38-graph.md)
