# Qdrant — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 가장 가까운 문서가 우리 팀 검색에서는 왜 사라질까?

**Why did the nearest document disappear?**

**해설 / Reading**　기초 / Basic

가장 가까운 문서 두 개가 다른 팀 자료입니다. 먼저 두 개를 뽑고 권한에 따라 제외하면 결과가 비어도 우리 팀에는 적합한 문서가 있을 수 있습니다.

Suppose the two nearest documents belong to another team. Filtering a global top two afterward can produce an empty result even when your team has relevant documents.

허용된 후보 안에서 가까운 두 개를 찾는 질문은 다릅니다. 같은 쿼리 벡터를 두고 허용 범위와 순위를 기록하면 누락 원인을 좁힐 수 있습니다.

Searching for the nearest two within the allowed set asks a different question. Keep the query vector fixed and record candidate eligibility and rank.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

벡터를 고정하고 팀 필터만 바꿔 후보 집합과 순위를 기록한다.

Change only the team filter. Compare eligible candidates and their ranks.

[과제 자료 / Exercise material](lessons/02-payload-filter.md) · [원리 더 읽기 / Further reading](lessons/01-vectors-distance.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md) · [용어 사전](glossary.md)

## 1. 무엇을 배우는가

Qdrant는 벡터와 페이로드를 함께 저장하고, 거리 함수로 가까운 포인트를 찾으면서 페이로드 조건으로 후보를 거르는 검색 엔진입니다. 이 코스는 손으로 계산할 수 있는 포인트 6개에서 시작해 2만 개 합성 데이터의 HNSW recall, 3노드의 장애 동작까지 직접 실행합니다.

## 2. 첫 실행까지

1. [README의 LAB 환경](README.md#lab-환경)에서 Docker·`curl`·`jq`·`python3`를 준비합니다.
2. [00강](lessons/00-overview-first-search.md)의 구조 그림을 읽고 LAB 0-1로 서버를 띄웁니다.
3. 각 강의는 같은 여덟 칸입니다. LAB의 **예상 출력**은 실제 실행 결과이므로 자기 화면과 그대로 비교합니다. 숫자가 실행마다 바뀌는 곳(04강 recall)은 범위로 적혀 있습니다.

## 3. 강의 → LAB → 완료 기준

| 순서 | 강의 | 핵심 LAB | 완료 기준(직접 확인할 것) |
| --- | --- | --- | --- |
| 00 | [전체 구조와 첫 검색](lessons/00-overview-first-search.md) | 0-2 포인트 6개, 0-3 검색·필터 | 순위 1,2,3,4,5,6과 alpha 필터 1,2,4를 손계산과 맞춤 |
| 01 | [벡터·거리 함수](lessons/01-vectors-distance.md) | 1-1 네 가지 거리, 1-4 오류, 1-5 MaxSim | 거리별 순위를 설명, 400·404 구분, MaxSim 2·1 손계산 |
| 02 | [페이로드·필터](lessons/02-payload-filter.md) | 2-2 타입 불일치, 2-3 nested, 2-4 진리표 | `"5"`가 0건인 이유, nested가 필요한 경우, `is_empty`·`is_null` 차이 |
| 03 | [쓰기 경로·저장](lessons/03-write-path-storage.md) | 3-2 조건부 쓰기, 3-5 강제 종료 | 늦은 rev 2가 rev 3을 못 덮음, 강제 종료 뒤 2만 개 유지와 `grey` 상태 |
| 04 | [HNSW·양자화](lessons/04-hnsw-quantization.md) | 4-1 작은 세그먼트, 4-2·4-3 recall, 4-4 int8 | HNSW가 안 쓰인 이유, `hnsw_ef`·`m`과 recall, 재채점·oversampling 효과 |
| 05 | [Query API](lessons/05-query-api.md) | 5-2 RRF·DBSF, 5-3 재순위 | 융합 점수 손계산, 후보 수가 결과 상한인 것 |
| 06 | [운영 기능](lessons/06-operations-features.md) | 6-1 strict mode, 6-2 별칭, 6-3 스냅샷, 6-4 API 키·JWT | 제한을 끄지 않고 통과시킴, 별칭 되돌리기, 복원본 검산, 401·403 표 |
| 07 | [분산](lessons/07-distributed.md) | 7-3 노드 정지, 7-4 조건 변경, 7-5 복귀 | `majority` 실패·`quorum` 성공 이유(소스), Dead → Active, 최종 개수 7 |
| 07 심화 | [읽기·쓰기 프록시와 API 라우팅](labs/proxy.md) | 7-6 직접 접속·공용 LB·두 주소·자동 라우팅 비교 | 접수 피어와 사본 위치를 구분하고 피어·읽기 프록시·쓰기 프록시 장애를 각각 복구 |

한 강의를 끝낼 때마다 `입력 → 예상 → 실제 → 이유 → 제약`을 짧게 적습니다. 강의 끝의 확인 문제를 답을 보기 전에 풀어 봅니다.

## 4. 마치고 다음으로

- 운영에서 볼 지표·로그와 진단 순서: [운영 관측·진단](operations.md)
- 기능별 쓰는 경우와 쓰지 않는 경우: [기능 지도](feature-map.md)
- 더 깊이: [커리큘럼·연구 과제](curriculum.md)(소스 추적·작은 변경 연구), [고정 소스 읽기](source-reading.md), [평가](assessment.md)
- 속도까지 재기: [벤치마크 재현 LAB](labs/benchmark.md)

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [08. 네 번째 피어를 추가했는데 사본은 왜 그대로일까?](lessons/08-placement-and-transfer.md)

[실습 준비와 실행](../../databases/shared/db-practice/README.md) · [비교 과제](../../databases/shared/db-practice/workbook.md) · [실측 기록](../../databases/shared/db-practice/validation.md)
