# 03. 인덱스·제약·실행 계획 딥다이브 — 시작점을 빨리 찾기

[← 02 저장 구조](02-storage.md) · [학습 순서](../learning-path.md) · [다음: 04 경로·추천 →](04-paths.md)

[용어 사전](../glossary.md) · [Cypher 매뉴얼: Indexes](https://neo4j.com/docs/cypher-manual/current/indexes/) · [Execution plans](https://neo4j.com/docs/cypher-manual/current/planning-and-tuning/)

같은 관계를 따라가도 출발할 사람을 찾는 데 걸리는 시간은 다릅니다. **`PROFILE`**로 후보를 차례로 읽을 때와 인덱스로 바로 찾을 때의 실행 계획을 열고, 각 단계에서 저장소에 몇 번 접근했는지 비교합니다.

이 강의를 마치면:

- 실행 계획을 아래에서 위로 읽고 가장 비싼 상자를 찾습니다.
- range·text 인덱스와 유니크 제약을 만들고 계획이 바뀌는 것을 db hits로 비교합니다.
- 인덱스를 못 쓰게 만드는 흔한 실수(함수 씌우기, 타입 불일치)와 `Eager` 연산자를 재현합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| DB Hit | 창고에서 물건 한 번 꺼내기 | 쿼리가 데이터를 찾으려고 저장소에 접근한 횟수를 세는 단위. 1회 접근이 디스크 읽기 1회를 뜻하지는 않습니다. |
| `NodeByLabelScan` | 반 학생 전원 이름표 확인 | 레이블이 붙은 노드를 모두 읽음 |
| `NodeIndexSeek` | 출석부에서 번호로 바로 찾기 | 인덱스로 조건에 맞는 노드만 찾음 |
| Range index | 가나다순 찾아보기 | `=`, `<`, `>`, `STARTS WITH`, `IS NOT NULL` |
| Text index | 문자열 전용 찾아보기 | `CONTAINS`, `ENDS WITH`에도 사용 |
| Lookup index | 레이블 목록표 | 레이블·관계 타입별 목록. 기본으로 2개 있음 (`NodeByLabelScan`이 사용) |
| Uniqueness constraint | 학번 중복 금지 | 같은 값 노드가 두 개 생기지 않게 막음 + 자동으로 range 인덱스 생성 |
| `Eager` | 일단 다 모아 놓고 다음 단계 | 읽기·쓰기 충돌을 막으려고 중간 결과를 전부 메모리에 모음 |

## 2. 구조: 실행 계획 상자 읽는 법

**그림 3-1. 논리 구조: 실행 계획 연산자를 읽는 순서**

```mermaid
flowchart BT
    S["NodeIndexSeek / NodeByLabelScan<br/>시작점 찾기 ← 가장 먼저 볼 곳"] --> E["Expand(All)<br/>관계 따라가기"]
    E --> F["Filter<br/>조건 거르기"]
    F --> A["EagerAggregation<br/>count · collect 등"]
    A --> P["ProduceResults<br/>결과"]
```

**그림 3-2. 물리 구조: 플래너·런타임과 인덱스·store 파일**

```mermaid
flowchart TB
    subgraph JVM["Neo4j 프로세스"]
        PL["플래너<br/>레이블별 노드 수 · 인덱스 선택도 통계"]
        RT["런타임 (slotted)"]
        PC[("페이지 캐시")]
    end
    subgraph DATA["/data/databases/neo4j"]
        IX[("인덱스 파일<br/>RANGE · TEXT · POINT")]
        NS[("노드 · 관계 · 속성 store")]
    end
    PL --> RT
    RT -- "NodeIndexSeek" --> PC
    RT -- "Expand" --> PC
    PC <--> IX
    PC <--> NS
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class PL,RT proc
    class PC,IX,NS store
```

| 열 | 뜻 | 볼 것 |
| --- | --- | --- |
| Estimated Rows | 통계로 계산한 예상 행 수 | 실제(Rows)와 10배 이상 다르면 계획이 나쁠 수 있음 |
| Rows | 실제로 다음 상자로 넘긴 행 수 (`PROFILE`만) | 어디서 폭증하는지 |
| DB Hits | 저장소 접근 횟수 (`PROFILE`만) | 가장 큰 상자가 병목 |
| Indexes Used | 쓴 인덱스 이름 | 기대한 인덱스를 썼는지 |
| Memory (Bytes) | 그 상자가 쓴 메모리 | `Eager`·집계·정렬 |

계획 맨 위 `Runtime SLOTTED`는 Community의 런타임입니다(Enterprise는 `PIPELINED`·`PARALLEL`도 선택 가능).

## 3. 동작 흐름: 플래너가 시작점을 고르는 과정

**그림 3-3. 동작 흐름: 플래너가 시작점을 고르는 과정**

```mermaid
sequenceDiagram
    autonumber
    participant Q as 쿼리
    participant PL as 플래너
    participant ST as 통계 (count store·인덱스 선택도)
    participant C as 계획 캐시
    Q->>C: 같은 모양 쿼리의 계획이 있나? (리터럴은 $autoint 등 파라미터로 바뀜)
    alt 있음
        C-->>Q: 재사용
    else 없음
        PL->>ST: User 몇 개? Product 몇 개? id=42 조건의 선택도?
        PL->>PL: 후보: User 쪽에서 출발 vs Product 쪽에서 출발
        PL->>PL: 예상 비용이 작은 쪽 선택
        PL->>C: 저장
    end
```

`PROFILE` 결과의 `$autoint_0`, `$autostring_0`은 쿼리 속 숫자·문자를 플래너가 파라미터로 바꾼 것입니다. 값만 다른 쿼리는 같은 계획을 재사용합니다. 애플리케이션에서는 **처음부터 파라미터(`$uid`)를 쓰는 것**이 원칙입니다.

## 4. 기능 한눈에

| 기능 | Cypher |
| --- | --- |
| range 인덱스 | `CREATE INDEX user_city IF NOT EXISTS FOR (u:User) ON (u.city)` |
| 복합 인덱스 | `CREATE INDEX FOR (u:User) ON (u.city, u.id)` |
| text 인덱스 | `CREATE TEXT INDEX FOR (u:User) ON (u.name)` |
| 관계 속성 인덱스 | `CREATE INDEX FOR ()-[b:BOUGHT]-() ON (b.qty)` |
| 유니크 제약 | `CREATE CONSTRAINT user_id_unique IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE` |
| 목록·상태 | `SHOW INDEXES`, `SHOW CONSTRAINTS` |
| 만들어질 때까지 대기 | `CALL db.awaitIndexes(60)` |
| 삭제 | `DROP INDEX user_city`, `DROP CONSTRAINT user_id_unique` |
| 계획만 / 실행+측정 | `EXPLAIN ...`, `PROFILE ...` |

**Community에서 되는 것과 안 되는 것:** 유니크 제약·인덱스는 됩니다. 속성 존재(`IS NOT NULL`)·속성 타입(`IS :: INTEGER`)·노드 키 제약은 **Enterprise 전용**입니다(LAB 3-4에서 확인).

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　속성 조건과 인덱스 → 실행 계획의 탐색 연산과 DB 접근 횟수

1. **Skydive에 요청** “이 실습에서 ‘속성 조건과 인덱스’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 3-1. 인덱스 없이: 전체 훑기’입니다.
3. **결과 확인** **실행 계획의 탐색 연산과 DB 접근 횟수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** MATCH (u {id: 42}) RETURN u는 User(id) 유니크 제약이 있어도 느립니다. 왜일까요?

실행기 계획 · 실행 후 직접 확인 11 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: skip reason="대화형 셸" -->
```bash
docker exec -it neo4j-lab cypher-shell -u neo4j -p neo4jlab-password
```

### LAB 3-1. 인덱스 없이: 전체 훑기

```cypher
SHOW INDEXES YIELD name, type, entityType, labelsOrTypes, properties, state;
PROFILE MATCH (u:User {id: 42}) RETURN u.name;
```

인덱스는 기본 `LOOKUP` 2개뿐입니다. 계획: `NodeByLabelScan`(1,001 hits) → `Filter u.id = $autoint_0`(1,000 hits). **1명을 찾으려고 1,000명을 읽었습니다(총 약 2,000 db hits).**

### LAB 3-2. 유니크 제약 = 인덱스 + 중복 방지

```cypher
CREATE CONSTRAINT user_id_unique IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE;
CREATE CONSTRAINT product_id_unique IF NOT EXISTS FOR (p:Product) REQUIRE p.id IS UNIQUE;
CALL db.awaitIndexes(60);
SHOW CONSTRAINTS YIELD name, type, labelsOrTypes, properties, ownedIndex;
PROFILE MATCH (u:User {id: 42}) RETURN u.name;
```

계획이 `NodeUniqueIndexSeek` 하나로 바뀌고 **총 db hits가 2~3**이 됩니다. `SHOW CONSTRAINTS`의 `ownedIndex`를 보면 제약이 같은 이름의 range 인덱스를 자동으로 만들었습니다.

<!-- lab: expect-fail -->
```cypher
CREATE (:User {id: 1, name: 'dup'});
```

`Node(…) already exists with label User and property id = 1`. 이제 01강 LAB 1-6의 MERGE 중복 사고도 막힙니다.

### LAB 3-3. 문자열 검색과 text 인덱스

```cypher
PROFILE MATCH (u:User) WHERE u.name CONTAINS '42' RETURN count(u);
CREATE TEXT INDEX user_name_text IF NOT EXISTS FOR (u:User) ON (u.name);
CALL db.awaitIndexes(60);
PROFILE MATCH (u:User) WHERE u.name CONTAINS '42' RETURN count(u);
PROFILE MATCH (u:User) WHERE u.name STARTS WITH 'user4' RETURN count(u);
```

| 쿼리 | 인덱스 전 | 인덱스 후 |
| --- | --- | --- |
| `CONTAINS '42'` (20명) | `NodeByLabelScan` + `Filter`, 약 2,000 hits | `NodeIndexContainsScan`, 약 21 hits |
| `STARTS WITH 'user4'` (111명) | 약 2,000 hits | `NodeIndexSeekByRange`, 약 112 hits |

### LAB 3-4. Community의 제약 한계

<!-- lab: expect-fail -->
```cypher
CREATE CONSTRAINT product_name_exists IF NOT EXISTS FOR (p:Product) REQUIRE p.name IS NOT NULL;
```

<!-- lab: expect-fail -->
```cypher
CREATE CONSTRAINT price_type IF NOT EXISTS FOR (p:Product) REQUIRE p.price IS :: INTEGER;
```

둘 다 `Unable to create Constraint( type='NODE PROPERTY EXISTENCE' ...)` 형태로 실패합니다. Community에서는 필수 속성·타입 검사를 **애플리케이션이나 적재 스크립트에서** 해야 합니다.

### LAB 3-5. 인덱스를 못 쓰는 경우

```cypher
CREATE INDEX user_city IF NOT EXISTS FOR (u:User) ON (u.city);
CALL db.awaitIndexes(60);

EXPLAIN MATCH (u:User) WHERE u.city = 'busan' RETURN count(u);
EXPLAIN MATCH (u:User) WHERE toUpper(u.city) = 'BUSAN' RETURN count(u);
```

두 번째는 `NodeByLabelScan` + `Filter toUpper(u.city) = …`로 돌아갑니다. **속성에 함수를 씌우면 인덱스를 못 씁니다.** 저장할 때 정규화(소문자로 통일)하는 것이 해결책입니다.

타입이 다르면 결과가 아예 없습니다.

```cypher
MATCH (u:User) WHERE u.id = '42' RETURN count(u) AS by_string;
MATCH (u:User) WHERE u.id = 42 RETURN count(u) AS by_integer;
```

`'42'`(문자열)와 `42`(정수)는 다른 값이라 첫 쿼리는 0입니다. CSV에서 읽은 값을 `toInteger()` 없이 넣으면 이렇게 "있는데 안 찾아지는" 데이터가 생깁니다.

### LAB 3-6. 플래너가 시작점을 고르는 방식

```cypher
PROFILE MATCH (u:User {city: 'busan'})-[:BOUGHT]->(p:Product {id: 3}) RETURN count(*);
```

계획 맨 아래가 `NodeUniqueIndexSeek p:Product(id)`입니다. city 인덱스로 부산 사용자 250명에서 출발하는 것보다 **상품 1개에서 거꾸로 BOUGHT를 따라가는 쪽**이 싸다고 판단했습니다. 화살표 방향과 상관없이 어느 쪽에서든 출발할 수 있다는 점이 그래프 탐색의 장점입니다.

### LAB 3-7. Eager: 읽기와 쓰기가 섞일 때

```cypher
EXPLAIN
MATCH (u:User) SET u.tmp = 1
WITH u MATCH (v:User) WHERE v.tmp = 1
RETURN count(*);
```

계획에 `Eager` 상자와 `read/set conflict for property: tmp`가 보입니다. 앞에서 쓴 값을 뒤에서 읽어야 하므로 **1,000개를 모두 처리하고 메모리에 모은 다음** 넘어갑니다. 수백만 행에서 `Eager`가 나오면 메모리 부족의 원인이 됩니다. 쓰기와 읽기를 별도 쿼리로 나누는 것이 보통의 해결책입니다.

### LAB 3-8. 정리

```cypher
DROP INDEX user_city IF EXISTS;
DROP INDEX user_name_text IF EXISTS;
SHOW INDEXES YIELD name, type, labelsOrTypes, properties;
```

유니크 제약 두 개는 다음 강의에서도 쓰므로 남겨 둡니다.

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 인덱스는 시작점용 | 탐색 중간 노드의 조건은 인덱스를 거의 안 씀 | 조건이 강한 쪽을 시작점으로 쓰기 쉽게 모델링 |
| 함수 씌운 조건 | 전체 스캔 | 저장 시 정규화, 별도 속성 |
| 타입 불일치 | 0건 (오류 아님) | 적재 시 `toInteger()` 등 변환, 유니크 제약 |
| 인덱스 생성은 비동기 | 만든 직후 `POPULATING` 상태라 아직 안 쓰임 | `CALL db.awaitIndexes()`, `SHOW INDEXES`의 `state` |
| 존재·타입·키 제약 | Community에서 만들 수 없음 | 애플리케이션 검증, 또는 Enterprise |
| 인덱스는 쓰기 비용 | 노드 생성·속성 변경마다 인덱스도 갱신 | 쓰는 조건에만 생성 |
| `Eager` | 중간 결과를 전부 메모리에 | 읽기·쓰기를 나눈 쿼리, `CALL { } IN TRANSACTIONS`(05강) |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 단건 조회가 느림 | `PROFILE` 맨 아래가 `NodeByLabelScan`인지, 인덱스 `state`가 `ONLINE`인지 |
| 인덱스가 있는데 안 씀 | 함수·타입 불일치, 레이블 누락(`MATCH (u {id: 42})`처럼 레이블 없이 쓰면 못 씀) |
| Estimated와 Rows 차이가 큼 | 데이터 분포가 치우침. 쿼리 순서를 바꾸거나 힌트(`USING INDEX u:User(city)`) |
| 메모리 부족 + 계획에 `Eager` | 읽기·쓰기 분리 |

## 확인 문제

1. `MATCH (u {id: 42}) RETURN u`는 `User(id)` 유니크 제약이 있어도 느립니다. 왜일까요?
2. 유니크 제약과 그냥 range 인덱스는 무엇이 다른가요?
3. 이메일 주소를 대소문자 구분 없이 찾아야 합니다. 인덱스를 쓰려면 어떻게 저장해야 할까요?

<details><summary>답 보기</summary>

1. 레이블이 없어서 플래너가 어떤 인덱스를 쓸지 모르기 때문입니다. 모든 노드를 훑습니다(`AllNodesScan`). `MATCH (u:User {id: 42})`로 씁니다.
2. 둘 다 range 인덱스로 찾지만, 유니크 제약은 같은 값의 두 번째 노드 생성을 막습니다. 동시에 실행되는 MERGE도 안전해집니다.
3. 저장할 때 `toLower(email)`로 바꾼 값을 `email_lower` 같은 속성에 넣고 그 속성에 인덱스를 만듭니다. 찾을 때도 소문자로 바꿔 비교합니다.

</details>

---

[← 02 저장 구조](02-storage.md) · [학습 순서](../learning-path.md) · [다음: 04 경로·추천 →](04-paths.md)
