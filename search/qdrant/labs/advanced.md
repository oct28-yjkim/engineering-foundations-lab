# Qdrant 기능 탐구 LAB (강의로 옮김)

[← LAB 안내](README.md)

| 칸 | 내용 |
| --- | --- |
| 목적 | 예전 이 페이지에 있던 단일 노드 고급 기능 절차가 어느 강의 LAB으로 옮겨졌는지 찾습니다. |
| 관련 강의 | [01](../lessons/01-vectors-distance.md) · [02](../lessons/02-payload-filter.md) · [05](../lessons/05-query-api.md) · [06](../lessons/06-operations-features.md) |
| 구조 | [강의 00 그림 0-1](../lessons/00-overview-first-search.md#2-구조) 단일 노드 |
| 제약 | 합성 데이터, 비용 $0. 강의 LAB은 모두 Qdrant 1.19.1에서 실측했고 러너가 출력을 비교합니다. |

## 옛 절차 → 새 위치

| 옛 절차 | 새 LAB | 실측 결과 요약 |
| --- | --- | --- |
| nested filter | [02강 LAB 2-3](../lessons/02-payload-filter.md) | 펼친 조건은 다른 객체의 값끼리도 맞아 ID 1·2, nested는 ID 2만 |
| MaxSim 멀티벡터 | [01강 LAB 1-5](../lessons/01-vectors-distance.md) | ID1=2.0, ID2=1.0. 행 2개 정수 배열은 sparse로 오인되어 거부 |
| strict mode | [06강 LAB 6-1](../lessons/06-operations-features.md) | limit·hnsw_ef·인덱스 없는 필터를 400으로 거부, 제한은 두고 요청과 인덱스를 고쳐 통과 |
| 별칭 전환·되돌리기 | [06강 LAB 6-2](../lessons/06-operations-features.md) | 한 요청 안에서 삭제+생성이 원자적으로 바뀜 |
| 스냅샷 새 이름 복원 | [06강 LAB 6-3](../lessons/06-operations-features.md) | 체크섬 64자, 복원한 컬렉션에는 별칭이 따라오지 않음 |
| (새로 추가) 하이브리드·재순위·formula | [05강 LAB 5-1~5-6](../lessons/05-query-api.md) | RRF k=2 → 2,1,4,3 / DBSF는 표본 표준편차 ±3σ |
| (새로 추가) API 키·JWT | [06강 LAB 6-4](../lessons/06-operations-features.md) | 키 없음 401, 읽기 전용 키로 쓰기 403, JWT 컬렉션 제한 |
