# Qdrant 벤치마크 재현 LAB — recall과 QPS의 교환 곡선

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 탐색 범위 → 같은 정답 집합에서의 재현율과 초당 질의 수

1. **Skydive에 요청** “이 문서에서 ‘탐색 범위’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 작은 데이터로 정답을 먼저 확인하세요. 같은 환경에서 조건 하나만 바꿔 여러 번 측정하고 단위와 반복 범위를 적으세요.
3. **결과 확인** **같은 정답 집합에서의 재현율과 초당 질의 수**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[Qdrant 코스](../README.md) · [벤치마크 지도](../../../databases/benchmarks/README.md) · [결과 읽는 법과 함정](../../../databases/benchmarks/reading-results.md) · [ANN-Benchmarks](https://ann-benchmarks.com/) · [VectorDBBench](https://github.com/zilliztech/VectorDBBench)

| 칸 | 내용 |
| --- | --- |
| 목적 | 같은 데이터에서 `hnsw_ef`·`m`·양자화를 바꿔 recall ↔ QPS 곡선을 직접 그립니다. |
| 관련 강의 | [04 HNSW·양자화](../lessons/04-hnsw-quantization.md)(개념·LAB 4-1~4-4), [00 개요](../lessons/00-overview-first-search.md) |
| 구조 | [강의 00 그림 0-1](../lessons/00-overview-first-search.md#2-구조) 단일 노드(1GiB·2CPU 제한) |
| 제약 | 노트북 한 대·쿼리 하나씩 보내는 방식이라 QPS 절댓값은 운영 비교에 쓰지 않습니다. 비용 $0, 기본 러너에서 빠짐. |

**한 줄 요약:** 벡터 검색 벤치마크는 속도만 보지 않고 **얼마나 정확한가(recall)**를 같이 봅니다. ANN-Benchmarks는 같은 데이터에서 파라미터를 바꿔 가며 recall ↔ QPS 곡선을 그리고, VectorDBBench는 이를 DB 서버 단위(필터·동시성·적재 포함)로 넓힙니다. 이 LAB은 ANN-Benchmarks 방식대로 쿼리를 하나씩 보내며 Qdrant의 `hnsw_ef`·`m`·양자화를 바꿔 곡선을 그리고, **작은 컬렉션에서는 HNSW가 아예 안 만들어지는 함정**도 확인합니다.

이 LAB을 마치면:

- recall@k를 정답 이웃(전수 계산)과 비교해 직접 셉니다.
- `hnsw_ef`(검색 폭)를 올리면 recall이 오르고 QPS가 내려가는 곡선을 그립니다.
- `m`·`ef_construct`(그래프 품질)가 낮으면 `hnsw_ef`를 올려도 recall이 회복되지 않는 것을 봅니다.
- ANN-Benchmarks HDF5 파일(`train`/`test`/`neighbors`)을 그대로 넣어 공식 데이터로 같은 측정을 하는 방법을 압니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| ANN | 대충 가장 가까운 이웃 | 정확도를 조금 포기하고 빠르게 찾는 근사 최근접 이웃 검색 |
| recall@10 | 정답 10명 중 몇 명 찾았나 | 전수 계산한 진짜 이웃 10개와 결과 10개의 겹침 비율 |
| HNSW | 층이 있는 지하철 노선도 | 위층은 듬성듬성 멀리, 아래층은 촘촘히 가까이 연결한 그래프 |
| `m` | 역마다 연결된 노선 수 | 노드당 연결 수. 크면 정확하지만 메모리·인덱스 시간 증가 |
| `ef_construct` | 노선도 만들 때 둘러보는 역 수 | 인덱스 생성 시 후보 폭 |
| `hnsw_ef` | 검색할 때 둘러보는 역 수 | 검색 시 후보 폭. 쿼리마다 바꿀 수 있음 |
| int8 양자화 | 사진을 저화질로 저장 | float32를 8비트 정수로 줄여 메모리·연산을 줄임 |

## 2. 측정 흐름

**그림 0-1. 논리 구조: 데이터 준비·업로드·쿼리·지표 측정 경로**

```mermaid
flowchart LR
    D["데이터<br/>합성(군집) 또는 ANN-Benchmarks HDF5"] --> GT["정답 이웃<br/>numpy 전수 계산 또는 HDF5 neighbors"]
    D --> U["Qdrant 업로드<br/>1,000개씩"]
    U --> IX["최적화 완료(green)<br/>HNSW 생성"]
    IX --> Q["쿼리 1,000개를 하나씩<br/>exact / hnsw_ef=8..256"]
    Q --> M["recall@10 · QPS · p50 · p99"]
    GT --> M
```

[ann.py](bench/ann.py)는 표준 라이브러리 `urllib`로 REST API를 부르고 numpy로 정답을 계산합니다. 합성 데이터는 실제 임베딩처럼 **군집이 있도록**(중심 1,000개 주변에 정규분포) 만듭니다. 완전 균등 난수는 실제 데이터보다 훨씬 어려워 결과가 비현실적입니다.

## 3. LAB

### LAB 1. 준비

이 코스의 [Compose](../compose.yaml)는 외부와 격리된 `internal` 네트워크라서 호스트 포트로 접속되지 않습니다(이 LAB 작성 중 확인: `127.0.0.1:16333` 연결 거부). 벤치마크는 **별도 컨테이너**를 같은 이미지·CPU 한도로 띄웁니다.

```bash
docker run -d --name qdrant-bench -p 127.0.0.1:6333:6333 --cpus 2 --memory 2g \
  -e QDRANT__TELEMETRY_DISABLED=true qdrant/qdrant:v1.19.1
sleep 3; curl -s --noproxy '*' http://127.0.0.1:6333/readyz; echo
python3 -m venv ~/qdrant-venv && source ~/qdrant-venv/bin/activate
pip install numpy h5py
A=~/engineering-foundations-lab/search/qdrant/labs/bench/ann.py
```

### LAB 2. 기본 곡선 (10만 벡터, 128차원, m=16)

```bash
python3 $A --synthetic 100000 --dim 128 --spread 1.0
```

예상 출력(4 vCPU 호스트, 컨테이너 CPU 2개):

```text
정답(전수 계산) 1000개: 1.6s
train (100000, 128), test (1000, 128), metric Cosine, m=16, ef_construct=100, quant=none
업로드 7.7s, 인덱스 완료까지 23.7s, indexed_vectors_count=100000
search         recall@10     qps   p50_ms   p99_ms
exact              1.000     214     4.58     6.56
hnsw_ef=8          0.876     785     1.28     1.90
hnsw_ef=16         0.951    1058     0.92     1.39
hnsw_ef=32         0.993     937     1.05     1.64
hnsw_ef=64         1.000     909     1.08     1.47
hnsw_ef=128        1.000     838     1.19     1.51
hnsw_ef=256        1.000     726     1.32     2.08
```

읽는 법:

- **exact**(전수 검색)는 정의상 recall 1.0이고 214 QPS입니다. 10만 개라 아직 감당할 만하지만 데이터에 비례해 느려집니다.
- `hnsw_ef`를 올리면 recall이 0.876 → 1.000으로 오르고 QPS는 내려갑니다. **recall 0.99 이상에서 가장 빠른 점**(여기서는 `hnsw_ef=32`, 937 QPS, exact의 4.4배)이 실무 기준점입니다.
- `hnsw_ef=8`의 QPS가 16보다 낮은 것은 첫 측정 구간의 워밍업 때문입니다. 순서를 바꿔 다시 재면 사라집니다. 쿼리 1,000개 × 1회라 ±10%는 오차로 봅니다.
- p50 1ms 안팎 중 상당 부분은 Python HTTP 왕복입니다. Qdrant 내부 시간은 응답의 `time` 필드로 볼 수 있습니다.

### LAB 3. 그래프 품질을 낮추면 (m=4, ef_construct=32)

```bash
python3 $A --m 4 --ef-construct 32 --efs 16,32,64,128 | tail -6
```

```text
search         recall@10     qps   p50_ms   p99_ms
exact              1.000     303     3.13     5.20
hnsw_ef=16         0.225     918     1.07     1.88
hnsw_ef=32         0.344     778     1.24     2.22
hnsw_ef=64         0.488     774     1.25     2.18
hnsw_ef=128        0.623     856     1.16     1.53
```

연결이 너무 적은 그래프는 군집 사이를 건너가지 못해 **검색 폭을 8배 늘려도 recall 0.62**에 머뭅니다. QPS 표만 보면 m=16과 비슷해 보이는 것이 함정입니다. 벡터 DB 비교표에서는 반드시 **같은 recall에서의 QPS**를 봅니다. [함정 8](../../../databases/benchmarks/reading-results.md#함정-8-정확도를-같이-안-본다-벡터-검색)

### LAB 4. int8 양자화

```bash
python3 $A --quant int8 --efs 16,64 | tail -4
```

```text
search         recall@10     qps   p50_ms   p99_ms
exact              1.000     306     3.13     6.54
hnsw_ef=16         0.923    1223     0.80     1.13
hnsw_ef=64         0.957    1132     0.84     1.26
```

QPS는 m=16·float32보다 15~25% 높지만, `hnsw_ef=64`에서도 recall이 0.957에서 멈췄습니다(float32는 1.000). 8비트로 줄인 거리로 순위를 매기면서 생긴 오차입니다. Qdrant는 원본 벡터로 다시 점수를 매기는 rescore와 후보를 더 뽑는 oversampling을 쿼리 파라미터(`params.quantization`)로 제공합니다. 과제: `ann.py`의 쿼리 `params`에 `"quantization": {"rescore": true, "oversampling": 2.0}`을 넣고 recall이 회복되는지 재 보세요. [공식 문서: 양자화](https://qdrant.tech/documentation/guides/quantization/)

### LAB 5. 작은 컬렉션의 함정 — HNSW가 안 만들어진다

ANN-Benchmarks 형식(HDF5)의 작은 파일을 만들어 넣어 봅니다. 공식 데이터 파일도 같은 형식입니다.

```bash
python3 - <<'EOF'
import h5py, numpy as np
rng = np.random.default_rng(1)
tr = rng.normal(size=(5000, 32)).astype("f4"); te = rng.normal(size=(100, 32)).astype("f4")
d = (te * te).sum(1)[:, None] - 2 * te @ tr.T + (tr * tr).sum(1)[None, :]
with h5py.File("tiny-32-euclidean.hdf5", "w") as f:
    f["train"] = tr; f["test"] = te; f["neighbors"] = np.argsort(d, 1)[:, :100]; f.attrs["distance"] = "euclidean"
EOF
python3 $A --hdf5 tiny-32-euclidean.hdf5 --efs 16,64
```

```text
train (5000, 32), test (100, 32), metric Euclid, m=16, ef_construct=100, quant=none
업로드 0.1s, 인덱스 완료까지 2.1s, indexed_vectors_count=0
주의: 인덱스되지 않은 벡터가 많습니다. 작은 세그먼트는 전수 검색되므로 hnsw_ef를 바꿔도 결과가 같습니다.
search         recall@10     qps   p50_ms   p99_ms
exact              1.000    1082     0.91     2.87
hnsw_ef=16         1.000    1086     0.92     1.25
hnsw_ef=64         1.000    1123     0.88     1.22
```

`indexed_vectors_count=0`입니다. Qdrant는 세그먼트 크기가 `indexing_threshold`(기본 약 1만 KB 분량의 벡터)보다 작으면 HNSW를 만들지 않고 전수 검색합니다. 그래서 `hnsw_ef`를 바꿔도 recall·QPS가 같습니다. 작은 데이터로 "HNSW 성능"을 쟀다고 하면 실제로는 전수 검색을 잰 것입니다. [공식 문서: 최적화기 indexing_threshold](https://qdrant.tech/documentation/concepts/optimizer/) · 원리는 [Qdrant 강의 목록](../curriculum.md)의 인덱스 모듈

### LAB 6. 정리

```bash
docker rm -f qdrant-bench
rm -f tiny-32-euclidean.hdf5
deactivate
```

## 4. 공식 경로

이 저장소 작성 환경에서는 데이터 호스트 접속이 막혀 **실행하지 않았습니다.**

**ANN-Benchmarks 데이터로 이 LAB 돌리기:** [ann-benchmarks.com](https://ann-benchmarks.com/)의 데이터셋 표에서 HDF5 파일을 받아 `--hdf5`로 넣습니다. 128차원 SIFT 100만 개는 약 500MB입니다. 업로드·인덱스에 몇 분이 걸리고, 컨테이너 메모리를 4GB 이상으로 늘립니다.

```bash
curl -LO https://ann-benchmarks.com/fashion-mnist-784-euclidean.hdf5     # 6만 개 × 784차원, 약 220MB
python3 $A --hdf5 fashion-mnist-784-euclidean.hdf5 --efs 16,32,64,128,256
```

**ANN-Benchmarks 원본:** [erikbern/ann-benchmarks](https://github.com/erikbern/ann-benchmarks)는 알고리즘마다 Docker 이미지를 빌드해 같은 방식으로 돌리고 곡선 그림을 만듭니다(Qdrant 포함). 라이브러리(FAISS, hnswlib 등)와 DB를 같은 그림에 놓으므로 **DB의 네트워크·직렬화 비용이 불리하게** 들어간다는 점을 기억합니다.

**VectorDBBench:** [zilliztech/VectorDBBench](https://github.com/zilliztech/VectorDBBench)는 `pip install vectordb-bench` 후 웹 UI나 CLI로 Qdrant 서버를 지정해 필터 검색·동시 쿼리·적재 시간까지 잽니다. 결과표의 각 DB 인덱스 파라미터와 인스턴스 크기를 같이 읽습니다.

## 5. 제약사항

| 제약 | 영향 |
| --- | --- |
| 합성 군집 데이터 | 실제 임베딩과 분포가 다름. 결과 곡선의 모양만 참고 |
| 1 클라이언트 순차 쿼리 | ANN-Benchmarks와 같은 방식. 동시 쿼리 처리량은 측정 안 됨 |
| 필터 없음 | payload 필터가 붙으면 HNSW 탐색이 달라짐(필터 카디널리티에 따라 전수 검색 전환) |
| 쿼리마다 HTTP 왕복 | 서버 내부 시간보다 크게 잡힘. gRPC·배치 검색으로 줄일 수 있음 |

## 6. 문제 해결

| 증상 | 원인·조치 |
| --- | --- |
| `Connection refused` (6333) | `qdrant-bench` 컨테이너가 떠 있는지, 코스 Compose의 16333과 혼동하지 않았는지 |
| 업로드 중 `Timeout`·OOM | `--memory`를 늘리거나 `--synthetic`을 줄임 |
| `ModuleNotFoundError: h5py` | `pip install h5py` (HDF5 경로에서만 필요) |
| recall이 모든 설정에서 1.0 | 컬렉션이 작아 HNSW가 안 만들어짐(LAB 5) 또는 데이터가 너무 쉬움(`--spread`를 키움) |

## 7. 확인 문제

1. recall 0.99 이상을 요구할 때 LAB 2에서 고를 설정과 그 QPS는? exact 대비 몇 배인가요?
2. m=4 그래프에서 `hnsw_ef`를 128까지 올려도 recall이 0.62였습니다. 검색 폭이 아니라 무엇이 문제인가요?
3. 5,000개 컬렉션에서 "Qdrant HNSW는 ef와 무관하게 1,100 QPS"라고 결론 내면 무엇이 틀렸나요?

<details>
<summary>답</summary>

1. `hnsw_ef=32`, recall 0.993, 937 QPS. exact(214 QPS)의 약 4.4배.
2. 그래프 자체(노드당 연결 4개, 생성 폭 32)가 군집 사이를 잇지 못해, 아무리 넓게 둘러봐도 정답이 있는 영역에 도달하지 못합니다. 인덱스를 다시 만들어야 합니다.
3. 세그먼트가 `indexing_threshold`보다 작아 HNSW가 만들어지지 않았고(`indexed_vectors_count=0`), 실제로는 전수 검색을 쟀습니다.

</details>
