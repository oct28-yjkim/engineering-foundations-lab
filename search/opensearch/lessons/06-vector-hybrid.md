# 06. 벡터·하이브리드 검색 딥다이브 — 의미가 가까운 문서를 찾고 키워드 검색과 섞기

[← 05 운영·관측·스냅샷](05-operations-snapshot.md) · [학습 순서](../learning-path.md) · [다음: 07 장애 훈련 →](07-incident-drills.md)

[용어 사전](../glossary.md) · [공식 문서: Vector search](https://docs.opensearch.org/latest/vector-search/) · [k-NN 메서드와 엔진](https://docs.opensearch.org/latest/field-types/supported-field-types/knn-methods-engines/) · [Filtering](https://docs.opensearch.org/latest/vector-search/filter-search-knn/) · [Hybrid search](https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/index/)

같은 단어가 들어간 문서와 뜻이 비슷한 문서를 함께 찾고 싶습니다. **벡터 검색**은 문서와 검색어를 숫자 배열로 바꿔 가까운 후보를 찾습니다. 키워드 검색과는 점수의 기준이 달라 점수를 조정하거나 순위를 이용해 두 결과를 합칩니다.

이 강의를 마치면:

- `knn_vector` 필드를 만들고 k-NN 쿼리 결과의 점수를 거리 공식으로 직접 계산합니다.
- 근사 탐색(HNSW)과 전수 비교(정확 검색)의 결과를 비교합니다.
- 필터를 k-NN 안에 넣을 때와 결과 뒤에 걸 때(`post_filter`) 반환 개수가 달라지는 것을 재현합니다.
- 정규화(min-max)와 RRF 두 방식으로 하이브리드 검색을 실행하고 순위를 비교합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 벡터·임베딩(embedding) | 의미를 좌표로 | 모델이 문장이나 이미지를 숫자 배열로 표현한 결과. 의미가 비슷할수록 가까운 위치에 오도록 만듭니다. |
| `knn_vector` | 좌표 필드 | 차원(`dimension`)이 고정된 벡터 필드 타입. `index.knn: true` 인덱스에서 사용 |
| 거리 공간(space type) | 거리 재는 자 | `l2`(유클리드), `cosinesimil`(각도), `innerproduct`(내적) |
| k-NN | 가장 가까운 k명 | 검색 벡터와 가까운 문서 k개 |
| 근사 최근접 이웃(ANN) | 대충 빠르게 | 전수 비교 대신 인덱스 구조로 탐색. 정답을 일부 놓칠 수 있음 |
| HNSW | 층이 있는 지하철 노선도 | 위층은 듬성듬성 멀리, 아래층은 촘촘히 연결된 그래프. `m`(연결 수)·`ef_construction`·`ef_search` |
| 엔진(engine) | 그래프를 만드는 라이브러리 | `faiss`(네이티브 C++, 기본), `lucene`(자바) |
| 재현율(recall) | 정답을 얼마나 찾았나 | 정확 검색 상위 k개 중 근사 검색이 찾은 비율 |
| 효율적 필터(efficient filter) | 조건 맞는 사람 중에서 가까운 k명 | 필터를 탐색 중에 적용. 필터 결과가 적으면 정확 검색으로 전환 |
| 하이브리드 검색(hybrid) | 키워드 + 의미 | 여러 쿼리 결과를 정규화·결합해 한 순위로 |
| RRF | 순위로 투표 | `1 / (rank_constant + 순위)`를 결과 목록마다 더함. 점수 크기는 무시 |

## 2. 구조

**그림 6-1. 물리 구조: 벡터 그래프가 놓이는 곳 (힙 밖 네이티브 메모리)**

```mermaid
flowchart TB
    CLI["클라이언트<br/>knn · hybrid 쿼리"]
    subgraph CT["컨테이너 (메모리 2GB)"]
        subgraph JVM["JVM 힙 512MB"]
            KNN["k-NN 플러그인<br/>쿼리 해석 · 필터"]
            NS["neural-search 플러그인<br/>검색 파이프라인"]
        end
        NATIVE["네이티브 메모리<br/>faiss HNSW 그래프 캐시<br/>한도: 힙 밖 메모리의 50%"]
    end
    DISK[("data 볼륨<br/>세그먼트마다 그래프 파일 *.faissc")]
    CLI -->|"HTTP"| NS
    NS -->|"하위 쿼리 실행"| KNN
    KNN -->|"JNI 호출"| NATIVE
    DISK -->|"첫 검색 때 적재"| NATIVE
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class KNN,NS,NATIVE proc
    class DISK store
    class CLI ext
```

**그림 6-2. 논리 구조: HNSW 그래프의 층과 탐색**

```mermaid
flowchart LR
    Q["검색 벡터"] -->|"진입점"| L2["2층<br/>노드 몇 개, 먼 연결"]
    L2 -->|"가장 가까운 노드에서 한 층 아래로"| L1["1층<br/>노드 더 많음"]
    L1 -->|"한 층 아래로"| L0["0층<br/>모든 벡터, 이웃 최대 2×m"]
    L0 -->|"ef_search 후보 중 상위 k"| TOPK["결과 k개"]
    F["필터 비트셋"] -.->|"탐색 중 허용 문서만"| L0
```

| 구성 요소 | 하는 일 | 관련 설정 |
| --- | --- | --- |
| `knn_vector` 매핑 | 차원·거리 공간·메서드(hnsw)·엔진 지정 | `dimension`, `space_type`, `method.parameters.m`·`ef_construction` |
| 그래프 빌드 | 세그먼트가 만들어질 때(새로 고침·병합) 그래프 생성 | 병합 때 다시 빌드되므로 대량 적재 중에는 새로 고침을 늦춤 |
| 그래프 캐시 | 첫 검색 때 그래프 파일을 네이티브 메모리에 적재 | `knn.memory.circuit_breaker.limit`(기본 50%), 초과 시 오래된 그래프 내보냄 |
| 필터 | k-NN 쿼리 안 `filter`는 탐색 중 적용 | 허용 문서가 적으면 정확 검색으로 자동 전환 |
| 검색 파이프라인 | `hybrid` 쿼리의 하위 결과를 정규화·결합 | `normalization-processor`, `score-ranker-processor`(RRF) |

## 3. 동작 흐름

**그림 6-3. 동작 흐름: 하이브리드 쿼리가 검색 파이프라인을 거치는 과정**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant P as 검색 파이프라인 (l06-minmax)
    participant S as 샤드
    C->>P: _search?search_pipeline=l06-minmax {hybrid: [match, knn]}
    P->>S: 하위 쿼리 1: match (BM25)
    P->>S: 하위 쿼리 2: knn (거리 점수)
    S-->>P: 하위 쿼리별 상위 후보와 점수
    P->>P: 쿼리별 min-max 정규화 (0~1)
    P->>P: 가중 평균으로 결합
    P-->>C: 하나의 순위
```

1. `hybrid` 쿼리는 하위 쿼리마다 따로 상위 후보를 만듭니다. 두 결과 어디에도 없는 문서는 결합 단계에서 살아날 수 없습니다.
2. 정규화 방식은 점수 크기를 0~1로 맞춘 뒤 가중 평균합니다. 한쪽에만 있는 문서는 다른 쪽 점수가 0입니다.
3. RRF는 점수를 버리고 순위만 씁니다. 점수 분포가 쿼리마다 크게 달라도 안정적입니다.

거리와 점수의 관계(`faiss` 엔진):

```text
l2:           점수 = 1 / (1 + 거리²)
cosinesimil:  점수 = (2 - (1 - cos)) / 2 = (1 + cos) / 2
innerproduct: 점수 = 내적 ≥ 0 이면 내적 + 1, 아니면 1 / (1 - 내적)
```

## 4. 기능 한눈에

| 하고 싶은 것 | API·설정 |
| --- | --- |
| 벡터 인덱스 | `settings.index.knn: true` + `"type": "knn_vector", "dimension": N` |
| 근사 k-NN | `{"knn": {"필드": {"vector": [...], "k": 10}}}` |
| 정확 k-NN(전수) | `script_score` + `"lang": "knn", "source": "knn_score"` |
| 필터와 함께 | k-NN 쿼리 안 `"filter"`(효율적 필터), 결과 뒤 `post_filter` |
| 거리 기준 검색 | `max_distance`, `min_score` (k 대신 반경) |
| 탐색 품질 조정 | 쿼리 `method_parameters.ef_search`, 매핑 `m`·`ef_construction` |
| 메모리 줄이기 | 양자화(`encoder: sq`·`pq`), 디스크 기반 `mode: on_disk` |
| 하이브리드 | `hybrid` 쿼리 + 검색 파이프라인(`normalization-processor` 또는 `score-ranker-processor`) |
| 문장 → 벡터 자동 변환 | ML Commons 모델 + 인제스트 파이프라인 `text_embedding`, `neural` 쿼리 |
| 상태 보기 | `GET /_plugins/_knn/stats`, `POST /_plugins/_knn/warmup/인덱스` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　키워드와 벡터 검색의 후보 → 결합 전후 상위 문서 순서

1. **Skydive에 요청** “이 실습에서 ‘키워드와 벡터 검색의 후보’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 6-1. 벡터 인덱스와 k-NN 검색’입니다.
3. **결과 확인** **결합 전후 상위 문서 순서**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** "강남구 매장 중에서 이 사진과 비슷한 상품 10개"를 찾을 때 post&#95;filter를 쓰면 생기는 문제와 올바른 방법은 무엇인가요?

실행기 계획 · 출력 대조 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-search.md#lab-0-1-단일-노드-띄우기)처럼 `env.sh`를 불러온 터미널에서 진행합니다. 임베딩 모델 대신 손으로 정한 2차원 벡터를 써서 거리를 눈으로 확인할 수 있게 합니다. 과일 문서는 (1, 1) 근처, 탈것은 (8, 8) 근처에 둡니다.

### LAB 6-1. 벡터 인덱스와 k-NN 검색

```bash
os_reset l06-items
os_api PUT /l06-items - <<'EOF' | jq -c .acknowledged
{
  "settings": {"number_of_shards": 1, "number_of_replicas": 0, "index.knn": true},
  "mappings": {"properties": {
    "name": {"type": "text"},
    "cat":  {"type": "keyword"},
    "vec":  {"type": "knn_vector", "dimension": 2, "space_type": "l2",
             "method": {"name": "hnsw", "engine": "faiss", "parameters": {"m": 16, "ef_construction": 128}}}
  }}
}
EOF
os_bulk '/l06-items/_bulk?refresh=true' <<'EOF' | jq -c .errors
{"index": {"_id": "apple"}}
{"name": "red apple", "cat": "fruit", "vec": [1.0, 1.0]}
{"index": {"_id": "pear"}}
{"name": "green pear", "cat": "fruit", "vec": [1.5, 0.5]}
{"index": {"_id": "cherry"}}
{"name": "red cherry tart", "cat": "fruit", "vec": [0.4, 1.6]}
{"index": {"_id": "tomato"}}
{"name": "red tomato soup can", "cat": "vegetable", "vec": [2.0, 2.0]}
{"index": {"_id": "redcar"}}
{"name": "old red car for sale", "cat": "vehicle", "vec": [8.0, 8.0]}
{"index": {"_id": "bike"}}
{"name": "blue bike", "cat": "vehicle", "vec": [7.0, 8.5]}
{"index": {"_id": "bus"}}
{"name": "yellow bus", "cat": "vehicle", "vec": [9.0, 7.0]}
EOF
os_api POST /l06-items/_search '{"size": 3, "query": {"knn": {"vec": {"vector": [1.2, 1.1], "k": 3}}}, "_source": false}' \
  | jq -c '[.hits.hits[] | {(._id): ._score}] | add'
```

예상 출력:

<!-- lab: expect -->
```text
true
false
{"apple":0.9523809,"pear":0.6896551,"cherry":0.5291005}
```

점수를 거리 공식으로 직접 계산해 맞춰 봅니다.

```bash
python3 - <<'EOF'
q = (1.2, 1.1)
docs = {"apple": (1.0, 1.0), "pear": (1.5, 0.5), "cherry": (0.4, 1.6), "tomato": (2.0, 2.0)}
for k, v in docs.items():
    d2 = (q[0] - v[0]) ** 2 + (q[1] - v[1]) ** 2
    print(f"{k:7s} 거리²={d2:.2f} 점수=1/(1+거리²)={1 / (1 + d2):.6f}")
EOF
```

예상 출력:

<!-- lab: expect -->
```text
apple   거리²=0.05 점수=1/(1+거리²)=0.952381
pear    거리²=0.45 점수=1/(1+거리²)=0.689655
cherry  거리²=0.89 점수=1/(1+거리²)=0.529101
tomato  거리²=1.45 점수=1/(1+거리²)=0.408163
```

### LAB 6-2. 근사 검색과 정확 검색

`script_score`의 `knn_score`는 그래프 없이 모든 문서와 거리를 계산합니다. 작은 데이터에서는 결과가 같아야 합니다.

```bash
printf 'HNSW 근사 → '; os_api POST /l06-items/_search '{"size": 3, "query": {"knn": {"vec": {"vector": [7.5, 7.5], "k": 3}}}, "_source": false}' \
  | jq -c '[.hits.hits[]._id]'
printf '정확(전수) → '; os_api POST /l06-items/_search '{"size": 3, "_source": false, "query": {"script_score": {
    "query": {"match_all": {}},
    "script": {"lang": "knn", "source": "knn_score",
               "params": {"field": "vec", "query_value": [7.5, 7.5], "space_type": "l2"}}}}}' \
  | jq -c '[.hits.hits[]._id]'
```

예상 출력:

<!-- lab: expect -->
```text
HNSW 근사 → ["redcar","bike","bus"]
정확(전수) → ["redcar","bike","bus"]
```

수백만 건에서는 근사 결과가 정확 결과의 일부를 놓칩니다. 그 비율(재현율)을 높이려면 `ef_search`·`m`을 키우고, 대가로 지연 시간과 메모리가 늘어납니다. 품질을 잴 때는 항상 이렇게 정확 검색 결과를 정답으로 두고 비교합니다.

그래프는 첫 검색 때 네이티브 메모리에 올라갑니다.

```bash
os_api GET /_plugins/_knn/stats | jq -c '.nodes[] | {graph_loaded: (.graph_memory_usage > 0), indices_in_cache: (.indices_in_cache | has("l06-items")), knn_query_requests_positive: (.knn_query_requests > 0)}'
```

예상 출력:

<!-- lab: expect -->
```text
{"graph_loaded":true,"indices_in_cache":true,"knn_query_requests_positive":true}
```

### LAB 6-3. 필터: 탐색 중에 거를까, 뒤에서 거를까

(1.2, 1.1) 근처에서 `vehicle`만 원한다고 합시다. 가까운 k=2개는 모두 과일입니다.

```bash
printf 'post_filter    → '; os_api POST /l06-items/_search '{"size": 2, "_source": false,
  "query": {"knn": {"vec": {"vector": [1.2, 1.1], "k": 2}}},
  "post_filter": {"term": {"cat": "vehicle"}}}' | jq -c '[.hits.hits[]._id]'
printf 'k-NN 안 filter → '; os_api POST /l06-items/_search '{"size": 2, "_source": false,
  "query": {"knn": {"vec": {"vector": [1.2, 1.1], "k": 2, "filter": {"term": {"cat": "vehicle"}}}}}}' | jq -c '[.hits.hits[]._id]'
```

예상 출력:

<!-- lab: expect -->
```text
post_filter    → []
k-NN 안 filter → ["bike","redcar"]
```

- `post_filter`는 k-NN이 고른 2개(과일)에서 `vehicle`을 찾으니 0건입니다. 조건에 맞는 문서가 충분히 있어도 비게 됩니다.
- k-NN 안 `filter`는 `vehicle` 중에서 가까운 2개를 찾습니다. 허용 문서가 적으면 OpenSearch가 그래프 대신 정확 검색으로 바꿔 실행합니다.
- 권한이나 테넌트 조건은 반드시 k-NN 안 `filter`(또는 별도 인덱스)로 겁니다.

### LAB 6-4. 하이브리드: 정규화와 RRF

키워드 `red`와 벡터 (2.0, 2.0)을 섞습니다. 먼저 각각의 결과를 봅니다.

```bash
printf 'BM25 red      → '; os_api POST /l06-items/_search '{"size": 4, "query": {"match": {"name": "red"}}, "_source": false}' | jq -c '[.hits.hits[] | {(._id): ._score}] | add'
printf 'k-NN (2,2)    → '; os_api POST /l06-items/_search '{"size": 4, "query": {"knn": {"vec": {"vector": [2.0, 2.0], "k": 4}}}, "_source": false}' | jq -c '[.hits.hits[] | {(._id): ._score}] | add'
```

예상 출력:

<!-- lab: expect -->
```text
BM25 red      → {"apple":0.29811615,"cherry":0.25628695,"tomato":0.22475162,"redcar":0.20012665}
k-NN (2,2)    → {"tomato":1.0,"apple":0.33333334,"pear":0.2857143,"cherry":0.2688172}
```

BM25 점수는 0.20~0.30, k-NN 점수는 0.27~1.0으로 범위와 뜻이 다릅니다. 검색 파이프라인 두 개를 만들고 같은 `hybrid` 쿼리를 보냅니다.

```bash
os_api PUT /_search/pipeline/l06-minmax '{"phase_results_processors": [{"normalization-processor": {
  "normalization": {"technique": "min_max"},
  "combination": {"technique": "arithmetic_mean", "parameters": {"weights": [0.5, 0.5]}}}}]}' | jq -c .
os_api PUT /_search/pipeline/l06-rrf '{"phase_results_processors": [{"score-ranker-processor": {
  "combination": {"technique": "rrf", "rank_constant": 60}}}]}' | jq -c .
HYB='{"size": 5, "_source": false, "query": {"hybrid": {"queries": [
  {"match": {"name": "red"}},
  {"knn": {"vec": {"vector": [2.0, 2.0], "k": 4}}}]}}}'
for p in l06-minmax l06-rrf; do
  printf '%-11s → ' "$p"; os_api POST "/l06-items/_search?search_pipeline=$p" "$HYB" | jq -c '[.hits.hits[] | {(._id): (._score * 10000 | round / 10000)}] | add'
done
```

예상 출력:

<!-- lab: expect -->
```text
{"acknowledged":true}
{"acknowledged":true}
l06-minmax  → {"tomato":0.6257,"apple":0.5441,"cherry":0.2871,"pear":0.0116,"redcar":0.0005}
l06-rrf     → {"apple":0.0325,"tomato":0.0323,"cherry":0.0318,"pear":0.0159,"redcar":0.0156}
```

**두 검색 방식의 원래 순위**

| 문서 | BM25 순위 | k-NN 순위 |
| --- | --- | --- |
| apple | 1 | 2 |
| tomato | 3 | 1 |
| cherry | 2 | 4 |
| pear | — | 3 |
| redcar | 4 | — |

**두 순위를 결합한 결과**

| 문서 | min-max 결합 | RRF 결합 |
| --- | --- | --- |
| apple | 0.5 × 1 + 0.5 × 0.088 = 0.544 (2위) | 1/61 + 1/62 = 0.0325 (1위) |
| tomato | 0.5 × 0.25 + 0.5 × 1 = 0.626 (1위) | 1/63 + 1/61 = 0.0323 (2위) |
| cherry | 0.287 | 0.0318 |
| pear | 0.0116 | 0.0159 |
| redcar | 0.0005 | 0.0156 |

- 두 방식이 1등을 다르게 뽑았습니다. min-max는 k-NN에서 압도적으로 가까운 `tomato`(정규화 1.0)의 점수 차이를 그대로 반영하고, RRF는 점수 차이를 버리고 "1등·2등"이라는 순위만 보므로 양쪽에서 고르게 상위인 `apple`을 올립니다.
- min-max는 쿼리마다 최고점을 1로, 최저점을 0.001로 펴므로(0이 아님) 키워드 꼴찌 `redcar`는 0.5 × 0.001 = 0.0005가 됩니다. 한쪽 결과에만 있는 문서는 다른 쪽 점수가 0입니다.
- 어느 방식이 나은지, 가중치(`weights`)나 `rank_constant`를 얼마로 할지는 평가 데이터(쿼리별 정답 문서)로 nDCG 같은 지표를 재며 정합니다.

### 정리

```bash
os_api DELETE /_search/pipeline/l06-minmax | jq -c .
os_api DELETE /_search/pipeline/l06-rrf | jq -c .
os_reset l06-items && echo 정리됨
```

<!-- lab: expect -->
```text
{"acknowledged":true}
{"acknowledged":true}
정리됨
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 벡터 차원은 매핑에서 고정 | 그래프 구조가 차원에 묶임 | 모델을 바꾸면 새 인덱스로 다시 인덱싱 |
| faiss 그래프는 힙 밖 네이티브 메모리 사용 | C++ 라이브러리 | 힙을 너무 크게 잡지 않기, `graph_memory_usage` 감시, 양자화·`on_disk` 모드 |
| 그래프 메모리 대략 `1.1 × (4 × 차원 + 8 × m) × 벡터 수` 바이트 | float32 벡터 + 이웃 목록 | 768차원·m 16·1천만 건이면 약 35GB. 차원·양자화로 조정 |
| 세그먼트마다 그래프가 따로 있음 | 세그먼트 단위 인덱스 | 세그먼트가 많으면 검색이 느림. 적재 후 병합 |
| 대량 적재 중 그래프 빌드가 비쌈 | 새로 고침·병합마다 그래프 생성 | 적재 중 `refresh_interval: -1`, 복제본 0, 끝나고 되돌림 |
| `post_filter`는 k개를 고른 뒤 거름 | 결과가 k보다 적거나 0이 될 수 있음 | k-NN 안 `filter` 사용 |
| BM25와 벡터 점수는 단위가 다름 | 계산식이 다름 | 그냥 더하지 말고 검색 파이프라인으로 정규화·RRF |
| 하위 쿼리 후보에 없는 문서는 하이브리드에서도 못 나옴 | 결합은 후보 안에서만 | 하위 쿼리의 `k`·크기를 최종 `size`보다 넉넉히 |
| 근사 검색은 정답을 놓칠 수 있음 | ANN | 정확 검색 결과로 재현율을 재고 `ef_search` 조정 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `dimension` 오류로 문서 거절 | 벡터 길이가 매핑과 다름 | `GET /인덱스/_mapping`, 임베딩 모델 출력 차원 |
| 필터를 걸었더니 결과가 k보다 적음 | `post_filter` 사용 | k-NN 쿼리 안 `filter`로 이동 |
| 첫 검색만 매우 느림 | 그래프를 디스크에서 네이티브 메모리로 적재 | `POST /_plugins/_knn/warmup/인덱스`, `_plugins/_knn/stats` |
| `circuit_breaker_triggered: true` | 네이티브 메모리 한도 초과 | `graph_memory_usage_percentage`, 노드 메모리·양자화 |
| 하이브리드 결과가 BM25만 반영된 듯함 | 파이프라인을 안 붙임(`search_pipeline` 누락) | 요청 URL의 `search_pipeline`, `GET /_search/pipeline` |
| 재현율이 낮음 | `ef_search`·`m` 작음, 세그먼트 많음 | 정확 검색과 비교, `_cat/segments` |

## 확인 문제

1. LAB 6-1에서 `apple`의 점수가 0.952381인 이유를 계산으로 설명해 보세요.
2. "강남구 매장 중에서 이 사진과 비슷한 상품 10개"를 찾을 때 `post_filter`를 쓰면 생기는 문제와 올바른 방법은 무엇인가요?
3. BM25 점수 12.3과 k-NN 점수 0.9를 더해 정렬하면 안 되는 이유는 무엇인가요?
4. 1천만 건·768차원 벡터를 faiss HNSW(m 16)로 넣으려 합니다. 메모리를 대략 어떻게 추정하고, 부족하면 무엇을 바꾸나요?

<details><summary>답 보기</summary>

1. 검색 벡터 (1.2, 1.1)과 (1.0, 1.0)의 거리²는 0.04 + 0.01 = 0.05이고, l2 점수는 1 / (1 + 0.05) = 0.952381입니다.
2. k-NN이 전체에서 가까운 10개를 먼저 고른 뒤 강남구로 거르므로 결과가 10개보다 적거나 없을 수 있습니다. 매장 조건을 k-NN 쿼리 안 `filter`로 넣어 강남구 상품 중에서 가까운 10개를 찾습니다.
3. 두 점수는 계산식과 범위가 달라 BM25 쪽이 순위를 사실상 혼자 정합니다. 검색 파이프라인으로 쿼리별 정규화 후 가중 평균하거나 RRF로 순위를 결합합니다.
4. 약 1.1 × (4 × 768 + 8 × 16) × 1천만 ≈ 35GB의 네이티브 메모리가 필요합니다(복제본이 있으면 그만큼 더). 부족하면 양자화(fp16·바이트·PQ), `on_disk` 모드, 차원이 작은 모델, 노드 추가를 검토합니다.

</details>

---

[← 05 운영·관측·스냅샷](05-operations-snapshot.md) · [학습 순서](../learning-path.md) · [다음: 07 장애 훈련 →](07-incident-drills.md)
