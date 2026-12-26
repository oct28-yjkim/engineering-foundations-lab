# 01. RDF와 Turtle — 모든 사실을 세 칸 문장으로

[← 00 개요](00-overview-first-graph.md) · [학습 순서](../learning-path.md) · [다음: 02 RDFS·OWL 추론 →](02-rdfs-owl-reasoning.md)

[용어 사전](../glossary.md#rdf와-turtle) · [RDF 1.1 Primer](https://www.w3.org/TR/rdf11-primer/) · [Turtle 명세](https://www.w3.org/TR/turtle/)

‘김하늘 고객이 주문했다’는 사실을 프로그램이 읽을 수 있게 적어 봅시다. RDF에서는 ‘주문 o-1001 — 주문한 고객 — 김하늘’처럼 사실을 세 칸에 나눠 기록합니다. 이 세 칸을 **트리플**이라 부르고, 트리플을 텍스트로 쓰는 문법 중 하나가 Turtle입니다.

이 강의를 마치면:

- IRI·리터럴·빈 노드 세 종류의 값을 구분하고, 각각 언제 쓰는지 설명합니다.
- Turtle의 `;` `,` `a` `[]` 줄임 문법을 읽고 씁니다.
- 숫자를 문자열로 저장했을 때, 빈 노드를 두 번 읽었을 때 생기는 사고를 직접 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 트리플 | 문장 한 줄 | 한 가지 사실을 주어, 술어, 목적어 순서로 기록한 값입니다. `<주어> <술어> <목적어> .` |
| IRI | 주민등록번호 | 서로 다른 시스템에서도 같은 대상을 가리키기 위한 이름입니다. 예를 들어 `https://example.org/shop#Customer`는 고객을 가리킵니다. |
| 접두사(prefix) | 줄임말 | `shop:` = `https://example.org/shop#`. `shop:Customer`로 짧게 씀 |
| 리터럴 | 칸에 적힌 값 | `"김하늘"`, `59000`, `"2026-11-20"^^xsd:date` |
| 데이터 타입 | 값의 단위 | `xsd:integer`, `xsd:date`. 타입이 다르면 비교·정렬 방식이 다름 |
| 언어 태그 | 번역본 표시 | `"고객"@ko`, `"Customer"@en` |
| 빈 노드(blank node) | 이름 없는 메모지 | IRI 없이 묶음만 표현. `[ shop:width 20 ]` |
| 그래프 | 문장 묶음 | 트리플의 집합. 순서가 없고 같은 트리플은 한 번만 |
| 직렬화 형식 | 같은 내용의 다른 파일 형식 | Turtle, N-Triples, JSON-LD, RDF/XML |

## 2. 구조: 트리플 하나의 세 칸에 올 수 있는 것

**그림 1-1. 논리 구조: 트리플 하나의 세 칸에 올 수 있는 것**

```mermaid
flowchart LR
    S["주어<br/>IRI 또는 빈 노드"] -- "술어<br/>IRI만" --> O["목적어<br/>IRI · 빈 노드 · 리터럴"]
```

**물리 구조: 해당 없음** — 데이터 모델(트리플) 강의입니다. 파일은 rdflib가 메모리 그래프로 읽습니다. 실행 위치는 [03 SPARQL·Fuseki](03-sparql-fuseki.md)에서 다룹니다.

| 칸 | IRI | 빈 노드 | 리터럴 |
| --- | --- | --- | --- |
| 주어 | O | O | X |
| 술어 | O | X | X |
| 목적어 | O | O | O |

**값을 IRI로 둘지 리터럴로 둘지가 첫 번째 설계 결정입니다.** 다른 것과 연결될 가능성이 있으면 IRI(`ex:seoul`), 그 자체로 끝나는 값이면 리터럴(`"서울"`)로 둡니다. 실습 데이터에서 지역은 `ex:seoul`(IRI)이라 창고·고객 주소와 연결되고, 이름 `"서울"`은 리터럴입니다.

## 3. 동작 흐름: Turtle 파일이 그래프가 되는 순서

**그림 1-2. 동작 흐름: Turtle 파일이 그래프가 되는 순서**

```mermaid
sequenceDiagram
    autonumber
    participant F as shop-data.ttl
    participant P as Turtle 파서
    participant G as 그래프(메모리)
    F->>P: @prefix 줄 읽기 → 접두사 표 생성
    F->>P: ex:c-kim a shop:VipCustomer #59; shop:name "김하늘" .
    P->>P: 줄임 풀기: #59; = 같은 주어, a = rdf:type, 접두사 → 전체 IRI
    P->>G: (c-kim, rdf:type, VipCustomer) 추가
    P->>G: (c-kim, shop:name, "김하늘") 추가
    Note over G: 집합이라 같은 트리플은 한 번만 저장
    G-->>F: 다른 형식(N-Triples, JSON-LD)으로 다시 쓰기 가능
```

Turtle 줄임 문법 정리:

| 쓰는 법 | 풀어 쓰면 |
| --- | --- |
| `ex:a shop:p ex:b ; shop:q ex:c .` | `ex:a shop:p ex:b .` + `ex:a shop:q ex:c .` (`;` = 주어 반복) |
| `ex:a shop:p ex:b , ex:c .` | `ex:a shop:p ex:b .` + `ex:a shop:p ex:c .` (`,` = 주어·술어 반복) |
| `ex:a a shop:Order .` | `ex:a rdf:type shop:Order .` |
| `ex:a shop:dim [ shop:w 20 ] .` | `ex:a shop:dim _:b1 .` + `_:b1 shop:w 20 .` |
| `59000`, `true`, `1.5` | `"59000"^^xsd:integer`, `"true"^^xsd:boolean`, `"1.5"^^xsd:decimal` |

## 4. 기능 한눈에

| 기능 | 명령 |
| --- | --- |
| 트리플 수·구성 보기 | `ont stats 파일...` |
| 형식 변환 | `ont convert 파일 --to nt` (또는 json-ld, xml, turtle) |
| 값 종류 확인 | SPARQL 함수 `isIRI()`, `isLiteral()`, `isBlank()`, `DATATYPE()`, `LANG()` |
| 문법 검사 | 아무 `ont` 명령이나 실행하면 파싱 오류를 줄 번호와 함께 표시 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　Turtle 표기와 접두사 → 파싱한 주어·술어·목적어

1. **Skydive에 요청** “이 실습에서 ‘Turtle 표기와 접두사’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 1-1. 직접 쓴 Turtle을 N-Triples로 풀어 보기’입니다.
3. **결과 확인** **파싱한 주어·술어·목적어**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** ex:o-1001 shop:contains ex:p-kbd , ex:p-mouse .는 몇 개의 트리플인가요?

실행기 계획 · 출력 대조 2 / 실행 후 직접 확인 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-agents/ontology/labs/env.sh
mkdir -p "$ONT_STATE"
```

### LAB 1-1. 직접 쓴 Turtle을 N-Triples로 풀어 보기

```bash
cat > "$ONT_STATE/first.ttl" <<'EOF'
@prefix ex:   <https://example.org/data/> .
@prefix shop: <https://example.org/shop#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

ex:p-lamp a shop:Product ;
    shop:name "LED 스탠드" ;
    rdfs:label "LED 스탠드"@ko , "LED desk lamp"@en ;
    shop:price 45000 ;
    shop:priceText "45000" ;
    shop:dimension [ shop:width 20 ; shop:height 45 ] .
EOF
ont convert "$ONT_STATE/first.ttl" --to nt | sort
```

9줄이 나옵니다. Turtle 6줄이 풀리면서 `;`, `,`, `a`, `[]`가 모두 사라지고, 빈 노드는 `_:n40ea...` 같은 **파서가 붙인 임시 이름**이 됩니다. 이 이름은 실행할 때마다 바뀝니다.

### LAB 1-2. 값의 타입 확인

```bash
ont query "$ONT_STATE/first.ttl" -q '
SELECT ?p ?t WHERE { ex:p-lamp ?p ?v FILTER(isLiteral(?v)) BIND(DATATYPE(?v) AS ?t) } ORDER BY ?p'
```

예상 출력:

<!-- lab: expect -->
```text
p              | t
---------------+---------------
rdfs:label     | rdf:langString
rdfs:label     | rdf:langString
shop:name      | xsd:string
shop:price     | xsd:integer
shop:priceText | xsd:string
```

### LAB 1-3. 사고 재현: 숫자를 문자열로 저장하면

```bash
ont query "$ONT_STATE/first.ttl" -q '
SELECT (?price > 9000 AS ?asNumber) (?text > "9000" AS ?asString)
WHERE { ex:p-lamp shop:price ?price ; shop:priceText ?text }'
```

예상 출력:

<!-- lab: expect -->
```text
asNumber | asString
---------+---------
true     | false
```

45000은 9000보다 크지만, 문자열 `"45000"`은 사전 순으로 `"9000"`보다 앞이라 `false`입니다. CSV를 옮길 때 숫자·날짜에 타입을 안 붙이면 정렬·필터가 조용히 틀립니다. 05강 CSV 매핑에서 `xsd:date`를 붙이는 이유입니다.

### LAB 1-4. 언어 태그: 같은 글자라도 다른 값

```bash
ont query "$ONT_STATE/first.ttl" -q 'SELECT ?l WHERE { ex:p-lamp rdfs:label ?l FILTER(LANG(?l) = "en") }'
ont query "$ONT_STATE/first.ttl" -q 'ASK { ex:p-lamp shop:name "LED 스탠드"@ko }'
```

첫 쿼리는 `LED desk lamp` 1행. 두 번째는 `False`입니다. `shop:name`에는 태그 없는 `"LED 스탠드"`가 들어 있고, `"LED 스탠드"@ko`와는 **다른 값**입니다. 레이블은 언어 태그를 쓰고, 이름·코드는 태그 없이 쓰는 식으로 규칙을 정해 둡니다.

### LAB 1-5. 사고 재현: 같은 파일을 두 번 읽으면 빈 노드가 늘어난다

```bash
ont stats "$ONT_STATE/first.ttl" | head -1
ont stats "$ONT_STATE/first.ttl" "$ONT_STATE/first.ttl" | head -1
```

9개 → 12개. IRI로 된 트리플 6개는 집합이라 그대로지만, 빈 노드는 읽을 때마다 새 이름을 받아 **치수 묶음이 두 개**가 됩니다. 같은 데이터를 여러 번 적재하는 파이프라인이라면, 다시 가리킬 일이 있는 것에는 IRI를 줍니다(예: `ex:p-lamp-dim`).

### LAB 1-6. 형식 바꾸기와 문법 오류 읽기

<!-- lab: expect-fail -->
```bash
ont convert "$DATA" --to json-ld | head -15
printf '@prefix ex: <https://example.org/data/> .\nex:a ex:b ex:c\nex:d ex:e ex:f .\n' > "$ONT_STATE/broken.ttl"
ont stats "$ONT_STATE/broken.ttl"
```

JSON-LD는 웹 API에서 그대로 쓸 수 있는 RDF 형식입니다. 두 번째는 `파싱 오류: .../broken.ttl 3번째 줄 근처: expected '.' or '}' or ']' at end of statement`가 나옵니다. 2번째 줄 끝에 `.`이 빠졌는데 파서는 3번째 줄에서 알아챕니다. **오류 줄 번호의 바로 앞 줄**을 먼저 봅니다.

## 6. 제약사항

| 제약 | 내용 | 대응 |
| --- | --- | --- |
| 트리플은 사실 하나만 | "김하늘이 2026-11-20에 키보드를 2개 샀다"처럼 3개 이상이 얽힌 사실은 한 트리플로 못 씀 | 주문(`ex:o-1001`)처럼 **사건 자체를 개체로** 만듦(05강) |
| 문장에 대한 문장 | "이 사실의 출처는 ERP" 같은 메타데이터 | RDF 1.1은 named graph, RDF 1.2는 triple term(인용 트리플). RDF 1.2는 2026-04 CR 단계라 이 코스는 named graph 사용 |
| 빈 노드 | 파일 밖에서 가리킬 수 없음, 병합 시 중복 | 외부에서 참조할 것은 IRI |
| 순서 없음 | 그래프는 집합이라 목록 순서가 보존되지 않음 | 순서가 중요하면 `rdf:List`(`( a b c )`) 또는 순번 속성 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| `Prefix "ex:" not bound` | `@prefix` 선언 누락 | 파일 맨 위에 선언 추가 |
| `newline found in string literal` | 따옴표가 닫히지 않음 | 여러 줄 문자열은 `"""..."""` |
| 쿼리에서 값이 안 맞음 | 타입·언어 태그 차이 | `DATATYPE(?v)`, `LANG(?v)`로 확인. 문자열만 비교하려면 `STR(?v)` |
| 결과 순서가 매번 다름 | 그래프는 순서 없음 | `ORDER BY` 사용, 비교할 때는 `sort` |

## 8. 확인 문제

1. `ex:o-1001 shop:contains ex:p-kbd , ex:p-mouse .`는 몇 개의 트리플인가요?
2. 고객 등급을 `"VIP"` 리터럴로 둘 때와 `shop:VipCustomer` 클래스로 둘 때 차이는?
3. LAB 1-5에서 늘어난 트리플 3개는 무엇인가요?

<details><summary>답</summary>

1. 2개. `,`는 주어와 술어를 반복합니다.
2. 클래스로 두면 "VIP ⊂ 고객" 같은 계층과 추론, SHACL 대상 지정(`sh:targetClass`)에 바로 쓸 수 있습니다. 리터럴은 단순 값이라 규칙이 붙지 않습니다.
3. 두 번째로 읽힌 빈 노드의 `shop:width`, `shop:height` 2개와, `ex:p-lamp shop:dimension _:새이름` 1개.

</details>
