# 04. 경로·추천 딥다이브 — 최단 경로와 경로 수 폭발

[← 03 인덱스·실행 계획](03-indexes-plans.md) · [학습 순서](../learning-path.md) · [다음: 05 트랜잭션·운영 →](05-operations.md)

[용어 사전](../glossary.md) · [Cypher 매뉴얼: Shortest paths](https://neo4j.com/docs/cypher-manual/current/patterns/shortest-paths/) · [Quantified path patterns](https://neo4j.com/docs/cypher-manual/current/patterns/variable-length-patterns/)

두 사람을 가장 짧게 잇는 경로가 궁금한가요? 아니면 네 단계 안에 만날 수 있는 사람이 궁금한가요? 첫 질문에는 `SHORTEST`를 쓰고, 두 번째는 `{1,4}`로 범위를 정합니다. 상한을 두지 않으면 확인할 경로가 급격히 늘 수 있습니다.

이 강의를 마치면:

- `SHORTEST 1`, `SHORTEST k`, `ALL SHORTEST`로 최단 경로를 찾고 차이를 설명합니다.
- 반복 패턴(quantified path pattern)으로 "중간 노드가 모두 부산 사람인 경로" 같은 조건을 겁니다.
- 단계를 늘릴 때 경로 수와 도달한 사람 수가 어떻게 다르게 늘어나는지 측정합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 경로 (path) | 지나간 길 전체 | 노드–관계–노드–… 의 나열. `length(p)`는 관계 수 |
| 홉 (hop) | 몇 다리 건넜나 | 관계 하나 = 1홉 |
| `SHORTEST 1` | 가장 짧은 길 하나 | 홉 수가 가장 적은 경로 하나 |
| `ALL SHORTEST` | 가장 짧은 길 전부 | 최소 홉 수와 같은 길이의 경로 모두 |
| `SHORTEST k` | 짧은 순으로 k개 | 길이가 다른 경로도 포함 |
| 반복 패턴 `{1,4}` | 같은 걸음을 1~4번 | `(a)-[:FOLLOWS]->{1,4}(b)`, 괄호로 묶어 조건도 반복 가능 |
| 경로 수 폭발 | 갈림길이 매번 5개면 5, 25, 125, … | 단계마다 여러 갈래로 나뉘어, 같은 사람에게 도달하는 경로까지 세면 후보가 급격히 늘어나는 현상 |
| 양방향 BFS | 양쪽 끝에서 동시에 길 찾기 | 최단 경로 알고리즘이 탐색량을 줄이는 방법 |

## 2. 구조: 질문별 도구

**그림 4-1. 논리 구조: 질문별 경로 도구 고르기**

```mermaid
flowchart TB
    Q{"무엇을 묻나?"}
    Q -->|"A와 B 사이 가장 짧은 연결"| S1["SHORTEST 1 / ALL SHORTEST<br/>양방향 BFS, 최단 길이에서 멈춤"]
    Q -->|"A에서 N다리 안의 사람들"| R["(a)-[:R]->{1,N}(b)<br/>+ count(DISTINCT b)"]
    Q -->|"조건을 만족하는 길만"| QP["((x)-[:R]->(y) WHERE 조건){1,N}"]
    Q -->|"가중치 최단 경로, 중심성, 커뮤니티"| GDS["Graph Data Science 플러그인<br/>(Dijkstra, PageRank, Louvain …)"]
```

**물리 구조: 해당 없음** — 경로 쿼리도 [02강](02-storage.md)의 관계 포인터를 따라가는 같은 실행 위치를 씁니다. 이 강의는 어떤 질문에 어떤 패턴을 쓰는지(논리)만 다룹니다.

| 질문 | 써야 할 것 | 피해야 할 것 |
| --- | --- | --- |
| 최단 경로 | `SHORTEST 1 (a)-[:R]->+(b)` | `MATCH p=(a)-[:R]->+(b)`로 전부 찾아 정렬 |
| N다리 안 사람 수 | `{1,N}` + `count(DISTINCT b)` | 상한 없는 `+`, `*` |
| 비용(거리·금액) 기준 최단 | GDS Dijkstra | 모든 경로를 찾아 합계 비교 |

## 3. 동작 흐름: SHORTEST가 일찍 멈추는 이유

**그림 4-2. 동작 흐름: SHORTEST가 일찍 멈추는 이유**

```mermaid
sequenceDiagram
    autonumber
    participant A as 출발 user0 쪽
    participant B as 도착 user500 쪽
    participant M as 만나는 지점
    A->>A: 1홉: user0이 팔로우하는 5명
    B->>B: 1홉: user500을 팔로우하는 사람들
    A->>A: 2홉 확장 (작은 쪽부터 번갈아)
    B->>B: 2홉 확장
    A->>M: 양쪽 탐색이 같은 노드에서 만남
    M-->>A: 최단 길이 4 확정 → 더 긴 경로는 보지 않음
```

반대로 `MATCH p = (a)-[:FOLLOWS]->+(b {id: 500})`는 **길이와 상관없이 가능한 모든 경로**를 찾으려 하므로, 이 작은 그래프(사용자 1,000명)에서도 끝나지 않습니다.

## 4. 기능 한눈에

| 기능 | Cypher |
| --- | --- |
| 최단 경로 하나 | `MATCH p = SHORTEST 1 (a)-[:FOLLOWS]->+(b) RETURN p` |
| 최단 경로 모두 | `MATCH p = ALL SHORTEST (a)-[:FOLLOWS]->+(b)` |
| 짧은 순 k개 | `MATCH p = SHORTEST 3 (a)-[:FOLLOWS]->+(b)` |
| 옛 문법 (Cypher 5) | `shortestPath((a)-[:FOLLOWS*]->(b))` |
| 범위 반복 | `(a)-[:FOLLOWS]->{1,4}(b)` |
| 반복 안에 조건 | `(a)((x)-[:FOLLOWS]->(y) WHERE y.city = 'busan'){1,3}(b)` |
| 경로 분해 | `nodes(p)`, `relationships(p)`, `length(p)` |
| 리스트 변환 | `[n IN nodes(p) \| n.name]` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 사람으로 이어지는 여러 경로 → 중복 제거 전후의 추천 후보

1. **Skydive에 요청** “이 실습에서 ‘같은 사람으로 이어지는 여러 경로’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 4-1. 최단 경로 세 가지’입니다.
3. **결과 확인** **중복 제거 전후의 추천 후보**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** SHORTEST 1과 ALL SHORTEST의 결과가 다른 경우는?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 5 / 기본 제외 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: skip reason="대화형 셸" -->
```bash
docker exec -it neo4j-lab cypher-shell -u neo4j -p neo4jlab-password
```

### LAB 4-1. 최단 경로 세 가지

```cypher
MATCH p = SHORTEST 1 (a:User {id: 0})-[:FOLLOWS]->+(b:User {id: 500})
RETURN length(p) AS hops, [n IN nodes(p) | n.id] AS route;

MATCH p = ALL SHORTEST (a:User {id: 0})-[:FOLLOWS]->+(b:User {id: 500})
RETURN count(p) AS shortest_paths, min(length(p)) AS hops;

MATCH p = SHORTEST 3 (a:User {id: 0})-[:FOLLOWS]->+(b:User {id: 500})
RETURN length(p) AS hops, [n IN nodes(p) | n.id] AS route;
```

예상 출력:

<!-- lab: expect -->
```text
hops, route
4, [0, 202, 218, 128, 500]
shortest_paths, hops
1, 4
hops, route
4, [0, 202, 218, 128, 500]
...
```

`SHORTEST 3`의 나머지 두 줄은 길이 5 경로입니다(예: `5, [0, 303, 24, 69, 285, 500]`). 길이가 같은 경로끼리는 어느 것이 뽑히는지와 순서가 실행마다 달라질 수 있어서 비교에서 뺐습니다.

예상:

| 쿼리 | 결과 |
| --- | --- |
| `SHORTEST 1` | 4홉, `[0, 202, 218, 128, 500]` |
| `ALL SHORTEST` | 4홉짜리 경로 1개 |
| `SHORTEST 3` | 4홉 1개 + 5홉 2개 |

옛 문법 `shortestPath()`도 같은 답을 냅니다.

```cypher
MATCH p = shortestPath((a:User {id: 0})-[:FOLLOWS*]->(b:User {id: 500}))
RETURN length(p) AS hops;
```

### LAB 4-2. 여러 관계 타입을 섞은 연결

```cypher
MATCH p = SHORTEST 1 (a:User {id: 0})-[:FOLLOWS|BOUGHT]-+(b:User {id: 999})
RETURN [n IN nodes(p) | coalesce(n.name, toString(n.id))] AS route,
       [r IN relationships(p) | type(r)] AS via;
```

예: `user0 → user957 → product53 ← user94 → user999`. 방향 없이(`-+`) 팔로우와 구매를 모두 따라가면 "같은 상품을 산 사람"을 거쳐 연결됩니다. 사기 탐지(같은 카드·기기를 쓴 계정 연결)나 영향 분석이 이런 모양입니다.

### LAB 4-3. 경로 수 폭발 측정

```cypher
MATCH (a:User {id: 0}) MATCH p = (a)-[:FOLLOWS]->{1,3}(b)
RETURN count(p) AS paths, count(DISTINCT b) AS people;

MATCH (a:User {id: 0}) MATCH p = (a)-[:FOLLOWS]->{1,4}(b)
RETURN count(p) AS paths, count(DISTINCT b) AS people;

MATCH (a:User {id: 0}) MATCH p = (a)-[:FOLLOWS]->{1,6}(b)
RETURN count(p) AS paths, count(DISTINCT b) AS people;

MATCH (a:User {id: 0}) MATCH p = (a)-[:FOLLOWS]->{1,8}(b)
RETURN count(p) AS paths, count(DISTINCT b) AS people;
```

| 최대 홉 | 경로 수 | 도달한 사람 |
| --- | --- | --- |
| 3 | 155 | 147 |
| 4 | 779 | 487 |
| 6 | 19,366 | 966 |
| 8 | 480,641 | 999 |

사람 수는 1,000명에서 멈추지만 **경로 수는 계속 25배씩** 늘어납니다. 8홉에서 이미 48만 개, 10홉이면 수천만 개입니다. "N다리 안에 누가 있나"가 질문이라면 경로를 다 만들 필요가 없습니다. 실무에서는 홉 상한을 작게(보통 3~4) 두고, 더 넓은 범위는 GDS의 BFS 같은 알고리즘을 씁니다.

상한 없이 모든 경로를 찾는 아래 쿼리는 **실행하지 마세요**(끝나지 않습니다). 실행했다면 다른 터미널에서 `SHOW TRANSACTIONS`로 찾고 `TERMINATE TRANSACTION '<id>'`로 멈춥니다(05강).

<!-- lab: skip reason="일부러 오래 도는 위험한 쿼리" -->
```cypher
MATCH p = (a:User {id: 0})-[:FOLLOWS]->+(b:User {id: 500}) RETURN count(p);
```

### LAB 4-4. 반복 안에 조건 걸기

```cypher
MATCH p = (a:User {id: 0})((x)-[:FOLLOWS]->(y) WHERE y.city = 'busan'){1,3}(b)
RETURN count(p) AS paths, collect(DISTINCT b.id)[0..10] AS reached;
```

"거쳐 가는 사람이 **모두** 부산 사람인 경로"입니다. 조건을 반복 블록 안에 넣으면 각 단계에서 바로 걸러서 탐색량이 크게 줄어듭니다. 경로를 다 만든 뒤 `WHERE all(n IN nodes(p) WHERE ...)`로 거르는 것보다 훨씬 쌉니다.

### LAB 4-5. 추천 쿼리 다듬기

01강의 협업 필터링을 홉 상한과 가중치로 다듬습니다.

```cypher
MATCH (me:User {id: 42})-[:BOUGHT]->(p:Product)<-[:BOUGHT]-(other:User)
WHERE other <> me
WITH me, other, count(p) AS overlap
ORDER BY overlap DESC LIMIT 20
MATCH (other)-[b:BOUGHT]->(rec:Product)
WHERE NOT (me)-[:BOUGHT]->(rec)
RETURN rec.name, sum(overlap * b.qty) AS score, count(DISTINCT other) AS buyers
ORDER BY score DESC, rec.name LIMIT 5;
```

1단계에서 **나와 많이 겹치는 사람 20명만** 남기고(`LIMIT 20`) 2단계로 넘어갑니다. 중간 결과를 줄이는 `WITH … LIMIT`이 큰 그래프에서 추천 쿼리를 빠르게 유지하는 핵심입니다.

### LAB 4-6. Graph Data Science 플러그인 (선택, 인터넷 필요)

가중치 최단 경로(Dijkstra), PageRank, 커뮤니티 탐지는 GDS 플러그인으로 합니다. Community용 GDS는 무료입니다.

<!-- lab: skip reason="GDS 플러그인을 인터넷에서 내려받음" -->
```bash
docker rm -f neo4j-lab
docker run -d --name neo4j-lab \
  -p 127.0.0.1:7474:7474 -p 127.0.0.1:7687:7687 \
  -e NEO4J_AUTH=neo4j/neo4jlab-password \
  -e NEO4J_server_memory_heap_max__size=1G -e NEO4J_server_memory_pagecache_size=512M \
  -e NEO4J_PLUGINS='["graph-data-science"]' \
  -v neo4j-lab-data:/data -v "$NEO4J_LAB/import:/var/lib/neo4j/import" \
  neo4j:2026.10.2-community
```

<!-- lab: skip reason="GDS 플러그인 필요(앞 블록)" -->
```cypher
CALL gds.graph.project('follows', 'User', 'FOLLOWS');
CALL gds.pageRank.stream('follows') YIELD nodeId, score
RETURN gds.util.asNode(nodeId).name AS user, round(score, 3) AS score
ORDER BY score DESC LIMIT 5;
CALL gds.graph.drop('follows');
```

데이터 볼륨(`neo4j-lab-data`)은 그대로라 기존 데이터가 남아 있습니다. GDS는 그래프를 메모리에 투영(project)한 뒤 알고리즘을 돌리므로 힙을 넉넉히 줍니다. 이 LAB은 플러그인 다운로드가 필요해 저장소 검증에서는 실행하지 않았습니다.

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 상한 없는 `+`, `*` (SHORTEST 없이) | 경로 수 폭발, 메모리·시간 소진 | 항상 `{1,N}` 상한, 최단은 `SHORTEST` |
| Cypher의 최단 경로는 홉 수 기준 | 거리·비용 가중치는 반영 안 됨 | GDS Dijkstra/A* |
| dense node를 지나는 경로 | 한 노드에서 수천~수백만 갈래 | 관계 타입 세분화, 반복 블록 안 조건, 특정 노드 제외 |
| 경로를 다 만든 뒤 거르기 | 불필요한 경로까지 생성 | 조건을 반복 블록 안으로 |
| `ALL SHORTEST`도 많을 수 있음 | 최단 길이 경로가 수천 개인 그래프 | `SHORTEST k`로 개수 제한 |
| GDS 투영은 메모리 사본 | 그래프가 크면 힙 부족 | 필요한 레이블·관계만 투영, 메모리 추정(`gds.graph.project.estimate`) |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 경로 쿼리가 끝나지 않음 | 상한 유무, `SHOW TRANSACTIONS`로 실행 시간, `TERMINATE TRANSACTION` |
| 최단 경로가 없다고 나옴 | 방향(`->+` vs `-+`), 관계 타입, 실제 연결 여부 |
| 추천 결과가 인기 상품뿐 | 인기 상품이 dense node. 인기도로 나눠 점수 보정 |
| GDS 프로시저가 없음 | `NEO4J_PLUGINS` 설정, `SHOW PROCEDURES YIELD name WHERE name STARTS WITH 'gds'` |

## 확인 문제

1. `SHORTEST 1`과 `ALL SHORTEST`의 결과가 다른 경우는?
2. "3다리 안에 있는 사람 수"를 구할 때 `count(p)` 대신 `count(DISTINCT b)`를 써야 하는 이유는?
3. 지하철 노선도에서 "환승 횟수가 아니라 이동 시간이 가장 짧은 경로"를 찾으려면?

<details><summary>답 보기</summary>

1. 최단 길이의 경로가 여러 개일 때입니다. `SHORTEST 1`은 그중 하나, `ALL SHORTEST`는 모두 돌려줍니다.
2. 같은 사람에게 가는 경로가 여러 개라서 `count(p)`는 사람을 중복으로 셉니다. LAB 4-3에서 경로 779개에 사람은 487명이었습니다.
3. 관계에 시간 속성을 두고 GDS의 Dijkstra(가중치 최단 경로)를 씁니다. Cypher의 `SHORTEST`는 홉 수 기준입니다.

</details>

---

[← 03 인덱스·실행 계획](03-indexes-plans.md) · [학습 순서](../learning-path.md) · [다음: 05 트랜잭션·운영 →](05-operations.md)
