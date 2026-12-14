# Qdrant 기능 지도 — 언제 쓰고 언제 쓰지 않나

[코스 개요](README.md) · [학습 순서](learning-path.md) · [용어 사전](glossary.md) · [커리큘럼](curriculum.md)

기준은 Qdrant **1.19.1**입니다. 기능마다 하는 일, 쓰는 경우, 쓰지 않을 경우·제약, 이 코스에서 직접 실행해 본 LAB을 한 줄로 정리했습니다. LAB 칸이 "조사"인 기능은 공식 문서·고정 소스만 읽고 실행하지 않은 것입니다.

## 저장·표현

| 기능 | 하는 일 | 쓰는 경우 | 쓰지 않을 경우·제약 | LAB |
| --- | --- | --- | --- | --- |
| 거리 함수 | Cosine·Dot·Euclid·Manhattan으로 가까움 정의 | 임베딩 모델이 권하는 거리 | 컬렉션 생성 후 변경 불가. Cosine은 원래 길이를 버림 | [01 LAB 1-1·1-2](lessons/01-vectors-distance.md#lab-1-1-같은-세-점-네-가지-거리) |
| named vector | 포인트 하나에 이름별 벡터 여러 개 | 모델 두 개 병행(텍스트·이미지, 새·옛 모델) | 모델 하나뿐이면 이름 없는 벡터가 단순. 같은 차원이라도 다른 모델끼리 비교 금지 | [01 LAB 1-3](lessons/01-vectors-distance.md#lab-1-3-named-vector와-저장-형식) |
| datatype float16·uint8 | 원본 저장을 2·1바이트로 | 메모리가 부족하고 recall 손실을 측정했을 때 | uint8은 0~255로 자르고 소수점을 버림 | [01 LAB 1-3](lessons/01-vectors-distance.md#lab-1-3-named-vector와-저장-형식) |
| 희소 벡터·IDF | 0이 아닌 차원만 저장, 역인덱스 | 단어 일치가 중요한 검색(제품 코드·고유명사) | 가중치는 앱·모델이 만듦. LAB의 정수 가중치는 BM25 평가가 아님 | [05 LAB 5-1](lessons/05-query-api.md#lab-5-1-dense와-sparse를-따로) |
| 멀티벡터·MaxSim | 포인트당 행렬, 행별 최대 유사도 합 | ColBERT식 정밀 재순위 | 저장·계산이 행 수만큼 커짐. 1차 후보용으로는 비쌈 | [01 LAB 1-5](lessons/01-vectors-distance.md#lab-1-5-멀티벡터와-maxsim) |
| 페이로드 필터 | 조건으로 후보 자격 제한 | tenant·카테고리·기간 제한 | 타입이 다르면 오류 없이 0건. 권한 장치가 아님 | [02 LAB 2-1~2-4](lessons/02-payload-filter.md#5-lab) |
| 페이로드 인덱스 | 필드별 값 → 포인트 구조 | 자주 거는 필터, facet·order_by | 쓰지 않는 필드는 메모리·쓰기 비용만 늘림 | [02 LAB 2-5](lessons/02-payload-filter.md#lab-2-5-페이로드-인덱스-결과는-같고-기능이-열린다) |

## 쓰기·인덱스

| 기능 | 하는 일 | 쓰는 경우 | 쓰지 않을 경우·제약 | LAB |
| --- | --- | --- | --- | --- |
| `wait=false` | WAL 기록 후 바로 응답 | 대량 적재 처리량 | 바로 다음 검색에 안 보일 수 있음 | [03 LAB 3-1·3-5](lessons/03-write-path-storage.md#lab-3-1-waitfalse와-waittrue) |
| `update_mode`·`update_filter` | 새 ID만·있는 ID만·조건 맞을 때만 쓰기 | 순서가 바뀔 수 있는 동기화(오래된 값 덮어쓰기 방지) | 조건 불일치도 `completed`라 다시 읽어 확인 | [03 LAB 3-2](lessons/03-write-path-storage.md#lab-3-2-조건부-쓰기--오래된-쓰기가-최신-값을-덮지-않게) |
| 옵티마이저 설정 | 인덱스 시작 크기·세그먼트 수·vacuum | 적재 패턴에 맞춘 조정 | 기본값이 대부분 맞음. 바꾸면 `status`·세그먼트 수로 확인 | [03 LAB 3-5](lessons/03-write-path-storage.md#lab-3-5-강제-종료-뒤-wal-재생) |
| HNSW `m`·`ef_construct` | 그래프 품질 | recall 상한이 낮을 때 | 바꾸면 인덱스 재생성, 메모리·생성 시간 증가 | [04 LAB 4-3](lessons/04-hnsw-quantization.md#lab-4-3-그래프가-엉성하면-hnsw_ef로도-못-올린다) |
| `hnsw_ef` | 쿼리별 검색 폭 | 목표 recall에 맞춘 쿼리별 조정 | 클수록 느림. `limit`보다 작으면 무의미 | [04 LAB 4-2](lessons/04-hnsw-quantization.md#lab-4-2-hnsw_ef를-올리면-recall이-오른다) |
| `full_scan_threshold` | 작은 세그먼트는 풀 스캔 | 기본값 유지 | 작은 데이터로 HNSW를 평가하면 착시 | [04 LAB 4-1](lessons/04-hnsw-quantization.md#lab-4-1-hnsw가-있어도-쓰지-않는-경우) |
| scalar(int8) 양자화 | 메모리 약 1/4 근사본 | 메모리가 병목, 재채점 비용 감당 가능 | 재채점 끄면 점수·순서 오차, 후보 밖 정답은 못 찾음 | [04 LAB 4-4](lessons/04-hnsw-quantization.md#lab-4-4-int8-양자화-파일-크기와-근사-점수) |
| binary·product·turbo 양자화 | 더 큰 축소 | 차원이 크고 모델이 이진화에 강할 때 | recall 손실이 커서 oversampling 필수 | 조사 |
| `memory` 배치(옛 `on_disk`) | 벡터·그래프·페이로드를 RAM·디스크에 | 데이터가 메모리보다 클 때 | 디스크도 페이지 캐시를 씀(RAM 0 아님), 첫 쿼리 느림 | 조사 |

## 쿼리

| 기능 | 하는 일 | 쓰는 경우 | 쓰지 않을 경우·제약 | LAB |
| --- | --- | --- | --- | --- |
| prefetch + RRF | 순위 기반 결합 | 점수 단위가 다른 검색 합치기 | 점수 크기를 버림, prefetch 밖 정답 불가 | [05 LAB 5-2](lessons/05-query-api.md#lab-5-2-rrf와-dbsf) |
| DBSF | 점수 분포 정규화 결합 | 한쪽 점수 차가 의미 있을 때 | 후보가 적으면 평균·표준편차가 흔들림 | [05 LAB 5-2](lessons/05-query-api.md#lab-5-2-rrf와-dbsf) |
| 재순위 | 1차 후보를 다른 벡터로 다시 | 싼 1차 + 비싼 2차(멀티벡터) | 1차 후보 수가 결과 상한 | [05 LAB 5-3](lessons/05-query-api.md#lab-5-3-재순위--후보에-없으면-못-올라온다) |
| group_by | 페이로드 값별 묶기 | 문서 조각을 문서 단위로 | `limit`은 그룹 수. 키 필드 인덱스 권장 | [05 LAB 5-4](lessons/05-query-api.md#lab-5-4-group_by--그룹마다-몇-개씩) |
| recommend | 긍정·부정 예시로 방향 | "이것과 비슷하게, 저것과는 다르게" | 개인화 학습이 아님. 예시 하나면 단순 근접 검색과 같음 | [05 LAB 5-5](lessons/05-query-api.md#lab-5-5-recommend--예시로-방향-만들기) |
| discover·context | 목표 + 방향 제약 | 탐색형 UI | 결과 해석이 어려움 | 조사 |
| formula | 점수 + 페이로드 계산 | 최신성·평점·거리 가산 | 가중치를 평가 없이 정하면 순위가 흔들림 | [05 LAB 5-6](lessons/05-query-api.md#lab-5-6-formula--유사도에-평점-더하기) |
| facet·order_by·scroll | 값별 개수, 페이로드 정렬, 순회 | 목록 화면, 내보내기 | 유사도 검색과 다른 기능, 인덱스 필요 | [02 LAB 2-5](lessons/02-payload-filter.md#lab-2-5-페이로드-인덱스-결과는-같고-기능이-열린다) |

## 운영·분산

| 기능 | 하는 일 | 쓰는 경우 | 쓰지 않을 경우·제약 | LAB |
| --- | --- | --- | --- | --- |
| strict mode | 비싼 요청 거부 | 여러 앱이 같은 클러스터를 쓸 때 | 권한 장치가 아님 | [06 LAB 6-1](lessons/06-operations-features.md#lab-6-1-strict-mode--거부를-읽고-끄지-말고-고친다) |
| 별칭 | 이름과 컬렉션 분리 | 모델 교체·재인덱싱 무중단 전환 | 데이터 이동이 아님. 이전 컬렉션은 확인 후 삭제 | [06 LAB 6-2](lessons/06-operations-features.md#lab-6-2-별칭-원자적-전환과-되돌리기) |
| 스냅샷 | 컬렉션 시점 사본 | 백업·이전·복제 | 같은 호스트면 백업 아님, 별칭 미포함, 이후 쓰기 없음 | [06 LAB 6-3](lessons/06-operations-features.md#lab-6-3-스냅샷-만들고-새-이름으로-복원) |
| API 키·JWT RBAC | 인증·컬렉션별 권한 | 모든 운영 환경 | 평문 HTTP면 키 노출 → TLS 함께 | [06 LAB 6-4](lessons/06-operations-features.md#lab-6-4-api-키와-jwt-권한) |
| 샤드·복제본·일관성 | 분산·장애 대비 | 노드 장애에도 읽기·쓰기 | 읽기 `majority`는 전부에 묻음(1.19.1 구현) | [07 LAB 7-2~7-5](lessons/07-distributed.md#5-lab) |
| 로드 밸런서·READ/WRITE 프록시 | 진입 요청 분산·메서드와 경로별 허용 | 검색과 적재의 정책을 따로 운영 | 샤드와 CPU는 공유하며 쓰기 조건이 그대로 적용됨 | [LAB 7-6](labs/proxy.md) |
| `move_shard`·`replicate_shard` | 복제본 수동 이동·추가 | 노드 추가 후 재배치 | 피어를 추가한 뒤 실제 이동 여부 확인 | [8-3](lessons/08-placement-and-transfer.md) |
| 사용자 지정 샤드 키 | tenant별 샤드 | 큰 tenant 격리 | 샤드가 많아지면 관리 비용 | [8-1](lessons/08-placement-and-transfer.md) |
| 지표·텔레메트리 | `/metrics`, `/telemetry` | 대시보드·경보 | 컬렉션별 지표는 설정 필요 | [운영 관측](operations.md) |

## 이 코스 밖의 제품·환경

Qdrant Cloud Inference·FastEmbed(임베딩 생성), GPU 인덱스, Qdrant Edge, Hybrid·Private Cloud는 기본 서버와 다른 제품·환경입니다. 비용·데이터 전송·지원 API를 먼저 조사합니다. API 계약은 [고정 OpenAPI](https://github.com/qdrant/qdrant/blob/6ab21cac18ebb6f4ae29102c7f8f5cc11affd5de/docs/redoc/v1.19.x/openapi.json), 분산 배포 차이는 [공식 분산 배포](https://qdrant.tech/documentation/scaling/distributed_deployment/)에서 확인합니다.
