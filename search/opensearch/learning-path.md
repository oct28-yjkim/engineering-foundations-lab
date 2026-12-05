# OpenSearch — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

OpenSearch는 문서를 Lucene 색인에 저장하고 검색어에 맞는 후보를 모아 순위를 계산합니다. 색인 요청의 ACK, GET, refresh 뒤 검색 가시성은 서로 다릅니다. 정확한 문서 ID·점수·집계를 먼저 확인한 뒤 분산 검색과 운영으로 확장합니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](labs/README.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. engine_lab 정상 fixture→observation→incidents 최소 2건의 recover/verify 순서로 진행합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | schema·분석기: text와 keyword는 검색 계약이 다르다 | [설명 1](lessons/01-lucene-schema.md) |정상 engine fixture와 analyze 결과 비교 — [실습으로 이동](labs/README.md) | token·정확한 ID·정렬/집계 값 | 제공 코드 + 수동 절차 |
| 02 | 쓰기·refresh·OCC: 수락·가시성·경쟁 변경을 구분한다 | [설명 2](lessons/02-write-state.md) |정상 fixture 후 관측 LAB과 write-state 강의 실행 — [실습으로 이동](labs/observation.md) | GET/search 차이와 version 충돌 | 제공 코드 + 수동 절차 |
| 03 | query·ranking: 빠른 응답과 좋은 검색 결과는 다르다 | [설명 3](lessons/03-query-ranking.md) |explain과 작은 judgment set을 구성 — [실습으로 이동](lessons/03-query-ranking.md) | 관련도 정답·Recall/NDCG와 실패 query | 수동 절차 + 직접 구현 |
| 04 | 분산·복제: shard별 결과와 전체 결과를 연결한다 | [설명 4](lessons/04-distributed-search.md) |별도 scaling-incidents의 3→4노드 순서 수행 — [실습으로 이동](labs/scaling-incidents.md) | shard 배치·red/복구·routing 분포 | 제공 코드 + 별도 환경 |
| 05 | 운영·보안: 자원 부족과 잘못된 권한을 구별한다 | [설명 5](lessons/05-operations-security.md) |단계형 incidents 후 별도 TLS/권한/restore 과제 — [실습으로 이동](labs/incidents.md) | 원인별 지표, 정상 정답 회복 | 제공 코드 + 별도 환경 |
| 06 | vector·hybrid: 후보 생성과 fusion을 따로 평가한다 | [설명 6](lessons/06-vectors-evaluation.md) |exact oracle를 만들고 ANN/hybrid 실험 구현 — [실습으로 이동](lessons/06-vectors-evaluation.md) | recall·후보 수·latency와 필터 조건 | 직접 구현 |
| 07 | 연구: 한 검색 경로의 한계와 개선을 입증한다 | [설명 7](lessons/07-research-capstone.md) |소스 추적과 최소 캡스톤 — [실습으로 이동](lessons/07-research-capstone.md) | 정확성·반복 성능·실패 반례 | 직접 구현 |

## 4. 어디까지 제공되는가

기본 엔진·관측·5개 사건·별도 cluster 실습 코드가 있습니다. 기본 Compose는 인증/TLS를 끈 개인 로컬 실습용입니다. 운영 security·대규모 ANN·독립 snapshot restore는 별도 과제입니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [기존 실행 검증 범위](labs/incident-validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
