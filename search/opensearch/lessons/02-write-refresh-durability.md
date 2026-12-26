# 02. 쓰기·새로 고침·내구성 딥다이브 — 성공 응답, 검색 가시성, 디스크 안전은 다른 시점이다

[← 01 분석기·매핑](01-analysis-mapping.md) · [학습 순서](../learning-path.md) · [다음: 03 쿼리·점수·페이지 →](03-query-scoring.md)

[용어 사전](../glossary.md) · [공식 문서: Refresh](https://docs.opensearch.org/latest/api-reference/index-apis/refresh/) · [Translog 설정](https://docs.opensearch.org/latest/install-and-configure/configuring-opensearch/index-settings/) · [Bulk API](https://docs.opensearch.org/latest/api-reference/document-apis/bulk/)

문서를 저장했는데 곧바로 검색하면 보이지 않을 수 있습니다. 새로 쓴 문서가 검색에 보이려면 **새로 고침**이 필요합니다. 쓰기 성공 응답, 검색 결과에 등장하는 순간, 변경이 디스크에 확정되는 시점을 구분합니다.

이 강의를 마치면:

- 자동 새로 고침을 끄고 GET과 검색의 결과 차이를 재현합니다.
- 트랜스로그 통계로 플러시 전후 무엇이 바뀌는지 봅니다.
- 문서 수정·삭제가 세그먼트에 "삭제 표시"로 남고 병합 때 사라지는 것을 확인합니다.
- `_seq_no`·`_primary_term`으로 동시 수정 충돌(409)을 재현합니다.
- 대량 요청의 항목별 실패를 응답에서 골라냅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 인덱싱 버퍼(indexing buffer) | 접수대 바구니 | 아직 세그먼트가 아닌 메모리 속 새 문서. 노드 힙의 10%까지 |
| 트랜스로그(translog) | 접수 대장 | 샤드마다 쓰기 요청을 순서대로 남기는 기록. 서버를 다시 시작할 때 아직 반영하지 못한 변경을 복구하는 데 씁니다. |
| 새로 고침(refresh) | 바구니를 서가에 꽂기 | 버퍼를 새 세그먼트로 열어 검색에 보이게 함. `refresh_interval` 기본 1초 |
| 플러시(flush) | 서가 목록을 확정 | Lucene 커밋으로 세그먼트를 fsync하고 트랜스로그를 새로 시작 |
| 병합(merge) | 작은 책자 합치기 | 작은 세그먼트를 큰 것으로 합치며 삭제 표시된 문서를 실제로 지움 |
| 소프트 삭제(soft deletes) | 지운 줄을 바로 버리지 않고 보관 | 옛 버전을 기록 보존 기간 동안 남겨 복제본 복구에 씀 |
| 실시간 GET | 접수 대장까지 확인 | `_doc/ID` 조회는 새로 고침 전 문서도 읽음 |
| `_seq_no`·`_primary_term` | 접수 번호·담당자 교대 번호 | 샤드 안 작업 순서 번호와 기본 샤드가 바뀔 때마다 오르는 번호 |
| 낙관적 동시성 제어(OCC) | "내가 본 번호 그대로면 고쳐 줘" | `if_seq_no`·`if_primary_term`이 다르면 409로 거절 |
| 대량 요청(`_bulk`) | 여러 장 한 번에 접수 | 여러 쓰기를 한 HTTP 요청으로. 항목마다 따로 성공·실패 |
| `durability` | 대장을 언제 fsync하나 | `request`(기본): 응답 전에 fsync / `async`: 5초마다 fsync |

## 2. 구조

**그림 2-1. 물리 구조: 샤드 하나의 쓰기 경로가 닿는 메모리와 디스크**

```mermaid
flowchart TB
    CLI["클라이언트"]
    subgraph NODE["노드 JVM (힙 512MB)"]
        BUF["인덱싱 버퍼<br/>(힙 10%까지)"]
        RD["검색기 (reader)<br/>열린 세그먼트만 봄"]
        PC["OS 페이지 캐시<br/>새 세그먼트 파일"]
    end
    subgraph DISK["data 볼륨 · indices/UUID/0/"]
        TL[("translog/<br/>translog-N.tlog · .ckp")]
        SEG[("index/<br/>세그먼트 파일 _0 · _1 ...")]
        CMT[("index/segments_N<br/>마지막 커밋 목록")]
    end
    CLI -->|"PUT 문서"| BUF
    BUF -->|"쓰기마다 append + fsync"| TL
    BUF -.->|"새로 고침: 새 세그먼트"| PC
    PC -->|"검색기에 추가"| RD
    PC -.->|"플러시: fsync"| SEG
    SEG -->|"커밋 기록"| CMT
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class BUF,RD,PC proc
    class TL,SEG,CMT store
    class CLI ext
```

**그림 2-2. 논리 구조: 문서 한 건이 남기는 기록**

```mermaid
flowchart LR
    REQ["쓰기 요청<br/>PUT _doc/1"] -->|"번호 부여"| OP["작업<br/>_seq_no · _primary_term · _version"]
    OP -->|"기록"| TLOG[("트랜스로그 항목")]
    OP -->|"추가"| BUF["버퍼 문서"]
    BUF -->|"새로 고침"| SEG[("세그먼트<br/>live 문서")]
    SEG -->|"수정·삭제 시"| DEL["삭제 표시<br/>.liv 비트"]
    DEL -->|"보존 기간 뒤 병합"| GONE["공간 회수"]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class TLOG,SEG store
```

| 구성 요소 | 하는 일 | 관련 설정 |
| --- | --- | --- |
| 인덱싱 버퍼 | 새 문서를 모아 두었다가 새로 고침 때 세그먼트로 | `indices.memory.index_buffer_size` 기본 10% |
| 트랜스로그 | 응답 전에 작업을 디스크에 남김. 장애 후 마지막 커밋 이후 작업을 재생 | `index.translog.durability`, `flush_threshold_size` 기본 512MB |
| 새로 고침 | 새 세그먼트를 검색기에 연결 | `index.refresh_interval` 기본 1s, `-1`이면 끔 |
| 플러시 | Lucene 커밋(세그먼트 fsync + `segments_N`) 후 트랜스로그 정리 | 트랜스로그가 512MB를 넘거나 유휴 시 자동 |
| 병합 | 세그먼트 수를 줄이고 삭제 문서 공간 회수 | 병합 정책(tiered), `_forcemerge` |
| 버전 번호 | 같은 문서 덮어쓰기 순서와 충돌 판단 | `if_seq_no`·`if_primary_term`, `version_type=external` |

**새로 고침과 내구성은 무관합니다.** 새로 고침된 세그먼트는 아직 OS 페이지 캐시에만 있을 수 있고, 그래도 안전한 이유는 트랜스로그가 이미 fsync됐기 때문입니다. 반대로 검색에 안 보이는 문서도 트랜스로그에 있으면 재시작 뒤 살아납니다.

## 3. 동작 흐름

### 3-1. 쓰기 한 건의 시점들

**그림 2-3a. 동작 흐름: 문서 저장과 쓰기 응답**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant P as 기본 샤드
    participant T as 트랜스로그
    C->>P: PUT /l02-orders/_doc/o1
    P->>P: _seq_no 부여, 버퍼에 추가
    P->>T: append + fsync (durability=request)
    P-->>C: 201 created, _seq_no=0
```

쓰기가 성공했습니다. 같은 문서를 ID로 읽을 때와 검색할 때를 비교합니다.

**그림 2-3b. 동작 흐름: 새로 고침 전후의 조회 결과**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant P as 기본 샤드
    participant L as Lucene (세그먼트)
    C->>P: GET _doc/o1
    P-->>C: found (버퍼·트랜스로그에서 실시간 조회)
    C->>P: _search
    P-->>C: 0건 (새 세그먼트가 아직 안 열림)
    Note over P,L: 새로 고침
    P->>L: 버퍼 → 세그먼트 열기
    C->>P: _search
    P-->>C: 1건
```

검색으로 찾을 수 있게 된 뒤에도 디스크에 커밋하는 작업은 별도로 진행됩니다.

**그림 2-3c. 동작 흐름: 플러시와 트랜스로그 정리**

```mermaid
sequenceDiagram
    autonumber
    participant P as 기본 샤드
    participant T as 트랜스로그
    participant L as Lucene (세그먼트)
    Note over P,T: 플러시
    L->>L: fsync + segments_N 기록
    P->>T: 새 세대 시작, 옛 기록 정리
```

### 3-2. 문서의 상태

**그림 2-4. 상태 변화: 문서 한 건이 거치는 상태**

```mermaid
stateDiagram-v2
    state "버퍼·트랜스로그만 (GET만 보임)" as BUFFERED
    state "검색 가능 (커밋 전)" as SEARCHABLE
    state "커밋됨 (트랜스로그 정리 가능)" as COMMITTED
    state "삭제 표시 (공간 남음)" as MARKED
    [*] --> BUFFERED: 쓰기 성공 응답
    BUFFERED --> SEARCHABLE: 새로 고침
    BUFFERED --> COMMITTED: 플러시 (새로 고침 포함)
    SEARCHABLE --> COMMITTED: 플러시
    COMMITTED --> MARKED: 같은 ID 수정·삭제
    SEARCHABLE --> MARKED: 같은 ID 수정·삭제
    MARKED --> [*]: 보존 기간 뒤 병합으로 회수
```

수정은 "옛 문서에 삭제 표시 + 새 문서 추가"입니다. 세그먼트가 불변이기 때문입니다.

### 3-3. 동시 수정과 대량 요청

- 두 클라이언트가 같은 문서를 `_seq_no=5`로 읽고 둘 다 고치려 하면, 먼저 쓴 쪽이 `_seq_no=6`을 만들고 나중 쪽은 `if_seq_no=5` 조건이 깨져 **409 `version_conflict_engine_exception`**을 받습니다. 409를 받았다면 다시 읽고 업무 규칙으로 다시 판단합니다(무조건 덮어쓰기 재시도 금지).
- 대량 요청은 **트랜잭션이 아닙니다.** HTTP 200과 `errors: true`가 함께 올 수 있고, `items[]`의 각 `status`를 봐야 합니다. 일부 실패는 다시 보내도 되는 것(429·503)과 고쳐야 하는 것(400 매핑 오류, 409 충돌)으로 나눕니다.

## 4. 기능 한눈에

| 하고 싶은 것 | API·설정 |
| --- | --- |
| 지금 바로 검색되게 | `POST /인덱스/_refresh` |
| 이 요청이 보일 때까지 기다리기 | 쓰기 요청에 `?refresh=wait_for` |
| 대량 적재 중 새로 고침 끄기 | `PUT /인덱스/_settings {"index.refresh_interval": "-1"}` (끝나면 되돌림) |
| 강제 커밋 | `POST /인덱스/_flush` |
| 세그먼트 합치기 | `POST /인덱스/_forcemerge?max_num_segments=1` (더 쓰지 않는 인덱스에만) |
| 트랜스로그·새로 고침·병합 통계 | `GET /인덱스/_stats/translog,refresh,flush,merge` |
| 조건부 수정 | `PUT /인덱스/_doc/ID?if_seq_no=N&if_primary_term=M` |
| 없을 때만 생성 | `PUT /인덱스/_create/ID` 또는 대량 요청의 `create` |
| 여러 쓰기 한 번에 | `POST /_bulk` 후 `items[].*.status` 검사 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　문서 쓰기와 새로 고침 순서 → ID 조회와 검색에서의 가시성

1. **Skydive에 요청** “이 실습에서 ‘문서 쓰기와 새로 고침 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 2-1. 자동 새로 고침을 끄고 GET과 검색 비교’입니다.
3. **결과 확인** **ID 조회와 검색에서의 가시성**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** "새로 고침 후 검색되니 이제 디스크에도 안전하다"는 말이 틀린 이유는 무엇인가요? 실제로 안전을 보장하는 것은 무엇인가요?

실행기 계획 · 출력 대조 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-search.md#lab-0-1-단일-노드-띄우기)처럼 `env.sh`를 불러온 터미널에서 진행합니다.

### LAB 2-1. 자동 새로 고침을 끄고 GET과 검색 비교

```bash
os_reset l02-orders
os_api PUT /l02-orders '{"settings": {"number_of_shards": 1, "number_of_replicas": 0, "refresh_interval": "-1"},
  "mappings": {"properties": {"item": {"type": "keyword"}, "qty": {"type": "integer"}}}}' | jq -c .acknowledged
os_api PUT /l02-orders/_doc/o1 '{"item": "apple", "qty": 1}' | jq -c '{result, _seq_no, _primary_term, _version}'
printf 'GET    → '; os_api GET /l02-orders/_doc/o1 | jq -c '{found, _source}'
printf 'search → '; os_api POST /l02-orders/_search '{"query": {"match_all": {}}}' | jq -c '.hits.total.value'
os_api POST /l02-orders/_refresh | jq -c ._shards
printf 'search → '; os_api POST /l02-orders/_search '{"query": {"match_all": {}}}' | jq -c '.hits.total.value'
```

예상 출력:

<!-- lab: expect -->
```text
true
{"result":"created","_seq_no":0,"_primary_term":1,"_version":1}
GET    → {"found":true,"_source":{"item":"apple","qty":1}}
search → 0
{"total":1,"successful":1,"failed":0}
search → 1
```

쓰기 요청에 붙이는 `refresh` 값은 세 가지입니다. `true`는 응답 전에 즉시 새로 고침(작은 세그먼트가 생김), `wait_for`는 다음 새로 고침까지 응답을 미룸, 생략하면 기다리지 않습니다. 자동 새로 고침이 꺼진 인덱스에서 `wait_for`를 쓰면 누군가 새로 고칠 때까지 응답이 오지 않으므로(대기 요청이 `index.max_refresh_listeners` 기본 1000개를 넘으면 그때 강제 새로 고침), 여기서는 `true`만 봅니다.

```bash
os_api PUT '/l02-orders/_doc/o2?refresh=true' '{"item": "pear", "qty": 2}' | jq -c '{result, forced_refresh}'
printf 'search → '; os_api POST /l02-orders/_search '{"query": {"match_all": {}}}' | jq -c '.hits.total.value'
```

예상 출력:

<!-- lab: expect -->
```text
{"result":"created","forced_refresh":true}
search → 2
```

### LAB 2-2. 트랜스로그와 플러시

트랜스로그에 아직 커밋되지 않은 작업 수(`uncommitted_operations`)를 봅니다.

```bash
tl() { os_api GET /l02-orders/_stats/translog | jq -c '._all.primaries.translog | {operations, uncommitted_operations}'; }
printf '플러시 전 → '; tl
os_api POST /l02-orders/_flush | jq -c ._shards
printf '플러시 후 → '; tl
os_api GET '/_cat/segments/l02-orders?v&h=segment,docs.count,committed,searchable'
```

예상 출력:

<!-- lab: expect -->
```text
플러시 전 → {"operations":2,"uncommitted_operations":2}
{"total":1,"successful":1,"failed":0}
플러시 후 → {"operations":0,"uncommitted_operations":0}
segment docs.count committed searchable
_0               1 true      true
_1               1 true      true
```

- 플러시 전에는 쓰기 2건이 트랜스로그에만 확정돼 있습니다. 노드가 지금 죽어도 재시작하면 이 2건을 재생합니다.
- 플러시 후 `uncommitted_operations`가 0이 되고 세그먼트의 `committed`가 `true`가 됩니다.
- `operations`는 보존 정책(`index.translog.retention`, 복제본 복구용) 때문에 바로 0이 되지 않을 수 있습니다.

재시작해도 커밋 안 된 문서가 살아나는지 확인합니다. 새로 고침도 하지 않은 문서 하나를 넣고 컨테이너를 재시작합니다.

```bash
os_api PUT /l02-orders/_doc/o3 '{"item": "plum", "qty": 3}' | jq -r .result
printf '재시작 전 → '; tl
$OSC restart opensearch > /dev/null 2>&1 && os_wait
printf '재시작 후 GET o3 → '; os_api GET /l02-orders/_doc/o3 | jq -c '{found, _source}'
printf '재시작 후 → '; tl
```

예상 출력:

<!-- lab: expect -->
```text
created
재시작 전 → {"operations":1,"uncommitted_operations":1}
재시작 후 GET o3 → {"found":true,"_source":{"item":"plum","qty":3}}
재시작 후 → {"operations":0,"uncommitted_operations":0}
```

재시작 때 샤드는 마지막 커밋(`segments_N`)을 연 뒤 트랜스로그의 나머지 작업을 재생합니다. 그래서 o3이 살아 있고, 복구 과정에서 커밋이 새로 일어나 미커밋 작업이 0이 됩니다. 이 실험은 프로세스 재시작이라 OS 페이지 캐시는 남아 있습니다. 전원 차단에서의 안전은 `durability: request`(응답 전 fsync)가 보장하는 부분입니다.

### LAB 2-3. 수정은 삭제 표시 + 새 문서

```bash
os_api POST '/l02-orders/_update/o1?refresh=true' '{"doc": {"qty": 10}}' | jq -c '{result, _seq_no, _version}'
os_api DELETE '/l02-orders/_doc/o2?refresh=true' | jq -c '{result, _seq_no}'
os_api GET '/_cat/segments/l02-orders?v&h=segment,docs.count,docs.deleted'
os_api POST '/l02-orders/_forcemerge?max_num_segments=1' | jq -c ._shards
os_api POST /l02-orders/_refresh > /dev/null
os_api GET '/_cat/segments/l02-orders?v&h=segment,docs.count,docs.deleted'
```

예상 출력:

<!-- lab: expect -->
```text
{"result":"updated","_seq_no":3,"_version":2}
{"result":"deleted","_seq_no":4}
segment docs.count docs.deleted
_0               0            1
_1               0            1
_2               1            0
_3               1            0
_4               0            1

{"total":1,"successful":1,"failed":0}
segment docs.count docs.deleted
_5               2            3
```

- 수정(`_update`)·삭제마다 옛 문서가 `docs.deleted`로 남고, 삭제 자체도 빈 문서(`_4`: 0건·삭제 1건)로 기록됩니다.
- 병합해서 세그먼트가 하나가 됐는데도 `docs.deleted`가 3입니다. OpenSearch는 **소프트 삭제**(soft deletes)를 써서, 복제본이 빠진 작업만 받아 가는 복구(작업 기반 복구)를 위해 **기록 보존 기간**(`index.soft_deletes.retention_lease.period`, 기본 12시간) 동안 옛 버전을 병합 후에도 남깁니다.
- 그래서 수정·삭제가 많은 인덱스는 디스크 사용량이 바로 줄지 않습니다. 보존 기간이 지난 뒤의 병합에서 실제로 회수됩니다.

### LAB 2-4. 동시 수정 충돌(OCC)

두 클라이언트가 o1을 같은 시점에 읽었다고 가정합니다.

```bash
read -r SEQ TERM < <(os_api GET /l02-orders/_doc/o1 | jq -r '"\(._seq_no) \(._primary_term)"')
echo "읽은 값: _seq_no=$SEQ _primary_term=$TERM"
printf '클라이언트 A → '; os_api PUT "/l02-orders/_doc/o1?if_seq_no=$SEQ&if_primary_term=$TERM" '{"item": "apple", "qty": 11}' | jq -c '{result, _seq_no}'
printf '클라이언트 B → '; os_api PUT "/l02-orders/_doc/o1?if_seq_no=$SEQ&if_primary_term=$TERM" '{"item": "apple", "qty": 99}' | jq -c '{status, type: .error.type}'
printf '최종 → '; os_api GET /l02-orders/_doc/o1 | jq -c '._source'
```

예상 출력:

<!-- lab: expect -->
```text
읽은 값: _seq_no=3 _primary_term=2
클라이언트 A → {"result":"updated","_seq_no":5}
클라이언트 B → {"status":409,"type":"version_conflict_engine_exception"}
최종 → {"item":"apple","qty":11}
```

B의 쓰기는 거절됐고 값은 A가 쓴 11 그대로입니다. 재시작 뒤 이 샤드의 `_primary_term`은 2가 됐습니다(기본 샤드가 다시 시작될 때마다 오름). 이 번호들은 샤드 안에서만 의미가 있으며 다른 인덱스·샤드와 비교하는 전역 순서가 아닙니다.

### LAB 2-5. 대량 요청의 부분 실패

정상 생성, 이미 있는 ID의 `create`, 타입이 틀린 값, 정상 삭제를 한 요청에 섞습니다.

```bash
os_bulk '/l02-orders/_bulk?refresh=true' <<'EOF' > /tmp/l02-bulk.json
{"create": {"_id": "o4"}}
{"item": "kiwi", "qty": 4}
{"create": {"_id": "o1"}}
{"item": "apple", "qty": 1}
{"index": {"_id": "o5"}}
{"item": "melon", "qty": "many"}
{"delete": {"_id": "o3"}}
EOF
jq -c '{took_is_number: (.took | type == "number"), errors}' /tmp/l02-bulk.json
jq -r '.items[] | to_entries[0] | "\(.key)\t\(.value._id)\t\(.value.status)\t\(.value.error.type // "-")"' /tmp/l02-bulk.json
printf '남은 문서 → '; os_api POST /l02-orders/_search '{"sort": [{"item": "asc"}], "_source": ["item", "qty"]}' | jq -c '[.hits.hits[]._source]'
```

예상 출력:

<!-- lab: expect -->
```text
{"took_is_number":true,"errors":true}
create	o4	201	-
create	o1	409	version_conflict_engine_exception
index	o5	400	mapper_parsing_exception
delete	o3	200	-
남은 문서 → [{"item":"apple","qty":11},{"item":"kiwi","qty":4}]
```

| 항목 | 상태 | 처리 |
| --- | --- | --- |
| create o4 | 201 | 성공 |
| create o1 | 409 | 이미 있음. 덮어쓰지 않으려는 의도라면 정상 결과로 기록 |
| index o5 | 400 `mapper_parsing_exception` | 데이터를 고치기 전에는 다시 보내도 실패. 격리 대상 |
| delete o3 | 200 | 성공 |

HTTP 상태만 보는 클라이언트는 이 요청을 성공으로 처리합니다. `errors`가 `true`면 반드시 `items`를 돌며 실패 항목만 분류해야 합니다.

### 정리

```bash
os_reset l02-orders && rm -f /tmp/l02-bulk.json && echo 정리됨
```

<!-- lab: expect -->
```text
정리됨
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 쓰기 성공 후 최대 1초(새로 고침 주기) 동안 검색에 안 보임 | 세그먼트를 매 쓰기마다 열면 비쌈 | 꼭 필요한 요청만 `refresh=wait_for`. 매 요청 `refresh=true`는 작은 세그먼트 폭증 |
| 30초간 검색이 없는 샤드는 자동 새로 고침을 건너뜀(검색 유휴) | `index.search.idle.after` 기본 30s, `refresh_interval`을 명시하지 않은 인덱스 | 첫 검색이 새로 고침을 기다려 느릴 수 있음. 명시적으로 `refresh_interval` 설정 |
| `durability: async`면 최대 5초 작업 유실 가능 | 트랜스로그를 주기적으로만 fsync | 기본 `request` 유지. 유실을 감수할 로그성 데이터에만 |
| 대량 요청은 트랜잭션이 아님 | 항목마다 독립 처리 | `items` 검사, 429는 지수 백오프로 재시도, 400은 격리 |
| `_seq_no`는 샤드 안에서만 순서 | 샤드마다 따로 번호를 매김 | 업무 순서는 업무 버전 필드 또는 `version_type=external` |
| 고정 `_id` 덮어쓰기는 늦게 온 옛 값도 받아들임 | 기본은 마지막 쓰기 승리 | 업무 버전으로 `version_type=external`(작거나 같으면 409) |
| 삭제 공간은 병합까지, 소프트 삭제는 보존 기간(기본 12시간)까지 남음 | 세그먼트 불변, 작업 기반 복구용 기록 보존 | 삭제가 많으면 `docs.deleted` 비율 확인. `_forcemerge`는 쓰기 끝난 인덱스만 |
| 대량 요청 권장 크기 5~15MB | 너무 크면 힙·네트워크 압박, 작으면 요청 오버헤드 | 크기를 바꿔 가며 처리량 측정([벤치마크 LAB](../labs/benchmark.md)) |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 넣은 직후 검색 0건, GET은 됨 | 새로 고침 전 | `GET /인덱스/_settings`의 `refresh_interval`, `POST /인덱스/_refresh` |
| 대량 요청 200인데 문서 일부 없음 | 항목 실패 | 응답의 `errors`, `items[].*.status`·`error.type` |
| `version_conflict_engine_exception` 409 | 조건부 쓰기 충돌 또는 `create` 중복 | 다시 읽은 `_seq_no`·`_primary_term`으로 재판단 |
| `es_rejected_execution_exception` 429 | 쓰기 스레드 풀 대기열 가득 | `GET /_cat/thread_pool/write?v&h=name,active,queue,rejected`, 백오프 |
| 디스크가 줄지 않음 | 삭제 표시 문서, 트랜스로그 보존 | `_cat/segments`의 `docs.deleted`, `_stats/translog` |
| 재시작이 오래 걸림 | 큰 미커밋 트랜스로그 재생 | `_stats/translog`의 `uncommitted_size_in_bytes`, `_cat/recovery` |

## 확인 문제

1. "새로 고침 후 검색되니 이제 디스크에도 안전하다"는 말이 틀린 이유는 무엇인가요? 실제로 안전을 보장하는 것은 무엇인가요?
2. LAB 2-2에서 새로 고침도 플러시도 안 한 o3이 재시작 뒤 살아 있었던 이유는 무엇인가요?
3. 대량 요청 응답이 `errors: true`일 때 클라이언트가 해야 할 일을 순서대로 말해 보세요.
4. 두 작업자가 같은 문서를 동시에 수정할 때 나중 작업자의 변경이 먼저 작업자의 변경을 덮어쓰지 않게 하려면 어떻게 하나요?

<details><summary>답 보기</summary>

1. 새로 고침은 검색기에 새 세그먼트를 연결할 뿐 fsync하지 않습니다. 안전은 응답 전에 fsync한 트랜스로그(`durability: request`)가 보장하고, 플러시가 세그먼트를 커밋합니다.
2. 쓰기 응답 전에 트랜스로그에 fsync됐고, 재시작 때 샤드가 마지막 커밋 이후의 트랜스로그 작업을 재생했기 때문입니다.
3. `items`를 돌며 실패 항목만 골라 `status`로 분류합니다. 429·503은 백오프 후 그 항목만 재시도, 400 매핑 오류는 데이터를 고치거나 격리, 409는 업무 규칙에 따라 무시 또는 재판단합니다. 성공 항목은 다시 보내지 않습니다.
4. 읽을 때 받은 `_seq_no`·`_primary_term`을 `if_seq_no`·`if_primary_term`으로 붙여 씁니다. 409를 받으면 다시 읽고 판단합니다.

</details>

---

[← 01 분석기·매핑](01-analysis-mapping.md) · [학습 순서](../learning-path.md) · [다음: 03 쿼리·점수·페이지 →](03-query-scoring.md)
