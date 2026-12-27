# Terragrunt — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 공통 설정 한 줄은 몇 개 환경을 바꿀까?

**How many environments can one shared setting affect?**

**해설 / Reading**　기초 / Basic

세 환경이 같은 설정을 읽어도 하나가 값을 다시 지정했다면 공통값의 변경은 두 곳에만 반영될 수 있습니다.

Three environments read one file. If one overrides a value, a shared edit may affect only two.

파일을 참조하는 곳과 최종값이 달라지는 곳을 구분합니다. 실행 순서는 그다음에 의존 관계로 정합니다.

Separate references from actual value changes. Use dependencies to order the affected units.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

환경 의존 관계를 그린 뒤 영향받는 스택과 실행 순서를 대조한다.

Map dependencies and compare the affected stacks with the execution order.

[과제 자료 / Exercise material](lessons/04-stacks-blast-radius.md) · [원리 더 읽기 / Further reading](lessons/01-evaluation-composition.md)

<!-- reading:end -->

---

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

| 순서 | 강의(딥다이브) | 핵심 LAB | 완료 증거 |
| --- | --- | --- | --- |
| 01 | [unit·include·inputs](lessons/01-evaluation-composition.md) — 설정 병합·`TF_VAR_` 전달·평가 순서 | 1-2 deep 병합 → 1-3 `TF_VAR_` 확인 → 1-6 평가 순서 오류 | `render` 결과, 우선순위 확인 |
| 02 | [dependency와 실행 큐](lessons/02-dependency-queue.md) — DAG·mock_outputs·`run --all` | 2-2 `dag graph` → 2-3 mock 값 → 2-5 가운데 unit 실패 | 실행 순서, 실패 시 건너뛴 unit |
| 03 | [cache와 backend](lessons/03-cache-backend.md) — `.terragrunt-cache` 작업 폴더·generate·state 위치 | 3-2 작업 폴더 → 3-3 cache 삭제 → 3-5 `if_exists` | state 위치별 결과 차이 |
| 04 | [stack과 실행 범위](lessons/04-stacks-blast-radius.md) — `terragrunt.stack.hcl`·`--filter` | 4-2 stack generate → 4-5 영향 범위 → 4-7 prod만 실행 | 필터 결과 unit 목록 |
| 05 | [hook·run_cmd·errors](lessons/05-effects-security.md) — 부수효과가 있는 기능과 비밀 경로 | 5-1 hook 순서 → 5-2 run_cmd 횟수 → 5-4 비밀이 남는 곳 | 실행 기록 파일, retry/ignore 결과 |
| 06 | [배포 흐름과 부분 실패](lessons/06-delivery-recovery.md) — 합계 exit code·보고서·복구 | 6-2 합계 exit → 6-4 부분 apply 실패 → 6-5 남은 부분 재계획 | unit별 state 점검표, mock 함정 확인 |
| 07 | [내부 구조와 캡스톤](lessons/07-research-capstone.md) — 설정 읽기→큐→cache→Terraform 실행 | 7-2 핵심 함수 → 7-4 debug 로그 → 7-5 검사 스크립트 | 로그 줄과 소스 함수 대응, PASS/FAIL |

## 4. 어디까지 제공되는가

두 unit과 local state fixture를 제공합니다. 원격 backend·lock·cloud identity·CI·stack generator는 확장입니다. mock으로 생성한 오래된 plan을 실제 적용에 재사용하지 않습니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [기존 실행 검증 범위](../shared/validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
