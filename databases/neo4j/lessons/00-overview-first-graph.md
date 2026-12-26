# 00. Neo4j 전체 구조와 첫 그래프 — 관계를 저장하는 DB

[코스 개요](../README.md) · [학습 순서](../learning-path.md) · [다음: 01 Cypher 패턴 →](01-cypher.md)

김 씨는 이 씨를 알고, 이 씨는 박 씨를 압니다. 김 씨에게 직접 아는 사람을 물으면 이 씨가 나오겠죠. 그런데 **아는 사람을 한 명 거쳐서 만날 수 있는 사람**은 어떻게 찾을까요?

종이에 사람 셋을 점으로 표시하고 `kim → lee → park`처럼 화살표를 그리면 금방 보입니다. Neo4j는 이 그림처럼 사람을 **노드**로, 누가 누구를 아는지를 방향이 있는 **관계**로 저장합니다.

실습에서는 이 세 사람을 직접 등록합니다. Neo4j에 질문하는 언어인 Cypher에서도 화살표 두 개를 이어 그릴 수 있습니다. 가운데 사람의 이름을 비워 둔 채 두 단계를 따라가면 왜 `park`가 나오는지 살펴보겠습니다.

[용어 사전](../glossary.md) · [공식 문서](https://neo4j.com/docs/)

이 강의를 마치면:

- 같은 데이터를 표(관계형)와 그래프로 그렸을 때의 차이를 설명합니다.
- 클라이언트 요청이 Bolt → Cypher 엔진 → 저장소를 거치는 구조를 그립니다.
- 컨테이너의 Neo4j에 접속해 노드·관계를 만들고 조회합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Node (노드) | 지도 위의 점 (사람, 상품) | 사람이나 상품처럼 그래프에서 하나의 대상을 나타내는 점. 종류를 나타내는 레이블과 이름 같은 속성을 붙일 수 있습니다. |
| Relationship (관계) | 점을 잇는 화살표 | 항상 방향과 **타입 하나**(예: `FOLLOWS`)를 가지는 연결. 속성도 가짐 |
| Label (레이블) | 점에 붙인 분류 스티커 | `:User`, `:Product`. 노드 하나에 여러 개 가능 |
| Property (속성) | 스티커에 적은 메모 | `name: 'user1'`, `price: 1000` 같은 키-값 |
| Cypher | 그림으로 그리는 쿼리 언어 | `(a)-[:FOLLOWS]->(b)`처럼 화살표 모양으로 패턴을 씀 |
| Bolt | 전화선 | 드라이버·cypher-shell이 쓰는 이진 프로토콜 (포트 7687) |
| Community / Enterprise | 무료판 / 상용판 | 클러스터, 온라인 백업, 세밀한 권한, block 저장 형식은 Enterprise |

## 2. 구조

**그림 0-1. 물리 구조: 클라이언트·JVM 서버·페이지 캐시·store 파일**

```mermaid
flowchart LR
    C["클라이언트<br/>cypher-shell · 드라이버 · 브라우저"] -- "Bolt :7687 / HTTP :7474" --> S
    subgraph S["Neo4j 서버 (JVM 프로세스)"]
        P["Cypher 파서·플래너<br/>(비용 기반)"] --> R["런타임<br/>slotted (Community)"]
        R --> K["커널<br/>트랜잭션 · 잠금"]
        K --> PC["페이지 캐시<br/>(store 파일을 메모리에)"]
        K --> TL["트랜잭션 로그 기록"]
        H["JVM 힙<br/>쿼리 실행 중간 결과"]
    end
    PC <--> ST[("store 파일<br/>노드 · 관계 · 속성 · 인덱스")]
    TL --> LOG[("transactions/<br/>트랜잭션 로그")]
```

| 구성 | 하는 일 | 확인 방법 |
| --- | --- | --- |
| Bolt / HTTP | 요청 받기 | `docker logs neo4j-lab`의 `Bolt enabled on 0.0.0.0:7687` |
| Cypher 플래너 | 패턴을 어떤 순서로 찾을지 비용으로 결정 | `EXPLAIN` (03강) |
| 런타임 | 계획 실행. Community는 `slotted`, Enterprise는 `pipelined`·`parallel`도 | `PROFILE` 결과의 `Runtime` |
| 커널 | 트랜잭션·잠금·변경 기록 | 05강 |
| 페이지 캐시 | 디스크의 store 파일을 메모리에 올려 둠 | `server.memory.pagecache.size` |
| JVM 힙 | 쿼리 중간 결과, 트랜잭션 상태 | `server.memory.heap.max_size` |

### 같은 데이터, 표 vs 그래프

**그림 0-2. 논리 구조: 관계형 표와 그래프 모델 비교**

```mermaid
flowchart LR
    subgraph T["관계형: 표 3개"]
        U["users(id, name)"]
        F["follows(from_id, to_id)"]
        U --- F
    end
    subgraph G["그래프: 점과 화살표"]
        A(("user1")) -- FOLLOWS --> B(("user2"))
        B -- FOLLOWS --> D(("user3"))
        A -- FOLLOWS --> D
    end
```

관계형에서 "user1이 팔로우하는 사람이 팔로우하는 사람"은 `follows`를 두 번 조인하고, 단계마다 인덱스를 다시 찾습니다. 그래프에서는 user1 노드에서 **연결을 따라가기만** 합니다(02강에서 저장 구조로 확인).

## 3. 동작 흐름: `MATCH (u:User {id: 42})-[:FOLLOWS]->(f) RETURN f.name`

**그림 0-3. 동작 흐름: `MATCH (u:User {id: 42})-[:FOLLOWS]->(f) RETURN f.name`**

```mermaid
sequenceDiagram
    autonumber
    participant C as cypher-shell
    participant P as 플래너
    participant R as 런타임
    participant K as 커널·페이지 캐시
    C->>P: Cypher 문자열 (Bolt)
    P->>P: 계획 캐시 확인, 없으면 비용 계산
    P->>R: 계획: User 찾기 → FOLLOWS 따라가기 → name 읽기
    R->>K: id=42인 User 노드 찾기 (인덱스 or 레이블 스캔)
    K-->>R: 노드 레코드
    R->>K: 이 노드의 FOLLOWS 관계 체인 따라가기
    K-->>R: 연결된 노드들
    R->>K: 각 노드의 name 속성
    R-->>C: 결과 행들
```

4단계에서 시작점을 찾는 비용만 데이터 크기에 영향을 받고, 6단계부터는 **그 노드에 붙은 관계 수**만큼만 일합니다.

## 4. 기능 한눈에

| 기능 | Cypher |
| --- | --- |
| 노드 만들기 | `CREATE (:User {id: 1, name: 'kim'})` |
| 관계 만들기 | `MATCH (a:User {id:1}), (b:User {id:2}) CREATE (a)-[:FOLLOWS]->(b)` |
| 찾기 | `MATCH (a:User)-[:FOLLOWS]->(b) RETURN a.name, b.name` |
| 없으면 만들기 | `MERGE (:User {id: 3})` |
| 수정·삭제 | `SET u.city = 'seoul'`, `DETACH DELETE u` |
| 버전·에디션 | `CALL dbms.components()` |
| 데이터 모양 | `CALL db.labels()`, `CALL db.relationshipTypes()`, `CALL db.schema.visualization()` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　관계를 따라가는 단계 수 → 경로 수와 서로 다른 사람 수

1. **Skydive에 요청** “이 실습에서 ‘관계를 따라가는 단계 수’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 0-1. 버전과 데이터 모양’입니다.
3. **결과 확인** **경로 수와 서로 다른 사람 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** "user42가 팔로우하는 사람들이 산 상품"을 관계형으로 하면 조인이 몇 번 필요하고, Cypher로는 어떻게 쓸까요?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

준비가 아직이면 [LAB 환경 준비](../labs/README.md)를 먼저 끝냅니다. 아래 Cypher 블록은 `docker exec -it neo4j-lab cypher-shell -u neo4j -p neo4jlab-password` 프롬프트에 붙여 넣습니다.

### LAB 0-1. 버전과 데이터 모양

```cypher
CALL dbms.components() YIELD name, versions, edition RETURN name, versions, edition;
CALL db.labels();
CALL db.relationshipTypes();
MATCH (n) RETURN labels(n)[0] AS label, count(*) AS cnt ORDER BY label;
MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS cnt ORDER BY type;
```

예상 출력:

<!-- lab: expect -->
```text
name, versions, edition
"Neo4j Kernel", ["2026.10.2"], "community"
"Cypher", ["5", "25"], ""
label
"Category"
"User"
"Product"
relationshipType
"IN"
"FOLLOWS"
"BOUGHT"
label, cnt
"Category", 5
"Product", 200
"User", 1000
type, cnt
"BOUGHT", 4000
"FOLLOWS", 4996
"IN", 200
```

예상: `Neo4j Kernel 2026.10.2 community`, Cypher 버전 `["5", "25"]`, User 1000·Product 200·Category 5, FOLLOWS 4996·BOUGHT 4000·IN 200.

### LAB 0-2. 직접 작은 그래프 만들기

```cypher
CREATE (kim:Person {name: 'kim'}), (lee:Person {name: 'lee'}), (park:Person {name: 'park'})
CREATE (kim)-[:KNOWS {since: 2020}]->(lee), (lee)-[:KNOWS {since: 2023}]->(park);

MATCH (a:Person)-[k:KNOWS]->(b:Person)
RETURN a.name, k.since, b.name;

MATCH (a:Person {name: 'kim'})-[:KNOWS]->()-[:KNOWS]->(c)
RETURN c.name AS friend_of_friend;
```

예상 출력:

<!-- lab: expect -->
```text
a.name, k.since, b.name
"kim", 2020, "lee"
"lee", 2023, "park"
friend_of_friend
"park"
```

두 번째 쿼리는 화살표 모양 그대로 "kim → 누군가 → c"를 찾습니다. 결과는 `park`.

브라우저(`http://localhost:7474`, 사용자 `neo4j` / `neo4jlab-password`)에서 `MATCH (p:Person) RETURN p`를 실행하면 점과 화살표 그림으로 보입니다.

### LAB 0-3. 실습 그래프 둘러보기

```cypher
MATCH (u:User {id: 42}) RETURN u;
MATCH (u:User {id: 42})-[:FOLLOWS]->(f:User) RETURN f.name, f.city;
MATCH (u:User {id: 42})-[b:BOUGHT]->(p:Product)-[:IN]->(c:Category)
RETURN p.name, p.price, b.qty, c.name;
```

user42가 팔로우하는 5명, 산 상품 4개와 각 상품의 카테고리가 나옵니다.

### LAB 0-4. 관계는 방향과 타입이 필수

<!-- lab: expect-fail -->
```cypher
CREATE (:Person {name: 'a'})-[:KNOWS]-(:Person {name: 'b'});
```

예상 출력:

<!-- lab: expect -->
```text
42I56: syntax error or access rule violation - invalid relationship direction. Only directed relationships are supported in `CREATE`. (line 1, column 29 (offset: 28))
"CREATE (:Person {name: 'a'})-[:KNOWS]-(:Person {name: 'b'})"
                             ^
  42001: syntax error or access rule violation - invalid syntax
```

<!-- lab: expect-fail -->
```cypher
CREATE (:Person {name: 'a'})-[]->(:Person {name: 'b'});
```

예상 출력:

<!-- lab: expect -->
```text
42I14: syntax error or access rule violation - invalid number of relationship types. Exactly one relationship type must be specified for `CREATE`. (line 1, column 29 (offset: 28))
"CREATE (:Person {name: 'a'})-[]->(:Person {name: 'b'})"
                             ^
  42001: syntax error or access rule violation - invalid syntax
```

첫 번째는 방향이 없어서, 두 번째는 타입이 없어서 실패합니다. **저장되는 관계는 항상 방향 하나와 타입 하나**를 가집니다. 조회할 때는 방향 없이 `-[:KNOWS]-`로 양쪽을 다 찾을 수 있습니다.

```cypher
MATCH (p:Person {name: 'lee'})-[:KNOWS]-(other) RETURN other.name ORDER BY other.name;
```

예상 출력:

<!-- lab: expect -->
```text
other.name
"kim"
"park"
```

lee 기준으로 들어오는 관계(kim)와 나가는 관계(park)가 모두 나옵니다.

### LAB 0-5. 지우기

<!-- lab: expect-fail -->
```cypher
MATCH (p:Person {name: 'lee'}) DELETE p;
```

예상 출력:

<!-- lab: expect -->
```text
G1001: dependent object error - edges still exist
```

관계가 붙은 노드는 그냥 지울 수 없습니다(`G1001: dependent object error - edges still exist`). 관계까지 같이 지우려면 `DETACH DELETE`를 씁니다.

```cypher
MATCH (p:Person) DETACH DELETE p;
MATCH (p:Person) RETURN count(p);
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 관계는 방향·타입 하나씩 | 양방향 관계를 두 개 만들면 중복 | 하나만 저장하고 조회 때 방향 없이 `-[:KNOWS]-` |
| 대규모 집계·풀스캔은 약함 | 전체 노드를 훑는 합계는 열 지향 DB보다 느림 | 집계는 DuckDB·ClickHouse, 연결 탐색은 Neo4j |
| Community는 단일 서버 | 클러스터·온라인 백업·역할 기반 세밀 권한 없음 | 학습·소규모는 Community, 운영 HA는 Enterprise 또는 Aura |
| 스키마가 없음 | 오타 속성(`naem`)도 그대로 저장됨 | 제약(constraint)과 타입 제약으로 보호(03강) |
| JVM 메모리 설정 | 기본값은 서버 RAM 기준 자동 → 컨테이너에서 과다할 수 있음 | 힙·페이지 캐시를 명시(환경 준비 참고) |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `Connection refused` | `docker ps`로 컨테이너 상태, `docker logs neo4j-lab`의 `Started.` |
| `The client is unauthorized due to authentication failure` | 비밀번호, `NEO4J_AUTH`는 **첫 시작 때만** 적용됨(볼륨에 이미 DB가 있으면 무시) |
| 브라우저가 안 열림 (EC2) | SSH 터널(`-L 7474:localhost:7474 -L 7687:localhost:7687`) |
| 컨테이너가 바로 종료 | `docker logs`의 메모리 설정 오류, 비밀번호 길이(8자 미만) |

## 확인 문제

1. "user42가 팔로우하는 사람들이 산 상품"을 관계형으로 하면 조인이 몇 번 필요하고, Cypher로는 어떻게 쓸까요?
2. 관계를 만들 때 방향을 꼭 정해야 하는데, "친구" 같은 대칭 관계는 어떻게 저장하나요?
3. 관계가 붙은 노드를 `DELETE`하면 왜 실패할까요?

<details><summary>답 보기</summary>

1. users–follows–users–purchases–products 순으로 조인 3~4번입니다. Cypher는 `MATCH (:User {id:42})-[:FOLLOWS]->(f)-[:BOUGHT]->(p) RETURN DISTINCT p.name`.
2. 한 방향으로 하나만 저장하고 조회할 때 방향 없는 패턴 `-[:FRIEND]-`를 씁니다.
3. 관계는 양 끝 노드가 있어야 하는 데이터라, 노드만 지우면 끝이 없는 관계가 남기 때문입니다. `DETACH DELETE`로 관계까지 지웁니다.

</details>

---

[코스 개요](../README.md) · [학습 순서](../learning-path.md) · [다음: 01 Cypher 패턴 →](01-cypher.md)
