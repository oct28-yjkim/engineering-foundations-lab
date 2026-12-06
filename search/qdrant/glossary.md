# Qdrant 용어 사전

[코스 첫 페이지](README.md) · [학습 순서](learning-path.md) · [용어 표준](../../foundations/terminology.md)

강의 00~07의 "쉬운 말로 먼저" 표에 나온 용어를 처음 나온 강의 순서로 모았습니다. 표기는 [용어 표준](../../foundations/terminology.md)을 따릅니다(alias=별칭, snapshot=스냅샷, replica=복제본은 AWS 한국어 문서 표기). 설정 키·API 이름은 코드 서체로 원문 그대로 둡니다. 영문 칸의 `—`는 코드 이름 자체가 용어라는 뜻입니다. dense·sparse vector는 AWS 한국어 문서와 블로그가 영문 그대로 쓰므로 뜻을 살려 밀집 벡터·희소 벡터로 쓰고 처음 나올 때 영문을 병기합니다.

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 벡터 | vector | 숫자 배열. 임베딩 모델이 문장·이미지를 이 배열로 바꿈 | [00](lessons/00-overview-first-search.md) |
| 임베딩 | embedding | 의미가 비슷하면 좌표가 가까워지도록 만든 벡터. Qdrant는 만들지 않고 저장·검색만 함 | [00](lessons/00-overview-first-search.md) |
| 포인트 | point | ID + 벡터(이름별로 여러 개 가능) + 페이로드 | [00](lessons/00-overview-first-search.md) |
| 페이로드 | payload | 포인트에 붙인 JSON. 필터 조건과 결과 표시에 씀 | [00](lessons/00-overview-first-search.md) |
| 컬렉션 | collection | 같은 벡터 설정(차원·거리)을 공유하는 포인트 묶음. RDB의 테이블에 해당 | [00](lessons/00-overview-first-search.md) |
| 거리 함수 | distance | `Cosine`·`Dot`·`Euclid`·`Manhattan` 중 컬렉션을 만들 때 고름 | [00](lessons/00-overview-first-search.md) |
| 필터 | filter | 페이로드 조건으로 후보를 제한. 유사도와 별개 | [00](lessons/00-overview-first-search.md) |
| 샤드 | shard | 컬렉션을 나눈 단위. 분산 모드에서 노드에 배치됨(07강) | [00](lessons/00-overview-first-search.md) |
| 세그먼트 | segment | 샤드 안에서 실제로 파일에 저장되는 단위. 옵티마이저가 합치고 인덱스를 만듦(03강) | [00](lessons/00-overview-first-search.md) |
| ANN | approximate nearest neighbor | 근사 최근접 이웃 검색. 전부 비교하지 않고 HNSW 그래프로 빠르게 찾음(04강) | [00](lessons/00-overview-first-search.md) |
| 차원 | size | 벡터 길이. 컬렉션에서 이름마다 고정 | [01](lessons/01-vectors-distance.md) |
| Cosine | cosine similarity | 두 벡터 사이 각도의 코사인. 길이를 무시. 1이 가장 가까움 | [01](lessons/01-vectors-distance.md) |
| Dot | dot product | 내적. 길이가 길수록 점수가 큼. 큰 값이 가까움 | [01](lessons/01-vectors-distance.md) |
| Euclid | Euclidean distance | 직선 거리. 작은 값이 가까움 | [01](lessons/01-vectors-distance.md) |
| Manhattan | Manhattan distance | 각 칸 차이의 절댓값 합. 작은 값이 가까움 | [01](lessons/01-vectors-distance.md) |
| 정규화 | normalization | `Cosine` 컬렉션은 쓰기 때 벡터를 길이 1로 바꿔 저장하고, 검색 때 내적만 계산 | [01](lessons/01-vectors-distance.md) |
| named vector | named vector | 한 포인트에 이름별로 다른 벡터. 이름마다 차원·거리 함수가 따로 | [01](lessons/01-vectors-distance.md) |
| 밀집 벡터 | dense | 일반 임베딩. `[0.1, -0.3, ...]` | [01](lessons/01-vectors-distance.md) |
| 희소 벡터 | sparse | `{"indices":[...],"values":[...]}`. BM25·SPLADE 같은 단어 가중치 표현 | [01](lessons/01-vectors-distance.md) |
| 멀티벡터 | multivector | 포인트 하나에 같은 차원 벡터 여러 행. ColBERT 같은 late interaction용 | [01](lessons/01-vectors-distance.md) |
| MaxSim | maximum similarity | 쿼리 행마다 문서 행 중 최댓값을 골라 더한 점수 | [01](lessons/01-vectors-distance.md) |
| datatype | datatype | `float32`(기본, 4바이트) · `float16`(2바이트) · `uint8`(1바이트, 0~255 정수) | [01](lessons/01-vectors-distance.md) |
| `match` | — | `{"value":x}` 정확히 같음, `{"any":[...]}` 하나라도, `{"except":[...]}` 그 외 | [02](lessons/02-payload-filter.md) |
| `range` | — | `gt`·`gte`·`lt`·`lte`. 숫자(그리고 `datetime_range`는 시각) | [02](lessons/02-payload-filter.md) |
| `nested` | — | 배열 속 객체 하나가 여러 조건을 **동시에** 만족해야 할 때 | [02](lessons/02-payload-filter.md) |
| `is_empty` | — | 필드 없음·`null`·`[]`이면 참 | [02](lessons/02-payload-filter.md) |
| `is_null` | — | 값이 `null`(배열 안 `null` 포함)이면 참 | [02](lessons/02-payload-filter.md) |
| 페이로드 인덱스 | payload index | 필드 하나의 값 → 포인트 목록. `keyword`·`integer`·`float`·`bool`·`geo`·`datetime`·`text`·`uuid` | [02](lessons/02-payload-filter.md) |
| 선택도 | selectivity | 조건을 통과하는 포인트 비율. 낮을수록(좁을수록) 필터가 먼저 실행됨 | [02](lessons/02-payload-filter.md) |
| `facet` | — | 인덱스된 필드의 값마다 포인트 수. 화면의 "카테고리(12)" 같은 것 | [02](lessons/02-payload-filter.md) |
| `order_by` | — | `scroll`에서 숫자·시각 필드로 정렬. 유사도 검색과 다른 기능 | [02](lessons/02-payload-filter.md) |
| upsert | update + insert | 같은 ID가 있으면 통째로 교체, 없으면 추가. `PUT /points` | [03](lessons/03-write-path-storage.md) |
| WAL | Write-Ahead Log | 샤드마다 있는 작업 기록. 세그먼트에 반영하기 전에 먼저 씀. 재시작 때 다시 실행(재생) | [03](lessons/03-write-path-storage.md) |
| operation_id | operation ID | WAL에 기록된 작업 순번. 응답에 들어 있음 | [03](lessons/03-write-path-storage.md) |
| `wait` | — | `true`면 세그먼트 적용 후 `completed`, `false`면 WAL 기록 후 바로 `acknowledged` | [03](lessons/03-write-path-storage.md) |
| 옵티마이저 | optimizer | 뒤에서 세그먼트를 합치고(merge), 삭제 표시를 치우고(vacuum), 인덱스를 만듦(indexing) | [03](lessons/03-write-path-storage.md) |
| `indexing_threshold` | — | 세그먼트가 이 크기(KB, 기본 10,000)를 넘으면 HNSW를 만듦 | [03](lessons/03-write-path-storage.md) |
| flush | flush | 세그먼트 변경을 주기적으로(기본 5초) 디스크 파일에 확정 | [03](lessons/03-write-path-storage.md) |
| 컬렉션 상태 | status | `green` 할 일 없음 · `yellow` 최적화 중 · `grey` 최적화 대기(재시작 후) · `red` 오류 | [03](lessons/03-write-path-storage.md) |
| 조건부 쓰기 | conditional update | `update_mode`(`insert_only`/`update_only`)와 `update_filter`(페이로드 조건)로 덮어쓰기 제한 | [03](lessons/03-write-path-storage.md) |
| 풀 스캔 | full scan | 세그먼트의 모든 벡터와 거리를 계산. 항상 정답 | [04](lessons/04-hnsw-quantization.md) |
| `exact=true` | — | 쿼리 하나를 풀 스캔으로 실행하는 파라미터. recall의 정답으로 씀 | [04](lessons/04-hnsw-quantization.md) |
| HNSW | Hierarchical Navigable Small World | 위층은 듬성듬성 멀리, 아래층은 촘촘히 가까이 연결한 그래프를 따라 탐색 | [04](lessons/04-hnsw-quantization.md) |
| `m` | — | 노드 하나가 가지는 이웃 수(기본 16). 클수록 정확·메모리 증가 | [04](lessons/04-hnsw-quantization.md) |
| `ef_construct` | — | 그래프를 만들 때 후보 목록 크기(기본 100). 클수록 그래프 품질↑·생성 느림 | [04](lessons/04-hnsw-quantization.md) |
| `hnsw_ef` | — | 쿼리 시 후보 목록 크기. 클수록 recall↑·느림. `limit`보다 작으면 `limit`을 씀 | [04](lessons/04-hnsw-quantization.md) |
| `full_scan_threshold` | — | 세그먼트(또는 필터 통과분)가 이 크기(KB, 기본 10,000)보다 작으면 HNSW 대신 풀 스캔 | [04](lessons/04-hnsw-quantization.md) |
| recall@10 | recall at 10 | `exact` 상위 10개와 근사 상위 10개의 교집합 ÷ 10 | [04](lessons/04-hnsw-quantization.md) |
| 양자화 | quantization | float32를 int8(scalar)·비트(binary) 등으로 줄여 저장. 근사 점수 계산이 빨라지고 메모리 감소 | [04](lessons/04-hnsw-quantization.md) |
| 재채점 | rescore | 양자화로 뽑은 후보를 원본 벡터로 다시 계산. 기본 켜짐 | [04](lessons/04-hnsw-quantization.md) |
| oversampling | oversampling | 재채점 전에 `limit × 배수`만큼 후보를 뽑음 | [04](lessons/04-hnsw-quantization.md) |
| Query API | Query API | `POST /collections/C/points/query`. 1.10부터의 통합 검색 API | [05](lessons/05-query-api.md) |
| prefetch | prefetch | 먼저 실행해 후보를 뽑는 하위 쿼리. 중첩 가능. `limit`이 후보 수 | [05](lessons/05-query-api.md) |
| 하이브리드 검색 | hybrid search | 밀집(의미)과 희소(단어) 결과를 합침 | [05](lessons/05-query-api.md) |
| RRF | Reciprocal Rank Fusion | 목록마다 `1/(순위 + k)`를 더함. 점수 크기를 무시. Qdrant 기본 `k=2`, 순위는 0부터 | [05](lessons/05-query-api.md) |
| DBSF | Distribution-Based Score Fusion | 목록마다 평균 ± 3 표준편차를 0~1로 바꾼 뒤 더함 | [05](lessons/05-query-api.md) |
| 재순위 | rerank | 싼 방법으로 넉넉히 뽑고 비싼 표현(다른 벡터·멀티벡터)으로 다시 순위 | [05](lessons/05-query-api.md) |
| `group_by` | — | 페이로드 값별로 묶어 그룹마다 `group_size`개씩. 문서를 조각(chunk)으로 넣었을 때 문서 단위 결과 | [05](lessons/05-query-api.md) |
| recommend | recommendation | 긍정·부정 예시 포인트로 검색 방향을 만듦 | [05](lessons/05-query-api.md) |
| discover | discovery | 목표 벡터에 가까우면서 (긍정, 부정) 쌍의 긍정 쪽에 있는 포인트 | [05](lessons/05-query-api.md) |
| formula | score formula | `$score`와 페이로드 값을 더하고 곱해 최종 점수를 만듦(최신성·평점 가산) | [05](lessons/05-query-api.md) |
| batch | batch query | `POST /points/query/batch`. 요청 왕복을 줄임 | [05](lessons/05-query-api.md) |
| strict mode | strict mode | 컬렉션 설정 `strict_mode_config`. 켜면 한도를 넘는 요청을 400으로 거부 | [06](lessons/06-operations-features.md) |
| `max_query_limit` | — | 쿼리 `limit` 상한 | [06](lessons/06-operations-features.md) |
| `unindexed_filtering_retrieve` | — | `false`면 페이로드 인덱스가 없는 필드로 필터하는 읽기를 거부 | [06](lessons/06-operations-features.md) |
| 별칭 | alias | 컬렉션을 가리키는 다른 이름. 클라이언트는 별칭만 앎 | [06](lessons/06-operations-features.md) |
| 원자적 전환 | atomic alias switch | 별칭 삭제·생성을 한 요청에 넣으면 중간 상태 없이 바뀜 | [06](lessons/06-operations-features.md) |
| 스냅샷 | snapshot | 컬렉션(샤드)의 데이터·설정을 `.snapshot` 파일 하나로 | [06](lessons/06-operations-features.md) |
| 복원 | recover | `PUT /collections/새이름/snapshots/recover` + 파일 위치 | [06](lessons/06-operations-features.md) |
| API 키 | API key | 요청 헤더 `api-key`. 관리자 키는 전부, 읽기 전용 키는 읽기만 | [06](lessons/06-operations-features.md) |
| JWT RBAC | JSON Web Token role-based access control | 관리자 키로 서명한 토큰에 컬렉션별 권한(`r`·`rw`)을 적음. `Authorization: Bearer` | [06](lessons/06-operations-features.md) |
| 피어 | peer | 분산 모드의 Qdrant 노드 하나. uint64 피어 ID를 가짐 | [07](lessons/07-distributed.md) |
| Raft 합의 | Raft consensus | 컬렉션 생성·설정·샤드 배치 같은 **메타데이터**를 과반 피어가 승인해야 확정. 포인트 데이터는 여기 안 거침 | [07](lessons/07-distributed.md) |
| 리더 | leader | Raft에서 메타데이터 변경을 받아 퍼뜨리는 피어. term이 바뀌면 다시 뽑음 | [07](lessons/07-distributed.md) |
| 복제본 | replica | 샤드마다 `replication_factor`개. 서로 다른 피어에 둠 | [07](lessons/07-distributed.md) |
| `write_consistency_factor` | — | 쓰기가 성공으로 끝나려면 성공해야 하는 복제본 수 | [07](lessons/07-distributed.md) |
| 읽기 `consistency` | read consistency | 숫자(그 수만큼), `quorum`, `majority`, `all` | [07](lessons/07-distributed.md) |
| 복제본 상태 | replica state | `Active` 정상 · `Dead` 쓰기를 놓쳐 최신 아님 · `Partial` 복구 중 등 | [07](lessons/07-distributed.md) |
| 샤드 전송 | shard transfer | Dead 복제본을 살아 있는 복제본에서 다시 채우는 작업 | [07](lessons/07-distributed.md) |
| `ordering` | — | `weak`(기본, 순서 바뀔 수 있음) · `medium` · `strong`(고정 리더 경유) | [07](lessons/07-distributed.md) |
