# 04. SHACL 검증 — 데이터가 지켜야 할 업무 규칙

[← 03 SPARQL·Fuseki](03-sparql-fuseki.md) · [학습 순서](../learning-path.md) · [다음: 05 비즈니스 온톨로지 →](05-business-ontology.md)

[용어 사전](../glossary.md#shacl-검증) · [SHACL 명세](https://www.w3.org/TR/shacl/) · [pySHACL](https://github.com/RDFLib/pySHACL)

주문마다 고객이 한 명이어야 하는데 둘이 연결돼 있다면 어디서 잡아낼까요? SHACL로 고객 수와 상태값, 금액 범위 같은 조건을 적으면 어떤 주문이 어느 조건을 어겼는지 보고서로 확인할 수 있습니다.

이 강의를 마치면:

- NodeShape·PropertyShape·target·제약(minCount, datatype, in, pattern, class, sparql)을 읽고 씁니다.
- OWL 추론과 SHACL 검증의 역할 차이를 같은 실수로 비교합니다.
- 검증 전 추론을 켤지 끌지에 따라 결과가 어떻게 달라지는지 확인하고 상황에 맞게 고릅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Shape(셰이프) | 입력 양식의 검사 규칙 | 어떤 개체에 어떤 조건을 걸지 적은 묶음 |
| NodeShape | 서류 한 장 검사표 | 주문 한 건처럼 검사 대상 전체가 지켜야 하는 조건입니다. |
| PropertyShape | 칸 하나 검사 | `sh:path`로 고른 속성의 값이나 개수를 검사합니다. |
| Target | 검사 대상 | `sh:targetClass shop:Order`(모든 주문), `sh:targetSubjectsOf shop:placedBy`(이 관계를 쓰는 주어) |
| Focus node | 지금 검사 중인 개체 | 보고서의 `ex:o-9001` |
| 위반 보고서 | 반려 사유서 | 어떤 개체·속성·값이 어떤 규칙을 어겼는지 |
| 닫힌 세계 가정(CWA) | 없는 건 없는 것 | 값이 적혀 있지 않으면 "0개"로 셈 |
| Severity | 반려 / 경고 / 참고 | `sh:Violation`, `sh:Warning`, `sh:Info` |

## 2. 구조: 실습 셰이프 파일 구성

**그림 4-1. 논리 구조: 실습 셰이프 파일 구성**

```mermaid
flowchart LR
    subgraph S["shop-shapes.ttl"]
        OS["OrderShape<br/>target: Order"]
        PS["ProductShape<br/>target: Product"]
        CS["CustomerShape<br/>target: Customer"]
        CPS["CouponShape<br/>target: Coupon"]
        PBU["PlacedByUsageShape<br/>target: placedBy의 주어"]
    end
    OS --> o1["placedBy 1개, Customer"]
    OS --> o2["status ∈ {PLACED, SHIPPED, DELIVERED, CANCELLED}"]
    OS --> o3["orderedAt: xsd:date"]
    OS --> o4["contains ≥ 1"]
    PS --> p1["price: integer > 0"]
    CS --> c1["email 형식 (pattern)"]
    CPS --> k1["amount 1,000~30,000"]
    CPS --> k2["주문당 1장 (SPARQL 제약)"]
    PBU --> u1["주어는 Order"]
```

**물리 구조: 해당 없음** — 규칙(셰이프) 정의 강의입니다. 검증은 pyshacl이 메모리 그래프에서 실행합니다.

| OWL과 SHACL 비교 | OWL (02강) | SHACL (이번 강의) |
| --- | --- | --- |
| 목적 | 의미 정의, 추론 | 데이터 품질 검사 |
| 세계 가정 | 열린 세계 | 닫힌 세계 |
| `placedBy` 값 2개 | 두 고객이 같은 사람이라고 추론 | `maxCount 1` 위반 |
| 이메일 없음 | 모를 뿐, 문제 아님 | `minCount 1`이면 위반 |
| 결과 | 새 트리플 | 위반 보고서(그 자체도 RDF) |
| 실습 파일 | `shop-ontology.ttl` | `shop-shapes.ttl` |

## 3. 동작 흐름: 검증기가 도는 순서

**그림 4-2. 동작 흐름: 검증기가 도는 순서**

```mermaid
sequenceDiagram
    autonumber
    participant D as 데이터 그래프
    participant O as 온톨로지 (선택)
    participant V as pySHACL
    participant S as 셰이프 그래프
    D->>V: 검사할 데이터
    O->>V: subClassOf 등 스키마 (데이터에 섞음)
    V->>V: (선택) RDFS·OWL RL 추론으로 데이터 확장
    S->>V: 셰이프 목록
    loop 셰이프마다
        V->>V: target으로 focus node 고르기
        V->>V: 제약 하나씩 평가 (minCount, datatype, in, sparql ...)
    end
    V-->>D: conforms true/false + ValidationReport(RDF)
```

3번 단계(검증 전 추론)가 결과를 바꿉니다. LAB 4-4에서 확인합니다.

## 4. 기능 한눈에

| 규칙 | SHACL | 실습 예 |
| --- | --- | --- |
| 필수·개수 | `sh:minCount`, `sh:maxCount` | 주문당 고객 정확히 1명 |
| 값 타입 | `sh:datatype`, `sh:class`, `sh:nodeKind` | 주문일은 `xsd:date`, 고객은 `shop:Customer` |
| 허용 목록 | `sh:in ( ... )` | 주문 상태 4개 |
| 범위 | `sh:minInclusive`, `sh:maxInclusive`, `sh:minExclusive` | 쿠폰 1,000~30,000원, 가격 > 0 |
| 형식 | `sh:pattern` (정규식) | 이메일 |
| 복합 규칙 | `sh:sparql` (SELECT가 행을 돌려주면 위반) | 같은 주문에 쿠폰 2장 금지 |
| 대상 지정 | `sh:targetClass`, `sh:targetSubjectsOf`, `sh:targetNode` | placedBy를 쓰는 모든 주어 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　필수 조건과 데이터 누락 → 검증 보고서가 지목한 노드와 속성

1. **Skydive에 요청** “이 실습에서 ‘필수 조건과 데이터 누락’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 4-1. 원본 데이터 검증’입니다.
3. **결과 확인** **검증 보고서가 지목한 노드와 속성**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** "모든 고객은 이메일이 있어야 한다"를 OWL로 적으면 왜 원하는 대로 동작하지 않나요?

실행기 계획 · 출력 대조 2 / 실행 후 직접 확인 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-agents/ontology/labs/env.sh
mkdir -p "$ONT_STATE"
```

### LAB 4-1. 원본 데이터 검증

```bash
ont validate "$DATA" --ontology "$SCHEMA" --shapes "$SHAPES"
```

`통과`가 나옵니다. 기본값은 검증 전에 RDFS 추론을 하는 모드(`--inference rdfs`)입니다.

### LAB 4-2. 규칙 위반 모음 데이터

<!-- lab: expect-fail -->
```bash
cat > "$ONT_STATE/bad.ttl" <<'EOF'
@prefix ex:   <https://example.org/data/> .
@prefix shop: <https://example.org/shop#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
ex:o-9001 a shop:Order ; shop:placedBy ex:c-lee ; shop:status "PAID" ;
    shop:orderedAt "2026-12-04"^^xsd:date .
ex:o-9002 a shop:Order ; shop:placedBy ex:c-lee , ex:c-kim ; shop:status "PLACED" ;
    shop:orderedAt "2026-12-04" ; shop:contains ex:p-mouse .
ex:p-cable a shop:Product ; shop:name "USB 케이블" ; shop:price "3900" .
ex:cp-1 a shop:Coupon ; shop:issuedTo ex:c-lee ; shop:compensates ex:o-1002 ; shop:amount 50000 .
ex:cp-2 a shop:Coupon ; shop:issuedTo ex:c-lee ; shop:compensates ex:o-1002 ; shop:amount 5000 .
EOF
ont validate "$DATA" "$ONT_STATE/bad.ttl" --ontology "$SCHEMA" --shapes "$SHAPES"
```

예상 출력:

<!-- lab: expect -->
```text
위반 있음
  - ex:cp-1  : 같은 주문에 쿠폰이 두 장 이상 발급됐습니다 (값 https://example.org/data/o-1002)
  - ex:cp-1 shop:amount : 쿠폰 금액은 1,000~30,000원 (값 50000)
  - ex:cp-2  : 같은 주문에 쿠폰이 두 장 이상 발급됐습니다 (값 https://example.org/data/o-1002)
  - ex:o-9001 shop:contains : 빈 주문은 허용하지 않습니다
  - ex:o-9001 shop:status : 주문 상태는 PLACED·SHIPPED·DELIVERED·CANCELLED 중 하나 (값 PAID)
  - ex:o-9002 shop:orderedAt : Value is not Literal with datatype xsd:date (값 2026-12-04)
  - ex:o-9002 shop:placedBy : 주문에는 고객이 정확히 한 명 있어야 합니다
  - ex:p-cable shop:price : Value is not > Literal("0", datatype=xsd:integer) (값 3900)
  - ex:p-cable shop:price : Value is not Literal with datatype xsd:integer (값 3900)
```

| 위반 | 01·02강과의 연결 |
| --- | --- |
| `o-9002` 고객 2명 | OWL에서는 "두 고객이 같은 사람"(LAB 2-4), SHACL에서는 위반 |
| `orderedAt "2026-12-04"` | 타입 없는 문자열(LAB 1-3)이라 날짜 비교가 틀어질 값 |
| `price "3900"` | 숫자처럼 보이는 문자열, `> 0` 비교도 실패 |
| 쿠폰 2장 | 한 개체만 봐서는 알 수 없는 규칙 → `sh:sparql` |

### LAB 4-3. 같은 실수, OWL과 SHACL의 반응 비교

02강의 "주문 1004에 고객 하나 더"를 다시 넣습니다.

<!-- lab: expect-fail -->
```bash
ont validate "$DATA" "$ONT_STATE/two-customers.ttl" --ontology "$SCHEMA" --shapes "$SHAPES"
```

`ex:o-1004 shop:placedBy : 주문에는 고객이 정확히 한 명 있어야 합니다`. LAB 2-4에서는 김하늘 = 이도윤이라는 결론이 조용히 생겼지만, SHACL은 반려합니다. `two-customers.ttl`이 없다면 02강 LAB 2-4를 먼저 실행합니다.

### LAB 4-4. 검증 전 추론을 켜면 무엇이 달라지나

02강의 "키보드에 placedBy" 실수(`mistake.ttl`)를 두 모드로 검증합니다.

<!-- lab: expect-fail -->
```bash
ont validate "$DATA" "$ONT_STATE/mistake.ttl" --ontology "$SCHEMA" --shapes "$SHAPES" --inference rdfs
ont validate "$DATA" "$ONT_STATE/mistake.ttl" --ontology "$SCHEMA" --shapes "$SHAPES" --inference none
```

예상 출력(첫 번째 `위반 있음`이 rdfs 모드, 두 번째가 none 모드):

<!-- lab: expect -->
```text
위반 있음
  - ex:p-kbd shop:contains : 빈 주문은 허용하지 않습니다
  - ex:p-kbd shop:orderedAt : Less than 1 values on ex:p-kbd->shop:orderedAt
  - ex:p-kbd shop:status : 주문 상태는 PLACED·SHIPPED·DELIVERED·CANCELLED 중 하나
위반 있음
  - ex:o-1003  : placedBy는 주문(shop:Order)에만 쓸 수 있습니다 (값 https://example.org/data/o-1003)
  - ex:p-kbd  : placedBy는 주문(shop:Order)에만 쓸 수 있습니다 (값 https://example.org/data/p-kbd)
```

| 모드 | 무슨 일이 일어났나 | 언제 쓰나 |
| --- | --- | --- |
| `rdfs` | domain 추론이 먼저 키보드를 **주문으로 만들고**, 그 주문에 상태·주문일이 없다고 위반. 원인과 다른 메시지 | 이미 받아들인 데이터를 스키마 규칙까지 반영해 점검할 때. 05강 행동 실행기가 이 모드 |
| `none` | 적힌 그대로 검사. 키보드는 주문이 아니라고 정확히 지적. 타입이 빠진 `o-1003`도 함께 걸림 | 외부 데이터를 **처음 받아들이는 관문**(05강 CSV 적재, 07강 운영) |

`--inference owlrl`은 sameAs까지 만들어 내므로 검증 전 추론으로는 권하지 않습니다.

### LAB 4-5. 보고서도 RDF다

pySHACL 명령줄로 원본 보고서를 봅니다.

```bash
pyshacl -s "$SHAPES" -e "$SCHEMA" -i none -f turtle "$ONT_STATE/bad.ttl" | head -25
```

`sh:ValidationReport`, `sh:result`, `sh:focusNode`, `sh:resultPath`, `sh:resultSeverity sh:Violation` 트리플이 보입니다. 보고서 자체가 그래프라서 SPARQL로 집계하거나 Fuseki에 저장해 품질 추이를 볼 수 있습니다. `ont validate`는 이 보고서를 SPARQL로 읽어 한 줄씩 보여 주는 얇은 도구입니다.

### LAB 4-6. 규칙 하나 직접 추가

"상품 가격은 1,000만 원 이하" 규칙을 추가해 봅니다.

<!-- lab: expect-fail -->
```bash
cp "$SHAPES" "$ONT_STATE/shapes-mine.ttl"
cat >> "$ONT_STATE/shapes-mine.ttl" <<'EOF'
shop:PriceCapShape a sh:NodeShape ;
    sh:targetClass shop:Product ;
    sh:property [ sh:path shop:price ; sh:maxInclusive 10000000 ; sh:message "가격 상한 1,000만 원 초과" ] .
EOF
printf '@prefix ex: <https://example.org/data/> .\n@prefix shop: <https://example.org/shop#> .\nex:p-server a shop:Product ; shop:name "서버" ; shop:price 25000000 .\n' > "$ONT_STATE/big.ttl"
ont validate "$DATA" "$ONT_STATE/big.ttl" --ontology "$SCHEMA" --shapes "$ONT_STATE/shapes-mine.ttl"
```

`ex:p-server shop:price : 가격 상한 1,000만 원 초과 (값 25000000)`가 나오면 성공입니다.

## 6. 제약사항

| 제약 | 내용 | 대응 |
| --- | --- | --- |
| 추론 모드 의존 | 같은 데이터라도 `--inference`에 따라 위반이 달라짐(LAB 4-4) | 관문 검증은 `none`, 점검은 `rdfs`로 역할을 나눔 |
| 기본 메시지 | `sh:message`가 없으면 영어 기계 메시지 | 업무 규칙마다 한국어 `sh:message` |
| SPARQL 제약 비용 | `sh:sparql`은 focus node마다 쿼리 실행 | 대량 데이터에서는 변경된 개체만 검증하거나 배치로 |
| 변경 차단 아님 | SHACL은 검사만 함. 저장소가 위반 데이터를 막아 주지 않음 | 05강처럼 변경 경로(행동)에서 검증 후 저장 |
| 버전 | SHACL 1.0(2017 권고안). W3C Data Shapes WG가 SHACL 1.2를 작업 중 | 이 코스는 1.0 Core + SPARQL 제약만 사용 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| 위반이 하나도 안 나옴 | target이 비어 있음(타입 누락, 오타) | `ont query`로 `?x a shop:Order` 개수부터 확인 |
| `sh:class` 위반인데 하위 클래스 개체 | 온톨로지(`--ontology`)를 안 줘서 subClassOf를 모름 | `--ontology "$SCHEMA"` 추가 |
| 원인과 다른 메시지 | 검증 전 추론이 데이터를 바꿈 | `--inference none`으로 다시 확인 |
| `sh:sparql`이 동작 안 함 | `sh:prefixes` 선언 누락 | 셰이프 파일의 `sh:declare` 확인 |

## 8. 확인 문제

1. "모든 고객은 이메일이 있어야 한다"를 OWL로 적으면 왜 원하는 대로 동작하지 않나요?
2. `sh:targetClass shop:Order`와 `sh:targetSubjectsOf shop:placedBy`의 차이는?
3. 외부 CSV를 처음 적재할 때 `--inference none`을 권하는 이유는?

<details><summary>답</summary>

1. OWL은 열린 세계라 이메일이 적혀 있지 않아도 "어딘가 있을 것"으로 보고 오류를 내지 않습니다. 필수값 검사는 SHACL `sh:minCount 1`.
2. 앞은 타입이 Order인 개체만, 뒤는 placedBy를 쓴 모든 주어(타입과 무관)를 검사합니다. 잘못 쓴 관계를 잡으려면 뒤가 맞습니다.
3. 추론이 잘못된 데이터를 "말이 되게" 바꿔 원인을 가리기 때문입니다. 적힌 그대로 검사해야 원본 시스템의 실수를 정확히 찾습니다.

</details>
