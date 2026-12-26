# 01. 벡터·거리 함수 딥다이브 — 무엇을 "가깝다"고 부르나

[← 00 전체 구조](00-overview-first-search.md) · [학습 순서](../learning-path.md) · [다음: 02 페이로드·필터 →](02-payload-filter.md)

[용어 사전](../glossary.md) · [공식 문서: Vectors](https://qdrant.tech/documentation/manage-data/vectors/) · [Collections](https://qdrant.tech/documentation/manage-data/collections/)

같은 문서와 검색어를 비교해도 **거리 함수**에 따라 검색 순위가 달라집니다. 예를 들어 `Cosine`은 벡터 길이를 1로 맞춰 저장하고 방향을 비교합니다. 같은 데이터로 계산 방식을 바꿔 순위가 어떻게 달라지는지 확인합니다.

이 강의를 마치면:

- 같은 세 점을 `Cosine`·`Dot`·`Euclid`·`Manhattan`으로 검색해 순위가 왜 다른지 설명합니다.
- named vector를 선언하고 `using`으로 골라 검색합니다.
- 차원 오류·없는 벡터 이름 오류를 재현하고 HTTP 상태 코드로 구분합니다.
- 멀티벡터 MaxSim 점수를 손으로 계산하고 실제 점수와 맞춥니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 차원(size) | 좌표 칸 수 | 벡터 하나를 이루는 숫자의 개수. 같은 컬렉션에서 같은 이름을 쓰는 벡터는 차원이 같습니다. |
| Cosine | 방향만 비교 | 두 벡터 사이 각도의 코사인. 길이를 무시. 1이 가장 가까움 |
| Dot | 방향 × 길이 | 내적. 길이가 길수록 점수가 큼. 큰 값이 가까움 |
| Euclid | 자로 잰 거리 | 직선 거리. 작은 값이 가까움 |
| Manhattan | 바둑판 길로 잰 거리 | 각 칸 차이의 절댓값 합. 작은 값이 가까움 |
| 정규화(normalization) | 길이를 1로 맞추기 | `Cosine` 컬렉션은 쓰기 때 벡터를 길이 1로 바꿔 저장하고, 검색 때 내적만 계산 |
| named vector | 카드에 사진·글 두 칸 | 한 포인트에 이름별로 다른 벡터. 이름마다 차원·거리 함수가 따로 |
| 밀집 벡터(dense) | 모든 칸이 찬 배열 | 일반 임베딩. `[0.1, -0.3, ...]` |
| 희소 벡터(sparse) | 0이 아닌 칸만 적은 메모 | `{"indices":[...],"values":[...]}`. BM25·SPLADE 같은 단어 가중치 표현 |
| 멀티벡터(multivector) | 카드 한 장에 사진 여러 장 | 포인트 하나에 같은 차원 벡터 여러 행. ColBERT 같은 late interaction용 |
| MaxSim | 행마다 가장 닮은 짝 찾기 | 쿼리 행마다 문서 행 중 최댓값을 골라 더한 점수 |
| datatype | 숫자 저장 크기 | `float32`(기본, 4바이트) · `float16`(2바이트) · `uint8`(1바이트, 0~255 정수) |

## 2. 구조

### 2-1. 물리 구조

벡터는 세그먼트 디렉터리 안에 **벡터 이름별 하위 디렉터리**로 저장됩니다. LAB 1-3에서 실제 목록을 봅니다.

**그림 1-1. 물리 구조: 세그먼트 하나 안의 벡터 저장 위치**

```mermaid
flowchart TB
    subgraph CT["컨테이너 qdrant"]
        subgraph SEG["/qdrant/storage/collections/C/0/segments/UUID"]
            SJ[("segment.json<br/>이름별 차원·거리·저장 형식")]
            VT[("vector_storage-text<br/>float32 연속 배열")]
            VI[("vector_storage-image<br/>uint8 연속 배열")]
            VK[("vector_storage-kw<br/>희소 벡터 저장")]
            IK[("vector_index-kw<br/>희소 역인덱스")]
            PS[("payload_storage<br/>JSON")]
        end
        P["qdrant 프로세스"]
    end
    P -->|"쓰기·읽기"| VT
    P -->|"쓰기·읽기"| VI
    P -->|"쓰기"| VK
    P -->|"검색"| IK
    P -->|"설정 읽기"| SJ
    P -->|"쓰기·읽기"| PS
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class P proc
    class SJ,VT,VI,VK,IK,PS store
```

| 구성 요소 | 하는 일 |
| --- | --- |
| `vector_storage-<이름>` | 밀집 벡터를 `포인트 수 × 차원 × 바이트` 크기 배열로 저장. 이름 없는 기본 벡터는 `vector_storage` |
| `vector_index-<희소 이름>` | 희소 벡터의 역인덱스(차원 번호 → 그 차원이 0이 아닌 포인트 목록). 밀집 벡터의 HNSW는 `vector_index-<이름>`에 생김(04강) |
| `segment.json` | 이 세그먼트가 가진 벡터 이름·차원·거리·저장 형식 |

### 2-2. 논리 구조

**그림 1-2. 논리 구조: 포인트 하나가 가질 수 있는 벡터**

```mermaid
flowchart LR
    PT["포인트 id=1"] -->|"이름 text"| D["밀집 벡터<br/>size 4 · Cosine"]
    PT -->|"이름 image"| U["밀집 벡터<br/>size 2 · Euclid · uint8"]
    PT -->|"이름 kw"| S["희소 벡터<br/>indices · values"]
    PT -->|"이름 late"| M["멀티벡터<br/>행 N × size 2 · MaxSim"]
    Q["쿼리 + using"] -.->|"이름 하나 고름"| PT
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class Q ext
```

- 한 번의 기본 검색은 **이름 하나**만 씁니다(`using`). 여러 이름을 섞는 것은 05강의 prefetch·fusion입니다.
- 포인트마다 모든 이름을 채울 필요는 없습니다. 비어 있는 이름으로 검색하면 그 포인트는 후보에서 빠집니다.

### 2-3. 거리 함수 공식

| 거리 | 점수 계산(쿼리 q, 문서 d) | 가까울수록 | 쓰는 곳 |
| --- | --- | --- | --- |
| `Cosine` | q·d / (‖q‖‖d‖) | 큼(최대 1) | 대부분의 문장 임베딩 |
| `Dot` | q·d | 큼 | 길이에 의미가 있는 벡터, 이미 정규화된 임베딩 |
| `Euclid` | √Σ(qᵢ−dᵢ)² | 작음(최소 0) | 이미지·좌표 특징 |
| `Manhattan` | Σ abs(qᵢ−dᵢ) | 작음 | 이상치에 덜 민감한 거리 |

## 3. 동작 흐름

### 3-1. Cosine 컬렉션에 쓰고 검색할 때

**그림 1-3. 동작 흐름: Cosine 정규화와 검색**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant A as REST API
    participant V as 컬렉션 설정 검사
    participant G as 세그먼트
    C->>A: upsert {"text":[3,4,0,0]}
    A->>V: 이름 text 있음? 차원 4 맞음?
    alt 이름 없음 또는 차원 다름
        V-->>C: 400 Wrong input
    else 통과
        V->>G: 길이 5로 나눠 [0.6,0.8,0,0] 저장
        A-->>C: completed
    end
    C->>A: query [1,0,0,0] using text
    A->>V: 차원 확인 후 쿼리도 정규화
    V->>G: 저장된 벡터와 내적
    G-->>C: id=1, score=0.6
```

1. 차원과 이름은 **요청을 받는 순간** 검사합니다. 틀리면 아무것도 저장되지 않습니다.
2. `Cosine`은 쓰기 때 정규화해 두므로 검색 때는 내적만 계산합니다. 그래서 `with_vector`로 읽으면 넣은 값과 다른 `[0.6, 0.8, 0, 0]`이 나옵니다.
3. 쓰기 때 `uint8`은 0~255 범위로 자르고 소수점을 버립니다(LAB 1-3).

## 4. 기능 한눈에

| 하고 싶은 것 | 요청 본문 |
| --- | --- |
| 이름 없는 벡터 하나 | `{"vectors":{"size":4,"distance":"Cosine"}}` |
| named vector 여러 개 | `{"vectors":{"text":{...},"image":{...}}}` |
| 희소 벡터 | `{"sparse_vectors":{"kw":{}}}` (IDF 보정은 `{"modifier":"idf"}`) |
| 멀티벡터 | `{"vectors":{"late":{"size":2,"distance":"Dot","multivector_config":{"comparator":"max_sim"}}}}` |
| 작은 저장 형식 | 벡터 설정에 `"datatype":"float16"` 또는 `"uint8"` |
| 이름 골라 검색 | `{"query":[...],"using":"text"}` |
| 저장된 벡터 보기 | `POST /collections/C/points` + `"with_vector":true` |
| 이름 추가·삭제(1.19) | `PUT`·`DELETE /collections/C/vectors/{name}` ([공식](https://qdrant.tech/documentation/manage-data/collections/#update-collection-parameters)) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　벡터 길이와 거리 함수 → 같은 후보들의 순위 변화

1. **Skydive에 요청** “이 실습에서 ‘벡터 길이와 거리 함수’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 1-1. 같은 세 점, 네 가지 거리’입니다.
3. **결과 확인** **같은 후보들의 순위 변화**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 쿼리 &#91;1,1&#93;, A=&#91;1,0&#93;, B=&#91;3,3&#93;일 때 Cosine과 Dot의 1등은 각각 누구입니까?

실행기 계획 · 출력 대조 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00강 LAB 0-1](00-overview-first-search.md#lab-0-1-서버-띄우기)로 서버를 띄운 터미널에서 진행합니다. 처음이면 `source search/qdrant/labs/env.sh && lab_up`부터 실행합니다.

### LAB 1-1. 같은 세 점, 네 가지 거리

쿼리 `[1,0]`, A=`[1,0]`, B=`[2,0]`, C=`[0,1]`을 거리 함수만 바꾼 컬렉션 네 개에 넣습니다. 먼저 손으로 계산합니다.

| 거리 | A | B | C | 예상 순위 |
| --- | --- | --- | --- | --- |
| Cosine | 1 | 1 | 0 | A·B 동점 → C |
| Dot | 1 | 2 | 0 | B → A → C |
| Euclid | 0 | 1 | 1.414 | A → B → C |
| Manhattan | 0 | 1 | 2 | A → B → C |

```bash
P=$(qd_new)
for d in Cosine Dot Euclid Manhattan; do
  qd PUT "/collections/${P}_$d" "{\"vectors\":{\"size\":2,\"distance\":\"$d\"}}" > /dev/null
  qd PUT "/collections/${P}_$d/points?wait=true" '{"points":[
    {"id":1,"vector":[1,0],"payload":{"name":"A"}},
    {"id":2,"vector":[2,0],"payload":{"name":"B"}},
    {"id":3,"vector":[0,1],"payload":{"name":"C"}}]}' > /dev/null
  printf '%-9s ' "$d"
  qd POST "/collections/${P}_$d/points/query" '{"query":[1,0],"limit":3,"with_payload":true}' \
    | jq -r '.result.points | reduce .[] as $p ([]; if length > 0 and .[-1].s == $p.score
        then .[-1].n += [$p.payload.name] else . + [{s: $p.score, n: [$p.payload.name]}] end)
        | map("\(.n | sort | join("·"))=\(.s)") | join(" → ")'
done
```

예상 출력:

<!-- lab: expect -->
```text
Cosine    A·B=1.0 → C=0.0
Dot       B=2.0 → A=1.0 → C=0.0
Euclid    A=0.0 → B=1.0 → C=1.4142135
Manhattan A=0.0 → B=1.0 → C=2.0
```

- Cosine에서 A와 B는 둘 다 1.0입니다. 방향이 같으면 길이는 상관없습니다. 동점끼리는 서버가 돌려주는 순서가 실행마다 바뀔 수 있어서, 위 명령은 같은 점수를 `A·B`처럼 한 칸에 묶어 이름순으로 보여 줍니다.
- Dot은 길이가 긴 B가 1등입니다. 정규화하지 않은 임베딩을 Dot으로 검색하면 "길이가 긴 문서"가 위로 올라오는 이유입니다.
- Euclid·Manhattan은 **작을수록** 가깝고, Qdrant는 이 경우 오름차순으로 돌려줍니다.

### LAB 1-2. Cosine은 저장 값을 바꾼다

```bash
qd POST "/collections/${P}_Cosine/points" '{"ids":[2],"with_vector":true}' | jq -c '.result[0].vector'
qd POST "/collections/${P}_Dot/points" '{"ids":[2],"with_vector":true}' | jq -c '.result[0].vector'
```

예상 출력:

<!-- lab: expect -->
```text
[1.0,0.0]
[2.0,0.0]
```

같은 `[2,0]`을 넣었지만 Cosine 컬렉션은 `[1.0,0.0]`을 돌려줍니다. 원래 길이가 필요하면(예: 나중에 Dot으로 다시 계산) Cosine 컬렉션에서 꺼내 쓸 수 없습니다.

### LAB 1-3. named vector와 저장 형식

`text`(4차원 Cosine)와 `image`(2차원 Euclid, uint8), 희소 `kw` 세 이름을 가진 컬렉션입니다. 포인트 3은 `text`만 넣습니다.

```bash
N=$(qd_new named)
qd PUT "/collections/$N" '{"vectors":{"text":{"size":4,"distance":"Cosine"},
  "image":{"size":2,"distance":"Euclid","datatype":"uint8"}},"sparse_vectors":{"kw":{}}}'
qd PUT "/collections/$N/points?wait=true" '{"points":[
  {"id":1,"vector":{"text":[3,4,0,0],"image":[10,1],"kw":{"indices":[7],"values":[1.5]}}},
  {"id":2,"vector":{"text":[0,1,0,0],"image":[300,1.7]}},
  {"id":3,"vector":{"text":[0,0,1,0]}}]}' | jq -r .result.status
qd POST "/collections/$N/points" '{"ids":[1,2,3],"with_vector":true}' | jq -cS '.result[] | {id, vector}'
echo '--- image로 검색(포인트 3은 image가 없어 빠짐)'
qd POST "/collections/$N/points/query" '{"query":[250,0],"using":"image","limit":3}' | jq -c '[.result.points[].id]'
echo '--- 세그먼트 디렉터리'
qdx "ls /qdrant/storage/collections/$N/0/segments/*/ | sort -u | grep -v '^/' | grep ."
```

예상 출력:

<!-- lab: expect -->
```text
{"result":true,"status":"ok"}
completed
{"id":1,"vector":{"image":[10.0,1.0],"kw":{"indices":[7],"values":[1.5]},"text":[0.6,0.8,0.0,0.0]}}
{"id":2,"vector":{"image":[255.0,1.0],"text":[0.0,1.0,0.0,0.0]}}
{"id":3,"vector":{"text":[0.0,0.0,1.0,0.0]}}
--- image로 검색(포인트 3은 image가 없어 빠짐)
[2,1]
--- 세그먼트 디렉터리
payload_index
payload_storage
segment.json
vector_index-kw
vector_storage-image
vector_storage-kw
vector_storage-text
version.info
```

읽는 법:

- 포인트 1의 `text`는 `[3,4,0,0]` → `[0.6,0.8,0,0]`으로 정규화됐습니다.
- 포인트 2의 `image`는 `[300, 1.7]`을 넣었지만 `[255, 1]`로 저장됐습니다. uint8은 0~255로 자르고 소수점을 버립니다. 이미 0~255 정수로 만든 임베딩에만 씁니다.
- image 검색 `[250,0]`의 결과는 2,1입니다. 저장된 `[255,1]`(포인트 2)이 `[10,1]`(포인트 1)보다 가깝습니다. 포인트 3은 `image`가 없으므로 결과에 없습니다.
- 디렉터리에 `vector_storage-text`, `vector_storage-image`, `vector_storage-kw`, `vector_index-kw`가 이름별로 따로 있습니다.

### LAB 1-4. 쓰기·검색 오류 구분

```bash
echo '--- 1) 차원이 다른 쓰기'
qd_code PUT "/collections/$N/points?wait=true" '{"points":[{"id":9,"vector":{"text":[1,0,0]}}]}'
echo '--- 2) 없는 이름으로 검색'
qd_code POST "/collections/$N/points/query" '{"query":[1,0,0,0],"using":"title"}'
echo '--- 3) named vector 컬렉션에서 using 빠뜨림'
qd_code POST "/collections/$N/points/query" '{"query":[1,0,0,0]}'
echo '--- 4) 없는 컬렉션'
qd_code POST "/collections/${N}_nope/points/query" '{"query":[1,0,0,0]}'
echo '--- 실패한 쓰기는 남지 않음'
qd POST "/collections/$N/points/count" '{"exact":true}' | jq -c .result
```

예상 출력:

<!-- lab: expect -->
```text
--- 1) 차원이 다른 쓰기
HTTP 400 Wrong input: Vector dimension error: expected dim: 4, got 3 for vector 'text'
--- 2) 없는 이름으로 검색
HTTP 400 Wrong input: Not existing vector name error: title
--- 3) named vector 컬렉션에서 using 빠뜨림
HTTP 400 Wrong input: Not existing vector name error:
--- 4) 없는 컬렉션
HTTP 404 Not found: Collection `efl_qdrant_d30d43d43083b1147d80d833b7c816fa_named_nope` doesn't exist!
--- 실패한 쓰기는 남지 않음
{"count":3}
```

- 1~3은 모두 **400 Wrong input**입니다. 요청 형식이 틀렸으니 다시 보내도 같은 결과입니다. 재시도하지 말고 요청을 고칩니다.
- 3번 문구의 이름이 빈칸인 것은 "이름 없는 기본 벡터"를 찾았다는 뜻입니다. named vector만 있는 컬렉션은 항상 `using`이 필요합니다.
- 4번은 **404**입니다. 컬렉션 이름이나 별칭(06강)을 확인합니다.
- 개수는 여전히 3입니다. 400으로 거부된 쓰기는 아무것도 바꾸지 않습니다.

### LAB 1-5. 멀티벡터와 MaxSim

문서 1은 행 두 개 `[1,0]`, `[0,1]`, 문서 2는 행 하나 `[1,0]`입니다. 쿼리도 두 행 `[1,0]`, `[0,1]`입니다.

| 문서 | 쿼리 행 `[1,0]`의 최댓값 | 쿼리 행 `[0,1]`의 최댓값 | MaxSim 합 |
| --- | --- | --- | --- |
| 1 | max(1, 0) = 1 | max(0, 1) = 1 | 2 |
| 2 | max(1) = 1 | max(0) = 0 | 1 |

```bash
M=$(qd_new multi)
qd PUT "/collections/$M" '{"vectors":{"late":{"size":2,"distance":"Dot",
  "multivector_config":{"comparator":"max_sim"},"hnsw_config":{"m":0}}}}' > /dev/null
qd PUT "/collections/$M/points?wait=true" '{"points":[
  {"id":1,"vector":{"late":[[1.0,0.0],[0.0,1.0]]}},
  {"id":2,"vector":{"late":[[1.0,0.0]]}}]}' | jq -r .result.status
qd POST "/collections/$M/points/query" '{"query":[[1.0,0.0],[0.0,1.0]],"using":"late","limit":2}' \
  | jq -c '[.result.points[] | {id, score}]'
echo '--- 함정: 두 행짜리 정수 배열'
qd_code POST "/collections/$M/points/query" '{"query":[[1,0],[0,1]],"using":"late","limit":2}'
```

예상 출력:

<!-- lab: expect -->
```text
completed
[{"id":1,"score":2.0},{"id":2,"score":1.0}]
--- 함정: 두 행짜리 정수 배열
HTTP 400 Wrong input: Conversion between sparse and regular vectors failed
```

- 점수 2와 1은 표의 손계산과 같습니다.
- `"hnsw_config":{"m":0}`은 이 이름에 HNSW를 만들지 않는 설정입니다. 멀티벡터는 보통 1단계 후보를 다른 벡터로 뽑고 재순위에만 쓰기 때문입니다(05강 LAB 5-4).
- **함정(1.19.1 실측):** 행이 정확히 2개인 정수 배열 `[[1,0],[0,1]]`은 희소 벡터 `{indices:[1,0], values:[0,1]}`로도 읽혀 거부됩니다. 행이 1개거나 3개 이상이면 통과해서 더 헷갈립니다. 멀티벡터는 `1.0`처럼 소수점을 붙여 보냅니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 차원·거리 함수는 컬렉션 생성 뒤 못 바꿈 | 저장 배열과 인덱스가 거기에 묶임 | 새 컬렉션 + 다시 넣기 + 별칭 전환(06강). 1.19부터는 이름 추가·삭제로 새 모델을 옆에 붙이는 방법도 있음 |
| 차원이 같아도 다른 모델의 벡터는 비교 불가 | 모델마다 좌표의 뜻이 다름. Qdrant는 차원만 검사 | 벡터 이름에 모델과 버전을 넣고(`text_e5_v2`) 섞지 않음 |
| Cosine은 원래 길이를 버림 | 쓰기 때 정규화 | 길이가 필요하면 Dot으로 저장하고 앱에서 정규화 |
| uint8은 범위를 자르고 소수점을 버림 | 1바이트 정수 | 이미 양자화된 정수 임베딩에만. 일반 float 임베딩은 양자화(04강)를 씀 |
| float16은 유효 자릿수가 약 3자리 | 2바이트 부동소수점 | 메모리 절반이 필요할 때, recall을 먼저 측정 |
| 동점끼리 순서 보장 없음 | 세그먼트별 결과를 합치는 순서에 따라 다름 | 비교는 집합으로 하거나 페이로드로 2차 정렬 |
| 희소 벡터 값은 Qdrant가 만들지 않음 | 토크나이저·가중치 모델은 앱 몫 | BM25는 `modifier: idf` + 앱의 단어 빈도, SPLADE는 모델 출력 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `Vector dimension error: expected dim: N, got M` | 모델 바뀜·잘린 배열 | `qd GET /collections/C \| jq .result.config.params.vectors` |
| `Not existing vector name error: ` (이름 빈칸) | named vector 컬렉션에 `using` 없음 | 요청에 `"using":"이름"` 추가 |
| `Conversion between sparse and regular vectors failed` | 두 행짜리 정수 멀티벡터 | 값을 `1.0`처럼 소수로 |
| Cosine 점수가 모두 비슷하게 높음 | 임베딩이 원래 한쪽으로 몰려 있음(모델 특성) | 점수 절댓값 대신 순위·recall로 평가 |
| Dot 결과에 긴 문서만 나옴 | 정규화 안 된 벡터 | Cosine으로 바꾸거나 넣기 전에 정규화 |

## 확인 문제

1. 쿼리 `[1,1]`, A=`[1,0]`, B=`[3,3]`일 때 Cosine과 Dot의 1등은 각각 누구입니까?

<details><summary>답</summary>

Cosine: B(방향이 같아 1.0, A는 0.707). Dot: B(6 > 1). 둘 다 B지만 Cosine에서 B의 길이는 점수에 영향이 없습니다.

</details>

2. Cosine 컬렉션에서 `with_vector`로 읽은 값이 넣은 값과 다른 이유는?

<details><summary>답</summary>

쓰기 때 길이 1로 정규화해 저장하기 때문입니다. 검색 때 내적만 계산하려는 최적화입니다.

</details>

3. LAB 1-4의 1~3번 오류를 클라이언트가 자동 재시도하면 안 되는 이유는?

<details><summary>답</summary>

400은 요청 내용이 틀렸다는 뜻이라 같은 요청은 항상 같은 이유로 실패합니다. 재시도는 부하만 늘립니다. 타임아웃·503처럼 일시적인 오류만 재시도합니다.

</details>

4. 멀티벡터 문서 `[[1,0],[1,0]]`과 쿼리 `[[1,0],[0,1]]`의 MaxSim 점수는?

<details><summary>답</summary>

쿼리 행 `[1,0]` → max(1,1)=1, `[0,1]` → max(0,0)=0, 합 1.

</details>
