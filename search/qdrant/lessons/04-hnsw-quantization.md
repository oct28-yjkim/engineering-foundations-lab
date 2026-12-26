# 04. HNSW 인덱스·양자화 딥다이브 — 얼마나 빨리, 얼마나 정확히

[← 03 쓰기 경로·저장](03-write-path-storage.md) · [학습 순서](../learning-path.md) · [다음: 05 Query API →](05-query-api.md)

[용어 사전](../glossary.md) · [공식 문서: Indexing](https://qdrant.tech/documentation/manage-data/indexing/) · [Quantization](https://qdrant.tech/documentation/manage-data/quantization/) · [논문: HNSW(Malkov & Yashunin 2016)](https://arxiv.org/abs/1603.09320)

**HNSW**는 서로 가까운 벡터를 연결해 두고 그 연결을 따라 후보를 찾습니다. 모든 벡터를 비교할 때보다 빠를 수 있지만 가까운 문서를 놓칠 수도 있습니다. 검색 범위와 벡터를 저장하는 크기를 바꿔 속도와 정확도를 비교합니다.

이 강의를 마치면:

- `exact=true` 결과를 정답으로 두고 recall@10을 직접 셉니다.
- `full_scan_threshold` 때문에 HNSW가 만들어져도 쓰이지 않는 상황을 재현합니다.
- `hnsw_ef`를 올리면 recall이 오르고, `m`·`ef_construct`가 낮으면 상한이 막히는 것을 측정합니다.
- int8 양자화 전후의 파일 크기와, 재채점을 끈 근사 점수를 비교합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 풀 스캔(full scan) | 명단을 처음부터 끝까지 | 세그먼트의 모든 벡터와 거리를 계산. 항상 정답 |
| `exact=true` | 일부러 전부 비교 | 쿼리 하나를 풀 스캔으로 실행하는 파라미터. recall의 정답으로 씀 |
| HNSW | 층이 있는 지하철 노선도 | 비슷한 벡터끼리 여러 층으로 연결한 그래프. 위층에서 넓게 탐색하고 아래층에서 가까운 후보를 좁힙니다. |
| `m` | 역마다 연결된 노선 수 | 노드 하나가 가지는 이웃 수(기본 16). 클수록 정확·메모리 증가 |
| `ef_construct` | 노선 깔 때 둘러보는 역 수 | 그래프를 만들 때 후보 목록 크기(기본 100). 클수록 그래프 품질↑·생성 느림 |
| `hnsw_ef` | 검색 때 둘러보는 역 수 | 쿼리 시 후보 목록 크기. 클수록 recall↑·느림. `limit`보다 작으면 `limit`을 씀 |
| `full_scan_threshold` | 이 크기 미만이면 그냥 전부 비교 | 세그먼트(또는 필터 통과분)가 이 크기(KB, 기본 10,000)보다 작으면 HNSW 대신 풀 스캔 |
| recall@10 | 정답 10개 중 몇 개 찾았나 | `exact` 상위 10개와 근사 상위 10개의 교집합 ÷ 10 |
| 양자화(quantization) | 사진을 작은 해상도로 | float32를 int8(scalar)·비트(binary) 등으로 줄여 저장. 근사 점수 계산이 빨라지고 메모리 감소 |
| 재채점(rescore) | 후보만 원본 사진으로 다시 보기 | 양자화로 뽑은 후보를 원본 벡터로 다시 계산. 기본 켜짐 |
| oversampling | 후보를 넉넉히 뽑기 | 재채점 전에 `limit × 배수`만큼 후보를 뽑음 |

## 2. 구조

### 2-1. 물리 구조

**그림 4-1. 물리 구조: 인덱스된 세그먼트 하나의 파일(2만 개 × 64차원)**

```mermaid
flowchart TB
    subgraph RAM["컨테이너 메모리(mmap 페이지 캐시 포함)"]
        P["qdrant 검색 스레드"]
        QD[("quantized.data<br/>int8 · 약 1.3MB<br/>always_ram")]
    end
    subgraph DISK["/qdrant/storage/…/segments/UUID"]
        MX[("vector_storage/matrix.dat<br/>float32 원본 · 약 5MB")]
        QF[("vector_storage/quantized.data<br/>디스크 사본")]
        GR[("vector_index/graph.bin<br/>links_compressed.bin<br/>HNSW 이웃 목록 · 약 0.9MB")]
    end
    P -->|"① 그래프 탐색"| GR
    P -->|"② 근사 점수"| QD
    P -->|"③ 재채점: 후보만 원본 읽기"| MX
    QF -.->|"시작 시 적재"| QD
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class P proc
    class QD,MX,QF,GR store
```

| 구성 요소 | 크기 계산 | 하는 일 |
| --- | --- | --- |
| `matrix.dat` | 포인트 수 × 차원 × 4바이트 = 20,000 × 64 × 4 ≈ 5,000KB | 원본 벡터. 재채점·`exact`에 씀 |
| `quantized.data` | 포인트 수 × 차원 × 1바이트 + 보정값 ≈ 1,300KB | int8 양자화 벡터. `always_ram: true`면 메모리에 상주 |
| `links_compressed.bin` | 대략 포인트 수 × `m` × 2(0층) × 몇 바이트(압축) | HNSW 이웃 목록 |

원본을 디스크(mmap)에 두고 양자화본만 메모리에 두면, 메모리는 약 1/4로 줄고 재채점 때 후보 몇십 개만 디스크에서 읽습니다. 1.19는 이런 배치를 `memory` 설정으로 고릅니다(옛 `on_disk`는 사용 중단 예정) — [공식 Memory tiers](https://qdrant.tech/documentation/ops-configuration/memory-tiers/).

### 2-2. 논리 구조

**그림 4-2. 논리 구조: HNSW 층과 탐색 경로**

```mermaid
flowchart LR
    Q["쿼리"] -->|"진입점"| L2["2층<br/>노드 몇 개, 먼 연결"]
    L2 -->|"가장 가까운 노드로 내려감"| L1["1층<br/>노드 더 많음"]
    L1 -->|"내려감"| L0["0층<br/>모든 노드, 이웃 2m개"]
    L0 -->|"hnsw_ef개 후보 유지하며 확장"| CAND["후보 목록"]
    CAND -->|"상위 limit개"| R["결과"]
    PL["쿼리 계획"] -.->|"세그먼트가 full_scan_threshold 미만이면"| FS["풀 스캔"]
    FS -->|"전부 비교"| R
```

- 위층일수록 노드가 적고 연결이 멉니다. 위에서 대략적인 위치를 찾고 0층에서 촘촘히 찾습니다.
- 0층에서 후보 목록 크기가 `hnsw_ef`입니다. 목록이 작으면 근처에 있는 진짜 이웃을 놓칩니다.
- 쿼리 계획이 HNSW를 쓸지 풀 스캔을 쓸지 **세그먼트마다** 정합니다.

## 3. 동작 흐름

### 3-1. 쿼리 하나가 세그먼트 하나에서 실행될 때

**그림 4-3. 동작 흐름: 쿼리 계획과 재채점**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant PL as 쿼리 계획
    participant H as HNSW 그래프
    participant QV as 양자화 벡터(RAM)
    participant OV as 원본 벡터(matrix.dat)
    C->>PL: query, limit=10, hnsw_ef=40
    alt exact=true 또는 세그먼트 < full_scan_threshold
        PL->>OV: 전부 비교
    else HNSW 사용
        PL->>H: 진입점부터 층을 내려가며 탐색
        H->>QV: 이웃 노드 거리 계산(근사)
        QV-->>H: 근사 거리
        H-->>PL: 후보 max(hnsw_ef, limit)개
        opt rescore=true(기본)
            PL->>OV: 후보만 원본으로 다시 계산
        end
    end
    PL-->>C: 상위 10개
```

1. HNSW 탐색 중 거리 계산은 양자화가 있으면 양자화 벡터로 합니다. 빠르지만 근사입니다.
2. 재채점이 켜져 있으면 최종 점수는 원본 벡터 기준입니다. 끄면 근사 점수가 그대로 나옵니다(LAB 4-4).
3. 재채점은 **후보 안에서 순서만** 고칩니다. 그래프 탐색에서 놓친 정답은 되찾지 못합니다.

### 3-2. recall 계산 방법

쿼리 50개마다 `exact=true`로 상위 10개 정답을 구하고, 같은 쿼리를 HNSW로 실행해 겹치는 수를 셉니다. recall@10 = 겹친 수 합 ÷ 500. 계산은 [labs/qd_index.py](../labs/qd_index.py)의 `recall` 명령이 합니다(표준 라이브러리만 사용).

## 4. 기능 한눈에

| 하고 싶은 것 | 설정 |
| --- | --- |
| 그래프 품질 | 컬렉션·벡터 설정 `"hnsw_config":{"m":16,"ef_construct":100}` |
| 풀 스캔 경계 | `"hnsw_config":{"full_scan_threshold":10000}` (KB) |
| 인덱스 생성 시작 크기 | `"optimizers_config":{"indexing_threshold":10000}` (KB, 0이면 인덱스 안 함) |
| 검색 폭 | 쿼리 `"params":{"hnsw_ef":64}` |
| 정답 확인용 풀 스캔 | 쿼리 `"params":{"exact":true}` |
| int8 양자화 | `"quantization_config":{"scalar":{"type":"int8","quantile":0.99,"always_ram":true}}` |
| 이진 양자화(32배 축소) | `"quantization_config":{"binary":{"always_ram":true}}` |
| 재채점·후보 배수 | 쿼리 `"params":{"quantization":{"rescore":true,"oversampling":2.0}}` |
| 양자화 무시 | 쿼리 `"params":{"quantization":{"ignore":true}}` |
| 이름별 HNSW 끄기 | 벡터 설정 `"hnsw_config":{"m":0}` (재순위 전용 멀티벡터 등) |

1.19.1의 양자화 종류는 scalar·product·binary·turbo, 원본 datatype은 float32·float16·uint8·turbo4입니다. 이름이 비슷해도 단계가 다릅니다(양자화는 원본 옆에 근사본을 추가, datatype은 원본 자체의 형식) — [고정 소스 `quantized_vectors/config.rs`](https://github.com/qdrant/qdrant/blob/6ab21cac18ebb6f4ae29102c7f8f5cc11affd5de/lib/segment/src/vector_storage/quantized/quantized_vectors/config.rs).

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　탐색 폭과 양자화 설정 → 정확 검색과 겹치는 상위 결과 수

1. **Skydive에 요청** “이 실습에서 ‘탐색 폭과 양자화 설정’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 4-1. HNSW가 있어도 쓰지 않는 경우’입니다.
3. **결과 확인** **정확 검색과 겹치는 상위 결과 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 포인트 1,000개짜리 컬렉션에서 hnsw&#95;ef를 4로 낮춰도 recall이 1.0입니다. 왜입니까?

실행기 계획 · 출력 대조 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

서버가 떠 있는 터미널에서 진행합니다(처음이면 `source search/qdrant/labs/env.sh && lab_up`). 컬렉션마다 64차원 2만 개를 넣고 인덱스가 다 만들어질 때까지 기다립니다(각 10초 안팎). 군집 퍼짐(`--spread 2.0`)을 크게 잡아 근사 검색이 일부러 어렵게 만든 데이터입니다. recall 숫자는 그래프를 만들 때의 스레드 순서에 따라 실행마다 ±0.03쯤 달라지므로 예상 출력은 범위로 비교합니다.

### LAB 4-1. HNSW가 있어도 쓰지 않는 경우

`indexing_threshold`를 100KB로 낮춰 HNSW는 만들게 하고, `full_scan_threshold`는 기본값(10,000KB) 그대로 둡니다. 세그먼트 하나가 약 5,000KB라 쿼리 계획은 풀 스캔을 고릅니다.

```bash
A=$(qd_new default)
qd PUT "/collections/$A" '{"vectors":{"size":64,"distance":"Euclid"},"optimizers_config":{"indexing_threshold":100}}' > /dev/null
python3 search/qdrant/labs/qd_index.py load "$A"
python3 search/qdrant/labs/qd_index.py wait "$A"
python3 search/qdrant/labs/qd_index.py recall "$A" --efs 10,40
```

예상 출력:

<!-- lab: expect -->
```text
적재 20000개 dim=64 요청 20번, 마지막 응답 status=completed
status=green points=20000 indexed=20000
search         recall@10
hnsw_ef=10         1.000
hnsw_ef=40         1.000
```

`indexed=20000`이라 인덱스는 다 만들어졌는데 `hnsw_ef=10`에서도 recall이 1.000입니다. HNSW를 거치지 않고 풀 스캔했기 때문입니다. 작은 데이터로 "HNSW가 정확하다" 또는 "느리다"를 판단하면 안 되는 이유입니다. [고정 config.yaml의 기본값](https://github.com/qdrant/qdrant/blob/6ab21cac18ebb6f4ae29102c7f8f5cc11affd5de/config/config.yaml)에서 `full_scan_threshold_kb: 10000`을 확인할 수 있습니다.

### LAB 4-2. hnsw_ef를 올리면 recall이 오른다

같은 데이터로 `full_scan_threshold`를 10KB로 내려 HNSW를 강제로 쓰게 합니다. 그래프는 기본값(`m=16`, `ef_construct=100`)입니다.

```bash
B=$(qd_new m16)
qd PUT "/collections/$B" '{"vectors":{"size":64,"distance":"Euclid"},
  "hnsw_config":{"m":16,"ef_construct":100,"full_scan_threshold":10},"optimizers_config":{"indexing_threshold":100}}' > /dev/null
python3 search/qdrant/labs/qd_index.py load "$B" > /dev/null
python3 search/qdrant/labs/qd_index.py wait "$B"
python3 search/qdrant/labs/qd_index.py recall "$B" --efs 10,40,100,200
```

예상 출력(범위로 비교):

<!-- lab: expect match=regex -->
```text
status=green points=20000 indexed=20000
search\s+recall@10
hnsw_ef=10\s+0\.[4-6]\d\d
hnsw_ef=40\s+0\.[78]\d\d
hnsw_ef=100\s+0\.9\d\d
hnsw_ef=200\s+0\.9\d\d
```

출력 예시:

```text
status=green points=20000 indexed=20000
search         recall@10
hnsw_ef=10         0.602
hnsw_ef=40         0.842
hnsw_ef=100        0.954
hnsw_ef=200        0.988
```

`hnsw_ef`가 10 → 200으로 커지면 recall이 약 0.57 → 0.98로 오릅니다. 대신 쿼리마다 둘러보는 노드가 늘어 느려집니다. 운영에서는 목표 recall(예: 0.95)을 정하고 그것을 넘는 가장 작은 `hnsw_ef`를 고릅니다. 속도와 함께 재는 방법은 [벤치마크 재현 LAB](../labs/benchmark.md)에 있습니다.

### LAB 4-3. 그래프가 엉성하면 hnsw_ef로도 못 올린다

`m=4`, `ef_construct=16`으로 그래프를 엉성하게 만듭니다.

```bash
D=$(qd_new m4)
qd PUT "/collections/$D" '{"vectors":{"size":64,"distance":"Euclid"},
  "hnsw_config":{"m":4,"ef_construct":16,"full_scan_threshold":10},"optimizers_config":{"indexing_threshold":100}}' > /dev/null
python3 search/qdrant/labs/qd_index.py load "$D" > /dev/null
python3 search/qdrant/labs/qd_index.py wait "$D" > /dev/null
python3 search/qdrant/labs/qd_index.py recall "$D" --efs 10,40,100,200
```

예상 출력(범위로 비교):

<!-- lab: expect match=regex -->
```text
search\s+recall@10
hnsw_ef=10\s+0\.[0-3]\d\d
hnsw_ef=40\s+0\.[2-5]\d\d
hnsw_ef=100\s+0\.[3-6]\d\d
hnsw_ef=200\s+0\.[4-7]\d\d
```

출력 예시:

```text
search         recall@10
hnsw_ef=10         0.194
hnsw_ef=40         0.436
hnsw_ef=100        0.550
hnsw_ef=200        0.636
```

`hnsw_ef`를 200까지 올려도 LAB 4-2의 `hnsw_ef=10`과 비슷한 수준입니다. 이웃 연결이 적으면 탐색이 갈 수 있는 길 자체가 없어서 후보를 늘려도 정답에 닿지 못합니다. `m`·`ef_construct`는 컬렉션 설정이라 바꾸면 인덱스를 다시 만들어야 합니다.

### LAB 4-4. int8 양자화: 파일 크기와 근사 점수

`default_segment_number: 1`로 세그먼트를 하나로 모은 뒤 가장 큰 세그먼트의 파일 크기를 봅니다. 이어서 같은 쿼리를 정답(`exact`)·재채점 끔·재채점 켬(기본)·재채점 + 후보 4배로 실행합니다. 이 컬렉션은 `full_scan_threshold`가 기본값이라 HNSW 대신 **양자화 벡터를 전부 비교**하는 경로를 탑니다. 그래프 탐색 오차 없이 양자화 오차만 볼 수 있습니다.

```bash
Q=$(qd_new int8)
qd PUT "/collections/$Q" '{"vectors":{"size":64,"distance":"Euclid"},
  "optimizers_config":{"indexing_threshold":100,"default_segment_number":1},
  "quantization_config":{"scalar":{"type":"int8","quantile":0.99,"always_ram":true}}}' > /dev/null
python3 search/qdrant/labs/qd_index.py load "$Q" > /dev/null
python3 search/qdrant/labs/qd_index.py wait "$Q" > /dev/null
qdx "cd /qdrant/storage/collections/$Q/0/segments && S=\$(du -k */vector_storage/matrix.dat | sort -n | tail -1 | cut -d/ -f1 | cut -f2) \
  && du -k \$S/vector_storage/matrix.dat \$S/vector_storage/quantized.data | sed 's|[^\t]*/||'"
QV=$(python3 -c 'import sys; sys.path.insert(0, "search/qdrant/labs"); import json, qd_index as q
print(json.dumps(q.vectors(20001, 64, 7, 2.0)[20000]))')
for p in '{"exact":true}' '{"quantization":{"rescore":false}}' '{"quantization":{"rescore":true}}' \
         '{"quantization":{"rescore":true,"oversampling":4}}'; do
  printf '%-52s ' "$p"
  qd POST "/collections/$Q/points/query" "{\"query\":$QV,\"limit\":3,\"params\":$p}" \
    | jq -c '[.result.points[] | [.id, (.score * 1000 | round / 1000)]]'
done
```

예상 출력:

<!-- lab: expect -->
```text
5004	matrix.dat
1332	quantized.data
{"exact":true}                                       [[15095,17.591],[12312,17.706],[3710,17.707]]
...
{"quantization":{"rescore":true,"oversampling":4}}   [[15095,17.591],[12312,17.706],[3710,17.707]]
```

가운데 두 줄은 실행마다 달라서 비교하지 않습니다. 한 번 실행한 전체 결과입니다.

출력 예시:

```text
5004	matrix.dat
1332	quantized.data
{"exact":true}                                       [[15095,17.591],[12312,17.706],[3710,17.707]]
{"quantization":{"rescore":false}}                   [[15095,17.595],[1132,17.735],[3710,17.755]]
{"quantization":{"rescore":true}}                    [[15095,17.591],[3710,17.707],[1132,18]]
{"quantization":{"rescore":true,"oversampling":4}}   [[15095,17.591],[12312,17.706],[3710,17.707]]
```

읽는 법:

- `matrix.dat` 5,004KB(float32 원본) 대 `quantized.data` 1,332KB(int8). 원본의 약 27%입니다. 64바이트 벡터 2만 개(1,250KB)에 보정값이 조금 붙은 크기입니다.
- **재채점 끔:** 점수가 정답과 0.01~0.05쯤 다르고, 정답 2등(12312) 대신 1132가 들어왔습니다. int8로 반올림한 벡터로 계산했기 때문입니다. int8 변환 범위(`quantile`)를 표본으로 정하므로 근사 결과는 컬렉션을 만들 때마다 조금씩 달라집니다.
- **재채점 켬(기본):** 점수는 원본 기준으로 고쳐졌지만 12312는 여전히 없습니다. 근사 단계에서 `limit`(3)개만 뽑았고 그 안에 12312가 없었기 때문입니다. 재채점은 후보 안의 순서만 고칩니다(그림 4-3의 6번).
- **재채점 + `oversampling: 4`:** 근사 단계에서 3 × 4 = 12개를 뽑아 원본으로 다시 계산하니 정답과 같아졌습니다. 원본은 후보 12개만 읽으므로 원본을 디스크에 두어도 비용이 작습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 세그먼트가 `full_scan_threshold`(기본 10,000KB) 미만이면 HNSW를 안 씀 | 작으면 풀 스캔이 더 빠름 | 작은 데이터로 HNSW 성능·recall을 판단하지 않음. 실험은 임계값을 낮추거나 충분히 큰 데이터로 |
| `indexing_threshold`(기본 10,000KB) 미만이면 인덱스를 안 만듦 | 작은 세그먼트는 인덱스 비용이 이득보다 큼 | `indexed_vectors_count`로 실제 생성 확인 |
| `m`·`ef_construct`를 바꾸면 인덱스 재생성 | 그래프 구조가 바뀜 | 큰 컬렉션은 새 컬렉션에 만들어 별칭 전환(06강) |
| `hnsw_ef`가 `limit`보다 작으면 `limit` 사용 | 후보가 결과 수보다 적을 수 없음 | `limit=10`에서 `hnsw_ef=8`과 `10`은 같은 결과 |
| recall은 데이터 분포에 따라 크게 다름 | 군집이 뚜렷하면 쉽고, 고르게 퍼지면 어려움 | 실제 임베딩 표본과 실제 쿼리로 측정 |
| 필터가 좁으면 HNSW 그래프가 끊길 수 있음 | 조건을 통과한 노드만 따라가면 연결이 사라짐 | 필터 필드에 페이로드 인덱스(02강) — Qdrant가 필터용 추가 연결과 풀 스캔 전환을 씀 |
| 재채점은 놓친 후보를 되찾지 못함 | 후보 안에서만 다시 계산 | recall이 낮으면 `oversampling`·`hnsw_ef`를 함께 올림 |
| 양자화도 메모리 0이 아님 | 원본(mmap)·양자화본·그래프가 함께 있음 | 노드 메모리 = 양자화본 + 그래프 + 자주 읽는 원본 페이지 + 페이로드 인덱스 |
| int8은 `quantile` 밖 값을 자름 | 극단값 몇 개 때문에 해상도가 떨어지는 것을 막음 | 기본 0.99. recall이 떨어지면 조정 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| HNSW 설정을 바꿔도 결과·속도가 그대로 | 풀 스캔 경로(세그먼트가 작음) | `exact=true`와 recall 비교, `full_scan_threshold` 확인 |
| `indexed_vectors_count`가 0 | 세그먼트가 `indexing_threshold` 미만 | `GET /collections/C`의 `optimizer_config` |
| recall이 목표보다 낮음 | `hnsw_ef` 부족 또는 그래프 엉성 | LAB 4-2·4-3처럼 `hnsw_ef`를 올려 보고, 안 오르면 `m`·`ef_construct` |
| 필터 검색만 recall이 낮음 | 필터 필드 인덱스 없음 | `payload_schema`, 같은 필터로 `exact` 비교 |
| 양자화 후 순위가 조금 바뀜 | `rescore: false` 또는 oversampling 부족 | 쿼리에 `"quantization":{"rescore":true,"oversampling":2}` |
| 메모리가 예상보다 큼 | 원본이 메모리에 올라가 있음(InRam) | 벡터 설정의 저장 위치·`always_ram`, `$QDC stats --no-stream` |

## 확인 문제

1. 포인트 1,000개짜리 컬렉션에서 `hnsw_ef`를 4로 낮춰도 recall이 1.0입니다. 왜입니까?

<details><summary>답</summary>

세그먼트가 `full_scan_threshold`보다 작아서 쿼리 계획이 HNSW 대신 풀 스캔을 골랐기 때문입니다. 또 `hnsw_ef`가 `limit`보다 작으면 `limit`을 씁니다.

</details>

2. LAB 4-3에서 `hnsw_ef`를 200으로 올려도 recall이 0.6을 넘지 못한 이유는?

<details><summary>답</summary>

`m=4`, `ef_construct=16`이면 노드마다 이웃 연결이 적어 그래프에 정답으로 가는 길이 없습니다. 검색 폭이 아니라 그래프 품질이 상한을 정합니다.

</details>

3. int8 양자화에서 재채점을 켜면 recall이 1.0이 됩니까?

<details><summary>답</summary>

아닙니다. 재채점은 이미 뽑은 후보의 점수와 순서만 원본으로 고칩니다. 후보에 없는 정답은 되찾지 못합니다. 후보를 늘리려면 `oversampling`·`hnsw_ef`를 올립니다.

</details>

4. 64차원 float32 벡터 1억 개의 원본 크기와 int8 양자화본 크기를 대략 계산하세요.

<details><summary>답</summary>

원본 1억 × 64 × 4B ≈ 25.6GB, int8 1억 × 64 × 1B ≈ 6.4GB(+보정값). 여기에 HNSW 그래프·페이로드·복제본이 더해집니다.

</details>
