# Terraform 용어 사전

[코스 개요](README.md) · [학습 순서](learning-path.md)

강의 첫머리 "쉬운 말로 먼저" 표의 용어를 강의 순서로 모았습니다. 영문이 `—`인 칸은 원래 이름이 영문(제품·설정 이름)인 용어입니다.

## 01. HCL과 값 딥다이브 — 변수·타입·unknown, 그리고 init→plan→apply

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| `.tf` 파일 | Configuration | 원하는 최종 모습. 한 폴더의 `.tf` 파일 전체가 하나의 **root module** | [01](lessons/01-language-values.md) |
| Resource | — | Terraform이 만들고 고치고 지우는 대상. 주소는 `타입.이름` (예: `terraform_data.app`) | [01](lessons/01-language-values.md) |
| Variable | — | 실행할 때 채우는 입력값. `-var`, `*.tfvars`, `TF_VAR_이름` 환경 변수로 넣음 | [01](lessons/01-language-values.md) |
| Local | — | 코드 안에서 여러 번 쓰는 중간 계산값. 밖에서 바꿀 수 없음 | [01](lessons/01-language-values.md) |
| Output | — | 실행 후 밖으로 보여 주는 값. 다른 코드나 사람이 읽음 | [01](lessons/01-language-values.md) |
| State (`terraform.tfstate`) | — | "코드의 이 주소 = 실제 이 객체(ID)"를 적어 둔 JSON 파일 | [01](lessons/01-language-values.md) |
| Plan | — | 코드와 장부를 비교해 만든 생성(+)·수정(~)·교체(-/+)·삭제(-) 목록 | [01](lessons/01-language-values.md) |
| Unknown (`known after apply`) | — | 아직 정해지지 않은 값. 실제로 만들어져야 알 수 있는 ID 같은 것 | [01](lessons/01-language-values.md) |
| `null` | — | "값을 주지 않음". 빈 문자열 `""`이나 빈 목록 `[]`과 다름 | [01](lessons/01-language-values.md) |

## 02. 의존 그래프와 provider 딥다이브 — 순서는 누가 정하고, 실제 일은 누가 하나

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 의존 그래프 | DAG | "A가 끝나야 B 시작" 관계를 화살표로 이은 표. 순환(사이클)이 있으면 안 됨 | [02](lessons/02-graph-provider.md) |
| 암묵 의존 | implicit dependency | `terraform_data.network.output`처럼 **다른 resource 값을 참조**하면 자동으로 생기는 순서 | [02](lessons/02-graph-provider.md) |
| `depends_on` | — | 값은 안 쓰지만 순서만 필요할 때 직접 적는 의존 | [02](lessons/02-graph-provider.md) |
| 병렬도 | `-parallelism` | 동시에 진행할 resource 작업 수. 기본 10 | [02](lessons/02-graph-provider.md) |
| Provider | — | AWS·Kubernetes 등 실제 API를 부르는 별도 실행 파일. Terraform 본체는 계획만 세움 | [02](lessons/02-graph-provider.md) |
| `required_providers` | — | 어떤 provider(주소 `호스트/네임스페이스/이름`)를 어떤 버전 범위로 쓸지 선언 | [02](lessons/02-graph-provider.md) |
| `.terraform.lock.hcl` | — | 실제로 고른 provider 버전과 파일 체크섬 기록. Git에 커밋 | [02](lessons/02-graph-provider.md) |
| gRPC / plugin protocol | — | Terraform 본체와 provider 프로세스가 대화하는 방식 | [02](lessons/02-graph-provider.md) |

## 03. state와 plan 딥다이브 — 장부, 잠금, 저장된 견적서

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| State | — | 주소 → 실제 객체 ID와 마지막으로 본 속성값. 기본 파일 `terraform.tfstate` | [03](lessons/03-state-plan.md) |
| 백엔드 | backend | state를 어디에 저장하고 어떻게 잠글지. 기본 `local`, 실무는 S3·GCS·HCP Terraform 등 | [03](lessons/03-state-plan.md) |
| `lineage` | — | state가 처음 만들어질 때 정해지는 ID. 다른 장부와 섞이지 않게 구별 | [03](lessons/03-state-plan.md) |
| `serial` | — | 쓸 때마다 올라가는 숫자. 같은 lineage 안에서 순서 비교 | [03](lessons/03-state-plan.md) |
| State lock | — | 쓰기 작업 중 다른 실행이 같은 state를 못 쓰게 막음 | [03](lessons/03-state-plan.md) |
| `terraform.tfstate.backup` | — | local backend가 덮어쓰기 전 남기는 바로 전 버전 | [03](lessons/03-state-plan.md) |
| Saved plan | — | `-out`으로 저장한 plan 파일. 그대로만 실행됨 | [03](lessons/03-state-plan.md) |
| Stale plan | — | plan 이후 장부가 바뀌어 더 이상 적용할 수 없는 plan | [03](lessons/03-state-plan.md) |
| `sensitive` | — | 출력에서 `(sensitive value)`로 가림. **암호화 아님** | [03](lessons/03-state-plan.md) |

## 04. 모듈과 lifecycle 딥다이브 — 주소를 지키며 고치고, 옮기고, 데려오기

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Module | — | 변수(입력)·resource·output을 묶은 폴더. `module "billing" { source = "./modules/service" }` | [04](lessons/04-modules-lifecycle.md) |
| Root module | — | `terraform`을 실행하는 폴더 자체 | [04](lessons/04-modules-lifecycle.md) |
| 주소 | address | `module.billing.terraform_data.this`, `terraform_data.server["web"]` | [04](lessons/04-modules-lifecycle.md) |
| `count` | — | 0, 1, 2…로 여러 개. 중간을 빼면 뒤 번호가 당겨짐 | [04](lessons/04-modules-lifecycle.md) |
| `for_each` | — | 키(`"web"`, `"api"`)로 여러 개. 하나 빼도 다른 것은 그대로 | [04](lessons/04-modules-lifecycle.md) |
| `moved` 블록 | moved block | "옛 주소 = 새 주소"라고 알려 삭제·생성 대신 이름만 바꿈 | [04](lessons/04-modules-lifecycle.md) |
| `import` 블록 | import block | 이미 존재하는 객체를 state에 등록 | [04](lessons/04-modules-lifecycle.md) |
| `removed` 블록 | removed block | state에서 빼되 실제 객체는 남김(`destroy = false`) | [04](lessons/04-modules-lifecycle.md) |
| `lifecycle` | — | 교체 순서, 삭제 금지, 변경 무시, 교체 연동 규칙 | [04](lessons/04-modules-lifecycle.md) |

## 05. 테스트·조건·drift 딥다이브 — 적용 전에 틀린 것을 잡고, 적용 후에 달라진 것을 찾는다

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| variable validation | — | 변수 값이 규칙에 맞는지 plan 시작 시 검사. 틀리면 plan 오류 | [05](lessons/05-testing-drift.md) |
| precondition | — | 리소스를 계획하기 **전에** 지켜야 할 조건. 틀리면 plan 오류 | [05](lessons/05-testing-drift.md) |
| postcondition | — | 리소스 결과(`self`)가 나온 **뒤에** 확인. 값이 apply 후에야 정해지면 apply 중에 검사 | [05](lessons/05-testing-drift.md) |
| check 블록 | check block | 매 plan/apply 끝에 점검하고, 틀려도 **경고만** 출력(작업은 계속) | [05](lessons/05-testing-drift.md) |
| `terraform test` | — | `.tftest.hcl`의 `run` 블록을 순서대로 plan/apply 해 보고 `assert`로 채점 | [05](lessons/05-testing-drift.md) |
| `expect_failures` | — | 일부러 틀린 입력을 넣고, 지정한 검사가 실패하면 테스트 통과 | [05](lessons/05-testing-drift.md) |
| `override_resource` / `mock_provider` | — | 실제 provider 대신 정해 둔 값(또는 가짜 값)을 돌려줌 | [05](lessons/05-testing-drift.md) |
| drift | — | state에 기록된 모습과 실제(외부) 모습이 달라진 상태 | [05](lessons/05-testing-drift.md) |
| `-refresh-only` | — | 실제를 다시 읽어 state만 맞추는 계획. 리소스는 바꾸지 않음 | [05](lessons/05-testing-drift.md) |

## 06. 배포 파이프라인·복구 딥다이브 — 검토한 계획만 적용하고, 중간에 실패하면 state부터 본다

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| saved plan (`-out`) | — | 계획 내용 + 그 시점의 state·설정 사본을 담은 파일. apply는 이 지시서대로만 실행 | [06](lessons/06-delivery-recovery.md) |
| `-detailed-exitcode` | — | plan 결과를 exit 코드로: 0 변경 없음, 1 오류, 2 변경 있음 | [06](lessons/06-delivery-recovery.md) |
| 부분 실패 | partial failure | 일부 리소스만 만들어진 채 apply가 멈춤. 자동 되돌리기 없음 | [06](lessons/06-delivery-recovery.md) |
| `force-unlock` | — | 남은 잠금 해제. 실제로 작업 중인 사람이 있으면 state가 망가짐 | [06](lessons/06-delivery-recovery.md) |
| state 수술 | `mv`/`rm` | 실제 자원은 그대로 두고 장부(state)의 주소만 바꾸거나 지움 | [06](lessons/06-delivery-recovery.md) |
| `-replace` | — | 설정 변화가 없어도 특정 리소스를 지우고 새로 만들도록 계획 | [06](lessons/06-delivery-recovery.md) |

## 07. Terraform 내부 구조 딥다이브 — 명령 한 번이 소스 코드 어디를 지나가나, 그리고 2주 캡스톤

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 코어 | core | `terraform` 바이너리 본체. 설정·state·그래프·계획을 다룸. 실제 API 호출은 안 함 | [07](lessons/07-research-capstone.md) |
| graph builder | — | 설정·state를 보고 노드(리소스·변수·provider)와 순서(edge)를 만든다 | [07](lessons/07-research-capstone.md) |
| transformer | — | 그래프에 노드·edge를 하나씩 추가하는 작은 단계. 수십 개가 순서대로 실행 | [07](lessons/07-research-capstone.md) |
| walk | — | 그래프를 따라 노드를 실행. 서로 의존이 없으면 동시에(기본 10개) | [07](lessons/07-research-capstone.md) |
| walkValidate / walkPlan / walkApply | — | 같은 설정으로 목적별 그래프를 따로 만들어 걷는다 | [07](lessons/07-research-capstone.md) |
| state manager (statemgr) | — | state를 읽고, 잠그고, 쓰는 부분. local은 파일 + OS 파일 잠금 | [07](lessons/07-research-capstone.md) |
| planfile | — | plan 결과 + 그 시점의 state·설정 사본을 담은 zip 파일 | [07](lessons/07-research-capstone.md) |
| tfplugin5/6 | — | Core와 provider 사이 gRPC 프로토콜 정의(.proto) | [07](lessons/07-research-capstone.md) |
