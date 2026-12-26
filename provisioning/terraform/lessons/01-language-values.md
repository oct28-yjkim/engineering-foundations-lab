# 01. HCL과 값 딥다이브 — 변수·타입·unknown, 그리고 init→plan→apply

[학습 순서·지원 범위](../learning-path.md) · [다음: 02 그래프와 provider →](02-graph-provider.md)

서버를 한 대 만드는 명령을 두 번 실행하면 서버가 몇 대 생길까요? 작업 중에 터미널이 끊겨서 첫 요청이 성공했는지 모르겠다면, 같은 명령을 다시 치기가 망설여집니다.

Terraform에서는 먼저 원하는 상태를 코드에 적고, 지금 상태에서 거기까지 가려면 어떤 변경이 필요한지 물어봅니다. 이때 나온 계획이 `plan`이고, 계획대로 실행하는 과정이 `apply`입니다.

첫 연습에서는 클라우드 요금이 들지 않도록 `terraform_data`라는 내장 자원을 사용합니다. 적용 전에는 아직 정해지지 않았던 자원 번호가 적용 후에 생깁니다. 이제 코드를 그대로 두고 계획을 다시 만들면 어떻게 될까요? 두 번째 계획에 새로 만들 일이 남아 있는지 확인해 봅시다.

[과정](../curriculum.md) · [로컬 실습](../labs/README.md) · [환경 준비](../../shared/environment.md)

이 강의를 마치면:

- 블록 종류(`terraform`, `variable`, `locals`, `resource`, `output`)가 각각 무슨 일을 하는지 설명합니다.
- 타입, `null`, unknown(`known after apply`)을 구별하고 plan 화면과 JSON에서 찾아냅니다.
- `init → validate → plan → apply`가 각각 무엇을 읽고 무엇을 바꾸는지 직접 확인합니다.

<a id="tf01"></a>
## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Configuration (`.tf` 파일) | 주문서 | 자원이 최종적으로 어떤 상태여야 하는지 적은 파일입니다. 실행 폴더의 `.tf` 파일 전체가 루트 모듈입니다. |
| Resource | 주문 항목 한 줄 | Terraform이 만들고 고치고 지우는 대상. 주소는 `타입.이름` (예: `terraform_data.app`) |
| Variable | 주문서의 빈칸 | 실행할 때 채우는 입력값. `-var`, `*.tfvars`, `TF_VAR_이름` 환경 변수로 넣음 |
| Local | 메모 계산 | 코드 안에서 여러 번 쓰는 중간 계산값. 밖에서 바꿀 수 없음 |
| Output | 영수증 | 실행 후 밖으로 보여 주는 값. 다른 코드나 사람이 읽음 |
| State (`terraform.tfstate`) | 장부 | "코드의 이 주소 = 실제 이 객체(ID)"를 적어 둔 JSON 파일 |
| Plan | 견적서 | 코드와 현재 상태를 비교해 생성(+), 수정(~), 교체(-/+), 삭제(-)할 자원을 표시한 계획입니다. |
| Unknown (`known after apply`) | "도착해 봐야 앎" | 자원을 만든 뒤에야 알 수 있는 ID처럼 계획 시점에 아직 결정되지 않은 값입니다. |
| `null` | 빈칸 그대로 | "값을 주지 않음". 빈 문자열 `""`이나 빈 목록 `[]`과 다름 |

## 2. 구조

**그림 1-1. 논리 구조: 블록 사이의 값 흐름**

```mermaid
flowchart LR
    subgraph 입력
        V["variable<br/>-var · tfvars · TF_VAR_"]
    end
    subgraph 코드["주문서 (.tf)"]
        L["locals<br/>중간 계산"]
        R["resource<br/>관리 대상"]
        O["output<br/>영수증"]
    end
    S[("state<br/>장부")]
    P["provider<br/>실제 API 담당"]
    V --> L --> R --> O
    R <-->|읽기·쓰기| S
    R -->|생성·수정 요청| P
```

**그림 1-2. 물리 구조: 작업 PC에서 실행되는 것과 저장되는 것**

```mermaid
flowchart TB
    USER["사용자 셸"]
    subgraph PC["작업 PC (LAB 컨테이너·VM)"]
        subgraph DIR["작업 폴더 = root module"]
            TF[("*.tf · *.tfvars<br/>주문서")]
            DOT[(".terraform/<br/>provider 실행 파일")]
            LOCK[(".terraform.lock.hcl")]
            ST[("terraform.tfstate<br/>장부")]
        end
        CLI["terraform 프로세스"]
        PROV["provider 프로세스<br/>(자식 프로세스)"]
    end
    API["실제 대상 API<br/>클라우드·로컬 파일 등"]
    USER -->|"명령 실행"| CLI
    CLI -->|"읽기"| TF
    CLI -->|"init 때 설치"| DOT
    CLI -->|"init 때 기록"| LOCK
    CLI -->|"plan 읽기 · apply 쓰기"| ST
    CLI -->|"실행 후 gRPC 호출"| PROV
    PROV -->|"생성·조회·삭제"| API
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class CLI,PROV proc
    class TF,DOT,LOCK,ST store
    class USER,API ext
```

| 블록 | 하는 일 | 예 |
| --- | --- | --- |
| `terraform {}` | Terraform 버전, provider, backend 설정 | `required_version = ">= 1.6"` |
| `variable "x" {}` | 입력 선언. 타입·기본값·검증 규칙 | `type = number`, `default = 2`, `validation {}` |
| `locals {}` | 코드 안 계산 | `full_name = "${var.app_name}-${terraform.workspace}"` |
| `resource "타입" "이름" {}` | 관리 대상 선언 | `resource "terraform_data" "app"` |
| `output "x" {}` | 결과 공개 | `value = terraform_data.app.id` |

자주 쓰는 타입:

| 타입 | 예 | 기억할 점 |
| --- | --- | --- |
| `string`, `number`, `bool` | `"web"`, `2`, `true` | `"3"`은 `number` 자리에서 3으로 자동 변환됨. `"abc"`는 오류 |
| `list(T)` | `["web", "api"]` | 순서 있음. 위치(0, 1, …)로 꺼냄 |
| `set(T)` | `toset(["web", "api"])` | 순서 없음, 중복 없음. `for_each`에 자주 씀 |
| `map(T)` | `{ team = "platform" }` | 키 → 값. 모든 값이 같은 타입 |
| `object({...})` | `{ name = string, replicas = number }` | 키마다 타입이 다를 수 있음 |

[타입 공식 문서](https://developer.hashicorp.com/terraform/language/expressions/types) · [참조 표현식](https://developer.hashicorp.com/terraform/language/expressions/references)

## 3. 동작 흐름: init → validate → plan → apply

**그림 1-3a. 동작 흐름: 초기화와 설정 검사**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant T as terraform CLI
    participant D as .terraform/ 폴더
    U->>T: terraform init
    T->>D: provider·module 설치, backend 준비
    U->>T: terraform validate
    T->>T: 문법·타입·참조 검사 (state·API 안 봄)
```

설정 검사를 통과하면 현재 상태를 읽어 변경할 항목을 계산합니다.

**그림 1-3b. 동작 흐름: 현재 상태와 원하는 상태 비교**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant T as terraform CLI
    participant S as state 파일
    participant P as provider
    U->>T: terraform plan -out=v1.tfplan
    T->>S: 현재 장부 읽기 (+ lock)
    T->>P: 실제 상태 새로 읽기(refresh), 변경안 계산
    T-->>U: + 생성 / ~ 수정 / -/+ 교체 / - 삭제
```

계획에 표시된 변경은 적용 단계에서 실제 리소스에 반영됩니다.

**그림 1-3c. 동작 흐름: 변경 적용과 상태 저장**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant T as terraform CLI
    participant S as state 파일
    participant P as provider
    U->>T: terraform apply v1.tfplan
    T->>P: 순서대로 생성·수정·삭제
    P-->>T: 새 ID 등 결과값 (unknown이 known으로)
    T->>S: 장부 갱신
    T-->>U: Outputs
```

- **validate는 실제 시스템을 보지 않습니다.** 문법과 타입이 맞는지만 봅니다. 권한, 할당량, API 오류는 plan·apply에서 드러납니다. [validate](https://developer.hashicorp.com/terraform/cli/commands/validate)
- **plan은 계산만 하고 장부를 바꾸지 않습니다.** `-out`으로 저장한 plan을 apply하면 확인 질문 없이 그대로 실행합니다. [plan](https://developer.hashicorp.com/terraform/cli/commands/plan)
- **unknown은 apply 중에 채워집니다.** 그래서 plan에서 `(known after apply)`였던 값이 apply 출력의 `id=...`로 바뀝니다.

<a id="tf02"></a>
## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 폴더 준비 | `terraform init` |
| 문법·타입 검사 | `terraform validate` |
| 코드 정렬 | `terraform fmt -check -diff` |
| 표현식 실험 | `echo 'type(var.tags)' \| terraform console` |
| 견적 만들기·저장 | `terraform plan -out=v1.tfplan` |
| 변경 있음/없음을 종료 코드로 | `terraform plan -detailed-exitcode` (0 없음, 1 오류, 2 있음) |
| 견적 JSON | `terraform show -json v1.tfplan \| jq .` |
| 실행 | `terraform apply v1.tfplan` |
| 결과값 | `terraform output -json`, `terraform output -raw app_id` |
| 입력 넣기 | `-var=replicas=3`, `terraform.tfvars`, `TF_VAR_replicas=3` |

입력 우선순위(뒤가 이김): 기본값 → `TF_VAR_` 환경 변수 → `terraform.tfvars` → `*.auto.tfvars` → `-var`/`-var-file`. [변수 공식 문서](https://developer.hashicorp.com/terraform/language/values/variables)

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　입력 변수와 타입 → 검증 결과와 계획에서 아직 모르는 값

1. **Skydive에 요청** “이 실습에서 ‘입력 변수와 타입’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 디렉터리와 상태 파일 위치를 확인하고 첫 명령 묶음을 실행하세요. 변경 대상과 범위를 설명한 뒤 다음 단계로 가세요. 첫 실습은 ‘LAB 1-1. 첫 주문서 만들기’입니다.
3. **결과 확인** **검증 결과와 계획에서 아직 모르는 값**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** terraform validate가 성공했는데 apply에서 권한 오류가 났습니다. 이상한 일인가요?

실행기 계획 · 출력 대조 7 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[환경 준비](../../shared/environment.md)의 "새 실습 사본 만들기"를 마친 bash 터미널에서 진행합니다(`$IAC_RUN`, `$TERRAFORM` 사용). built-in `terraform_data`만 쓰므로 인터넷·클라우드 계정이 필요 없습니다.

### LAB 1-1. 첫 주문서 만들기

```bash
mkdir -p "$IAC_RUN/tf-lab/values" && cd "$IAC_RUN/tf-lab/values"
cat > main.tf <<'EOF'
terraform {
  required_version = ">= 1.6"
}

variable "app_name" {
  type    = string
  default = "demo"
}

variable "replicas" {
  type    = number
  default = 2
}

variable "tags" {
  type    = map(string)
  default = { team = "platform" }
}

variable "owner" {
  type    = string
  default = null
}

locals {
  full_name = "${var.app_name}-${terraform.workspace}"
  owner     = coalesce(var.owner, "nobody")
}

resource "terraform_data" "app" {
  input = {
    name     = local.full_name
    replicas = var.replicas
    owner    = local.owner
  }
}

output "app_id" {
  value = terraform_data.app.id
}

output "summary" {
  value = "${local.full_name} x${var.replicas} (owner=${local.owner})"
}
EOF
"$TERRAFORM" init -input=false -no-color
"$TERRAFORM" validate -no-color
ls -a
```

예상 출력(요약):

<!-- lab: expect -->
```text
Initializing the backend...

Initializing provider plugins...
- terraform.io/builtin/terraform is built in to Terraform

Terraform has been successfully initialized!

You may now begin working with Terraform. Try running "terraform plan" to see
any changes that are required for your infrastructure. All Terraform commands
should now work.

If you ever set or change modules or backend configuration for Terraform,
rerun this command to reinitialize your working directory. If you forget, other
commands will detect it and remind you to do so if necessary.
Success! The configuration is valid.

.
..
main.tf
```

built-in provider만 쓰므로 `.terraform.lock.hcl`도, 다운로드도 없습니다. 외부 provider를 쓰면 여기서 설치와 잠금 파일이 생깁니다(02강).

### LAB 1-2. console로 값과 타입 실험

```bash
echo 'var.tags'            | "$TERRAFORM" console
echo 'type(var.tags)'      | "$TERRAFORM" console
echo 'local.full_name'     | "$TERRAFORM" console
echo 'var.owner == null'   | "$TERRAFORM" console
echo 'tonumber("3") + 1'   | "$TERRAFORM" console
echo 'coalesce("", "x")'   | "$TERRAFORM" console
echo 'terraform_data.app.id' | "$TERRAFORM" console
echo 'tonumber("abc")'     | "$TERRAFORM" console -no-color 2>&1 | grep -E 'Error|Invalid value'
```

예상 출력:

<!-- lab: expect -->
```text
tomap({
  "team" = "platform"
})
map(string)
"demo-default"
true
4
"x"
(known after apply)
Error: Invalid function argument
Invalid value for "v" parameter: cannot convert "abc" to number; given string
```

- `demo-default`의 `default`는 현재 workspace 이름입니다(03강 workspace 실습과 연결).
- `coalesce`는 `null`뿐 아니라 **빈 문자열도 건너뜁니다**. "빈칸"과 "빈 문자열"을 같게 취급하고 싶을 때만 씁니다.
- 아직 만들지 않은 resource의 ID는 `(known after apply)`, 즉 unknown입니다.

### LAB 1-3. plan을 저장하고 JSON에서 unknown 찾기

```bash
"$TERRAFORM" plan -input=false -no-color -out=v1.tfplan
"$TERRAFORM" show -json v1.tfplan | jq '.resource_changes[] | {address, actions: .change.actions, after: .change.after, after_unknown: .change.after_unknown}'
```

예상 출력(요약):

<!-- lab: expect -->
```text
Terraform used the selected providers to generate the following execution
plan. Resource actions are indicated with the following symbols:
  + create

Terraform will perform the following actions:

  # terraform_data.app will be created
  + resource "terraform_data" "app" {
      + id     = (known after apply)
      + input  = {
          + name     = "demo-default"
          + owner    = "nobody"
          + replicas = 2
        }
      + output = (known after apply)
    }

Plan: 1 to add, 0 to change, 0 to destroy.

Changes to Outputs:
  + app_id  = (known after apply)
  + summary = "demo-default x2 (owner=nobody)"

─────────────────────────────────────────────────────────────────────────────

Saved the plan to: v1.tfplan

To perform exactly these actions, run the following command to apply:
    terraform apply "v1.tfplan"
{
  "address": "terraform_data.app",
  "actions": [
    "create"
  ],
  "after": {
    "input": {
      "name": "demo-default",
      "owner": "nobody",
      "replicas": 2
    },
    "store": null,
    "triggers_replace": null
  },
  "after_unknown": {
    "id": true,
    "input": {},
    "output": true
  }
}
```

`after`에 없는 값이라도 `after_unknown`에서 `true`면 "아직 모름"입니다. 자동 검사 스크립트는 `after`만 보고 판단하면 안 됩니다.

### LAB 1-4. 적용하고 다시 plan하기

```bash
"$TERRAFORM" apply -input=false -no-color v1.tfplan
"$TERRAFORM" output -json | jq .
"$TERRAFORM" plan -input=false -no-color -detailed-exitcode > /dev/null; echo "exit=$?"
```

예상 출력(ID는 실행마다 다름):

<!-- lab: expect -->
```text
terraform_data.app: Creating...
terraform_data.app: Creation complete after 0s [id=4d41ad3e-11d4-3b8f-d002-bb970a1b1926]

Apply complete! Resources: 1 added, 0 changed, 0 destroyed.

Outputs:

app_id = "4d41ad3e-11d4-3b8f-d002-bb970a1b1926"
summary = "demo-default x2 (owner=nobody)"
{
  "app_id": {
    "sensitive": false,
    "type": "string",
    "value": "4d41ad3e-11d4-3b8f-d002-bb970a1b1926"
  },
  "summary": {
    "sensitive": false,
    "type": "string",
    "value": "demo-default x2 (owner=nobody)"
  }
}
exit=0
```

같은 코드·같은 입력으로 다시 plan하면 exit 0(변경 없음)입니다.

### LAB 1-5. 입력을 바꾸는 세 가지 방법과 우선순위

```bash
"$TERRAFORM" plan -input=false -no-color -detailed-exitcode -var=replicas=3 > /dev/null; echo "exit=$?"
echo 'replicas = 5' > terraform.tfvars
"$TERRAFORM" plan -input=false -no-color | grep '~ replicas'
TF_VAR_replicas=7 "$TERRAFORM" plan -input=false -no-color | grep '~ replicas'
"$TERRAFORM" plan -input=false -no-color -var=replicas=9 | grep '~ replicas'
rm terraform.tfvars
"$TERRAFORM" plan -input=false -no-color -var=replicas=many 2>&1 | grep -A1 'Unsuitable'
```

예상 출력:

<!-- lab: expect -->
```text
exit=2
          ~ replicas = 2 -> 5
          ~ replicas = 2 -> 5
          ~ replicas = 2 -> 9
Unsuitable value for var.replicas set using -var="replicas=...": a number is
required.
```

`TF_VAR_replicas=7`이 무시되고 5가 나온 이유: `terraform.tfvars`가 환경 변수보다 우선합니다. `-var`가 가장 셉니다.

### LAB 1-6. unknown으로 `for_each` 키를 만들면

```bash
mkdir -p "$IAC_RUN/tf-lab/unknown" && cd "$IAC_RUN/tf-lab/unknown"
cat > main.tf <<'EOF'
resource "terraform_data" "seed" {
  input = "x"
}

resource "terraform_data" "per_key" {
  for_each = toset([terraform_data.seed.id])
  input    = each.key
}
EOF
"$TERRAFORM" init -input=false -no-color > /dev/null
"$TERRAFORM" plan -input=false -no-color 2>&1 | grep -A5 'Error'
```

예상 출력:

<!-- lab: expect -->
```text
Error: Invalid for_each argument

  on main.tf line 6, in resource "terraform_data" "per_key":
   6:   for_each = toset([terraform_data.seed.id])
    ├────────────────
    │ terraform_data.seed.id is a string, known only after apply
```

키는 resource 주소(`per_key["..."]`)가 되므로 plan 때 반드시 알아야 합니다. **키는 코드에 고정하고, 값만 나중에 정해지게** 고치면 됩니다.

```bash
cat > main.tf <<'EOF'
resource "terraform_data" "seed" {
  input = "x"
}

resource "terraform_data" "per_key" {
  for_each = { primary = terraform_data.seed.id }
  input    = each.value
}
EOF
"$TERRAFORM" plan -input=false -no-color | grep -E '^  # |Plan:'
```

예상 출력:

<!-- lab: expect -->
```text
  # terraform_data.per_key["primary"] will be created
  # terraform_data.seed will be created
Plan: 2 to add, 0 to change, 0 to destroy.
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| validate는 실제 시스템을 안 봄 | 통과해도 plan/apply에서 권한·할당량 오류 | CI에서 validate 뒤에 plan까지 실행 |
| `for_each`/`count` 키는 plan 때 알아야 함 | `Invalid for_each argument` | 키는 코드·변수로 고정, apply 결과는 값에만 사용 |
| unknown은 `null`·`false`가 아님 | 정책 스크립트가 `after`만 보면 "값 없음"으로 오판 | `after_unknown`을 함께 검사, 모르면 통과시키지 않기 |
| `"3"` → 3 자동 변환 | 타입이 엄격하지 않다고 착각 | 변수에 `type`을 반드시 선언, `validation`으로 범위 검사 |
| 입력 우선순위 | 환경 변수가 tfvars에 덮여 "왜 안 바뀌지?" | 우선순위 표 기억, plan 출력에서 실제 값 확인 |
| `-var` 값은 저장되지 않음 | 다음 plan에서 기본값으로 돌아가 변경이 생김 | 환경별 값은 `.tfvars` 파일로 관리 |
| saved plan apply는 확인 질문 없음 | 검토 안 한 plan이 바로 실행 | `show`로 검토한 plan 파일만 apply |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `Unsuitable value for var.x` | 변수 `type`과 넣은 값. `-var=x=...`의 따옴표 |
| `Invalid for_each argument ... known only after apply` | 키에 resource 속성을 쓰지 않았는지. map 키를 고정 |
| 입력을 바꿨는데 plan에 반영 안 됨 | tfvars·`TF_VAR_`·`-var` 우선순위, 다른 폴더에서 실행 중인지 |
| `Module not installed` / `init required` | 모듈·provider·backend 변경 후 `terraform init` 다시 |
| 매번 같은 변경이 계속 나옴 | `-var`로 넣은 값이 다음 실행에 없음 → tfvars로 고정 |

## 8. 공식 문서로 더 보기

- 변수: [Input variables](https://developer.hashicorp.com/terraform/language/values/variables) · locals: [Local values](https://developer.hashicorp.com/terraform/language/values/locals) · output: [Output values](https://developer.hashicorp.com/terraform/language/values/outputs)
- `terraform_data`: [built-in resource](https://developer.hashicorp.com/terraform/language/resources/terraform-data) · `for_each` 제약: [for_each](https://developer.hashicorp.com/terraform/language/meta-arguments/for_each)
- plan JSON의 `after_unknown`: [JSON output format](https://developer.hashicorp.com/terraform/internals/json-format)
- 값 모델(null·unknown 내부 구현): [go-cty types](https://github.com/zclconf/go-cty/blob/main/docs/types.md)

## 확인 문제

1. `terraform validate`가 성공했는데 apply에서 권한 오류가 났습니다. 이상한 일인가요?
2. plan JSON에서 `after.id`가 없고 `after_unknown.id`가 `true`입니다. "ID가 null로 만들어진다"고 판단해도 되나요?
3. `TF_VAR_replicas=7`을 줬는데 plan에 5가 나왔습니다. 가장 먼저 의심할 것은?
4. `for_each = toset([terraform_data.seed.id])`가 실패하는 이유와 고치는 방법은?

<details><summary>답 보기</summary>

1. 아닙니다. validate는 문법·타입·참조만 보고 실제 시스템에 접속하지 않습니다.
2. 안 됩니다. "apply해 봐야 아는 값"입니다. null과 unknown은 다릅니다.
3. 같은 폴더의 `terraform.tfvars`(또는 `*.auto.tfvars`)가 환경 변수보다 우선합니다.
4. `for_each` 키가 resource 주소가 되는데, 그 키가 apply 후에야 정해지기 때문입니다. `{ primary = terraform_data.seed.id }`처럼 키를 고정하고 값만 unknown으로 둡니다.

</details>

---

[학습 순서·지원 범위](../learning-path.md) · [다음: 02 그래프와 provider →](02-graph-provider.md)
