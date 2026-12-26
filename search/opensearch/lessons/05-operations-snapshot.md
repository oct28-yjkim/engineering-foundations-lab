# 05. 운영·관측·스냅샷 딥다이브 — 무엇을 보고, 어떻게 막히고, 어떻게 되돌리나

[← 04 샤드·복제본·분산 검색](04-shards-replicas.md) · [학습 순서](../learning-path.md) · [다음: 06 벡터·하이브리드 →](06-vector-hybrid.md)

[용어 사전](../glossary.md) · [공식 문서: CAT API](https://docs.opensearch.org/latest/api-reference/cat/index/) · [Nodes stats](https://docs.opensearch.org/latest/api-reference/nodes-apis/nodes-stats/) · [Snapshots](https://docs.opensearch.org/latest/tuning-your-cluster/availability-and-recovery/snapshots/snapshot-restore/) · [Query Insights](https://docs.opensearch.org/latest/observing-your-data/query-insights/index/) · [AWS: 운영 모범 사례](https://docs.aws.amazon.com/ko_kr/opensearch-service/latest/developerguide/bp.html)

노드가 멈추면 다른 노드에 둔 복제본으로 검색을 이어 갈 수 있습니다. 하지만 인덱스를 실수로 지우면 복제본도 함께 사라집니다. **스냅샷**에서 복원하는 방법과 요청이 밀리거나 디스크가 찼을 때 먼저 볼 지표를 살펴봅니다.

이 강의를 마치면:

- 건강 상태·노드 자원·스레드 풀·서킷 브레이커 한도를 API로 읽고 각 숫자가 어디서 나오는지 설명합니다.
- 인덱스 쓰기 차단을 걸었다 풀며 읽기와 쓰기가 다르게 반응하는 것을 봅니다.
- Query Insights로 느린 쿼리 상위 목록을 봅니다.
- fs 리포지토리에 스냅샷을 두 번 찍어 증분 복사를 확인하고, 이름을 바꿔 복원합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 클러스터 건강(health) | 신호등 | green·yellow·red. 샤드 배치 상태만 말함(성능·데이터 정확성 아님) |
| JVM 힙(heap) | 작업대 | 자바 객체 메모리. 이 LAB 512MB. 컨테이너 메모리의 절반 이하 권장 |
| OS 페이지 캐시 | 작업대 옆 선반 | 힙 밖 메모리. 세그먼트 파일을 캐시해 검색을 빠르게 함 |
| 서킷 브레이커(circuit breaker) | 과부하 차단기 | 요청이 힙을 너무 쓸 것 같으면 미리 거절(429) |
| 스레드 풀(thread pool) | 창구 직원 수와 대기 줄 | 작업 종류별 스레드 수·대기열. 대기열이 차면 `rejected` 증가, 429 |
| 디스크 워터마크(watermark) | 창고 경고선 | 85% 새 샤드 배치 중단, 90% 샤드 밖으로 이동, 95% 쓰기 차단 |
| 인덱스 차단(block) | 출입 통제 | `index.blocks.write`·`read_only`·`read_only_allow_delete` |
| 스냅샷(snapshot) | 창고 밖 사본 | 인덱스를 복구할 수 있도록 저장소에 남긴 사본. 이미 저장한 데이터 파일은 다시 복사하지 않습니다. |
| 리포지토리(repository) | 사본 보관 창고 | 스냅샷을 두는 곳(fs, Amazon S3 등). `path.repo` 아래만 허용 |
| Query Insights | 느린 손님 명부 | 지연 시간·CPU·메모리 기준 상위 N개 쿼리를 모으는 플러그인 |
| ISM(Index State Management) | 자동 정리 규칙 | 나이·크기에 따라 롤오버·병합·스냅샷·삭제를 자동 실행 |

## 2. 구조

**그림 5-1. 물리 구조: 노드 하나의 자원과 막히는 지점**

```mermaid
flowchart TB
    CLI["클라이언트"]
    subgraph CT["컨테이너 opensearch-lab (메모리 2GB, CPU 2)"]
        subgraph JVM["JVM 힙 512MB"]
            TP["스레드 풀<br/>write 2·대기 10000<br/>search 4·대기 1000"]
            BR["서킷 브레이커<br/>parent 95% · request 60%<br/>fielddata 40%"]
            CA["캐시<br/>쿼리 · 요청 · fielddata"]
        end
        PC["OS 페이지 캐시<br/>(힙 밖 나머지 메모리)"]
    end
    DATA[("data 볼륨<br/>디스크 워터마크 85·90·95%")]
    REPO[("snapshots 볼륨<br/>path.repo")]
    CLI -->|"요청"| TP
    TP -->|"메모리 예약"| BR
    TP -->|"세그먼트 읽기"| PC
    PC -->|"mmap"| DATA
    DATA -.->|"스냅샷 복사"| REPO
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class TP,CA,PC proc
    class BR ctrl
    class DATA,REPO store
    class CLI ext
```

**그림 5-2. 논리 구조: 관측 API 지도**

```mermaid
flowchart LR
    CL["클러스터"] -->|"_cluster/health · allocation/explain"| H["샤드 배치·건강"]
    ND["노드"] -->|"_nodes/stats · _cat/nodes"| NS["힙·GC·CPU·디스크<br/>스레드 풀·브레이커"]
    IX["인덱스"] -->|"_stats · _cat/indices · _cat/segments"| IS["문서·용량·새로 고침<br/>병합·검색 횟수"]
    QY["쿼리"] -->|"profile · _insights/top_queries · 느린 로그"| QS["단계별 시간<br/>상위 N개"]
    TK["작업"] -->|"_tasks · _cat/pending_tasks"| TS["오래 걸리는 작업<br/>밀린 상태 변경"]
```

| 구성 요소 | 하는 일 | 대표 지표 |
| --- | --- | --- |
| JVM 힙 | 매핑·클러스터 상태·쿼리 중간 결과·캐시 | `jvm.mem.heap_used_percent`(75% 넘게 지속되면 위험), GC 시간 |
| 서킷 브레이커 | 요청 하나·필드 데이터·전송 중 요청이 힙을 넘지 않게 | `breakers.*.tripped`(차단 횟수) |
| 스레드 풀 | write·search·get 등 종류별 동시 실행 수와 대기열 | `active`·`queue`·`rejected` |
| 디스크 결정자 | 워터마크에 따라 배치 중단·이동·쓰기 차단 | `_cat/allocation`의 `disk.percent` |
| 스냅샷 | 클러스터 관리자가 지휘, 데이터 노드가 세그먼트를 리포지토리로 복사 | 스냅샷 `state`, 실패 샤드 |

## 3. 동작 흐름

### 3-1. 스냅샷과 복원

**그림 5-3a. 동작 흐름: 새 세그먼트만 추가해 스냅샷 저장**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant M as 클러스터 관리자
    participant D as 데이터 노드 (샤드)
    participant R as 리포지토리 (fs)
    C->>M: PUT /_snapshot/repo/s1
    M->>D: 샤드 스냅샷 시작
    D->>D: 현재 커밋의 세그먼트 목록 고정
    D->>R: 리포지토리에 없는 파일만 복사
    D-->>M: 샤드 완료
    M->>R: 스냅샷 메타데이터 기록
    M-->>C: state SUCCESS
```

스냅샷 상태가 `SUCCESS`이면 원본과 이름이 겹치지 않도록 새 인덱스로 복원합니다.

**그림 5-3b. 동작 흐름: 새 이름으로 인덱스 복원**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant M as 클러스터 관리자
    participant D as 데이터 노드 (샤드)
    participant R as 리포지토리 (fs)
    C->>M: POST /_snapshot/repo/s1/_restore (rename)
    M->>D: 새 인덱스 샤드를 리포지토리에서 복구
    R-->>D: 세그먼트 파일
    D-->>C: 복원된 인덱스 green
```

- 세그먼트 파일은 불변이라, 두 번째 스냅샷은 **새로 생긴 파일만** 복사합니다(LAB 5-4).
- 스냅샷은 샤드마다 시점이 조금씩 다를 수 있습니다. 여러 인덱스를 한 업무 트랜잭션 시점으로 묶어 주지는 않습니다.
- 복원은 열려 있는 같은 이름 인덱스를 덮어쓰지 못하므로 이름을 바꾸거나 닫은 뒤 복원합니다.

### 3-2. 클러스터 건강의 변화

**그림 5-4. 상태 변화: 클러스터 건강**

```mermaid
stateDiagram-v2
    state "green (모든 샤드 배치)" as GREEN
    state "yellow (복제본 일부 미배치)" as YELLOW
    state "red (기본 샤드 일부 미배치)" as RED
    [*] --> GREEN: 정상 기동
    GREEN --> YELLOW: 노드 이탈 · 복제본 수 증가
    YELLOW --> GREEN: 복제본 복구 완료
    YELLOW --> RED: 기본 샤드를 가진 노드도 이탈
    GREEN --> RED: 새 인덱스 기본 샤드 배치 실패
    RED --> YELLOW: 기본 샤드 복구 · 복제본 승격
    RED --> GREEN: 원인 제거 후 전체 배치
```

green은 "샤드가 다 배치됐다"는 뜻일 뿐입니다. 느린 검색, 쓰기 차단, 잘못된 결과, 백업 없음은 green에서도 일어납니다.

## 4. 기능 한눈에

| 하고 싶은 것 | API |
| --- | --- |
| 건강·미배치 샤드 | `GET /_cluster/health`, `GET /_cat/shards?h=index,shard,prirep,state,unassigned.reason` |
| 노드 자원 한 줄씩 | `GET /_cat/nodes?v&h=name,heap.percent,ram.percent,cpu,load_1m,disk.used_percent` |
| 노드 상세 통계 | `GET /_nodes/stats/jvm,os,fs,thread_pool,breaker,indices` |
| 스레드 풀 거절 | `GET /_cat/thread_pool?v&h=node_name,name,active,queue,rejected` |
| 디스크 사용과 샤드 수 | `GET /_cat/allocation?v` |
| 쓰기 차단·해제 | `PUT /인덱스/_settings {"index.blocks.write": true}` / `null` |
| 느린 쿼리 | `index.search.slowlog.threshold.query.warn`, `GET /_insights/top_queries?type=latency` |
| 쿼리 단계별 시간 | 검색 요청에 `"profile": true` |
| 오래 걸리는 작업 | `GET /_tasks?detailed&actions=*search*`, `POST /_tasks/ID/_cancel` |
| 스냅샷 | `PUT /_snapshot/리포`, `PUT /_snapshot/리포/이름`, `POST .../_restore`, `GET .../_status` |
| 수명 주기 자동화 | ISM 정책 `PUT /_plugins/_ism/policies/이름`, 스냅샷 관리 `/_plugins/_sm/policies` |
| 권한 | 보안 플러그인: 역할·역할 매핑·문서 수준 보안(DLS)·필드 수준 보안(FLS), 감사 로그 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　스냅샷을 만든 시점 → 복원한 문서 수와 대표 검색 결과

1. **Skydive에 요청** “이 실습에서 ‘스냅샷을 만든 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 5-1. 건강과 노드 자원’입니다.
3. **결과 확인** **복원한 문서 수와 대표 검색 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** ram.percent가 95%인데 heap.percent는 40%입니다. 위험한가요?

실행기 계획 · 출력 대조 11 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-search.md#lab-0-1-단일-노드-띄우기)처럼 `env.sh`를 불러온 터미널에서 진행합니다.

### LAB 5-1. 건강과 노드 자원

먼저 실습 인덱스를 하나 만듭니다.

```bash
os_reset l05-logs
os_api PUT /l05-logs '{"settings": {"number_of_shards": 1, "number_of_replicas": 0},
  "mappings": {"properties": {"level": {"type": "keyword"}, "msg": {"type": "text"}}}}' | jq -c .acknowledged
os_bulk '/l05-logs/_bulk?refresh=true' <<'EOF' | jq -c .errors
{"index": {"_id": "1"}}
{"level": "INFO", "msg": "service started"}
{"index": {"_id": "2"}}
{"level": "WARN", "msg": "slow response from payment"}
{"index": {"_id": "3"}}
{"level": "ERROR", "msg": "payment timeout"}
EOF
os_api GET '/_cluster/health/l05-logs' | jq -c '{status, number_of_nodes, number_of_data_nodes, active_primary_shards}'
```

예상 출력:

<!-- lab: expect -->
```text
true
false
{"status":"green","number_of_nodes":1,"number_of_data_nodes":1,"active_primary_shards":1}
```

노드 자원은 값이 매번 다르므로 칸 이름과 뜻을 확인합니다. 아래 명령의 출력은 실행할 때마다 다릅니다.

<!-- lab: allow-fail -->
```bash
os_api GET '/_cat/nodes?v&h=name,heap.percent,ram.percent,cpu,load_1m,disk.used_percent'
os_api GET '/_cat/allocation?v&h=shards,disk.indices,disk.used,disk.avail,disk.percent'
```

`heap.percent`는 JVM 힙 사용률, `ram.percent`는 컨테이너 메모리 사용률(페이지 캐시 포함이라 높게 보이는 것이 정상), `disk.percent`가 워터마크와 비교되는 값입니다.

### LAB 5-2. 숫자가 어디서 나오나: 힙·브레이커·스레드 풀

한도는 설정과 CPU 수로 정해지므로 같은 환경이면 항상 같습니다.

```bash
os_api GET /_nodes/stats/jvm | jq -c '.nodes[] | {heap_max_mb: (.jvm.mem.heap_max_in_bytes / 1048576)}'
os_api GET /_nodes/stats/breaker | jq -c '.nodes[].breakers | with_entries(.value |= .limit_size)'
os_api GET '/_cat/thread_pool/write,search,get?v&h=name,size,queue_size&s=name'
```

예상 출력:

<!-- lab: expect -->
```text
{"heap_max_mb":512}
{"request":"307.1mb","fielddata":"204.7mb","in_flight_requests":"512mb","neural_search":"51.1mb","parent":"486.3mb"}
name   size queue_size
get       2       1000
search    4       1000
write     2      10000
```

| 값 | 계산 | 넘으면 |
| --- | --- | --- |
| parent 486.3mb | 힙의 95%(실제 사용량 기준) | 모든 요청 `circuit_breaking_exception` 429 |
| request 307.1mb | 힙의 60% | 집계 같은 요청 하나가 거절됨 |
| fielddata 204.7mb | 힙의 40% | text 필드 fielddata 적재 거절 |
| write 스레드 2 | CPU 수(compose `cpus: 2`) | 대기열 10000까지 쌓이다 429 |
| search 스레드 4 | CPU × 3 / 2 + 1 | 대기열 1000까지 쌓이다 429 |

429는 "지금 바쁘니 나중에"라는 뜻입니다. 클라이언트는 지수 백오프로 재시도하고, 대기열 크기를 무작정 늘리면 메모리 압박과 지연만 커집니다.

### LAB 5-3. 쓰기 차단: 읽기는 되고 쓰기만 막힌다

```bash
os_api PUT /l05-logs/_settings '{"index.blocks.write": true}' | jq -c .
printf '쓰기 → '; os_api PUT /l05-logs/_doc/4 '{"level": "INFO", "msg": "after block"}' | jq -c '{status, type: .error.type}'
printf '읽기 → '; os_api GET /l05-logs/_count | jq -c '{count}'
os_api GET '/l05-logs/_settings?filter_path=*.settings.index.blocks' | jq -c .
os_api PUT /l05-logs/_settings '{"index.blocks.write": null}' | jq -c .
printf '해제 후 쓰기 → '; os_api PUT '/l05-logs/_doc/4?refresh=true' '{"level": "INFO", "msg": "after unblock"}' | jq -c '{result}'
```

예상 출력:

<!-- lab: expect -->
```text
{"acknowledged":true}
쓰기 → {"status":403,"type":"cluster_block_exception"}
읽기 → {"count":3}
{"l05-logs":{"settings":{"index":{"blocks":{"write":"true"}}}}}
{"acknowledged":true}
해제 후 쓰기 → {"result":"created"}
```

디스크 사용률이 95%(flood stage)를 넘으면 OpenSearch가 비슷한 차단(`index.blocks.read_only_allow_delete`)을 자동으로 겁니다. 그때 오류는 429 `cluster_block_exception`이고 사유에 `flood-stage watermark`가 적힙니다. 디스크 기본 워터마크를 확인합니다.

```bash
os_api GET '/_cluster/settings?include_defaults=true&flat_settings=true' \
  | jq -c '.defaults | with_entries(select(.key | test("disk.watermark.(low|high|flood_stage)$")))'
```

예상 출력:

<!-- lab: expect -->
```text
{"cluster.routing.allocation.disk.watermark.flood_stage":"95%","cluster.routing.allocation.disk.watermark.high":"90%","cluster.routing.allocation.disk.watermark.low":"85%"}
```

디스크가 차서 쓰기가 막히는 장애는 [07 장애 훈련](07-incident-drills.md)에서 재현합니다.

### LAB 5-4. 느린 쿼리 찾기: Query Insights

Query Insights 플러그인에 지연 시간 기준 상위 쿼리 수집을 켜고 검색을 몇 번 보냅니다.

```bash
os_api PUT /_cluster/settings '{"persistent": {"search.insights.top_queries.latency.enabled": true,
  "search.insights.top_queries.latency.top_n_size": 100}}' | jq -c .acknowledged
for i in $(seq 1 30); do   # 기록은 비동기로 쌓이므로 보일 때까지 검색을 보내며 기다림(최대 약 60초)
  os_api POST /l05-logs/_search '{"query": {"match": {"msg": "payment"}}}' > /dev/null
  R=$(os_api GET '/_insights/top_queries?type=latency' | jq -c '[.top_queries[] | select((.indices | index("l05-logs")) and (.source | contains("payment")))]')
  [ "$R" != "[]" ] && break; sleep 2
done
echo "$R" | jq -c '{found: (length > 0), match: (.[0].source | fromjson | .query.match.msg | {query, operator}),
                    measurements: (.[0].measurements | keys)}'
```

예상 출력:

<!-- lab: expect -->
```text
true
{"found":true,"match":{"query":"payment","operator":"OR"},"measurements":["cpu","latency","memory"]}
```

`source`에는 엔진이 기본값까지 채워 넣은 쿼리 전체가 문자열로 들어 있고(`operator: OR`가 `match`의 기본값), `measurements`에는 지연 시간(ms)·CPU(ns)·메모리(byte)가 들어 있습니다. 기본값은 1분 창마다 상위 10개만 유지하므로, 앞선 실습의 무거운 쿼리가 같은 창에 있으면 가벼운 쿼리가 밀려납니다. 그래서 위에서 `top_n_size`를 100으로 올렸습니다. 같은 모양의 쿼리를 묶어 보려면 `search.insights.top_queries.grouping.group_by: similarity`를 씁니다. 수집 자체에도 비용이 있으므로 조사할 때 켜고 끝나면 끕니다.

```bash
os_api PUT /_cluster/settings '{"persistent": {"search.insights.top_queries.latency.enabled": null,
  "search.insights.top_queries.latency.top_n_size": null}}' | jq -c .acknowledged
```

예상 출력:

<!-- lab: expect -->
```text
true
```

### LAB 5-5. 스냅샷과 복원

`compose.yaml`이 `path.repo`로 허용한 경로에 fs 리포지토리를 등록합니다.

```bash
os_api DELETE /_snapshot/l05-repo/* > /dev/null; os_api DELETE /_snapshot/l05-repo > /dev/null
os_api PUT /_snapshot/l05-repo '{"type": "fs", "settings": {"location": "l05-repo"}}' | jq -c .
os_api PUT '/_snapshot/l05-repo/s1?wait_for_completion=true' '{"indices": "l05-logs", "include_global_state": false}' \
  | jq -c '.snapshot | {snapshot, state, indices, shards}'
```

예상 출력:

<!-- lab: expect -->
```text
{"acknowledged":true}
{"snapshot":"s1","state":"SUCCESS","indices":["l05-logs"],"shards":{"total":1,"failed":0,"successful":1}}
```

문서를 하나 더 넣고 두 번째 스냅샷을 찍은 뒤, 각 스냅샷이 새로 복사한 파일 수를 비교합니다.

```bash
os_api PUT '/l05-logs/_doc/5?refresh=true' '{"level": "ERROR", "msg": "disk almost full"}' | jq -r .result
os_api POST /l05-logs/_flush > /dev/null
os_api PUT '/_snapshot/l05-repo/s2?wait_for_completion=true' '{"indices": "l05-logs", "include_global_state": false}' | jq -r .snapshot.state
for s in s1 s2; do
  printf '%s → ' "$s"; os_api GET "/_snapshot/l05-repo/$s/_status" | jq -c '.snapshots[0].stats | {"새로_복사": .incremental.file_count, "전체_참조": .total.file_count}'
done
```

예상 출력:

<!-- lab: expect -->
```text
created
SUCCESS
s1 → {"새로_복사":7,"전체_참조":7}
s2 → {"새로_복사":4,"전체_참조":10}
```

s2는 s1의 세그먼트 파일을 다시 복사하지 않고 참조만 합니다. 그래서 매일 찍어도 리포지토리는 바뀐 만큼만 커지고, 스냅샷 하나를 지워도 다른 스냅샷이 쓰는 파일은 남습니다.

실수로 인덱스를 지웠다고 가정하고 이름을 바꿔 복원합니다.

```bash
os_reset l05-logs
printf '삭제 후 → '; os_api GET /l05-logs/_count | jq -c '{status}'
os_api POST '/_snapshot/l05-repo/s2/_restore?wait_for_completion=true' \
  '{"indices": "l05-logs", "rename_pattern": "(.+)", "rename_replacement": "restored-$1"}' | jq -c '.snapshot | {indices, shards}'
printf '복원본 → '; os_api GET /restored-l05-logs/_count | jq -c '{count}'
os_api POST /restored-l05-logs/_search '{"query": {"term": {"level": "ERROR"}}, "sort": [{"_id": "asc"}]}' | jq -c '[.hits.hits[]._source.msg]'
```

예상 출력:

<!-- lab: expect -->
```text
삭제 후 → {"status":404}
{"indices":["restored-l05-logs"],"shards":{"total":1,"failed":0,"successful":1}}
복원본 → {"count":5}
["payment timeout","disk almost full"]
```

리포지토리 안은 OpenSearch가 관리하는 파일입니다. `index-N`은 리포지토리 목록의 세대 번호로 스냅샷을 만들거나 지울 때마다 올라가고, `snap-*`·`meta-*`는 스냅샷마다 하나씩, `indices/` 아래에 세그먼트 파일이 있습니다. 손으로 지우거나 고치면 스냅샷이 깨집니다. 리포지토리 등록을 지워도(`DELETE /_snapshot/리포`) 파일은 남습니다.

```bash
$OSC exec -T opensearch ls /usr/share/opensearch/snapshots/l05-repo | sed -E 's/-[A-Za-z0-9_-]{22}\.dat$/-<UUID>.dat/; s/^index-[0-9]+$/index-<세대>/' | sort | uniq -c | awk '{print $2" x"$1}'
```

예상 출력:

<!-- lab: expect -->
```text
index-<세대> x1
index.latest x1
indices x1
meta-<UUID>.dat x2
snap-<UUID>.dat x2
snapshot_shard_paths x1
```

### 정리

```bash
os_api DELETE /_snapshot/l05-repo/s1 | jq -c .
os_api DELETE /_snapshot/l05-repo/s2 | jq -c .
os_api DELETE /_snapshot/l05-repo | jq -c .
os_reset restored-l05-logs l05-logs && echo 정리됨
```

<!-- lab: expect -->
```text
{"acknowledged":true}
{"acknowledged":true}
{"acknowledged":true}
정리됨
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 힙은 컨테이너·VM 메모리의 50% 이하, 최대 약 31GB | 나머지는 페이지 캐시가 써야 검색이 빠름. 32GB부터 압축 포인터가 꺼짐 | `-Xms`=`-Xmx`로 고정, 메모리 잠금(`bootstrap.memory_lock`) |
| 디스크 워터마크 85/90/95% | 디스크가 꽉 차면 샤드 손상 위험 | 85% 전에 경보. 95%에서는 인덱스에 `read_only_allow_delete` 자동 설정(90% 아래로 내려가면 자동 해제) |
| 단일 데이터 노드는 워터마크에 따른 샤드 배치·이동 규칙이 기본 미적용 | `enable_for_single_data_node` 기본 false(옮길 노드가 없음) | flood stage 쓰기 차단은 단일 노드에서도 동작([07](07-incident-drills.md)) |
| 복제본은 백업이 아님 | 삭제·잘못된 업데이트도 즉시 복제됨 | 정기 스냅샷 + 복원 리허설 |
| 스냅샷은 같은 메이저 또는 한 단계 위 버전에만 복원 | 세그먼트 형식 호환 | 업그레이드 전 스냅샷, 버전 기록 |
| `path.repo` 밖의 fs 경로는 등록 거부 | 임의 경로 쓰기 방지 | 노드 설정에 경로 추가 후 재시작. 클라우드는 S3 등 리포지토리 플러그인 |
| 보안 플러그인 없이 운영 금지(이 LAB은 끔) | 인증·TLS·권한 없음 | 운영은 TLS·내부 사용자 또는 SAML/OIDC·역할·DLS/FLS·감사 로그 |
| 관측 API 호출도 비용 | `_nodes/stats`·`_cat`을 매초 부르면 부하 | 수집 주기 10~60초, 지표 수집기 한 곳에서만 |
| 서킷 브레이커 한도 상향은 원인 해결이 아님 | 힙 부족을 숨기고 OOM 위험을 키움 | 쿼리·집계 크기 줄이기, 노드 증설 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 429 `es_rejected_execution_exception` | 스레드 풀 대기열 가득 | `_cat/thread_pool?v&h=node_name,name,active,queue,rejected` |
| 429 `circuit_breaking_exception` | 힙 부족 추정 | `_nodes/stats/breaker`의 `tripped`, `_cat/nodes`의 `heap.percent` |
| 429 `cluster_block_exception` (flood-stage, read_only_allow_delete) | 디스크 flood stage | `_cat/allocation?v`, 디스크 확보 후 자동 해제 확인([07](07-incident-drills.md)) |
| 검색이 갑자기 느림 | 무거운 쿼리, 병합, GC | `_insights/top_queries`, `_nodes/hot_threads`, `_cat/segments` |
| 스냅샷 `PARTIAL`·`FAILED` | 샤드 미배치, 리포지토리 권한 | `GET /_snapshot/리포/이름/_status`, `POST /_snapshot/리포/_verify` |
| 복원 시 `cannot restore index ... because an open index with same name already exists` | 같은 이름 인덱스가 열려 있음 | `rename_pattern`·`rename_replacement` 또는 인덱스 닫기 |
| 노드 메모리가 계속 높음 | 페이지 캐시(정상) vs 힙(위험) 구분 필요 | `_nodes/stats/jvm,os`에서 힙과 OS 메모리를 따로 봄 |

## 확인 문제

1. `ram.percent`가 95%인데 `heap.percent`는 40%입니다. 위험한가요?
2. 복제본 2개를 둔 인덱스에서 누군가 `DELETE /orders`를 실행했습니다. 무엇으로 되살리나요? 복제본은 왜 도움이 안 되나요?
3. LAB 5-5에서 s2의 `새로_복사`가 `전체_참조`보다 작은 이유는 무엇인가요?
4. 쓰기 요청이 429를 받기 시작했습니다. 대기열 크기를 늘리는 대신 먼저 할 일은 무엇인가요?

<details><summary>답 보기</summary>

1. 대부분 정상입니다. `ram.percent`는 OS 페이지 캐시를 포함하므로 높게 보이는 것이 보통입니다. 위험 신호는 힙 사용률이 75% 이상으로 계속 유지되거나 GC가 길어지는 것입니다.
2. 스냅샷에서 복원합니다. 삭제는 복제본에도 즉시 적용되므로 복제본은 노드 장애에만 도움이 됩니다.
3. 세그먼트 파일은 불변이라 s1이 이미 복사한 파일은 그대로 참조하고, 새 문서로 생긴 세그먼트 파일과 커밋 파일만 새로 복사했기 때문입니다.
4. `_cat/thread_pool`로 어느 노드·풀에서 거절되는지, 대량 요청 크기와 동시성이 적절한지, 특정 샤드·노드에 쓰기가 몰리는지 확인하고 클라이언트에 지수 백오프를 넣습니다.

</details>

---

[← 04 샤드·복제본·분산 검색](04-shards-replicas.md) · [학습 순서](../learning-path.md) · [다음: 06 벡터·하이브리드 →](06-vector-hybrid.md)
