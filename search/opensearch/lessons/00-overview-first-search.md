# 00. OpenSearch 개요 딥다이브 — 문서 하나가 검색되기까지

[학습 순서](../learning-path.md) · [다음: 01 분석기·매핑 →](01-analysis-mapping.md)

책 제목에서 소문자로 `search`를 찾았습니다. 결과에는 대문자로 시작하는 *Search engines in practice*도 보이는데, 똑같은 책의 태그에서 대문자로 `Search`를 찾으면 한 건도 나오지 않습니다. 왜 제목에서는 대소문자를 구분하지 않다가 태그에서는 구분할까요?

이 실습에서 제목은 단어별로 나누고 소문자로 바꿔 검색에 쓰도록 설정했습니다. 태그는 입력한 값을 그대로 비교합니다. 검색창에 무엇을 썼는지만큼 **문서를 넣을 때 각 항목을 어떤 형태로 기록했는지**가 결과를 좌우합니다.

OpenSearch에 책 정보를 넣고 검색 결과에서 두 가지를 읽어 봅시다. `hits.total`은 몇 권을 찾았는지, 각 책의 `_score`는 검색어에 얼마나 잘 맞는다고 판단했는지 보여 줍니다.

[용어 사전](../glossary.md) · [공식 문서: Getting started](https://docs.opensearch.org/latest/getting-started/) · [Intro to OpenSearch](https://docs.opensearch.org/latest/getting-started/intro/)

이 강의를 마치면:

- 로컬 단일 노드를 띄우고 버전·노드 역할을 확인합니다.
- 인덱스를 만들고 문서를 넣은 뒤 검색해 결과의 `_score`·`hits.total`을 읽습니다.
- `_cat` API로 인덱스·샤드·세그먼트가 실제로 어디에 생겼는지 봅니다.
- 이 코스 01~07 강의가 각각 그림의 어느 부분을 파고드는지 압니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 클러스터(cluster) | 도서관 전체 | 같은 `cluster.name`을 가진 노드 묶음 |
| 노드(node) | 도서관 건물 한 동 | OpenSearch 프로세스(JVM) 하나. 역할: 클러스터 관리자·데이터·인제스트 등 |
| 인덱스(index) | 서가 하나 | 같은 매핑을 가진 문서 묶음. 이름으로 부름(`l00-books`) |
| 문서(document) | 책 한 권 | JSON 객체 하나. `_id`로 구분, 원문은 `_source`에 보관 |
| 매핑(mapping) | 서가 분류표 | 필드마다 타입(text·keyword·integer…)과 분석 방법을 정한 스키마 |
| 샤드(shard) | 서가를 나눈 칸 | 인덱스를 나눈 조각. 샤드 하나가 Lucene 인덱스 하나 |
| 기본 샤드·복제본 샤드 | 원본 칸·사본 칸 | 쓰기를 먼저 받는 샤드(primary)와 그 사본(replica) |
| 세그먼트(segment) | 칸 안의 묶음 책자 | 한 번 쓰면 바뀌지 않는 Lucene 파일 묶음. 새 문서는 새 세그먼트로 |
| 역인덱스(inverted index) | 책 뒤 찾아보기 | 단어(텀) → 그 단어가 있는 문서 목록 |
| 새로 고침(refresh) | 새 책을 서가에 꽂기 | 메모리에 쌓인 문서를 새 세그먼트로 열어 검색되게 함. 기본 1초마다 |
| `_score` | 관련도 점수 | 검색 조건에 문서가 얼마나 잘 맞는지 나타내는 점수. 이 예제에서는 BM25로 계산합니다. |

## 2. 구조

**그림 0-1. 물리 구조: 이 코스의 단일 노드 LAB 환경**

```mermaid
flowchart TB
    CLI["터미널<br/>curl · jq · python3"]
    subgraph HOST["호스트 (Ubuntu · Amazon Linux · WSL2)"]
        subgraph CT["컨테이너 opensearch-lab (메모리 2GB, CPU 2)"]
            JVM["OpenSearch 3.9.0 JVM<br/>힙 512MB<br/>REST :9200"]
            PLUG["플러그인<br/>k-NN · neural-search · ISM 등"]
        end
        DATA[("볼륨 opensearch-data<br/>/usr/share/opensearch/data")]
        SNAP[("볼륨 opensearch-snapshots<br/>/usr/share/opensearch/snapshots")]
    end
    CLI -->|"HTTP 127.0.0.1:19200"| JVM
    JVM -->|"호출"| PLUG
    JVM -->|"세그먼트·트랜스로그 쓰기"| DATA
    JVM -.->|"스냅샷 복사 (05강)"| SNAP
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class JVM,PLUG proc
    class DATA,SNAP store
    class CLI ext
```

**그림 0-2. 논리 구조: 클러스터에서 텀까지**

```mermaid
flowchart LR
    CL["클러스터<br/>engineering-foundations-opensearch-lab"] -->|"1:N"| IDX["인덱스<br/>l00-books"]
    IDX -->|"매핑으로 필드 정의"| MAP["매핑<br/>title=text · tag=keyword"]
    IDX -->|"1:N 나눔"| SH["샤드<br/>기본 샤드 + 복제본 샤드"]
    SH -->|"1:N 쌓임"| SEG[("세그먼트<br/>불변 파일 묶음")]
    SEG -->|"담음"| DOC["문서<br/>_id · _source"]
    SEG -->|"담음"| INV[("역인덱스<br/>텀 → 문서 목록")]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class SEG,INV store
```

| 구성 요소 | 하는 일 | 더 깊이 |
| --- | --- | --- |
| REST 계층 | HTTP 요청을 받아 해당 인덱스·샤드로 보냄. 이 노드가 **조정 노드**(coordinating node) 역할 | [04](04-shards-replicas.md) |
| 분석기(analyzer) | `text` 필드 문자열을 텀으로 쪼갬 | [01](01-analysis-mapping.md) |
| 인덱싱 엔진 | 기본 샤드에 쓰고 트랜스로그에 기록, 새로 고침으로 세그먼트 생성 | [02](02-write-refresh-durability.md) |
| 검색 엔진 | 샤드마다 후보를 찾고 BM25로 점수 계산, 조정 노드가 합침 | [03](03-query-scoring.md), [04](04-shards-replicas.md) |
| 클러스터 관리자(cluster manager) | 인덱스·매핑·샤드 배치 같은 클러스터 상태를 관리 | [04](04-shards-replicas.md), [05](05-operations-snapshot.md) |
| k-NN 플러그인 | 벡터 필드와 HNSW 그래프 검색 | [06](06-vector-hybrid.md) |

이 코스의 강의 지도입니다.

| 강의 | 질문 | LAB에서 보는 것 |
| --- | --- | --- |
| 00 개요 | 문서가 어디에 어떻게 놓이나 | 인덱스·샤드·세그먼트 확인 |
| [01 분석기·매핑](01-analysis-mapping.md) | 왜 이 단어로는 안 찾아지나 | `_analyze`, text와 keyword, nested |
| [02 쓰기·새로 고침·내구성](02-write-refresh-durability.md) | 성공 응답 뒤 언제 보이고 언제 안전한가 | GET과 검색 차이, 트랜스로그, OCC, 대량 요청 부분 실패 |
| [03 쿼리·점수·페이지](03-query-scoring.md) | 왜 이 순서인가, 깊은 페이지는 어떻게 | bool, BM25 explain, 집계, PIT·`search_after` |
| [04 샤드·복제본·분산 검색](04-shards-replicas.md) | 샤드가 여러 개면 무엇이 달라지나 | yellow 원인, 라우팅, DFS 점수, 집계 오차 |
| [05 운영·관측·스냅샷](05-operations-snapshot.md) | 무엇을 보고, 어떻게 되돌리나 | `_cat`·통계 API, 쓰기 차단, 스냅샷·복원 |
| [06 벡터·하이브리드](06-vector-hybrid.md) | 의미 검색과 키워드 검색을 어떻게 섞나 | k-NN, 필터, 정규화·RRF |
| [07 장애 훈련](07-incident-drills.md) | 실제 장애를 어떤 순서로 좁히나 | red 인덱스, 디스크 차단, 필드 한도, 집계 오류 |

## 3. 동작 흐름

**그림 0-3a. 동작 흐름: 문서를 저장하고 응답 받기**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트 (curl)
    participant N as 노드 (조정 노드)
    participant P as 기본 샤드 0
    participant D as 디스크 (data 볼륨)
    C->>N: PUT /l00-books/_doc/1
    N->>N: _id 해시로 샤드 결정
    N->>P: 문서 전달
    P->>P: 분석기로 텀 생성, 메모리 버퍼에 추가
    P->>D: 트랜스로그에 기록
    P-->>C: 201 created (아직 검색 안 됨)
```

저장 응답을 받은 문서는 새로 고침 뒤에 검색 결과에 나타납니다.

**그림 0-3b. 동작 흐름: 새로 고침 후 검색 결과 가져오기**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트 (curl)
    participant N as 노드 (조정 노드)
    participant P as 기본 샤드 0
    Note over P: 새로 고침 (기본 1초)
    P->>P: 버퍼 → 새 세그먼트 열기
    C->>N: GET /l00-books/_search?q=title:search
    N->>P: 쿼리 단계: 후보 _id와 점수
    P-->>N: 상위 N개
    N->>P: 가져오기 단계: _source
    N-->>C: hits (점수 순)
```

1. 조정 노드는 `_id`(또는 `routing` 값) 해시로 문서가 갈 기본 샤드를 정합니다.
2. 기본 샤드는 문서를 분석해 메모리 버퍼에 넣고 트랜스로그에 남긴 뒤 응답합니다. 이 시점에는 GET으로는 보이지만 검색에는 아직 안 보입니다([02](02-write-refresh-durability.md)).
3. 새로 고침이 일어나면 버퍼가 새 세그먼트가 되어 검색에 보입니다.
4. 검색은 **쿼리 단계**(샤드마다 상위 후보와 점수)와 **가져오기 단계**(뽑힌 문서의 원문)로 나뉩니다([04](04-shards-replicas.md)).

## 4. 기능 한눈에

| 하고 싶은 것 | API |
| --- | --- |
| 클러스터·버전 확인 | `GET /`, `GET /_cluster/health` |
| 인덱스 만들기(매핑·설정 포함) | `PUT /인덱스` |
| 문서 넣기·바꾸기·지우기 | `PUT /인덱스/_doc/ID`, `POST /인덱스/_update/ID`, `DELETE /인덱스/_doc/ID` |
| 여러 문서 한 번에 | `POST /_bulk` (NDJSON) |
| 문서 하나 읽기 | `GET /인덱스/_doc/ID` |
| 검색·집계 | `POST /인덱스/_search` (Query DSL) |
| 사람이 읽는 표 | `GET /_cat/indices`, `/_cat/shards`, `/_cat/segments`, `/_cat/nodes` |
| 대시보드 | OpenSearch Dashboards (이 LAB에는 없음, 모든 기능을 REST로 실행) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　검색어 표기와 색인 시점 → 검색된 문서 ID와 점수

1. **Skydive에 요청** “이 실습에서 ‘검색어 표기와 색인 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 0-1. 단일 노드 띄우기’입니다.
3. **결과 확인** **검색된 문서 ID와 점수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** LAB 0-3에서 term으로 Search를 찾으면 0건, match로 Search를 찾으면 결과가 나오는 이유는 무엇인가요?

실행기 계획 · 출력 대조 8 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

모든 명령은 저장소 루트에서 실행합니다. 준비물은 Docker Engine과 Compose v2, `curl`, `jq`, `python3`입니다. Windows는 WSL2 Ubuntu 안에서 실행합니다.

### LAB 0-1. 단일 노드 띄우기

`env.sh`를 불러오면 `lab_up`·`os_api`·`os_bulk`·`os_reset` 함수가 생깁니다. `lab_up`은 healthcheck가 통과할 때까지 기다립니다(처음에는 이미지 다운로드로 1~3분).

<!-- lab: skip reason="러너가 entry.up으로 이미 실행" -->
```bash
source search/opensearch/labs/env.sh
lab_up
```

컨테이너 안에서 Docker를 돌리는 환경처럼 `ulimit`을 올릴 수 없어 `error setting rlimit`이 나오면 `os_limited_host && lab_up`으로 다시 띄웁니다.

```bash
os_api GET / | jq -c '{cluster_name, number: .version.number, lucene: .version.lucene_version}'
os_api GET '/_cat/nodes?h=name,node.role,cluster_manager&format=json' | jq -c '.[]'
```

예상 출력:

<!-- lab: expect -->
```text
{"cluster_name":"engineering-foundations-opensearch-lab","number":"3.9.0","lucene":"10.5.1"}
{"name":"opensearch-lab","node.role":"dimr","cluster_manager":"*"}
```

`node.role`의 `dimr`은 데이터(d)·인제스트(i)·클러스터 관리자 후보(m)·원격 클러스터 클라이언트(r) 역할을 모두 가진다는 뜻입니다. `cluster_manager` 칸의 `*`는 이 노드가 지금 선출된 클러스터 관리자라는 표시입니다.

### LAB 0-2. 인덱스 만들고 문서 넣기

매핑을 직접 정해 인덱스를 만듭니다. `title`은 분석되는 `text`, `tag`는 그대로 비교하는 `keyword`입니다.

```bash
os_reset l00-books
os_api PUT /l00-books - <<'EOF' | jq -c .
{
  "settings": {"number_of_shards": 1, "number_of_replicas": 0},
  "mappings": {"properties": {
    "title": {"type": "text"},
    "tag":   {"type": "keyword"},
    "year":  {"type": "integer"}
  }}
}
EOF
os_api PUT '/l00-books/_doc/1?refresh=true' '{"title": "Search engines in practice", "tag": "search", "year": 2024}' | jq -c '{result, _shards}'
```

예상 출력:

<!-- lab: expect -->
```text
{"acknowledged":true,"shards_acknowledged":true,"index":"l00-books"}
{"result":"created","_shards":{"total":1,"successful":1,"failed":0}}
```

`result: created`와 `_shards.successful: 1`은 기본 샤드 한 곳에 기록됐다는 뜻입니다. `?refresh=true`는 응답 전에 새로 고침을 해서 바로 검색되게 합니다(LAB 결과를 일정하게 만들려고 붙였고, 운영에서는 매 요청마다 쓰지 않습니다). 나머지 문서는 대량 요청으로 넣습니다. 본문은 줄마다 JSON 하나이고 동작 줄과 문서 줄이 번갈아 옵니다.

```bash
os_bulk '/l00-books/_bulk?refresh=true' <<'EOF' | jq -c '{errors, items: [.items[].index.status]}'
{"index": {"_id": "2"}}
{"title": "Lucene in action", "tag": "search", "year": 2010}
{"index": {"_id": "3"}}
{"title": "Designing data intensive applications", "tag": "database", "year": 2017}
{"index": {"_id": "4"}}
{"title": "Relevant search", "tag": "search", "year": 2016}
EOF
```

예상 출력:

<!-- lab: expect -->
```text
{"errors":false,"items":[201,201,201]}
```

### LAB 0-3. 검색하고 결과 읽기

```bash
os_api POST /l00-books/_search '{"query": {"match": {"title": "search"}}}' \
  | jq -c '{total: .hits.total, hits: [.hits.hits[] | {_id, _score, title: ._source.title}]}'
```

예상 출력:

<!-- lab: expect -->
```text
{"total":{"value":2,"relation":"eq"},"hits":[{"_id":"4","_score":0.37389684,"title":"Relevant search"},{"_id":"1","_score":0.2878886,"title":"Search engines in practice"}]}
```

- `hits.total.relation: eq`는 개수가 정확하다는 뜻입니다. 1만 건을 넘으면 기본값으로 `gte`(그 이상)가 됩니다.
- 대문자 `Search`와 소문자 `search`가 모두 걸린 것은 분석기가 소문자로 바꿨기 때문입니다([01](01-analysis-mapping.md)).
- 제목이 짧은 4번(`Relevant search`)이 1번보다 점수가 높습니다. BM25는 짧은 필드에서 나온 일치를 더 높게 칩니다([03](03-query-scoring.md)).

`keyword` 필드는 분석하지 않으므로 값이 정확히 같아야 걸립니다.

```bash
os_api POST /l00-books/_search '{"query": {"term": {"tag": "search"}}, "_source": false}' | jq -c '[.hits.hits[]._id]'
os_api POST /l00-books/_search '{"query": {"term": {"tag": "Search"}}, "_source": false}' | jq -c '[.hits.hits[]._id]'
```

예상 출력:

<!-- lab: expect -->
```text
["1","2","4"]
[]
```

### LAB 0-4. 인덱스·샤드·세그먼트가 어디 생겼나

```bash
os_api GET '/_cat/indices/l00-books?v&h=health,status,index,pri,rep,docs.count'
os_api GET '/_cat/shards/l00-books?v&h=index,shard,prirep,state,docs,node'
os_api GET '/_cat/segments/l00-books?v&h=index,shard,segment,docs.count,searchable'
```

예상 출력:

<!-- lab: expect -->
```text
health status index     pri rep docs.count
green  open   l00-books   1   0          4

index     shard prirep state   docs node
l00-books 0     p      STARTED    4 opensearch-lab

index     shard segment docs.count searchable
l00-books 0     _0               1 true
l00-books 0     _1               3 true
```

- `prirep`의 `p`는 기본 샤드입니다. 복제본을 0으로 만들었으니 `r` 줄은 없습니다.
- 첫 문서(`PUT`)와 대량 요청 3건이 각각 새로 고침되어 세그먼트가 2개(`_0` 1건, `_1` 3건) 생겼습니다. 세그먼트는 바뀌지 않는 파일이라 쓰기 묶음마다 새로 생기고, 나중에 병합(merge)됩니다([02](02-write-refresh-durability.md)).

디스크에서는 인덱스 UUID 폴더 아래 샤드 번호별로 `index/`(Lucene 세그먼트)와 `translog/`가 있습니다.

```bash
U=$(os_api GET /l00-books/_settings | jq -r '.["l00-books"].settings.index.uuid')
$OSC exec -T opensearch ls /usr/share/opensearch/data/nodes/0/indices/$U/0
```

예상 출력:

<!-- lab: expect -->
```text
_state
index
translog
```

### 정리

이 강의의 인덱스는 다음 강의에서 쓰지 않으므로 지웁니다. 노드는 계속 띄워 둡니다.

```bash
os_reset l00-books
os_api GET /l00-books | jq -c '{status, error: .error.type}'
```

예상 출력:

<!-- lab: expect -->
```text
{"status":404,"error":"index_not_found_exception"}
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 기본 샤드 수는 만든 뒤 못 바꿈 | 문서 위치를 `hash(_id) % 샤드 수`로 정하기 때문 | `_split`·`_shrink`(읽기 전용 전환 필요) 또는 새 인덱스로 다시 인덱싱 |
| 매핑 타입은 바꿀 수 없음(필드 추가만 가능) | 이미 만들어진 세그먼트는 옛 타입으로 쓰여 있음 | 새 인덱스 + `_reindex` + 별칭 전환 |
| 새 문서는 최대 `refresh_interval`(기본 1초) 뒤 검색됨 | 세그먼트를 여는 비용 때문에 주기적으로 묶어서 열기 | 바로 봐야 하면 요청에 `refresh=wait_for` |
| `hits.total`은 기본 1만까지 정확 | 전체 개수를 세는 비용 | 정확한 수가 필요하면 `track_total_hits: true` 또는 `_count` |
| 이 LAB은 보안 플러그인을 끔 | 학습용 단순화 | 공유 서버·실데이터에 쓰지 않음. 운영은 TLS·인증·역할 필수 |
| 단일 노드는 복제본을 둘 곳이 없음 | 같은 노드에 기본 샤드와 사본을 두지 않음 | 복제본 0으로 만들거나 노드를 늘림([04](04-shards-replicas.md)) |
| Linux 호스트 `vm.max_map_count` | 세그먼트를 mmap으로 열어 많은 매핑이 필요 | 262144 이상(`sudo sysctl -w vm.max_map_count=262144`), 3노드 LAB은 필수 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `lab_up`이 `rlimit` 오류로 멈춤 | 컨테이너 안 Docker처럼 ulimit을 올릴 수 없는 호스트 | `ulimit -Hn`, `os_limited_host && lab_up` |
| `curl: (7) Failed to connect` | 아직 기동 중이거나 포트 충돌 | `$OSC ps`, `$OSC logs --tail=60 opensearch` |
| 넣었는데 검색 0건 | 새로 고침 전 | `GET /인덱스/_doc/ID`는 보이는지, `POST /인덱스/_refresh` |
| `term`으로 안 찾아짐 | text 필드는 소문자·토큰 단위로 저장 | `GET /인덱스/_mapping`, `_analyze`([01](01-analysis-mapping.md)) |
| 대량 요청이 `must be terminated by a newline` | NDJSON 마지막 줄바꿈 누락(`$(...)`가 지움) | `os_bulk`처럼 표준 입력·`--data-binary`로 보냄 |
| 인덱스가 yellow | 복제본을 둘 노드가 없음 | `GET /_cluster/allocation/explain`([04](04-shards-replicas.md)) |

## 확인 문제

1. LAB 0-3에서 `term`으로 `Search`를 찾으면 0건, `match`로 `Search`를 찾으면 결과가 나오는 이유는 무엇인가요?
2. 문서를 넣자마자 `GET /_doc/ID`로는 보이는데 `_search`에는 안 보일 수 있습니다. 그림 0-3의 어느 단계 차이인가요?
3. 같은 인덱스에 세그먼트가 여러 개 생기는 이유는 무엇인가요?

<details><summary>답 보기</summary>

1. `tag`는 keyword라 저장된 값 `search`와 글자가 정확히 같아야 합니다. `match`는 검색어도 같은 분석기로 소문자로 바꾼 뒤 찾으므로 `Search`가 `search`로 바뀌어 걸립니다.
2. GET은 트랜스로그·버퍼에 있는 최신 문서를 실시간으로 읽고, 검색은 새로 고침으로 열린 세그먼트만 봅니다(단계 6과 8 사이).
3. 세그먼트는 한 번 쓰면 바뀌지 않으므로 새로 고침할 때마다 새 문서 묶음이 새 세그먼트가 됩니다. 작은 세그먼트는 백그라운드 병합으로 합쳐집니다.

</details>

---

[학습 순서](../learning-path.md) · [다음: 01 분석기·매핑 →](01-analysis-mapping.md)
