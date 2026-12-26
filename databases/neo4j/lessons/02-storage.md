# 02. 저장 구조 딥다이브 — 고정 크기 레코드와 관계 체인 (index-free adjacency)

[← 01 Cypher 패턴](01-cypher.md) · [학습 순서](../learning-path.md) · [다음: 03 인덱스·실행 계획 →](03-indexes-plans.md)

[용어 사전](../glossary.md) · [공식 문서: Store formats](https://neo4j.com/docs/operations-manual/current/database-internals/store-formats/)

김 씨가 아는 사람을 찾을 때 모든 관계를 처음부터 읽어야 할까요? Neo4j의 레코드 형식에서는 사람을 나타내는 **노드**에 첫 관계의 번호가 있습니다. 그 번호로 저장 위치를 계산한 뒤 다음 관계의 번호를 따라갑니다.

이 강의를 마치면:

- `/data` 아래의 store 파일들이 각각 무엇을 담는지 설명합니다.
- 관계를 따라가는 비용이 전체 데이터 크기가 아니라 **그 노드의 관계 수**에 비례한다는 것을 `PROFILE`의 db hits로 확인합니다.
- 관계가 아주 많은 노드(dense node, supernode)가 어떻게 따로 관리되는지 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Record (레코드) | 같은 크기의 칸이 줄지어 있는 사물함 | 노드 15바이트, 관계 34바이트, 속성 41바이트(aligned 형식) |
| ID | 사물함 번호 | 레코드 위치. `ID × 크기`로 바로 찾아감 |
| 관계 체인 | 기차 객차의 연결 고리 | 한 노드에 연결된 관계를 다음 관계의 번호로 이어 두어 차례로 찾을 수 있게 한 구조 |
| Index-free adjacency | 옆 사람 손을 잡고 있음 | 이웃을 찾을 때 인덱스를 거치지 않고 포인터를 따라감 |
| Dense node | 팔로워 수백만인 연예인 | 관계가 50개(기본) 이상인 노드. 타입·방향별로 묶은 그룹 레코드를 따로 둠 |
| Count store | 미리 세어 둔 집계표 | 레이블별 노드 수, 타입별 관계 수를 따로 저장 |
| Store format | 사물함 규격 | Community는 `aligned`, Enterprise 신규 DB 기본은 `block`(이웃 데이터를 한 블록에 모아 둠) |

## 2. 구조

**그림 2-1. 물리 구조: store 파일의 고정 크기 레코드와 포인터**

```mermaid
flowchart LR
    subgraph NS["nodestore.db (노드 15B씩)"]
        N42["노드 #42<br/>첫 관계 → r7<br/>첫 속성 → p100<br/>레이블: User"]
    end
    subgraph RS["relationshipstore.db (관계 34B씩)"]
        R7["관계 r7 FOLLOWS<br/>시작 #42 → 끝 #5<br/>#42의 다음 관계 → r9<br/>#5의 다음 관계 → r3"]
        R9["관계 r9 BOUGHT<br/>시작 #42 → 끝 #1003<br/>#42의 다음 관계 → (없음)"]
    end
    subgraph PS["propertystore.db (속성 41B씩)"]
        P100["p100: id=42, name→strings, city→strings"]
    end
    N42 -- "첫 관계" --> R7
    R7 -- "다음" --> R9
    N42 -- "첫 속성" --> P100
```

**그림 2-2. 논리 구조: 같은 데이터를 그래프로 본 모습**

```mermaid
flowchart LR
    U(("User #42<br/>id=42, name")) -- "FOLLOWS (r7)" --> F(("User #5"))
    U -- "BOUGHT (r9)" --> P(("Product #1003"))
    F -- "다른 관계 (r3)" --> X(("…"))
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class U,F,P store
```

| 파일 (`/data/databases/neo4j/`) | 담는 것 |
| --- | --- |
| `neostore.nodestore.db` | 노드 레코드: 사용 여부, 첫 관계 ID, 첫 속성 ID, 레이블 |
| `neostore.relationshipstore.db` | 관계 레코드: 시작·끝 노드, 타입, 양쪽 노드 기준 이전·다음 관계 ID, 첫 속성 ID |
| `neostore.relationshipgroupstore.db` | dense node의 타입·방향별 관계 묶음 |
| `neostore.propertystore.db` (+ `.strings`, `.arrays`) | 속성 레코드, 긴 문자열·배열은 별도 파일 |
| `neostore.labeltokenstore.db`, `...typestore.db` | 레이블·관계 타입 이름 ↔ 번호 |
| `neostore.counts.db` | 레이블별·타입별 개수 |
| `schema/index/...` | 인덱스 (03강) |
| `*.id` | 지워져서 다시 쓸 수 있는 ID 목록 |
| `/data/transactions/neo4j/` | 트랜잭션 로그·체크포인트 (05강) |

## 3. 동작 흐름: `(u:User {id:42})-[:FOLLOWS]->(f)` 따라가기

**그림 2-3. 동작 흐름: `(u:User {id:42})-[:FOLLOWS]->(f)` 따라가기**

```mermaid
sequenceDiagram
    autonumber
    participant R as 런타임
    participant N as nodestore
    participant RL as relationshipstore
    participant P as propertystore
    R->>N: 노드 #42 레코드 (42 × 15바이트 위치)
    N-->>R: 첫 관계 = r7
    loop 관계 체인
        R->>RL: r7 읽기 (7 × 34바이트 위치)
        RL-->>R: 타입 FOLLOWS, 끝 노드 #5, 다음 = r9
        R->>RL: r9 읽기
        RL-->>R: 타입 BOUGHT → 건너뜀, 다음 = 없음
    end
    R->>P: 노드 #5의 name 속성
```

- **전체 노드가 1,000개든 10억 개든** 노드 #42의 관계를 따라가는 비용은 #42에 붙은 관계 수만큼입니다. 관계형 DB에서 조인할 때마다 인덱스(B-tree)를 내려가는 비용(log N)이 없습니다.
- 대신 시작 노드를 **찾는** 비용은 인덱스가 없으면 레이블 전체 스캔입니다(03강).

## 4. 기능 한눈에

| 기능 | 명령 |
| --- | --- |
| 저장 형식 | `SHOW DATABASES YIELD name, store` |
| store 파일 보기 | `docker exec neo4j-lab ls -l /data/databases/neo4j` |
| 레이블별 개수 (count store) | `MATCH (u:User) RETURN count(u)` → `NodeCountFromCountStore` |
| 차수(관계 수) | `COUNT { (u)<-[:FOLLOWS]-() }` → `getDegree` |
| 설정 확인 | `CALL dbms.listConfig() YIELD name, value WHERE name = 'db.format'` |
| 실제 읽기 횟수 | `PROFILE` 결과의 `DB Hits` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　노드와 관계의 저장 방식 → 실제 탐색과 저장된 집계의 차이

1. **Skydive에 요청** “이 실습에서 ‘노드와 관계의 저장 방식’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 2-1. 저장 형식과 파일’입니다.
3. **결과 확인** **실제 탐색과 저장된 집계의 차이**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 팔로워 100만 명인 노드의 팔로워 수는 빠른데, "팔로워 중 서울 사람 수"는 느립니다. 왜일까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 7 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 2-1. 저장 형식과 파일

```cypher
SHOW DATABASES YIELD name, store, currentStatus;
CALL dbms.listConfig() YIELD name, value
WHERE name IN ['db.format', 'db.relationship_grouping_threshold']
RETURN name, value;
```

예상 출력:

<!-- lab: expect -->
```text
name, store, currentStatus
"neo4j", "record-aligned-1.1", "online"
"system", "record-aligned-1.1", "online"
name, value
"db.format", "aligned"
"db.relationship_grouping_threshold", "50"
```

예상: `record-aligned-1.1`, `db.format = aligned`, `db.relationship_grouping_threshold = 50`.

```bash
docker exec neo4j-lab ls -l /data/databases/neo4j | grep -E 'nodestore.db$|relationshipstore.db$|propertystore.db$'
docker exec neo4j-lab du -sh /data/databases/neo4j /data/transactions/neo4j
```

레코드 크기로 어림해 봅니다.

| 파일 | 레코드 수 | × 크기 | 예상 최소 크기 |
| --- | --- | --- | --- |
| nodestore | 노드 1,205개 | 15B | 약 18KB → 페이지 단위(8KB)로 올림 |
| relationshipstore | 관계 9,196개 | 34B | 약 313KB |

### LAB 2-2. count store: 세지 않고 아는 개수

```cypher
PROFILE MATCH (u:User) RETURN count(u);
PROFILE MATCH (u:User) WHERE u.city = 'seoul' RETURN count(u);
```

첫 번째 계획은 `NodeCountFromCountStore` 하나, **DB Hits 1**입니다. 미리 세어 둔 값을 읽기만 합니다. 조건이 붙은 두 번째는 `NodeByLabelScan` + `Filter`로 1,000개를 모두 읽습니다(약 2,000 db hits).

### LAB 2-3. 관계 따라가기 비용 = 관계 수

```cypher
PROFILE MATCH (u:User {id: 42})-[:FOLLOWS]->(f) RETURN count(f);
PROFILE MATCH (u:User {id: 42})-[:FOLLOWS]->()-[:FOLLOWS]->()-[:FOLLOWS]->(x) RETURN count(x);
```

계획에서 `Expand(All)` 상자의 DB Hits를 봅니다.

| 단계 | 예상 Rows | 예상 Expand DB Hits |
| --- | --- | --- |
| 1단계 | 5 | 10~20 |
| 3단계 | 약 120 | 단계별 20 → 80 → 450 정도 |

시작 노드 찾기(`NodeByLabelScan` + `Filter`, 약 2,000)가 전체 비용의 대부분이고, **관계 3단계를 따라가는 비용은 그보다 훨씬 작습니다.** 데이터가 100배 커져도 Expand 비용은 그대로이고 시작점 찾기만 커집니다. 시작점 비용은 03강에서 인덱스로 줄입니다.

### LAB 2-4. dense node: 팔로워 1,000명인 노드

```cypher
CREATE (:User {id: 5000, name: 'celebrity', city: 'seoul'});
MATCH (c:User {id: 5000}), (u:User) WHERE u.id < 1000
CREATE (u)-[:FOLLOWS {since: 2026}]->(c);
```

```cypher
PROFILE MATCH (c:User {id: 5000}) RETURN COUNT { (c)<-[:FOLLOWS]-() } AS followers;
PROFILE MATCH (c:User {id: 5000})<-[:FOLLOWS]-(f) WHERE f.city = 'busan' RETURN count(f);
```

| 쿼리 | 결과 | 핵심 상자 | DB Hits |
| --- | --- | --- | --- |
| 팔로워 수 | 1000 | `getDegree(...)` | **1** |
| 부산 팔로워 수 | 250 | `Expand(All)` → `Filter` | 약 1,000 + 1,000 |

관계가 50개를 넘으면 노드가 dense node로 바뀌고, 타입·방향별 관계 수를 따로 저장합니다. 그래서 **개수만 묻는 질문은 관계 1,000개를 읽지 않고** 바로 답합니다. 반면 팔로워의 속성(city)을 봐야 하는 질문은 1,000개를 모두 따라가야 합니다. 팔로워가 수백만인 노드를 지나는 탐색이 느려지는 이유이고, 05강의 "supernode" 사건에서 다시 다룹니다.

### LAB 2-5. 지운 공간

```cypher
MATCH (c:User {id: 5000}) DETACH DELETE c;
MATCH ()-[r:FOLLOWS]->() RETURN count(r);
```

```bash
docker exec neo4j-lab ls -l /data/databases/neo4j/neostore.relationshipstore.db
```

관계 1,000개를 지워도 파일 크기는 줄지 않습니다. 지운 레코드의 ID는 `.id` 파일에 기록되어 다음에 만드는 관계가 재사용합니다. 파일을 줄이려면 오프라인으로 `neo4j-admin database copy`를 씁니다(Enterprise·Community 모두 가능, DB 중지 필요).

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 시작점 찾기는 인덱스가 필요 | 인덱스 없으면 레이블 전체 스캔 | 시작점 조건 속성에 인덱스(03강) |
| dense node를 지나는 탐색 | 관계 수백만 개를 따라가며 느려짐 | 관계 타입을 세분화, 시간별 중간 노드, 차수만 쓰는 쿼리로 |
| 긴 문자열·큰 배열 속성 | 별도 파일로 가서 읽을 때마다 추가 I/O | 큰 본문은 외부 저장소에 두고 키만 저장 |
| 지워도 파일이 안 줄어듦 | 디스크 사용량 유지 | ID 재사용을 기다리거나 오프라인 `database copy` |
| 페이지 캐시보다 store가 큼 | 디스크 읽기가 늘어 탐색이 느려짐 | `server.memory.pagecache.size`를 store 크기 이상으로(05강) |
| aligned/standard 형식의 상한 | 노드·관계 수가 약 340억 개 수준에서 한계 | 초대형은 Enterprise `block` 형식 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 같은 탐색이 어떤 노드에서만 느림 | 그 노드의 차수(`COUNT { (n)--() }`), dense node 여부 |
| `count()`인데 느림 | 조건이 붙어 count store를 못 쓰는지 (`PROFILE`의 첫 상자) |
| 디스크 사용량이 계속 큼 | 대량 삭제 이력, 트랜잭션 로그 보존(`/data/transactions`) |

## 8. 더 보기 (선택)

- 저장 형식 비교(aligned, standard, high_limit, block): [Store formats](https://neo4j.com/docs/operations-manual/current/database-internals/store-formats/)
- 그래프 DB 내부 구조 해설: *Graph Databases*, 2nd ed. (O'Reilly) 6장 "Graph Database Internals"
- 소스: `community/record-storage-engine/` ([GitHub](https://github.com/neo4j/neo4j))

## 확인 문제

1. 노드 1억 개짜리 그래프에서 user42의 팔로우 대상 5명을 찾는 비용은 노드 1,000개짜리 그래프와 비교해 어떨까요? (user42는 이미 찾았다고 가정)
2. 팔로워 100만 명인 노드의 팔로워 수는 빠른데, "팔로워 중 서울 사람 수"는 느립니다. 왜일까요?
3. 관계 레코드가 시작 노드와 끝 노드 양쪽의 "다음 관계"를 모두 가지는 이유는?

<details><summary>답 보기</summary>

1. 거의 같습니다. 노드 #42의 관계 체인만 따라가므로 전체 크기와 무관합니다(index-free adjacency).
2. 팔로워 수는 dense node의 관계 그룹에 저장된 개수를 바로 읽지만, 도시를 보려면 관계 100만 개를 따라가 각 노드의 속성을 읽어야 하기 때문입니다.
3. 관계는 양 끝 노드 모두의 관계 체인에 속하기 때문입니다. 그래서 어느 쪽 노드에서 출발해도(방향과 무관하게) 같은 관계를 따라갈 수 있습니다.

</details>

---

[← 01 Cypher 패턴](01-cypher.md) · [학습 순서](../learning-path.md) · [다음: 03 인덱스·실행 계획 →](03-indexes-plans.md)
