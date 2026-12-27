# Terraform — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 설정을 바꾸지 않았는데 왜 변경 계획이 생길까?

**Why does the plan change when the configuration stays the same?**

**해설 / Reading**　입문 / Intro

서버 설정을 관리 화면에서 직접 바꾸면 저장소의 선언과 실제 자원이 달라집니다. 이 차이를 드리프트라고 부릅니다.

A manual change can leave a resource out of sync with its configuration. This is drift.

계획을 승인하기 전에 어느 값이 의도한 상태인지 결정하세요. 긴급하게 늘린 용량을 원래대로 줄이는 계획도 문법상 맞을 수 있습니다.

Decide which value reflects current intent. A valid plan could undo an emergency capacity increase.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

기록한 상태와 실제 상태를 분리하고 예상하지 않은 변경의 원인을 설명한다.

Compare recorded and observed state, then explain the unexpected change.

[과제 자료 / Exercise material](lessons/05-testing-drift.md) · [원리 더 읽기 / Further reading](lessons/03-state-plan.md)

<!-- reading:end -->

---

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

| 순서 | 강의(딥다이브) | 핵심 LAB | 완료 증거 |
| --- | --- | --- | --- |
| 01 | [HCL 구성 요소와 값](lessons/01-language-values.md) — 블록·타입·null/unknown·입력 우선순위 | 1-1 첫 주문서 → 1-3 plan JSON의 unknown → 1-6 unknown `for_each` 키 오류 | plan JSON의 `after_unknown`, 우선순위 표 |
| 02 | [그래프와 provider](lessons/02-graph-provider.md) — 실행 순서·병렬·플러그인 설치·잠금 파일 | 2-1 `terraform graph` → 2-3 순환 의존 → 2-6 잠금 파일 checksum 거부 | 생성/삭제 순서, checksum 오류 메시지 |
| 03 | [state와 plan](lessons/03-state-plan.md) — 장부 구조·serial/lineage·잠금·저장된 plan | 3-2 serial 변화 → 3-4 잠금 충돌 → 3-5 stale plan 거부, 이어서 [workspace 실습](labs/workspaces.md) | 잠금 오류, stale plan 오류, dev/prod lineage 차이 |
| 04 | [모듈·주소·lifecycle](lessons/04-modules-lifecycle.md) — count/for_each·moved·import·removed | 4-2 count 함정 → 4-3 `moved` → 4-5 `import` | 교체 0건으로 주소 이동, import 후 no-op |
| 05 | [테스트와 drift](lessons/05-testing-drift.md) — validation·조건·check·`terraform test`·`-refresh-only` | 5-1 제공 테스트 → 5-3 테스트 작성 → 5-5 drift 재현 | test 통과/실패 수, refresh-only 결과 |
| 06 | [배포 흐름과 복구](lessons/06-delivery-recovery.md) — exit code 분기·부분 실패·state 수술·lock | 6-1 배포 스크립트 → 6-3 중간 실패 → 6-5 state mv/rm/push | 부분 적용 후 state 목록, 복구 후 exit 0 |
| 07 | [내부 구조와 캡스톤](lessons/07-research-capstone.md) — command→configs→graph→walk→provider | 7-1 TRACE 로그 → 7-3 plan 그래프 → 7-6 소스 찾기 | 로그 단계와 소스 함수 대응표 |

## 4. 어디까지 제공되는가

built-in 자원과 local backend 기본 LAB, workspace walkthrough를 제공합니다. cloud provider·remote lock·CI/OIDC·remote state 복구는 별도 환경입니다. CLI workspace는 계정·권한 격리 수단이 아닙니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [기존 실행 검증 범위](../shared/validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.

[다음 코스: Terragrunt](../terragrunt/learning-path.md)
