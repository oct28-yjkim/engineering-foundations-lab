# 00. 온톨로지 전체 구조와 첫 그래프

[학습 순서](../learning-path.md) · [다음: 01 RDF·Turtle →](01-rdf-turtle.md)

[용어 사전](../glossary.md) · [LAB 환경](../labs/README.md)

상점에서 김하늘 고객의 주문 내역을 열었더니 주문 번호 `o-1001`이 두 줄에 걸쳐 나옵니다. 같은 주문이 두 번 들어온 걸까요? 한 줄 끝에는 무선 마우스가, 다른 줄 끝에는 무선 키보드가 적혀 있습니다. 한 주문에 상품이 두 개 들어 있었던 겁니다.

사람은 표를 보고 금방 알아차립니다. 프로그램도 같은 답을 찾으려면 ‘주문한 사람’과 ‘주문에 담긴 상품’을 구별할 수 있어야 합니다. **온톨로지**는 고객, 주문, 상품 같은 말의 뜻과 그 사이에 어떤 관계가 성립하는지를 컴퓨터가 읽을 수 있게 적어 둔 것입니다.

첫 실습에서 주문 하나를 출발점으로 삼아 `placedBy`를 따라 고객을 찾고, `contains`를 따라 상품을 찾습니다. 두 관계를 한꺼번에 조회하면 같은 주문 번호가 왜 두 줄에 찍히는지 직접 확인할 수 있습니다.

이 강의를 마치면:

- 온톨로지가 데이터베이스 스키마·지식 그래프·AI 에이전트와 어떻게 이어지는지 그림으로 설명합니다.
- 스키마(TBox)와 데이터(ABox)를 구분합니다.
- 실습용 상점 온톨로지를 읽고, 첫 SPARQL 쿼리로 "누가 무엇을 주문했나"를 꺼냅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 온톨로지(Ontology) | 회사 용어 사전 + 업무 규칙집 | 고객과 주문 같은 대상의 종류, 서로 맺는 관계와 규칙을 컴퓨터가 읽을 수 있게 정리한 것입니다. |
| 클래스(Class) | 서류 양식 이름 | `고객`, `주문`처럼 개체의 종류. Palantir에서는 Object type |
| 개체(Individual) | 작성된 서류 한 장 | `주문 1002번`처럼 실제 하나 |
| 관계(Object property) | 서류 사이의 "참조" 칸 | `주문 → 주문한 고객`. Palantir에서는 Link type |
| 속성(Datatype property) | 서류의 값 칸 | `가격 = 59000`, `주문일 = 2026-11-25` |
| 트리플(Triple) | 문장 하나 | `주어 - 술어 - 목적어`. 예: `주문1002 - 주문한고객 - 이도윤` |
| 지식 그래프 | 문장을 모두 이어 그린 지도 | 트리플이 모인 그래프. 온톨로지는 이 지도의 범례 |
| TBox / ABox | 양식집 / 작성된 서류 묶음 | 스키마(클래스·관계 정의) / 데이터(개체와 사실) |
| 추론(Reasoning) | 규칙으로 빈칸 채우기 | "VIP 고객은 고객이다"라는 규칙으로, VIP라고만 적힌 사람을 고객 목록에도 넣음 |

토머스 그루버의 고전적 정의는 "개념화의 명시적 명세(explicit specification of a conceptualization)"입니다([Gruber 1993, doi:10.1006/knac.1993.1008](https://doi.org/10.1006/knac.1993.1008)). 이 코스에서는 이걸 **"업무 용어 + 관계 + 규칙 + 허용된 행동을 기계가 읽게 적은 것"**으로 씁니다.

## 2. 구조: 온톨로지 기반 에이전트는 어떻게 쌓이나

이 코스의 출발점인 특강 [Ontology-Based AI Agent Builder](https://www.youtube.com/watch?v=DWRDGv3eoug)(세종사이버대학교 컴퓨터·AI공학과, 2025-06)가 다루는 관점은 "에이전트를 만들기 전에 업무를 온톨로지로 먼저 모델링한다"입니다. 아래 4층 구조로 코스 전체를 정리합니다.

**그림 0-1. 논리 구조: 온톨로지 기반 에이전트는 어떻게 쌓이나**

```mermaid
flowchart TB
    subgraph L4["④ 에이전트 (06강)"]
        A["LLM 에이전트<br/>질문 이해 · 도구 선택"]
    end
    subgraph L3["③ 행동·규칙 (04·05강)"]
        ACT["행동 유형<br/>쿠폰 발급 · 주문 취소"]
        SH["SHACL 규칙<br/>금액 한도 · 필수값"]
    end
    subgraph L2["② 온톨로지 (01·02강)"]
        T["TBox: 클래스 · 관계 · 공리<br/>shop-ontology.ttl"]
    end
    subgraph L1["① 데이터 (03·05·07강)"]
        D["ABox: 개체 · 사실<br/>shop-data.ttl · CSV · DB"]
        S["트리플 저장소<br/>rdflib(메모리) · Fuseki(서버)"]
    end
    A -- "describe_ontology" --> T
    A -- "sparql_select" --> S
    A -- "run_action" --> ACT
    ACT -- "변경 전 검증" --> SH
    ACT -- "SPARQL UPDATE" --> S
    D --> S
    T --> S
```

**그림 0-2. 물리 구조: LAB에서 실행되는 것**

```mermaid
flowchart TB
    USER["터미널"]
    subgraph HOST["LAB 호스트"]
        PY["python3 ont.py · agent.py<br/>rdflib 그래프는 메모리"]
        FILES[("labs/data/*.ttl · csv")]
        subgraph CT["컨테이너 fuseki-lab (03강부터, 선택)"]
            FUS["Fuseki (Java)<br/>127.0.0.1:3030"]
        end
        VOL[("볼륨 fuseki-lab-data<br/>TDB2")]
    end
    API["Claude API<br/>(--demo면 안 씀)"]
    USER -->|"명령"| PY
    PY -->|"읽기"| FILES
    PY -->|"HTTP SPARQL"| FUS
    FUS -->|"저장"| VOL
    PY -->|"HTTPS tool_use"| API
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class PY,FUS proc
    class FILES,VOL store
    class USER,API ext
```

| 층 | 하는 일 | 이 코스의 파일·도구 |
| --- | --- | --- |
| ① 데이터 | 실제 사실을 트리플로 저장, SPARQL로 조회 | `labs/data/shop-data.ttl`, rdflib, Apache Jena Fuseki 6.3.0 |
| ② 온톨로지 | 단어의 뜻과 관계, 추론 규칙 | `labs/data/shop-ontology.ttl` (RDFS·OWL 2) |
| ③ 행동·규칙 | 데이터가 지켜야 할 조건, 허용된 변경만 실행 | `labs/data/shop-shapes.ttl` (SHACL), `labs/data/shop-actions.ttl`, `labs/actions.py` |
| ④ 에이전트 | 사람 말 → 도구 호출 → 결과 정리 | `labs/agent.py` (모델 없는 데모 + Claude API) |

**같은 그래프라도 Neo4j와 무엇이 다른가?** [Neo4j 코스](../../../databases/neo4j/README.md)의 속성 그래프(Property Graph)는 "노드·관계를 빠르게 저장·탐색하는 DB"에 초점이 있습니다. RDF 온톨로지는 "단어의 뜻을 전 세계에서 겹치지 않는 IRI로 정하고, 규칙으로 추론·검증하는 표준"에 초점이 있습니다.

| 비교 | RDF·OWL 온톨로지 | 속성 그래프 (Neo4j) |
| --- | --- | --- |
| 기본 단위 | 트리플 (IRI로 이름 붙임) | 노드·관계 + 속성 |
| 표준 | W3C RDF·RDFS·OWL·SPARQL·SHACL | ISO GQL, openCypher |
| 스키마 | 데이터와 같은 그래프 안에 트리플로 저장 | 라벨·제약을 DB 설정으로 관리 |
| 추론 | 표준 의미론(RDFS·OWL)으로 자동 | 기본 없음, 쿼리나 플러그인으로 구현 |
| 강점 | 여러 조직 데이터 통합, 의미 공유, 규칙 검증 | 깊은 경로 탐색 성능, 개발 편의 |

## 3. 동작 흐름: "배송 늦은 주문에 쿠폰 줘"가 처리되는 순서

**그림 0-3a. 동작 흐름: 배송이 늦은 주문 찾기**

```mermaid
sequenceDiagram
    autonumber
    participant U as 운영자
    participant AG as 에이전트(LLM)
    participant O as 온톨로지
    participant DB as 트리플 저장소
    U->>AG: 배송이 늦은 주문에 5000원 쿠폰 발급해줘
    AG->>O: describe_ontology (주문·배송·쿠폰이 뭐지?)
    O-->>AG: Order -shippedAs→ Shipment, promisedDate, Coupon ...
    AG->>DB: sparql_select (약속일 지났고 배송 완료 없음)
    DB-->>AG: ex:o-1002 (고객 ex:c-lee)
```

조회 결과에서 배송이 늦은 주문은 `o-1002`입니다. 이 주문으로 쿠폰 발급을 미리 봅니다.

**그림 0-3b. 동작 흐름: 쿠폰 발급을 미리 보고 승인하기**

```mermaid
sequenceDiagram
    autonumber
    participant U as 운영자
    participant AG as 에이전트(LLM)
    participant DB as 트리플 저장소
    participant AC as 행동 실행기
    AG->>AC: run_action IssueDelayCoupon dry_run
    AC->>DB: 실행 조건 ASK → 사본에 UPDATE → SHACL 검증
    AC-->>AG: 미리보기 (+4 트리플)
    AG->>U: 승인 요청
    U-->>AG: y
    AC->>DB: 저장 + 감사 기록(PROV-O)
    AG-->>U: o-1002 고객에게 5000원 쿠폰 발급 완료
```

핵심은 **LLM이 데이터를 직접 바꾸지 않는다**는 점입니다. 조회는 읽기 전용 쿼리로, 변경은 온톨로지에 정의된 행동으로만 하고, 행동은 실행 조건과 규칙 검증을 통과해야 저장됩니다.

## 4. 기능 한눈에

| 기능 | 표준 | 명령 예 (`source ai-agents/ontology/labs/env.sh` 후) |
| --- | --- | --- |
| 데이터 표현 | RDF, Turtle | `ont convert $DATA --to nt` |
| 계층·관계 정의, 추론 | RDFS, OWL 2 RL | `ont infer $SCHEMA $DATA --profile owl` |
| 조회·변경 | SPARQL 1.1 | `ont query $SCHEMA $DATA -q 'SELECT ...'` |
| 규칙 검증 | SHACL | `ont validate $DATA --ontology $SCHEMA --shapes $SHAPES` |
| 허용된 변경 | 행동 정의(이 코스 방식) | `act run IssueDelayCoupon order=o-1002 amount=5000` |
| 에이전트 | Claude tool use | `agent --demo "배송 늦은 주문에 쿠폰"` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　개체와 관계를 나타내는 식별자 → 두 대상을 잇는 그래프 경로

1. **Skydive에 요청** “이 실습에서 ‘개체와 관계를 나타내는 식별자’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 0-1. 파일 구성 보기’입니다.
3. **결과 확인** **두 대상을 잇는 그래프 경로**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** LAB 0-4에서 추론 없이 고객이 1명만 나온 이유는?

실행기 계획 · 출력 대조 3 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

먼저 [LAB 환경](../labs/README.md)에서 `ont_setup`까지 끝냅니다(5분, 무료). 모든 명령은 **저장소 루트**에서 실행합니다.

### LAB 0-1. 파일 구성 보기

```bash
source ai-agents/ontology/labs/env.sh
ls "$D"
ont stats "$SCHEMA" "$DATA"
```

예상 출력:

<!-- lab: expect -->
```text
트리플 171개
클래스: 10
관계(ObjectProperty): 9
값(DatatypeProperty): 8
타입이 적힌 개체: 19
```

트리플 171개 안에 스키마(클래스·관계 정의)와 데이터(고객·주문)가 **같은 형식으로** 섞여 있습니다. RDF에서는 스키마도 데이터입니다.

### LAB 0-2. 스키마 한 덩어리 읽기

```bash
grep -A2 '^shop:placedBy' "$SCHEMA"
```

예상 출력:

<!-- lab: expect -->
```text
shop:placedBy  a owl:ObjectProperty , owl:FunctionalProperty ;
    rdfs:domain shop:Order ; rdfs:range shop:Customer ;
    rdfs:label "주문한 고객"@ko .
```

읽는 법: "`placedBy`는 객체를 잇는 관계이고, 값이 하나뿐이며(Functional), 주어는 주문(domain), 목적어는 고객(range)이다."

### LAB 0-3. 첫 쿼리: 누가 무엇을 주문했나

```bash
ont query "$SCHEMA" "$DATA" -q '
SELECT ?order ?customerName ?productName WHERE {
  ?order shop:placedBy ?c ; shop:contains ?p .
  ?c shop:name ?customerName .
  ?p shop:name ?productName .
} ORDER BY ?order ?productName'
```

예상 출력:

<!-- lab: expect -->
```text
order     | customerName | productName
----------+--------------+------------
ex:o-1001 | 김하늘       | 무선 마우스
ex:o-1001 | 김하늘       | 무선 키보드
ex:o-1002 | 이도윤       | 원목 책상
ex:o-1003 | 박서연       | 무선 키보드
ex:o-1003 | 박서연       | 사무용 의자
ex:o-1004 | 김하늘       | 사무용 의자
(6행)
```

SQL이라면 `orders JOIN customers JOIN order_items JOIN products`를 썼을 질문입니다. SPARQL은 **같은 변수 이름(`?c`, `?p`)이 나오는 곳끼리 자동으로 이어 붙입니다**.

처음 두 줄의 주문 번호와 고객 이름을 가려 보고, 이번에는 상품 이름만 가려 보세요. 어느 쪽에서 같은 줄이 두 번 나온 것처럼 보이나요? 이 표에서 주문 건수를 세려면 서로 다른 주문 번호를 세어야 합니다.

### LAB 0-4. 추론 맛보기: 적지 않은 사실이 나온다

```bash
ont query "$SCHEMA" "$DATA" -q 'SELECT ?x WHERE { ?x a shop:Customer }'
ont query "$SCHEMA" "$DATA" --infer rdfs -q 'SELECT ?x WHERE { ?x a shop:Customer }'
```

첫 번째는 `ex:c-lee` 1행, 두 번째는 `ex:c-lee`, `ex:c-kim`, `ex:c-park` 3행입니다. 김하늘은 `VipCustomer`로만, 박서연은 타입 없이 적혀 있지만, "VIP 고객 ⊂ 고객"과 "placedBy의 목적어는 고객" 규칙으로 고객이 됩니다. 이 차이가 02강의 주제입니다.

### LAB 0-5. 에이전트 흐름 미리 보기 (모델 없이, 무료)

```bash
act reset
agent --demo "배송이 늦은 주문에 5000원 보상 쿠폰을 발급해줘" --yes | head -40
```

`[도구 호출] describe_ontology` → `sparql_select` → `list_actions` → `run_action` 순서가 보입니다. 06강에서 같은 루프에 실제 Claude 모델을 연결합니다.

## 6. 제약사항

| 제약 | 내용 | 대응 |
| --- | --- | --- |
| 열린 세계 가정(OWA) | "적혀 있지 않음"을 "거짓"으로 보지 않음. OWL만으로는 "고객 이메일이 없으면 오류"를 못 잡음 | 닫힌 세계 검증은 SHACL(04강) |
| 추론 비용 | OWL 2 DL 전체 추론은 계산이 매우 무거움 | 실무는 규칙 기반 OWL 2 RL·RDFS 수준 사용(이 코스 기준) |
| 표준 버전 | RDF 1.2·SPARQL 1.2는 2026-04 Candidate Recommendation 단계 | 이 코스는 널리 구현된 RDF 1.1·SPARQL 1.1 문법만 사용 |
| 업무 행동 | W3C 표준에는 "행동(Action)" 개념이 없음 | 05강처럼 SPARQL ASK/UPDATE + SHACL로 구성(Palantir Action type과 같은 역할) |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| `ont: command not found` | env.sh를 안 불러옴 | `source ai-agents/ontology/labs/env.sh` |
| `ModuleNotFoundError: rdflib` | 가상환경 미설치 | `ont_setup` 후 새 셸에서 다시 `source` |
| 쿼리 결과 0행 | 접두사 오타(`shop:` vs `ex:`) | 스키마 단어는 `shop:`, 개체는 `ex:` |

## 8. 확인 문제

1. TBox와 ABox의 차이를 실습 파일 이름으로 설명하세요.
2. LAB 0-4에서 추론 없이 고객이 1명만 나온 이유는?
3. 에이전트가 데이터를 직접 `INSERT`하지 않고 행동을 거치는 이유 두 가지는?

<details><summary>답</summary>

1. TBox = `shop-ontology.ttl`(클래스·관계 정의), ABox = `shop-data.ttl`(고객·주문 사실).
2. `a shop:Customer`라고 직접 적힌 사람은 이도윤뿐. 김하늘은 VipCustomer, 박서연은 타입 없음.
3. 실행 조건과 업무 규칙(SHACL)을 강제할 수 있고, 누가 무엇을 바꿨는지 감사 기록을 남길 수 있음.

</details>
