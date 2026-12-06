# OpenSearch 심화 강의 — OS01~OS14

[전체 지도](../../../STUDY_GUIDE.md) › [검색](../../README.md) › [OpenSearch](../README.md) › 심화 강의

[기본 트랙](../learning-path.md)의 강의 00~07과 LAB을 마친 뒤, 필요한 주제를 골라 깊이를 더하는 과제 모음입니다. 모듈별 주차·선수 조건·통과 기준은 [28주 커리큘럼](../curriculum.md), 평가는 [평가 기준](../assessment.md)에 있습니다.

| 심화 문서 | 모듈 | 이어지는 기본 강의 | 다루는 것 |
| --- | --- | --- | --- |
| [Lucene·분석·mapping](01-lucene-schema.md) | OS01–OS02 | [01 분석기·매핑](../lessons/01-analysis-mapping.md) | 토큰 그래프·동의어, postings·doc values·BKD 소스 추적 |
| [Write·상태](02-write-state.md) | OS03–OS04 | [02 쓰기·새로 고침·내구성](../lessons/02-write-refresh-durability.md) | 비정상 종료 실험, 외부 버전·재전송·CDC 원장 |
| [Query·랭킹](03-query-ranking.md) | OS05–OS06 | [03 쿼리·점수·페이지](../lessons/03-query-scoring.md) | BM25 손계산 대조, 정답 데이터(judgment)·nDCG·통계 |
| [분산 검색·복제](04-distributed-search.md) | OS07–OS08 | [04 샤드·복제본·분산 검색](../lessons/04-shards-replicas.md) | top-k 후보 절단, 세그먼트 복제, 투표 구성·복구 |
| [운영·권한·복구](05-operations-security.md) | OS09–OS10 | [05 운영·관측·스냅샷](../lessons/05-operations-snapshot.md) | 힙·네이티브 메모리·역압, TLS·DLS/FLS, 독립 복원 |
| [Vector·hybrid](06-vectors-evaluation.md) | OS11–OS12 | [06 벡터·하이브리드](../lessons/06-vector-hybrid.md) | 정확 검색 기준 재현율, 필터 선택도, RAG 평가 계약 |
| [소스·논문·작은 연구](07-research-capstone.md) | OS13–OS14 | [07 장애 훈련](../lessons/07-incident-drills.md) | 고정 소스 추적, 논문 반증, 2주 미니 연구 |

심화 과제는 대부분 직접 구현이나 별도 환경(다중 노드·보안 플러그인·실제 임베딩 모델)이 필요합니다. 환경을 준비하지 못한 과제는 설계까지만 하고 실행 미완료로 기록합니다. [선택 원리 부록](../labs/offline.md)의 오프라인 모형(BM25·새로 고침·분산 top-k·하이브리드 필터)은 수식과 반례를 손으로 확인할 때 씁니다.
