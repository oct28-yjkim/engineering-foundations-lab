# 04. 샤드·복제본·분산 검색 딥다이브 — 샤드가 여러 개면 무엇이 달라지나

[← 03 쿼리·점수·페이지](03-query-scoring.md) · [학습 순서](../learning-path.md) · [다음: 05 운영·관측·스냅샷 →](05-operations-snapshot.md)

[용어 사전](../glossary.md) · [공식 문서: Cluster formation](https://docs.opensearch.org/latest/tuning-your-cluster/) · [Cluster allocation explain](https://docs.opensearch.org/latest/api-reference/cluster-api/cluster-allocation/) · [Terms aggregation](https://docs.opensearch.org/latest/aggregations/bucket/terms/) · [AWS: 샤드 수 선택](https://docs.aws.amazon.com/ko_kr/opensearch-service/latest/developerguide/bp-sharding.html)

책 한 권의 정보는 어느 서버에 저장되고, 전체 도서 검색은 어느 서버가 맡을까요? OpenSearch는 인덱스를 **샤드**로 나눠 저장합니다. 각 샤드에서 후보를 찾고 결과를 합칠 때 점수와 집계가 어떻게 달라지는지 확인합니다.

이 강의를 마치면:

- 단일 노드에서 복제본이 배치되지 않아 yellow가 되는 이유를 할당 설명 API로 읽습니다.
- 라우팅 값으로 문서가 놓일 샤드를 미리 계산하고, 라우팅을 준 검색이 샤드 하나만 도는 것을 확인합니다.
- 같은 문서의 점수가 샤드마다 달라지는 것과 `dfs_query_then_fetch`로 맞춰지는 것을 재현합니다.
- `terms` 집계가 틀린 1등을 내는 조건과 `shard_size`·오차 상한을 확인합니다.
- `_split`으로 기본 샤드 수를 늘리는 절차와 제약을 실행해 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 기본 샤드(primary shard) | 원본 칸 | 쓰기를 먼저 받는 샤드. 개수는 인덱스를 만들 때 고정(`number_of_shards`) |
| 복제본 샤드(replica shard) | 다른 건물의 사본 칸 | 기본 샤드의 사본. 장애에 대비하고 검색 요청을 나눠 처리합니다. `number_of_replicas`로 개수를 바꿀 수 있습니다. |
| 라우팅(routing) | 칸 번호 계산식 | 기본은 `_id`. `shard = hash(routing) % 기본 샤드 수`(정확히는 `routing_num_shards` 기준) |
| 조정 노드(coordinating node) | 접수 창구 | 요청을 받은 노드. 샤드에 나눠 보내고 결과를 합침 |
| 쿼리 단계·가져오기 단계 | 후보 명단 받기 → 책 꺼내기 | 샤드마다 상위 후보(ID·점수)만 받고, 최종 상위만 원문을 가져옴 |
| DFS 검색 | 전체 통계로 채점 | `dfs_query_then_fetch`: 먼저 모든 샤드의 텀 통계를 모아 같은 idf로 채점 |
| 클러스터 상태(cluster state) | 도서관 배치도 | 인덱스·매핑·샤드 위치. 클러스터 관리자가 관리하고 모든 노드에 배포 |
| 할당(allocation) | 칸을 건물에 배정 | 샤드를 어느 노드에 둘지 정하는 일. 결정자(decider)들이 규칙을 검사 |
| green·yellow·red | 신호등 | 모든 샤드 배치 / 복제본 일부 미배치 / 기본 샤드 일부 미배치 |
| 투표 구성(voting configuration) | 운영위원 명단 | 클러스터 관리자 선출에 투표하는 노드들. 과반이 있어야 상태 변경 가능 |

## 2. 구조

**그림 4-1. 물리 구조: 노드 한 대를 추가할 때의 샤드 이동 예시**

```mermaid
flowchart TB
    CLI["클라이언트<br/>127.0.0.1:19210"]
    subgraph HOST["실습 호스트"]
        subgraph A["os-a"]
            A0["P0"]
            A1["R1"]
        end
        subgraph B["os-b"]
            B1["P1"]
            B2["R2"]
        end
        subgraph C["os-c"]
            C2["P2"]
            C0["R0"]
        end
        subgraph D["os-d"]
            DX["새 노드"]
        end
    end
    CLI -->|"HTTP"| A0
    A0 -.->|"복제"| C0
    B1 -.->|"복제"| A1
    C2 -.->|"복제"| B2
    A0 -.->|"재배치"| DX
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class A0,B1,C2 proc
    class A1,B2,C0,DX store
    class CLI ext
```

`os-a`부터 `os-c`까지는 데이터를 저장하고 클러스터 관리자 후보가 됩니다. `expansion` 프로필로 추가한 `os-d`는 데이터 저장과 입력 처리(`data`·`ingest`)를 맡으며 관리자 후보에는 포함되지 않습니다. 컨테이너마다 메모리 2GB와 CPU 1개를 할당합니다.

P는 기본 샤드, R은 복제본 샤드입니다. 같은 번호의 P와 R은 절대 같은 노드에 놓이지 않습니다. os-a·os-b·os-c 셋이 클러스터 관리자 후보라 하나가 빠져도 과반(2/3)이 남습니다. 이 그림의 실습은 [3→4노드 LAB](../labs/scaling-incidents.md)에서 하고, 이 강의의 LAB은 단일 노드에서 샤드 여러 개로 진행합니다.

**그림 4-2. 논리 구조: 인덱스·샤드·라우팅·복제본의 관계**

```mermaid
flowchart LR
    DOC["문서<br/>_id · routing"] -->|"hash % 3"| SH["기본 샤드 번호<br/>0 · 1 · 2"]
    IDX["인덱스<br/>number_of_shards=3"] -->|"1:3 고정"| SH
    SH -->|"1:N 사본<br/>number_of_replicas"| REP["복제본 샤드"]
    CS["클러스터 상태"] -.->|"샤드 위치 기록"| SH
    CS -.->|"샤드 위치 기록"| REP
    MGR["클러스터 관리자"] -.->|"할당 결정"| CS
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class CS,MGR ctrl
```

| 구성 요소 | 하는 일 |
| --- | --- |
| 클러스터 관리자 | 투표로 하나를 선출. 인덱스 생성·매핑 변경·샤드 할당을 결정하고 클러스터 상태를 배포. AWS에서는 "전용 프라이머리 노드"로 따로 둠 |
| 데이터 노드 | 샤드를 저장하고 쓰기·검색을 실행 |
| 조정 노드 | 요청을 받은 아무 노드. 라우팅 계산, 샤드에 분배, 결과 병합 |
| 할당 결정자 | `same_shard`(같은 번호 P·R 한 노드 금지), 디스크 워터마크, 할당 필터, 노드당 샤드 수 등을 검사 |
| 복제 | 기본 샤드가 쓰기를 받은 뒤 복제본에 전달(문서 복제 기본, 세그먼트 복제 선택) |

## 3. 동작 흐름

### 3-1. 분산 검색: 쿼리 단계와 가져오기 단계

**그림 4-3a. 동작 흐름: 샤드별 검색 후보 수집**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant N as 조정 노드
    participant S0 as 샤드 0
    participant S1 as 샤드 1
    participant S2 as 샤드 2
    C->>N: _search size=10
    par 쿼리 단계
        N->>S0: 쿼리 (샤드 통계로 채점)
        N->>S1: 쿼리
        N->>S2: 쿼리
    end
    S0-->>N: 상위 10개 ID·점수
    S1-->>N: 상위 10개 ID·점수
    S2-->>N: 상위 10개 ID·점수
```

각 샤드가 보낸 ID와 점수로 전체 순위를 정한 다음, 선택한 문서만 가져옵니다.

**그림 4-3b. 동작 흐름: 전체 순위 확정과 문서 가져오기**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant N as 조정 노드
    participant S0 as 샤드 0
    participant S2 as 샤드 2
    N->>N: 30개 병합 → 전체 상위 10개
    N->>S0: 가져오기 (뽑힌 ID만)
    N->>S2: 가져오기
    N-->>C: hits + _shards {total, successful, failed}
```

- 라우팅 값을 주면 조정 노드는 해당 샤드 하나에만 보냅니다(LAB 4-2).
- `dfs_query_then_fetch`는 1번 앞에 "모든 샤드의 텀 통계 수집" 단계를 추가합니다(LAB 4-3).
- 샤드 일부가 실패해도 HTTP 200에 `_shards.failed`가 붙어 부분 결과가 올 수 있습니다. 업무상 허용 안 되면 `allow_partial_search_results=false`.

### 3-2. 샤드 하나의 상태

**그림 4-4. 상태 변화: 샤드 사본의 수명**

```mermaid
stateDiagram-v2
    state "미배치" as UNASSIGNED
    state "초기화 중 (복구)" as INITIALIZING
    state "시작됨" as STARTED
    state "재배치 중" as RELOCATING
    [*] --> UNASSIGNED: 인덱스 생성 · 노드 이탈
    UNASSIGNED --> INITIALIZING: 할당 결정자 통과
    UNASSIGNED --> UNASSIGNED: 결정자 거부 (같은 노드 · 디스크 · 필터)
    INITIALIZING --> STARTED: 복구 완료
    STARTED --> RELOCATING: 재균형 · 노드 추가
    RELOCATING --> STARTED: 새 노드에서 시작
    STARTED --> UNASSIGNED: 노드 장애
```

노드가 빠지면 그 노드의 복제본은 기본 `index.unassigned.node_left.delayed_timeout`(1분) 동안 기다렸다가 다른 노드에 다시 만들어집니다. 짧은 재시작에 불필요한 대량 복사를 피하려는 장치입니다.

## 4. 기능 한눈에

| 하고 싶은 것 | API |
| --- | --- |
| 샤드 위치·상태 | `GET /_cat/shards/인덱스?v` |
| 왜 배치가 안 되나 | `GET /_cluster/allocation/explain` (본문으로 인덱스·샤드·primary 지정) |
| 클러스터·인덱스 건강 | `GET /_cluster/health`, `GET /_cluster/health/인덱스?level=shards` |
| 복제본 수 변경 | `PUT /인덱스/_settings {"number_of_replicas": N}` |
| 라우팅이 갈 샤드 | `GET /인덱스/_search_shards?routing=값` |
| 라우팅 지정 쓰기·검색 | `?routing=값`, 매핑 `"_routing": {"required": true}` |
| 전역 통계로 채점 | `?search_type=dfs_query_then_fetch` |
| 샤드 수 늘리기·줄이기 | `POST /원본/_split/대상`, `POST /원본/_shrink/대상` |
| 노드 이탈 대비 배치 | `cluster.routing.allocation.awareness.attributes`(가용 영역 인식) |
| 샤드 재배치 | `POST /_cluster/reroute`, 할당 필터 `index.routing.allocation.exclude._name` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　샤드와 복제본 배치 → 요청에 응답한 샤드 수와 전체 건수

1. **Skydive에 요청** “이 실습에서 ‘샤드와 복제본 배치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 4-1. 복제본을 둘 곳이 없으면 yellow’입니다.
3. **결과 확인** **요청에 응답한 샤드 수와 전체 건수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 단일 노드에서 number&#95;of&#95;replicas: 1로 만든 인덱스가 yellow입니다. 데이터가 위험한 상태인가요? 무엇으로 확인하나요?

실행기 계획 · 출력 대조 10 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-search.md#lab-0-1-단일-노드-띄우기)처럼 `env.sh`를 불러온 터미널에서 진행합니다. 단일 노드에 기본 샤드 3개를 둡니다.

### LAB 4-1. 복제본을 둘 곳이 없으면 yellow

```bash
os_reset l04-docs
os_api PUT /l04-docs '{"settings": {"number_of_shards": 3, "number_of_replicas": 1},
  "mappings": {"properties": {"tag": {"type": "keyword"}, "body": {"type": "text"}}}}' | jq -c .acknowledged
os_api GET '/_cluster/health/l04-docs?wait_for_active_shards=3&timeout=10s' | jq -c '{status, active_primary_shards, active_shards, unassigned_shards}'
os_api GET '/_cat/shards/l04-docs?v&h=index,shard,prirep,state,unassigned.reason&s=shard,prirep'
```

예상 출력:

<!-- lab: expect -->
```text
true
{"status":"yellow","active_primary_shards":3,"active_shards":3,"unassigned_shards":3}
index    shard prirep state      unassigned.reason
l04-docs 0     p      STARTED
l04-docs 0     r      UNASSIGNED INDEX_CREATED
l04-docs 1     p      STARTED
l04-docs 1     r      UNASSIGNED INDEX_CREATED
l04-docs 2     p      STARTED
l04-docs 2     r      UNASSIGNED INDEX_CREATED
```

왜 배치되지 않는지 할당 설명 API에 묻습니다.

```bash
os_api GET /_cluster/allocation/explain '{"index": "l04-docs", "shard": 0, "primary": false}' \
  | jq -c '{current_state, reason: .unassigned_info.reason, can_allocate,
            deciders: [.node_allocation_decisions[].deciders[] | {decider, why: (.explanation | split(" [")[0])}]}'
```

예상 출력:

<!-- lab: expect -->
```text
{"current_state":"unassigned","reason":"INDEX_CREATED","can_allocate":"no","deciders":[{"decider":"same_shard","why":"a copy of this shard is already allocated to this node"}]}
```

`same_shard` 결정자가 "이 노드에 이미 같은 샤드의 사본이 있다"며 거부했습니다. 데이터가 사라진 것이 아니라 사본을 둘 **다른 노드가 없을 뿐**입니다. 단일 노드에서는 복제본을 0으로 둡니다.

```bash
os_api PUT /l04-docs/_settings '{"number_of_replicas": 0}' | jq -c .
os_api GET '/_cluster/health/l04-docs?wait_for_status=green&timeout=10s' | jq -c '{status, unassigned_shards}'
```

예상 출력:

<!-- lab: expect -->
```text
{"acknowledged":true}
{"status":"green","unassigned_shards":0}
```

### LAB 4-2. 라우팅으로 샤드 고르기

라우팅 값마다 갈 샤드를 미리 계산할 수 있습니다. 샤드 수가 같으면 결과는 항상 같습니다.

```bash
for r in a b e; do printf 'routing=%s → 샤드 ' "$r"; os_api GET "/l04-docs/_search_shards?routing=$r" | jq -c '.shards[0][0].shard'; done
```

예상 출력:

<!-- lab: expect -->
```text
routing=a → 샤드 0
routing=b → 샤드 2
routing=e → 샤드 1
```

이 세 값으로 샤드마다 문서를 따로 넣습니다. 샤드 0(routing `a`)에는 `fox`가 흔하고, 샤드 1(routing `e`)에는 드물게 만듭니다. `tag`는 LAB 4-4의 집계용입니다.

```bash
{
  for i in 1 2 3; do
    echo '{"index": {"routing": "a"}}'; echo '{"tag": "X", "body": "fox fox den"}'
    echo '{"index": {"routing": "e"}}'; echo '{"tag": "Z", "body": "dog park"}'
    echo '{"index": {"routing": "b"}}'; echo '{"tag": "W", "body": "cat nap"}'
  done
  for i in 1 2; do for r in a e b; do echo "{\"index\": {\"routing\": \"$r\"}}"; echo '{"tag": "Y", "body": "bird song"}'; done; done
  echo '{"index": {"_id": "same-a", "routing": "a"}}'; echo '{"tag": "Q", "body": "red fox"}'
  echo '{"index": {"_id": "same-e", "routing": "e"}}'; echo '{"tag": "Q", "body": "red fox"}'
} | os_bulk '/l04-docs/_bulk?refresh=true' | jq -c '{errors, n: (.items | length)}'
os_api GET '/_cat/shards/l04-docs?v&h=shard,prirep,docs&s=shard'
```

예상 출력:

<!-- lab: expect -->
```text
{"errors":false,"n":17}
shard prirep docs
0     p         6
1     p         6
2     p         5
```

라우팅을 주고 검색하면 샤드 하나만 돕니다. 같은 라우팅으로 넣은 문서만 찾을 수 있다는 뜻이기도 합니다.

```bash
printf '라우팅 없음 → '; os_api POST /l04-docs/_search '{"query": {"term": {"tag": "X"}}}' | jq -c '{shards: ._shards.total, hits: .hits.total.value}'
printf 'routing=a  → '; os_api POST '/l04-docs/_search?routing=a' '{"query": {"term": {"tag": "X"}}}' | jq -c '{shards: ._shards.total, hits: .hits.total.value}'
printf 'routing=e  → '; os_api POST '/l04-docs/_search?routing=e' '{"query": {"term": {"tag": "X"}}}' | jq -c '{shards: ._shards.total, hits: .hits.total.value}'
printf 'GET 라우팅 없이 → '; os_api GET /l04-docs/_doc/same-e | jq -c '{found}'
printf 'GET routing=e  → '; os_api GET '/l04-docs/_doc/same-e?routing=e' | jq -c '{found}'
```

예상 출력:

<!-- lab: expect -->
```text
라우팅 없음 → {"shards":3,"hits":3}
routing=a  → {"shards":1,"hits":3}
routing=e  → {"shards":1,"hits":0}
GET 라우팅 없이 → {"found":false}
GET routing=e  → {"found":true}
```

`same-e`를 라우팅 없이 GET하면 `_id` 해시로 계산한 다른 샤드를 찾아가 `found: false`가 됩니다. 사용자 정의 라우팅을 쓰면 쓰기·읽기·수정·삭제 모두에 같은 값을 줘야 합니다. 매핑에 `"_routing": {"required": true}`를 두면 빠뜨린 요청을 거절합니다.

### LAB 4-3. 같은 문서, 샤드마다 다른 점수

`same-a`와 `same-e`는 본문이 `red fox`로 똑같습니다. 그러나 샤드 0에는 `fox`가 든 문서가 많고(idf 작음) 샤드 1에는 이 문서 하나뿐(idf 큼)입니다.

```bash
for st in query_then_fetch dfs_query_then_fetch; do
  printf '%-22s → ' "$st"
  os_api POST "/l04-docs/_search?search_type=$st" '{"query": {"match": {"body": "fox"}}, "_source": false}' \
    | jq -c '[.hits.hits[] | select(._id | startswith("same")) | {(._id): ._score}] | add'
done
```

예상 출력:

<!-- lab: expect -->
```text
query_then_fetch       → {"same-e":0.7002023,"same-a":0.21872906}
dfs_query_then_fetch   → {"same-a":0.55740887,"same-e":0.55740887}
```

- 기본(`query_then_fetch`)에서는 내용이 같은데 `same-e`가 훨씬 높습니다. 문서가 어느 샤드에 놓였는지가 순위를 바꾼 것입니다.
- DFS는 모든 샤드의 텀 통계를 먼저 모아 같은 idf로 채점하므로 둘이 같아집니다. 대신 요청이 한 번 더 오가므로 느립니다.
- 문서가 많고 고르게 퍼지면 샤드별 통계가 비슷해져 차이가 작아집니다. 작은 인덱스를 샤드 여러 개로 나누면 이 차이가 커집니다.

### LAB 4-4. `terms` 집계가 틀린 1등을 낸다

샤드마다 `X`·`Z`·`W`가 3건씩 1등이고, `Y`는 샤드마다 2건이라 어느 샤드에서도 1등이 아니지만 전체로는 6건으로 1등입니다.

```bash
agg() { os_api POST /l04-docs/_search "{\"size\": 0, \"query\": {\"terms\": {\"tag\": [\"X\",\"Y\",\"Z\",\"W\"]}},
  \"aggs\": {\"top\": {\"terms\": {\"field\": \"tag\", \"size\": 1 $1, \"show_term_doc_count_error\": true}}}}" \
  | jq -c '.aggregations.top | {buckets, doc_count_error_upper_bound, sum_other_doc_count}'; }
printf 'shard_size=1 → '; agg ', "shard_size": 1'
printf '기본값       → '; agg ''
```

예상 출력:

<!-- lab: expect -->
```text
shard_size=1 → {"buckets":[{"key":"W","doc_count":3,"doc_count_error_upper_bound":6}],"doc_count_error_upper_bound":9,"sum_other_doc_count":12}
기본값       → {"buckets":[{"key":"Y","doc_count":6,"doc_count_error_upper_bound":0}],"doc_count_error_upper_bound":0,"sum_other_doc_count":9}
```

- `shard_size=1`이면 샤드마다 1등 하나만 보내므로 `Y`는 아예 후보에 없습니다. 동점 중 키 순서로 `W`가 뽑혔고, `doc_count_error_upper_bound`가 0이 아니라는 것이 "더 큰 버킷이 있을 수 있다"는 신호입니다.
- 기본 `shard_size`는 `size × 1.5 + 10`이라 이 작은 데이터에서는 정답 `Y=6`이 나오고 오차 상한이 0입니다.
- 키 종류가 많은 필드에서 상위 N개가 정확해야 하면 `shard_size`를 키우거나 오차 상한을 함께 보고합니다.

### LAB 4-5. 기본 샤드 수 늘리기(`_split`)

기본 샤드 수는 바꿀 수 없으므로 새 인덱스로 나눕니다. 원본은 쓰기 차단 상태여야 하고, 대상 샤드 수는 원본의 배수여야 합니다.

```bash
os_api POST /l04-docs/_split/l04-docs-6 '{"settings": {"index.number_of_shards": 6}}' | jq -r '.error.reason' | cut -c1-80
os_api PUT /l04-docs/_settings '{"index.blocks.write": true}' | jq -c .
os_api POST /l04-docs/_split/l04-docs-6 '{"settings": {"index.number_of_shards": 6, "index.number_of_replicas": 0, "index.blocks.write": null}}' | jq -c .
os_api GET '/_cluster/health/l04-docs-6?wait_for_status=green&timeout=25s' | jq -c '{status, active_primary_shards}'
printf '문서 수 원본/대상 → '; echo "$(os_api GET /l04-docs/_count | jq .count) / $(os_api GET /l04-docs-6/_count | jq .count)"
```

예상 출력:

<!-- lab: expect -->
```text
index l04-docs must block write operations to resize index. use "index.blocks.wr
{"acknowledged":true}
{"acknowledged":true,"shards_acknowledged":true,"index":"l04-docs-6"}
{"status":"green","active_primary_shards":6}
문서 수 원본/대상 → 17 / 17
```

대상 인덱스는 원본의 복제본 수를 물려받지 않고 기본값(1)이 되므로 단일 노드에서는 `number_of_replicas: 0`을 함께 줍니다. `_split`은 세그먼트 파일을 하드 링크로 나눈 뒤 각 샤드에서 자기 것이 아닌 문서를 지우는 방식이라 다시 인덱싱보다 빠릅니다. 원본은 쓰기 차단 상태로 남으므로 애플리케이션은 별칭을 새 인덱스로 돌린 뒤 원본을 지웁니다.

### LAB 4-6. 3노드 클러스터에서 보기 (별도 LAB)

여러 노드에 걸친 복제본 배치, 노드 하나 중지와 클러스터 관리자 과반, 노드 추가 후 재배치는 [3→4노드 확장 LAB](../labs/scaling-incidents.md)에서 실제로 실행합니다. 호스트에 `vm.max_map_count` 262144 이상과 파일 디스크립터 65535 이상이 필요합니다.

<!-- lab: skip reason="3노드 클러스터: labs/scaling-incidents.md가 같은 러너에서 실행" -->
```bash
cluster_up
curl -s --noproxy '*' 'http://127.0.0.1:19210/_cat/nodes?v&h=name,node.role,cluster_manager'
```

### 정리

```bash
os_reset l04-docs l04-docs-6 && echo 정리됨
```

<!-- lab: expect -->
```text
정리됨
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 기본 샤드 수는 생성 후 고정 | 문서 위치가 샤드 수에 묶임 | `_split`(배수)·`_shrink`(약수), 또는 다시 인덱싱 |
| 같은 번호의 기본·복제본 샤드는 한 노드에 못 둠 | 사본의 의미가 없어짐 | 노드 수 ≥ 복제본 수 + 1 |
| 샤드 하나당 권장 10~50GiB(AWS 가이드: 검색 위주 10~30, 로그 30~50) | 너무 크면 복구·재배치가 느리고, 너무 작으면 샤드 오버헤드 | 데이터 크기 ÷ 목표 크기로 샤드 수 산정 |
| 노드당 샤드 수 한도 `cluster.max_shards_per_node` 기본 1000 | 샤드마다 힙·파일 핸들·클러스터 상태 비용 | 작은 인덱스 통합, 롤오버 크기 조정 |
| 점수는 샤드 통계 기반 | 쿼리 단계가 샤드마다 독립 | 작은 인덱스는 샤드 1개, 필요하면 DFS |
| `terms` 집계 근사 | 샤드마다 상위 `shard_size`개만 보냄 | `shard_size` 증가, 오차 상한 확인, 정확한 집계가 필요하면 composite로 전수 |
| 사용자 정의 라우팅은 편중을 만들 수 있음 | 큰 테넌트가 한 샤드에 몰림 | `index.routing_partition_size`, 큰 테넌트 분리 인덱스 |
| 라우팅은 권한 경계가 아님 | 다른 라우팅 값을 주면 다른 샤드를 읽을 수 있음 | 보안 플러그인의 문서 수준 보안(DLS) |
| 클러스터 관리자 후보는 홀수(3) 권장 | 과반 투표 | 2대면 하나만 빠져도 과반 상실 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 인덱스 yellow | 복제본 미배치(노드 부족·디스크·필터) | `GET /_cluster/allocation/explain` |
| 인덱스 red | 기본 샤드 미배치 → 그 샤드의 문서 검색·쓰기 불가 | `_cat/shards?h=index,shard,prirep,state,unassigned.reason`, 할당 설명([07](07-incident-drills.md)) |
| 특정 노드만 CPU·디스크 높음 | 샤드·라우팅 편중 | `GET /_cat/allocation?v`, `_cat/shards`의 `docs`·`store` |
| 같은 문서가 GET으로 안 보임 | 쓸 때와 다른 라우팅 | 쓸 때 쓴 `routing` 값으로 GET |
| 응답에 `_shards.failed` > 0 | 일부 샤드 실패(부분 결과) | 응답의 `_shards.failures`, `allow_partial_search_results=false` |
| 상위 집계 결과가 매번 다름 | 샤드별 상위만 병합 | `doc_count_error_upper_bound`, `shard_size` |

## 확인 문제

1. 단일 노드에서 `number_of_replicas: 1`로 만든 인덱스가 yellow입니다. 데이터가 위험한 상태인가요? 무엇으로 확인하나요?
2. LAB 4-3에서 내용이 같은 두 문서의 점수가 달랐던 이유와, 운영에서 이 차이를 줄이는 방법 두 가지를 말해 보세요.
3. 테넌트 ID로 라우팅하는 인덱스에서 큰 테넌트 하나 때문에 샤드 하나만 커졌습니다. 어떤 선택지가 있나요?
4. 기본 샤드 3개짜리 인덱스를 5개로 `_split`할 수 없는 이유는 무엇인가요?

<details><summary>답 보기</summary>

1. 기본 샤드는 모두 배치돼 데이터는 읽고 쓸 수 있지만 사본이 없어 노드를 잃으면 데이터도 잃습니다. `_cluster/allocation/explain`에서 `same_shard` 거부를 확인합니다. 단일 노드라면 복제본을 0으로, 운영이라면 노드를 늘립니다.
2. 샤드마다 그 텀이 든 문서 비율이 달라 idf가 달랐습니다. 문서를 고르게 분산(기본 `_id` 라우팅)하거나 작은 인덱스는 샤드 수를 줄이고, 필요하면 `dfs_query_then_fetch`를 씁니다.
3. `index.routing_partition_size`로 한 라우팅 값이 여러 샤드에 퍼지게 하거나, 큰 테넌트를 별도 인덱스로 분리하거나, 라우팅을 쓰지 않습니다.
4. `_split`은 원본 샤드를 정수 배로만 나눌 수 있습니다(라우팅 계산이 `routing_num_shards`의 약수 관계에 의존). 3의 배수인 6·9 등으로만 나눌 수 있습니다.

</details>

---

[← 03 쿼리·점수·페이지](03-query-scoring.md) · [학습 순서](../learning-path.md) · [다음: 05 운영·관측·스냅샷 →](05-operations-snapshot.md)
