# 02. 페이로드·필터·페이로드 인덱스 딥다이브 — 후보 자격을 정하는 조건

[← 01 벡터·거리](01-vectors-distance.md) · [학습 순서](../learning-path.md) · [다음: 03 쓰기 경로·저장 →](03-write-path-storage.md)

[용어 사전](../glossary.md) · [공식 문서: Payload](https://qdrant.tech/documentation/manage-data/payload/) · [Filtering](https://qdrant.tech/documentation/search/filtering/) · [Indexing](https://qdrant.tech/documentation/manage-data/indexing/)

우리 팀 문서만 검색하려면 문서와 함께 저장한 팀 정보에 조건을 겁니다. 이 추가 정보가 **페이로드**입니다. 값이 같아 보여도 숫자와 문자열은 구별됩니다. 필터가 기대대로 동작하는지 확인한 뒤 자주 찾는 항목에 인덱스를 만듭니다.

이 강의를 마치면:

- `must`·`should`·`must_not`·`range`·`match any`로 조건을 쓰고 결과 ID를 손으로 먼저 맞힙니다.
- 숫자 `2`와 문자열 `"2"`가 서로 다른 값이라 0건이 나오는 사건을 재현합니다.
- 배열 안 객체 조건에서 `nested`가 필요한 경우를 구분합니다.
- 필드 없음·`null`·`[]`·`""`가 `is_empty`·`is_null`에서 어떻게 나뉘는지 진리표로 확인합니다.
- 페이로드 인덱스를 만들고 `facet`·`order_by`를 실행합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 페이로드(payload) | 카드 뒷면 메모 | 문서에 붙인 팀 이름이나 상품 색상 같은 추가 정보. JSON으로 저장하고 `offers[].color`처럼 경로를 지정해 검색합니다. |
| 필터(filter) | 입장 조건 | `{"must":[...],"should":[...],"must_not":[...]}`. 조건을 통과한 포인트만 유사도 순위에 들어감 |
| `match` | 값이 같나 | `{"value":x}` 정확히 같음, `{"any":[...]}` 하나라도, `{"except":[...]}` 그 외 |
| `range` | 범위 안인가 | `gt`·`gte`·`lt`·`lte`. 숫자(그리고 `datetime_range`는 시각) |
| `nested` | 같은 줄 안에서 | 배열 속 객체 하나가 여러 조건을 **동시에** 만족해야 할 때 |
| `is_empty` | 비어 있나 | 필드 없음·`null`·`[]`이면 참 |
| `is_null` | null인가 | 값이 `null`(배열 안 `null` 포함)이면 참 |
| 페이로드 인덱스 | 책 뒤 찾아보기 | 필드 하나의 값 → 포인트 목록. `keyword`·`integer`·`float`·`bool`·`geo`·`datetime`·`text`·`uuid` |
| 선택도(selectivity) | 얼마나 좁히나 | 조건을 통과하는 포인트 비율. 낮을수록(좁을수록) 필터가 먼저 실행됨 |
| `facet` | 값별 개수 세기 | 인덱스된 필드의 값마다 포인트 수. 화면의 "카테고리(12)" 같은 것 |
| `order_by` | 페이로드로 줄 세우기 | `scroll`에서 숫자·시각 필드로 정렬. 유사도 검색과 다른 기능 |

## 2. 구조

### 2-1. 물리 구조

**그림 2-1. 물리 구조: 세그먼트 안의 페이로드 저장과 인덱스**

```mermaid
flowchart TB
    subgraph CT["컨테이너 qdrant"]
        P["qdrant 프로세스"]
        subgraph SEG["segments/UUID"]
            PS[("payload_storage<br/>page_0.dat · tracker.dat<br/>JSON 원문, mmap")]
            subgraph PI["payload_index"]
                CFG[("config.json<br/>인덱스된 필드 목록")]
                MAP[("…-rating-map<br/>값 → 포인트")]
                NUM[("…-rating-numeric<br/>정렬된 숫자")]
                NUL[("…-rating-null<br/>null 위치")]
            end
        end
    end
    P -->|"쓰기 때 원문 저장"| PS
    P -->|"쓰기 때 인덱스 갱신"| MAP
    P -->|"range · order_by"| NUM
    P -->|"is_null"| NUL
    P -->|"인덱스 없는 필드는 원문 읽어 검사"| PS
    P -->|"목록 읽기"| CFG
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class P proc
    class PS,CFG,MAP,NUM,NUL store
```

| 구성 요소 | 하는 일 |
| --- | --- |
| `payload_storage` | 페이로드 JSON 원문. 이 LAB 컬렉션은 `on_disk_payload: true`(기본)라 mmap 파일로 두고 필요한 페이지만 메모리에 올림 |
| `payload_index/*-map` | `match`용. `integer` 인덱스는 값 → 포인트 목록 |
| `payload_index/*-numeric` | `range`·`order_by`용 정렬 구조. `integer`·`float`·`datetime` 인덱스에만 생김 |
| `payload_index/*-null` | `is_null`·`is_empty`를 빠르게 판정 |

인덱스는 세그먼트마다 따로 있습니다. LAB 2-5에서 실제 파일 이름을 봅니다.

### 2-2. 논리 구조

**그림 2-2. 논리 구조: 필터 식의 구성**

```mermaid
flowchart LR
    F["filter"] -->|"모두 참"| MU["must"]
    F -->|"하나 이상 참"| SH["should"]
    F -->|"모두 거짓"| MN["must_not"]
    MU -->|"조건"| C1["key + match<br/>tenant = alpha"]
    MU -->|"조건"| C2["key + range<br/>rating ≥ 3"]
    SH -->|"조건"| C3["has_id [6]"]
    MN -->|"조건"| C4["is_empty doc"]
    MU -->|"중첩"| NE["nested key=offers<br/>안쪽 filter"]
    NE -->|"같은 원소에"| F2["color=red AND size=L"]
```

- 세 묶음은 AND로 합쳐집니다: `must` 전부 참 **그리고** `should` 중 하나 이상 참(`should`가 있을 때) **그리고** `must_not` 전부 거짓.
- 묶음 안에 다시 `filter`를 넣어 `(A OR B) AND C` 같은 식을 만듭니다.
- `nested`는 배열의 **각 원소 안에서** 안쪽 필터를 평가합니다. 일반 키 경로 `offers[].color`는 배열 전체를 펼쳐서 봅니다.

## 3. 동작 흐름

### 3-1. 필터가 있는 검색

**그림 2-3. 동작 흐름: 필터와 유사도 검색의 순서**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant Q as 쿼리 계획
    participant I as 페이로드 인덱스
    participant G as 세그먼트 벡터
    C->>Q: query + filter(tenant=alpha)
    Q->>I: 조건별 예상 개수(카디널리티) 추정
    alt 통과 포인트가 적음
        I-->>Q: 후보 ID 목록
        Q->>G: 그 후보만 전부 비교(풀 스캔)
    else 통과 포인트가 많음
        Q->>G: HNSW 탐색하며 노드마다 조건 검사
    end
    G-->>C: 조건을 통과한 상위 limit개
```

1. 쿼리 계획은 페이로드 인덱스로 "이 조건을 통과할 포인트가 몇 개쯤인가"를 먼저 추정합니다([고정 소스 `filtering.rs`](https://github.com/qdrant/qdrant/blob/6ab21cac18ebb6f4ae29102c7f8f5cc11affd5de/lib/segment/src/index/struct_payload_index/read_view/filtering.rs)).
2. 적으면 인덱스로 후보를 뽑아 전부 비교하고, 많으면 HNSW를 돌면서 노드마다 조건을 검사합니다. 인덱스가 없는 필드는 추정이 어려워 원문을 읽어야 하므로 느립니다.
3. 어느 경로든 **결과 집합은 같아야** 합니다. 인덱스는 속도를 바꾸지 정답을 바꾸지 않습니다(LAB 2-5).

### 3-2. 손으로 먼저 계산하기

00강의 6개 포인트(`tenant`, `rating`)로 LAB 2-1의 정답을 먼저 적습니다.

**필터에 넣을 데이터**

| ID | tenant | rating |
| --- | --- | --- |
| 1 | alpha | 5 |
| 2 | alpha | 4 |
| 3 | beta | 3 |
| 4 | alpha | 2 |
| 5 | beta | 1 |
| 6 | beta | 0 |

**각 조건을 통과하는 ID**

| 조건 | 결과 |
| --- | --- |
| ① alpha AND rating≥3 | 1, 2 |
| ② beta OR rating≥4 | 1, 2, 3, 5, 6 |
| ③ NOT alpha | 3, 5, 6 |
| ④ rating in {0,5} | 1, 6 |

ID 4는 alpha이지만 평점이 2라서 첫 번째 조건을 통과하지 못합니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 조건 |
| --- | --- |
| 값이 같음 | `{"key":"tenant","match":{"value":"alpha"}}` |
| 여러 값 중 하나 | `{"key":"rating","match":{"any":[0,5]}}` |
| 범위 | `{"key":"rating","range":{"gte":3}}` |
| ID로 제한 | `{"has_id":[1,6]}` |
| 비었나·null인가 | `{"is_empty":{"key":"note"}}`, `{"is_null":{"key":"note"}}` |
| 배열 속 같은 객체 | `{"nested":{"key":"offers","filter":{"must":[...]}}}` |
| 개수만 | `POST /collections/C/points/count` + `filter` |
| 필터만으로 순회 | `POST /collections/C/points/scroll` + `filter` |
| 인덱스 만들기 | `PUT /collections/C/index` `{"field_name":"tenant","field_schema":"keyword"}` |
| 값별 개수 | `POST /collections/C/facet` `{"key":"tenant"}` (인덱스 필요) |
| 페이로드 정렬 | `scroll` + `"order_by":{"key":"rating","direction":"desc"}` (숫자 인덱스 필요) |
| 페이로드 바꾸기 | `POST /collections/C/points/payload`(합치기), `PUT ...`(덮어쓰기), `POST .../payload/delete`(키 삭제) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　필터의 자료형과 중첩 조건 → 통과한 객체의 실제 속성

1. **Skydive에 요청** “이 실습에서 ‘필터의 자료형과 중첩 조건’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 2-1. must·should·must&#95;not’입니다.
3. **결과 확인** **통과한 객체의 실제 속성**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 상품 offers=&#91;{color:red,size:S},{color:blue,size:L}&#93;이 "red AND L" 펼친 조건을 통과하는 이유와 막는 방법은?

실행기 계획 · 출력 대조 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

서버가 떠 있는 터미널에서 진행합니다(처음이면 `source search/qdrant/labs/env.sh && lab_up`). `qd_fixture`는 00강 LAB 0-2와 같은 6개 포인트를 만듭니다.

### LAB 2-1. must·should·must_not

3-2 표의 ①~④를 실행합니다. 유사도와 상관없이 ID만 보려고 `scroll`을 씁니다(ID 순으로 나옴).

```bash
C=$(qd_new); qd_fixture "$C"
ids() { qd POST "/collections/$C/points/scroll" "{\"filter\":$1,\"limit\":10}" | jq -c '[.result.points[].id]'; }
echo "① $(ids '{"must":[{"key":"tenant","match":{"value":"alpha"}},{"key":"rating","range":{"gte":3}}]}')"
echo "② $(ids '{"should":[{"key":"tenant","match":{"value":"beta"}},{"key":"rating","range":{"gte":4}}]}')"
echo "③ $(ids '{"must_not":[{"key":"tenant","match":{"value":"alpha"}}]}')"
echo "④ $(ids '{"must":[{"key":"rating","match":{"any":[0,5]}}]}')"
echo "⑤ $(ids '{"must":[{"key":"tenant","match":{"value":"beta"}}],"should":[{"has_id":[1,6]}]}')"
```

예상 출력:

<!-- lab: expect -->
```text
completed
① [1,2]
② [1,2,3,5,6]
③ [3,5,6]
④ [1,6]
⑤ [6]
```

⑤는 `must`와 `should`가 함께 있으면 AND로 합쳐진다는 것을 보여 줍니다. beta(3,5,6) 중에서 ID가 1이나 6인 것 → 6만 남습니다.

### LAB 2-2. 타입이 다르면 0건

`rating`은 숫자입니다. 문자열 `"5"`로 찾으면 아무것도 나오지 않습니다. 오류가 아니라 **정상 응답 0건**이라 놓치기 쉽습니다.

```bash
echo "문자열 \"5\": $(ids '{"must":[{"key":"rating","match":{"value":"5"}}]}')"
echo "숫자 5:     $(ids '{"must":[{"key":"rating","match":{"value":5}}]}')"
qd POST "/collections/$C/points" '{"ids":[1],"with_payload":["rating"]}' | jq -c '.result[0].payload'
```

예상 출력:

<!-- lab: expect -->
```text
문자열 "5": []
숫자 5:     [1]
{"rating":5}
```

0건이 나오면 HNSW나 서버를 의심하기 전에 **원문 페이로드의 타입**을 먼저 봅니다. 마지막 줄처럼 ID로 읽으면 `5`(따옴표 없음)인 것이 보입니다. 같은 필드에 숫자와 문자열이 섞이지 않게 쓰는 쪽에서 막는 것이 근본 대처입니다.

### LAB 2-3. 배열 속 객체: 펼친 조건과 nested

상품 1은 (red, S)와 (blue, L) 두 옵션, 상품 2는 (red, L) 하나입니다. "빨간 L"이 있는 상품은 2뿐입니다.

```bash
N=$(qd_new nested)
qd PUT "/collections/$N" '{"vectors":{"size":2,"distance":"Dot"}}' > /dev/null
qd PUT "/collections/$N/points?wait=true" '{"points":[
  {"id":1,"vector":[1,0],"payload":{"offers":[{"color":"red","size":"S"},{"color":"blue","size":"L"}]}},
  {"id":2,"vector":[0,1],"payload":{"offers":[{"color":"red","size":"L"}]}}]}' > /dev/null
echo "펼친 조건(offers[].color=red AND offers[].size=L):"
qd POST "/collections/$N/points/scroll" '{"filter":{"must":[
  {"key":"offers[].color","match":{"value":"red"}},{"key":"offers[].size","match":{"value":"L"}}]}}' \
  | jq -c '[.result.points[].id]'
echo "nested(같은 옵션 안에서 red AND L):"
qd POST "/collections/$N/points/scroll" '{"filter":{"must":[{"nested":{"key":"offers","filter":{"must":[
  {"key":"color","match":{"value":"red"}},{"key":"size","match":{"value":"L"}}]}}}]}}' \
  | jq -c '[.result.points[].id]'
```

예상 출력:

<!-- lab: expect -->
```text
펼친 조건(offers[].color=red AND offers[].size=L):
[1,2]
nested(같은 옵션 안에서 red AND L):
[2]
```

펼친 조건은 상품 1도 통과시킵니다. 첫 옵션이 red, 둘째 옵션이 L이라 "배열 어딘가에 red가 있고, 어딘가에 L이 있다"가 참이기 때문입니다. 같은 원소가 두 조건을 모두 만족해야 하면 `nested`를 씁니다.

### LAB 2-4. 필드 없음·null·빈 배열·빈 문자열

```bash
E=$(qd_new empty)
qd PUT "/collections/$E" '{"vectors":{"size":2,"distance":"Dot"}}' > /dev/null
qd PUT "/collections/$E/points?wait=true" '{"points":[
  {"id":1,"vector":[1,0],"payload":{}},
  {"id":2,"vector":[1,0],"payload":{"note":null}},
  {"id":3,"vector":[1,0],"payload":{"note":[]}},
  {"id":4,"vector":[1,0],"payload":{"note":""}},
  {"id":5,"vector":[1,0],"payload":{"note":"x"}},
  {"id":6,"vector":[1,0],"payload":{"note":[null]}}]}' > /dev/null
for f in '{"is_empty":{"key":"note"}}' '{"is_null":{"key":"note"}}' '{"key":"note","match":{"value":""}}'; do
  printf '%-40s %s\n' "$f" "$(qd POST "/collections/$E/points/scroll" "{\"filter\":{\"must\":[$f]}}" | jq -c '[.result.points[].id]')"
done
```

예상 출력:

<!-- lab: expect -->
```text
{"is_empty":{"key":"note"}}              [1,2,3]
{"is_null":{"key":"note"}}               [2,6]
{"key":"note","match":{"value":""}}      [4]
```

| ID | 값 | `is_empty` | `is_null` | `match ""` |
| --- | --- | --- | --- | --- |
| 1 | 필드 없음 | ✓ | | |
| 2 | `null` | ✓ | ✓ | |
| 3 | `[]` | ✓ | | |
| 4 | `""` | | | ✓ |
| 5 | `"x"` | | | |
| 6 | `[null]` | | ✓ | |

- `is_empty`는 "쓸 만한 값이 없다"(없음·null·빈 배열)입니다. 빈 문자열 `""`은 값이 있는 것으로 봅니다.
- `is_null`은 `null`만, 그리고 배열 안의 `null`도 잡습니다. SQL의 `IS NULL`과 규칙이 다르니 옮겨 쓰지 않습니다.

### LAB 2-5. 페이로드 인덱스: 결과는 같고 기능이 열린다

인덱스가 없을 때 `facet`과 `order_by`는 거부됩니다. 인덱스를 만든 뒤 같은 필터 결과가 그대로인지, 두 기능이 되는지 봅니다.

```bash
echo '--- 인덱스 전'
echo "필터 ① $(ids '{"must":[{"key":"tenant","match":{"value":"alpha"}},{"key":"rating","range":{"gte":3}}]}')"
qd_code POST "/collections/$C/facet" '{"key":"tenant"}' | cut -c1-80
qd_code POST "/collections/$C/points/scroll" '{"order_by":"rating"}' | cut -c1-80
echo '--- 인덱스 만들기'
qd PUT "/collections/$C/index?wait=true" '{"field_name":"tenant","field_schema":"keyword"}' | jq -r .result.status
qd PUT "/collections/$C/index?wait=true" '{"field_name":"rating","field_schema":"integer"}' | jq -r .result.status
qd GET "/collections/$C" | jq -cS '.result.payload_schema'
echo '--- 인덱스 후'
echo "필터 ① $(ids '{"must":[{"key":"tenant","match":{"value":"alpha"}},{"key":"rating","range":{"gte":3}}]}')"
qd POST "/collections/$C/facet" '{"key":"tenant"}' | jq -c '.result.hits | sort_by(.value)'
qd POST "/collections/$C/points/scroll" '{"limit":3,"order_by":{"key":"rating","direction":"desc"}}' \
  | jq -c '[.result.points[] | {id, rating: .payload.rating}]'
echo '--- 세그먼트 안 인덱스 파일(세그먼트 하나만)'
qdx "cd /qdrant/storage/collections/$C/0/segments && ls \$(ls | head -1)/payload_index | sed 's/^[a-z0-9]*-//' | sort"
```

예상 출력:

<!-- lab: expect -->
```text
--- 인덱스 전
필터 ① [1,2]
HTTP 400 Wrong input: No appropriate index for faceting: `tenant`. Please create
HTTP 400 Wrong input: No range index for `order_by` key: `rating`. Please create
--- 인덱스 만들기
completed
completed
{"rating":{"data_type":"integer","points":6},"tenant":{"data_type":"keyword","points":6}}
--- 인덱스 후
필터 ① [1,2]
[{"value":"alpha","count":3},{"value":"beta","count":3}]
[{"id":1,"rating":5},{"id":2,"rating":4},{"id":3,"rating":3}]
--- 세그먼트 안 인덱스 파일(세그먼트 하나만)
config.json
rating-map
rating-null
rating-numeric
tenant-map
tenant-null
```

읽는 법:

- 필터 ①의 결과는 인덱스 전후 모두 1,2입니다. 인덱스는 정답을 바꾸지 않습니다.
- `payload_schema`의 `points`는 그 필드를 가진 포인트 수입니다(tenant·rating 모두 6).
- `facet`은 alpha 3, beta 3을 셉니다. `order_by`는 rating 내림차순 5,4,3을 돌려줍니다.
- 파일 이름의 `-map`(정확한 값), `-numeric`(범위·정렬), `-null`이 그림 2-1의 구성 요소입니다. keyword 인덱스는 `-numeric`이 없습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 타입이 다르면 일치하지 않음(`2` ≠ `"2"`) | 값 비교가 타입까지 봄. 오류 없이 0건 | 쓰는 쪽에서 스키마를 고정. 0건이면 원문 타입부터 확인 |
| 인덱스 타입과 다른 값은 인덱스에 안 들어감 | `integer` 인덱스는 문자열 `"2"`를 건너뜀 | `payload_schema`의 `points`가 기대 개수보다 적으면 섞인 값이 있음 |
| `facet`·`order_by`는 인덱스 필수 | 값 목록·정렬 구조가 인덱스에만 있음 | 해당 필드에 `keyword`/숫자 인덱스를 먼저 만듦 |
| 인덱스는 메모리와 쓰기 비용을 씀 | 쓰기 때마다 갱신, 세그먼트마다 따로 만듦 | 필터에 실제로 쓰는 필드만. 06강 strict mode로 "인덱스 없는 필터 금지"도 가능 |
| 필터는 인가(권한) 장치가 아님 | 클라이언트가 조건을 빼면 다른 tenant가 보임 | 권한은 06강 API 키·JWT, 큰 tenant는 샤드 키·컬렉션 분리 |
| 펼친 경로 조건은 원소를 가리지 않음 | `offers[].x`는 배열 전체에서 각각 찾음 | 같은 원소 조건은 `nested` |
| `order_by` 결과는 `offset` 대신 값으로 이어 받기 | 동점 값이 많으면 페이지 경계가 흔들림 | 마지막 값을 `start_from`으로, 동점은 ID로 구분 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 필터 결과 0건 | 타입·철자·키 경로 불일치 | `qd POST /collections/C/points '{"ids":[1],"with_payload":true}'` |
| 배열 조건이 너무 많이 맞음 | 펼친 경로를 썼음 | 같은 조건을 `nested`로 바꿔 ID 비교 |
| `No appropriate index for faceting` | 인덱스 없음 | `PUT /collections/C/index` 후 재시도 |
| `No range index for order_by key` | 숫자 인덱스 없음 | `field_schema: integer`/`float`/`datetime` |
| 필터 검색이 느림 | 인덱스 없는 필드, 또는 선택도가 중간이라 HNSW 경로가 비효율 | `payload_schema` 확인, 04강의 `full_scan_threshold`와 함께 측정 |
| `payload_schema.points`가 전체보다 적음 | 그 필드가 없거나 타입이 다른 포인트 | `count` + `is_empty` 필터로 없는 포인트 수 확인 |

## 확인 문제

1. `{"must":[A],"should":[B,C],"must_not":[D]}`를 논리식으로 쓰세요.

<details><summary>답</summary>

A AND (B OR C) AND NOT D.

</details>

2. 상품 `offers=[{color:red,size:S},{color:blue,size:L}]`이 "red AND L" 펼친 조건을 통과하는 이유와 막는 방법은?

<details><summary>답</summary>

펼친 경로는 배열 전체에서 red와 L을 각각 찾기 때문입니다. 같은 옵션이 두 조건을 모두 만족해야 하면 `nested` 필터를 씁니다.

</details>

3. `note: ""`인 포인트는 `is_empty`에 걸립니까?

<details><summary>답</summary>

아니요. 빈 문자열은 값이 있는 것으로 봅니다. `is_empty`는 필드 없음·`null`·`[]`만 참입니다.

</details>

4. 페이로드 인덱스를 만들면 필터 검색 결과가 달라질 수 있습니까?

<details><summary>답</summary>

달라지면 안 됩니다. 인덱스는 후보를 찾는 속도와 쿼리 계획만 바꿉니다. 다만 인덱스 타입과 다른 값(정수 인덱스의 문자열)은 그 인덱스로 찾을 수 없으니 데이터 타입을 먼저 맞춥니다.

</details>

5. tenant 필터만으로 고객 데이터를 나누면 안 되는 이유는?

<details><summary>답</summary>

필터는 클라이언트가 보내는 조건이라 빠뜨리거나 바꾸면 다른 고객 데이터가 보입니다. 권한은 API 키·JWT(06강)로, 물리 분리가 필요하면 샤드 키·별도 컬렉션으로 나눕니다.

</details>
