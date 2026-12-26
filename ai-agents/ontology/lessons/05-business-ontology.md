# 05. 비즈니스 온톨로지 — 객체·링크·행동으로 업무를 모델링

[← 04 SHACL 검증](04-shacl-validation.md) · [학습 순서](../learning-path.md) · [다음: 06 온톨로지 기반 에이전트 →](06-ontology-agent.md)

[용어 사전](../glossary.md#비즈니스-온톨로지) · [Palantir Ontology 핵심 개념](https://palantir.com/docs/foundry/ontology/core-concepts/) · [Palantir Action types](https://www.palantir.com/docs/foundry/action-types/overview/) · [W3C R2RML](https://www.w3.org/TR/r2rml/) · [W3C PROV-O](https://www.w3.org/TR/prov-o/)

주문의 현재 상태를 읽는 일과 상태를 바꾸는 일에는 서로 다른 규칙이 필요합니다. 주문과 고객을 **객체**로, 둘의 관계를 **링크**로 나타냅니다. 상태 변경은 허용된 **행동**을 거쳐 실행하고 누가 바꿨는지 기록합니다.

이 강의를 마치면:

- Palantir 온톨로지의 Object type·Link type·Action type·Function을 W3C 표준(RDF·SHACL·SPARQL·PROV-O)으로 어떻게 구현할 수 있는지 대응표로 설명합니다.
- CSV 두 개를 온톨로지 개체로 매핑하고, 관문 검증으로 원본 시스템의 실수를 찾습니다.
- 행동 하나를 "입력 → 실행 조건 → 변경 → 검증 → 저장 + 감사" 순서로 실행·거절해 보고, 새 행동을 직접 정의합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 | 이 코스 구현 |
| --- | --- | --- | --- |
| Object type (객체 유형) | 명사 | 고객, 주문처럼 같은 종류의 객체에 공통으로 적용할 틀입니다. | `owl:Class` (`shop:Order`) |
| Property (속성) | 형용사 | 주문 상태처럼 객체 하나의 특징을 나타내는 값입니다. | `owl:DatatypeProperty` (`shop:status`) |
| Link type (링크 유형) | 관계 | 주문과 주문한 고객처럼 두 객체를 잇는 관계의 종류입니다. | `owl:ObjectProperty` (`shop:placedBy`) |
| Action type (행동 유형) | 동사 | 객체·속성·링크를 함께 바꾸는 정의된 변경 묶음 | `shop:Action` + SPARQL ASK/UPDATE + SHACL (`shop-actions.ttl`) |
| Function (함수) | 계산 규칙 | 입력을 받아 객체 기반 결과를 계산하는 로직 | SPARQL CONSTRUCT·SELECT (03강 `delayedFor`) |
| Interface (인터페이스) | 공통 양식 | 여러 객체 유형이 공유하는 구조 | 상위 클래스 (`shop:Party`) |
| 매핑 계층 | 번역기 | 표의 열 → 온톨로지 속성 대응 | `map_csv.py` (표준은 R2RML·RML) |
| 감사 기록 | 결재 대장 | 누가·언제·어떤 행동을·어떤 입력으로 | PROV-O 트리플 (`$ONT_STATE/audit.ttl`) |

정의 원문은 [Palantir 핵심 개념](https://palantir.com/docs/foundry/ontology/core-concepts/)을 따릅니다. 예를 들어 Action type은 "사용자가 함께 적용할 수 있는 객체·속성값·링크 편집의 묶음과, 제출 시 실행되는 부수 효과의 정의"입니다. Palantir는 상용 플랫폼이고 이 코스는 **같은 역할을 오픈 표준으로 직접 만들어 원리를 보는** 방식입니다.

## 2. 구조: 업무 온톨로지 4계층

**그림 5-1. 논리 구조: 업무 온톨로지 4계층**

```mermaid
flowchart TB
    subgraph SRC["원본 시스템"]
        CSV1["customers.csv"]
        CSV2["orders.csv"]
        DB["(운영 DB)"]
    end
    subgraph MAP["매핑 계층"]
        M["열 → 속성 대응표<br/>map_csv.py · R2RML"]
        GATE["관문 검증<br/>SHACL, 추론 없이"]
    end
    subgraph SEM["의미 계층"]
        OBJ["객체·링크<br/>shop-ontology.ttl"]
        FN["함수·파생 지표<br/>CONSTRUCT"]
    end
    subgraph KIN["행동 계층"]
        ACT["행동 유형<br/>shop-actions.ttl"]
        RUN["실행기 actions.py<br/>조건 → 변경 → 검증"]
        AUD["감사 기록<br/>PROV-O"]
    end
    CSV1 --> M
    CSV2 --> M
    DB -.-> M
    M --> GATE --> OBJ
    OBJ --> FN
    ACT --> RUN
    RUN -->|"SPARQL UPDATE"| OBJ
    RUN --> AUD
```

**물리 구조: 해당 없음** — 업무 모델 설계 강의입니다. 실행 위치는 실행 위치는 [00 개요의 물리 구조](00-overview-first-graph.md)에서 다룹니다.

| 계층 | 질문 | 실패하면 |
| --- | --- | --- |
| 매핑 | 원본의 한 행이 어떤 객체 몇 개가 되나 | 같은 사람이 두 객체로, 숫자가 문자열로 |
| 관문 검증 | 받아들여도 되는 데이터인가 | 원본 시스템의 실수가 그래프에 퍼짐(02강 추론 사고) |
| 의미 | 단어의 뜻과 관계가 맞나 | 에이전트가 엉뚱한 쿼리를 씀 |
| 행동 | 누가 어떤 조건에서 무엇을 바꿀 수 있나 | 규칙을 우회한 변경, 추적 불가 |

## 3. 동작 흐름: 행동 하나가 실행되는 순서

`shop:IssueDelayCoupon`(배송 지연 보상 쿠폰 발급) 정의는 `labs/data/shop-actions.ttl`에 있습니다.

**그림 5-2a. 동작 흐름: 입력과 실행 조건 확인**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자/에이전트
    participant R as actions.py
    participant G as 작업 그래프 (state.ttl)
    U->>R: run IssueDelayCoupon order=o-1002 amount=5000
    R->>R: ① 입력 타입: o-1002는 Order? 5000은 integer?
    R->>G: ② 실행 조건 ASK: SHIPPED, 약속일 < 기준일, 배송완료 없음, 쿠폰 없음
    G-->>R: true
```

실행 조건을 통과하면 먼저 그래프 사본에 변경을 적용합니다.

**그림 5-2b. 동작 흐름: 사본을 검증한 뒤 변경 기록 저장**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자/에이전트
    participant R as actions.py
    participant G as 작업 그래프 (state.ttl)
    participant S as SHACL
    participant A as 감사 기록
    R->>R: ③ 그래프 사본에 UPDATE (쿠폰 개체 + 링크 3개)
    R->>S: ④ 사본 전체 검증 (금액 한도, 주문당 1장)
    S-->>R: 통과
    R->>G: ⑤ 사본을 저장
    R->>A: ⑥ prov:Activity (누가, 언제, 입력, +4/-0)
    R-->>U: 저장 완료 + 변경 내역
```

①~④ 중 하나라도 실패하면 작업 그래프는 그대로입니다. `--dry-run`은 ④까지만 하고 변경 내역을 보여 줍니다.

## 4. 기능 한눈에

| 하고 싶은 일 | 명령 |
| --- | --- |
| 작업 그래프 초기화 | `act reset` |
| 행동 목록 | `act list` |
| 미리보기 | `act run IssueDelayCoupon order=o-1002 amount=5000 --dry-run` |
| 실행 | `act run IssueDelayCoupon order=o-1002 amount=5000` |
| 감사 기록 | `act audit` |
| CSV 매핑 | `python3 "$ONT_LAB/map_csv.py" "$D/csv" > "$ONT_STATE/imported.ttl"` |
| 다른 행동 정의 파일 쓰기 | `ONT_ACTIONS=파일.ttl act list` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　업무 용어와 관계의 정의 → 실제 업무 질문에 답하는 경로

1. **Skydive에 요청** “이 실습에서 ‘업무 용어와 관계의 정의’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 5-1. 행동 정의 읽기’입니다.
3. **결과 확인** **실제 업무 질문에 답하는 경로**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** Palantir의 Link type과 Action type에 해당하는 이 코스의 파일·구성은?

실행기 계획 · 출력 대조 2 / 실행 후 직접 확인 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-agents/ontology/labs/env.sh
mkdir -p "$ONT_STATE"
```

### LAB 5-1. 행동 정의 읽기

```bash
act list
sed -n '/^shop:IssueDelayCoupon/,/^$/p' "$D/shop-actions.ttl"
```

정의는 세 부분입니다. `shop:parameter`(입력과 타입), `shop:precondition`(SPARQL ASK, `?today`는 실행기가 `$ONT_TODAY`로 채움), `shop:effect`(SPARQL UPDATE). 행동 자체도 트리플이라 **에이전트가 이 파일을 읽고 무엇을 할 수 있는지 알 수 있습니다**(06강 `list_actions`).

### LAB 5-2. CSV를 객체로 매핑하고 관문 검증

<!-- lab: expect-fail -->
```bash
head -3 "$D/csv/orders.csv"
python3 "$ONT_LAB/map_csv.py" "$D/csv" > "$ONT_STATE/imported.ttl"
ont stats "$ONT_STATE/imported.ttl" | head -1
ont validate "$DATA" "$ONT_STATE/imported.ttl" --ontology "$SCHEMA" --shapes "$SHAPES" --inference none
```

트리플 29개가 만들어지고, 관문 검증은 다음을 찾습니다(`o-1003`의 타입 누락 위반도 함께 나옵니다).

예상 출력:

<!-- lab: expect -->
```text
order_id,customer_id,product_ids,ordered_at,status,promised_date,warehouse
o-2001,c-choi,p-desk;p-chair,2026-12-02,SHIPPED,2026-12-04,wh-gimpo
o-2002,c-jung,p-mouse,2026-12-03,PAID,2026-12-06,wh-songdo
트리플 29개
위반 있음
  - ex:c-jung shop:email : 이메일 형식이 아닙니다 (값 jung@example)
  - ex:o-1003  : placedBy는 주문(shop:Order)에만 쓸 수 있습니다 (값 https://example.org/data/o-1003)
  - ex:o-2002 shop:status : 주문 상태는 PLACED·SHIPPED·DELIVERED·CANCELLED 중 하나 (값 PAID)
  - ex:o-2003 shop:contains : 빈 주문은 허용하지 않습니다
  - ex:o-2003 shop:placedBy : 주문에는 고객이 정확히 한 명 있어야 합니다 (값 https://example.org/data/c-han)
```

| 위반 | 원본 시스템에서 무슨 일이 | 처리 |
| --- | --- | --- |
| `c-jung` 이메일 | 입력 화면 검증 누락 | 원본 수정 요청 |
| `PAID` | 결제 시스템의 상태 코드가 우리 온톨로지에 없음 | 매핑표에 `PAID → PLACED` 변환 추가, 또는 온톨로지에 상태 추가(의사 결정) |
| `c-han` | customers.csv에 없는 고객을 주문이 참조(고아 참조) | 고객 원장 동기화 확인 |
| 빈 주문 | 상품 목록 열이 비어 있음 | 적재 거부 |

같은 명령을 `--inference rdfs`로 바꾸면 `c-han` 위반이 사라집니다. `placedBy`의 range 추론이 존재하지도 않는 `c-han`을 고객으로 만들기 때문입니다(04강 LAB 4-4와 같은 원리). 그래서 **관문은 추론 없이** 검증합니다.

### LAB 5-3. 행동 실행: 미리보기 → 실행 → 감사

```bash
act reset
act run IssueDelayCoupon order=o-1002 amount=5000 --dry-run
act run IssueDelayCoupon order=o-1002 amount=5000
act audit
```

예상 출력:

<!-- lab: expect -->
```text
초기화: /tmp/ont-lab/state.ttl
성공 미리보기(저장 안 함):
  + ex:coupon-o-1002 rdf:type shop:Coupon
  + ex:coupon-o-1002 shop:amount "5000"^^xsd:integer
  + ex:coupon-o-1002 shop:compensates ex:o-1002
  + ex:coupon-o-1002 shop:issuedTo ex:c-lee
성공 저장 완료:
  + ex:coupon-o-1002 rdf:type shop:Coupon
  + ex:coupon-o-1002 shop:amount "5000"^^xsd:integer
  + ex:coupon-o-1002 shop:compensates ex:o-1002
  + ex:coupon-o-1002 shop:issuedTo ex:c-lee
2026-12-06T08:23:26  human:lab              IssueDelayCoupon  amount=5000 order=o-1002     +4 -0
(1건)
```

쿠폰 객체 하나와 링크 두 개, 속성 하나가 **한 번에** 생겼습니다. 고객(`c-lee`)은 입력하지 않았는데 effect의 WHERE가 주문에서 찾아 연결했습니다. `act audit`에는 시각·실행자(`human:<사용자명>`)·행동·입력·변경 수가 한 줄로 남습니다.

### LAB 5-4. 행동이 거절되는 네 가지 이유

<!-- lab: expect-fail -->
```bash
act run IssueDelayCoupon order=o-1002 amount=5000      # 같은 주문에 두 번
act run IssueDelayCoupon order=o-1003 amount=5000      # 아직 약속일 전
act run IssueDelayCoupon order=c-kim amount=5000       # 주문이 아닌 입력
act run IssueDelayCoupon order=o-1002 amount=abc       # 숫자가 아닌 금액
act reset
act run IssueDelayCoupon order=o-1002 amount=50000     # 한도 초과
```

| 입력 | 결과 | 어느 단계에서 |
| --- | --- | --- |
| 같은 주문에 두 번 | `실행 조건 불충족` | ② ASK의 `FILTER NOT EXISTS { ?c shop:compensates ?order }` |
| o-1003 | `실행 조건 불충족` | ② 약속일 12-08 > 기준일 12-05 |
| c-kim | `입력 거절: order=c-kim 는 shop:Order 가 아닙니다` | ① 타입 확인 |
| abc | `입력 거절: amount=abc 는 xsd:integer 형식이 아닙니다` | ① 타입 확인 |
| 50000 | `검증 실패, 저장 안 함: 쿠폰 금액은 1,000~30,000원` | ④ SHACL |

금액 한도는 행동 정의가 아니라 **셰이프에** 있습니다. 쿠폰을 만드는 행동이 나중에 여러 개 생겨도 한도는 한 곳에서 관리됩니다.

### LAB 5-5. 새 행동 직접 정의하기

취소된 주문을 되살리는 `ReopenOrder`를 추가합니다. 원본 파일은 두고 사본에 붙입니다.

```bash
cp "$D/shop-actions.ttl" "$ONT_STATE/actions-mine.ttl"
cat >> "$ONT_STATE/actions-mine.ttl" <<'EOF'

shop:ReopenOrder a shop:Action ;
    rdfs:label "취소 주문 되살리기"@ko ;
    rdfs:comment "취소(CANCELLED)된 주문을 다시 접수(PLACED) 상태로 돌린다."@ko ;
    shop:parameter [ shop:paramName "order" ; shop:paramClass shop:Order ] ;
    shop:precondition """ASK { ?order shop:status "CANCELLED" }""" ;
    shop:effect """
        DELETE { ?order shop:status "CANCELLED" } INSERT { ?order shop:status "PLACED" }
        WHERE  { ?order shop:status "CANCELLED" }""" .
EOF
export ONT_ACTIONS="$ONT_STATE/actions-mine.ttl"
act reset
act run CancelOrder order=o-1004
act run ReopenOrder order=o-1004
act run ReopenOrder order=o-1004
act audit
unset ONT_ACTIONS
```

두 번째 `ReopenOrder`는 이미 PLACED라 `실행 조건 불충족`입니다. 감사 기록에는 성공한 두 건만 남습니다. 코드(`actions.py`)는 한 줄도 바꾸지 않았습니다. **행동을 데이터로 정의**했기 때문입니다.

### LAB 5-6. 함수: 파생 지표를 객체처럼

```bash
ont query "$SCHEMA" "$ONT_STATE/state.ttl" -q '
SELECT ?customer (COUNT(DISTINCT ?o) AS ?orders) (SUM(?price) AS ?spent) WHERE {
  ?o shop:placedBy/shop:name ?customer ; shop:contains/shop:price ?price ; shop:status ?st
  FILTER(?st != "CANCELLED")
} GROUP BY ?customer ORDER BY DESC(?spent)'
```

고객별 주문 수·누적 금액은 저장된 값이 아니라 **쿼리로 계산되는 함수**입니다. VIP 승격 같은 행동의 실행 조건으로 이 함수를 그대로 쓸 수 있습니다.

## 6. 제약사항

| 제약 | 내용 | 대응 |
| --- | --- | --- |
| 표준 부재 | W3C에는 Action type 표준이 없음 | 이 코스 방식(ASK+UPDATE+SHACL)은 학습용 설계. 실무는 Palantir Action, 또는 SHACL Rules·SPIN 계열을 검토 |
| 동시 실행 | `actions.py`는 파일 하나를 읽고 씀. 동시에 두 개 실행하면 나중 것이 앞의 변경을 덮음 | 서버에서는 Fuseki/TDB2 트랜잭션 안에서 ASK와 UPDATE를 함께 실행(07강) |
| 검증 범위 | 행동마다 전체 그래프를 검증 → 데이터가 크면 느림 | 바뀐 개체만 focus node로 검증 |
| 권한 | 이 실습은 "누가 어떤 행동을 할 수 있나"를 모델링하지 않음 | 행동에 역할 정보를 붙이고, 실행기가 호출자 역할을 확인. 비밀·권한 경계는 [비밀 관리](../../../secrets-management/README.md) 참고 |
| 매핑 | `map_csv.py`는 열 대응을 코드에 하드코딩 | 표준 R2RML·RML 매핑 파일로 분리하면 비개발자도 검토 가능 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| `없는 행동` | 이름 오타, 다른 정의 파일 | `act list`로 확인, `ONT_ACTIONS` 값 확인 |
| 항상 `실행 조건 불충족` | 기준일(`$ONT_TODAY`) 또는 이전 실행으로 상태가 바뀜 | `act reset`, `echo $ONT_TODAY` |
| 저장했는데 쿼리에 안 보임 | 원본 `$DATA`를 쿼리함 | 작업 그래프는 `$ONT_STATE/state.ttl` |
| CSV 숫자가 문자열로 | 매핑표에 타입 지정 누락 | `MAPPING`의 값 종류(`date`, `ref`) 확인 |

## 8. 확인 문제

1. Palantir의 Link type과 Action type에 해당하는 이 코스의 파일·구성은?
2. 쿠폰 한도를 행동 정의(ASK)가 아니라 SHACL에 둔 이유는?
3. LAB 5-2에서 `--inference rdfs`로 관문 검증을 하면 어떤 원본 실수를 놓치나요?

<details><summary>답</summary>

1. Link type = `shop-ontology.ttl`의 `owl:ObjectProperty`, Action type = `shop-actions.ttl`의 `shop:Action` 정의 + `actions.py` 실행기.
2. 쿠폰을 만드는 경로가 여러 개여도 데이터 규칙은 한 곳에서 강제되기 때문입니다. 실행 조건은 "이 행동을 지금 해도 되나", 셰이프는 "결과 데이터가 올바른가"입니다.
3. 고객 원장에 없는 `c-han`을 주문이 참조하는 고아 참조. range 추론이 `c-han`을 고객으로 만들어 버립니다.

</details>
