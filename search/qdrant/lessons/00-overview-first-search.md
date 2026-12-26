# 00. Qdrant 전체 구조와 첫 검색 — 포인트 6개로 한 바퀴

[학습 순서](../learning-path.md) · [다음: 01 벡터·거리 →](01-vectors-distance.md)

문서 여섯 개를 검색어와 비슷한 순서로 늘어놓으니 1번, 2번, 3번이 앞에 왔습니다. 이번엔 우리 팀 문서만 보이게 했더니 세 번째 자리에 4번이 들어왔습니다. 4번의 점수가 올라간 걸까요?

Qdrant에서는 문서의 특징을 숫자 몇 개로 나타낸 **벡터**로 비슷한 정도를 계산합니다. 어느 팀의 문서인지처럼 꼭 맞아야 하는 정보는 따로 저장해 검색 대상에 조건을 걸 수 있습니다.

여기서는 손으로도 계산할 수 있게 숫자 네 개씩만 씁니다. 3번 문서의 점수는 0.6이고 4번은 0입니다. 그래도 `alpha` 팀으로 범위를 좁히면 `beta` 팀의 3번은 후보에서 빠집니다. 두 결과를 나란히 놓고 점수와 검색 조건이 각각 어떤 역할을 하는지 살펴보겠습니다.

[용어 사전](../glossary.md) · [공식 문서: Overview](https://qdrant.tech/documentation/overview/) · [Collections](https://qdrant.tech/documentation/manage-data/collections/)

이 강의를 마치면:

- Qdrant 컨테이너가 어떤 포트와 디렉터리를 쓰는지 그림으로 설명합니다.
- 컬렉션 → 샤드 → 세그먼트 → 포인트의 포함 관계를 말합니다.
- REST API로 컬렉션을 만들고 포인트 6개를 넣은 뒤, 유사도 순서와 필터 결과를 손계산과 비교합니다.
- 컬렉션 정보(`status`, `points_count`, `segments_count`)를 읽습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 벡터(vector) | 좌표 | 숫자 배열. 임베딩 모델이 문장·이미지를 이 배열로 바꿈 |
| 임베딩(embedding) | 뜻을 좌표로 옮기기 | 의미가 비슷하면 좌표가 가까워지도록 만든 벡터. Qdrant는 만들지 않고 저장·검색만 함 |
| 포인트(point) | 카드 한 장 | 검색 대상 하나를 나타내는 단위. ID와 벡터, 추가 정보인 페이로드를 함께 다룹니다. 벡터는 이름을 붙여 여러 개 둘 수 있습니다. |
| 페이로드(payload) | 카드 뒷면 메모 | 포인트에 붙인 JSON. 필터 조건과 결과 표시에 씀 |
| 컬렉션(collection) | 카드 상자 | 같은 벡터 설정(차원·거리)을 공유하는 포인트 묶음. RDB의 테이블에 해당 |
| 거리 함수(distance) | 가깝다는 기준 | `Cosine`·`Dot`·`Euclid`·`Manhattan` 중 컬렉션을 만들 때 고름 |
| 필터(filter) | 조건에 맞는 카드만 | 페이로드 조건으로 후보를 제한. 유사도와 별개 |
| 샤드(shard) | 상자를 나눈 칸 | 컬렉션을 나눈 단위. 분산 모드에서 노드에 배치됨(07강) |
| 세그먼트(segment) | 칸 안의 작은 묶음 | 샤드 안에서 실제로 파일에 저장되는 단위. 옵티마이저가 합치고 인덱스를 만듦(03강) |
| ANN | 대충 가까운 이웃 | 근사 최근접 이웃 검색. 전부 비교하지 않고 HNSW 그래프로 빠르게 찾음(04강) |

## 2. 구조

### 2-1. 이 코스의 강의 지도

| 강의 | 다루는 구성 요소 | LAB에서 직접 보는 것 |
| --- | --- | --- |
| 00 | 전체 구조, 첫 검색 | 6개 포인트 순서·필터 |
| [01](01-vectors-distance.md) | 벡터 종류·거리 함수·named vector·멀티벡터 | 거리별 순위, 차원 오류, MaxSim 점수 |
| [02](02-payload-filter.md) | 페이로드·필터·페이로드 인덱스 | 타입 불일치 0건, nested, null/빈 값 진리표, facet |
| [03](03-write-path-storage.md) | 쓰기 경로: WAL·세그먼트·옵티마이저 | `wait`, 조건부 쓰기, 저장 디렉터리, 강제 종료 후 복구 |
| [04](04-hnsw-quantization.md) | HNSW 인덱스·풀 스캔·양자화 | recall@10과 `hnsw_ef`·`m`, 파일 크기 |
| [05](05-query-api.md) | Query API: prefetch·하이브리드·그룹·추천 | RRF·DBSF 점수, group_by, recommend |
| [06](06-operations-features.md) | strict mode·별칭·스냅샷·API 키 | 거부 메시지, 별칭 전환, 다른 이름 복원, 401·403 |
| [07](07-distributed.md) | 분산: 피어·샤드·복제본·일관성 | 3노드에서 한 노드 정지와 복귀 |

### 2-2. 물리 구조

**그림 0-1. 물리 구조: 이 코스의 단일 노드 LAB 환경**

```mermaid
flowchart TB
    CLI["호스트 터미널<br/>curl · jq · python3"]
    subgraph HOST["호스트 (Ubuntu · Docker)"]
        subgraph CT["컨테이너 qdrant (qdrant/qdrant:v1.19.1, 1GiB · 2CPU)"]
            P["qdrant 프로세스<br/>REST :6333 · gRPC :6334"]
            ST[("/qdrant/storage<br/>컬렉션·WAL·세그먼트")]
            SN[("/qdrant/snapshots<br/>스냅샷 파일")]
        end
        V1[("named volume<br/>qdrant-data")]
        V2[("named volume<br/>qdrant-snapshots")]
    end
    CLI -->|"HTTP 127.0.0.1:16333"| P
    P -->|"읽기·쓰기"| ST
    P -->|"스냅샷 생성"| SN
    ST -.->|"마운트"| V1
    SN -.->|"마운트"| V2
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class P proc
    class ST,SN,V1,V2 store
    class CLI ext
```

| 구성 요소 | 하는 일 |
| --- | --- |
| qdrant 프로세스 | Rust로 만든 단일 바이너리. REST(6333)와 gRPC(6334)를 함께 받음. 분산 모드면 피어 통신 6335를 추가로 씀 |
| `/qdrant/storage` | 컬렉션 설정, 샤드별 WAL, 세그먼트 파일. 03강에서 디렉터리를 직접 열어 봄 |
| `/qdrant/snapshots` | 스냅샷 파일(06강). 저장 디렉터리와 다른 볼륨이지만 같은 호스트 |
| 호스트 포트 16333 | 컨테이너 6333을 loopback에만 공개. gRPC는 공개하지 않음 |

### 2-3. 논리 구조

**그림 0-2. 논리 구조: 컬렉션에서 포인트까지**

```mermaid
flowchart LR
    AL["별칭(alias)<br/>읽기 이름"] -->|"가리킴"| COL["컬렉션<br/>벡터 설정 · 거리"]
    COL -->|"1:N 나눔"| SH["샤드<br/>기본 1개"]
    SH -->|"1:N 가짐"| SEG["세그먼트<br/>변경 가능 · 인덱스된"]
    SEG -->|"1:N 저장"| PT["포인트"]
    PT -->|"가짐"| ID["ID<br/>정수 또는 UUID"]
    PT -->|"가짐"| VEC["벡터<br/>dense · sparse · multi"]
    PT -->|"가짐"| PL["페이로드<br/>JSON"]
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class AL ctrl
    class SEG store
```

- 컬렉션은 **벡터 설정**(이름별 차원·거리 함수)을 정합니다. 설정과 다른 차원의 벡터는 쓰기 단계에서 거부됩니다(01강).
- 샤드는 단일 노드에서도 최소 1개 있습니다. 노드가 여러 대일 때 의미가 생깁니다(07강).
- 세그먼트는 사용자가 직접 만들지 않습니다. Qdrant가 쓰기를 받아 세그먼트에 쌓고, 옵티마이저가 합치면서 HNSW 인덱스를 만듭니다(03·04강).

## 3. 동작 흐름

### 3-1. 쓰기(upsert)와 검색(query)

**그림 0-3a. 동작 흐름: 포인트를 기록하고 응답 받기**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트 (curl)
    participant A as REST API (:6333)
    participant S as 샤드 0
    participant W as WAL
    participant G as 세그먼트들
    C->>A: PUT /collections/C/points?wait=true
    A->>S: 업데이트 작업 전달
    S->>W: 작업을 WAL에 먼저 기록
    S->>G: 변경 가능한 세그먼트에 적용
    A-->>C: {"status":"completed"}
```

기록한 포인트를 찾을 때는 세그먼트마다 후보를 구한 뒤 점수순으로 합칩니다.

**그림 0-3b. 동작 흐름: 세그먼트별 후보를 모아 검색 결과 반환**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트 (curl)
    participant A as REST API (:6333)
    participant S as 샤드 0
    participant G as 세그먼트들
    C->>A: POST /collections/C/points/query
    A->>S: 쿼리 벡터 · 필터 · limit
    S->>G: 세그먼트마다 후보 계산(풀 스캔 또는 HNSW)
    G-->>S: 세그먼트별 상위 후보
    S-->>A: 점수순 병합 후 limit개
    A-->>C: points [{id, score}]
```

1. 쓰기는 WAL에 먼저 남고, 그다음 세그먼트에 적용됩니다. `wait=true`면 적용까지 기다렸다가 `completed`를, `wait=false`면 WAL 기록 직후 `acknowledged`를 돌려줍니다(03강 LAB).
2. 검색은 세그먼트마다 따로 실행한 뒤 점수순으로 합칩니다. 세그먼트가 작으면 HNSW 대신 전부 비교(풀 스캔)합니다(04강).

### 3-2. 손으로 먼저 계산하기

LAB의 6개 포인트는 모두 길이 1인 4차원 벡터입니다. 거리 함수가 `Cosine`이므로 점수는 두 벡터의 내적입니다. 쿼리 `[1,0,0,0]`과의 내적은 첫 번째 값과 같습니다.

**벡터와 쿼리의 유사도**

| ID | dense 벡터 | `[1,0,0,0]`과의 Cosine |
| --- | --- | --- |
| 1 | `[1, 0, 0, 0]` | 1 |
| 2 | `[0.8, 0.6, 0, 0]` | 0.8 |
| 3 | `[0.6, 0.8, 0, 0]` | 0.6 |
| 4 | `[0, 1, 0, 0]` | 0 |
| 5 | `[-0.6, 0.8, 0, 0]` | -0.6 |
| 6 | `[-1, 0, 0, 0]` | -1 |

**필터가 확인하는 속성**

| ID | tenant | rating |
| --- | --- | --- |
| 1 | alpha | 5 |
| 2 | alpha | 4 |
| 3 | beta | 3 |
| 4 | alpha | 2 |
| 5 | beta | 1 |
| 6 | beta | 0 |

예상: 전체 순서는 1,2,3,4,5,6이고, `tenant=alpha` 필터를 걸면 1,2,4입니다.

## 4. 기능 한눈에

| 하고 싶은 것 | REST API |
| --- | --- |
| 서버 버전·준비 상태 | `GET /`, `GET /readyz` |
| 컬렉션 만들기·정보·삭제 | `PUT`·`GET`·`DELETE /collections/{name}` |
| 포인트 쓰기(같은 ID면 교체) | `PUT /collections/{name}/points` |
| ID로 읽기 | `POST /collections/{name}/points` (`{"ids":[...]}`) |
| 유사도 검색(필터 포함) | `POST /collections/{name}/points/query` |
| 정확한 개수 | `POST /collections/{name}/points/count` (`{"exact":true}`) |
| 전체 순회 | `POST /collections/{name}/points/scroll` |
| 지표(Prometheus 형식) | `GET /metrics` |

LAB 환경 함수([labs/env.sh](../labs/env.sh)):

| 함수 | 하는 일 |
| --- | --- |
| `lab_up` / `lab_down` | 단일 노드 기동(`/readyz`까지 대기) / 단일·3노드 컨테이너와 볼륨 삭제 |
| `qd METHOD PATH [JSON]` | REST 호출. 응답을 한 줄 JSON으로, 매번 바뀌는 `time` 칸은 지움 |
| `qd_code METHOD PATH [JSON]` | HTTP 상태 코드와 오류 문구만 출력 |
| `qd_new [접미어]` | 실행마다 새 컬렉션 이름(`efl_qdrant_<32자리 16진수>`) |
| `qd_fixture NAME` | 이 강의의 6개 포인트 컬렉션을 한 번에 만들기(다른 강의에서 씀) |
| `qdx 명령` | 컨테이너 안에서 셸 명령 실행(03강 저장 디렉터리 보기) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　질의 벡터와 팀 필터 → 허용된 문서 ID와 유사도 순위

1. **Skydive에 요청** “이 실습에서 ‘질의 벡터와 팀 필터’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 0-1. 서버 띄우기’입니다.
3. **결과 확인** **허용된 문서 ID와 유사도 순위**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 포인트를 구성하는 세 가지는 무엇이고, 그중 필터에 쓰는 것은 무엇입니까?

실행기 계획 · 출력 대조 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

저장소 루트의 bash 터미널 하나에서 차례로 실행합니다. 필요한 것은 Docker, `curl`, `jq`, `python3`입니다. 비용은 들지 않습니다(로컬 컨테이너, 이미지 약 80MB).

### LAB 0-1. 서버 띄우기

```bash
source search/qdrant/labs/env.sh
lab_up > /dev/null 2>&1
qd GET /
curl -sS --noproxy '*' http://127.0.0.1:16333/readyz; echo
```

예상 출력:

<!-- lab: expect -->
```text
{"title":"qdrant - vector search engine","version":"1.19.1","commit":"6ab21cac18ebb6f4ae29102c7f8f5cc11affd5de"}
all shards are ready
```

`version`이 1.19.1이고 `/readyz`가 `all shards are ready`면 준비된 것입니다. 첫 실행은 이미지를 받느라 1분쯤 걸릴 수 있습니다.

### LAB 0-2. 컬렉션 만들고 포인트 6개 넣기

컬렉션 이름은 실행마다 새로 만듭니다. 벡터 이름 `dense`(4차원 Cosine)와 희소 벡터 이름 `lexical`(05강에서 씀)을 선언합니다.

```bash
C=$(qd_new)
qd PUT "/collections/$C" '{"vectors":{"dense":{"size":4,"distance":"Cosine"}},"sparse_vectors":{"lexical":{}}}'
qd PUT "/collections/$C/points?wait=true" '{"points":[
  {"id":1,"vector":{"dense":[1,0,0,0],"lexical":{"indices":[0],"values":[4]}},"payload":{"tenant":"alpha","doc":"a1","rating":5}},
  {"id":2,"vector":{"dense":[0.8,0.6,0,0],"lexical":{"indices":[0],"values":[6]}},"payload":{"tenant":"alpha","doc":"a2","rating":4}},
  {"id":3,"vector":{"dense":[0.6,0.8,0,0],"lexical":{"indices":[0],"values":[3]}},"payload":{"tenant":"beta","doc":"b1","rating":3}},
  {"id":4,"vector":{"dense":[0,1,0,0],"lexical":{"indices":[0],"values":[5]}},"payload":{"tenant":"alpha","doc":"a3","rating":2}},
  {"id":5,"vector":{"dense":[-0.6,0.8,0,0],"lexical":{"indices":[0],"values":[2]}},"payload":{"tenant":"beta","doc":"b2","rating":1}},
  {"id":6,"vector":{"dense":[-1,0,0,0],"lexical":{"indices":[0],"values":[1]}},"payload":{"tenant":"beta","doc":"b3","rating":0}}
]}'
qd POST "/collections/$C/points/count" '{"exact":true}'
```

예상 출력:

<!-- lab: expect -->
```text
{"result":true,"status":"ok"}
{"result":{"operation_id":1,"status":"completed"},"status":"ok"}
{"result":{"count":6},"status":"ok"}
```

컬렉션 생성은 `true`, 쓰기는 `completed`, 정확한 개수는 6입니다.

### LAB 0-3. 유사도 검색과 필터

```bash
qd POST "/collections/$C/points/query" '{"query":[1,0,0,0],"using":"dense","limit":6}' \
  | jq -c '[.result.points[] | {id, score}]'
qd POST "/collections/$C/points/query" '{"query":[1,0,0,0],"using":"dense","limit":6,
  "filter":{"must":[{"key":"tenant","match":{"value":"alpha"}}]}}' | jq -c '[.result.points[].id]'
```

예상 출력:

<!-- lab: expect -->
```text
[{"id":1,"score":1.0},{"id":2,"score":0.8},{"id":3,"score":0.6},{"id":4,"score":0.0},{"id":5,"score":-0.6},{"id":6,"score":-1.0}]
[1,2,4]
```

3-2의 손계산과 같습니다. 필터 결과는 1,2,4입니다. 필터는 유사도 순서를 바꾸지 않고 후보만 줄입니다.

### LAB 0-4. 포인트와 컬렉션 상태 읽기

```bash
qd POST "/collections/$C/points" '{"ids":[2],"with_payload":true,"with_vector":true}' | jq -cS '.result'
qd GET "/collections/$C" | jq -c '.result | {status, optimizer_status, points_count, segments_count,
  vectors: .config.params.vectors, shard_number: .config.params.shard_number}'
```

예상 출력:

<!-- lab: expect -->
```text
[{"id":2,"payload":{"doc":"a2","rating":4,"tenant":"alpha"},"vector":{"dense":[0.8,0.6,0.0,0.0],"lexical":{"indices":[0],"values":[6.0]}}}]
{"status":"green","optimizer_status":"ok","points_count":6,"segments_count":2,"vectors":{"dense":{"size":4,"distance":"Cosine"}},"shard_number":1}
```

- `jq -S`는 키를 알파벳순으로 정렬합니다. Qdrant는 벡터 이름의 순서를 보장하지 않아(실측에서 `dense`와 `lexical` 순서가 실행마다 바뀜) 비교하려면 정렬해야 합니다.
- 포인트 2의 벡터는 넣은 값 그대로입니다(길이가 이미 1이라 Cosine 정규화로 바뀌지 않음, 01강).
- `status: green`은 옵티마이저가 할 일이 없다는 뜻입니다. `segments_count`가 1이 아닌 이유는 Qdrant가 CPU 수만큼 세그먼트를 미리 나눠 두기 때문입니다(이 컨테이너는 2CPU, 03강).
- `shard_number: 1` — 단일 노드에서도 샤드는 하나 있습니다.

### LAB 0-5. 통합 점검 스크립트

같은 6개 포인트로 생성→조회→필터→갱신→삭제·복구→오류 세 가지를 한 번에 확인하는 Python 스크립트가 있습니다([labs/README.md](../labs/README.md)). 강의 블록과 별개로 새 컬렉션을 만듭니다.

```bash
OUT=$(mktemp)
python3 -B search/qdrant/labs/qdrant_lab.py --run --base-url http://127.0.0.1:16333 --scenario all > "$OUT"
jq -r 'select(.result) | .result' "$OUT" | sort | uniq -c
jq -r 'select(.mode == "LOCAL_ENGINE_PASS") | "\(.mode) 요청 \(.requests)개"' "$OUT"
```

예상 출력:

<!-- lab: expect -->
```text
     82 PASS
LOCAL_ENGINE_PASS 요청 41개
```

검사 항목이 모두 `PASS`이고 마지막 줄이 `LOCAL_ENGINE_PASS`면 개수·ID·점수·필터가 모두 기대값과 같다는 뜻입니다. 각 줄의 `stage`·`expected`·`observed`를 보려면 `| jq -c 'select(.stage)'`로 걸러 봅니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| Qdrant는 임베딩을 만들지 않음 | 저장·검색 엔진이고 모델이 아님(Cloud Inference는 별도 유료 기능) | 임베딩은 앱에서 만들어 넣음. 이 코스는 손으로 계산 가능한 작은 벡터를 씀 |
| 컬렉션의 벡터 차원·거리 함수는 만든 뒤 바꿀 수 없음 | 저장 형식과 인덱스가 차원·거리에 묶임 | 새 컬렉션을 만들어 다시 넣고 별칭으로 전환(06강) |
| 이 LAB은 인증·TLS가 없음 | 학습용으로 loopback에만 공개 | 실제 데이터 금지. API 키는 06강, 운영은 TLS·JWT 권한 추가 |
| 단일 노드는 복제본이 없음 | `replication_factor: 1` | 노드 장애 대비는 07강의 3노드에서 확인 |
| 포인트 6개로는 HNSW가 쓰이지 않음 | 세그먼트가 `full_scan_threshold`(기본 10,000KB)보다 작으면 풀 스캔 | 인덱스 동작은 04강에서 2만 개로 확인 |
| 컬렉션 정보의 `points_count`는 근사값 | 세그먼트별 값을 더한 값이라 삭제 직후 등에는 어긋날 수 있음 | 정확한 수는 `points/count`에 `"exact":true` |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `lab_up`이 60초 안에 끝나지 않음 | 이미지 다운로드 중, 포트 16333 충돌 | `$QDC logs --tail 50 qdrant`, `ss -ltnp \| grep 16333` |
| `curl: (7) Failed to connect` | 컨테이너가 꺼짐 | `$QDC ps` |
| 프록시를 거쳐 403·502 | 환경 변수 `HTTPS_PROXY`가 localhost에도 적용 | `qd` 함수처럼 `curl --noproxy '*'` |
| `Not found: Collection ... doesn't exist` | 다른 터미널이라 `$C`가 비어 있음 | `echo $C`, `qd GET /collections` |
| 검색 결과가 0개 | 필터 값의 타입·철자 불일치(02강) | 필터를 빼고 같은 쿼리, `points/scroll`로 페이로드 확인 |

## 확인 문제

1. 포인트를 구성하는 세 가지는 무엇이고, 그중 필터에 쓰는 것은 무엇입니까?

<details><summary>답</summary>

ID, 벡터(이름별로 여러 개), 페이로드. 필터는 페이로드 조건을 씁니다.

</details>

2. LAB 0-4에서 포인트 6개짜리 컬렉션의 `segments_count`가 1보다 큰 이유는?

<details><summary>답</summary>

Qdrant는 `default_segment_number: 0`이면 CPU 수에 맞춰 세그먼트를 미리 여러 개 만들어 병렬로 검색합니다. 이 컨테이너는 2CPU라 세그먼트가 2개입니다.

</details>

3. 쿼리 `[0,1,0,0]`(dense)로 검색하면 어떤 순서가 나와야 합니까? 손으로 계산하세요.

<details><summary>답</summary>

두 번째 값이 점수입니다. 4(1) → 3·5(0.8) → 2(0.6) → 1·6(0). 동점끼리 순서는 보장되지 않습니다.

</details>

4. `wait=true`와 `wait=false` 쓰기 응답은 각각 무엇을 뜻합니까?

<details><summary>답</summary>

`wait=true`는 세그먼트 적용까지 끝난 뒤 `completed`, `wait=false`는 WAL에 기록하고 바로 `acknowledged`. 후자는 직후 검색에 아직 안 보일 수 있습니다(03강).

</details>
