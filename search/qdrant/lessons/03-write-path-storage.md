# 03. 쓰기 경로·저장 구조 딥다이브 — WAL·세그먼트·옵티마이저

[← 02 페이로드·필터](02-payload-filter.md) · [학습 순서](../learning-path.md) · [다음: 04 HNSW·양자화 →](04-hnsw-quantization.md)

[용어 사전](../glossary.md) · [공식 문서: Storage](https://qdrant.tech/documentation/manage-data/storage/) · [Optimizer](https://qdrant.tech/documentation/ops-optimization/optimizer/) · [Points](https://qdrant.tech/documentation/manage-data/points/)

쓰기 요청에 응답이 왔다고 해서 검색 인덱스까지 완성된 것은 아닙니다. Qdrant는 변경 내용을 먼저 **WAL**에 기록하고 데이터를 저장하는 세그먼트에 적용합니다. 이후 작은 세그먼트를 합치고 인덱스를 만드는 과정을 추적합니다.

이 강의를 마치면:

- `wait=false`(`acknowledged`)와 `wait=true`(`completed`)의 차이를 응답으로 확인합니다.
- `insert_only`·`update_only`·`update_filter`로 덮어쓰기를 막는 조건부 쓰기를 실행합니다.
- 컨테이너 안 저장 디렉터리에서 WAL·세그먼트·설정 파일을 찾습니다.
- 프로세스를 강제 종료한 뒤 WAL 재생으로 포인트가 그대로 돌아오는 것과 컬렉션 상태(`grey`→`yellow`→`green`)를 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| upsert | 있으면 고치고 없으면 넣기 | 같은 ID가 있으면 통째로 교체, 없으면 추가. `PUT /points` |
| WAL(Write-Ahead Log) | 일단 장부에 적기 | 변경을 저장하기 전에 샤드별로 남기는 기록. 재시작할 때 이 기록을 읽어 미처 적용하지 못한 작업을 다시 실행합니다. |
| operation_id | 장부 줄 번호 | WAL에 기록된 작업 순번. 응답에 들어 있음 |
| `wait` | 끝날 때까지 기다리기 | `true`면 세그먼트 적용 후 `completed`, `false`면 WAL 기록 후 바로 `acknowledged` |
| 세그먼트(segment) | 서랍 | 포인트를 실제로 담는 파일 묶음. 변경 가능(appendable)한 것과 인덱스가 다 만들어진 읽기 전용이 있음 |
| 옵티마이저(optimizer) | 서랍 정리 담당 | 뒤에서 세그먼트를 합치고(merge), 삭제 표시를 치우고(vacuum), 인덱스를 만듦(indexing) |
| `indexing_threshold` | 이 크기부터 인덱스 | 세그먼트가 이 크기(KB, 기본 10,000)를 넘으면 HNSW를 만듦 |
| flush | 메모리 → 디스크 | 세그먼트 변경을 주기적으로(기본 5초) 디스크 파일에 확정 |
| 컬렉션 상태(status) | 신호등 | `green` 할 일 없음 · `yellow` 최적화 중 · `grey` 최적화 대기(재시작 후) · `red` 오류 |
| 조건부 쓰기 | 바뀌지 않았을 때만 고치기 | `update_mode`(`insert_only`/`update_only`)와 `update_filter`(페이로드 조건)로 덮어쓰기 제한 |

## 2. 구조

### 2-1. 물리 구조

**그림 3-1. 물리 구조: 컬렉션 하나의 저장 디렉터리**

```mermaid
flowchart TB
    subgraph CT["컨테이너 qdrant"]
        P["qdrant 프로세스<br/>업데이트 작업자 · 옵티마이저 스레드"]
        subgraph COL["/qdrant/storage/collections/C"]
            CJ[("config.json<br/>컬렉션 설정")]
            subgraph SH["0 (샤드 번호)"]
                WAL[("wal/<br/>open-1 · open-2 · first-index")]
                SC[("shard_config.json<br/>replica_state.json")]
                subgraph SEGS["segments/"]
                    S1[("UUID-a<br/>인덱스된 세그먼트<br/>vector_index · id_tracker")]
                    S2[("UUID-b<br/>변경 가능한 세그먼트")]
                end
            end
        end
    end
    P -->|"① 작업 기록"| WAL
    P -->|"② 적용"| S2
    P -.->|"③ 합치기·인덱스(백그라운드)"| S1
    P -->|"시작 시 읽기"| CJ
    P -->|"시작 시 읽기"| SC
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class P proc
    class CJ,WAL,SC,S1,S2 store
```

| 구성 요소 | 하는 일 |
| --- | --- |
| `wal/` | 32MB(`wal_capacity_mb`) 단위 파일에 작업을 순서대로 기록. 세그먼트에 확정된 앞부분은 잘라냄 |
| `segments/<UUID>/` | 세그먼트 하나. `segment.json`, 벡터·페이로드 저장, 인덱스된 세그먼트에는 `vector_index`·`id_tracker.*` |
| `config.json` | 컬렉션 생성 때의 설정(벡터·HNSW·옵티마이저) |
| `replica_state.json` | 이 노드가 가진 샤드 복제본 상태(분산 모드에서 의미, 07강) |
| 옵티마이저 스레드 | 쓰기와 별도로 돌며 새 세그먼트를 만들어 교체. 교체 동안에도 검색은 계속됨 |

### 2-2. 논리 구조

**그림 3-2. 논리 구조: 쓰기 작업에서 세그먼트까지**

```mermaid
flowchart LR
    OP["업데이트 작업<br/>upsert · delete · set_payload"] -->|"순번 부여"| WL["WAL 항목<br/>operation_id"]
    WL -->|"적용"| AP["변경 가능한 세그먼트"]
    AP -->|"크기 초과·삭제 비율 초과"| OPT["옵티마이저 계획<br/>merge · vacuum · indexing"]
    OPT -->|"새로 만듦"| IX["인덱스된 세그먼트<br/>HNSW · 압축"]
    IX -->|"검색 대상"| QRY["쿼리"]
    AP -->|"검색 대상"| QRY
```

- 쿼리는 **변경 가능한 세그먼트와 인덱스된 세그먼트 모두**를 봅니다. 그래서 인덱스가 다 만들어지기 전에도 쓴 데이터는 검색됩니다.
- 같은 ID를 다시 upsert하면 이전 버전은 삭제 표시가 되고 새 버전이 변경 가능한 세그먼트에 들어갑니다. 삭제 표시가 많아지면 vacuum이 정리합니다.

## 3. 동작 흐름

### 3-1. wait=false와 wait=true

**그림 3-3. 동작 흐름: 쓰기 응답 시점**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant U as 업데이트 작업자
    participant W as WAL
    participant G as 변경 가능한 세그먼트
    participant O as 옵티마이저
    C->>U: upsert?wait=false
    U->>W: 작업 기록 (operation_id=N)
    U-->>C: acknowledged
    U->>G: 나중에 적용
    C->>U: upsert?wait=true
    U->>W: 작업 기록 (N+1)
    U->>G: 적용
    U-->>C: completed
    Note over O: 세그먼트가 indexing_threshold를 넘으면
    O->>G: 읽어서 새 세그먼트에 HNSW 생성
    O->>O: 새 세그먼트로 교체, 옛 세그먼트 삭제
```

1. `acknowledged`는 "WAL에 적었다"까지입니다. 바로 다음 검색에 안 보일 수 있습니다.
2. `completed`는 세그먼트 적용까지 끝났다는 뜻입니다. 이것도 **HNSW 인덱스 완료**나 **복제본 전체 반영**(07강)을 뜻하지는 않습니다.
3. 옵티마이저는 쓰기 응답과 상관없이 돕니다. 진행 중이면 컬렉션 상태가 `yellow`입니다.

### 3-2. 컬렉션 상태 변화

**그림 3-4. 상태 변화: 컬렉션 status**

```mermaid
stateDiagram-v2
    state "green: 할 일 없음" as GREEN
    state "yellow: 최적화 중" as YELLOW
    state "grey: 최적화 대기" as GREY
    state "red: 최적화 실패" as RED
    [*] --> GREEN: 컬렉션 생성
    GREEN --> YELLOW: 쓰기로 세그먼트가 기준 초과
    YELLOW --> GREEN: 합치기·인덱스 완료
    GREEN --> GREY: 재시작(밀린 최적화 있음)
    YELLOW --> GREY: 재시작
    GREY --> YELLOW: 다음 업데이트 또는 설정 변경
    YELLOW --> RED: 디스크 부족 등 오류
    RED --> YELLOW: 원인 제거 후 재시작
```

재시작 직후 `grey`는 "할 일은 있지만 아직 시작하지 않았다"입니다. Qdrant는 재시작 때 옵티마이저를 바로 돌리지 않고 다음 업데이트를 기다립니다. LAB 3-5에서 컬렉션 설정 변경(`PATCH`)으로 다시 깨웁니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 요청 |
| --- | --- |
| 넣기·교체 | `PUT /collections/C/points?wait=true` |
| 새 ID만 넣기 | 본문에 `"update_mode":"insert_only"` |
| 있는 ID만 고치기 | `"update_mode":"update_only"` |
| 조건이 맞을 때만 고치기 | `"update_filter":{"must":[{"key":"rev","range":{"lt":3}}]}` |
| 벡터만 바꾸기 | `PUT /collections/C/points/vectors` |
| 페이로드 합치기·덮기·키 삭제 | `POST`·`PUT /collections/C/points/payload`, `POST .../payload/delete` |
| 삭제 | `POST /collections/C/points/delete` (`points` 또는 `filter`) |
| 여러 작업 한 번에 | `POST /collections/C/points/batch` |
| 쓰기 순서 보장(분산) | `?ordering=weak`(기본)·`medium`·`strong` (07강) |
| 옵티마이저 설정 | `PATCH /collections/C` `{"optimizers_config":{...}}` |
| 상태 보기 | `GET /collections/C` → `status`, `optimizer_status`, `segments_count`, `indexed_vectors_count` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　포인트를 쓰고 읽는 시점 → 저장된 ID와 세그먼트 상태

1. **Skydive에 요청** “이 실습에서 ‘포인트를 쓰고 읽는 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 3-1. wait=false와 wait=true’입니다.
3. **결과 확인** **저장된 ID와 세그먼트 상태**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** wait=true로 completed를 받았습니다. 이 포인트가 HNSW 그래프에 들어갔다고 말할 수 있습니까?

실행기 계획 · 출력 대조 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

서버가 떠 있는 터미널에서 진행합니다(처음이면 `source search/qdrant/labs/env.sh && lab_up`). LAB 3-5는 컨테이너를 강제 종료했다가 다시 띄웁니다. 다른 실습이 같은 서버를 쓰고 있지 않을 때 실행합니다.

### LAB 3-1. wait=false와 wait=true

```bash
C=$(qd_new)
qd PUT "/collections/$C" '{"vectors":{"size":2,"distance":"Dot"}}' > /dev/null
qd PUT "/collections/$C/points?wait=false" '{"points":[{"id":1,"vector":[1,0],"payload":{"rev":1}}]}'
qd PUT "/collections/$C/points?wait=true" '{"points":[{"id":2,"vector":[0,1],"payload":{"rev":1}}]}'
qd PUT "/collections/$C/points?wait=true&ordering=strong" '{"points":[{"id":3,"vector":[1,1],"payload":{"rev":1}}]}'
qd POST "/collections/$C/points/count" '{"exact":true}' | jq -c .result
```

예상 출력:

<!-- lab: expect -->
```text
{"result":{"operation_id":1,"status":"acknowledged"},"status":"ok"}
{"result":{"operation_id":2,"status":"completed"},"status":"ok"}
{"result":{"operation_id":3,"status":"completed"},"status":"ok"}
{"count":3}
```

- `operation_id`가 1, 2, 3으로 늘어납니다. WAL의 줄 번호입니다.
- 첫 요청만 `acknowledged`입니다. 이 LAB처럼 작은 쓰기는 바로 적용되지만, 큰 배치를 `wait=false`로 연달아 보내면 응답과 적용 사이에 시간이 벌어집니다(LAB 3-5).
- 단일 노드에서 `ordering=strong`은 받아들여지지만 차이가 없습니다. 의미는 07강의 분산 모드에서 생깁니다.

### LAB 3-2. 조건부 쓰기 — 오래된 쓰기가 최신 값을 덮지 않게

같은 ID에 upsert를 두 번 보내면 나중 것이 이깁니다. 네트워크에서 순서가 뒤바뀌면 **오래된 값이 최신 값을 덮을 수** 있습니다. 페이로드에 `rev`를 두고 "저장된 rev가 더 작을 때만" 쓰도록 막습니다.

```bash
echo '--- insert_only: 이미 있는 ID 1은 그대로'
qd PUT "/collections/$C/points?wait=true" '{"points":[{"id":1,"vector":[1,0],"payload":{"rev":9}}],"update_mode":"insert_only"}' | jq -r .result.status
qd POST "/collections/$C/points" '{"ids":[1],"with_payload":true}' | jq -c '.result[0].payload'
echo '--- update_only: 없는 ID 7은 만들지 않음'
qd PUT "/collections/$C/points?wait=true" '{"points":[{"id":7,"vector":[1,0]}],"update_mode":"update_only"}' | jq -r .result.status
qd POST "/collections/$C/points/count" '{"exact":true}' | jq -c .result
echo '--- update_filter: rev 3 쓰기(저장된 rev 1 < 3) → 적용'
qd PUT "/collections/$C/points?wait=true" '{"points":[{"id":1,"vector":[1,0],"payload":{"rev":3}}],
  "update_filter":{"must":[{"key":"rev","range":{"lt":3}}]}}' | jq -r .result.status
echo '--- 늦게 도착한 rev 2 쓰기(저장된 rev 3 < 2 아님) → 무시'
qd PUT "/collections/$C/points?wait=true" '{"points":[{"id":1,"vector":[1,0],"payload":{"rev":2}}],
  "update_filter":{"must":[{"key":"rev","range":{"lt":2}}]}}' | jq -r .result.status
qd POST "/collections/$C/points" '{"ids":[1],"with_payload":true}' | jq -c '.result[0].payload'
```

예상 출력:

<!-- lab: expect -->
```text
--- insert_only: 이미 있는 ID 1은 그대로
completed
{"rev":1}
--- update_only: 없는 ID 7은 만들지 않음
completed
{"count":3}
--- update_filter: rev 3 쓰기(저장된 rev 1 < 3) → 적용
completed
--- 늦게 도착한 rev 2 쓰기(저장된 rev 3 < 2 아님) → 무시
completed
{"rev":3}
```

읽는 법:

- 조건에 걸려 아무것도 바꾸지 않은 요청도 응답은 `completed`입니다. **오류가 아닙니다.** 적용됐는지는 다시 읽어서 확인합니다.
- 마지막 값은 rev 3입니다. 늦게 온 rev 2가 덮지 못했습니다. `update_filter`는 기존 포인트에만 적용되는 조건이고, 없는 ID는 그냥 들어갑니다.
- 재시도 때 같은 ID·같은 rev를 다시 보내면 결과가 같습니다(멱등). 재시도마다 새 ID를 만들면 같은 문서가 두 번 들어갑니다.

### LAB 3-3. 페이로드만 고치기와 삭제

```bash
qd POST "/collections/$C/points/payload?wait=true" '{"points":[2],"payload":{"tag":"x"}}' | jq -r .result.status
qd PUT "/collections/$C/points/payload?wait=true" '{"points":[3],"payload":{"tag":"y"}}' | jq -r .result.status
qd POST "/collections/$C/points" '{"ids":[2,3],"with_payload":true}' | jq -cS '[.result[] | {id, payload}]'
qd POST "/collections/$C/points/delete?wait=true" '{"filter":{"must":[{"key":"tag","match":{"value":"y"}}]}}' | jq -r .result.status
qd POST "/collections/$C/points/count" '{"exact":true}' | jq -c .result
```

예상 출력:

<!-- lab: expect -->
```text
completed
completed
[{"id":2,"payload":{"rev":1,"tag":"x"}},{"id":3,"payload":{"tag":"y"}}]
completed
{"count":2}
```

- `POST .../payload`는 **합치기**(포인트 2는 rev가 남고 tag가 붙음), `PUT .../payload`는 **덮어쓰기**(포인트 3은 rev가 사라짐)입니다.
- 필터로 지울 수 있습니다. 조건을 잘못 쓰면 한 번에 많이 지워지므로 먼저 같은 필터로 `count`를 봅니다.

### LAB 3-4. 저장 디렉터리 열어 보기

```bash
qdx "cd /qdrant/storage/collections/$C && ls && echo '--- 0/' && ls 0 && echo '--- 0/wal' && ls 0/wal \
  && echo '--- 세그먼트 수' && ls 0/segments | wc -l"
qdx "cat /qdrant/storage/collections/$C/config.json" | jq -c '{params: .params.vectors, wal: .wal_config, opt: .optimizer_config.indexing_threshold}'
```

예상 출력:

<!-- lab: expect -->
```text
0
config.json
shard_key_mapping.json
version.info
--- 0/
replica_state.json
segments
shard_config.json
wal
--- 0/wal
open-1
open-2
--- 세그먼트 수
2
{"params":{"size":2,"distance":"Dot"},"wal":{"wal_capacity_mb":32,"wal_segments_ahead":0,"wal_retain_closed":1},"opt":10000}
```

그림 3-1과 맞춰 봅니다. 세그먼트 2개는 00강에서 본 것처럼 CPU 수(2)만큼 미리 만든 변경 가능한 세그먼트입니다. `indexing_threshold`가 `null`이면 노드 설정 기본값(10,000KB)을 씁니다.

### LAB 3-5. 강제 종료 뒤 WAL 재생

64차원 벡터 2만 개를 `wait=false`로 연달아 넣고, 옵티마이저가 일하는 중에 컨테이너를 `SIGKILL`로 죽입니다. 다시 띄워 포인트 수와 컬렉션 상태를 봅니다. `indexing_threshold: 100`(KB)으로 낮춰 작은 데이터에서도 인덱스를 만들게 하고, `m: 32`·`ef_construct: 400`으로 인덱스 생성을 일부러 느리게(이 환경에서 약 8초) 만들어 적재 직후에는 아직 최적화가 끝나지 않게 합니다.

```bash
W=$(qd_new wal)
qd PUT "/collections/$W" '{"vectors":{"size":64,"distance":"Euclid"},"hnsw_config":{"m":32,"ef_construct":400},
  "optimizers_config":{"indexing_threshold":100}}' > /dev/null
python3 search/qdrant/labs/qd_index.py load "$W" --no-wait
$QDC kill qdrant > /dev/null 2>&1
$QDC start qdrant > /dev/null 2>&1
_qd_wait "$QD" 60 && echo '재시작 완료'
qd POST "/collections/$W/points/count" '{"exact":true}' | jq -c .result
$QDC logs qdrant 2>&1 | grep "Recover.*$W" | tail -2 | sed 's/^.*INFO //'
qd GET "/collections/$W" | jq -r '.result.status'
```

예상 출력:

<!-- lab: expect -->
```text
적재 20000개 dim=64 요청 20번, 마지막 응답 status=acknowledged
재시작 완료
{"count":20000}
collection::shards::local_shard: Recovering shard ./storage/collections/efl_qdrant_74c8b195b357360f06a1dab0c4e688a3_wal/0: 0/21 (0%)
collection::shards::local_shard: Recovered collection efl_qdrant_74c8b195b357360f06a1dab0c4e688a3_wal: 21/21 (100%)
grey
```

읽는 법:

- 응답 20번이 모두 `acknowledged`였지만 강제 종료 뒤에도 2만 개가 그대로입니다. WAL에 적힌 작업을 재시작 때 다시 실행했기 때문입니다.
- 로그의 `0/21 → 21/21`은 WAL 재생 진행률입니다. 업서트 요청 20번이 재시작 때 다시 실행됐습니다.
- 상태는 `grey`입니다. 그림 3-4처럼 밀린 최적화가 있지만 아직 시작하지 않았습니다.

설정을 건드려 옵티마이저를 깨우고 끝날 때까지 기다립니다.

```bash
qd PATCH "/collections/$W" '{"optimizers_config":{}}' | jq -c .result
python3 search/qdrant/labs/qd_index.py wait "$W"
qd GET "/collections/$W" | jq -c '.result | {status, optimizer_status, points_count, indexed_vectors_count}'
```

예상 출력:

<!-- lab: expect -->
```text
true
status=green points=20000 indexed=20000
{"status":"green","optimizer_status":"ok","points_count":20000,"indexed_vectors_count":20000}
```

`indexed_vectors_count`가 2만이 되면 모든 벡터가 HNSW 그래프에 들어간 것입니다. 이 숫자는 04강에서 "인덱스가 실제로 만들어졌나"를 판단하는 첫 증거입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| `acknowledged`는 적용 완료가 아님 | WAL 기록 직후 응답 | 바로 읽어야 하면 `wait=true`. 대량 적재는 `wait=false`로 보내고 마지막에 상태 확인 |
| `completed`도 인덱스 완료가 아님 | 인덱스는 옵티마이저가 뒤에서 만듦 | `status: green`과 `indexed_vectors_count`로 판단 |
| upsert는 마지막 도착이 이김 | 같은 ID는 통째로 교체 | `update_filter`로 버전 비교, 재시도는 같은 ID·같은 값 |
| 조건에 걸려 무시돼도 `completed` | 조건 불일치는 오류가 아님 | 적용 여부는 다시 읽어 확인 |
| 프로세스 강제 종료 ≠ 전원 손실 | WAL 파일은 OS 페이지 캐시에 남아 있어 프로세스만 죽으면 살아남음. 전원이 꺼지면 아직 디스크에 안 내려간 부분은 보장 없음 | 내구성 요구가 크면 복제본(07강)·스냅샷(06강)·디스크 설정을 함께 |
| 재시작 후 `grey`는 저절로 풀리지 않음 | 다음 업데이트 때 옵티마이저가 시작 | 쓰기가 없는 컬렉션이면 `PATCH`로 깨움 |
| 세그먼트가 많으면 검색이 느려짐 | 세그먼트마다 따로 검색 후 병합 | 옵티마이저가 끝나기를 기다리거나 `default_segment_number` 조정 |
| 대량 삭제는 공간을 바로 돌려주지 않음 | 삭제 표시 후 vacuum(`deleted_threshold` 기본 0.2)에서 정리 | `points_count`와 디스크 사용량을 따로 봄 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 방금 쓴 포인트가 검색에 없음 | `wait=false`라 아직 적용 전 | 같은 요청을 `wait=true`로, 또는 `count` 재확인 |
| 컬렉션이 계속 `yellow` | 큰 적재 직후 인덱스 생성 중, CPU 부족 | `GET /collections/C`의 `indexed_vectors_count` 변화, `$QDC stats --no-stream` |
| 재시작 후 계속 `grey` | 업데이트가 없어 최적화가 시작되지 않음 | `PATCH /collections/C '{"optimizers_config":{}}'` |
| `red` 상태 | 디스크 부족·권한 오류로 최적화 실패 | `$QDC logs --tail 100 qdrant`, `df -h` |
| 재시작이 오래 걸림 | WAL 재생할 작업이 많음 | 로그의 `Recovering shard ... N/M` 진행률 |
| 같은 문서가 두 번 검색됨 | 재시도 때 새 ID 생성 | ID를 문서 키에서 결정적으로 만듦(UUID v5 등) |

## 확인 문제

1. `wait=true`로 `completed`를 받았습니다. 이 포인트가 HNSW 그래프에 들어갔다고 말할 수 있습니까?

<details><summary>답</summary>

아니요. `completed`는 세그먼트 적용까지입니다. HNSW는 옵티마이저가 뒤에서 만들며, `status: green`과 `indexed_vectors_count`로 확인합니다.

</details>

2. LAB 3-5에서 응답이 모두 `acknowledged`였는데 강제 종료 뒤에도 데이터가 남은 이유는?

<details><summary>답</summary>

응답 전에 WAL에 기록됐고, 재시작 때 WAL을 재생해 세그먼트에 다시 적용했기 때문입니다.

</details>

3. 늦게 도착한 오래된 쓰기가 최신 값을 덮지 못하게 하려면 어떻게 합니까?

<details><summary>답</summary>

페이로드에 버전(rev)을 두고 `update_filter`로 "저장된 rev가 보내는 rev보다 작을 때만" 쓰게 합니다. 조건에 걸리면 무시되고 응답은 `completed`라 다시 읽어 확인합니다.

</details>

4. 재시작 후 컬렉션이 `grey`입니다. 장애입니까?

<details><summary>답</summary>

아닙니다. 밀린 최적화가 아직 시작되지 않은 상태입니다. 다음 업데이트나 설정 변경 때 시작되어 `yellow`를 거쳐 `green`이 됩니다. 검색은 그동안에도 됩니다.

</details>
