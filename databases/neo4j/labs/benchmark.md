# Neo4j 벤치마크 재현 LAB — LDBC SNB 모양 그래프의 지연 분위수

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 그래프 탐색 질의 → 결과의 일관성과 지연 분위수

1. **Skydive에 요청** “이 문서에서 ‘그래프 탐색 질의’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 작은 데이터로 정답을 먼저 확인하세요. 같은 환경에서 조건 하나만 바꿔 여러 번 측정하고 단위와 반복 범위를 적으세요.
3. **결과 확인** **결과의 일관성과 지연 분위수**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[Neo4j 코스](../README.md) · [벤치마크 지도](../../benchmarks/README.md) · [결과 읽는 법과 함정](../../benchmarks/reading-results.md) · [LDBC SNB](https://ldbcouncil.org/benchmarks/snb/)

**한 줄 요약:** 그래프 DB의 공식 벤치마크는 LDBC(Linked Data Benchmark Council)의 **SNB(Social Network Benchmark)**입니다. 소셜 네트워크(사람·친구 관계·게시글) 위에서 짧은 조회(IS)와 복합 순회(IC)를 섞어 보내고, 감사를 거친 결과만 게시합니다. 이 LAB은 SNB 스키마를 줄인 그래프를 Cypher로 만들고, 공식 IS1·IC2·IC9·IC13을 줄인 쿼리 4개의 **p50/p95/p99 지연**을 잽니다. 그다음 인덱스를 지워 계획이 어떻게 바뀌는지 `PROFILE`로 봅니다.

이 LAB을 마치면:

- 그래프 쿼리의 지연이 "몇 홉을 몇 개 노드로 퍼지는가"로 정해지는 것을 숫자로 봅니다.
- 드라이버 왕복의 바닥값(`RETURN 1`)을 재서 쿼리 자체의 비용과 분리합니다.
- 인덱스가 없을 때 플래너가 시작점을 바꿔 DB hits가 수백 배로 느는 것을 확인합니다.
- JVM 워밍업이 첫 측정을 어떻게 왜곡하는지 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| LDBC SNB | 그래프 DB 공인 시험 | Datagen(Spark)으로 만든 소셜 그래프 + Interactive·BI 워크로드, 감사된 결과 |
| IS (Interactive Short) | 프로필 보기 | 노드 하나와 바로 옆을 읽는 짧은 쿼리 IS1~IS7 |
| IC (Interactive Complex) | 친구의 친구 소식 | 1~3홉 순회·정렬·최단 경로 IC1~IC14 |
| 홉 | 친구 관계 한 단계 | 관계 하나를 따라가는 것 |
| DB hits | 장부를 들춘 횟수 | 저장소 접근 횟수. `PROFILE`이 연산자별로 보여 줌 |
| 허브 | 인싸 | 친구가 매우 많은 노드. 순회가 여기를 지나면 폭발적으로 넓어짐 |

## 2. 그래프와 쿼리

[snb.py](bench/snb.py)가 만드는 그래프(기본값):

**그림 0-1. 논리 구조: 축소 SNB 그래프의 노드와 관계**

```mermaid
flowchart LR
    P1(("Person<br/>1만 명")) -- "KNOWS<br/>약 10만 개" --- P2(("Person"))
    M(["Post<br/>20만 개<br/>creationDate"]) -- HAS_CREATOR --> P1
```

친구는 번호가 작은 사람을 더 자주 고르도록(`rand()*rand()`) 치우쳐서 허브가 생깁니다. 실제 SNB에도 친구 수의 편차가 큽니다.

| 쿼리 | 원본 | 줄인 내용 | 홉 |
| --- | --- | --- | --- |
| NOOP | — | `RETURN 1`. 드라이버·네트워크·트랜잭션 왕복의 바닥값 | 0 |
| IS1 | 사람 프로필 | `Person {id}` 점 조회 | 0 |
| IC2 | 친구들의 최근 메시지 | 친구가 날짜 이전에 쓴 글 상위 20개 | 1 + 작성자 |
| IC9 | 친구·친구의 친구의 최근 메시지 | `KNOWS*1..2` 후 글 상위 20개 | 2 + 작성자 |
| IC13 | 두 사람 사이 최단 경로 | `shortestPath` 길이 | 최대 10 |

공식 Cypher 구현은 [ldbc/ldbc_snb_interactive_v2_impls](https://github.com/ldbc/ldbc_snb_interactive_v2_impls)에 있습니다. 실행기는 쿼리마다 무작위 파라미터로 n회 보내고 **앞 10%를 워밍업으로 버린 뒤** 분위수를 계산합니다.

## 3. LAB

### LAB 1. 준비

[Neo4j 실습 준비](README.md)의 `neo4j-lab` 컨테이너를 씁니다(없으면 그 문서의 `docker run`). Python 드라이버를 설치합니다.

```bash
docker start neo4j-lab 2>/dev/null; until docker logs neo4j-lab 2>&1 | grep -q "Started."; do sleep 2; done
python3 -m venv ~/neo4j-venv && source ~/neo4j-venv/bin/activate
pip install neo4j
S=~/engineering-foundations-lab/databases/neo4j/labs/bench/snb.py
```

`snb.py load`는 **DB의 모든 노드를 지우고** 새로 만듭니다. 강의용 그래프(`setup.cypher`)가 필요하면 LAB 끝에서 다시 넣습니다.

### LAB 2. 그래프 생성

```bash
python3 $S load --persons 10000 --knows 20 --posts 200000
```

예상 출력(Neo4j 2026.10.2 Community):

```text
생성 7.5s: Person 10,000 / KNOWS 99,838 / Post 200,000
```

### LAB 3. 지연 분위수 측정

```bash
python3 $S run --n 300
```

컨테이너 시작 직후 첫 실행과 두 번째 실행이 다릅니다. 이 저장소 작성 환경에서 첫 실행의 IS1 p50은 3.33ms, 두 번째는 아래처럼 1.15ms였습니다(JVM JIT 컴파일과 페이지 캐시 워밍업). **두 번 돌려 두 번째 값을 씁니다.**

```text
Person.id 인덱스: 있음, 질의마다 300회(앞 10% 워밍업 제외)
query    p50_ms   p95_ms   p99_ms   max_ms     qps
NOOP       1.07     1.37     3.19     4.55     892
IS1        1.15     1.61     4.60     6.70     803
IC2        2.70     3.85     5.92     7.24     349
IC9        9.77    20.18    28.74    51.22      92
IC13       1.32     1.91     2.36     5.19     720
```

읽는 법:

- **NOOP 1.07ms가 바닥입니다.** IS1(1.15ms)의 대부분은 Python 드라이버 → Bolt → 트랜잭션 시작·종료 왕복이고, 인덱스 조회 자체는 0.1ms 정도입니다. 점 조회 벤치마크는 클라이언트 비용을 재기 쉽습니다.
- **IC9의 꼬리가 깁니다**(p50 9.8ms, p99 28.7ms). 2홉 순회는 시작한 사람이 허브 근처면 친구의 친구가 수천 명으로 퍼집니다. 같은 쿼리라도 **파라미터에 따라 비용이 수십 배** 다르므로, LDBC는 파라미터를 비용이 비슷한 것끼리 고르는 "parameter curation" 규칙을 둡니다.
- **IC13(최단 경로)이 IC2보다 빠릅니다.** Neo4j의 `shortestPath`는 양쪽 끝에서 동시에 넓혀 가는 양방향 BFS라서, 허브가 있어 사람 사이 거리가 짧은 소셜 그래프에서는 금방 만납니다. 경로 알고리즘은 [04 경로](../lessons/04-paths.md).

### LAB 4. 인덱스를 지우면

```bash
python3 $S run --n 100 --drop-index
```

```text
Person.id 인덱스: 없음, 질의마다 100회(앞 10% 워밍업 제외)
query    p50_ms   p95_ms   p99_ms   max_ms     qps
NOOP       0.93     1.18     3.93     3.93     999
IS1        2.33     3.50     7.55     7.55     384
IC2      302.88   428.17   483.33   483.33       3
IC9       11.68    21.11    41.80    41.80      77
IC13       3.50     5.22     9.45     9.45     272
```

IS1은 2배 느려졌을 뿐인데(1만 노드 라벨 스캔은 싸다) **IC2는 110배** 느려졌습니다. 이유를 `PROFILE`로 봅니다.

```bash
docker exec -i neo4j-lab cypher-shell -u neo4j -p neo4jlab-password --format verbose <<'EOF' | grep -E "NodeIndexSeek|NodeByLabelScan|Expand|Filter"
PROFILE MATCH (:Person {id: 42})-[:KNOWS]-(f:Person)<-[:HAS_CREATOR]-(m:Post)
WHERE m.creationDate < datetime('2022-06-01T00:00:00Z')
RETURN f.id, m.id ORDER BY m.creationDate DESC, m.id LIMIT 20;
EOF
```

인덱스 없을 때(요약):

```text
| +Filter          |  3 | anon_0.id = $autoint_0 AND anon_0:Person | 20     |   62855 |
| +Expand(All)     |  4 | (f)-[:KNOWS]-(anon_0)                    | 62835  |  122694 |
| +Filter          |  5 | f:Person                                 | 3165   |    3165 |
| +Expand(All)     |  6 | (m)-[:HAS_CREATOR]->(f)                  | 3165   |    6330 |
| +Filter          | 10 | cache[m.creationDate] < ...              | 161189 |  200001 |
| +NodeByLabelScan | 11 | m:Post                                   | 200000 |  200001 |
```

플래너가 시작점을 찾을 수 없으니 **게시글 20만 개 전체**에서 출발해 거꾸로 올라갑니다(DB hits 합계 756,255). 인덱스를 다시 만들고 같은 `PROFILE`을 실행합니다.

```bash
docker exec -i neo4j-lab cypher-shell -u neo4j -p neo4jlab-password --format verbose <<'EOF' | grep -E "NodeIndexSeek|NodeByLabelScan|Expand|Filter"
CREATE INDEX person_id IF NOT EXISTS FOR (p:Person) ON (p.id);
CALL db.awaitIndexes();
PROFILE MATCH (:Person {id: 42})-[:KNOWS]-(f:Person)<-[:HAS_CREATOR]-(m:Post)
WHERE m.creationDate < datetime('2022-06-01T00:00:00Z')
RETURN f.id, m.id ORDER BY m.creationDate DESC, m.id LIMIT 20;
EOF
```

```text
| +Filter          |  5 | cache[m.creationDate] < ... AND m:Post   | 833  | 1849 |
| +Expand(All)     |  6 | (f)<-[:HAS_CREATOR]-(m)                  | 1015 | 1827 |
| +Filter          |  8 | f:Person                                 | 49   |   49 |
| +Expand(All)     |  9 | (anon_0)-[:KNOWS]-(f)                    | 49   |   52 |
| +NodeIndexSeek   | 10 | RANGE INDEX anon_0:Person(id) WHERE ...  | 1    |    2 |
```

사람 1명 → 친구 49명 → 글 1,015개만 봅니다. 그래프 DB의 "index-free adjacency"는 **시작점을 찾은 다음**의 이야기이고, 시작점은 인덱스로 찾습니다. [02 저장 구조](../lessons/02-storage.md) · [03 인덱스와 실행 계획](../lessons/03-indexes-plans.md)

### LAB 5. 규모 키우기 (선택)

```bash
python3 $S load --persons 100000 --knows 40 --posts 1000000
python3 $S run --n 300; python3 $S run --n 300
```

IC9의 p99가 어떻게 변하는지, 페이지 캐시(`NEO4J_server_memory_pagecache_size=512M`)를 넘는지 `docker stats`와 함께 봅니다. 이 단계는 작성 환경에서 실행하지 않았습니다.

### LAB 6. 정리

```bash
docker exec -i neo4j-lab cypher-shell -u neo4j -p neo4jlab-password \
  "MATCH (n) CALL (n) { DETACH DELETE n } IN TRANSACTIONS OF 1000 ROWS"
docker exec -i neo4j-lab cypher-shell -u neo4j -p neo4jlab-password < ~/neo4j-lab/setup.cypher   # 강의용 그래프 복구
deactivate
```

## 4. 공식 경로: LDBC SNB Interactive

이 저장소 작성 환경에서는 LDBC 데이터 저장소 접속이 막혀 **실행하지 않았습니다.**

1. **데이터:** [LDBC SNB Datagen](https://github.com/ldbc/ldbc_snb_datagen_spark)(Spark)으로 직접 만들거나, LDBC가 배포하는 미리 만든 데이터셋(SF0.1·SF1·SF3·SF10…, CSV)을 받습니다. 목록과 다운로드 위치는 구현 저장소의 [snb-interactive-pre-generated-data-sets.md](https://github.com/ldbc/ldbc_snb_interactive_v2_impls/blob/main/snb-interactive-pre-generated-data-sets.md)에 있습니다.
2. **구현:** [ldbc_snb_interactive_v2_impls](https://github.com/ldbc/ldbc_snb_interactive_v2_impls)의 `cypher/` 디렉터리가 Neo4j용 적재 스크립트와 IC·IS·갱신 쿼리, 드라이버 설정을 담고 있습니다. README의 순서대로 Neo4j 컨테이너를 띄우고 데이터를 적재한 뒤 드라이버를 실행합니다.
3. **결과:** 드라이버가 쿼리 종류별 처리량과 지연, 그리고 **지연 한도를 지켰는지**를 보고합니다. 공식 결과로 게시하려면 LDBC 감사가 필요합니다. 감사된 결과는 [LDBC 결과 페이지](https://ldbcouncil.org/benchmarks/snb/)에서 SF별로 봅니다.

설계 배경은 [Interactive v2 논문](https://arxiv.org/abs/2307.04820)을 참고합니다. BI 워크로드는 [ldbc_snb_bi](https://github.com/ldbc/ldbc_snb_bi)입니다.

## 5. 제약사항

| 제약 | 영향 |
| --- | --- |
| 스키마를 크게 줄임(Comment·Forum·Tag·Place 없음) | IC 쿼리의 필터·조인이 공식보다 단순. 숫자를 공식 결과와 비교 불가 |
| 파라미터 무작위 선택 | 공식은 비용이 비슷한 파라미터를 골라 씀. 여기서는 꼬리가 파라미터 편차를 포함 |
| 1 클라이언트 순차 실행 | 동시성·처리량 한계는 측정 안 됨 |
| Python 드라이버 왕복 포함 | 1ms 안팎의 바닥값이 모든 쿼리에 들어감 (NOOP으로 확인) |

## 6. 문제 해결

| 증상 | 원인·조치 |
| --- | --- |
| `ServiceUnavailable: Couldn't connect to 127.0.0.1:7687` | 컨테이너가 시작 중. `docker logs neo4j-lab`에서 `Started.` 확인 |
| `AuthError` | 비밀번호가 준비 문서와 다름. `snb.py`의 `AUTH` 수정 |
| `load`가 오래 걸리거나 메모리 오류 | `--persons`·`--posts`를 줄이거나 컨테이너 heap(`NEO4J_server_memory_heap_max__size`)을 늘림 |
| `51N72 ... memory pool out of memory` (정리·재생성 때) | 한 배치의 삭제가 트랜잭션 메모리 한도를 넘음. `IN TRANSACTIONS OF 1000 ROWS`처럼 배치를 줄임(이 LAB에서 10000은 실제로 실패) |
| IC13이 −1을 많이 반환 | 그래프가 여러 조각으로 나뉨. `--knows`를 키움 |

## 7. 확인 문제

1. IS1 p50(1.15ms)과 NOOP p50(1.07ms)의 차이가 작습니다. "Neo4j 점 조회는 1.15ms"라는 결론의 문제는?
2. 인덱스를 지웠을 때 IS1은 2배, IC2는 110배 느려졌습니다. 왜 차이가 큰가요?
3. IC9의 p99가 p50의 3배입니다. LDBC는 이런 편차를 줄이려고 무엇을 하나요?

<details>
<summary>답</summary>

1. 대부분이 드라이버·네트워크·트랜잭션 왕복 비용입니다. 서버 처리 시간은 `PROFILE`의 Time이나 `result_available_after`로 따로 봐야 합니다.
2. IS1은 1만 노드 라벨 스캔으로 끝나지만, IC2는 시작점이 없어지자 플래너가 게시글 20만 개에서 출발하는 계획으로 바꿨기 때문입니다(DB hits 수백 배).
3. 결과 크기·비용이 비슷한 파라미터를 미리 골라 쓰는 parameter curation 규칙을 둡니다.

</details>
