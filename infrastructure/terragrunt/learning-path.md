# Terragrunt — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

Terragrunt는 여러 Terraform unit의 공통 설정·입력·실행 순서를 관리합니다. dependency는 upstream의 현재 state output을 읽고 실행 큐는 순서를 정하지만 여러 state를 하나의 트랜잭션으로 만들지 않습니다. foundation과 application 두 unit을 각각 검토·적용하며 배웁니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](../shared/environment.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. 초기 mock plan→foundation 적용→application 새 plan/적용→전체 변경 없음 순서를 완료합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | 평가·include: 공통 설정과 실행 unit을 구분한다 | [설명 1](lessons/01-evaluation-composition.md) |root.hcl과 두 unit의 최종 입력 추적 — [실습으로 이동](labs/README.md) | 각 unit_name과 버전 조건 | 제공 코드 + 수동 절차 |
| 02 | dependency·queue: 미래 계획과 현재 output은 다르다 | [설명 2](lessons/02-dependency-queue.md) |기본 LAB을 순서대로 실행하고 mock-foundation→foundation 비교 — [실습으로 이동](labs/README.md) | application의 실제 upstream, aggregate exit 0 | 제공 코드 + 수동 절차 |
| 03 | cache·backend: 작업 cache와 보존할 state를 구분한다 | [설명 3](lessons/03-cache-backend.md) |두 unit의 cache 밖 state와 lineage 확인 — [실습으로 이동](labs/README.md) | 서로 다른 state/ID, 실제 backend 경로 | 제공 코드 + 수동 절차 |
| 04 | stack·영향 범위: 변경 파일과 영향받는 unit은 다르다 | [설명 4](lessons/04-stacks-blast-radius.md) |별도 사본에서 stack 생성/영향 unit matrix 작성 — [실습으로 이동](lessons/04-stacks-blast-radius.md) | 생성 규칙·unit 집합·실행 큐 대조 | 직접 구현 |
| 05 | hook·권한: 설정 평가에도 외부 효과가 있을 수 있다 | [설명 5](lessons/05-effects-security.md) |hook/run_cmd 과제의 실행 시점과 identity 설계 — [실습으로 이동](lessons/05-effects-security.md) | 실행 원장과 최소 권한 검토 | 직접 구현 + 별도 환경 |
| 06 | 배포·부분 실패: 앞 unit의 성공이 자동 rollback되지 않는다 | [설명 6](lessons/06-delivery-recovery.md) |두 unit의 부분 성공을 만들고 현재 state에서 재계획 — [실습으로 이동](lessons/06-delivery-recovery.md) | 반영된 변경 목록과 회복 후 두 state 정답 | 직접 구현 |
| 07 | 소스·연구: 두 단계 변경을 검토 가능하게 만든다 | [설명 7](lessons/07-research-capstone.md) |실제 실행 경로와 실패 분기를 추적 — [실습으로 이동](lessons/07-research-capstone.md) | 변경 전후 plan·unit 원장·회귀 | 직접 구현 |

## 4. 어디까지 제공되는가

두 unit과 local state fixture를 제공합니다. 원격 backend·lock·cloud identity·CI·stack generator는 확장입니다. mock으로 생성한 오래된 plan을 실제 적용에 재사용하지 않습니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [기존 실행 검증 범위](../shared/validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
