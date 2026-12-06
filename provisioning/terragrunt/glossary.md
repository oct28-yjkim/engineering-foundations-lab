# Terragrunt 용어 사전

[코스 개요](README.md) · [학습 순서](learning-path.md)

강의 첫머리 "쉬운 말로 먼저" 표의 용어를 강의 순서로 모았습니다. 영문이 `—`인 칸은 원래 이름이 영문(제품·설정 이름)인 용어입니다.

## 01. unit·include·inputs 딥다이브 — 설정 파일 여러 개가 하나의 실행값이 되기까지

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| unit | — | `terragrunt.hcl`이 들어 있는 폴더 하나. Terraform root module 한 번 실행 + state 하나 | [01](lessons/01-evaluation-composition.md) |
| `terragrunt.hcl` | — | 어떤 모듈을(`terraform.source`), 어떤 값으로(`inputs`), 어디에 state를 둘지(`remote_state`) 적는 파일 | [01](lessons/01-evaluation-composition.md) |
| `root.hcl` | — | 여러 unit이 함께 쓰는 설정. 스스로는 실행되지 않고 `include`로 불려 들어감 | [01](lessons/01-evaluation-composition.md) |
| `include` | — | 부모 설정을 현재 unit 설정과 합침. 이름을 붙여 여러 개 둘 수 있음 | [01](lessons/01-evaluation-composition.md) |
| `expose = true` | — | 부모의 `locals`·`inputs`를 `include.<이름>.locals.x`로 읽을 수 있게 함 | [01](lessons/01-evaluation-composition.md) |
| `merge_strategy` | — | `shallow`(기본): 같은 키는 통째로 교체 / `deep`: map 안쪽까지 합침 / `no_merge` | [01](lessons/01-evaluation-composition.md) |
| `locals` | — | 이 파일 안에서만 쓰는 이름 붙은 값. Terraform에 전달되지 않음 | [01](lessons/01-evaluation-composition.md) |
| `inputs` | — | 실행 직전에 `TF_VAR_<이름>` 환경 변수로 바뀜 | [01](lessons/01-evaluation-composition.md) |
| `render` | — | include·함수·locals를 모두 계산한 최종 설정을 출력 | [01](lessons/01-evaluation-composition.md) |

## 02. dependency와 실행 큐 딥다이브 — unit 여러 개를 어떤 순서로 돌리나

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| `dependency "x"` | — | `config_path`의 unit에서 `terraform output -json`을 읽어 `dependency.x.outputs.*`로 제공. 실행 순서도 생김 | [02](lessons/02-dependency-queue.md) |
| `dependencies { paths = [...] }` | — | 값은 안 받고 **순서만** 정함 | [02](lessons/02-dependency-queue.md) |
| `mock_outputs` | — | 상대 unit이 아직 적용 전이라 output이 없을 때 쓸 가짜 값 | [02](lessons/02-dependency-queue.md) |
| `mock_outputs_allowed_terraform_commands` | — | 가짜 값을 쓸 수 있는 명령. 보통 `["validate", "plan"]`. apply에서는 진짜 값 필수 | [02](lessons/02-dependency-queue.md) |
| DAG | — | 순환 없는 의존 그래프. Terraform 리소스 그래프와 별개로 **unit 단위** | [02](lessons/02-dependency-queue.md) |
| 실행 큐 | run queue | `run --all`이 DAG를 보고 "앞 unit이 끝난 것"부터 꺼내 실행 | [02](lessons/02-dependency-queue.md) |
| `--parallelism N` | — | 동시에 실행할 unit 최대 개수 | [02](lessons/02-dependency-queue.md) |
| early exit | — | 의존하는 unit이 실패해서 실행하지 않고 끝난 상태 | [02](lessons/02-dependency-queue.md) |

## 03. cache와 backend 딥다이브 — Terraform은 사실 다른 폴더에서 실행된다

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| `terraform.source` | — | 모듈을 가져올 곳. 로컬 경로, Git URL(`git::https://...//modules/vpc?ref=v1.2.0`), 레지스트리 등 | [03](lessons/03-cache-backend.md) |
| `.terragrunt-cache` | — | unit 폴더 아래 생기는 임시 작업 폴더. 모듈 사본 + 생성 파일 + `.terraform` | [03](lessons/03-cache-backend.md) |
| 작업 폴더 | working dir | `.terragrunt-cache/<해시1>/<해시2>/`. Terraform이 여기서 실행됨 | [03](lessons/03-cache-backend.md) |
| `generate` 블록 | generate block | 작업 폴더에 임의의 `.tf` 파일을 만들어 넣음 (provider·버전 설정 등) | [03](lessons/03-cache-backend.md) |
| `remote_state` 블록 | remote_state block | backend 설정. `generate`를 쓰면 `backend.tf`를 만들어 넣음 | [03](lessons/03-cache-backend.md) |
| `if_exists` | — | `overwrite_terragrunt`(Terragrunt가 만든 파일만 덮어씀) / `overwrite` / `skip` / `error` | [03](lessons/03-cache-backend.md) |
| state | — | 관리 중인 리소스 목록. **backend가 가리키는 곳**에 저장 | [03](lessons/03-cache-backend.md) |
| provider cache | — | 여러 unit이 같은 provider 바이너리를 한 번만 받아 공유 (`--provider-cache`) | [03](lessons/03-cache-backend.md) |

## 04. stack과 실행 범위 딥다이브 — 찍어 내는 설계도, 좁게 쏘는 실행

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| `terragrunt.stack.hcl` | — | 어떤 unit 틀을 어느 경로에 어떤 값으로 만들지 적은 파일 | [04](lessons/04-stacks-blast-radius.md) |
| `unit` 블록 | unit block | `source`(unit 틀 폴더), `path`(생성 위치), `values`(넣을 값) | [04](lessons/04-stacks-blast-radius.md) |
| `stack` 블록 | stack block | 다른 `terragrunt.stack.hcl`을 통째로 불러옴. 환경(dev·prod) 단위로 쓰기 좋음 | [04](lessons/04-stacks-blast-radius.md) |
| `values` | — | 생성된 unit 폴더의 `terragrunt.values.hcl`에 기록, unit에서 `values.x`로 읽음 | [04](lessons/04-stacks-blast-radius.md) |
| `.terragrunt-stack/` | — | `stack generate`가 만드는 폴더. 사람이 고치지 않음 | [04](lessons/04-stacks-blast-radius.md) |
| `stack run` | — | 생성(자동) 후 그 아래 unit 전부에 `run --all` | [04](lessons/04-stacks-blast-radius.md) |
| `--filter` | — | 이름·경로·속성·의존 관계로 실행 대상을 고름 | [04](lessons/04-stacks-blast-radius.md) |
| blast radius | — | 명령 한 번, 변경 하나로 영향받는 unit·state·리소스 범위 | [04](lessons/04-stacks-blast-radius.md) |

## 05. Hook·run_cmd·errors 딥다이브 — 설정 파일이 명령을 실행하는 순간들

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| before_hook | — | 지정한 Terraform 명령(`plan`, `apply` 등) **직전**에 실행하는 셸 명령 | [05](lessons/05-effects-security.md) |
| after_hook | — | 명령 **직후** 실행. `run_on_error = true`면 실패해도 실행 | [05](lessons/05-effects-security.md) |
| error_hook | — | 명령이 실패하고 오류 메시지가 `on_errors` 정규식과 맞을 때만 실행 | [05](lessons/05-effects-security.md) |
| run_cmd | — | HCL을 **파싱하는 순간** 명령을 실행하고 stdout을 값으로 씀 | [05](lessons/05-effects-security.md) |
| errors.retry | — | 오류 메시지가 정규식과 맞으면 몇 번 더 시도 | [05](lessons/05-effects-security.md) |
| errors.ignore | — | 오류 메시지가 맞으면 **실패를 성공(exit 0)으로 바꿈** | [05](lessons/05-effects-security.md) |
| error-signals.json | — | ignore 블록의 `signals` 값을 파일로 남겨 CI가 읽게 함 | [05](lessons/05-effects-security.md) |
| iam_role | — | Terraform 실행 전에 AWS 역할(AssumeRole)로 전환 | [05](lessons/05-effects-security.md) |
| TF_VAR_ 환경 변수 | TF_VAR_ environment variables | Terragrunt가 `inputs`를 Terraform에 넘기는 통로 | [05](lessons/05-effects-security.md) |

## 06. 배포 흐름과 부분 실패 복구 딥다이브 — 여러 unit 중 하나가 깨졌을 때

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Run queue | — | `run --all`이 의존 관계(DAG)로 정한 unit 실행 순서 | [06](lessons/06-delivery-recovery.md) |
| Succeeded | — | 그 unit의 Terraform 명령이 끝까지 성공 | [06](lessons/06-delivery-recovery.md) |
| Failed | — | 그 unit의 명령이 실패 | [06](lessons/06-delivery-recovery.md) |
| 합계 exit code | aggregated exit code | unit별 exit code를 하나로 합친 값. 하나라도 1이면 1 | [06](lessons/06-delivery-recovery.md) |
| `--report-file` | — | unit별 결과·이유·시간을 JSON/CSV로 저장 | [06](lessons/06-delivery-recovery.md) |
| `--out-dir` | — | unit별 saved plan을 `<폴더>/<unit>/tfplan.tfplan`으로 저장하고 apply 때 다시 사용 | [06](lessons/06-delivery-recovery.md) |

## 07. Terragrunt 내부 구조 딥다이브 — 소스와 debug 로그로 실행 경로 따라가기, 그리고 미니 캡스톤

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 파싱 | parse | `terragrunt.hcl`과 include한 파일을 읽어 값을 계산 | [07](lessons/07-research-capstone.md) |
| 부분 파싱 | partial parse | DAG를 만들 때 `dependency`·`include` 같은 일부 블록만 먼저 읽음 | [07](lessons/07-research-capstone.md) |
| discovery | — | 폴더를 돌며 unit을 찾고 의존 관계를 모음 | [07](lessons/07-research-capstone.md) |
| queue | — | 의존 순서대로 실행 순번과 상태를 관리 | [07](lessons/07-research-capstone.md) |
| 캐시 폴더 | .terragrunt-cache | `.terragrunt-cache/<해시>/<해시>`. 모듈 복사 + `backend.tf` 생성 후 Terraform 실행 | [07](lessons/07-research-capstone.md) |
| dependency output | — | 앞 unit에서 `terraform output -json`을 실행해 읽은 값 | [07](lessons/07-research-capstone.md) |
| 디버그 로그 | debug log | `--log-level debug`. 실행한 명령·생성한 파일·읽은 output이 줄마다 찍힘 | [07](lessons/07-research-capstone.md) |
| 커밋 고정 | commit pinning | "v1.1.6"이라는 태그 대신 커밋 해시로 읽은 소스를 특정 | [07](lessons/07-research-capstone.md) |
