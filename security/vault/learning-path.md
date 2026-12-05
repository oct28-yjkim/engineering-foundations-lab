# HashiCorp Vault — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

HashiCorp Vault는 비밀과 암호 연산을 API로 제공하고 identity·policy·lease로 접근과 수명을 관리합니다. 인증에 성공한 token도 모든 경로에 접근할 수 있는 것은 아닙니다. 먼저 KV 버전과 CAS, 읽기 전용 token의 허용·거부·폐기를 실제 dev 엔진에서 확인합니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](../shared/environment.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](../shared/labs/README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. 선택한 제품만 기동하고 KV v1→v2, stale CAS 거부, child token read/거부/revoke 결과를 확인합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | core·seal: 저장 암호화와 서버 접근 권한의 경계가 다르다 | [설명 1](lessons/01-threat-model-seal.md) |dev fixture 상태 확인 후 실제 seal/key custody 절차 조사 — [실습으로 이동](../shared/labs/README.md) | initialized/sealed/storage_type와 운영 차이 | 제공 코드 + 별도 환경 |
| 02 | identity·policy: 인증과 capability를 분리한다 | [설명 2](lessons/02-identity-policy.md) |engine runner의 child token 읽기/쓰기/list 거부 대조 — [실습으로 이동](../shared/labs/README.md) | 정확한 read 값과 403, token 폐기 후 거부 | 제공 코드 |
| 03 | KV·lease: 버전 갱신과 외부 credential 수명이 다르다 | [설명 3](lessons/03-kv-leases.md) |CAS v1/v2 검산 뒤 별도 DB dynamic credential 구성 — [실습으로 이동](../shared/labs/README.md) | stale CAS 거부, lease 만료와 실제 DB 접근 | 제공 코드 + 별도 환경 |
| 04 | transit·PKI: 암호 연산·키 회전·인증서 신뢰를 구분한다 | [설명 4](lessons/04-transit-pki.md) |새 mount에서 encrypt/decrypt·rotate·발급/폐기 실험 구성 — [실습으로 이동](lessons/04-transit-pki.md) | key version과 old/new 복호화·검증 결과 | 직접 구현 |
| 05 | audit·workload: 전달한 secret의 사용과 폐기를 추적한다 | [설명 5](lessons/05-audit-workloads.md) |별도 audit sink/agent와 synthetic 표식 검사 — [실습으로 이동](lessons/05-audit-workloads.md) | audit 상관관계·비밀 비노출·재인증 결과 | 직접 구현 + 별도 환경 |
| 06 | Raft·restore: 가용한 quorum과 복구 가능한 백업을 구별한다 | [설명 6](lessons/06-raft-recovery.md) |별도 영속 다중 노드와 독립 snapshot 복원 — [실습으로 이동](lessons/06-raft-recovery.md) | quorum별 응답, 복구본 KV/권한 정답 | 별도 환경 |
| 07 | 소스·migration: 제품/edition 차이를 실제 대상에서 확인한다 | [설명 7](lessons/07-source-migration-research.md) |고정 구현 경로와 한 migration 반례 연구 — [실습으로 이동](lessons/07-source-migration-research.md) | 호환/비호환 항목과 회귀 | 직접 구현 + 별도 환경 |

## 4. 어디까지 제공되는가

기본은 메모리 dev 엔진이며 실제 seal·TLS·영속 Raft·audit·transit·PKI·dynamic DB를 자동 구성하지 않습니다. 제품 간 명령 유사성과 기능/edition 동등성을 혼동하지 말고 강의 및 comparison 문서의 조건을 확인합니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [기존 실행 검증 범위](../shared/labs/validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
