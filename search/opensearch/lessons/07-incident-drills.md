# 07. 장애 훈련 딥다이브 — 증상에서 원인까지 좁히고, 고치고, 확인하기

[← 06 벡터·하이브리드](06-vector-hybrid.md) · [학습 순서](../learning-path.md) · [평가·완료 확인 →](../assessment.md)

[용어 사전](../glossary.md) · [공식 문서: Troubleshoot](https://docs.opensearch.org/latest/troubleshoot/index/) · [Cluster allocation explain](https://docs.opensearch.org/latest/api-reference/cluster-api/cluster-allocation/) · [Disk watermark 설정](https://docs.opensearch.org/latest/install-and-configure/configuring-opensearch/cluster-settings/) · [운영 런북](../operations.md)

문서를 추가할 수 없다면 모든 인덱스에서 실패하는지, 특정 요청만 실패하는지 먼저 확인합니다. 단일 노드에서 장애 네 가지를 재현해 상태 코드와 `error.type`으로 원인을 좁히고, 조치한 뒤 같은 요청으로 복구를 확인합니다.

이 강의를 마치면:

- 오류 응답의 상태 코드·`error.type`으로 문제 층을 먼저 분류합니다.
- 기본 샤드가 배치되지 않은 red 인덱스를 할당 설명 API로 진단하고 고칩니다.
- 디스크 flood stage가 인덱스 쓰기와 새 인덱스 생성을 막는 과정을 재현하고 자동 해제를 확인합니다.
- 필드 수 한도 초과(매핑 폭발)를 `flat_object`로 다시 모델링합니다.
- text 필드 집계 오류를 keyword 다중 필드로 고칩니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 런북(runbook) | 응급 처치 순서표 | 증상별로 볼 API와 조치를 적은 문서([운영 런북](../operations.md)) |
| 분류(triage) | 응급실 접수 | 상태 코드와 오류 유형을 보고 개별 요청, 인덱스, 노드 중 어디부터 점검할지 정하는 작업 |
| 할당 필터(allocation filter) | "이 건물에만 둬라" 규칙 | `index.routing.allocation.require/include/exclude.*`로 샤드를 둘 노드를 제한 |
| flood stage | 창고 만수위 | 디스크 사용 95%(기본). 넘으면 그 노드 샤드를 가진 인덱스에 쓰기 차단 |
| `read_only_allow_delete` | 읽기·삭제만 허용 | flood stage에서 자동으로 걸리는 인덱스 차단. 디스크가 내려가면 자동 해제 |
| `cluster.blocks.create_index` | 새 서가 금지 | 모든 데이터 노드가 flood stage면 새 인덱스 생성 API를 막는 클러스터 차단 |
| 매핑 폭발(mapping explosion) | 분류표가 끝없이 늘어남 | 임의 키가 필드로 계속 추가되어 필드 수가 한도(기본 1000)를 넘는 것 |
| `flat_object` | 상자째 보관 | 하위 키를 개별 필드로 만들지 않고 한 필드에 담아 검색하는 타입 |
| 복구 검증 | 퇴원 전 검사 | 조치 뒤 같은 요청을 다시 보내 정상 결과를 확인 |

## 2. 구조

**그림 7-1. 물리 구조: 네 가지 장애가 걸리는 지점**

```mermaid
flowchart TB
    CLI["클라이언트<br/>쓰기 · 검색 · 인덱스 생성"]
    subgraph NODE["노드 opensearch-lab"]
        subgraph CM["클러스터 관리자 역할"]
            ALLOC["할당 결정자<br/>훈련 A: filter"]
            DM["디스크 모니터<br/>훈련 B: flood stage"]
            CS[("클러스터 상태<br/>매핑 · 차단 · 샤드 위치<br/>훈련 C: 필드 수")]
        end
        SH["샤드 검색·집계<br/>훈련 D: text 집계"]
    end
    DISK[("data 볼륨<br/>사용률")]
    CLI -->|"REST"| SH
    CLI -->|"인덱스 생성 · 매핑 추가"| CS
    ALLOC -->|"배치 결정 기록"| CS
    DM -->|"10~30초마다 사용률 확인"| DISK
    DM -.->|"차단 설정·해제"| CS
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class SH proc
    class ALLOC,DM ctrl
    class CS,DISK store
    class CLI ext
```

**그림 7-2. 논리 구조: 오류 응답에서 원인 API로 가는 분류표**

```mermaid
flowchart LR
    ERR["오류 응답"] -->|"400"| R400["요청·매핑 문제<br/>mapper_parsing · illegal_argument"]
    ERR -->|"403 · 429 cluster_block"| RBLK["차단<br/>디스크 · 수동 차단"]
    ERR -->|"429 rejected · circuit_breaking"| RLOAD["과부하<br/>스레드 풀 · 힙"]
    ERR -->|"503 unavailable_shards"| RSH["샤드 미배치<br/>red"]
    R400 -->|"확인"| A400["_mapping · _analyze"]
    RBLK -->|"확인"| ABLK["_settings blocks · _cat/allocation"]
    RLOAD -->|"확인"| ALOAD["_cat/thread_pool · _nodes/stats/breaker"]
    RSH -->|"확인"| ASH["_cluster/allocation/explain"]
```

| 층 | 대표 증상 | 먼저 볼 API |
| --- | --- | --- |
| 클러스터 | red·yellow, 새 인덱스 생성 실패 | `_cluster/health`, `_cluster/allocation/explain`, `_cluster/settings` |
| 노드 | 429, 느려짐, 디스크 경보 | `_cat/nodes`, `_cat/allocation`, `_cat/thread_pool`, `_nodes/hot_threads` |
| 인덱스 | 쓰기만 실패, 필드 오류 | `_settings`(blocks), `_mapping`, `_stats` |
| 요청 | 400, 결과 이상 | 응답의 `error.type`·`items[]`, `_explain`, `profile` |

## 3. 동작 흐름

### 3-1. 디스크 flood stage의 진행

**그림 7-3a. 동작 흐름: 공간 부족으로 쓰기가 막히는 시점**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant M as 디스크 모니터 (클러스터 관리자)
    participant S as 클러스터 상태
    participant D as 노드 디스크
    M->>D: 사용률 확인 (cluster.info.update.interval)
    D-->>M: flood stage 초과
    M->>S: 그 노드 샤드를 가진 인덱스에 read_only_allow_delete
    M->>S: 모든 데이터 노드가 초과 → cluster.blocks.create_index
    C->>S: 쓰기
    S-->>C: 429 cluster_block_exception
```

공간을 확보한 뒤 다음 사용률 검사에서 차단이 해제되는지 확인합니다.

**그림 7-3b. 동작 흐름: 공간 확보 후 쓰기 재개**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant M as 디스크 모니터 (클러스터 관리자)
    participant S as 클러스터 상태
    participant D as 노드 디스크
    Note over D: 디스크 확보 (오래된 인덱스 삭제 · 노드 추가)
    M->>D: 사용률 확인
    D-->>M: high 워터마크 아래
    M->>S: 인덱스 차단 해제, 생성 차단 해제
    C->>S: 쓰기
    S-->>C: 성공
```

삭제는 허용되므로(`allow_delete`) 오래된 인덱스를 지워 공간을 만들 수 있습니다. OpenSearch는 디스크가 high 워터마크 아래로 내려가면 차단을 스스로 풉니다.

### 3-2. 인덱스 차단 상태

**그림 7-4a. 상태 변화: 디스크가 가득 찰 때 자동으로 걸리는 제한**

```mermaid
stateDiagram-v2
    state "쓰기 가능" as OK
    state "읽기와 인덱스 삭제만 허용" as RO
    OK --> RO: flood stage 초과
    RO --> OK: high 기준 아래로 감소
```

공간을 확보해 디스크 사용량을 낮추면 자동으로 해제됩니다.

**그림 7-4b. 상태 변화: 관리자가 직접 건 쓰기 제한**

```mermaid
stateDiagram-v2
    state "쓰기 가능" as OK
    state "쓰기 차단" as BLOCKED
    OK --> BLOCKED: write 설정
    BLOCKED --> OK: 설정 해제
```

`_split` 준비 등으로 `index.blocks.write=true`를 설정했다면 작업이 끝난 뒤 이 값을 `null`로 되돌립니다.

## 4. 기능 한눈에

| 하고 싶은 것 | API |
| --- | --- |
| 미배치 샤드와 이유 | `GET /_cat/shards?h=index,shard,prirep,state,unassigned.reason`, `GET /_cluster/allocation/explain` |
| 배치 재시도(최대 재시도 초과 후) | `POST /_cluster/reroute?retry_failed=true` |
| 인덱스·클러스터 차단 보기 | `GET /_all/_settings?filter_path=*.settings.index.blocks`, `GET /_cluster/settings` |
| 디스크 사용률 | `GET /_cat/allocation?v`, `GET /_nodes/stats/fs` |
| 필드 수 확인 | `GET /인덱스/_mapping`, `index.mapping.total_fields.limit` |
| 바쁜 스레드 | `GET /_nodes/hot_threads` |
| 오래 걸리는 작업 취소 | `GET /_tasks?detailed`, `POST /_tasks/ID/_cancel` |
| 다섯 가지 추가 사건 | [단계형 사건 LAB](../labs/incidents.md)(새로 고침·대량 요청 오류·쓰기 차단·복제본 미배치·페이지) |
| 다중 노드 사건 | [3→4노드 LAB](../labs/scaling-incidents.md)(복제본 자리 부족·노드 이탈·라우팅 편중) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　정상 응답과 이상 응답의 차이 → 조치 뒤 같은 검색의 문서 ID

1. **Skydive에 요청** “이 실습에서 ‘정상 응답과 이상 응답의 차이’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 7-1. 훈련 A — 새 인덱스만 red’입니다.
3. **결과 확인** **조치 뒤 같은 검색의 문서 ID**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 같은 429인데 원인이 디스크 flood stage인지 스레드 풀 거절인지 어떻게 구분하나요?

실행기 계획 · 출력 대조 17 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-search.md#lab-0-1-단일-노드-띄우기)처럼 `env.sh`를 불러온 터미널에서 진행합니다. 훈련마다 **재현 → 관측 → 원인 → 조치 → 검증** 순서로 블록을 나눴습니다. 조치 블록을 실행하기 전에 관측 결과만 보고 원인을 먼저 말해 보세요.

### LAB 7-1. 훈련 A — 새 인덱스만 red

**재현:** 잘못된 템플릿 설정을 흉내 내어 존재하지 않는 노드 이름을 요구하는 인덱스를 만듭니다. `wait_for_active_shards=0`은 샤드 배치를 기다리지 않고 바로 응답받는 옵션입니다.

```bash
os_reset l07-red
os_api PUT '/l07-red?wait_for_active_shards=0' '{"settings": {"number_of_shards": 1, "number_of_replicas": 0,
  "index.routing.allocation.require._name": "node-renamed-last-week"}}' | jq -c '{acknowledged, shards_acknowledged}'
```

예상 출력:

<!-- lab: expect -->
```text
{"acknowledged":true,"shards_acknowledged":true}
```

**관측:** 쓰기와 검색이 어떤 오류를 내는지, 인덱스 건강이 어떤지 봅니다.

```bash
printf '쓰기   → '; os_api PUT '/l07-red/_doc/1?timeout=2s' '{"a": 1}' | jq -c '{status, type: .error.type}'
printf '검색   → '; os_api POST /l07-red/_search '{}' | jq -c '{status, type: .error.type}'
printf '건강   → '; os_api GET '/_cluster/health/l07-red?timeout=2s' | jq -c '{status, unassigned_shards}'
os_api GET '/_cat/shards/l07-red?h=index,shard,prirep,state,unassigned.reason'
```

예상 출력:

<!-- lab: expect -->
```text
쓰기   → {"status":503,"type":"unavailable_shards_exception"}
검색   → {"status":503,"type":"search_phase_execution_exception"}
건강   → {"status":"red","unassigned_shards":1}
l07-red 0 p UNASSIGNED INDEX_CREATED
```

**원인:** 503 `unavailable_shards_exception`은 샤드 층의 문제입니다. 할당 설명 API에 기본 샤드(`primary: true`)를 묻습니다.

```bash
os_api GET /_cluster/allocation/explain '{"index": "l07-red", "shard": 0, "primary": true}' \
  | jq -c '{can_allocate, allocate_explanation, deciders: [.node_allocation_decisions[].deciders[] | {decider, why: (.explanation | split(" [")[0])}]}'
os_api GET '/l07-red/_settings?filter_path=*.settings.index.routing' | jq -c .
```

예상 출력:

<!-- lab: expect -->
```text
{"can_allocate":"no","allocate_explanation":"cannot allocate because allocation is not permitted to any of the nodes","deciders":[{"decider":"filter","why":"node does not match index setting"}]}
{"l07-red":{"settings":{"index":{"routing":{"allocation":{"require":{"_name":"node-renamed-last-week"}}}}}}}
```

`filter` 결정자가 "노드가 인덱스 설정과 맞지 않는다"며 거부했고, 설정에 `require._name`이 남아 있습니다.

**조치:** 할당 필터를 지웁니다.

```bash
os_api PUT /l07-red/_settings '{"index.routing.allocation.require._name": null}' | jq -c .
os_api GET '/_cluster/health/l07-red?wait_for_status=green&timeout=20s' | jq -c '{status, unassigned_shards}'
```

예상 출력:

<!-- lab: expect -->
```text
{"acknowledged":true}
{"status":"green","unassigned_shards":0}
```

**검증:** 같은 쓰기·검색을 다시 보냅니다.

```bash
printf '쓰기 → '; os_api PUT '/l07-red/_doc/1?refresh=true' '{"a": 1}' | jq -c '{result}'
printf '검색 → '; os_api POST /l07-red/_search '{}' | jq -c '{total: .hits.total.value, failed: ._shards.failed}'
```

예상 출력:

<!-- lab: expect -->
```text
쓰기 → {"result":"created"}
검색 → {"total":1,"failed":0}
```

노드 이름을 바꾸거나 노드 속성(가용 영역 등)을 잘못 지정한 템플릿이 흔한 원인입니다. 할당이 5번 연속 실패하면(`index.allocation.max_retries`) 원인을 고쳐도 자동으로 다시 시도하지 않으므로 `POST /_cluster/reroute?retry_failed=true`가 필요합니다.

### LAB 7-2. 훈련 B — 디스크가 차서 쓰기와 인덱스 생성이 막힘

**재현:** 실제로 디스크를 채우는 대신 워터마크를 "남은 공간이 800TB 이상이어야 함"처럼 절댓값으로 바꿔 모든 디스크를 꽉 찬 것으로 만듭니다. 디스크 모니터 주기를 최소값(10초)으로 줄여 빨리 반응하게 합니다.

```bash
os_reset l07-disk
os_api PUT /l07-disk '{"settings": {"number_of_shards": 1, "number_of_replicas": 0}}' | jq -c .acknowledged
os_api PUT /_cluster/settings '{"persistent": {"cluster.info.update.interval": "10s",
  "cluster.routing.allocation.disk.watermark.low": "1000tb",
  "cluster.routing.allocation.disk.watermark.high": "900tb",
  "cluster.routing.allocation.disk.watermark.flood_stage": "800tb"}}' | jq -c .acknowledged
for i in $(seq 1 30); do   # 모니터가 차단을 걸 때까지 최대 60초
  [ "$(os_api GET '/l07-disk/_settings?filter_path=*.settings.index.blocks' | jq -c .)" != "{}" ] && break; sleep 2
done
echo "차단 확인"
```

예상 출력:

<!-- lab: expect -->
```text
true
true
차단 확인
```

**관측:**

```bash
printf '쓰기       → '; os_api PUT /l07-disk/_doc/1 '{"a": 1}' | jq -c '{status, type: .error.type}'
os_api PUT /l07-disk/_doc/1 '{"a": 1}' | jq -r '.error.reason' | sed 's/^index \[l07-disk\] blocked by: //'
printf '읽기       → '; os_api GET /l07-disk/_count | jq -c '{count}'
printf '새 인덱스  → '; os_api PUT /l07-disk-new '{}' | jq -c '{status, type: .error.type}'
os_api GET '/l07-disk/_settings?filter_path=*.settings.index.blocks' | jq -c .
os_api GET '/_cluster/settings?flat_settings=true' | jq -c '.persistent | with_entries(select(.key | test("blocks")))'
```

예상 출력:

<!-- lab: expect -->
```text
쓰기       → {"status":429,"type":"cluster_block_exception"}
[TOO_MANY_REQUESTS/12/disk usage exceeded flood-stage watermark, index has read-only-allow-delete block];
읽기       → {"count":0}
새 인덱스  → {"status":403,"type":"index_create_block_exception"}
{"l07-disk":{"settings":{"index":{"blocks":{"read_only_allow_delete":"true"}}}}}
{"cluster.blocks.create_index":"true"}
```

**원인:** 쓰기는 429 `cluster_block_exception`, 사유에 `flood-stage watermark`가 적혀 있습니다. 인덱스에는 `read_only_allow_delete`, 클러스터에는 `cluster.blocks.create_index`가 자동으로 걸렸습니다. 같은 429라도 스레드 풀 거절(`es_rejected_execution_exception`)과는 원인이 전혀 다르므로 `error.type`과 사유를 꼭 읽습니다. 실제 장애라면 다음으로 `_cat/allocation?v`의 `disk.percent`를 봅니다.

**조치:** 실제 운영에서는 오래된 인덱스를 지우거나 노드·디스크를 늘립니다. 여기서는 바꾼 워터마크를 기본값으로 되돌립니다. 모니터가 다음 주기에 차단을 스스로 풉니다.

```bash
os_api PUT /_cluster/settings '{"persistent": {
  "cluster.routing.allocation.disk.watermark.low": null,
  "cluster.routing.allocation.disk.watermark.high": null,
  "cluster.routing.allocation.disk.watermark.flood_stage": null}}' | jq -c .acknowledged
for i in $(seq 1 45); do   # 인덱스 차단과 생성 차단이 모두 풀릴 때까지 최대 90초
  idx=$(os_api GET '/l07-disk/_settings?filter_path=*.settings.index.blocks' | jq -c .)
  cl=$(os_api GET '/_cluster/settings?flat_settings=true' | jq -c '.persistent | with_entries(select(.key | test("blocks")))')
  [ "$idx" = "{}" ] && [ "$cl" = "{}" ] && break; sleep 2
done
echo "인덱스 차단: $idx / 클러스터 차단: $cl"
os_api PUT /_cluster/settings '{"persistent": {"cluster.info.update.interval": null}}' | jq -c .acknowledged
```

예상 출력:

<!-- lab: expect -->
```text
true
인덱스 차단: {} / 클러스터 차단: {}
true
```

**검증:**

```bash
printf '쓰기      → '; os_api PUT '/l07-disk/_doc/1?refresh=true' '{"a": 1}' | jq -c '{result}'
printf '새 인덱스 → '; os_api PUT /l07-disk-new '{"settings": {"number_of_replicas": 0}}' | jq -c '{acknowledged}'
```

예상 출력:

<!-- lab: expect -->
```text
쓰기      → {"result":"created"}
새 인덱스 → {"acknowledged":true}
```

자동 해제가 되지 않는 오래된 버전이나, 디스크를 확보했는데도 빨리 풀어야 할 때는 `PUT /인덱스/_settings {"index.blocks.read_only_allow_delete": null}`로 직접 풉니다. 디스크를 확보하지 않고 차단만 풀면 다시 걸립니다.

### LAB 7-3. 훈련 C — 필드 수 한도 초과(매핑 폭발)

**재현:** 상품 속성을 동적 매핑에 맡긴 인덱스입니다. 실습을 위해 필드 한도를 5로 낮춥니다(기본 1000).

```bash
os_reset l07-attrs l07-attrs-v2
os_api PUT /l07-attrs '{"settings": {"number_of_shards": 1, "number_of_replicas": 0, "index.mapping.total_fields.limit": 5}}' | jq -c .acknowledged
printf '속성 1개 → '; os_api PUT '/l07-attrs/_doc/1?refresh=true' '{"attrs": {"color": "red"}}' | jq -c '{result}'
printf '속성 4개 → '; os_api PUT /l07-attrs/_doc/2 '{"attrs": {"color": "blue", "size": "L", "weight": "1kg", "origin": "kr"}}' | jq -c '{status, type: .error.type}'
```

예상 출력:

<!-- lab: expect -->
```text
true
속성 1개 → {"result":"created"}
속성 4개 → {"status":400,"type":"illegal_argument_exception"}
```

**관측과 원인:**

```bash
os_api PUT /l07-attrs/_doc/2 '{"attrs": {"color": "blue", "size": "L", "weight": "1kg", "origin": "kr"}}' | jq -r .error.reason
os_api GET /l07-attrs/_mapping | jq -c '.["l07-attrs"].mappings.properties'
```

예상 출력:

<!-- lab: expect -->
```text
Limit of total fields [5] has been exceeded
{"attrs":{"properties":{"color":{"type":"text","fields":{"keyword":{"type":"keyword","ignore_above":256}}}}}}
```

문자열 하나가 text와 keyword 두 필드가 되고, 객체 `attrs` 자체도 필드 하나로 셉니다. 속성 키가 사용자 입력이면 필드가 끝없이 늘어 클러스터 상태가 커지고 모든 노드의 힙을 차지합니다. 한도를 올리는 것은 증상만 미루는 조치입니다.

**조치:** 속성을 `flat_object` 하나로 다시 모델링한 새 인덱스를 만들고 옮깁니다.

```bash
os_api PUT /l07-attrs-v2 '{"settings": {"number_of_shards": 1, "number_of_replicas": 0, "index.mapping.total_fields.limit": 5},
  "mappings": {"dynamic": "strict", "properties": {"attrs": {"type": "flat_object"}}}}' | jq -c .acknowledged
os_api POST '/_reindex?refresh=true' '{"source": {"index": "l07-attrs"}, "dest": {"index": "l07-attrs-v2"}}' | jq -c '{created, failures}'
printf '속성 4개 → '; os_api PUT '/l07-attrs-v2/_doc/2?refresh=true' '{"attrs": {"color": "blue", "size": "L", "weight": "1kg", "origin": "kr"}}' | jq -c '{result}'
os_api GET /l07-attrs-v2/_mapping | jq -c '.["l07-attrs-v2"].mappings.properties'
```

예상 출력:

<!-- lab: expect -->
```text
true
{"created":1,"failures":[]}
속성 4개 → {"result":"created"}
{"attrs":{"type":"flat_object"}}
```

**검증:** 하위 키로 검색이 되는지 확인합니다.

```bash
printf 'attrs.color=blue → '; os_api POST /l07-attrs-v2/_search '{"query": {"term": {"attrs.color": "blue"}}, "_source": false}' | jq -c '[.hits.hits[]._id]'
printf 'attrs.origin=kr  → '; os_api POST /l07-attrs-v2/_search '{"query": {"term": {"attrs.origin": "kr"}}, "_source": false}' | jq -c '[.hits.hits[]._id]'
printf '전체 개수        → '; os_api GET /l07-attrs-v2/_count | jq .count
```

예상 출력:

<!-- lab: expect -->
```text
attrs.color=blue → ["2"]
attrs.origin=kr  → ["2"]
전체 개수        → 2
```

`flat_object`는 모든 하위 값을 문자열 키워드로 다루므로 숫자 범위 검색이나 집계·전문 검색에는 맞지 않습니다. 자주 쓰는 속성 몇 개만 명시 필드로 빼고 나머지를 `flat_object`에 담는 것이 일반적입니다.

### LAB 7-4. 훈련 D — 집계가 400으로 실패

**재현:** 매핑 없이 로그를 넣고 레벨별 개수를 집계합니다.

```bash
os_reset l07-logs
os_bulk '/l07-logs/_bulk?refresh=true' <<'EOF' | jq -c .errors
{"index": {}}
{"level": "ERROR", "msg": "payment timeout"}
{"index": {}}
{"level": "WARN", "msg": "slow query"}
{"index": {}}
{"level": "ERROR", "msg": "disk full"}
EOF
os_api POST /l07-logs/_search '{"size": 0, "aggs": {"by_level": {"terms": {"field": "level"}}}}' \
  | jq -c '{status, type: .error.type, cause: .error.caused_by.type}'
```

예상 출력:

<!-- lab: expect -->
```text
false
{"status":400,"type":"search_phase_execution_exception","cause":"illegal_argument_exception"}
```

**관측과 원인:**

```bash
os_api POST /l07-logs/_search '{"size": 0, "aggs": {"by_level": {"terms": {"field": "level"}}}}' | jq -r '.error.root_cause[0].reason' | cut -c1-110
os_api GET /l07-logs/_mapping | jq -c '.["l07-logs"].mappings.properties.level'
```

예상 출력:

<!-- lab: expect -->
```text
Text fields are not optimised for operations that require per-document field data like aggregations and sortin
{"type":"text","fields":{"keyword":{"type":"keyword","ignore_above":256}}}
```

동적 매핑이 `level`을 text(+keyword 다중 필드)로 만들었고, text에는 doc values가 없어 집계할 수 없습니다([01 강의](01-analysis-mapping.md)).

**조치와 검증:** 다중 필드 `level.keyword`로 집계합니다. `fielddata: true`로 text 집계를 켜는 방법도 있지만 힙을 크게 쓰므로 쓰지 않습니다.

```bash
os_api POST /l07-logs/_search '{"size": 0, "aggs": {"by_level": {"terms": {"field": "level.keyword"}}}}' \
  | jq -c '[.aggregations.by_level.buckets[] | {(.key): .doc_count}] | add'
```

예상 출력:

<!-- lab: expect -->
```text
{"ERROR":2,"WARN":1}
```

다음부터는 인덱스 템플릿에 `level`을 처음부터 keyword로 정해 두면 같은 장애가 나지 않습니다.

### 더 해 볼 훈련

| 훈련 | 문서 | 확인하는 것 |
| --- | --- | --- |
| 새로 고침·대량 요청 오류·쓰기 차단·복제본 미배치·깊은 페이지 | [단계형 사건 LAB](../labs/incidents.md) | `incident_lab.py`가 단계별(준비 → 관측 → 복구 → 검증)로 나눠 실행 |
| 지표 수집과 쿼리 비용 | [관측 LAB](../labs/observation.md) | 노드·인덱스 지표의 범위와 한계 |
| 3노드 복제본 자리 부족, 노드 이탈, 라우팅 편중 | [3→4노드 LAB](../labs/scaling-incidents.md) | 다중 노드 배치·과반·재배치 |
| 처리량 포화 | [벤치마크 LAB](../labs/benchmark.md) | 지연 시간과 서비스 시간이 갈라지는 지점 |

### 정리

```bash
os_reset l07-red l07-disk l07-disk-new l07-attrs l07-attrs-v2 l07-logs
os_api GET '/_cluster/settings?flat_settings=true' | jq -c .persistent
```

<!-- lab: expect -->
```text
{}
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 할당 재시도 기본 5회 | 계속 실패하는 배치를 무한 반복하지 않음 | 원인 수정 후 `POST /_cluster/reroute?retry_failed=true` |
| 디스크 모니터 주기 기본 30초(최소 10초) | 사용률 수집 비용 | 차단·해제가 즉시 반영되지 않음. 경보는 85%에서 |
| flood stage는 쓰기와 새 인덱스 생성을 함께 막음 | 디스크를 지키기 위한 자동 보호 | 공간 확보가 먼저. 차단만 수동 해제하면 다시 걸림 |
| 필드 수 한도 기본 1000 | 클러스터 상태와 힙 보호 | 임의 키는 `flat_object`·키-값 배열, 한도 상향은 마지막 수단 |
| text 필드 집계·정렬 불가 | doc values 없음 | keyword 다중 필드. `fielddata: true`는 힙 위험 |
| 이 LAB의 장애는 설정으로 흉내 낸 것 | 실제 디스크를 채우거나 노드를 지우지 않음 | 실제 장애에서는 디스크·노드 상태부터 확인 |
| 조치 전 증거 보존 | 조치하면 증상이 사라짐 | 오류 응답·`allocation/explain`·설정을 먼저 저장 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 503 `unavailable_shards_exception` | 기본 샤드 미배치(red) | `_cluster/allocation/explain` (`primary: true`) |
| 429 `cluster_block_exception` + flood-stage | 디스크 95% 초과 | `_cat/allocation?v`, 인덱스 `blocks` |
| 403 `index_create_block_exception` | `cluster.blocks.create_index` | `_cluster/settings`, 디스크 사용률 |
| 400 `Limit of total fields` | 매핑 폭발 | `_mapping` 필드 수, 동적 매핑 설정 |
| 400 `Text fields are not optimised` | text 필드 집계·정렬 | `_mapping`에서 keyword 다중 필드 확인 |
| 429 `es_rejected_execution_exception` | 스레드 풀 대기열 가득 | `_cat/thread_pool`([05](05-operations-snapshot.md)) |
| 429 `circuit_breaking_exception` | 힙 부족 | `_nodes/stats/breaker`([05](05-operations-snapshot.md)) |

## 확인 문제

1. 같은 429인데 원인이 디스크 flood stage인지 스레드 풀 거절인지 어떻게 구분하나요?
2. 훈련 A에서 `_cluster/health`가 red인데 다른 인덱스는 모두 정상입니다. 이 클러스터 전체가 장애인가요?
3. 훈련 B에서 차단을 수동으로 풀었는데 몇십 초 뒤 다시 걸렸습니다. 왜 그런가요?
4. 사용자가 보낸 임의의 JSON 속성을 검색 가능하게 저장해야 합니다. 필드 수 한도를 10000으로 올리는 것보다 나은 방법은 무엇인가요?

<details><summary>답 보기</summary>

1. 응답의 `error.type`과 사유를 봅니다. 디스크는 `cluster_block_exception`에 `flood-stage watermark`, 스레드 풀은 `es_rejected_execution_exception`에 대기열 정보가 나옵니다. 이어서 `_cat/allocation`과 `_cat/thread_pool`로 확인합니다.
2. 아닙니다. 클러스터 건강은 가장 나쁜 인덱스 상태를 따르므로 인덱스 하나가 red면 전체가 red로 보입니다. `_cluster/health?level=indices` 또는 `_cat/indices?health=red`로 범위를 좁힙니다.
3. 디스크 사용률이 여전히 flood stage 위라서 다음 모니터 주기에 다시 차단됐습니다. 공간을 먼저 확보해야 합니다.
4. 속성을 `flat_object` 필드 하나로 받거나, `[{"key": "color", "value": "red"}]` 같은 키-값 nested 배열로 모델링합니다. 자주 쓰는 속성만 명시 필드로 둡니다.

</details>

---

[← 06 벡터·하이브리드](06-vector-hybrid.md) · [학습 순서](../learning-path.md) · [평가·완료 확인 →](../assessment.md)

다음 강의는 [검색 결과 열두 건과 입력 오류 한 건을 어떻게 구별할까?](08-routing-and-ingest.md)입니다.
