# 01. Cypher 패턴 딥다이브 — 화살표로 질문하기

[← 00 전체 구조](00-overview-first-graph.md) · [학습 순서](../learning-path.md) · [다음: 02 저장 구조 →](02-storage.md)

[용어 사전](../glossary.md) · [Cypher 매뉴얼](https://neo4j.com/docs/cypher-manual/current/)

김 씨가 아는 사람을 찾으려면 두 사람을 화살표로 이은 모양을 **Cypher**로 적습니다. `MATCH`는 이 모양과 일치하는 관계를 찾습니다. `MERGE`로 관계를 만들 때는 전체 모양이 이미 있는지 확인해야 중복을 피할 수 있습니다.

이 강의를 마치면:

- 여러 단계 패턴, 방향 없는 패턴, 가변 길이 패턴(`*1..3`)을 씁니다.
- `WITH`로 집계 결과를 다음 단계에 넘겨 "친구들이 많이 산 상품" 같은 추천을 만듭니다.
- `OPTIONAL MATCH`와 `MERGE`의 함정을 직접 재현합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 패턴 | 찾고 싶은 모양을 그린 그림 | 찾고 싶은 연결 모양. `(u:User)-[:FOLLOWS]->(f)`는 사용자 u가 f를 팔로우하는 관계입니다. |
| 변수 | 그림 속 점에 붙인 이름 | `u`, `f`. 뒤에서 `u.name`처럼 사용 |
| `WHERE` | 조건 거르기 | 속성 비교, 패턴 존재 여부(`EXISTS { ... }`) |
| `WITH` | 중간 결과를 다음 단계로 넘기기 | SQL의 서브쿼리·CTE 역할. 집계 후 다시 거를 때 |
| 가변 길이 | "1~3다리 건너" | `-[:FOLLOWS*1..3]->` |
| `OPTIONAL MATCH` | 없으면 빈칸으로 | SQL의 LEFT JOIN. 없으면 `null` |
| `MERGE` | 있으면 찾고 없으면 만들기 | 패턴 **전체**가 있는지 보고, 없으면 패턴 **전체**를 만듦 |
| `collect()` / `UNWIND` | 묶기 / 펼치기 | 행 여러 개 ↔ 리스트 하나 |

## 2. 구조: 쿼리 한 줄의 단계

**그림 1-1. 논리 구조: Cypher 쿼리 한 줄의 단계**

```mermaid
flowchart TB
    M["MATCH (u:User {id:42})-[:FOLLOWS]->(f)-[:BOUGHT]->(p)<br/>패턴과 일치하는 모든 조합 = 행"] --> W1["WHERE NOT (u)-[:BOUGHT]->(p)<br/>내가 이미 산 건 제외"]
    W1 --> WI["WITH p, count(DISTINCT f) AS friends<br/>상품별로 묶어 집계 → 다음 단계 입력"]
    WI --> W2["WHERE friends >= 2<br/>집계 결과로 다시 거르기"]
    W2 --> R["RETURN p.name, friends<br/>ORDER BY friends DESC LIMIT 5"]
```

**물리 구조: 해당 없음** — 이 강의는 Cypher 문법과 패턴의 뜻을 다룹니다. 쿼리가 서버 안 어디서 실행되는지는 [00강 그림 0-1](00-overview-first-graph.md)과 [02강 저장 구조](02-storage.md)를 봅니다.

Cypher는 위에서 아래로 **행의 흐름**입니다. `MATCH`가 패턴의 모든 조합을 행으로 만들고, 각 절이 그 행들을 거르거나 묶어서 다음 절로 넘깁니다.

## 3. 동작 흐름: 패턴 매칭의 "같은 관계 두 번 안 쓰기"

**그림 1-2. 동작 흐름: 패턴 매칭의 "같은 관계 두 번 안 쓰기"**

```mermaid
sequenceDiagram
    autonumber
    participant Q as MATCH (a)-[:KNOWS]-(b)-[:KNOWS]-(c)
    participant G as 그래프 kim—lee—park
    Q->>G: a=kim에서 KNOWS 하나 따라가기 → b=lee (관계 r1 사용)
    Q->>G: b=lee에서 KNOWS 하나 더 → r1은 이미 썼으니 제외
    G-->>Q: r2를 따라 c=park
    Note over Q: 한 패턴 안에서 같은 관계는 한 번만 (relationship isomorphism)
    Q->>G: a=lee에서 시작하는 조합도 모두 시도
```

그래서 `(a)-[:KNOWS]-(b)-[:KNOWS]-(c)`의 결과에 `a = c`인 행(kim→lee→kim)은 나오지 않습니다. 노드는 다시 방문할 수 있지만 **관계는 한 패턴 안에서 한 번만** 씁니다.

## 4. 기능 한눈에

| 하고 싶은 것 | Cypher |
| --- | --- |
| 두 단계 | `MATCH (a)-[:FOLLOWS]->(b)-[:FOLLOWS]->(c)` |
| 방향 무시 | `MATCH (a)-[:FOLLOWS]-(b)` |
| 여러 타입 | `MATCH (a)-[:FOLLOWS|BOUGHT]->(x)` |
| 1~3단계 | `MATCH (a)-[:FOLLOWS*1..3]->(b)` |
| 패턴이 있는지 | `WHERE EXISTS { (a)-[:BOUGHT]->(:Product {id: 7}) }` |
| 개수 | `COUNT { (a)-[:FOLLOWS]->() }` |
| 묶기·펼치기 | `collect(x.name)`, `UNWIND [1,2,3] AS n` |
| 없으면 null | `OPTIONAL MATCH (a)-[:BOUGHT]->(p)` |
| 있으면 쓰고 없으면 생성 | `MERGE (u:User {id: 1}) ON CREATE SET u.created = timestamp()` |
| 파라미터 | `:param uid => 42` 후 `MATCH (u:User {id: $uid})` (cypher-shell·브라우저) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　관계의 방향과 패턴 → 찾은 노드와 누락된 관계

1. **Skydive에 요청** “이 실습에서 ‘관계의 방향과 패턴’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 1-1. 기본 조회와 집계’입니다.
3. **결과 확인** **찾은 노드와 누락된 관계**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** "user42를 팔로우하는데 user42는 그 사람을 팔로우하지 않는" 사람을 찾는 Cypher는?

실행기 계획 · 실행 후 직접 확인 9 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: skip reason="대화형 셸" -->
```bash
docker exec -it neo4j-lab cypher-shell -u neo4j -p neo4jlab-password
```

### LAB 1-1. 기본 조회와 집계

```cypher
MATCH (u:User) RETURN u.city AS city, count(*) AS users ORDER BY city;

MATCH (u:User)-[b:BOUGHT]->(p:Product)-[:IN]->(c:Category)
RETURN c.name AS category, count(*) AS orders, sum(b.qty * p.price) AS revenue
ORDER BY revenue DESC;
```

SQL의 `GROUP BY`가 없습니다. **`RETURN`에서 집계 함수가 아닌 값(city, category)이 자동으로 묶음 기준**이 됩니다.

### LAB 1-2. 팔로워 수 Top 5 (들어오는 관계)

```cypher
MATCH (u:User)<-[:FOLLOWS]-(follower)
RETURN u.name, count(follower) AS followers
ORDER BY followers DESC, u.name LIMIT 5;

MATCH (u:User {id: 42})
RETURN u.name,
       COUNT { (u)-[:FOLLOWS]->() } AS following,
       COUNT { (u)<-[:FOLLOWS]-() } AS followers;
```

화살표 방향만 바꾸면 "내가 팔로우" ↔ "나를 팔로우"가 바뀝니다.

### LAB 1-3. 여러 단계: 친구가 산 상품 추천

```cypher
MATCH (me:User {id: 42})-[:FOLLOWS]->(f:User)-[:BOUGHT]->(p:Product)
WHERE NOT (me)-[:BOUGHT]->(p)
WITH p, count(DISTINCT f) AS friends, collect(DISTINCT f.name) AS who
RETURN p.name, friends, who
ORDER BY friends DESC, p.name LIMIT 5;
```

한 단계 더 나가 "나와 같은 상품을 산 사람들이 산 다른 상품"(협업 필터링)도 패턴 하나입니다.

```cypher
MATCH (me:User {id: 42})-[:BOUGHT]->(p:Product)<-[:BOUGHT]-(other:User)-[:BOUGHT]->(rec:Product)
WHERE other <> me AND NOT (me)-[:BOUGHT]->(rec)
RETURN rec.name, count(DISTINCT other) AS score
ORDER BY score DESC, rec.name LIMIT 5;
```

### LAB 1-4. 가변 길이: 몇 다리 건너면 닿나

```cypher
MATCH (a:User {id: 0})-[:FOLLOWS*1..3]->(b:User)
RETURN count(DISTINCT b) AS reachable_in_3;

MATCH (a:User {id: 0})-[:FOLLOWS*1..4]->(b:User)
RETURN count(DISTINCT b) AS reachable_in_4;

MATCH p = SHORTEST 1 (a:User {id: 0})-[:FOLLOWS]->+(b:User {id: 500})
RETURN length(p) AS hops, [n IN nodes(p) | n.name] AS route;
```

한 단계 늘 때마다 닿는 사람 수가 몇 배씩 늘어납니다(평균 5명씩 팔로우 → 5, 25, 125, …). 마지막 쿼리는 user0에서 user500까지의 **최단 경로**입니다. `SHORTEST`는 GQL 표준 문법으로 Cypher 5·25 모두에서 씁니다(04강에서 자세히).

### LAB 1-5. OPTIONAL MATCH의 함정

```cypher
CREATE (:User {id: 9999, name: 'newbie', city: 'seoul'});

MATCH (u:User) WHERE u.id IN [42, 9999]
MATCH (u)-[:BOUGHT]->(p)
RETURN u.name, count(p) AS bought;

MATCH (u:User) WHERE u.id IN [42, 9999]
OPTIONAL MATCH (u)-[:BOUGHT]->(p)
RETURN u.name, count(p) AS bought;
```

첫 쿼리에는 newbie가 아예 없습니다(산 게 없으니 패턴 불일치). 두 번째는 `newbie | 0`이 나옵니다. **"0건인 대상도 보여 줘야 하는 보고서"는 OPTIONAL MATCH**입니다. `count(*)`가 아니라 `count(p)`를 써야 null이 0으로 세어집니다.

### LAB 1-6. MERGE의 함정: 패턴 전체 기준

```cypher
MERGE (u:User {id: 9999})-[:BOUGHT]->(p:Product {id: 0})
RETURN u.name, p.name;

MATCH (u:User {id: 9999}) RETURN count(u) AS users_9999;
MATCH (p:Product {id: 0}) RETURN count(p) AS products_0;
```

예상과 달리 `users_9999 = 2`, `products_0 = 2`입니다. `MERGE`는 **이 패턴 전체**(9999가 0번 상품을 산 관계)가 없으니 **노드까지 전부 새로 만들었습니다.** 기존 노드에 관계만 붙이려면 노드를 따로 MERGE/MATCH한 뒤 관계만 MERGE합니다.

```cypher
MATCH (u:User {id: 9999}) WHERE u.name IS NULL DETACH DELETE u;
MATCH (p:Product {id: 0}) WHERE p.name IS NULL DETACH DELETE p;

MATCH (u:User {id: 9999}), (p:Product {id: 0})
MERGE (u)-[b:BOUGHT]->(p)
  ON CREATE SET b.qty = 1
RETURN u.name, b.qty, p.name;

MATCH (u:User {id: 9999}) RETURN count(u) AS users_9999;
```

이제 노드는 1개씩 그대로이고 관계만 생깁니다. 같은 쿼리를 다시 실행해도 관계가 늘지 않습니다(멱등).

### LAB 1-7. 정리

```cypher
MATCH (u:User {id: 9999}) DETACH DELETE u;
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 쉼표로 이어지지 않은 패턴 | `MATCH (a:User), (b:Product)` → 모든 조합(카티션 곱) 1000×200 | 관계로 연결하거나, 정말 필요할 때만 (경고 메시지가 뜸) |
| 상한 없는 가변 길이 `*` | 연결이 많은 그래프에서 경로 수가 폭발 | 항상 상한 지정(`*1..4`), 최단 경로는 `SHORTEST` |
| `MERGE`는 패턴 전체 기준 | 중복 노드 생성 | 노드는 키로 각각 MERGE, 관계는 따로 MERGE, 키에 유니크 제약(03강) |
| `MERGE`도 동시에 실행되면 | 제약이 없으면 같은 노드가 두 개 생길 수 있음 | 유니크 제약이 있어야 동시 MERGE가 안전 |
| `count(*)` vs `count(x)` | OPTIONAL MATCH 뒤 `count(*)`는 null 행도 1로 셈 | `count(x)` |
| 속성 이름 오타 | 에러 없이 null | 경고(`UnknownPropertyKeyWarning`) 확인, 타입 제약 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 결과가 0행 | 방향(`->` vs `<-`), 레이블·관계 타입 대소문자, 속성 타입(`'42'` vs `42`) |
| 결과 행이 예상보다 많음 | 패턴 조합이 곱해짐 → `count(DISTINCT x)`, `WITH`로 먼저 줄이기 |
| 쿼리가 끝나지 않음 | 상한 없는 `*`, 카티션 곱 경고, `EXPLAIN`으로 계획 확인(03강) |
| 노드가 중복 생성됨 | `MERGE` 패턴 범위, 유니크 제약 유무 |

## 확인 문제

1. "user42를 팔로우하는데 user42는 그 사람을 팔로우하지 않는" 사람을 찾는 Cypher는?
2. `MERGE (a:User {id: 1})-[:FOLLOWS]->(b:User {id: 2})`를 두 노드가 이미 있을 때 실행하면 어떻게 되나요?
3. 쉼표로 연결된 `MATCH (a:User), (b:Product) RETURN count(*)`의 결과는?

<details><summary>답 보기</summary>

1. `MATCH (f:User)-[:FOLLOWS]->(me:User {id: 42}) WHERE NOT (me)-[:FOLLOWS]->(f) RETURN f.name`
2. 관계가 없다면 패턴 전체가 없는 것이므로 id 1, 2인 **새 노드 두 개와 관계**를 만듭니다. 기존 노드에 관계만 붙이려면 `MATCH (a:User {id:1}), (b:User {id:2}) MERGE (a)-[:FOLLOWS]->(b)`.
3. 200,000 (User 1,000 × Product 200)입니다. 연결되지 않은 두 패턴의 모든 조합입니다.

</details>

---

[← 00 전체 구조](00-overview-first-graph.md) · [학습 순서](../learning-path.md) · [다음: 02 저장 구조 →](02-storage.md)
