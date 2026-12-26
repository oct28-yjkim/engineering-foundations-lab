# 02. RDFS·OWL 추론 — 규칙으로 적지 않은 사실 채우기

[← 01 RDF·Turtle](01-rdf-turtle.md) · [학습 순서](../learning-path.md) · [다음: 03 SPARQL·Fuseki →](03-sparql-fuseki.md)

[용어 사전](../glossary.md#rdfsowl-추론) · [RDF 1.1 Semantics](https://www.w3.org/TR/rdf11-mt/) · [OWL 2 Primer](https://www.w3.org/TR/owl2-primer/) · [OWL 2 RL 프로필](https://www.w3.org/TR/owl2-profiles/#OWL_2_RL) · [owlrl 문서](https://owl-rl.readthedocs.io/)

김하늘을 VIP 고객으로만 등록해도 전체 고객 목록에서 찾을 수 있을까요? RDFS로 ‘VIP 고객도 고객이다’라는 규칙을 적으면 추론기가 두 분류를 연결합니다. 잘못된 주문에도 규칙이 적용되므로 입력값은 별도로 검사해야 합니다.

이 강의를 마치면:

- subClassOf·domain·range·inverseOf·TransitiveProperty·FunctionalProperty·disjointWith가 각각 무엇을 추론하는지 설명합니다.
- 추론 전후 트리플을 비교해 어떤 사실이 왜 생겼는지 추적합니다.
- "잘못된 관계 한 줄"이 추론으로 퍼지는 사고와, OWL에 고유 이름 가정이 없어서 생기는 사고를 직접 재현합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 | 추론 결과 예 |
| --- | --- | --- | --- |
| `rdfs:subClassOf` | 포함 관계 | 한 종류에 속한 모든 개체가 더 넓은 종류에도 속한다는 규칙입니다. | VipCustomer 김하늘 → Customer, Party |
| `rdfs:domain` | 문장 주어의 자격 | 관계를 보고 그 관계의 주어가 어떤 종류인지 추론합니다. | `?o placedBy ?c` → `?o a Order` |
| `rdfs:range` | 문장 목적어의 자격 | 관계를 보고 그 관계의 목적어가 어떤 종류인지 추론합니다. | `?o placedBy ?c` → `?c a Customer` |
| `owl:inverseOf` | 같은 관계를 반대로 읽기 | A가 B를 주문함 ↔ B가 A에게 주문됨 | `o-1002 placedBy c-lee` → `c-lee placed o-1002` |
| `owl:TransitiveProperty` | 이어 읽기 | a→b, b→c 이면 a→c | 김포 창고 → 서울 → 대한민국 |
| `owl:FunctionalProperty` | 칸이 하나뿐 | 주어 하나에 값 하나 | 값이 둘이면 **둘이 같은 것**이라고 결론 |
| `owl:disjointWith` | 동시에 될 수 없음 | 두 클래스에 공통 개체가 없음 | 둘 다 속한 개체가 있으면 **모순** |
| 고유 이름 가정(UNA) | 이름이 다르면 다른 사람 | SQL은 가정함, **OWL은 가정하지 않음** | 다른 IRI도 같은 대상일 수 있음 |
| 열린 세계 가정(OWA) | 모르는 건 모르는 것 | 적혀 있지 않음 ≠ 거짓 | "이메일 없음"을 오류로 판단하지 않음 |

## 2. 구조: 실습 온톨로지의 클래스·관계 지도

**그림 2-1. 논리 구조: 실습 온톨로지의 클래스·관계 지도**

```mermaid
flowchart TB
    Party["shop:Party<br/>거래 당사자"]
    Customer["shop:Customer"] -->|subClassOf| Party
    Vip["shop:VipCustomer"] -->|subClassOf| Customer
    Supplier["shop:Supplier"] -->|subClassOf| Party
    Order["shop:Order"] -.->|disjointWith| Party
    Order -->|"placedBy (Functional)<br/>역관계: placed"| Customer
    Order -->|contains| Product["shop:Product"]
    Product -->|suppliedBy| Supplier
    Order -->|shippedAs| Shipment["shop:Shipment"]
    Shipment -->|shipsFrom| Warehouse["shop:Warehouse"]
    Warehouse -->|"locatedIn (Transitive)"| Region["shop:Region"]
```

**물리 구조: 해당 없음** — 어휘와 추론 규칙 강의입니다. 추론은 같은 파이썬 프로세스 메모리 안에서 돕니다.

| 규칙 묶음 | 표준 | 이 코스에서 쓰는 이유 |
| --- | --- | --- |
| RDFS | RDF Schema 1.1 | 계층·domain·range만. 빠르고 거의 모든 저장소가 지원 |
| OWL 2 RL | OWL 2 프로필 중 규칙으로 계산 가능한 부분 | inverse·transitive·functional·disjoint 등 실무 규칙 대부분. 데이터 크기에 대해 다항 시간 |
| OWL 2 DL 전체 | OWL 2 | 존재 제약(`someValuesFrom`) 등 표현력이 크지만 추론이 무거움. Protégé+HermiT 같은 도구용, 이 코스 범위 밖 |

## 3. 동작 흐름: 규칙 기반 추론기(owlrl)가 도는 순서

**그림 2-2. 동작 흐름: 규칙 기반 추론기(owlrl)가 도는 순서**

```mermaid
sequenceDiagram
    autonumber
    participant G as 그래프 (스키마+데이터)
    participant R as 추론기 (OWL 2 RL 규칙)
    G->>R: 트리플 전체
    loop 새 트리플이 안 나올 때까지
        R->>R: 규칙 적용 예) cax-sco: x a A, A ⊂ B → x a B
        R->>R: prp-inv: x p y, p inverseOf q → y q x
        R->>R: prp-fp: x p y1, x p y2, p Functional → y1 sameAs y2
        R->>G: 새 트리플 추가
    end
    R->>R: 모순 규칙 cax-dw: x a A, x a B, A disjoint B → 오류
    R-->>G: 추론 완료 그래프 (+ 모순 메시지)
```

이 방식을 **전방 추론(materialization)**이라 합니다. 미리 다 계산해 저장하므로 쿼리가 빠르지만, 원본이 바뀌면 다시 계산해야 합니다. 반대로 쿼리할 때마다 규칙을 적용하는 방식은 후방 추론(query rewriting)이라 하고 저장은 작지만 쿼리가 느립니다.

## 4. 기능 한눈에

| 하고 싶은 일 | 명령 |
| --- | --- |
| 추론으로 생긴 타입만 보기 | `ont infer $SCHEMA $DATA --profile rdfs --only rdf:type` |
| OWL 규칙까지 적용한 결과 보기 | `ont infer $SCHEMA $DATA --profile owl --show 50` |
| 추론 결과 위에서 쿼리 | `ont query $SCHEMA $DATA --infer owl -q '...'` |
| 추론 결과 파일로 저장 | `ont infer ... --profile owl -o $ONT_STATE/closure.ttl` |
| 스키마에 대한 추론까지 보기 | `ont infer ... --all` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　클래스 관계와 추론 규칙 → 명시하지 않았던 사실

1. **Skydive에 요청** “이 실습에서 ‘클래스 관계와 추론 규칙’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 2-1. RDFS 추론: 계층과 domain·range’입니다.
3. **결과 확인** **명시하지 않았던 사실**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** shop:contains의 domain이 shop:Order일 때 ex:cart-1 shop:contains ex:p-kbd를 넣으면 무엇이 추론되나요?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-agents/ontology/labs/env.sh
mkdir -p "$ONT_STATE"
```

### LAB 2-1. RDFS 추론: 계층과 domain·range

```bash
ont infer "$SCHEMA" "$DATA" --profile rdfs --only rdf:type
```

예상 출력:

<!-- lab: expect -->
```text
원본 171 → 추론 후 226 (+55), 0.04초
  + ex:c-kim rdf:type shop:Customer
  + ex:c-kim rdf:type shop:Party
  + ex:c-lee rdf:type shop:Party
  + ex:c-park rdf:type shop:Customer
  + ex:c-park rdf:type shop:Party
  + ex:o-1003 rdf:type shop:Order
  + ex:sup-acme rdf:type shop:Party
  + ex:sup-namu rdf:type shop:Party
```

각 줄의 이유를 적어 봅니다: 김하늘은 subClassOf 두 번, 박서연은 `placedBy`의 range, 주문 1003은 `placedBy`의 domain. 나머지 +47개는 스키마 자체에 대한 추론(`--all`로 보임)입니다.

### LAB 2-2. OWL 추론: 역관계와 전이 관계

```bash
ont infer "$SCHEMA" "$DATA" --profile owl --show 100 | grep -v 'rdf:type'
```

예상 출력:

<!-- lab: expect -->
```text
원본 171 → 추론 후 335 (+164), 0.09초
  + ex:wh-gimpo shop:locatedIn ex:korea
  + ex:wh-songdo shop:locatedIn ex:korea
  + ex:c-kim shop:placed ex:o-1001
  + ex:c-kim shop:placed ex:o-1004
  + ex:c-lee shop:placed ex:o-1002
  + ex:c-park shop:placed ex:o-1003
```

데이터에는 "창고 → 도시", "도시 → 나라"만 적었는데 "창고 → 나라"가 생겼습니다. 이제 쿼리가 단순해집니다.

```bash
ont query "$SCHEMA" "$DATA" --infer owl -q '
SELECT ?wh ?name WHERE { ?wh a shop:Warehouse ; shop:name ?name ; shop:locatedIn ex:korea }'
```

추론 없이 같은 결과를 얻으려면 03강의 경로 표현식(`shop:locatedIn+`)을 써야 합니다. **규칙을 온톨로지에 둘지, 쿼리에 둘지**는 설계 선택입니다. 여러 앱·에이전트가 같은 규칙을 써야 하면 온톨로지에 둡니다.

### LAB 2-3. 사고 재현: domain·range는 검사가 아니다

키보드(상품)에 실수로 `placedBy`를 붙였습니다.

```bash
cat > "$ONT_STATE/mistake.ttl" <<'EOF'
@prefix ex: <https://example.org/data/> .
@prefix shop: <https://example.org/shop#> .
ex:p-kbd shop:placedBy ex:sup-acme .
EOF
ont query "$SCHEMA" "$DATA" "$ONT_STATE/mistake.ttl" --infer rdfs -q '
SELECT ?x ?c WHERE { VALUES ?x { ex:p-kbd ex:sup-acme } ?x a ?c } ORDER BY ?x ?c'
```

예상 출력:

<!-- lab: expect -->
```text
x           | c
------------+--------------
ex:p-kbd    | shop:Order
ex:p-kbd    | shop:Product
ex:sup-acme | shop:Customer
ex:sup-acme | shop:Party
ex:sup-acme | shop:Supplier
(5행)
```

오류가 나지 않고, **키보드가 주문이 되고 공급사가 고객이 됐습니다.** domain·range는 "이 관계를 쓰면 이런 타입이다"라는 추론 규칙이라, 잘못된 데이터를 거르지 않습니다. 걸러 내려면 두 가지 방법이 있습니다.

1. 서로소 공리로 **모순이 나게** 만들기 (아래)
2. SHACL로 **닫힌 세계 검증** (04강)

```bash
cat > "$ONT_STATE/disjoint.ttl" <<'EOF'
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix shop: <https://example.org/shop#> .
shop:Product owl:disjointWith shop:Order .
EOF
ont infer "$SCHEMA" "$DATA" "$ONT_STATE/mistake.ttl" "$ONT_STATE/disjoint.ttl" --profile owl --show 0
```

예상 출력:

<!-- lab: expect -->
```text
[추론 모순] Disjoint classes https://example.org/shop#Product and https://example.org/shop#Order have a common individual https://example.org/data/p-kbd
원본 173 → 추론 후 340 (+167), 0.12초
```

이제 추론기가 "상품이면서 주문인 것"을 모순으로 보고합니다.

### LAB 2-4. 사고 재현: 값이 하나뿐인 관계에 두 값을 넣으면

`placedBy`는 FunctionalProperty(주문당 고객 하나)입니다. 주문 1004에 고객을 하나 더 넣어 봅니다.

```bash
cat > "$ONT_STATE/two-customers.ttl" <<'EOF'
@prefix ex: <https://example.org/data/> .
@prefix shop: <https://example.org/shop#> .
ex:o-1004 shop:placedBy ex:c-lee .
EOF
ont query "$SCHEMA" "$DATA" "$ONT_STATE/two-customers.ttl" --infer owl -q '
SELECT ?a ?b WHERE { ?a owl:sameAs ?b FILTER(STR(?a) < STR(?b)) }'
ont query "$SCHEMA" "$DATA" "$ONT_STATE/two-customers.ttl" --infer owl -q '
SELECT ?n WHERE { ex:c-kim shop:name ?n }'
```

예상 출력:

<!-- lab: expect -->
```text
a        | b
---------+---------
ex:c-kim | ex:c-lee
(1행)
n
------
김하늘
이도윤
(2행)
```

SQL이라면 "고객이 둘이라 오류"지만, OWL은 이름이 달라도 같은 대상일 수 있다고 보므로(고유 이름 가정 없음) **김하늘 = 이도윤**이라고 결론 냅니다. 이후 김하늘의 이름이 두 개가 됩니다. 서로 다른 고객임을 알리려면 `ex:c-kim owl:differentFrom ex:c-lee`를 적거나(그러면 모순으로 바뀜), 04강의 SHACL `sh:maxCount 1`로 검사합니다.

### LAB 2-5. 추론 결과를 저장해 두고 쓰기

```bash
ont infer "$SCHEMA" "$DATA" --profile owl --show 0 -o "$ONT_STATE/closure.ttl"
ont query "$ONT_STATE/closure.ttl" --time -q 'SELECT (COUNT(*) AS ?n) WHERE { ?s a shop:Party }'
ont query "$SCHEMA" "$DATA" --infer owl --time -q 'SELECT (COUNT(*) AS ?n) WHERE { ?s a shop:Party }'
```

두 쿼리 모두 `5`지만, 두 번째는 매번 추론을 다시 하므로 약 2배 걸립니다(측정 예: 저장본 88 ms, 매번 추론 183 ms. `--time`은 읽기·추론·쿼리를 합친 시간). 데이터가 커지면 차이도 커지므로, 서버에서는 적재할 때 한 번 추론해 저장하거나(전방 추론) 저장소의 추론 기능을 씁니다(07강).

## 6. 제약사항

| 제약 | 내용 | 대응 |
| --- | --- | --- |
| 검사 아님 | domain·range·Functional은 오류를 내지 않고 사실을 추가 | 서로소 공리로 모순 유도, 또는 SHACL |
| 고유 이름 가정 없음 | 다른 IRI도 같은 대상일 수 있음 | `owl:differentFrom`, `owl:AllDifferent`, 또는 SHACL `sh:maxCount` |
| 열린 세계 가정 | 필수값 누락을 오류로 판단 못 함 | SHACL `sh:minCount` (04강) |
| OWL 2 RL 범위 | "모든 주문은 상품을 하나 이상 담는다"(존재 제약)로 새 개체를 만들어 내지는 않음 | 필요하면 OWL DL 추론기(HermiT 등), 실무는 SHACL 검사로 대체하는 경우가 많음 |
| 추론 폭증 | `owl:sameAs`가 많아지면 모든 속성이 복제되어 트리플이 급증 | sameAs는 신중히, 07강 장애 훈련 참고 |
| 재계산 | 전방 추론은 원본이 바뀌면 다시 계산 | 적재 파이프라인에서 일괄 계산, 또는 증분 추론을 지원하는 저장소 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| 이상한 타입이 붙음 | 잘못 쓴 관계의 domain·range가 퍼짐 | `ont infer --only rdf:type`로 출처 관계 추적 |
| 서로 다른 개체가 합쳐짐 | Functional 관계에 값 둘 → sameAs | 데이터 중복 확인, `owl:differentFrom` 추가 |
| 추론 후 결과 행이 폭증 | sameAs 연쇄, 넓은 range | 원인 sameAs 확인, range를 좁힘 |
| `[추론 모순]` 출력 | 서로소 클래스에 동시 소속 | 메시지의 개체 IRI로 원본 트리플 찾기 |

## 8. 확인 문제

1. `shop:contains`의 domain이 `shop:Order`일 때 `ex:cart-1 shop:contains ex:p-kbd`를 넣으면 무엇이 추론되나요?
2. LAB 2-4에서 SQL과 OWL의 결과가 다른 근본 이유는?
3. 같은 규칙을 온톨로지 추론으로 둘 때와 SPARQL 경로식으로 둘 때 장단점은?

<details><summary>답</summary>

1. `ex:cart-1 a shop:Order`. 장바구니가 주문이 됩니다. domain은 검사가 아니라 추론입니다.
2. SQL은 고유 이름 가정(키가 다르면 다른 행)과 닫힌 세계를 쓰고, OWL은 둘 다 쓰지 않습니다.
3. 온톨로지: 모든 앱·에이전트가 같은 규칙을 공유, 대신 재계산·폭증 관리 필요. 경로식: 쿼리마다 명시적이라 예측 가능, 대신 규칙이 쿼리마다 흩어짐.

</details>
