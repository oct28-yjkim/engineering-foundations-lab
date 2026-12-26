# 05. 테스트·조건·drift 딥다이브 — 적용 전에 틀린 것을 잡고, 적용 후에 달라진 것을 찾는다

[← 이전 강의](04-modules-lifecycle.md) · [학습 순서·지원 범위](../learning-path.md) · [다음 강의 →](06-delivery-recovery.md)

[과정](../curriculum.md) · [평가](../assessment.md) · [공식: Tests](https://developer.hashicorp.com/terraform/language/tests)

잘못된 값을 배포 전에 찾을 때와 배포 뒤 누군가 설정을 직접 바꿨는지 확인할 때는 검사 방법이 다릅니다. 변수와 자원의 조건을 정의해 `terraform test`로 검증하고, 실제 자원과 저장된 상태의 차이는 `plan -refresh-only`로 확인합니다.

이 강의를 마치면:

- 네 가지 검사 장치가 언제 실행되고, 실패하면 plan을 멈추는지 경고만 하는지 구별합니다.
- `.tftest.hcl` 파일에 `run`·`assert`·`expect_failures`·`override_resource`·`mock_provider`를 써서 테스트를 직접 만듭니다.
- 다른 state가 바뀐 상황을 재현해 `plan -refresh-only`와 일반 `plan`의 차이를 실제 출력으로 확인합니다.

<a id="tf09"></a>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| variable validation | 접수 창구의 서류 검사 | 변수 값이 규칙에 맞는지 plan 시작 시 검사. 틀리면 plan 오류 |
| precondition | 공사 전 체크리스트 | 리소스를 계획하기 **전에** 지켜야 할 조건. 틀리면 plan 오류 |
| postcondition | 준공 검사 | 리소스 결과(`self`)가 나온 **뒤에** 확인. 값이 apply 후에야 정해지면 apply 중에 검사 |
| check 블록 | 화재 감지기 | 매 plan/apply 끝에 점검하고, 틀려도 **경고만** 출력(작업은 계속) |
| `terraform test` | 리허설 | `.tftest.hcl`의 `run` 블록에 따라 plan이나 apply를 실행하고 `assert`로 결과를 검증합니다. |
| `expect_failures` | "여기서 넘어져야 정상" | 일부러 틀린 입력을 넣고, 지정한 검사가 실패하면 테스트 통과 |
| `override_resource` / `mock_provider` | 소품 / 대역 배우 | 실제 provider 대신 정해 둔 값(또는 가짜 값)을 돌려줌 |
| drift | 몰래 바뀐 가구 배치 | 누군가 콘솔에서 직접 수정하는 등 실제 자원의 상태가 state에 저장된 내용과 달라진 상태입니다. |
| `-refresh-only` | 재고 조사만 하기 | 자원은 그대로 두고 실제 상태를 다시 읽어 state에 반영할 변경만 계획합니다. |

## 2. 구조

**그림 5-1. 논리 구조: 검사 장치가 끼어드는 위치**

```mermaid
flowchart LR
    V["variable validation"] --> PRE["precondition"]
    PRE --> PLAN["리소스 계획"]
    PLAN --> POST["postcondition"]
    POST --> CHK["check 블록 - 경고만"]
    subgraph TEST["terraform test"]
      R1["run 1: plan"] --> R2["run 2: apply"] --> R3["run 3: expect_failures"]
    end
    TEST -. 같은 검사를 시나리오로 반복 .-> V
    EXT[("외부 시스템 / 다른 state")] -- refresh로 다시 읽기 --> PLAN
```

**그림 5-2. 물리 구조: terraform test와 drift 확인이 만지는 곳**

```mermaid
flowchart TB
    subgraph PC["작업 PC"]
        subgraph DIR["작업 폴더"]
            TF[("*.tf")]
            TESTS[("tests/*.tftest.hcl")]
            ST[("terraform.tfstate<br/>실제 운영 장부")]
        end
        TEST["terraform test 프로세스<br/>run마다 임시 state(메모리)"]
        PLAN["terraform plan 프로세스<br/>drift 확인"]
        MOCK["mock_provider<br/>(같은 프로세스 안 가짜)"]
    end
    EXT[("실제 대상<br/>밖에서 바뀔 수 있음")]
    TEST -->|"읽기"| TESTS
    TEST -->|"읽기"| TF
    TEST -->|"API 대신 호출"| MOCK
    PLAN -->|"읽기"| ST
    PLAN -->|"refresh로 다시 읽기"| EXT
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class TEST,PLAN,MOCK proc
    class TF,TESTS,ST,EXT store
```

| 검사 장치 | 어디에 쓰나 | 실행 시점 | 실패하면 |
| --- | --- | --- | --- |
| `validation` | `variable` 블록 안 | plan 시작 | **오류**, plan 중단 |
| `precondition` | `lifecycle`, `output`, `data` 안 | 해당 객체를 계획할 때 | **오류** |
| `postcondition` | `lifecycle`, `data` 안 | 결과값이 정해진 뒤(plan 또는 apply) | **오류**. apply 중이면 이미 만든 객체는 state에 남음 |
| `check` | 모듈 최상위 | 매 plan/apply의 마지막 | **경고**만, exit 코드는 그대로 |
| `terraform test` | `tests/*.tftest.hcl` | 사람이 실행할 때 | 테스트 실패(exit 1) |

## 3. 동작 흐름: `terraform test` 한 번이 하는 일

**그림 5-3. 동작 흐름: `terraform test` 한 번이 하는 일**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant T as terraform test
    participant C as Terraform Core
    participant P as provider (또는 mock)
    participant S as 테스트 전용 state (메모리)
    U->>T: terraform test
    T->>T: tests/*.tftest.hcl 읽기, run 순서 결정
    loop run 블록마다
        T->>C: command = plan 또는 apply (variables 덮어쓰기)
        C->>P: 계획/적용 요청 (override면 provider 대신 정해진 값)
        P-->>C: 결과
        C->>S: apply면 테스트 state에 기록
        T->>T: assert 채점, expect_failures 확인
    end
    T->>C: 만든 순서의 반대로 destroy (teardown)
    T-->>U: N passed, M failed
```

- **테스트 state는 실제 state와 따로입니다.** 작업 폴더의 `terraform.tfstate`를 건드리지 않습니다. 대신 `command = apply`인 run은 provider를 진짜로 호출하므로, 클라우드 provider를 쓰는 모듈이면 실제 자원이 생겼다가 지워집니다.
- **run은 앞 run의 결과를 이어받습니다.** 두 번째 run에서 `run.initial_contract.unit_id`처럼 앞 결과를 비교할 수 있습니다.
- **`expect_failures`는 "어디서" 실패해야 하는지까지 지정**합니다. 다른 곳에서 실패하면 테스트도 실패입니다.

## 4. 기능 한눈에

| 기능 | 명령·문법 예 |
| --- | --- |
| 전체 테스트 | `terraform test` |
| 파일 하나만 | `terraform test -filter=tests/guard.tftest.hcl` |
| 결과 상세 출력 | `terraform test -verbose` |
| 시나리오 | `run "이름" { command = plan  variables { ... }  assert { ... } }` |
| 일부러 실패 | `expect_failures = [var.replicas]`, `[terraform_data.app]`, `[check.small_cluster]` |
| 리소스 값 고정 | `override_resource { target = terraform_data.app  values = { id = "fake" } }` |
| provider 통째로 가짜 | `mock_provider "terraform" {}` (파일 최상위) |
| drift 확인 | `terraform plan -refresh-only` |
| drift를 state에 반영 | `terraform apply -refresh-only` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　조건을 벗어난 값 → 테스트 실패와 실제 상태의 차이

1. **Skydive에 요청** “이 실습에서 ‘조건을 벗어난 값’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 디렉터리와 상태 파일 위치를 확인하고 첫 명령 묶음을 실행하세요. 변경 대상과 범위를 설명한 뒤 다음 단계로 가세요. 첫 실습은 ‘LAB 5-1. 제공 테스트 실행하기’입니다.
3. **결과 확인** **테스트 실패와 실제 상태의 차이**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** env=prod, replicas=2로 plan하면 오류, replicas=9로 plan하면 경고만 납니다. 두 검사의 차이는 무엇이고 CI에서는 각각 어떻게 잡아야 할까요?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[환경 준비](../../shared/environment.md)의 "새 실습 사본 만들기"를 마친 bash 터미널에서 진행합니다. `$IAC_RUN`, `$TERRAFORM`이 설정되어 있어야 합니다. 모든 LAB은 내장 provider(`terraform_data`, `terraform_remote_state`)만 써서 인터넷 다운로드가 없습니다.

### LAB 5-1. 제공 테스트 실행하기

```bash
cd "$IAC_RUN/provisioning/terraform/labs/local"
"$TERRAFORM" init -input=false -no-color >/dev/null
"$TERRAFORM" test -no-color; echo "exit=$?"
```

예상 출력(실측):

<!-- lab: expect -->
```text
tests/contract.tftest.hcl... in progress
  run "initial_contract"... pass
  run "unchanged_contract"... pass
  run "reject_invalid_name"... pass
tests/contract.tftest.hcl... tearing down
tests/contract.tftest.hcl... pass

Success! 3 passed, 0 failed.
exit=0
```

[contract.tftest.hcl](../labs/local/tests/contract.tftest.hcl)을 열어 세 run이 각각 apply 결과 확인, 변경 없는 plan에서 ID 유지, 잘못된 이름 거부(`expect_failures = [var.unit_name]`)임을 확인합니다. `-verbose`를 붙이면 run마다 만든 리소스 내용이 출력됩니다.

### LAB 5-2. 네 가지 검사 장치를 한 파일에

```bash
mkdir -p "$IAC_RUN/tf-lab/guard/tests" && cd "$IAC_RUN/tf-lab/guard"
cat > main.tf <<'EOF'
variable "replicas" {
  type    = number
  default = 2
  validation {
    condition     = var.replicas >= 1
    error_message = "replicas는 1 이상이어야 합니다."
  }
}

variable "env" {
  type    = string
  default = "dev"
}

resource "terraform_data" "app" {
  input = {
    env      = var.env
    replicas = var.replicas
  }

  lifecycle {
    precondition {
      condition     = var.env != "prod" || var.replicas >= 3
      error_message = "prod는 replicas 3 이상이 필요합니다."
    }
    postcondition {
      condition     = self.output.replicas == var.replicas
      error_message = "적용 결과의 replicas가 입력과 다릅니다."
    }
  }
}

check "small_cluster" {
  assert {
    condition     = var.replicas <= 5
    error_message = "replicas가 5를 넘습니다. 비용을 확인하세요."
  }
}

output "app_id" {
  value = terraform_data.app.id
}
EOF
"$TERRAFORM" init -input=false -no-color >/dev/null

"$TERRAFORM" plan -no-color -var=replicas=0 2>&1 | grep -A1 '^Error'
"$TERRAFORM" plan -no-color -var=env=prod -detailed-exitcode >/dev/null 2>&1; echo "prod/2 exit=$?"
"$TERRAFORM" plan -no-color -var=replicas=9 -detailed-exitcode > p9.txt 2>&1; echo "replicas=9 exit=$?"
grep -E 'Plan:|Warning' p9.txt
```

예상 출력(실측):

<!-- lab: expect -->
```text
Error: Invalid value for variable

prod/2 exit=1
replicas=9 exit=2
Plan: 1 to add, 0 to change, 0 to destroy.
Warning: Check block assertion failed
```

`replicas=0`은 validation, `env=prod`+2는 precondition에서 **오류(exit 1)** 로 멈춥니다. `replicas=9`는 check 블록 위반이지만 **경고만** 나오고 계획은 정상(exit 2, 변경 있음)입니다. CI에서 exit 코드만 보면 check 경고를 놓친다는 뜻입니다.

### LAB 5-3. 테스트 파일 만들기

```bash
cat > tests/guard.tftest.hcl <<'EOF'
run "dev_default" {
  command = plan
  assert {
    condition     = terraform_data.app.input.replicas == 2
    error_message = "기본 replicas는 2여야 합니다."
  }
}

run "prod_needs_three" {
  command = plan
  variables {
    env      = "prod"
    replicas = 2
  }
  expect_failures = [terraform_data.app]
}

run "zero_rejected" {
  command = plan
  variables {
    replicas = 0
  }
  expect_failures = [var.replicas]
}

run "big_cluster_warns" {
  command = plan
  variables {
    replicas = 9
  }
  expect_failures = [check.small_cluster]
}
EOF
"$TERRAFORM" test -no-color; echo "exit=$?"
```

예상 출력(실측):

<!-- lab: expect -->
```text
tests/guard.tftest.hcl... in progress
  run "dev_default"... pass
  run "prod_needs_three"... pass
  run "zero_rejected"... pass
  run "big_cluster_warns"... pass
tests/guard.tftest.hcl... tearing down
tests/guard.tftest.hcl... pass

Success! 4 passed, 0 failed.
exit=0
```

precondition 실패는 리소스 주소(`terraform_data.app`), validation 실패는 변수(`var.replicas`), check 경고는 `check.small_cluster`로 지정합니다. 시험 삼아 `prod_needs_three`의 replicas를 3으로 바꾸고 다시 실행하면 "기대한 실패가 일어나지 않았다"며 테스트가 실패합니다.

### LAB 5-4. override와 mock — 가짜 값이 어디까지 대신하나

```bash
cat >> tests/guard.tftest.hcl <<'EOF'

run "apply_with_fake_id" {
  command = apply
  override_resource {
    target = terraform_data.app
    values = {
      id = "fake-id-0001"
    }
  }
  assert {
    condition     = output.app_id == "fake-id-0001"
    error_message = "override 값이 적용되지 않았습니다."
  }
}
EOF
"$TERRAFORM" test -no-color 2>&1 | sed -n '/apply_with_fake_id/,/self.output is null/p'
```

예상 출력(실측):

<!-- lab: expect -->
```text
  run "apply_with_fake_id"... fail

Error: Attempt to get attribute from null value

  on main.tf line 27, in resource "terraform_data" "app":
  27:       condition     = self.output.replicas == var.replicas
    ├────────────────
    │ self.output is null
```

**override는 provider가 계산하는 값 전부를 대신합니다.** `id`만 적으면 나머지 계산 값(`output`)은 null이 되어 postcondition이 깨집니다. postcondition이 쓰는 값까지 함께 지정하면 통과합니다.

```bash
sed -i 's/      id = "fake-id-0001"/      id     = "fake-id-0001"\n      output = { env = "dev", replicas = 2 }/' tests/guard.tftest.hcl
"$TERRAFORM" test -no-color | tail -1
```

예상: `Success! 5 passed, 0 failed.`

`mock_provider "terraform" {}`를 테스트 파일 맨 위에 두면 내장 provider 전체가 가짜로 바뀝니다. 이때도 `output` 같은 계산 값은 의미 있는 값이 아니어서 같은 postcondition 오류가 납니다. **mock은 "provider 없이 모듈 논리를 돌려 보는 도구"이고, provider의 실제 동작을 검증하지는 않습니다.** 클라우드 provider 모듈에서 비용 없이 테스트할 때 주로 씁니다([공식: mocking](https://developer.hashicorp.com/terraform/language/tests/mocking)).

<a id="tf10"></a>

### LAB 5-5. drift 재현 — 다른 state가 바뀌었을 때

실제 클라우드 없이 "바깥이 바뀐" 상황을 만들려고, 한 root(upstream)의 output을 다른 root(app)가 `terraform_remote_state`로 읽게 합니다. upstream을 바꾸면 app 입장에서는 외부 변경입니다.

```bash
mkdir -p "$IAC_RUN/tf-lab/drift/upstream" "$IAC_RUN/tf-lab/drift/app"
cd "$IAC_RUN/tf-lab/drift/upstream"
cat > main.tf <<'EOF'
variable "db_port" {
  type    = number
  default = 5432
}
output "db_port" {
  value = var.db_port
}
EOF
cd ../app
cat > main.tf <<'EOF'
data "terraform_remote_state" "upstream" {
  backend = "local"
  config = {
    path = "${path.module}/../upstream/terraform.tfstate"
  }
}

resource "terraform_data" "app_config" {
  input = {
    db_port = data.terraform_remote_state.upstream.outputs.db_port
  }
}

output "seen_port" {
  value = terraform_data.app_config.output.db_port
}
EOF
cd ../upstream && "$TERRAFORM" init -no-color >/dev/null && "$TERRAFORM" apply -auto-approve -no-color | tail -1
cd ../app && "$TERRAFORM" init -no-color >/dev/null && "$TERRAFORM" apply -auto-approve -no-color | tail -1
```

예상: `db_port = 5432`, `seen_port = 5432`. 이제 upstream만 바꿉니다.

```bash
cd ../upstream && "$TERRAFORM" apply -auto-approve -no-color -var=db_port=6432 | tail -1
cd ../app
"$TERRAFORM" plan -refresh-only -no-color -detailed-exitcode | grep -E 'No changes|Reading'; echo "refresh-only exit=${PIPESTATUS[0]}"
"$TERRAFORM" plan -no-color -detailed-exitcode | grep -E '~|Plan:'; echo "plan exit=${PIPESTATUS[0]}"
```

예상 출력(실측):

<!-- lab: expect -->
```text
db_port = 6432
data.terraform_remote_state.upstream: Reading...
No changes. Your infrastructure still matches the configuration.
refresh-only exit=2
  ~ update in-place
  ~ resource "terraform_data" "app_config" {
      ~ input  = {
          ~ db_port = 5432 -> 6432
      ~ output = {
Plan: 0 to add, 1 to change, 0 to destroy.
  ~ seen_port = 5432 -> (known after apply)
plan exit=2
```

읽는 법:

- **refresh-only**는 "다시 읽어 보니 data source 결과가 달라졌다(새로 저장할 읽기 결과가 있다)"만 알려 줍니다. 리소스는 바꾸지 않으므로 화면에는 No changes가 나오지만 exit은 2입니다.
- **일반 plan**은 새로 읽은 값(6432)을 설정에 대입해 `app_config`를 **update**하겠다고 제안합니다.
- `apply -refresh-only -auto-approve`는 state의 읽기 결과만 갱신하고 `seen_port`는 여전히 5432입니다. 일반 `apply`를 해야 6432가 됩니다. 실측으로 확인해 보세요.

```bash
"$TERRAFORM" apply -refresh-only -auto-approve -no-color >/dev/null; "$TERRAFORM" output seen_port
"$TERRAFORM" apply -auto-approve -no-color >/dev/null; "$TERRAFORM" output seen_port
"$TERRAFORM" plan -no-color -detailed-exitcode >/dev/null; echo "exit=$?"
```

예상: `5432` → `6432` → `exit=0`.

클라우드 provider에서는 콘솔에서 누군가 태그·포트를 바꾸면 refresh 단계의 `ReadResource`가 그 차이를 발견하고, plan 화면 위쪽에 "Objects have changed outside of Terraform"으로 표시합니다. 이 LAB의 `terraform_data`는 외부 객체가 없어 그런 표시가 나오지 않으므로 data source로 같은 흐름을 재현했습니다.

### 정리

```bash
rm -rf "$IAC_RUN/tf-lab/guard" "$IAC_RUN/tf-lab/drift"
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| check 블록은 경고만 함 | exit 코드가 0/2로 정상이라 CI가 그냥 통과 | CI에서 `Warning: Check block assertion failed`를 grep하거나 `show -json`의 `checks`를 검사 |
| apply 중 postcondition 실패 | 그 리소스는 **이미 만들어져 state에 남고**, 뒤따르는 리소스만 건너뜀 | 06강의 부분 실패 복구 절차로 이어서 처리 |
| `command = apply` 테스트는 진짜 호출 | 클라우드 provider면 실제 자원 생성·삭제와 비용 발생 | 격리된 테스트 계정, 또는 `mock_provider`/`override_resource` |
| teardown 실패 | 테스트 도중 생성된 자원이 남을 수 있음 | 실패 메시지의 남은 리소스 목록을 확인하고 수동 정리 |
| override·mock은 계산 값 전부를 대체 | 지정하지 않은 계산 속성은 null 또는 임의 값 | 조건식이 쓰는 속성을 모두 `values`에 지정 |
| 테스트 통과 ≠ 실제 API 통과 | 권한·quota·네트워크 오류는 mock에서 재현되지 않음 | 별도 통합 환경에서 실제 apply 확인 |
| refresh-only는 "읽기"만 함 | 설정과 다른 실제를 설정대로 되돌리지 않음 | 되돌리려면 일반 plan/apply, 받아들이려면 설정 수정 |
| `-refresh=false` | 외부 변경을 못 보고 오래된 state 기준으로 계획 | 대규모 state 속도 문제일 때만, 이유를 기록하고 사용 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `expect_failures`인데 테스트 실패 | 실패가 지정한 객체가 아닌 곳(다른 변수·리소스)에서 났는지, 또는 아예 실패가 안 났는지 |
| `self.output is null` (테스트에서만) | override/mock이 계산 값을 비웠는지. `values`에 해당 속성 추가 |
| check 경고가 매번 뜸 | 조건식이 apply 후에만 알 수 있는 값(unknown)을 쓰는지, 실제 위반인지 |
| refresh-only가 exit 2인데 화면은 No changes | data source 읽기 결과가 바뀐 것. `show -json`으로 저장된 plan의 `prior_state` 확인 |
| plan 위쪽에 "changed outside of Terraform" | 누가 콘솔·스크립트로 바꿨는지 확인 후, 받아들일지(설정 수정) 되돌릴지(apply) 결정 |
| 테스트가 다른 사람 PC에서만 실패 | Terraform 버전, `-var`/환경 변수(`TF_VAR_*`) 차이 |

## 8. 소스·공식 문서로 더 보기

- [Tests 개요](https://developer.hashicorp.com/terraform/language/tests), [test 명령](https://developer.hashicorp.com/terraform/cli/commands/test), [mocking](https://developer.hashicorp.com/terraform/language/tests/mocking)
- [조건 검사(validation·pre/postcondition·check)](https://developer.hashicorp.com/terraform/language/validate)
- [refresh-only 모드](https://developer.hashicorp.com/terraform/cli/commands/plan#planning-modes)
- 소스(v1.16.5): [internal/moduletest](https://github.com/hashicorp/terraform/tree/ef47237fd0e03d6e93bdc510b526287f06e94c03/internal/moduletest)(테스트 실행기), [eval_conditions.go](https://github.com/hashicorp/terraform/blob/ef47237fd0e03d6e93bdc510b526287f06e94c03/internal/terraform/eval_conditions.go)(조건 평가), [context_plan.go](https://github.com/hashicorp/terraform/blob/ef47237fd0e03d6e93bdc510b526287f06e94c03/internal/terraform/context_plan.go)의 `refreshOnlyPlan`

## 확인 문제

1. `env=prod, replicas=2`로 plan하면 오류, `replicas=9`로 plan하면 경고만 납니다. 두 검사의 차이는 무엇이고 CI에서는 각각 어떻게 잡아야 할까요?
2. `override_resource`에 `id`만 지정했더니 postcondition에서 실패했습니다. 왜일까요?
3. upstream의 포트가 바뀐 뒤 `apply -refresh-only`만 하면 `seen_port`는 몇이 될까요? 그 이유는?
4. `command = apply`인 테스트를 클라우드 모듈에 그대로 돌리면 무엇이 문제일까요?

<details><summary>답 보기</summary>

1. prod 조건은 precondition이라 계획 자체를 멈추는 **오류(exit 1)** 입니다. replicas 9는 check 블록이라 **경고**만 하고 exit 2(변경 있음)입니다. CI는 exit 1로 오류를 잡고, check 경고는 출력이나 plan JSON의 `checks`를 따로 검사해야 잡힙니다.
2. override는 provider가 계산하는 값을 통째로 대신합니다. 지정하지 않은 `output`이 null이 되어 `self.output.replicas`를 읽을 수 없었습니다.
3. 5432입니다. refresh-only는 data source를 다시 읽어 state에 저장할 뿐, 그 값을 쓰는 `terraform_data`의 input을 바꾸지 않습니다. 일반 apply를 해야 6432가 됩니다.
4. 테스트가 provider를 진짜 호출하므로 실제 자원이 생기고 비용·권한 문제가 생깁니다. teardown이 실패하면 자원이 남습니다. 격리 계정이나 mock을 씁니다.

</details>

---

[← 이전 강의](04-modules-lifecycle.md) · [학습 순서·지원 범위](../learning-path.md) · [다음 강의 →](06-delivery-recovery.md)
