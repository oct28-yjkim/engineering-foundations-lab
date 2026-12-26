# 05. 트랜잭션·메모리·운영 딥다이브 — 잠금, 교착, 대량 적재, 백업, 장애 훈련

[← 04 경로·추천](04-paths.md) · [학습 순서](../learning-path.md) · [코스 개요](../README.md)

[용어 사전](../glossary.md) · [Operations Manual](https://neo4j.com/docs/operations-manual/current/) · [트랜잭션 관리](https://neo4j.com/docs/operations-manual/current/database-internals/transaction-management/)

두 작업이 각자 다른 노드를 잠근 뒤 상대가 잠근 노드를 고치려 합니다. 서로 기다리느라 어느 쪽도 진행하지 못하는 **교착 상태**입니다. Neo4j가 어느 작업을 중단시키는지 확인하고, 쿼리 실행과 저장소 읽기에 쓰는 메모리도 구분합니다.

이 강의를 마치면:

- 터미널 두 개로 잠금 대기와 교착 감지를 재현합니다.
- 실행 중인 쿼리를 찾아 강제로 멈춥니다.
- 큰 쓰기를 `CALL { } IN TRANSACTIONS`로 나눠 메모리 부족을 피하고, CSV를 `LOAD CSV`로 적재합니다.
- 오프라인 dump로 백업하고 복원합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 트랜잭션 | 은행 이체 한 건 | 전부 되거나 전부 안 되는 작업 묶음. 기본은 쿼리 하나가 트랜잭션 하나 |
| 쓰기 잠금 | 화장실 "사용 중" 표시 | 한 작업이 노드나 관계를 바꿀 때 해당 작업이 끝날 때까지 다른 작업이 같은 대상을 수정하지 못하게 하는 장치 |
| 교착 (deadlock) | 좁은 골목에서 마주 선 차 두 대 | A는 B가 쥔 잠금을, B는 A가 쥔 잠금을 기다림 → Neo4j가 한쪽을 실패시킴 |
| 트랜잭션 로그 | 작업 일지 | 커밋된 변경을 먼저 기록하는 파일(`/data/transactions`). 장애 복구의 근거 |
| 체크포인트 | 일지 내용을 장부에 반영 | 페이지 캐시의 변경을 store 파일에 쓰기 (기본 15분 또는 10만 트랜잭션마다) |
| 페이지 캐시 | 자주 보는 책을 책상에 | store 파일을 메모리에 올려 둔 것. 그래프 전체가 들어가면 가장 빠름 |
| 힙 (heap) | 계산용 메모장 | 쿼리 중간 결과, 트랜잭션 상태가 쓰는 JVM 메모리 |
| dump / load | 이삿짐 싸기 / 풀기 | DB 하나를 파일 하나로 내보내고 되살리는 오프라인 백업 |

## 2. 구조

**그림 5-1. 물리 구조: JVM 힙·페이지 캐시·잠금 관리자·로그**

```mermaid
flowchart LR
    subgraph JVM["Neo4j 프로세스"]
        HEAP["JVM 힙<br/>server.memory.<br/>heap.max_size<br/>쿼리 실행 · 트랜잭션 상태"]
        PC["페이지 캐시 (힙 밖)<br/>server.memory.<br/>pagecache.size<br/>store 파일 사본"]
        LM["잠금 관리자<br/>노드·관계 단위 잠금 · 교착 감지"]
    end
    T1["트랜잭션 A"] --> LM
    T2["트랜잭션 B"] --> LM
    LM --> PC
    T1 -- "커밋" --> TX[("transactions/<br/>트랜잭션 로그")]
    PC -- "체크포인트" --> ST[("databases/<br/>store 파일")]
```

**그림 5-2. 논리 구조: 교착을 만드는 잠금 대기 관계**

```mermaid
flowchart LR
    TA["트랜잭션 A"] -- "보유" --> N1(("Account 1"))
    TB["트랜잭션 B"] -- "보유" --> N2(("Account 2"))
    TA -. "대기" .-> N2
    TB -. "대기" .-> N1
    DD["교착 감지"] -- "한쪽을 DeadlockDetected로 실패" --> TB
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class TA,TB proc
    class N1,N2 store
    class DD ctrl
```

| 메모리 | 크기 정하는 법 | 부족하면 |
| --- | --- | --- |
| 페이지 캐시 | store 크기(+성장분)만큼 | 디스크 읽기 증가 → 탐색이 느려짐 |
| 힙 | 동시 쿼리 수 × 쿼리 크기 | `MemoryLimitExceeded`, GC 정지, `OutOfMemoryError` |
| OS·기타 | 남겨 둠 (1GB 이상) | 컨테이너가 OOM으로 죽음 |

권장값 계산: `docker exec neo4j-lab neo4j-admin server memory-recommendation --memory=8g`.

## 3. 동작 흐름: 교착 감지

**그림 5-3. 동작 흐름: 교착 감지**

```mermaid
sequenceDiagram
    autonumber
    participant A as 트랜잭션 A
    participant L as 잠금 관리자
    participant B as 트랜잭션 B
    A->>L: Account 1 쓰기 잠금 요청 → 획득
    B->>L: Account 2 쓰기 잠금 요청 → 획득
    A->>L: Account 2 잠금 요청 → B가 쥐고 있음, 대기
    B->>L: Account 1 잠금 요청 → A가 쥐고 있음
    L->>L: 대기 그래프에 원(A→B→A) 발견
    L-->>B: DeadlockDetected 오류 (B 롤백, 잠금 해제)
    L-->>A: Account 2 잠금 획득 → 계속 진행
    A->>L: COMMIT
```

교착은 **버그가 아니라 정상적인 동시성 결과**입니다. 애플리케이션은 `DeadlockDetected`(일시적 오류, `Neo.TransientError.*`)를 받으면 재시도해야 합니다. 공식 드라이버의 관리형 트랜잭션(`execute_write`)은 일시적 오류를 자동으로 재시도합니다.

## 4. 기능 한눈에

| 기능 | 명령 |
| --- | --- |
| 명시적 트랜잭션 (cypher-shell) | `:begin` … `:commit` / `:rollback` |
| 실행 중인 트랜잭션 | `SHOW TRANSACTIONS YIELD transactionId, currentQuery, status, elapsedTime` |
| 강제 종료 | `TERMINATE TRANSACTION 'neo4j-transaction-123'` |
| 나눠서 커밋 | `CALL { ... } IN TRANSACTIONS OF 1000 ROWS` (cypher-shell은 `:auto` 접두어) |
| CSV 적재 | `LOAD CSV WITH HEADERS FROM 'file:///x.csv' AS row ...` |
| 설정 확인 | `SHOW SETTINGS YIELD name, value WHERE name STARTS WITH 'server.memory'` |
| 메모리 권장값 | `neo4j-admin server memory-recommendation` |
| 백업·복원 (오프라인) | `neo4j-admin database dump` / `load` |
| 대량 초기 적재 (오프라인) | `neo4j-admin database import full` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　변경 중인 트랜잭션과 자원 사용 → 완료·대기·취소 상태

1. **Skydive에 요청** “이 실습에서 ‘변경 중인 트랜잭션과 자원 사용’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 5-1. 명시적 트랜잭션과 롤백’입니다.
3. **결과 확인** **완료·대기·취소 상태**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** DuckDB는 같은 행을 동시에 고치면 바로 실패시키고, Neo4j는 기다립니다. 각각의 장단점은?

실행기 계획 · 출력 대조 3 / 실행 후 직접 확인 12 / 기본 제외 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 5-1. 명시적 트랜잭션과 롤백

<!-- lab: skip reason="대화형 셸" -->
```bash
docker exec -it neo4j-lab cypher-shell -u neo4j -p neo4jlab-password
```

```text
:begin
CREATE (:Account {id: 1, bal: 100}), (:Account {id: 2, bal: 100});
MATCH (a:Account) RETURN a.id, a.bal;
:rollback
MATCH (a:Account) RETURN count(a);
```

`:rollback` 뒤에는 0개입니다. 이번에는 실제로 만들어 둡니다.

```cypher
CREATE (:Account {id: 1, bal: 100}), (:Account {id: 2, bal: 100});
MATCH (a:Account) RETURN a.id, a.bal ORDER BY a.id;
```

### LAB 5-2. 잠금 대기와 교착 (터미널 두 개)

두 터미널에서 각각 `docker exec -it neo4j-lab cypher-shell -u neo4j -p neo4jlab-password`를 엽니다. 아래 순서대로 **번호 순서를 지켜** 한 줄씩 실행합니다.

| 순서 | 터미널 A | 터미널 B |
| --- | --- | --- |
| 1 | `:begin` | |
| 2 | `MATCH (a:Account {id: 1}) SET a.bal = a.bal - 10;` | |
| 3 | | `:begin` |
| 4 | | `MATCH (a:Account {id: 2}) SET a.bal = a.bal - 20;` |
| 5 | `MATCH (a:Account {id: 2}) SET a.bal = a.bal + 10;` ← **멈춤(대기)** | |
| 6 | | `MATCH (a:Account {id: 1}) SET a.bal = a.bal + 20;` |
| 7 | (5번이 진행됨) | 교착 오류 |
| 8 | `:commit` | `:rollback` |

6번에서 터미널 B에 다음 오류가 나옵니다.

```text
ForsetiClient[transactionId=…] can't acquire EXCLUSIVE NODE(…) because it would form this deadlock wait cycle: …
```

5번에서 멈춰 있던 A는 B가 롤백되며 잠금을 풀자 바로 진행됩니다. 결과를 확인합니다.

```cypher
MATCH (a:Account) RETURN a.id, a.bal ORDER BY a.id;
```

예상: `1 | 90`, `2 | 110` — A의 이체만 반영. **예방법:** 여러 노드를 고칠 때 항상 같은 순서(예: id 오름차순)로 잠그면 원이 생기지 않습니다.

### LAB 5-3. 실행 중인 쿼리 찾아 멈추기

터미널 A에서 04강의 위험한 쿼리를 일부러 실행합니다.

<!-- lab: skip reason="다른 터미널(일부러 오래 도는 쿼리)" -->
```cypher
MATCH p = (a:User {id: 0})-[:FOLLOWS]->+(b:User {id: 500}) RETURN count(p);
```

터미널 B에서:

```cypher
SHOW TRANSACTIONS YIELD transactionId, currentQuery, status, elapsedTime
WHERE currentQuery CONTAINS 'FOLLOWS'
RETURN transactionId, status, elapsedTime;
```

<!-- lab: skip reason="앞 단계에서 본 transactionId가 필요" -->
```cypher
TERMINATE TRANSACTION 'neo4j-transaction-123';   // 위에서 본 transactionId
```

터미널 A에 `The transaction has been terminated`가 나옵니다. 운영에서는 `db.transaction.timeout`(예: `30s`)을 설정해 이런 쿼리가 자동으로 끊기게 합니다.

### LAB 5-4. 트랜잭션 메모리 한도

트랜잭션 하나가 쓸 수 있는 힙을 제한하고 큰 쓰기를 해 봅니다. 컨테이너를 설정과 함께 다시 만듭니다(데이터 볼륨은 유지).

```bash
neo4j_run -e NEO4J_db_memory_transaction_max=20m   # docker rm -f 후 같은 볼륨으로 docker run, 준비될 때까지 대기
```

`neo4j_run`은 [env.sh](../labs/env.sh)의 함수로, [LAB 환경 준비](../labs/README.md)의 `docker run` 명령에 `-e` 설정 하나를 더한 것입니다.

<!-- lab: expect-fail -->
```cypher
UNWIND range(1, 300000) AS i
CREATE (:Temp {i: i, pad: 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'});
```

예상 출력:

<!-- lab: expect -->
```text
51N72: system configuration or operation exception - memory pool out of memory. Failed to allocate memory in a memory pool. See db.memory.transaction.max in the neo4j.conf file.
```

오류 코드 `51N72`(memory pool out of memory)가 `db.memory.transaction.max`를 가리킵니다. 트랜잭션 하나에 30만 노드를 모두 담으려 했기 때문입니다. 나눠서 커밋하면 성공합니다. cypher-shell에서는 앞에 `:auto`를 붙여야 합니다.

```text
:auto UNWIND range(1, 300000) AS i
CALL (i) {
  CREATE (:Temp {i: i, pad: 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'})
} IN TRANSACTIONS OF 10000 ROWS;
```

```cypher
MATCH (t:Temp) RETURN count(t);
```

```text
:auto MATCH (t:Temp)
CALL (t) { DETACH DELETE t } IN TRANSACTIONS OF 10000 ROWS;
```

**큰 삭제도 같은 방식**으로 해야 합니다. `MATCH (t:Temp) DETACH DELETE t` 한 번으로 수백만 개를 지우면 같은 한도에 걸립니다. 실습 후 컨테이너를 [환경 준비](../labs/README.md#2-neo4j-컨테이너-시작)의 원래 명령으로 다시 만들어 한도를 없앱니다.

### LAB 5-5. CSV 적재 (LOAD CSV)

컨테이너가 시작하면서 `import` 폴더 소유자를 `neo4j`(UID 7474)로 바꾸기 때문에, 호스트 사용자가 root가 아니면 그 폴더에 직접 쓸 수 없습니다. 그래서 컨테이너 안에서 파일을 만듭니다. 결과 파일은 호스트의 `$NEO4J_LAB/import/reviews.csv`에도 보입니다.

```bash
docker exec -i neo4j-lab sh -c 'cat > /var/lib/neo4j/import/reviews.csv' <<'EOF'
user_id,product_id,stars
42,7,5
42,15,3
7,7,4
7,999,2
EOF
```

```cypher
LOAD CSV WITH HEADERS FROM 'file:///reviews.csv' AS row
MATCH (u:User {id: toInteger(row.user_id)})
MATCH (p:Product {id: toInteger(row.product_id)})
MERGE (u)-[r:REVIEWED]->(p)
SET r.stars = toInteger(row.stars)
RETURN count(r) AS loaded;
```

예상 출력:

<!-- lab: expect -->
```text
loaded
3
```

예상: `loaded = 3`. CSV 값은 **모두 문자열**이라 `toInteger()`가 없으면 03강 LAB 3-5처럼 아무것도 못 찾습니다. product_id 999는 없는 상품이라 `MATCH`에서 조용히 빠졌습니다. 누락을 찾으려면 `OPTIONAL MATCH` 후 `WHERE p IS NULL`로 따로 확인합니다. 수백만 행이면 `CALL { } IN TRANSACTIONS`로 감쌉니다.

### LAB 5-6. 백업과 복원 (dump / load)

Community는 실행 중 온라인 백업이 없어서 **DB를 멈추고** dump합니다. 같은 볼륨을 쓰는 임시 컨테이너로 `neo4j-admin`을 실행합니다.

```bash
mkdir -p "$NEO4J_LAB/backups" && chmod 777 "$NEO4J_LAB/backups"
docker stop neo4j-lab

docker run --rm -v neo4j-lab-data:/data -v "$NEO4J_LAB/backups:/backups" \
  neo4j:2026.10.2-community \
  neo4j-admin database dump neo4j --to-path=/backups

ls -lh "$NEO4J_LAB/backups"      # neo4j.dump
docker start neo4j-lab && neo4j_wait
```

사고를 내고 복원합니다.

```bash
cyp <<< "MATCH (p:Product) DETACH DELETE p;"
cyp <<< "MATCH (p:Product) RETURN count(p);"            # 0

docker stop neo4j-lab
docker run --rm -v neo4j-lab-data:/data -v "$NEO4J_LAB/backups:/backups" \
  neo4j:2026.10.2-community \
  neo4j-admin database load neo4j --from-path=/backups --overwrite-destination=true
docker start neo4j-lab && neo4j_wait
cyp <<< "MATCH (p:Product) RETURN count(p);"            # 200
```

예상 출력:

<!-- lab: expect -->
```text
count(p)
0
...
Done: 36 files
...
count(p)
200
```

### LAB 5-7. 장애 훈련: supernode

```cypher
CREATE (:User {id: 5000, name: 'celebrity', city: 'seoul'});
MATCH (c:User {id: 5000}), (u:User) WHERE u.id < 1000
CREATE (u)-[:FOLLOWS {since: 2026}]->(c);
```

증상: "친구의 친구" 추천이 특정 사용자에서만 느려졌습니다.

```cypher
PROFILE MATCH (me:User {id: 42})-[:FOLLOWS]->(f)<-[:FOLLOWS]-(similar)
RETURN count(DISTINCT similar);
```

진단: 계획의 `Expand(All)` 상자에서 Rows가 갑자기 1,000 가까이로 뜁니다. 원인은 user42가 팔로우하는 celebrity의 팔로워 1,000명을 모두 펼친 것입니다. 차수를 확인합니다.

```cypher
MATCH (u:User) WITH u, COUNT { (u)<-[:FOLLOWS]-() } AS followers
WHERE followers > 50
RETURN u.name, followers ORDER BY followers DESC;
```

조치: 차수가 큰 노드는 탐색에서 제외하거나 따로 처리합니다.

```cypher
PROFILE MATCH (me:User {id: 42})-[:FOLLOWS]->(f)<-[:FOLLOWS]-(similar)
WHERE COUNT { (f)<-[:FOLLOWS]-() } < 100
RETURN count(DISTINCT similar);
```

회복 확인: 두 번째 계획의 전체 DB Hits가 크게 줄었는지 비교합니다. 실서비스에서는 "팔로우" 대신 `FOLLOWS_CELEBRITY` 같은 별도 관계 타입을 두거나, 인기 노드를 추천 계산에서 빼는 규칙으로 해결합니다.

```cypher
MATCH (c:User {id: 5000}) DETACH DELETE c;
MATCH (a:Account) DETACH DELETE a;
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 쓰기 잠금은 커밋까지 유지 | 긴 트랜잭션이 다른 쓰기를 막음 | 트랜잭션 짧게, 큰 작업은 `IN TRANSACTIONS` |
| 교착은 정상 동작 | 동시 쓰기에서 일시적 실패 | 같은 순서로 잠그기, 드라이버 재시도 |
| 트랜잭션 하나의 크기 | 힙 소진, 한도 초과 | `db.memory.transaction.max`, 배치 커밋 |
| Community는 온라인 백업 없음 | 백업하려면 DB를 멈춰야 함 | 야간 dump, 또는 Enterprise 온라인 백업 |
| Community는 단일 인스턴스 | 서버 장애 = 서비스 중단 | 정기 dump + 복원 연습, HA는 Enterprise·Aura |
| 페이지 캐시가 store보다 작음 | 탐색마다 디스크 읽기 | store 크기 확인 후 캐시 증설 |
| 트랜잭션 로그 보존 | 디스크를 계속 차지 (기본 `2 days 2G`) | `db.tx_log.rotation.retention_policy` 조정 |
| `NEO4J_AUTH`는 첫 시작에만 | 볼륨이 있으면 비밀번호 변경 안 됨 | `ALTER CURRENT USER SET PASSWORD FROM '...' TO '...'` |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 쓰기가 멈춤 | `SHOW TRANSACTIONS`의 `status`(`Blocked by: …`), 오래 열린 트랜잭션 |
| `DeadlockDetected` | 동시에 같은 노드들을 다른 순서로 고치는 코드 |
| `MemoryLimitExceeded` | 트랜잭션 크기, 계획의 `Eager`, `IN TRANSACTIONS`로 분할 |
| 컨테이너가 죽음 (`Exit 137`) | `docker inspect neo4j-lab --format '{{.State.OOMKilled}}'`, 힙+캐시+OS 합계 |
| 탐색이 점점 느려짐 | `docker exec neo4j-lab du -sh /data/databases/neo4j` 대비 페이지 캐시 크기 |
| `LOAD CSV`가 0건 | `toInteger()` 누락, 파일 경로(`file:///` = import 폴더), 헤더 이름 |

## 확인 문제

1. DuckDB는 같은 행을 동시에 고치면 바로 실패시키고, Neo4j는 기다립니다. 각각의 장단점은?
2. 1,000만 노드를 지우는 `MATCH (n:Old) DETACH DELETE n`이 메모리 오류로 실패했습니다. 어떻게 고칠까요?
3. Community에서 서비스 중단 없이 백업하려면?

<details><summary>답 보기</summary>

1. DuckDB(바로 실패)는 대기·교착이 없어 단순하지만 충돌이 잦으면 재시도가 많아집니다. Neo4j(대기)는 충돌해도 순서대로 처리되지만 긴 트랜잭션이 다른 쓰기를 막고 교착이 생길 수 있습니다.
2. `:auto MATCH (n:Old) CALL (n) { DETACH DELETE n } IN TRANSACTIONS OF 10000 ROWS`로 나눠 커밋합니다.
3. Community에는 온라인 백업이 없습니다. 짧은 중단 시간에 dump하거나, 원본 데이터(CSV 등)에서 다시 적재할 수 있게 적재 파이프라인을 보존합니다. 무중단이 필요하면 Enterprise 온라인 백업이나 Aura를 씁니다.

</details>

---

[← 04 경로·추천](04-paths.md) · [학습 순서](../learning-path.md) · [코스 개요](../README.md)

다음 강의는 [사과 두 개를 찾았는데 추천 결과에는 왜 하나만 남을까?](06-routing-and-indexes.md)입니다.
