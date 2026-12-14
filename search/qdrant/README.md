# Qdrant 벡터 검색 — 포인트에서 분산 장애까지

[전체 지도](../../STUDY_GUIDE.md) › [검색](../README.md) › Qdrant

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 강의 순서·LAB·완료 기준을 한 표로 연결합니다.

Qdrant에 벡터를 넣고 가까운 것을 찾는 데서 출발해, **왜 이 포인트가 이 순서로 나왔는지, 필터·인덱스·양자화가 무엇을 바꾸는지, 노드 하나가 꺼지면 쓰기·읽기가 어떻게 되는지**를 직접 실행해 설명하는 수준을 목표로 합니다. 강의는 구성 요소별 딥다이브 8개이고, 각 강의는 쉬운 말 → 물리·논리 구조 → 동작 흐름 → 기능 → LAB → 제약사항 → 문제 해결 → 확인 문제 순서입니다([강의 표준](../../foundations/lesson-standard.md)).

기준은 **Qdrant 1.19.1**(소스 커밋 `6ab21cac18ebb6f4ae29102c7f8f5cc11affd5de`)입니다. 모든 LAB의 예상 출력은 이 버전에서 실제로 실행한 결과입니다. 임베딩 모델·GPU·유료 API가 필요 없고, 손으로 계산할 수 있는 작은 벡터와 표준 라이브러리로 만든 합성 데이터를 씁니다.

## 강의

| 강의 | 구성 요소 | LAB에서 직접 보는 것 |
| --- | --- | --- |
| [00](lessons/00-overview-first-search.md) | 전체 구조와 첫 검색 | 포인트 6개 순위·필터, 컬렉션 정보, 통합 점검 스크립트 |
| [01](lessons/01-vectors-distance.md) | 벡터·거리 함수·named vector·멀티벡터 | 거리별 순위, Cosine 정규화, uint8 잘림, 400 오류 구분, MaxSim |
| [02](lessons/02-payload-filter.md) | 페이로드·필터·페이로드 인덱스 | must/should/must_not, 타입 불일치 0건, nested, null·빈 값 진리표, facet·order_by |
| [03](lessons/03-write-path-storage.md) | 쓰기 경로: WAL·세그먼트·옵티마이저 | `wait`, 조건부 쓰기, 저장 디렉터리, 강제 종료 후 WAL 재생, `grey`→`green` |
| [04](lessons/04-hnsw-quantization.md) | HNSW·풀 스캔·양자화 | 작은 세그먼트 함정, recall@10과 `hnsw_ef`·`m`, int8 파일 크기·재채점 |
| [05](lessons/05-query-api.md) | Query API: prefetch·하이브리드·재순위·그룹·추천 | RRF·DBSF 손계산, 후보 수 한계, group_by, recommend, formula |
| [06](lessons/06-operations-features.md) | strict mode·별칭·스냅샷·API 키·JWT | 거부 메시지, 원자적 별칭 전환, 다른 이름 복원, 401·403 |
| [07](lessons/07-distributed.md) | 분산: 피어·샤드·복제본·일관성 | 3노드에서 노드 하나 정지, `majority` 실패·`quorum` 성공, Dead → Active 복구 |

[용어 사전](glossary.md) · [학습 순서](learning-path.md) · [기능 지도](feature-map.md) · [운영 관측·진단](operations.md) · [커리큘럼·연구 과제](curriculum.md) · [고정 소스 읽기](source-reading.md) · [평가](assessment.md)

## LAB 환경

강의의 bash 블록은 저장소 루트의 호스트 터미널에서 실행합니다. 필요한 것은 Docker(Compose v2), `curl`, `jq`, `python3`입니다. 비용은 들지 않습니다(로컬 컨테이너, 이미지 약 80MB).

```bash
source search/qdrant/labs/env.sh
lab_up && lab_check      # 단일 노드 기동(127.0.0.1:16333) · 버전·쓰기·검색 확인
```

| 환경 | 파일 | 쓰는 강의 |
| --- | --- | --- |
| 단일 노드(1GiB · 2CPU, 인증 없음) | [compose.yaml](compose.yaml) | 00~06 |
| 인증 컨테이너(API 키·읽기 전용 키·JWT, 127.0.0.1:16336) | `secure_up`이 `docker run`으로 띄움 | 06 |
| 3노드 분산(16343~16345) | [compose.cluster.yaml](compose.cluster.yaml) | 07 |
| 3노드와 HAProxy 3개(16343~16350) | [읽기·쓰기 프록시와 API 라우팅](labs/proxy.md) · [자동 실험](labs/proxy/run.py) | 07 이후 선택 LAB 7-6 |

[labs/env.sh](labs/env.sh)의 함수: `lab_up`·`lab_check`·`lab_down`(단일·3노드·인증 컨테이너와 볼륨 삭제), `qd`(REST 호출), `qd_code`(상태 코드·오류만), `qd_new`(새 컬렉션 이름), `qd_fixture`(공통 6개 포인트), `qdx`(컨테이너 안 명령), `cluster_up`·`qc`·`qc_states`·`qc_wait_active`(3노드), `secure_up`·`qds`·`qd_jwt`(인증). 20,000개 합성 데이터 적재와 recall 계산은 [labs/qd_index.py](labs/qd_index.py)가 합니다.

강의 00~07의 블록을 차례로 실행하고 예상 출력과 비교하려면 공통 러너를 씁니다([LAB 표준](../../foundations/lab-standard.md)). 이미지를 받은 뒤 전체 약 1분(2026-12-06 실측 57초), 끝나면 `lab_down`까지 합니다.

```bash
python3 scripts/lab_run.py search/qdrant              # 전체 강의
python3 scripts/lab_run.py search/qdrant 04 07        # 일부 강의만
python3 scripts/lab_run.py search/qdrant --mode smoke # lab_up → lab_check → lab_down
```

그 밖의 LAB 문서: [통합 점검 스크립트](labs/README.md)(6개 포인트 생성·갱신·삭제·오류 한 번에) · [벤치마크 재현](labs/benchmark.md)(ANN-Benchmarks 방식 recall↔QPS, numpy 필요) · [검증 기록](labs/validation.md).

## 이 코스가 다루지 않는 것

| 범위 | 이유 | 어디서 |
| --- | --- | --- |
| 임베딩 생성·모델 품질 | Qdrant는 저장·검색만 함 | [LLM 논문 LAB](../../ai-models/llm-paper-lab/README.md), [CME295](../../ai-models/cme295/README.md) |
| 대규모 성능(수백만 포인트·동시 요청) | 로컬 컨테이너 한도 | [벤치마크 재현 LAB](labs/benchmark.md), [DB 벤치마크 지도](../../databases/benchmarks/README.md) |
| TLS·운영 인증서 | LAB은 평문 HTTP | [공식 Security](https://qdrant.tech/documentation/security/) |
| 가용 영역·네트워크 분단 장애 | 3노드가 같은 호스트 | 07강 제약사항 표 |
| 자동 리샤딩·재배치 | Qdrant Cloud 기능 | 07강 |

## 다른 코스와 연결

- [OpenSearch](../opensearch/README.md): BM25·밀집·하이브리드를 같은 쿼리로 비교합니다. 같은 RRF라도 상수 k가 달라(Qdrant 2, 흔한 기본 60) 점수를 직접 비교할 수 없습니다(05강).
- [PostgreSQL](../../databases/postgresql/README.md) · [Kafka](../../streaming/kafka/README.md): 원장 DB → 검색 사본의 버전·삭제·재처리. 03강의 `update_filter` 버전 비교가 이어집니다.
- [LiteLLM](../../ai-inference/litellm/README.md): RAG에서 검색 결과를 모델에 넣는 쪽입니다.

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [08. 네 번째 피어를 추가했는데 사본은 왜 그대로일까?](lessons/08-placement-and-transfer.md)

[실습 준비와 실행](../../databases/shared/db-practice/README.md) · [비교 과제](../../databases/shared/db-practice/workbook.md) · [실측 기록](../../databases/shared/db-practice/validation.md)
