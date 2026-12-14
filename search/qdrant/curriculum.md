# Qdrant — 14모듈 심화 커리큘럼과 연구 과제

[코스 개요](README.md) · [학습 순서](learning-path.md) · [기능 지도](feature-map.md) · [평가](assessment.md)

기본 트랙은 [강의 00~07](README.md#강의)입니다. 이 문서는 강의를 끝낸 뒤 더 깊이 가는 **14모듈(모듈당 2주, 주 12시간 기준 약 336시간)** 계획입니다. 모듈마다 해당 강의의 LAB을 출발점으로 삼고, 데이터 크기·조건을 바꾼 실험과 소스 추적을 더합니다. 기간보다 결과·반례·소스 근거로 진도를 판단합니다.

기준은 Qdrant **1.19.1**, 커밋 `6ab21cac18ebb6f4ae29102c7f8f5cc11affd5de`입니다. 서버·클라이언트 버전과 이미지 digest를 실험마다 기록합니다. 온라인 문서가 고정 서버보다 앞설 수 있으므로 [고정 API·소스 지도](source-reading.md)를 함께 봅니다.

## 모듈 지도

| 모듈 / 주 | 출발 강의·LAB | 핵심 질문 | 제출·최소 통과 |
| --- | --- | --- | --- |
| QD01 / 1–2 | [01 벡터·거리](lessons/01-vectors-distance.md) LAB 1-1~1-4 | 거리·차원·이름의 계약은 무엇을 막고 무엇을 못 막나 | 거리별 손계산 표, 오류 3종, "같은 차원 ≠ 같은 의미 공간" 반례 |
| QD02 / 3–4 | [02 페이로드·필터](lessons/02-payload-filter.md) LAB 2-1~2-4 | 필터 정답 집합을 어떻게 독립적으로 만드나 | 필터 8개 이상의 예상/실제 ID, nested 반례, 타입 계약 |
| QD03 / 5–6 | [03 쓰기 경로](lessons/03-write-path-storage.md) LAB 3-1~3-3 | 응답·적용·검색·내구성은 각각 언제인가 | 정상/중복/늦은 재전송/미확정 네 원장, `update_filter` 버전 정책 |
| QD04 / 7–8 | [03 쓰기 경로](lessons/03-write-path-storage.md) LAB 3-5 · [8-2 적재 시간선](lessons/08-placement-and-transfer.md) | 옵티마이저가 밀렸을 때 무엇을 보나 | 적재 중 `status`·`indexed_vectors_count`·세그먼트 수 시간선, 경쟁 가설 3개 |
| QD05 / 9–10 | [04 HNSW](lessons/04-hnsw-quantization.md) LAB 4-1~4-3 | 필터 선택도별로 HNSW·풀 스캔 중 무엇이 쓰이나 | 선택도 3구간 × recall·지연, 인덱스 사용 증거와 추론 구분 |
| QD06 / 11–12 | [04 양자화](lessons/04-hnsw-quantization.md) LAB 4-4 | 품질·지연·메모리의 균형점 | scalar·binary × rescore·oversampling 표, cold/warm 순서 |
| QD07 / 13–14 | [05 Query API](lessons/05-query-api.md) LAB 5-1~5-3 | 하이브리드가 단일 검색보다 나은 조건 | dense·sparse·rrf·dbsf recall 비교, 두 목록 모두 놓친 정답 반례 |
| QD08 / 15–16 | [05 Query API](lessons/05-query-api.md) LAB 5-4~5-6, [01](lessons/01-vectors-distance.md) LAB 1-5 | 멀티벡터·그룹·추천·formula를 언제 쓰나 | 기능 2개 × 정상 3·실패 2, 쓰지 않을 이유 |
| QD09 / 17–18 | [06 운영](lessons/06-operations-features.md) LAB 6-1·6-4 | 비용 제한과 권한 경계 | strict mode 거부·회복, 관리자/읽기/JWT × 읽기/쓰기/관리 행렬 |
| QD10 / 19–20 | [06 운영](lessons/06-operations-features.md) LAB 6-2·6-3 | 모델 교체·복구 절차 | 별칭 전환 원장, 스냅샷 시점·복원 검산, RPO·RTO 정의 |
| QD11 / 21–22 | [07 분산](lessons/07-distributed.md) LAB 7-1~7-4 | 메타데이터 합의와 데이터 복제의 차이 | 설정별 예상/실제 쓰기·읽기 결과, 소스 근거 |
| QD12 / 23–24 | [07 분산](lessons/07-distributed.md) LAB 7-5 · [프록시 LAB 7-6](labs/proxy.md) | 노드 복귀·읽기/쓰기 라우팅·확장 | 피어별 접수 건수와 피어·프록시 장애별 결과. [8-3 이동·복제](lessons/08-placement-and-transfer.md) 전후의 배치도와 ID·벡터 대조. 실제 전송과 갱신이 겹치는지는 별도 관찰 |
| QD13 / 25–26 | [고정 소스 읽기](source-reading.md) | API 결과에서 구현의 실패 분기까지 | 함수 5개·자료구조 2개·거부 분기 1개, 실제 LAB 입출력과 연결 |
| QD14 / 27–28 | 아래 연구 과제 | 한 경로·한 변경·두 실패 | 독립 정답, 정상→문제→조치→회복 시간선, 한계 |

## 연구 과제(QD13·QD14)

**소스 추적(QD13).** 질문 하나를 고릅니다: nested 필터가 왜 다른 ID를 돌려주나, exact와 HNSW가 어디서 갈리나, 타임아웃 뒤 쓰기는 무엇을 남기나, 스냅샷에 무엇이 들어가나. 최신 main이 아니라 고정 커밋에서 요청 → 자료구조 → 상태 → 관측 지점을 추적합니다. 강의 07에서 읽기 `majority`·`quorum`의 실제 동작이 주석·OpenAPI 설명과 반대인 것을 [`execute_read_operation.rs`](https://github.com/qdrant/qdrant/blob/6ab21cac18ebb6f4ae29102c7f8f5cc11affd5de/lib/collection/src/shards/replica_set/execute_read_operation.rs#L89-L95)로 확인한 것이 이 과제의 예시입니다.

1. 강의 LAB의 실제 입출력과 서버 버전을 보존합니다.
2. [소스 지도](source-reading.md)에서 함수 5개, 자료구조 2개, 오류·거부 분기 1개를 골라 호출 관계를 정리합니다.
3. 해당 upstream 테스트의 fixture와 assertion을 읽고, 전제를 깨는 입력 하나를 설계합니다.
4. 논문(HNSW·RRF·ColBERT)을 골랐다면 거리·동점·후보 수·데이터 크기 중 실제 엔진과 다른 점 세 개를 적습니다.

**작은 변경 연구(QD14, 2주).** 한 컬렉션·쿼리 경로에 변경 하나와 실패 둘을 연결합니다. 예: 페이로드 타입 계약 강화 + 잘못된 필터·누락 필드, 별칭 전환 + 새 모델 벡터 누락·잘못된 되돌리기 대상, 하이브리드 후보 수 변경 + 후보 누락·tenant 경계.

| 시점 | 작업 | 통과 조건 |
| --- | --- | --- |
| 1주 전반 | 정상 기준선과 독립 정답 | ID·스키마·쿼리·버전·자원 한도 기록 |
| 1주 후반 | 변수 하나 변경, 채택/비채택 비교 | 정합 유지와 측정 가능한 차이 |
| 2주 전반 | 서로 다른 실패 조건 두 개 | 경쟁 가설·원시 증거·제한 조치 |
| 2주 후반 | 회복 검산·구술 | 동료가 임의 ID·쿼리를 추적, 미검증 영역 명시 |

독립 정답은 검증 대상과 같은 순위 함수를 다시 부르지 않습니다. 손으로 만든 ID·점수 표나 `exact=true` 결과를 쓰고 반올림·동점 규칙을 적습니다.

## 재현 계약

```text
run_id / source commit / server+client versions / image digest / platform
collection+vector names / dimension+distance / model+tokenizer revision
point IDs+business revision / payload types / filter+principal / expected IDs
query+prefetch limits / exact oracle / score tolerance / tie rule / actual ranks
wait+ordering+read consistency / write receipt / visibility / replay ledger
index+optimizer state / memory placement / quantization / cold-warm / sample count
latency interval+units / errors+timeouts / snapshot target / recovery gates / not tested
```

합성 벡터 정답은 같은 거리·필터의 exhaustive 결과이며 사람의 relevance와 다릅니다. ANN recall, tenant 누출, 삭제 최신성, 순위 품질, 서비스 가용성을 별도 축으로 평가합니다. 높은 recall이 잘못된 tenant 반환을 상쇄할 수 없습니다. score tie는 허용 ID 집합 또는 명시한 정렬 규칙으로 처리합니다.

## Gate

- G1 QD01–04: 강의 00~03 LAB을 실제 서버에서 통과하고 오류·복구 두 가지를 설명합니다.
- G2 QD05–08: exact·ANN·relevance와 후보·재순위 단계를 구별합니다. 작은 세그먼트에서 HNSW가 쓰였다고 추정하지 않습니다(04강 LAB 4-1).
- G3 QD09–12: strict mode·필터·인증을 구별하고, 스냅샷 복원과 노드 장애(06·07강)를 실제로 실행한 범위만 인정합니다.
- G4 QD13–14: 소스 가설을 재현 가능한 반례와 연결하고 실패·미확인·재현 불가도 보고합니다.

[평가표](assessment.md)의 총 80점 이상·모든 영역 15/25 이상·선언한 범위의 필수 gate를 함께 충족합니다. 단일 노드, 분산, 보안, 대규모 ANN, Cloud 기능은 별도 완료 상태입니다.

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [08. 네 번째 피어를 추가했는데 사본은 왜 그대로일까?](lessons/08-placement-and-transfer.md)

[실습 준비와 실행](../../databases/shared/db-practice/README.md) · [비교 과제](../../databases/shared/db-practice/workbook.md) · [실측 기록](../../databases/shared/db-practice/validation.md)
