# OpenSearch — 분석기부터 샤드·벡터·장애 대응까지

[전체 지도](../../STUDY_GUIDE.md) › [검색](../README.md) › OpenSearch

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.**

OpenSearch는 JSON 문서를 Lucene 역인덱스로 바꿔 두고 검색어에 맞는 문서를 점수 순으로 돌려주는 검색·분석 엔진입니다. 이 코스는 구성 요소(분석기, 세그먼트·트랜스로그, 쿼리·BM25, 샤드·복제본, 운영 API, k-NN)를 하나씩 열어 보고, 로컬 Docker 단일 노드에서 복사해 실행하는 LAB으로 동작을 확인합니다. 기준 버전은 **OpenSearch 3.9.0 / Lucene 10.5.1**입니다.

## 기본 트랙

| 강의 | 주제 | 대표 LAB |
| --- | --- | --- |
| [00 개요](lessons/00-overview-first-search.md) | 클러스터·인덱스·샤드·세그먼트, 첫 검색 | 단일 노드 기동, `_cat`으로 배치 확인 |
| [01 분석기·매핑](lessons/01-analysis-mapping.md) | 분석기 세 단계, text와 keyword, nested | `_analyze`, 한국어 cjk, 세그먼트 파일 |
| [02 쓰기·새로 고침·내구성](lessons/02-write-refresh-durability.md) | 버퍼·트랜스로그·새로 고침·플러시·병합, OCC, 대량 요청 | 재시작 뒤 트랜스로그 재생, 409, 항목별 실패 |
| [03 쿼리·점수·페이지](lessons/03-query-scoring.md) | bool, BM25, 집계, PIT·`search_after` | BM25 손계산, 결과 창 제한 |
| [04 샤드·복제본·분산 검색](lessons/04-shards-replicas.md) | 라우팅, 쿼리·가져오기 단계, 할당 | yellow 원인, DFS 점수, `terms` 오차, `_split` |
| [05 운영·관측·스냅샷](lessons/05-operations-snapshot.md) | 힙·브레이커·스레드 풀·워터마크, 스냅샷 | Query Insights, 증분 스냅샷과 복원 |
| [06 벡터·하이브리드](lessons/06-vector-hybrid.md) | `knn_vector`, HNSW, 필터, 정규화·RRF | k-NN 점수 계산, 하이브리드 순위 비교 |
| [07 장애 훈련](lessons/07-incident-drills.md) | 오류 분류와 진단 순서 | red 인덱스, 디스크 flood stage, 매핑 폭발 |

용어는 [용어 사전](glossary.md), 다중 노드·장애 시나리오는 [시나리오 LAB](learning-path.md#4-시나리오-lab), 소스·논문·별도 환경 과제는 [심화 강의](advanced/README.md)와 [28주 커리큘럼](curriculum.md)에 있습니다.

## 실행

모든 명령은 저장소 루트에서 실행합니다. 준비물은 Docker Engine·Compose v2, `curl`, `jq`, `python3`이며 클라우드 비용은 들지 않습니다.

```bash
source search/opensearch/labs/env.sh
lab_up && lab_check                              # 단일 노드 기동과 정상 기준선 검사
python3 scripts/lab_run.py search/opensearch     # LAB 문서 + 강의 00~07 전체 실행 후 lab_down
```

| 환경 | 파일 | 용도 |
| --- | --- | --- |
| 단일 노드 | [compose.yaml](compose.yaml) | 강의 00~07, 기본·관측·사건 LAB. `127.0.0.1:19200`, 힙 512MB, 보안 플러그인 꺼짐 |
| 3→4노드 | [compose.cluster.yaml](compose.cluster.yaml) | [확장 LAB](labs/scaling-incidents.md). `vm.max_map_count` 262144·파일 디스크립터 65535 이상 필요 |

컨테이너 안에서 Docker를 돌리는 환경처럼 ulimit을 올릴 수 없으면 `os_limited_host && lab_up`으로 단일 노드만 띄웁니다. 이 LAB 환경은 인증·TLS를 끈 개인 학습용이므로 공유 서버나 실제 데이터에 쓰지 않습니다.

## 다른 코스와 연결하기

- [PostgreSQL](../../databases/postgresql/README.md): 업무 원장은 DB, 검색용 사본은 OpenSearch. 새로 고침이나 복제본이 DB 트랜잭션을 대신하지 않습니다.
- [Kafka](../../streaming/kafka/README.md): 오프셋 커밋과 대량 요청 항목별 성공 사이의 간격, 재전송·순서 뒤바뀜·삭제 표시(tombstone) 처리.
- [ClickHouse](../../databases/clickhouse/README.md): 열 저장 집계와 doc values 집계의 비교. 상위 `terms` 버킷은 완전한 SQL GROUP BY가 아닙니다.
- [LLM 논문 실험](../../ai-models/llm-paper-lab/README.md): BM25·밀집 검색·하이브리드·재순위화를 RAG 검색 단계와 연결합니다.
- [Spark](../../data-processing/spark/README.md): 말뭉치 정제·중복 제거 결과를 검색 인덱스와 평가 데이터에 연결합니다.
- 관리형 서비스: Amazon OpenSearch Service는 같은 엔진이지만 노드·스냅샷·보안을 AWS가 관리합니다. [관리형 클라우드 코스](../../managed-cloud/README.md)에서 다룹니다.

큰 통합 과제는 선택 [8주 검색 품질·복구 캡스톤](../../capstones/search-quality-recovery.md), 부하 측정은 [벤치마크 재현 LAB](labs/benchmark.md)과 [DB 벤치마크 지도](../../databases/benchmarks/README.md)에 있습니다.

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [08. 검색 결과 열두 건과 입력 오류 한 건을 어떻게 구별할까?](lessons/08-routing-and-ingest.md)

[실습 준비와 실행](../../databases/shared/db-practice/README.md) · [비교 과제](../../databases/shared/db-practice/workbook.md) · [실측 기록](../../databases/shared/db-practice/validation.md)
