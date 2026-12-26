# 03. 쿼리·점수·페이지 딥다이브 — 무엇이 걸리고, 왜 이 순서이고, 끝까지 어떻게 넘기나

[← 02 쓰기·새로 고침·내구성](02-write-refresh-durability.md) · [학습 순서](../learning-path.md) · [다음: 04 샤드·복제본·분산 검색 →](04-shards-replicas.md)

[용어 사전](../glossary.md) · [공식 문서: Query DSL](https://docs.opensearch.org/latest/query-dsl/) · [Boolean query](https://docs.opensearch.org/latest/query-dsl/compound/bool/) · [Paginate results](https://docs.opensearch.org/latest/search-plugins/searching-data/paginate/) · [Aggregations](https://docs.opensearch.org/latest/aggregations/)

출간 연도로 책을 거르고, 제목이 검색어와 잘 맞는 순서로 보여 주고 싶습니다. `filter`는 후보를 좁힙니다. `must`와 `should`에 넣은 검색 조건은 후보의 점수에도 영향을 줍니다. **BM25**가 단어의 희소성과 필드 길이를 반영하는 방식도 봅니다.

이 강의를 마치면:

- `bool`의 네 절(`must`·`filter`·`should`·`must_not`)이 일치와 점수에 각각 어떤 영향을 주는지 재현합니다.
- `_explain` 출력에서 idf·tf를 읽고 직접 계산해 같은 값을 만듭니다.
- 길이 보정(`b`)을 끈 인덱스와 점수를 비교합니다.
- 집계로 장르별 개수·평균 가격을 구합니다.
- 1만 건 결과 창 제한을 재현하고 PIT·`search_after`로 안정적으로 페이지를 넘깁니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 쿼리 컨텍스트(query context) | "얼마나 잘 맞나?" | 일치 여부 + 점수 계산. `must`, `should`, `match` |
| 필터 컨텍스트(filter context) | "맞나 안 맞나?" | 일치 여부만. 점수 0 기여, 결과를 캐시할 수 있음. `filter`, `must_not` |
| BM25 | 채점 공식 | 검색어가 전체 문서에서 얼마나 드문지, 한 문서에 얼마나 자주 나오는지와 필드 길이를 반영해 점수를 매기는 방법 |
| idf | 단어의 희귀함 | 그 텀이 든 문서가 적을수록 큼 |
| tf | 문서 안 등장 정도 | 많이 나올수록 커지지만 `k1`(기본 1.2)로 포화, 필드가 길수록 `b`(기본 0.75)로 깎임 |
| `_explain` | 채점표 | 문서 하나의 점수 계산 과정을 보여 주는 API |
| 집계(aggregation) | 분류별 합계표 | 검색 결과를 버킷(terms·range)으로 나누고 지표(avg·sum)를 계산 |
| 결과 창(result window) | 한 번에 넘길 수 있는 쪽 수 | `from + size` 최대 `index.max_result_window`(기본 10000) |
| `search_after` | 책갈피 | 앞 페이지 마지막 문서의 정렬 값 다음부터 가져옴 |
| PIT(point in time) | 그 순간의 사진 | 검색 시점의 세그먼트 묶음을 붙잡아 페이지 사이 변경을 막음 |
| 동점 깨기(tiebreaker) | 같은 점수일 때 순서 | 정렬 마지막에 고유한 필드를 두어 순서를 고정 |

## 2. 구조

**물리 구조: 해당 없음** — 쿼리 실행이 샤드와 노드 사이를 오가는 물리 경로는 [04 강의 그림 4-1](04-shards-replicas.md#2-구조)에서 다룹니다. 이 강의는 샤드 하나 안에서 쿼리가 어떻게 해석되는지에 집중합니다.

**그림 3-1. 논리 구조: bool 쿼리가 후보와 점수를 만드는 방식**

```mermaid
flowchart LR
    Q["bool 쿼리"] -->|"반드시 일치 + 점수"| MUST["must<br/>match title=fox"]
    Q -->|"반드시 일치, 점수 없음"| FIL["filter<br/>genre=novel · price≤20"]
    Q -->|"제외, 점수 없음"| NOT["must_not<br/>2000년 이전 출간"]
    Q -->|"맞으면 가산점"| SH["should<br/>match title=brown"]
    MUST -->|"후보 ∩"| CAND["후보 문서 집합"]
    FIL -->|"후보 ∩"| CAND
    NOT -->|"후보 −"| CAND
    CAND -->|"BM25 합산"| SCORE["점수 = must 점수 + should 점수"]
    SH -.->|"가산"| SCORE
    SCORE -->|"정렬 · from/size"| TOP["상위 N개"]
```

| 구성 요소 | 하는 일 |
| --- | --- |
| 쿼리 파서 | JSON Query DSL을 Lucene 쿼리 객체로 바꿈. `match`는 이 단계에서 분석기로 텀을 만듦 |
| 가중치(weight)·스코어러(scorer) | 세그먼트마다 포스팅 목록을 돌며 일치 문서와 점수를 계산 |
| 쿼리 캐시 | 자주 쓰는 `filter` 결과(비트셋)를 세그먼트 단위로 저장 |
| 수집기(collector) | 상위 `from + size`개를 우선순위 큐로 유지 |
| 집계기 | 일치한 모든 문서의 doc values를 읽어 버킷·지표 계산 |
| 유사도(similarity) | 필드별 채점 공식. 기본 BM25(`k1` 1.2, `b` 0.75) |

`should`는 `must`나 `filter`가 함께 있으면 **가산점**만 주고, `should`만 있으면 그중 하나 이상은 맞아야 후보가 됩니다(`minimum_should_match` 기본값이 1과 0으로 다름).

## 3. 동작 흐름

### 3-1. 샤드 하나에서 쿼리가 실행되는 순서

**그림 3-2. 동작 흐름: bool 쿼리 실행과 BM25 채점**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant S as 샤드 (검색기)
    participant F as 쿼리 캐시
    participant I as 역인덱스·doc values
    C->>S: bool(must: match fox, filter: genre=novel)
    S->>S: match 검색어 분석 → 텀 fox
    S->>F: filter 비트셋 있나?
    F-->>S: 없음 → 계산 후 저장
    S->>I: fox 포스팅 목록과 비트셋 교집합
    I-->>S: 후보 문서 번호
    S->>S: 후보마다 BM25 = idf × tf
    S->>S: 상위 from+size 유지
    S-->>C: hits (점수 순)
```

### 3-2. BM25 한 텀의 점수

`_explain`이 보여 주는 식 그대로입니다(Lucene 8 이후 tf 분자에서 `(k1+1)`을 뺐기 때문에 교과서 식과 상수 배만큼 다릅니다).

```text
idf = ln(1 + (N - n + 0.5) / (n + 0.5))          N: 필드가 있는 문서 수, n: 텀이 든 문서 수
tf  = freq / (freq + k1 × (1 - b + b × dl / avgdl))   dl: 이 문서 필드 길이(텀 수), avgdl: 평균 길이
점수 = boost × idf × tf   (여러 텀이면 텀마다 더함)
```

- `N`·`n`·`avgdl`은 **샤드 안** 통계입니다. 샤드가 여러 개면 같은 문서도 샤드마다 점수가 달라집니다([04](04-shards-replicas.md)).
- 점수는 한 쿼리 안에서 순위를 정하는 숫자일 뿐, 쿼리끼리 비교하거나 확률로 읽으면 안 됩니다.

### 3-3. 깊은 페이지 넘기기

**그림 3-3. 동작 흐름: PIT와 search_after로 페이지 넘기기**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant N as 노드
    C->>N: POST /l03-books/_search/point_in_time?keep_alive=1m
    N-->>C: pit_id (지금 세그먼트 묶음 고정)
    C->>N: _search {pit, sort: [price, sku], size: 3}
    N-->>C: 1쪽 + 마지막 sort 값 [12, "b04"]
    Note over C,N: 그 사이 새 문서가 들어와도 PIT 안에서는 안 보임
    C->>N: _search {pit, sort, search_after: [12, "b04"]}
    N-->>C: 2쪽
    C->>N: DELETE /_search/point_in_time
    N-->>C: 해제 (세그먼트 보존 끝)
```

`from=9000`은 샤드마다 9000+size개를 모아 정렬한 뒤 앞을 버리므로 깊을수록 비싸고, 페이지 사이에 문서가 바뀌면 중복·누락이 생깁니다. `search_after`는 정렬 값 다음부터만 가져오므로 깊이와 무관하게 비용이 일정하고, PIT가 같은 시점을 유지합니다.

## 4. 기능 한눈에

| 하고 싶은 것 | Query DSL·API |
| --- | --- |
| 전문 검색 | `match`, `multi_match`, `match_phrase`(`slop`) |
| 정확 일치·범위 | `term`, `terms`, `range`, `exists` |
| 조건 조합 | `bool` (`must`·`filter`·`should`·`must_not`, `minimum_should_match`) |
| 점수 고정 | `constant_score`, 필드 가중치 `title^3` |
| 점수 조정 | `function_score`(최신순·인기도 가산), `rank_feature` |
| 채점 과정 보기 | `GET /인덱스/_explain/ID`, 검색 요청에 `"explain": true` |
| 실행 단계별 시간 | 검색 요청에 `"profile": true` |
| 유사도 변경 | 인덱스 설정 `similarity` + 매핑 `"similarity": "이름"` |
| 집계 | `terms`, `range`, `histogram`, `date_histogram`, `avg`·`sum`·`cardinality` |
| 페이지 | `from`/`size`(얕게), PIT + `search_after`(깊게), `scroll`(일괄 내보내기, 옛 방식) |
| 정확한 전체 개수 | `"track_total_hits": true` 또는 `_count` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　질의 조건과 페이지 경계 → 점수 순위와 중복·누락된 ID

1. **Skydive에 요청** “이 실습에서 ‘질의 조건과 페이지 경계’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 3-1. 실습 데이터’입니다.
3. **결과 확인** **점수 순위와 중복·누락된 ID**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** price ≤ 20 조건을 must에 넣을 때와 filter에 넣을 때 결과의 무엇이 달라지나요?

실행기 계획 · 출력 대조 10 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-search.md#lab-0-1-단일-노드-띄우기)처럼 `env.sh`를 불러온 터미널에서 진행합니다.

### LAB 3-1. 실습 데이터

```bash
os_reset l03-books
os_api PUT /l03-books '{"settings": {"number_of_shards": 1, "number_of_replicas": 0},
  "mappings": {"properties": {"sku": {"type": "keyword"}, "title": {"type": "text"},
    "genre": {"type": "keyword"}, "price": {"type": "integer"}, "year": {"type": "integer"}}}}' | jq -c .acknowledged
os_bulk '/l03-books/_bulk?refresh=true' <<'EOF' | jq -c '{errors, n: (.items | length)}'
{"index": {"_id": "b01"}}
{"sku": "b01", "title": "fox", "genre": "novel", "price": 10, "year": 2021}
{"index": {"_id": "b02"}}
{"sku": "b02", "title": "the quick brown fox jumps over the lazy dog", "genre": "novel", "price": 18, "year": 2019}
{"index": {"_id": "b03"}}
{"sku": "b03", "title": "brown bear brown bear", "genre": "kids", "price": 8, "year": 1998}
{"index": {"_id": "b04"}}
{"sku": "b04", "title": "fox and hound", "genre": "kids", "price": 12, "year": 2005}
{"index": {"_id": "b05"}}
{"sku": "b05", "title": "a history of the fox", "genre": "science", "price": 30, "year": 2016}
{"index": {"_id": "b06"}}
{"sku": "b06", "title": "lazy dog days", "genre": "novel", "price": 12, "year": 2023}
{"index": {"_id": "b07"}}
{"sku": "b07", "title": "brown fox brown fox", "genre": "novel", "price": 25, "year": 1995}
{"index": {"_id": "b08"}}
{"sku": "b08", "title": "search engines", "genre": "science", "price": 40, "year": 2024}
EOF
```

예상 출력:

<!-- lab: expect -->
```text
true
{"errors":false,"n":8}
```

### LAB 3-2. filter는 점수를 바꾸지 않는다

같은 `match`에 필터를 더하면 후보만 줄고 남은 문서의 점수는 그대로입니다.

```bash
show() { jq -c '[.hits.hits[] | {(._id): ._score}] | add'; }
printf 'must만            → '; os_api POST /l03-books/_search '{"query": {"bool": {"must": [{"match": {"title": "fox"}}]}}, "_source": false}' | show
printf 'must + filter     → '; os_api POST /l03-books/_search '{"query": {"bool": {"must": [{"match": {"title": "fox"}}],
  "filter": [{"term": {"genre": "novel"}}, {"range": {"price": {"lte": 20}}}]}}, "_source": false}' | show
printf 'filter만          → '; os_api POST /l03-books/_search '{"query": {"bool": {"filter": [{"term": {"genre": "novel"}}]}}, "_source": false}' | show
```

예상 출력:

<!-- lab: expect -->
```text
must만            → {"b01":0.3214057,"b07":0.3050304,"b04":0.24663605,"b05":0.20008874,"b02":0.14525947}
must + filter     → {"b01":0.3214057,"b02":0.14525947}
filter만          → {"b01":0.0,"b02":0.0,"b06":0.0,"b07":0.0}
```

- 필터를 더해도 b01·b02의 점수는 첫 줄과 같습니다. 필터는 후보에서 빼기만 합니다.
- `filter`만 있으면 모든 점수가 0입니다. 정렬 기준이 점수가 아니라면 조건은 전부 `filter`에 넣는 것이 빠릅니다(캐시 가능, 채점 생략).
- 짧은 제목 b01(`fox`)이 1등, 같은 텀이 두 번 나오는 b07이 2등입니다. 다음 LAB에서 이유를 계산합니다.

`should`와 `must_not`도 더해 봅니다.

```bash
printf '+ should brown    → '; os_api POST /l03-books/_search '{"query": {"bool": {"must": [{"match": {"title": "fox"}}],
  "should": [{"match": {"title": "brown"}}]}}, "_source": false}' | show
printf '+ must_not <2000  → '; os_api POST /l03-books/_search '{"query": {"bool": {"must": [{"match": {"title": "fox"}}],
  "should": [{"match": {"title": "brown"}}], "must_not": [{"range": {"year": {"lt": 2000}}}]}}, "_source": false}' | show
printf 'should만          → '; os_api POST /l03-books/_search '{"query": {"bool": {"should": [{"match": {"title": "brown"}}, {"match": {"title": "dog"}}]}}, "_source": false}' | show
```

예상 출력:

<!-- lab: expect -->
```text
+ should brown    → {"b07":0.8900116,"b02":0.4238352,"b01":0.3214057,"b04":0.24663605,"b05":0.20008874}
+ must_not <2000  → {"b02":0.4238352,"b01":0.3214057,"b04":0.24663605,"b05":0.20008874}
should만          → {"b02":0.6563963,"b06":0.6415016,"b03":0.5849812,"b07":0.5849812}
```

`should brown`이 맞는 b07·b02의 순위가 올라가고, 후보는 여전히 `fox`가 있는 문서뿐입니다. `should`만 있는 마지막 쿼리에서는 둘 중 하나라도 맞는 문서가 후보가 됩니다.

### LAB 3-3. `_explain`으로 BM25 직접 계산하기

```bash
os_api GET '/l03-books/_explain/b02?q=title:fox' > /tmp/l03-explain.json
jq -r '.explanation | .value, .details[0].description' /tmp/l03-explain.json
jq -r '.. | objects | select(.description? // "" | test("^(n|N|freq|k1|b|dl|avgdl),")) | "\(.description | split(",")[0])=\(.value)"' /tmp/l03-explain.json | tr '\n' ' '; echo
```

예상 출력:

<!-- lab: expect -->
```text
0.14525947
score(freq=1.0), computed as boost * idf * tf from:
n=5 N=8 freq=1.0 k1=1.2 b=0.75 dl=9.0 avgdl=3.875
```

같은 값을 공식으로 계산합니다.

```bash
python3 - <<'EOF'
import json, math
d = {}
def walk(e):
    k = e["description"].split(",")[0]
    if k in ("n", "N", "freq", "k1", "b", "dl", "avgdl"):
        d[k] = e["value"]
    for c in e.get("details", []):
        walk(c)
ex = json.load(open("/tmp/l03-explain.json"))["explanation"]
walk(ex)
idf = math.log(1 + (d["N"] - d["n"] + 0.5) / (d["n"] + 0.5))
tf = d["freq"] / (d["freq"] + d["k1"] * (1 - d["b"] + d["b"] * d["dl"] / d["avgdl"]))
print(f"idf={idf:.6f} tf={tf:.6f} 계산 점수={idf * tf:.6f} 엔진 점수={ex['value']:.6f}")
EOF
```

예상 출력:

<!-- lab: expect -->
```text
idf=0.492476 tf=0.294957 계산 점수=0.145259 엔진 점수=0.145259
```

b02는 제목이 9개 텀으로 평균(`avgdl`)보다 길어서 tf가 깎였습니다. b01(`fox` 한 단어)은 같은 `freq=1`이어도 `dl=1`이라 tf가 커서 1등입니다.

### LAB 3-4. 길이 보정을 끄면

`b=0`인 유사도를 정의한 인덱스에 같은 데이터를 넣고 순위를 비교합니다.

```bash
os_reset l03-nolen
os_api PUT /l03-nolen '{"settings": {"number_of_shards": 1, "number_of_replicas": 0,
    "similarity": {"no_len": {"type": "BM25", "b": 0}}},
  "mappings": {"properties": {"title": {"type": "text", "similarity": "no_len"}}}}' | jq -c .acknowledged
os_api POST '/_reindex?refresh=true' '{"source": {"index": "l03-books", "_source": ["title"]}, "dest": {"index": "l03-nolen"}}' | jq -c '{created}'
for i in l03-books l03-nolen; do
  printf '%-10s → ' "$i"; os_api POST /$i/_search '{"query": {"match": {"title": "fox"}}, "_source": false}' | show
done
```

예상 출력:

<!-- lab: expect -->
```text
true
{"created":8}
l03-books  → {"b01":0.3214057,"b07":0.3050304,"b04":0.24663605,"b05":0.20008874,"b02":0.14525947}
l03-nolen  → {"b07":0.3077978,"b01":0.22385293,"b02":0.22385293,"b04":0.22385293,"b05":0.22385293}
```

`b=0`에서는 필드 길이를 무시하므로 `fox`가 한 번 나온 b01·b02·b04·b05가 모두 같은 점수가 되고, 두 번 나온 b07만 앞섭니다. 제목처럼 짧은 필드는 길이 보정이 유용하지만, 길이가 의미 없는 필드(태그 목록 등)에는 `b`를 낮춥니다.

### LAB 3-5. 집계

`size: 0`으로 문서는 받지 않고 집계만 받습니다.

```bash
os_api POST /l03-books/_search '{"size": 0,
  "aggs": {
    "by_genre": {"terms": {"field": "genre"}, "aggs": {"avg_price": {"avg": {"field": "price"}}}},
    "price_band": {"range": {"field": "price", "ranges": [{"to": 15}, {"from": 15, "to": 30}, {"from": 30}]}}
  }}' | jq -c '.aggregations | {
    genre: [.by_genre.buckets[] | {(.key): {n: .doc_count, avg: .avg_price.value}}] | add,
    band:  [.price_band.buckets[] | {(.key): .doc_count}] | add }'
```

예상 출력:

<!-- lab: expect -->
```text
{"genre":{"novel":{"n":4,"avg":16.25},"kids":{"n":2,"avg":10.0},"science":{"n":2,"avg":35.0}},"band":{"*-15.0":4,"15.0-30.0":2,"30.0-*":2}}
```

집계는 쿼리와 함께 쓰면 일치한 문서에만 적용됩니다. `terms` 집계는 샤드가 여러 개일 때 근사값이 될 수 있습니다([04 LAB 4-4](04-shards-replicas.md)).

### LAB 3-6. 결과 창 제한과 PIT·`search_after`

`from + size`가 1만을 넘으면 문서가 8개뿐이어도 거절됩니다.

```bash
os_api POST /l03-books/_search '{"from": 9995, "size": 10}' | jq -r '.error.root_cause[0].reason' | cut -c1-90
```

예상 출력:

<!-- lab: expect -->
```text
Result window is too large, from + size must be less than or equal to: [10000] but was [10
```

PIT를 열고 가격 오름차순, 동점은 `sku`로 깨면서 3개씩 넘깁니다. 1쪽을 읽은 뒤 새 문서를 넣어도 PIT 안에서는 보이지 않습니다.

```bash
PIT=$(os_api POST '/l03-books/_search/point_in_time?keep_alive=1m' | jq -r .pit_id)
page() {  # page [search_after JSON]
  local after=${1:+, \"search_after\": $1}
  os_api POST /_search "{\"size\": 3, \"pit\": {\"id\": \"$PIT\", \"keep_alive\": \"1m\"},
    \"sort\": [{\"price\": \"asc\"}, {\"sku\": \"asc\"}], \"_source\": false $after}"
}
P1=$(page); echo "1쪽: $(echo "$P1" | jq -c '[.hits.hits[] | [._id, .sort]]')"
os_api PUT '/l03-books/_doc/b09?refresh=true' '{"sku": "b09", "title": "new fox", "genre": "novel", "price": 11, "year": 2026}' | jq -r .result
P2=$(page "$(echo "$P1" | jq -c '.hits.hits[-1].sort')"); echo "2쪽: $(echo "$P2" | jq -c '[.hits.hits[] | [._id, .sort]]')"
P3=$(page "$(echo "$P2" | jq -c '.hits.hits[-1].sort')"); echo "3쪽: $(echo "$P3" | jq -c '[.hits.hits[] | [._id, .sort]]')"
printf 'PIT 없이 count → '; os_api GET /l03-books/_count | jq .count
os_api DELETE /_search/point_in_time "{\"pit_id\": [\"$PIT\"]}" | jq -c '{n: (.pits | length), ok: .pits[0].successful}'
```

예상 출력:

<!-- lab: expect -->
```text
1쪽: [["b03",[8,"b03"]],["b01",[10,"b01"]],["b04",[12,"b04"]]]
created
2쪽: [["b06",[12,"b06"]],["b02",[18,"b02"]],["b07",[25,"b07"]]]
3쪽: [["b05",[30,"b05"]],["b08",[40,"b08"]]]
PIT 없이 count → 9
{"n":1,"ok":true}
```

- 가격 12가 b04·b06 둘인데, 정렬 둘째 키 `sku` 덕분에 순서가 항상 같습니다. 동점 깨기가 없으면 페이지 경계에서 문서가 중복되거나 빠질 수 있습니다.
- 가격 11인 b09는 1쪽을 읽은 뒤 들어왔으므로 PIT 2~3쪽에 나오지 않습니다. PIT 밖의 `_count`는 9입니다.
- PIT는 그 시점의 세그먼트를 지우지 못하게 붙잡으므로 다 쓰면 바로 해제합니다.

### 정리

```bash
os_reset l03-books l03-nolen && rm -f /tmp/l03-explain.json && echo 정리됨
```

<!-- lab: expect -->
```text
정리됨
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| `from + size` ≤ `index.max_result_window`(10000) | 샤드마다 `from+size`개를 모아 정렬하는 비용 | 깊은 페이지는 PIT + `search_after`. 한도를 올리는 것은 마지막 수단 |
| `search_after`는 앞으로만 넘김 | 정렬 값 다음만 찾음 | "n쪽으로 바로 가기"가 필요하면 UI를 바꾸거나 얕은 `from` |
| PIT는 세그먼트를 붙잡음 | 그 시점 파일을 병합 후에도 남겨야 함 | `keep_alive` 짧게, 끝나면 `DELETE` |
| 점수는 샤드 통계 기반 | idf·avgdl이 샤드마다 다름 | 샤드가 적은 작은 인덱스는 `dfs_query_then_fetch`([04](04-shards-replicas.md)) |
| 점수는 쿼리 사이 비교 불가 | 쿼리마다 텀·통계가 다름 | 순위만 사용. 임계값 컷은 평가 데이터로 정함 |
| `terms` 집계는 다중 샤드에서 근사 | 샤드마다 상위 버킷만 보냄 | `shard_size` 증가, `doc_count_error_upper_bound` 확인([04](04-shards-replicas.md)) |
| `hits.total`은 기본 1만까지 정확 | 개수 세기 비용 | `track_total_hits: true`(느려질 수 있음) |
| `filter` 캐시는 세그먼트 단위, 작은 세그먼트는 캐시 안 함 | 캐시 효율 | 캐시 적중을 성능 근거로 쓰기 전에 `_stats/query_cache`로 확인 |
| `wildcard`·앞 와일드카드·`regexp`는 텀 사전 전체를 훑음 | 역인덱스가 접두어 순 정렬 | n-gram 분석기, `wildcard` 필드 타입, 검색 설계 변경 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 기대한 문서가 후보에 없음 | `filter`·`must_not`·분석 결과 | 조건을 하나씩 빼며 `_count`, `_validate/query?explain=true` |
| 순위가 직관과 다름 | idf·길이 보정·필드 가중치 | `GET /인덱스/_explain/ID?q=...` |
| 같은 쿼리인데 새로 고침마다 순위가 흔들림 | 동점이고 정렬 키 없음, 또는 샤드·복제본마다 통계 차이 | 정렬에 고유 필드 추가, `preference=사용자ID` |
| `Result window is too large` | `from + size` > 10000 | PIT + `search_after`로 변경 |
| 페이지 사이에 중복·누락 | 정렬이 고유하지 않거나 시점이 바뀜 | 동점 깨기 필드 + PIT |
| 검색이 느림 | 무거운 쿼리(와일드카드·스크립트·큰 집계) | `"profile": true`, 느린 쿼리 로그([05](05-operations-snapshot.md)) |

## 확인 문제

1. `price ≤ 20` 조건을 `must`에 넣을 때와 `filter`에 넣을 때 결과의 무엇이 달라지나요?
2. LAB 3-3에서 b01과 b02는 둘 다 `fox`가 한 번 나오는데 왜 점수가 다른가요? 공식의 어느 항 때문인가요?
3. 12만 건을 50개씩 끝까지 내려받아야 합니다. `from`/`size`가 안 되는 이유와 대안은 무엇인가요?
4. PIT를 쓰지 않고 `search_after`만 쓰면 어떤 문제가 생길 수 있나요?

<details><summary>답 보기</summary>

1. 후보는 같습니다. `must`의 `range`는 일치한 문서에 상수 점수를 더해 점수가 바뀌고 캐시되지 않습니다. `filter`는 점수에 영향이 없고 캐시될 수 있습니다.
2. tf 항의 길이 보정 때문입니다. b01은 `dl=1`, b02는 `dl=9`이고 `avgdl`보다 긴 b02의 tf가 작아집니다(`b=0.75`). idf는 같습니다.
3. `from + size`가 1만을 넘으면 거절되고, 깊을수록 샤드마다 많은 문서를 정렬해야 해 비쌉니다. PIT를 열고 고유 동점 깨기가 있는 정렬로 `search_after`를 이어 갑니다.
4. 페이지 사이에 문서가 추가·삭제·수정되면 정렬 위치가 바뀌어 중복·누락이 생길 수 있습니다. PIT는 같은 시점의 세그먼트를 계속 보게 해 이를 막습니다.

</details>

---

[← 02 쓰기·새로 고침·내구성](02-write-refresh-durability.md) · [학습 순서](../learning-path.md) · [다음: 04 샤드·복제본·분산 검색 →](04-shards-replicas.md)
