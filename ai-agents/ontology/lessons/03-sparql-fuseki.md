# 03. SPARQL과 Fuseki — 그래프에 질문하고, 서버로 띄우기

[← 02 RDFS·OWL 추론](02-rdfs-owl-reasoning.md) · [학습 순서](../learning-path.md) · [다음: 04 SHACL 검증 →](04-shacl-validation.md)

[용어 사전](../glossary.md#sparql과-fuseki) · [SPARQL 1.1 Query](https://www.w3.org/TR/sparql11-query/) · [SPARQL 1.1 Update](https://www.w3.org/TR/sparql11-update/) · [SPARQL 1.1 Protocol](https://www.w3.org/TR/sparql11-protocol/) · [Fuseki 문서](https://jena.apache.org/documentation/fuseki2/)

주문 번호에서 출발해 고객과 상품을 함께 찾으려면 두 관계에서 같은 주문을 가리켜야 합니다. SPARQL에서는 두 줄에 같은 변수 `?order`를 써서 연결합니다. 이 쿼리를 HTTP로 받아 실행하는 서버가 Fuseki입니다.

이 강의를 마치면:

- SELECT·OPTIONAL·FILTER NOT EXISTS·GROUP BY·경로식·CONSTRUCT·ASK·UPDATE를 업무 질문에 맞게 고릅니다.
- 같은 질문을 추론으로 풀지 경로식으로 풀지 판단합니다.
- Fuseki를 Docker로 띄워 HTTP로 적재·조회·변경하고, named graph로 출처를 나눕니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 트리플 패턴 | 빈칸 있는 문장 | `?order shop:placedBy ?c` — `?`로 시작하면 변수 |
| 기본 그래프 패턴(BGP) | 빈칸 문장 여러 개를 동시에 만족 | 여러 패턴에서 같은 이름의 변수에 같은 값이 들어가는 조합을 찾습니다. |
| `OPTIONAL` | 있으면 붙이고 없으면 빈칸 | 해당 조건에 맞는 값이 없어도 나머지 결과를 남깁니다. SQL의 `LEFT JOIN`과 비슷합니다. |
| `FILTER NOT EXISTS` | "이런 문장이 없을 때" | 반(anti) JOIN. 배송 완료 기록이 **없는** 배송 |
| 경로식(property path) | 길 따라가기 | `locatedIn+`(1번 이상), `^placedBy`(역방향), `placedBy/name`(이어서) |
| `CONSTRUCT` | 결과를 새 그래프로 | 표 대신 트리플을 만들어 돌려줌 |
| `ASK` | 예/아니오 질문 | 행동 실행 조건(05강)에 사용 |
| SPARQL Update | 변경 | `INSERT DATA`, `DELETE/INSERT ... WHERE` |
| Named graph | 폴더 | 트리플을 이름 붙은 묶음에 넣어 출처·버전 구분 |
| Fuseki | SPARQL 전용 웹 서버 | Apache Jena의 서버. 메모리 또는 TDB2(디스크)에 저장 |

## 2. 구조: Fuseki 안에는 무엇이 있나

**그림 3-1. 물리 구조: Fuseki 서버 엔드포인트와 저장소**

```mermaid
flowchart LR
    C["클라이언트<br/>curl · rdflib · 에이전트"] -->|"HTTP"| F
    subgraph F["Fuseki 서버 :3030"]
        Q["/shop/sparql<br/>쿼리"]
        U["/shop/update<br/>변경"]
        GS["/shop/data<br/>Graph Store (파일 업로드)"]
        ADM["/$/ping · /$/stats<br/>관리"]
        ARQ["ARQ 쿼리 엔진"]
        Q --> ARQ
        U --> ARQ
        GS --> ARQ
    end
    ARQ --> M["메모리 (--mem)<br/>재시작하면 사라짐"]
    ARQ --> T["TDB2 (--tdb2)<br/>디스크, 트랜잭션"]
```

**그림 3-2. 논리 구조: 데이터 세트와 그래프**

```mermaid
flowchart LR
    DS["데이터 세트 /shop"] -->|"가짐"| DG["기본 그래프"]
    DS -->|"가짐"| NG["이름 있는 그래프<br/>graph/schema · graph/data"]
    QRY["SELECT · ASK · CONSTRUCT"] -->|"읽기"| DS
    UPD["INSERT DATA · DELETE WHERE"] -->|"쓰기"| DS
    GSP["Graph Store Protocol<br/>GET · PUT · POST"] -->|"그래프 통째로"| NG
```

| 구성 | 하는 일 | 이 LAB에서 |
| --- | --- | --- |
| 데이터셋 `/shop` | 기본 그래프 + named graph 묶음 | `fz_up`이 `/shop` 하나 생성 |
| Query 엔드포인트 | SPARQL Protocol GET/POST | `fzq 'SELECT ...'` (CSV 결과) |
| Update 엔드포인트 | SPARQL Update POST | `fzu 'INSERT DATA {...}'` (`--update` 옵션이 있어야 열림) |
| Graph Store Protocol | 그래프 단위 업로드·다운로드 | `fz_load 파일.ttl [그래프IRI]` |
| ARQ | Jena의 SPARQL 엔진 | 쿼리 최적화·실행 |
| TDB2 | Jena의 트리플 저장소. 트랜잭션(MVCC) 지원 | `fuseki-lab-data` Docker 볼륨 |

## 3. 동작 흐름: 쿼리 하나가 처리되는 순서

**그림 3-3. 동작 흐름: 쿼리 하나가 처리되는 순서**

```mermaid
sequenceDiagram
    autonumber
    participant C as curl
    participant F as Fuseki
    participant A as ARQ
    participant S as TDB2
    C->>F: POST /shop/sparql (query=SELECT ...)
    F->>A: 파싱 → 대수식(algebra)으로 변환
    A->>A: 패턴 순서 최적화 (선택도 높은 패턴 먼저)
    A->>S: 읽기 트랜잭션 시작
    loop 패턴마다
        A->>S: (?, shop:status, "SHIPPED") 색인 조회
        S-->>A: 맞는 트리플
        A->>A: 앞 결과와 같은 변수로 JOIN
    end
    A->>A: FILTER · GROUP BY · ORDER BY
    A-->>F: 결과 행
    F-->>C: text/csv 또는 application/sparql-results+json
```

## 4. 기능 한눈에

| 질문 유형 | SPARQL 형태 |
| --- | --- |
| 목록 | `SELECT ?x WHERE { ... }` |
| 없을 수도 있는 값 | `OPTIONAL { ... }` |
| ~가 없는 것 | `FILTER NOT EXISTS { ... }` |
| 집계 | `SELECT ?k (SUM(?v) AS ?total) ... GROUP BY ?k` |
| 여러 단계 관계 | `?a shop:locatedIn+ ?b`, `?a ^shop:placedBy ?o`, `?o shop:placedBy/shop:name ?n` |
| 새 사실 만들기 | `CONSTRUCT { ... } WHERE { ... }` |
| 조건 확인 | `ASK { ... }` |
| 변경 | `DELETE { ... } INSERT { ... } WHERE { ... }` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　쿼리의 그래프 패턴 → 조건에 맞는 바인딩과 행 수

1. **Skydive에 요청** “이 실습에서 ‘쿼리의 그래프 패턴’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 3-1. OPTIONAL: 배송 완료일이 없을 수도 있다’입니다.
3. **결과 확인** **조건에 맞는 바인딩과 행 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** ?a shop:locatedIn+ ex:korea와 --infer owl + ?a shop:locatedIn ex:korea는 언제 결과가 다를 수 있나요?

실행기 계획 · 출력 대조 4 / 실행 후 직접 확인 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

앞부분(5-1~5-6)은 rdflib(메모리)로, 뒷부분(5-7~5-9)은 Fuseki 서버로 합니다.

```bash
source ai-agents/ontology/labs/env.sh
mkdir -p "$ONT_STATE"
```

### LAB 3-1. OPTIONAL: 배송 완료일이 없을 수도 있다

```bash
ont query "$SCHEMA" "$DATA" -q '
SELECT ?order ?promised ?delivered WHERE {
  ?order shop:shippedAs ?s . ?s shop:promisedDate ?promised .
  OPTIONAL { ?s shop:deliveredDate ?delivered }
} ORDER BY ?order'
```

예상 출력:

<!-- lab: expect -->
```text
order     | promised   | delivered
----------+------------+-----------
ex:o-1001 | 2026-11-23 | 2026-11-22
ex:o-1002 | 2026-11-29 |
ex:o-1003 | 2026-12-08 |
```

`OPTIONAL`을 빼면 배송 완료된 1001만 나옵니다.

### LAB 3-2. FILTER NOT EXISTS: 배송 지연 주문 찾기

에이전트가 06강에서 쓰는 바로 그 쿼리입니다. 기준일은 결과가 항상 같도록 2026-12-05로 고정합니다.

```bash
ont query "$SCHEMA" "$DATA" -q '
SELECT ?order ?name ?promised (?today - ?promised AS ?late) WHERE {
  BIND("2026-12-05"^^xsd:date AS ?today)
  ?order shop:status "SHIPPED" ; shop:placedBy/shop:name ?name ; shop:shippedAs ?s .
  ?s shop:promisedDate ?promised .
  FILTER NOT EXISTS { ?s shop:deliveredDate ?d }
  FILTER (?promised < ?today)
}'
```

예상 출력:

<!-- lab: expect -->
```text
order     | name   | promised   | late
----------+--------+------------+-----
ex:o-1002 | 이도윤 | 2026-11-29 | P6D
```

날짜끼리 빼면 기간 값(`P6D` = 6일)이 나옵니다. 1003은 약속일이 12-08이라 아직 지연이 아닙니다.

### LAB 3-3. GROUP BY: 공급사별 매출

```bash
ont query "$SCHEMA" "$DATA" -q '
SELECT ?supplier (COUNT(?order) AS ?lines) (SUM(?price) AS ?revenue) WHERE {
  ?order shop:contains ?p ; shop:status ?st . FILTER(?st != "CANCELLED")
  ?p shop:price ?price ; shop:suppliedBy/shop:name ?supplier .
} GROUP BY ?supplier ORDER BY DESC(?revenue)'
```

예상 출력:

<!-- lab: expect -->
```text
supplier      | lines | revenue
--------------+-------+--------
나무 가구     | 3     | 647000
에이크미 전자 | 3     | 150000
```

### LAB 3-4. 경로식: 추론 없이 여러 단계 따라가기

```bash
ont query "$SCHEMA" "$DATA" -q 'SELECT ?wh WHERE { ?wh a shop:Warehouse ; shop:locatedIn ex:korea }'
ont query "$SCHEMA" "$DATA" -q 'SELECT ?wh WHERE { ?wh a shop:Warehouse ; shop:locatedIn+ ex:korea }'
ont query "$SCHEMA" "$DATA" -q 'SELECT ?order WHERE { ex:c-kim ^shop:placedBy ?order } ORDER BY ?order'
```

첫 쿼리는 0행(데이터에 직접 적힌 건 창고 → 도시뿐), 두 번째는 김포·송도 2행, 세 번째는 김하늘의 주문 1001·1004입니다. 02강에서 추론(TransitiveProperty, inverseOf)으로 얻은 결과를 쿼리만으로 얻었습니다.

### LAB 3-5. CONSTRUCT: 쿼리 결과를 새 사실로

```bash
ont query "$SCHEMA" "$DATA" -q '
CONSTRUCT { ?order shop:delayedFor ?c } WHERE {
  ?order shop:placedBy ?c ; shop:shippedAs ?s . ?s shop:promisedDate ?p .
  FILTER NOT EXISTS { ?s shop:deliveredDate ?d } FILTER(?p < "2026-12-05"^^xsd:date) }'
```

예상 출력:

<!-- lab: expect -->
```text
@prefix ex: <https://example.org/data/> .
@prefix shop: <https://example.org/shop#> .

ex:o-1002 shop:delayedFor ex:c-lee .
```

"파생 지표"를 트리플로 만들어 다른 그래프에 저장해 두는 패턴입니다. 대시보드·에이전트가 복잡한 쿼리 대신 `shop:delayedFor`만 보면 됩니다.

### LAB 3-6. UPDATE: 오래된 미출고 주문 일괄 취소

```bash
ont update "$DATA" -u '
DELETE { ?o shop:status "PLACED" } INSERT { ?o shop:status "CANCELLED" }
WHERE  { ?o shop:status "PLACED" ; shop:orderedAt ?d FILTER(?d < "2026-12-02"^^xsd:date) }' \
  -o "$ONT_STATE/after-update.ttl"
ont query "$ONT_STATE/after-update.ttl" -q 'SELECT ?o ?st WHERE { ?o shop:status ?st } ORDER BY ?o'
```

트리플 수는 76 → 76(하나 지우고 하나 넣음), 1004가 `CANCELLED`가 됩니다. 원본 파일은 그대로이고 결과만 `after-update.ttl`에 저장했습니다. 이런 **조건 없는 일괄 변경은 에이전트에게 주지 않습니다**. 05강에서 행동 정의로 감쌉니다.

### LAB 3-7. Fuseki 띄우기 (Docker)

```bash
fz_up mem
curl -s --noproxy '*' "$FUSEKI_URL/\$/ping"; echo
```

`Fuseki 준비됨 (mem)`과 현재 시각이 나오면 성공입니다. `fz_up`은 Maven Central에서 공식 `jena-fuseki-server-6.3.0.jar`(약 56MB)를 한 번 내려받아 `eclipse-temurin:21.0.13.1_2-jre` 이미지에서 실행합니다(Jena 6은 Java 21 이상 필요).

### LAB 3-8. 적재·조회·변경을 HTTP로

```bash
fz_load "$SCHEMA" https://example.org/graph/schema
fz_load "$DATA"   https://example.org/graph/data
fzq 'SELECT ?g (COUNT(*) AS ?n) WHERE { GRAPH ?g { ?s ?p ?o } } GROUP BY ?g'
fzq 'SELECT ?o ?n WHERE { GRAPH ?g { ?o shop:placedBy/shop:name ?n } } ORDER BY ?o'
fzu 'INSERT DATA { GRAPH <https://example.org/graph/data> { ex:o-1002 shop:status "DELIVERED" } }'
fzq 'SELECT ?st WHERE { GRAPH ?g { ex:o-1002 shop:status ?st } }'
```

| 확인할 것 | 예상 |
| --- | --- |
| `fz_load` | `HTTP 200` 두 번 (새 그래프면 201일 수 있음) |
| 그래프별 개수 | schema 95, data 76 (CSV 헤더 `g,n`) |
| 마지막 쿼리 | `SHIPPED`와 `DELIVERED` **두 줄** |

마지막이 중요합니다. `INSERT DATA`는 기존 값을 지우지 않으므로 상태가 두 개가 됐습니다. 상태 변경은 `DELETE/INSERT ... WHERE`로 써야 하고, 04강의 `sh:maxCount 1`이 이런 사고를 잡습니다.

### LAB 3-9. 정리

```bash
fz_down
```

## 6. 제약사항

| 제약 | 내용 | 대응 |
| --- | --- | --- |
| 표준 버전 | SPARQL 1.2는 2026 Candidate Recommendation 진행 중 | 이 코스는 SPARQL 1.1 문법만 사용 |
| 추론 | Fuseki 기본 설정은 추론 없음 | 적재 전 `ont infer`로 전방 추론하거나, 어셈블러 설정으로 RDFS 추론 데이터셋 구성(07강) |
| 경로식 비용 | `*`, `+`는 그래프 전체를 훑을 수 있음 | 시작점을 고정(`ex:c-kim ^shop:placedBy ?o`)하고 길이를 제한 |
| `--mem` | 재시작하면 데이터 사라짐 | 실무는 `--tdb2`(07강) |
| 보안 | `--update`를 켜면 누구나 변경 가능 | 127.0.0.1에만 바인딩(LAB 기본), 실무는 Shiro 인증·리버스 프록시 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| `fz_up`이 30초 안에 안 뜸 | 이미지 다운로드 중이거나 포트 사용 중 | `docker logs fuseki-lab`, `ss -ltnp` 출력에서 3030 포트 확인 |
| `Conflict: container name already in use` | 이전 컨테이너가 남음 | `fz_down` 후 다시 `fz_up` |
| `fzu`가 `HTTP 405` | `--update` 없이 실행됨 | `fz_up`으로 다시 시작 |
| `fzq` 결과가 빈 CSV | named graph에 넣고 `GRAPH` 없이 쿼리 | `GRAPH ?g { ... }` 사용, 또는 기본 그래프에 적재 |
| 결과가 이상하게 많음 | `OPTIONAL` 두 개 이상이 곱해짐 | `OPTIONAL` 하나씩 나눠 집계 |

## 8. 확인 문제

1. "배송 기록이 아예 없는 주문"을 찾는 쿼리를 쓰세요.
2. `?a shop:locatedIn+ ex:korea`와 `--infer owl` + `?a shop:locatedIn ex:korea`는 언제 결과가 다를 수 있나요?
3. LAB 3-8에서 상태가 두 개가 된 이유와 올바른 변경문은?

<details><summary>답</summary>

1. `SELECT ?o WHERE { ?o a shop:Order FILTER NOT EXISTS { ?o shop:shippedAs ?s } }` (실습 데이터에서는 1004).
2. 경로식은 데이터에 적힌 관계만 따라가고, 추론은 다른 규칙(예: 다른 관계의 subPropertyOf)으로 생긴 locatedIn도 포함합니다. 지금 데이터에서는 같습니다.
3. `INSERT DATA`는 추가만 합니다. `DELETE { ex:o-1002 shop:status ?old } INSERT { ex:o-1002 shop:status "DELIVERED" } WHERE { ex:o-1002 shop:status ?old }`.

</details>
