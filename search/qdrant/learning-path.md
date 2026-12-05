# Qdrant — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

Qdrant는 벡터와 payload를 저장하고 유사도와 조건을 함께 적용하는 검색 엔진입니다. dense/sparse 후보, payload filter, fusion과 ANN 인덱스는 서로 다른 역할입니다. 모델 없이 손으로 정답을 계산할 수 있는 6개 벡터에서 시작합니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](environment.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. basics→features→incidents 순서로 각 새 collection의 exact 정답과 오류 회복을 확인합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | 벡터·filter: 표현 계약과 검색 자격 조건을 고정한다 | [설명 1](lessons/01-vectors-contracts.md) |basics에서 dense 1,2,3,4,5,6 및 alpha 1,2,4 검산 — [실습으로 이동](labs/README.md) | 차원·metric·ID·점수 | 제공 코드 |
| 02 | 쓰기·인덱스: ACK와 적용·검색·내구성을 구별한다 | [설명 2](lessons/02-write-state.md) |features의 upsert/delete/restore와 collection 관측 — [실습으로 이동](labs/README.md) | exact count 6 복구, 원래 payload/vector | 제공 코드 + 수동 절차 |
| 03 | HNSW·quantization: 근사 탐색과 압축의 오차를 평가한다 | [설명 3](lessons/03-index-quality.md) |충분한 별도 데이터로 exact 대비 ANN 실험 — [실습으로 이동](lessons/03-index-quality.md) | recall·latency·메모리와 인덱스 사용 증거 | 직접 구현 |
| 04 | hybrid·multivector: 후보 합치기와 late interaction은 다르다 | [설명 4](lessons/04-query-pipelines.md) |features의 sparse/RRF 뒤 advanced MaxSim·group 실습 — [실습으로 이동](labs/advanced.md) | RRF ID 2,1,4,3 및 수동 계산값 | 제공 코드 + 수동 절차 |
| 05 | 거버넌스·복구: filter와 접근 제어는 다른 기능이다 | [설명 5](lessons/05-governance-recovery.md) |advanced의 nested·strict mode·alias·snapshot clone 순서 — [실습으로 이동](labs/advanced.md) | 거부 조건·원복 alias·복구 ID | 수동 절차 |
| 06 | 분산: peer·shard·replica·quorum을 각각 센다 | [설명 6](lessons/06-distributed-operations.md) |cluster 문서의 독립 3노드와 한 노드 이탈 실습 — [실습으로 이동](labs/cluster.md) | metadata/replica 상태와 회복 정답 | 수동 절차 + 별도 환경 |
| 07 | 연구: API 결과를 구현과 반례로 연결한다 | [설명 7](lessons/07-research-capstone.md) |기능 지도에서 한 미검증 조건을 골라 연구 — [실습으로 이동](lessons/07-research-capstone.md) | 고정 source·재현·지원 조건 | 직접 구현 |

## 4. 어디까지 제공되는가

기본 REST runner, 고급 수동 LAB, 별도 3노드 Compose가 있습니다. 6개 point로 HNSW 성능을 검증하지 않습니다. embedding 학습·운영 인증·대규모 quantization·custom sharding은 기능 지도의 추가 범위입니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [기존 실행 검증 범위](labs/validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
