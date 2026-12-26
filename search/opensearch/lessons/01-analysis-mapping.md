# 01. 분석기·매핑 딥다이브 — 문자열이 검색 가능한 텀이 되는 과정

[← 00 개요](00-overview-first-search.md) · [학습 순서](../learning-path.md) · [다음: 02 쓰기·새로 고침·내구성 →](02-write-refresh-durability.md)

[용어 사전](../glossary.md) · [공식 문서: Text analysis](https://docs.opensearch.org/latest/analyzers/) · [Mappings](https://docs.opensearch.org/latest/mappings/) · [Analyze API](https://docs.opensearch.org/latest/api-reference/analyze-apis/)

제목에 `Search`가 있는데 `search`로 찾으면 결과가 나올까요? `text` 필드에서는 **분석기**가 문장을 나누고 대소문자를 처리합니다. `keyword` 필드는 값 전체를 비교합니다. `_mapping`과 `_analyze`로 실제 비교에 쓰인 단어를 확인합니다.

이 강의를 마치면:

- `_analyze`로 분석기 세 단계(문자 필터 → 토크나이저 → 토큰 필터)의 결과와 위치(position)를 읽습니다.
- `term`·`match`·`match_phrase`가 text와 keyword 필드에서 왜 다르게 동작하는지 재현합니다.
- 한국어 문장이 기본 분석기로 안 찾아지는 이유와 `cjk` 분석기의 효과를 확인합니다.
- object와 nested의 차이로 생기는 잘못된 일치를 재현하고 고칩니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 분석기(analyzer) | 책 내용을 찾아보기 카드로 옮기는 사람 | 문장을 검색에 쓸 단위로 나누고 정리하는 기능. 문자 필터, 토크나이저 1개, 토큰 필터를 조합합니다. |
| 문자 필터(char filter) | 오려 내기 | 토큰으로 자르기 전에 문자열을 고침(`html_strip` 등) |
| 토크나이저(tokenizer) | 가위 | 문자열을 토큰으로 자름. `standard`는 공백·문장부호 기준 |
| 토큰 필터(token filter) | 카드 다듬기 | 소문자화(`lowercase`), 어간 추출(`stemmer`), 불용어 제거, 동의어 |
| 토큰·텀(token·term) | 카드 한 장 | 분석 결과 단어. 역인덱스에 저장되면 텀이라 부름 |
| 위치(position) | 카드 순번 | 토큰의 순서. `match_phrase`가 인접 여부를 볼 때 씀 |
| text / keyword | 분석함 / 통째로 | text는 전문 검색용, keyword는 정확 일치·정렬·집계용 |
| 다중 필드(multi-field) | 한 책에 카드 두 벌 | 같은 값을 `title`(text)과 `title.raw`(keyword)로 두 번 저장 |
| 동적 매핑(dynamic mapping) | 처음 본 필드를 알아서 분류 | 매핑에 없는 필드가 오면 타입을 추측해 추가. `strict`면 거절 |
| nested | 묶음을 따로 보관 | 배열 속 객체를 숨은 문서로 따로 저장해 객체 단위로 조건을 검사 |
| doc values | 문서별 값 목록 | 문서 → 값 방향의 열 저장. 정렬·집계에 사용(keyword·숫자 기본 켜짐) |

## 2. 구조

**그림 1-1. 물리 구조: 분석이 일어나는 곳과 세그먼트 파일**

```mermaid
flowchart TB
    CLI["클라이언트<br/>PUT 문서 · POST 검색"]
    subgraph NODE["노드 opensearch-lab (JVM)"]
        AN["분석기 체인<br/>인덱싱할 때와 검색할 때 둘 다 실행"]
        IW["Lucene IndexWriter<br/>기본 샤드 0"]
    end
    subgraph DISK["data 볼륨 · indices/UUID/0/index/"]
        TIM[("텀 사전<br/>.tim · .tip")]
        POST[("포스팅·위치<br/>.doc · .pos")]
        DV[("doc values<br/>.dvd")]
        PTS[("숫자 BKD 트리<br/>.kdd · .kdi")]
        SRC[("원문 _source<br/>.fdt")]
    end
    CLI -->|"HTTP JSON"| AN
    AN -->|"텀·위치"| IW
    IW -->|"text 필드"| TIM
    IW -->|"text 필드"| POST
    IW -->|"keyword·숫자"| DV
    IW -->|"숫자·날짜"| PTS
    IW -->|"문서 원문"| SRC
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class AN,IW proc
    class TIM,POST,DV,PTS,SRC store
    class CLI ext
```

**그림 1-2. 논리 구조: 필드 타입별 저장 형태와 쓰이는 곳**

```mermaid
flowchart LR
    DOC["문서<br/>title='Quick Brown Fox'<br/>price=15"] -->|"분석기"| TXT["title (text)<br/>quick · brown · fox"]
    DOC -->|"그대로"| KW["title.raw (keyword)<br/>'Quick Brown Fox'"]
    DOC -->|"수치"| NUM["price (integer)<br/>15"]
    TXT -->|"역인덱스"| Q1["match · match_phrase"]
    KW -->|"역인덱스 + doc values"| Q2["term · 정렬 · 집계"]
    NUM -->|"BKD + doc values"| Q3["range · 정렬 · 집계"]
```

| 구성 요소 | 하는 일 |
| --- | --- |
| 매핑 | 필드마다 타입·분석기·다중 필드·`doc_values`·`index` 여부를 정함. 인덱스를 만들 때 또는 필드 추가 때만 설정 |
| 인덱싱 분석기(`analyzer`) | 문서를 넣을 때 text 필드를 쪼갬. 기본 `standard` |
| 검색 분석기(`search_analyzer`) | `match` 검색어를 쪼갬. 지정 안 하면 인덱싱 분석기와 같음 |
| 텀 사전 + 포스팅 | 텀 → 문서 번호 목록(+빈도·위치). 역인덱스의 실체 |
| doc values | 문서 번호 → 값. 정렬·집계·스크립트가 읽음. text 필드에는 없음 |
| BKD 트리(points) | 숫자·날짜·IP의 범위 검색용 다차원 트리 |
| `_source` | 넣은 JSON 원문. 검색 결과로 돌려줄 때 사용, 검색 자료구조가 아님 |

## 3. 동작 흐름

**그림 1-3. 동작 흐름: 같은 문자열이 인덱싱과 검색에서 각각 분석되는 과정**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant A as 분석기 (standard)
    participant I as 역인덱스 (title)
    C->>A: 인덱싱: "Quick-Brown Fox's"
    A->>A: 토크나이저: Quick · Brown · Fox's
    A->>A: lowercase: quick · brown · fox's
    A->>I: 텀 3개 + 위치 0·1·2 저장
    C->>A: match 검색: "QUICK brown"
    A->>I: 텀 quick, brown 찾기
    I-->>C: 일치 (텀이 같음)
    C->>I: term 검색: "Quick" (분석 안 함)
    I-->>C: 불일치 (저장된 텀은 quick)
```

- `match`는 검색어를 분석한 뒤 텀을 찾고, `term`은 검색어를 **분석하지 않고** 그대로 텀으로 찾습니다. 그래서 text 필드에 `term`을 쓰면 대문자가 섞인 검색어는 절대 맞지 않습니다.
- `match_phrase`는 텀이 모두 있고 위치가 연속(`slop` 0)인지까지 봅니다.
- 분석기나 매핑을 바꿔도 **이미 저장된 텀은 바뀌지 않습니다.** 새 분석기를 쓰려면 새 인덱스에 다시 인덱싱합니다.

## 4. 기능 한눈에

| 하고 싶은 것 | API·설정 |
| --- | --- |
| 분석 결과 미리 보기 | `POST /_analyze {"analyzer": "standard", "text": "..."}` |
| 특정 필드의 분석기로 보기 | `POST /인덱스/_analyze {"field": "title", "text": "..."}` |
| 단계별 상세 | `"explain": true` |
| 사용자 정의 분석기 | `settings.analysis.analyzer.이름 {char_filter, tokenizer, filter}` |
| 매핑 보기·필드 추가 | `GET /인덱스/_mapping`, `PUT /인덱스/_mapping` |
| 모르는 필드 거절 | `"dynamic": "strict"` (또는 `false`: 저장만, 검색 안 됨) |
| 정확 일치 + 전문 검색 둘 다 | 다중 필드 `"fields": {"raw": {"type": "keyword"}}` |
| 배열 속 객체 단위 조건 | `"type": "nested"` + `nested` 쿼리 |
| 언어 분석 | `english`·`cjk` 등 내장 분석기, 한국어 형태소는 `analysis-nori` 플러그인 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　분석기와 필드 타입 → 저장된 토큰과 일치하는 검색어

1. **Skydive에 요청** “이 실습에서 ‘분석기와 필드 타입’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 1-1. 분석기마다 토큰이 다르다’입니다.
3. **결과 확인** **저장된 토큰과 일치하는 검색어**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** text 필드 title에 {"term": {"title": "OpenSearch"}}를 보내면 0건입니다. 왜 그렇고 어떻게 고치나요?

실행기 계획 · 출력 대조 11 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-search.md#lab-0-1-단일-노드-띄우기)처럼 `source search/opensearch/labs/env.sh`와 `lab_up`을 실행한 터미널에서 진행합니다.

### LAB 1-1. 분석기마다 토큰이 다르다

```bash
os_api POST /_analyze '{"analyzer": "standard", "text": "The Quick-Brown Fox'"'"'s 2 jumps!"}' \
  | jq -c '[.tokens[] | {token, position}]'
os_api POST /_analyze '{"analyzer": "english", "text": "The Quick-Brown Fox'"'"'s 2 jumps!"}' \
  | jq -c '[.tokens[] | .token]'
```

예상 출력:

<!-- lab: expect -->
```text
[{"token":"the","position":0},{"token":"quick","position":1},{"token":"brown","position":2},{"token":"fox's","position":3},{"token":"2","position":4},{"token":"jumps","position":5}]
["quick","brown","fox","2","jump"]
```

- `standard`는 하이픈과 느낌표에서 자르고 소문자로 바꿉니다. `fox's`처럼 따옴표는 남기고 불용어(`the`)도 지우지 않습니다.
- `english`는 불용어 `the`를 지우고, 소유격을 떼고(`fox`), 어간을 추출합니다(`jumps` → `jump`). 그래서 `english`로 저장하면 `jumping`으로 검색해도 `jump`가 맞습니다.

문자 필터와 토큰 필터를 직접 조합해 볼 수도 있습니다.

```bash
os_api POST /_analyze '{"char_filter": ["html_strip"], "tokenizer": "standard",
  "filter": ["lowercase", "asciifolding"], "text": "<b>Café</b> Crème"}' | jq -c '[.tokens[] | .token]'
```

예상 출력:

<!-- lab: expect -->
```text
["cafe","creme"]
```

### LAB 1-2. text와 keyword, term과 match

`name`은 text, 다중 필드 `name.raw`는 keyword로 둡니다.

```bash
os_reset l01-products
os_api PUT /l01-products - <<'EOF' | jq -c .acknowledged
{
  "settings": {"number_of_shards": 1, "number_of_replicas": 0},
  "mappings": {"dynamic": "strict", "properties": {
    "name":  {"type": "text", "fields": {"raw": {"type": "keyword"}}},
    "price": {"type": "integer"}
  }}
}
EOF
os_bulk '/l01-products/_bulk?refresh=true' <<'EOF' | jq -c .errors
{"index": {"_id": "p1"}}
{"name": "Quick Brown Fox", "price": 15}
{"index": {"_id": "p2"}}
{"name": "Brown Quick Fox", "price": 20}
{"index": {"_id": "p3"}}
{"name": "Slow Green Turtle", "price": 5}
EOF
for q in \
  '{"term":  {"name": "Quick Brown Fox"}}' \
  '{"term":  {"name.raw": "Quick Brown Fox"}}' \
  '{"term":  {"name": "quick"}}' \
  '{"match": {"name": "QUICK fox"}}' \
  '{"match_phrase": {"name": "quick brown"}}'; do
  printf '%-45s → ' "$q"
  os_api POST /l01-products/_search "{\"query\": $q, \"_source\": false}" | jq -c '[.hits.hits[]._id]'
done
```

예상 출력:

<!-- lab: expect -->
```text
true
false
{"term":  {"name": "Quick Brown Fox"}}        → []
{"term":  {"name.raw": "Quick Brown Fox"}}    → ["p1"]
{"term":  {"name": "quick"}}                  → ["p1","p2"]
{"match": {"name": "QUICK fox"}}              → ["p1","p2"]
{"match_phrase": {"name": "quick brown"}}     → ["p1"]
```

| 쿼리 | 결과 | 이유 |
| --- | --- | --- |
| `term name "Quick Brown Fox"` | 없음 | text 필드에는 `quick`·`brown`·`fox`만 저장됨 |
| `term name.raw "Quick Brown Fox"` | p1 | keyword는 원문 그대로 저장 |
| `term name "quick"` | p1, p2 | 소문자 텀과 정확히 같음 |
| `match name "QUICK fox"` | p1, p2 | 검색어도 분석돼 `quick`, `fox` |
| `match_phrase name "quick brown"` | p1 | p2는 `brown quick` 순서라 위치가 연속이 아님 |

keyword는 정렬·집계를 할 수 있지만 text는 doc values가 없어 정렬이 거절됩니다.

```bash
os_api POST /l01-products/_search '{"sort": [{"name.raw": "asc"}], "_source": false}' | jq -c '[.hits.hits[]._id]'
os_api POST /l01-products/_search '{"sort": [{"name": "asc"}]}' | jq -r '.error.root_cause[0].reason' | cut -c1-80
```

예상 출력:

<!-- lab: expect -->
```text
["p2","p1","p3"]
Text fields are not optimised for operations that require per-document field dat
```

### LAB 1-3. 한국어는 기본 분석기로 안 찾아진다

`standard`는 공백 기준으로 자르므로 조사가 붙은 `검색엔진을`이 텀 하나가 됩니다. 같은 값을 `cjk` 분석기(두 글자씩 겹쳐 자르는 bigram)로 한 벌 더 저장해 비교합니다.

```bash
os_api POST /_analyze '{"analyzer": "standard", "text": "검색엔진을 배웁니다"}' | jq -c '[.tokens[].token]'
os_api POST /_analyze '{"analyzer": "cjk", "text": "검색엔진을 배웁니다"}' | jq -c '[.tokens[].token]'
os_reset l01-ko
os_api PUT /l01-ko '{"settings": {"number_of_shards": 1, "number_of_replicas": 0},
  "mappings": {"properties": {"body": {"type": "text", "fields": {"cjk": {"type": "text", "analyzer": "cjk"}}}}}}' | jq -c .acknowledged
os_api PUT '/l01-ko/_doc/1?refresh=true' '{"body": "검색엔진을 배웁니다"}' | jq -r .result
for f in body body.cjk; do
  printf '%-9s "검색엔진" → ' "$f"
  os_api POST /l01-ko/_search "{\"query\": {\"match\": {\"$f\": \"검색엔진\"}}}" | jq -c '.hits.total.value'
done
```

예상 출력:

<!-- lab: expect -->
```text
["검색엔진을","배웁니다"]
["검색","색엔","엔진","진을","배웁","웁니","니다"]
true
created
body      "검색엔진" → 0
body.cjk  "검색엔진" → 1
```

`cjk`는 형태소를 모르고 글자 쌍만 만들기 때문에 `엔진`으로 `색엔`이 든 문서도 찾는 식의 잡음이 생기고 인덱스가 커집니다. 운영 한국어 검색은 형태소 분석기 `analysis-nori` 플러그인(`opensearch-plugin install analysis-nori`, 노드마다 설치 후 재시작)을 씁니다. 이 LAB 이미지에는 들어 있지 않습니다.

### LAB 1-4. 사용자 정의 분석기

악센트와 HTML 태그를 지우는 분석기를 인덱스 설정에 정의하고 필드에 연결합니다.

```bash
os_reset l01-custom
os_api PUT /l01-custom - <<'EOF' | jq -c .acknowledged
{
  "settings": {"number_of_shards": 1, "number_of_replicas": 0,
    "analysis": {"analyzer": {"folded": {
      "type": "custom", "char_filter": ["html_strip"],
      "tokenizer": "standard", "filter": ["lowercase", "asciifolding"]}}}},
  "mappings": {"properties": {"menu": {"type": "text", "analyzer": "folded"}}}
}
EOF
os_api PUT '/l01-custom/_doc/1?refresh=true' '{"menu": "<p>Café Crème</p>"}' | jq -r .result
os_api POST /l01-custom/_analyze '{"field": "menu", "text": "<p>Café Crème</p>"}' | jq -c '[.tokens[].token]'
os_api POST /l01-custom/_search '{"query": {"match": {"menu": "cafe creme"}}, "_source": ["menu"]}' | jq -c '.hits.hits[]._source'
```

예상 출력:

<!-- lab: expect -->
```text
true
created
["cafe","creme"]
{"menu":"<p>Café Crème</p>"}
```

검색 결과의 `_source`에는 태그와 악센트가 그대로 남아 있습니다. 분석은 역인덱스에 넣는 텀만 바꾸고 원문은 바꾸지 않습니다.

### LAB 1-5. strict 매핑과 동적 매핑

`l01-products`는 `dynamic: strict`라 매핑에 없는 필드를 거절합니다.

```bash
os_api PUT /l01-products/_doc/p9 '{"name": "Red Fox", "color": "red"}' | jq -c '{status, type: .error.type}'
```

예상 출력:

<!-- lab: expect -->
```text
{"status":400,"type":"strict_dynamic_mapping_exception"}
```

매핑 없이 만든 인덱스는 처음 본 값으로 타입을 추측합니다. 문자열은 text와 `keyword`(256자까지) 두 벌이 됩니다.

```bash
os_reset l01-dynamic
os_api PUT '/l01-dynamic/_doc/1' '{"name": "Red Fox", "price": 12, "price_text": "12", "at": "2026-12-06"}' | jq -r .result
os_api GET /l01-dynamic/_mapping | jq -c '.["l01-dynamic"].mappings.properties'
```

예상 출력:

<!-- lab: expect -->
```text
created
{"at":{"type":"date"},"name":{"type":"text","fields":{"keyword":{"type":"keyword","ignore_above":256}}},"price":{"type":"long"},"price_text":{"type":"text","fields":{"keyword":{"type":"keyword","ignore_above":256}}}}
```

`"12"`처럼 따옴표로 보낸 숫자는 문자열 필드가 됩니다. 첫 문서가 타입을 정해 버리므로, 운영 인덱스는 매핑을 미리 정하거나 인덱스 템플릿을 씁니다.

### LAB 1-6. object와 nested — 배열 속 객체의 잘못된 일치

일반 object 배열은 필드별로 값을 평평하게 합쳐 저장합니다. 그래서 "빨간색이면서 L 사이즈"가 없는데도 일치합니다.

```bash
os_reset l01-object l01-nested
for t in object nested; do
  os_api PUT /l01-$t "{\"settings\": {\"number_of_shards\": 1, \"number_of_replicas\": 0},
    \"mappings\": {\"properties\": {\"variants\": {\"type\": \"$t\",
      \"properties\": {\"color\": {\"type\": \"keyword\"}, \"size\": {\"type\": \"keyword\"}}}}}}" > /dev/null
  os_api PUT "/l01-$t/_doc/shirt?refresh=true" \
    '{"variants": [{"color": "red", "size": "S"}, {"color": "blue", "size": "L"}]}' > /dev/null
done
COND='{"bool": {"must": [{"term": {"variants.color": "red"}}, {"term": {"variants.size": "L"}}]}}'
printf 'object red+L → '; os_api POST /l01-object/_search "{\"query\": $COND}" | jq -c '.hits.total.value'
printf 'nested red+L → '; os_api POST /l01-nested/_search "{\"query\": {\"nested\": {\"path\": \"variants\", \"query\": $COND}}}" | jq -c '.hits.total.value'
printf 'nested red+S → '; os_api POST /l01-nested/_search '{"query": {"nested": {"path": "variants", "query":
  {"bool": {"must": [{"term": {"variants.color": "red"}}, {"term": {"variants.size": "S"}}]}}}}}' | jq -c '.hits.total.value'
os_api GET '/_cat/indices/l01-object,l01-nested?h=index,docs.count&s=index'
```

예상 출력:

<!-- lab: expect -->
```text
object red+L → 1
nested red+L → 0
nested red+S → 1
l01-nested 3
l01-object 1
```

- object는 `variants.color=[red, blue]`, `variants.size=[S, L]`로 합쳐 저장해 객체 경계가 사라집니다.
- nested는 객체마다 숨은 Lucene 문서를 만들어 같은 객체 안에서 조건을 검사합니다. `_cat/indices`의 `docs.count`가 nested 쪽이 3(부모 1 + 객체 2)인 것이 그 흔적입니다. 그만큼 문서 수와 쿼리 비용이 늘어납니다.

### LAB 1-7. 세그먼트 파일로 본 자료구조

작은 세그먼트는 파일 하나(`.cfs`)로 묶여 있습니다. 병합 결과를 묶지 않도록(`index.compound_format: false`) 바꾼 뒤 세그먼트를 하나 더 만들고 병합해 파일을 펼쳐 봅니다.

```bash
os_api PUT /l01-products/_settings '{"index.compound_format": false}' | jq -c .
os_api PUT '/l01-products/_doc/p4?refresh=true' '{"name": "Red Fox", "price": 12}' | jq -r .result
os_api GET '/_cat/segments/l01-products?h=segment,docs.count'
os_api POST '/l01-products/_forcemerge?max_num_segments=1&flush=true' | jq -c ._shards
os_api POST /l01-products/_refresh > /dev/null       # 병합된 세그먼트로 검색기를 바꿈
os_api GET '/_cat/segments/l01-products?v&h=segment,docs.count,committed,searchable,compound'
SEG=$(os_api GET '/_cat/segments/l01-products?h=segment' | tr -d ' \n')
U=$(os_api GET /l01-products/_settings | jq -r '.["l01-products"].settings.index.uuid')
$OSC exec -T opensearch ls /usr/share/opensearch/data/nodes/0/indices/$U/0/index | grep "^${SEG}[._]" | sed "s/^${SEG}/SEG/" | tr '\n' ' '; echo
```

예상 출력:

<!-- lab: expect -->
```text
{"acknowledged":true}
created
_0 3
_1 1

{"total":1,"successful":1,"failed":0}
segment docs.count committed searchable compound
_2               4 true      true       false

SEG.fdm SEG.fdt SEG.fdx SEG.fnm SEG.kdd SEG.kdi SEG.kdm SEG.nvd SEG.nvm SEG.si SEG_Lucene104_0.doc SEG_Lucene104_0.pos SEG_Lucene104_0.psm SEG_Lucene104_0.tim SEG_Lucene104_0.tip SEG_Lucene104_0.tmd SEG_Lucene90_0.dvd SEG_Lucene90_0.dvm SEG_Lucene90_0.dvs
```

병합으로 세그먼트가 하나(`compound false`)가 됐고, 파일 이름의 확장자가 각 자료구조입니다.

| 파일 | 내용 | 쓰는 필드 |
| --- | --- | --- |
| `.tim`·`.tip`·`.tmd` | 텀 사전과 그 목차 | `name`, `name.raw` |
| `.doc`·`.pos`·`.psm` | 포스팅(문서 번호·빈도)과 위치 | `name`(위치는 text만) |
| `.dvd`·`.dvm` | doc values | `name.raw`, `price` |
| `.kdd`·`.kdi`·`.kdm` | BKD 트리(points) | `price` |
| `.nvd`·`.nvm` | 필드 길이 정규화 값(norms) | `name`(BM25에 사용) |
| `.fdt`·`.fdx`·`.fdm` | 저장 필드(`_source`) | 문서 전체 |

### 정리

```bash
os_reset l01-products l01-ko l01-custom l01-dynamic l01-object l01-nested
os_api GET '/_cat/indices/l01-*?h=index' | grep -c l01 || true
```

예상 출력:

<!-- lab: expect -->
```text
0
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 기존 필드의 타입·분석기 변경 불가 | 이미 쓴 세그먼트의 텀은 옛 분석 결과 | 새 인덱스 + `_reindex` + 별칭 전환. `search_analyzer`만은 바꿀 수 있음 |
| `index.mapping.total_fields.limit` 기본 1000 | 필드가 많으면 클러스터 상태가 커지고 모든 노드가 들고 있어야 함 | 임의 키는 `flat_object` 타입이나 키-값 배열로 모델링([07](07-incident-drills.md)) |
| 동적 문자열 keyword는 `ignore_above: 256` | 긴 문자열을 keyword로 저장하면 텀 사전이 커짐 | 256자 넘는 값은 keyword로 안 찾아짐. 필요한 필드만 명시 |
| text 필드는 정렬·집계 불가(fielddata 기본 꺼짐) | 역인덱스를 문서 방향으로 뒤집으면 힙을 많이 씀 | keyword 다중 필드로 정렬·집계 |
| nested 객체 수 `index.mapping.nested_objects.limit` 기본 1만 | 객체마다 숨은 문서가 생김 | 객체 단위 조건이 정말 필요한 필드만 nested |
| `term`은 검색어를 분석하지 않음 | 정확 일치용 쿼리 | text 필드에는 `match`, 정확 일치는 keyword 필드 |
| `standard`·`cjk`는 한국어 형태소를 모름 | 공백 단위 또는 글자쌍 단위로만 자름 | `analysis-nori` 설치, 사용자 사전 버전 관리 |
| 금액을 `float`로 저장하면 근사값 | 부동소수점 | 최소 단위 정수(`long`) 또는 `scaled_float` |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 분명히 있는 단어인데 0건 | 저장 텀과 검색 텀이 다름(대소문자·어간·조사) | `POST /인덱스/_analyze {"field": "필드", "text": "원문"}`과 검색어 비교 |
| `term`으로 text 필드 검색 실패 | 검색어가 분석되지 않음 | `GET /인덱스/_mapping`에서 필드 타입 확인 |
| 정렬 시 `Text fields are not optimised` | text 필드로 정렬·집계 | keyword 다중 필드 사용 |
| `strict_dynamic_mapping_exception` | strict 매핑에 없는 필드 | 매핑에 필드 추가(`PUT /인덱스/_mapping`) |
| 배열 속 조건이 엉뚱하게 일치 | object 평탄화 | 매핑을 nested로, 쿼리를 `nested`로 |
| 숫자 range가 이상함 | 첫 문서가 문자열로 와 text/keyword로 매핑됨 | `_mapping`에서 타입 확인, 다시 인덱싱 |

## 확인 문제

1. text 필드 `title`에 `{"term": {"title": "OpenSearch"}}`를 보내면 0건입니다. 왜 그렇고 어떻게 고치나요?
2. 분석기를 `standard`에서 `english`로 바꾸려고 매핑을 수정하려 했더니 거절됩니다. 이유와 올바른 절차는 무엇인가요?
3. LAB 1-6에서 nested 인덱스의 `docs.count`가 3인 이유는 무엇인가요?
4. 상품명으로 전문 검색도 하고 이름순 정렬도 하려면 매핑을 어떻게 잡나요?

<details><summary>답 보기</summary>

1. 저장된 텀은 소문자 `opensearch`인데 `term`은 검색어를 분석하지 않아 `OpenSearch`로 찾습니다. `match` 쿼리를 쓰거나 keyword 다중 필드에 원문으로 `term`을 씁니다.
2. 이미 만든 세그먼트의 텀은 옛 분석기 결과라 바꿀 수 없습니다. 새 매핑으로 새 인덱스를 만들고 `_reindex`로 옮긴 뒤 별칭을 새 인덱스로 돌립니다.
3. nested 객체 2개가 각각 숨은 Lucene 문서로 저장되고 부모 문서 1개가 더해져 3개입니다.
4. `"name": {"type": "text", "fields": {"raw": {"type": "keyword"}}}`로 두고 검색은 `name`, 정렬은 `name.raw`로 합니다.

</details>

---

[← 00 개요](00-overview-first-search.md) · [학습 순서](../learning-path.md) · [다음: 02 쓰기·새로 고침·내구성 →](02-write-refresh-durability.md)
