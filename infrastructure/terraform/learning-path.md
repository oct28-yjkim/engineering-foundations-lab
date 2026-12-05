# Terraform — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

Terraform은 선언한 구성과 현재 state를 비교해 변경 계획을 만들고 provider를 통해 적용합니다. state는 리소스 주소와 실제 대상을 연결하며, plan은 어떤 변경을 할지 검토하는 결과물입니다. cloud 계정 없이 built-in terraform_data로 이 흐름과 workspace별 state 분리를 먼저 배웁니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](../shared/environment.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. init→validate→test→plan→검토→apply→재plan 순서로 3개 합성 자원과 exit 0을 확인합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | HCL·값: 선언·타입·unknown을 구별한다 | [설명 1](lessons/01-language-values.md) |기본 LAB의 변수와 output을 읽고 잘못된 입력을 거부 — [실습으로 이동](labs/README.md) | manifest 정답과 validation 오류 | 제공 코드 + 수동 절차 |
| 02 | graph·provider: 리소스 instance와 의존성을 추적한다 | [설명 2](lessons/02-graph-provider.md) |revision=2의 계획만 만들고 unknown 전파 확인 — [실습으로 이동](labs/README.md) | replacement 1개와 component update 2개 | 제공 코드 + 수동 절차 |
| 03 | state·plan·workspace: 같은 코드가 여러 state를 가질 수 있다 | [설명 3](lessons/03-state-plan.md) |기본 LAB 다음 workspace walkthrough의 dev/prod 비교 — [실습으로 이동](labs/workspaces.md) | 서로 다른 lineage/ID, 선택 workspace와 입력의 일치 | 수동 절차 |
| 04 | module·lifecycle: 주소와 변경 계약을 보존한다 | [설명 4](lessons/04-modules-lifecycle.md) |map key 변경과 capacity 변경을 비교; moved는 별도 사본 — [실습으로 이동](lessons/04-modules-lifecycle.md) | replacement 여부와 보존된 identity | 수동 절차 + 직접 구현 |
| 05 | test·drift: 테스트 state와 실제 적용 state를 구별한다 | [설명 5](lessons/05-testing-drift.md) |제공 3개 test run 확인 후 drift fixture 설계 — [실습으로 이동](lessons/05-testing-drift.md) | test teardown·재plan·실패 분류 | 제공 코드 + 직접 구현 |
| 06 | 배포·복구: 검토한 plan과 적용 권한을 연결한다 | [설명 6](lessons/06-delivery-recovery.md) |plan fingerprint·적용 원장·state 복원 시나리오 구성 — [실습으로 이동](lessons/06-delivery-recovery.md) | state 복원과 서비스 복구의 별도 판정 | 직접 구현 + 별도 환경 |
| 07 | 연구: 한 변경의 실패와 회귀를 재현한다 | [설명 7](lessons/07-research-capstone.md) |작은 root module에서 두 실패 조건과 수정 비교 — [실습으로 이동](lessons/07-research-capstone.md) | 계획·실제 state·회귀 증거 | 직접 구현 |

## 4. 어디까지 제공되는가

built-in 자원과 local backend 기본 LAB, workspace walkthrough를 제공합니다. cloud provider·remote lock·CI/OIDC·remote state 복구는 별도 환경입니다. CLI workspace는 계정·권한 격리 수단이 아닙니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [기존 실행 검증 범위](../shared/validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.

[다음 코스: Terragrunt](../terragrunt/learning-path.md)
