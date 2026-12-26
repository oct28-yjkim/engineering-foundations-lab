# 05. Query API 딥다이브 — prefetch·하이브리드·재순위·그룹·추천

[← 04 HNSW·양자화](04-hnsw-quantization.md) · [학습 순서](../learning-path.md) · [다음: 06 운영 기능 →](06-operations-features.md)

[용어 사전](../glossary.md) · [공식 문서: Query API](https://qdrant.tech/documentation/search/search/) · [Hybrid queries](https://qdrant.tech/documentation/search/hybrid-queries/) · [Explore](https://qdrant.tech/documentation/search/explore/)

먼저 후보를 넓게 찾고 그중에서만 순위를 다시 매기면 계산량을 줄일 수 있습니다. Qdrant의 `prefetch`가 후보를 모으고 바깥쪽 `query`가 최종 순위를 정합니다. 서로 다른 검색에서 얻은 후보 목록을 합치는 방법도 비교합니다.

이 강의를 마치면:

- 밀집·희소 검색을 따로 실행한 뒤, RRF와 DBSF로 합친 점수를 손으로 계산해 맞춥니다.
- 희소 후보를 밀집 벡터로 재순위하고, 후보 수가 결과를 어떻게 제한하는지 봅니다.
- `group_by`로 문서 단위 결과를 만들고, `recommend`·`formula` 점수를 손계산과 비교합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Query API | 검색 요청 하나에 여러 단계 | `POST /collections/C/points/query`. 1.10부터의 통합 검색 API |
| prefetch | 1차 서류 심사 | 먼저 실행해 후보를 뽑는 하위 쿼리. 중첩 가능. `limit`이 후보 수 |
| 하이브리드 검색 | 두 심사위원 의견 합치기 | 밀집(의미)과 희소(단어) 결과를 합침 |
| RRF(Reciprocal Rank Fusion) | 등수만 보고 합산 | 목록마다 `1/(순위 + k)`를 더함. 점수 크기를 무시. Qdrant 기본 `k=2`, 순위는 0부터 |
| DBSF(Distribution-Based Score Fusion) | 점수를 같은 눈금으로 바꿔 합산 | 목록마다 평균 ± 3 표준편차를 0~1로 바꾼 뒤 더함 |
| 재순위(rerank) | 2차 면접 | 첫 검색으로 뽑은 후보에만 더 자세한 비교를 적용해 순서를 다시 정하는 작업 |
| `group_by` | 같은 문서 조각 묶기 | 페이로드 값별로 묶어 그룹마다 `group_size`개씩. 문서를 조각(chunk)으로 넣었을 때 문서 단위 결과 |
| recommend | "이건 좋고 저건 싫어" | 긍정·부정 예시 포인트로 검색 방향을 만듦 |
| discover | 목표 + 방향 제약 | 목표 벡터에 가까우면서 (긍정, 부정) 쌍의 긍정 쪽에 있는 포인트 |
| formula | 점수 공식 | `$score`와 페이로드 값을 더하고 곱해 최종 점수를 만듦(최신성·평점 가산) |
| batch | 쿼리 여러 개 한 번에 | `POST /points/query/batch`. 요청 왕복을 줄임 |

## 2. 구조

**물리 구조: 해당 없음** — Query API는 [00강 그림 0-1](00-overview-first-search.md#2-2-물리-구조)의 같은 qdrant 프로세스 안에서 실행되고 새 파일이나 프로세스를 만들지 않습니다. prefetch는 샤드·세그먼트마다 실행된 뒤 합쳐집니다([고정 소스 `local_shard/query.rs`](https://github.com/qdrant/qdrant/blob/6ab21cac18ebb6f4ae29102c7f8f5cc11affd5de/lib/collection/src/shards/local_shard/query.rs)).

### 2-1. 논리 구조

**그림 5-1. 논리 구조: prefetch 나무와 바깥 query**

```mermaid
flowchart LR
    D["prefetch A<br/>dense, limit 3"] -->|"후보 ID·순위"| F["바깥 query<br/>fusion rrf · dbsf"]
    S["prefetch B<br/>lexical, limit 3"] -->|"후보 ID·순위"| F
    F -->|"상위 limit"| R["결과"]
    S2["prefetch<br/>lexical, limit 2"] -->|"후보만"| RR["바깥 query<br/>dense 벡터로 재순위"]
    RR -->|"상위 limit"| R2["결과"]
    P3["prefetch<br/>dense, limit 6"] -->|"후보 + $score"| FM["바깥 query<br/>formula: $score + 0.1 × rating"]
    FM -->|"상위 limit"| R3["결과"]
```

| 바깥 query 종류 | 입력으로 쓰는 것 | 결과 점수 |
| --- | --- | --- |
| 벡터(재순위) | prefetch 후보 ID | 그 벡터와의 거리 |
| `{"fusion":"rrf"}` / `{"rrf":{"k":60}}` | 각 prefetch의 **순위** | Σ 1/(순위 + k) |
| `{"fusion":"dbsf"}` | 각 prefetch의 **점수 분포** | Σ 정규화 점수 |
| `{"formula":...}` | 후보의 `$score`와 페이로드 | 공식 값 |
| `{"recommend":...}`, `{"discover":...}` | 예시 포인트 ID나 벡터 | 전략별 점수 |

## 3. 동작 흐름

### 3-1. 하이브리드 검색(RRF) 한 번

**그림 5-2. 동작 흐름: prefetch 두 개와 RRF**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant Q as Query API
    participant D as dense 검색
    participant S as lexical 검색
    participant F as RRF 결합
    C->>Q: prefetch [dense limit 3, lexical limit 3], query {fusion: rrf}, limit 6
    par 동시에 실행
        Q->>D: [1,0,0,0] 상위 3
        D-->>Q: 1, 2, 3 (순위 0, 1, 2)
    and
        Q->>S: {indices:[0], values:[1]} 상위 3
        S-->>Q: 2, 4, 1 (순위 0, 1, 2)
    end
    Q->>F: 두 목록
    F->>F: ID별 Σ 1/(순위 + 2)
    F-->>C: 2(0.833) 1(0.75) 4(0.333) 3(0.25)
```

1. 두 prefetch는 서로 모릅니다. 각자 `limit`개만 넘깁니다.
2. RRF는 두 목록의 **합집합**에만 점수를 줍니다. 두 목록 모두에 없는 5·6은 `limit: 6`이어도 나오지 않습니다.

### 3-2. 손으로 먼저 계산하기

00강 6개 포인트에서 dense 쿼리 `[1,0,0,0]`, 희소 쿼리 `{indices:[0], values:[1]}`(점수 = lexical 차원 0의 값)입니다.

**검색 방식별 순위와 점수**

| ID | dense 순위(점수) | lexical 순위(점수) |
| --- | --- | --- |
| 1 | 0 (1.0) | 2 (4) |
| 2 | 1 (0.8) | 0 (6) |
| 3 | 2 (0.6) | — |
| 4 | — | 1 (5) |

**결합 방식별 최종 점수**

| ID | RRF k=2 | DBSF |
| --- | --- | --- |
| 1 | 1/2 + 1/4 = 0.75 | 0.667 + 0.333 = 1.0 |
| 2 | 1/3 + 1/2 = 0.833 | 0.5 + 0.667 = 1.167 |
| 3 | 1/4 = 0.25 | 0.333 |
| 4 | 1/3 = 0.333 | 0.5 |

DBSF는 목록마다 평균 μ와 **표본** 표준편차 σ(n−1로 나눔)를 구해 [μ−3σ, μ+3σ]를 [0, 1]로 바꿉니다. dense 목록 {1.0, 0.8, 0.6}은 μ=0.8, σ=0.2 → 범위 [0.2, 1.4], 1.0 → 0.667. lexical {6, 5, 4}는 μ=5, σ=1 → [2, 8], 6 → 0.667. 근거: [고정 소스 `score_fusion.rs`](https://github.com/qdrant/qdrant/blob/6ab21cac18ebb6f4ae29102c7f8f5cc11affd5de/lib/segment/src/common/score_fusion.rs)(μ±3σ, 분산을 `len − 1`로 나눔), RRF 기본 k는 [고정 소스 `reciprocal_rank_fusion.rs`](https://github.com/qdrant/qdrant/blob/6ab21cac18ebb6f4ae29102c7f8f5cc11affd5de/lib/segment/src/common/reciprocal_rank_fusion.rs)의 `DEFAULT_RRF_K = 2`.

## 4. 기능 한눈에

| 하고 싶은 것 | 요청 본문(`POST /collections/C/points/query`) |
| --- | --- |
| 기본 검색 | `{"query":[...],"using":"dense","limit":10}` |
| ID로 검색(그 포인트의 벡터 사용) | `{"query":1,"using":"dense"}` |
| 하이브리드 | `{"prefetch":[{...dense},{...sparse}],"query":{"fusion":"rrf"}}` |
| RRF 상수 바꾸기 | `"query":{"rrf":{"k":60}}` |
| 재순위 | `{"prefetch":{...싼 검색, "limit":100},"query":[...],"using":"late"}` |
| 문서 단위 묶기 | `POST .../points/query/groups` + `"group_by":"doc","group_size":2` |
| 추천 | `"query":{"recommend":{"positive":[2],"negative":[6],"strategy":"average_vector"}}` |
| 탐색 | `"query":{"discover":{"target":[...],"context":[{"positive":1,"negative":6}]}}` |
| 점수 공식 | `"query":{"formula":{"sum":["$score",{"mult":[0.1,"rating"]}]}}` |
| 여러 쿼리 | `POST .../points/query/batch` `{"searches":[...]}` |
| 페이로드 정렬·순회 | `"query":{"order_by":"rating"}` 또는 `scroll`(02강) |
| 점수 하한 | `"score_threshold":0.5` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　후보 검색과 재정렬 순서 → 각 단계에 남은 포인트와 순위

1. **Skydive에 요청** “이 실습에서 ‘후보 검색과 재정렬 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 5-1. dense와 sparse를 따로’입니다.
3. **결과 확인** **각 단계에 남은 포인트와 순위**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 재순위를 멀티벡터로 하는데 결과 품질이 기대보다 낮습니다. 무엇부터 확인합니까?

실행기 계획 · 출력 대조 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

서버가 떠 있는 터미널에서 진행합니다(처음이면 `source search/qdrant/labs/env.sh && lab_up`).

### LAB 5-1. dense와 sparse를 따로

```bash
C=$(qd_new); qd_fixture "$C"
SP='{"indices":[0],"values":[1]}'
top() { jq -c '[.result.points[] | [.id, (.score * 1000 | round / 1000)]]'; }
echo "dense : $(qd POST "/collections/$C/points/query" '{"query":[1,0,0,0],"using":"dense","limit":3}' | top)"
echo "sparse: $(qd POST "/collections/$C/points/query" "{\"query\":$SP,\"using\":\"lexical\",\"limit\":3}" | top)"
```

예상 출력:

<!-- lab: expect -->
```text
completed
dense : [[1,1],[2,0.8],[3,0.6]]
sparse: [[2,6],[4,5],[1,4]]
```

결과는 `[ID, 점수]`입니다. 합치기 전에 각 목록을 먼저 봐야, 최종 결과에서 어느 쪽이 무엇을 기여했는지 알 수 있습니다.

### LAB 5-2. RRF와 DBSF

```bash
HY="{\"prefetch\":[{\"query\":[1,0,0,0],\"using\":\"dense\",\"limit\":3},{\"query\":$SP,\"using\":\"lexical\",\"limit\":3}],\"limit\":6"
echo "rrf      : $(qd POST "/collections/$C/points/query" "$HY,\"query\":{\"fusion\":\"rrf\"}}" | top)"
echo "rrf k=60 : $(qd POST "/collections/$C/points/query" "$HY,\"query\":{\"rrf\":{\"k\":60}}}" | jq -c '[.result.points[].id]')"
echo "dbsf     : $(qd POST "/collections/$C/points/query" "$HY,\"query\":{\"fusion\":\"dbsf\"}}" | top)"
```

예상 출력:

<!-- lab: expect -->
```text
rrf      : [[2,0.833],[1,0.75],[4,0.333],[3,0.25]]
rrf k=60 : [2,1,4,3]
dbsf     : [[2,1.167],[1,1],[4,0.5],[3,0.333]]
```

- RRF 점수 0.833·0.75·0.333·0.25와 DBSF 점수 1.167·1.0·0.5·0.333이 3-2 표와 같습니다.
- `limit: 6`인데 4개만 나옵니다. 5·6은 어느 prefetch에도 없었기 때문입니다.
- k=60(다른 검색 엔진의 흔한 기본값)으로 바꿔도 이 데이터에서는 순서가 같습니다. k가 크면 순위 차이의 영향이 줄어 점수가 평평해집니다. 같은 RRF라는 이름이어도 제품마다 k가 달라 점수를 서로 비교할 수 없습니다.

### LAB 5-3. 재순위 — 후보에 없으면 못 올라온다

희소 검색으로 2개만 뽑고 dense로 다시 순위를 매깁니다. dense 1등인 포인트 1은 희소 상위 2개(2, 4)에 없습니다.

```bash
echo "후보 2개: $(qd POST "/collections/$C/points/query" "{\"prefetch\":{\"query\":$SP,\"using\":\"lexical\",\"limit\":2},
  \"query\":[1,0,0,0],\"using\":\"dense\",\"limit\":3}" | top)"
echo "후보 4개: $(qd POST "/collections/$C/points/query" "{\"prefetch\":{\"query\":$SP,\"using\":\"lexical\",\"limit\":4},
  \"query\":[1,0,0,0],\"using\":\"dense\",\"limit\":3}" | top)"
```

예상 출력:

<!-- lab: expect -->
```text
후보 2개: [[2,0.8],[4,0]]
후보 4개: [[1,1],[2,0.8],[3,0.6]]
```

후보를 2개로 잡으면 결과도 2개(2, 4)뿐이고 dense 정답 1등인 1이 빠집니다. 후보를 4개로 늘리자 1이 들어와 1등이 됩니다. 재순위 단계가 아무리 정확해도 1차 후보 수(`prefetch.limit`)가 결과의 상한입니다. 01강 LAB 1-5의 멀티벡터(MaxSim)는 보통 이 바깥 자리에서 씁니다.

### LAB 5-4. group_by — 그룹마다 몇 개씩

```bash
qd POST "/collections/$C/points/query/groups" '{"query":[1,0,0,0],"using":"dense","group_by":"tenant","group_size":2,"limit":2}' \
  | jq -c '[.result.groups[] | {group: .id, ids: [.hits[].id]}]'
```

예상 출력:

<!-- lab: expect -->
```text
[{"group":"alpha","ids":[1,2]},{"group":"beta","ids":[3,5]}]
```

`limit`은 **그룹 수**, `group_size`는 그룹 안 포인트 수입니다. alpha는 1·2(점수 1, 0.8), beta는 3·5(0.6, −0.6)입니다. 문서를 조각으로 나눠 넣었다면 `group_by: "doc"`으로 같은 문서 조각이 결과를 독차지하지 않게 합니다.

### LAB 5-5. recommend — 예시로 방향 만들기

포인트 2를 좋아하고 6을 싫어한다고 알려 줍니다. 기본 전략 `average_vector`는 쿼리 벡터를 `긍정 평균 + (긍정 평균 − 부정 평균)` = 2 × `[0.8,0.6]` − `[−1,0]` = `[2.6, 1.2]`로 만듭니다. 길이로 나누면 `[0.908, 0.419]`이고, 포인트 1과의 Cosine은 0.908, 포인트 3(`[0.6,0.8]`)과는 0.880입니다. 예시로 쓴 2와 6은 결과에서 빠집니다.

```bash
echo "average_vector: $(qd POST "/collections/$C/points/query" '{"query":{"recommend":{"positive":[2],"negative":[6]}},"using":"dense","limit":3}' | top)"
echo "best_score    : $(qd POST "/collections/$C/points/query" '{"query":{"recommend":{"positive":[2],"negative":[6],"strategy":"best_score"}},"using":"dense","limit":3}' | top)"
```

예상 출력:

<!-- lab: expect -->
```text
average_vector: [[1,0.908],[3,0.88],[4,0.419]]
best_score    : [[3,0.745],[1,0.722],[4,0.688]]
```

`best_score`는 평균 벡터를 만들지 않고 포인트마다 "가장 닮은 긍정 예시"와 "가장 닮은 부정 예시"를 비교합니다. 긍정 예시끼리 성격이 다를 때(예: 서로 다른 장르 두 편을 좋아함) 평균이 엉뚱한 중간 지점을 가리키는 문제를 피합니다. 같은 예시라도 전략에 따라 1·3의 순서가 바뀝니다.

### LAB 5-6. formula — 유사도에 평점 더하기

쿼리 `[0,1,0,0]`의 유사도에 `0.1 × rating`을 더합니다. 먼저 손으로 계산합니다: 4 = 1 + 0.2 = 1.2, 3 = 0.8 + 0.3 = 1.1, 2 = 0.6 + 0.4 = 1.0, 5 = 0.8 + 0.1 = 0.9, 1 = 0 + 0.5 = 0.5, 6 = 0.

```bash
echo "유사도만: $(qd POST "/collections/$C/points/query" '{"query":[0,1,0,0],"using":"dense","limit":6}' | top | jq -c 'sort_by(-.[1], .[0])')"
echo "formula : $(qd POST "/collections/$C/points/query" '{"prefetch":{"query":[0,1,0,0],"using":"dense","limit":6},
  "query":{"formula":{"sum":["$score",{"mult":[0.1,"rating"]}]}},"limit":6}' | top)"
echo "batch   : $(qd POST "/collections/$C/points/query/batch" '{"searches":[
  {"query":[1,0,0,0],"using":"dense","limit":1},{"query":[0,1,0,0],"using":"dense","limit":1}]}' | jq -c '[.result[] | [.points[].id]]')"
```

예상 출력:

<!-- lab: expect -->
```text
유사도만: [[4,1],[3,0.8],[5,0.8],[2,0.6],[1,0],[6,0]]
formula : [[4,1.2],[3,1.1],[2,1],[5,0.9],[1,0.5],[6,0]]
batch   : [[1],[4]]
```

- 유사도만으로는 3과 5가 0.8로 같았지만(동점은 서버 순서가 바뀔 수 있어 ID순으로 정렬해 출력), 평점을 더하자 3(1.1)이 5(0.9)보다 확실히 앞서고 2(1.0)가 5를 추월했습니다.
- `0.90000004`처럼 끝자리가 붙은 것은 float32 계산이라 위 `top` 함수가 셋째 자리에서 반올림했습니다.
- 가중치 0.1은 임의 값입니다. 운영에서는 평가 쿼리 세트로 정하고, `rating`이 없는 포인트의 기본값(`defaults`)도 정합니다.
- batch는 쿼리 두 개를 한 번에 보내 결과 목록 두 개를 받습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| prefetch에 없는 포인트는 최종 결과에 못 나옴 | 바깥 query는 후보만 다시 매김 | `prefetch.limit`을 최종 `limit`보다 넉넉히(보통 수 배). recall을 따로 측정 |
| RRF는 점수 크기를 버림 | 순위만 씀 | 한쪽 점수 차가 의미 있으면 DBSF·formula 검토 |
| DBSF는 후보가 적으면 흔들림 | 평균·표준편차를 후보 몇 개로 추정 | prefetch를 충분히 크게, 극단값 하나에 결과가 뒤집히는지 시험 |
| RRF 상수 k는 제품마다 다름 | Qdrant 기본 2, 다른 엔진은 흔히 60 | 제품 간 점수 비교 금지, 순위·recall로 비교 |
| 희소 벡터의 품질은 Qdrant 밖에서 결정 | 단어 가중치는 토크나이저·모델이 만듦 | LAB의 정수 가중치는 BM25·SPLADE 평가가 아님 |
| `group_by` 필드는 keyword·integer여야 하고 인덱스 권장 | 그룹 키를 모아야 함 | 큰 컬렉션은 페이로드 인덱스(02강) |
| recommend·discover는 개인화 모델이 아님 | 벡터 공간에서 방향만 계산 | 사용자 피드백 학습은 앱·별도 모델 |
| formula 가중치는 임의로 정하면 순위가 크게 흔들림 | 점수 단위가 다름(유사도 0~1 대 평점 0~5) | 평가 쿼리 세트·홀드아웃으로 정하고 기본값(`defaults`) 지정 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 하이브리드 결과가 `limit`보다 적음 | prefetch 합집합이 작음 | 각 prefetch를 따로 실행해 ID 목록 비교(LAB 5-1) |
| 재순위 후 정답이 사라짐 | 1차 후보에서 이미 빠짐 | `prefetch.limit`을 늘려 보고 결과 변화 확인(LAB 5-3) |
| 하이브리드가 dense 단독보다 나쁨 | 희소 쪽이 잡음, 또는 fusion 방식 부적합 | 평가 쿼리로 dense·sparse·rrf·dbsf recall 비교 |
| `group_by` 결과가 비어 있음 | 키 필드가 없거나 타입이 다름 | `scroll`로 페이로드 확인, `payload_schema` |
| recommend가 예시와 비슷한 것만 나옴 | 긍정 예시 하나, 부정 없음 | 부정 예시 추가 또는 `best_score` |
| formula에서 `rating` 없는 포인트가 위로 감 | 없는 값 처리 | `"defaults":{"rating":0}` 지정 |

## 확인 문제

1. dense 목록 [A, B, C], sparse 목록 [C, D]일 때 RRF(k=2) 점수를 구하세요.

<details><summary>답</summary>

A = 1/2 = 0.5, B = 1/3 ≈ 0.333, C = 1/4 + 1/2 = 0.75, D = 1/3 ≈ 0.333. 순서: C, A, B·D.

</details>

2. 재순위를 멀티벡터로 하는데 결과 품질이 기대보다 낮습니다. 무엇부터 확인합니까?

<details><summary>답</summary>

1차 prefetch 후보 안에 정답이 들어 있는지입니다. 후보 밖 정답은 재순위로 되찾을 수 없으니 `prefetch.limit`을 늘려 recall 변화를 봅니다.

</details>

3. `group_by: "tenant"`, `group_size: 2`, `limit: 2`의 결과 포인트는 최대 몇 개입니까?

<details><summary>답</summary>

그룹 2개 × 그룹당 2개 = 최대 4개입니다. `limit`은 그룹 수입니다.

</details>

4. RRF와 DBSF 중 "sparse 쪽 1등 점수가 2등보다 압도적으로 높다"는 정보를 쓰는 것은?

<details><summary>답</summary>

DBSF입니다. 점수 분포를 정규화해 크기 차이가 남습니다. RRF는 순위만 봅니다.

</details>
