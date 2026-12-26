# 04. 모듈과 lifecycle 딥다이브 — 주소를 지키며 고치고, 옮기고, 데려오기

[← 03 state와 plan](03-state-plan.md) · [학습 순서·지원 범위](../learning-path.md) · [다음 강의 →](05-testing-drift.md)

[과정](../curriculum.md) · [소스 지도](../source-reading.md) · [환경 준비](../../shared/environment.md)

코드에서 자원 이름만 바꿨는데 Terraform이 기존 자원을 삭제하고 새로 만들겠다고 합니다. 이름을 바꾸면서 자원을 식별하는 **주소**도 달라졌기 때문입니다. `moved`로 두 주소가 같은 자원을 가리킨다고 알려 주고 변경 계획을 다시 비교합니다.

이 강의를 마치면:

- 모듈 주소(`module.이름.타입.이름`)와 `count`·`for_each` 주소(`[0]`, `["web"]`)를 읽습니다.
- `count` 목록에서 항목 하나를 빼면 왜 엉뚱한 것이 바뀌는지 보고, `moved`로 `for_each`로 안전하게 옮깁니다.
- `create_before_destroy`, `prevent_destroy`, `ignore_changes`, `replace_triggered_by`를 하나씩 실행해 봅니다.
- 기존 객체를 `import` 블록으로 데려오고, `removed` 블록으로 지우지 않고 관리만 끊습니다.

<a id="tf07"></a>
## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Module | 조립 키트 | 변수, 자원, 출력값을 함께 정의한 폴더입니다. `module "billing" { source = "./modules/service" }`처럼 불러옵니다. |
| Root module | 작업대 | `terraform`을 실행하는 폴더 자체 |
| 주소 (address) | 사물함 번호 | Terraform이 관리 대상을 구분하는 이름입니다. `module.billing.terraform_data.this`, `terraform_data.server["web"]` 등이 있습니다. |
| `count` | 번호표 | 0, 1, 2…로 여러 개. 중간을 빼면 뒤 번호가 당겨짐 |
| `for_each` | 이름표 | 키(`"web"`, `"api"`)로 여러 개. 하나 빼도 다른 것은 그대로 |
| `moved` 블록 | 사물함 이사 신고 | "옛 주소 = 새 주소"라고 알려 삭제·생성 대신 이름만 바꿈 |
| `import` 블록 | 전입 신고 | 이미 존재하는 객체를 state에 등록 |
| `removed` 블록 | 전출 신고 | state에서 빼되 실제 객체는 남김(`destroy = false`) |
| `lifecycle` | 취급 주의 스티커 | 자원의 교체 순서, 삭제 금지, 무시할 변경, 다른 자원과의 교체 조건을 지정합니다. |

## 2. 구조

**그림 4-1. 논리 구조: root module과 자식 모듈의 주소**

```mermaid
flowchart LR
    subgraph Root["root module (작업 폴더)"]
        S0["terraform_data.server[0]"]
        S1["terraform_data.server[1]"]
        MB["module.billing"]
    end
    subgraph Child["modules/service (자식 모듈)"]
        V["variable name, replicas"] --> R["terraform_data.this"] --> O["output id"]
    end
    MB -.source.-> Child
    MB --> A["주소: module.billing.<br/>terraform_data.this"]
```

**그림 4-2. 물리 구조: 모듈 파일과 state가 놓이는 곳**

```mermaid
flowchart TB
    subgraph DIR["작업 폴더 (root module)"]
        MAIN[("main.tf<br/>module billing → ./modules/service")]
        subgraph MODS["modules/service/"]
            MTF[("main.tf · variables.tf · outputs.tf")]
        end
        subgraph DOT[".terraform/modules/"]
            MJ[("modules.json<br/>모듈 키 → 경로")]
        end
        ST[("terraform.tfstate<br/>module.billing.terraform_data.this")]
    end
    CLI["terraform 프로세스"]
    CLI -->|"init: source 해석"| MJ
    CLI -->|"읽기"| MAIN
    CLI -->|"읽기"| MTF
    CLI -->|"주소별로 저장"| ST
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class CLI proc
    class MAIN,MTF,MJ,ST store
```

| lifecycle 설정 | 하는 일 | plan 표시 |
| --- | --- | --- |
| `create_before_destroy = true` | 교체할 때 새것 먼저 만들고 옛것 삭제 | `+/-` (기본은 `-/+`) |
| `prevent_destroy = true` | 이 resource를 지우는 plan 자체를 오류로 막음 | `Error: Instance cannot be destroyed` |
| `ignore_changes = [속성]` | 그 속성의 코드 변경·외부 변경을 무시 | 변경 없음 |
| `replace_triggered_by = [주소]` | 지정한 대상이 바뀌면 나도 교체 | `will be replaced due to changes in replace_triggered_by` |

[lifecycle 공식 문서](https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle)

## 3. 동작 흐름: 주소가 바뀔 때 Terraform이 판단하는 순서

**그림 4-3. 동작 흐름: 주소가 바뀔 때 Terraform이 판단하는 순서**

```mermaid
sequenceDiagram
    autonumber
    participant C as 새 코드
    participant T as terraform plan
    participant S as state
    T->>S: 기존 주소 목록 읽기
    T->>C: 새 주소 목록 계산 (count / for_each 펼치기)
    T->>T: moved 블록 적용 → state 주소 이름 바꾸기
    T->>T: import 블록 → 새 주소에 기존 객체 연결
    T->>T: removed 블록 → state에서 뺄 주소 표시
    alt 같은 주소가 양쪽에 있음
        T->>T: 속성 비교 → no-op / update / replace
    else state에만 있음
        T->>T: delete (prevent_destroy면 오류)
    else 코드에만 있음
        T->>T: create
    end
    T->>T: lifecycle 규칙 반영 (ignore_changes, CBD, replace_triggered_by)
```

- **판단 기준은 주소입니다.** 내용이 같아도 주소가 바뀌면 삭제+생성입니다. `moved`가 이것을 "이름 변경"으로 바꿉니다. [Refactoring](https://developer.hashicorp.com/terraform/language/modules/develop/refactoring)
- **`create_before_destroy`는 의존하는 쪽으로 번집니다.** 내가 CBD면 내가 의존하는 resource도 CBD 순서로 교체됩니다(LAB 4-4에서 확인).

<a id="tf08"></a>
## 4. 기능 한눈에

| 기능 | 명령·코드 예 |
| --- | --- |
| 로컬 모듈 사용 | `module "billing" { source = "./modules/service" }` 후 `terraform init` |
| 모듈 설치 목록 | `cat .terraform/modules/modules.json \| jq .` |
| 주소 이름 바꾸기 | `moved { from = terraform_data.server[0]  to = terraform_data.server["web"] }` |
| 모듈 이름 바꾸기 | `moved { from = module.billing  to = module.payments }` |
| 기존 객체 데려오기 | `import { to = terraform_data.legacy  id = "legacy-0001" }` |
| import용 코드 자동 생성 | `terraform plan -generate-config-out=generated.tf` |
| 관리만 끊기 | `removed { from = terraform_data.legacy  lifecycle { destroy = false } }` |
| 하나만 강제 교체 | `terraform apply -replace='terraform_data.web'` |
| (옛 방식) CLI로 이동 | `terraform state mv`, `terraform state rm`, `terraform import` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　모듈 호출과 인스턴스 키 → 상태 주소와 교체 범위

1. **Skydive에 요청** “이 실습에서 ‘모듈 호출과 인스턴스 키’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 디렉터리와 상태 파일 위치를 확인하고 첫 명령 묶음을 실행하세요. 변경 대상과 범위를 설명한 뒤 다음 단계로 가세요. 첫 실습은 ‘LAB 4-1. 모듈과 count 주소 만들기’입니다.
3. **결과 확인** **상태 주소와 교체 범위**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** count = 3인 서버 목록에서 첫 번째를 빼면 plan은 어떻게 나오나요?

실행기 계획 · 출력 대조 9 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[환경 준비](../../shared/environment.md)의 새 사본 터미널(`$IAC_RUN`, `$TERRAFORM`)에서 진행합니다.

### LAB 4-1. 모듈과 count 주소 만들기

```bash
mkdir -p "$IAC_RUN/tf-lab/modules/modules/service" && cd "$IAC_RUN/tf-lab/modules"
cat > modules/service/main.tf <<'EOF'
variable "name" {
  type = string
}

variable "replicas" {
  type    = number
  default = 1
}

resource "terraform_data" "this" {
  input = {
    name     = var.name
    replicas = var.replicas
  }
}

output "id" {
  value = terraform_data.this.id
}
EOF
cat > main.tf <<'EOF'
variable "servers" {
  type    = list(string)
  default = ["web", "api"]
}

resource "terraform_data" "server" {
  count = length(var.servers)
  input = var.servers[count.index]
}

module "billing" {
  source   = "./modules/service"
  name     = "billing"
  replicas = 2
}
EOF
"$TERRAFORM" init -input=false -no-color | grep -E 'Initializing modules|billing'
"$TERRAFORM" apply -input=false -no-color -auto-approve | tail -1
"$TERRAFORM" state list
```

예상 출력:

<!-- lab: expect -->
```text
Initializing modules...
- billing in modules/service
Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
terraform_data.server[0]
terraform_data.server[1]
module.billing.terraform_data.this
```

### LAB 4-2. count의 함정: 앞 항목을 빼면

`web`을 빼고 `api`만 남기면 어떻게 될지 먼저 예측하고 plan만 실행합니다.

```bash
"$TERRAFORM" plan -input=false -no-color -var='servers=["api"]' | grep -E '^  # |Plan:|~ input|- input'
```

예상 출력:

<!-- lab: expect -->
```text
  # terraform_data.server[0] will be updated in-place
      ~ input  = "web" -> "api"
  # terraform_data.server[1] will be destroyed
  # (because index [1] is out of range for count)
      - input  = "api" -> null
Plan: 0 to add, 1 to change, 1 to destroy.
```

`web`을 지우는 대신 **0번(web)을 api로 고치고 1번(api)을 삭제**합니다. 실제 서버였다면 api 서버가 지워지고 web 서버가 api로 바뀝니다. 그래서 이름이 있는 여러 개는 `for_each`가 맞습니다.

### LAB 4-3. moved로 count → for_each 옮기기

```bash
cat > main.tf <<'EOF'
variable "servers" {
  type    = set(string)
  default = ["web", "api"]
}

resource "terraform_data" "server" {
  for_each = var.servers
  input    = each.key
}

module "billing" {
  source   = "./modules/service"
  name     = "billing"
  replicas = 2
}
EOF
"$TERRAFORM" plan -input=false -no-color | grep -E '^  # |Plan:'
```

예상 출력(moved 없이):

<!-- lab: expect -->
```text
  # terraform_data.server[0] will be destroyed
  # (because resource does not use count)
  # terraform_data.server[1] will be destroyed
  # (because resource does not use count)
  # terraform_data.server["api"] will be created
  # terraform_data.server["web"] will be created
Plan: 2 to add, 0 to change, 2 to destroy.
```

이사 신고를 추가합니다.

```bash
cat > moved.tf <<'EOF'
moved {
  from = terraform_data.server[0]
  to   = terraform_data.server["web"]
}

moved {
  from = terraform_data.server[1]
  to   = terraform_data.server["api"]
}
EOF
"$TERRAFORM" plan -input=false -no-color | grep -E '^  # |Plan:'
"$TERRAFORM" apply -input=false -no-color -auto-approve | tail -1
"$TERRAFORM" state list
"$TERRAFORM" plan -input=false -no-color -var='servers=["api"]' | grep -E '^  # |Plan:'
```

예상 출력:

<!-- lab: expect -->
```text
  # terraform_data.server[1] has moved to terraform_data.server["api"]
  # terraform_data.server[0] has moved to terraform_data.server["web"]
Plan: 0 to add, 0 to change, 0 to destroy.
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
terraform_data.server["api"]
terraform_data.server["web"]
module.billing.terraform_data.this
  # terraform_data.server["web"] will be destroyed
  # (because key ["web"] is not in for_each map)
Plan: 0 to add, 0 to change, 1 to destroy.
```

이제 `web`을 빼면 정확히 `web`만 지워집니다.

모듈 이름 변경도 같습니다. 이름만 바꾸면 `Module not installed` 오류가 먼저 나므로 `init`을 다시 합니다.

```bash
sed -i 's/module "billing"/module "payments"/' main.tf
cat >> moved.tf <<'EOF'

moved {
  from = module.billing
  to   = module.payments
}
EOF
"$TERRAFORM" init -input=false -no-color > /dev/null
"$TERRAFORM" plan -input=false -no-color | grep -E '^  # |Plan:'
"$TERRAFORM" apply -input=false -no-color -auto-approve | tail -1
```

예상 출력:

<!-- lab: expect -->
```text
  # module.billing.terraform_data.this has moved to module.payments.terraform_data.this
Plan: 0 to add, 0 to change, 0 to destroy.
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
```

`moved` 블록은 다른 사람·다른 환경이 아직 옛 주소 state를 갖고 있을 수 있으므로 한동안 남겨 둡니다.

### LAB 4-4. lifecycle 네 가지

```bash
mkdir -p "$IAC_RUN/tf-lab/lifecycle" && cd "$IAC_RUN/tf-lab/lifecycle"
cat > main.tf <<'EOF'
variable "version_tag" {
  type    = string
  default = "v1"
}

variable "note" {
  type    = string
  default = "first"
}

resource "terraform_data" "database" {
  input = "orders-db"
  lifecycle {
    prevent_destroy = true
  }
}

resource "terraform_data" "release" {
  input            = var.version_tag
  triggers_replace = var.version_tag
}

resource "terraform_data" "web" {
  input = "web-${var.version_tag}"
  lifecycle {
    create_before_destroy = true
    replace_triggered_by  = [terraform_data.release]
  }
}

resource "terraform_data" "label" {
  input = var.note
  lifecycle {
    ignore_changes = [input]
  }
}
EOF
"$TERRAFORM" init -input=false -no-color > /dev/null
"$TERRAFORM" apply -input=false -no-color -auto-approve | tail -1
```

예상 출력: `Apply complete! Resources: 4 added, 0 changed, 0 destroyed.`

**ignore_changes** — 코드 값을 바꿔도 변경이 없습니다.

```bash
"$TERRAFORM" plan -input=false -no-color -var=note=second -detailed-exitcode > /dev/null; echo "exit=$?"
```

예상 출력: `exit=0`

**replace_triggered_by + create_before_destroy** — release가 교체되면 web도 교체되고, 새것을 먼저 만듭니다.

```bash
"$TERRAFORM" plan -input=false -no-color -var=version_tag=v2 -out=v2.tfplan | grep -E '^  # |^[+-/]+ |Plan:'
"$TERRAFORM" show -json v2.tfplan | jq -c '.resource_changes[] | [.address, .change.actions]'
"$TERRAFORM" apply -input=false -no-color v2.tfplan | grep -E 'Creating|Destroying|complete'
```

예상 출력(ID는 다름):

<!-- lab: expect -->
```text
+/- create replacement and then destroy
  # terraform_data.release must be replaced
+/- resource "terraform_data" "release" {
  # terraform_data.web will be replaced due to changes in replace_triggered_by
+/- resource "terraform_data" "web" {
Plan: 2 to add, 0 to change, 2 to destroy.
["terraform_data.database",["no-op"]]
["terraform_data.label",["no-op"]]
["terraform_data.release",["create","delete"]]
["terraform_data.web",["create","delete"]]
terraform_data.release: Creating...
terraform_data.release: Creation complete after 0s [id=1f5b85e4-aa01-ebc4-e9c6-5a258111c000]
terraform_data.web: Creating...
terraform_data.web: Creation complete after 0s [id=8c34973f-5134-d32f-ec5b-3f53a7d4ee1b]
terraform_data.web (deposed object 83f332fb): Destroying... [id=0d219171-4743-9e69-2e3e-c049b6241995]
terraform_data.web: Destruction complete after 0s
terraform_data.release (deposed object b4ca049c): Destroying... [id=bbc76f87-52bc-9345-6100-91a4c74545d0]
terraform_data.release: Destruction complete after 0s
Apply complete! Resources: 2 added, 0 changed, 2 destroyed.
```

- release에는 CBD를 쓰지 않았는데도 `+/-`(새것 먼저)입니다. CBD인 web이 release에 의존하기 때문에 순서가 맞춰집니다.
- **deposed object**는 "새것으로 대체되어 곧 지워질 옛 객체"입니다. 삭제 단계에서 실패하면 state에 deposed로 남고, 다음 apply가 다시 지웁니다.

**prevent_destroy** — 삭제 plan 자체가 실패합니다.

```bash
"$TERRAFORM" plan -destroy -input=false -no-color 2>&1 | sed -n '/Error/,$p'
```

예상 출력:

<!-- lab: expect -->
```text
Error: Instance cannot be destroyed

  on main.tf line 11:
  11: resource "terraform_data" "database" {

Resource terraform_data.database has lifecycle.prevent_destroy set, but the
plan calls for this resource to be destroyed. To avoid this error and
continue with the plan, either disable lifecycle.prevent_destroy or reduce
the scope of the plan using the -target option.
```

### LAB 4-5. import 블록으로 기존 객체 데려오기

`terraform_data`는 임의 ID로 import할 수 있어 연습용으로 좋습니다. 실제 provider에서는 클라우드 객체 ID(예: 버킷 이름)를 넣습니다.

```bash
mkdir -p "$IAC_RUN/tf-lab/import" && cd "$IAC_RUN/tf-lab/import"
cat > main.tf <<'EOF'
import {
  to = terraform_data.legacy
  id = "legacy-0001"
}
EOF
"$TERRAFORM" init -input=false -no-color > /dev/null
"$TERRAFORM" plan -input=false -no-color -generate-config-out=generated.tf 2>&1 | grep -E 'config will be generated|Plan:|Warning'
cat generated.tf
"$TERRAFORM" apply -input=false -no-color -auto-approve | tail -1
"$TERRAFORM" state list
```

예상 출력:

<!-- lab: expect -->
```text
  # (config will be generated)
Plan: 1 to import, 0 to add, 0 to change, 0 to destroy.
Warning: Config generation is experimental
# __generated__ by Terraform
# Please review these resources and move them into your main configuration files.

# __generated__ by Terraform from "legacy-0001"
resource "terraform_data" "legacy" {
  input            = null
  triggers_replace = null
}
Apply complete! Resources: 1 imported, 0 added, 0 changed, 0 destroyed.
terraform_data.legacy
```

생성된 코드는 초안입니다. 검토해 본 코드로 옮긴 뒤 plan이 변경 없음이 될 때까지 다듬습니다.

### LAB 4-6. removed 블록으로 관리만 끊기

```bash
rm generated.tf
cat > main.tf <<'EOF'
removed {
  from = terraform_data.legacy
  lifecycle {
    destroy = false
  }
}
EOF
"$TERRAFORM" plan -input=false -no-color 2>&1 | grep -E '^ *# |Plan:'
"$TERRAFORM" apply -input=false -no-color -auto-approve 2>&1 | grep -E 'Warning|complete'
"$TERRAFORM" state list | wc -l
```

예상 출력:

<!-- lab: expect -->
```text
 # terraform_data.legacy will no longer be managed by Terraform, but will not be destroyed
 # (destroy = false is set in the configuration)
Plan: 0 to add, 0 to change, 0 to destroy.
Warning: Some objects will no longer be managed by Terraform
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
0
```

resource 블록을 그냥 지웠다면 실제 객체 **삭제**가 계획됩니다. 다른 state로 넘기거나 수동 관리로 돌릴 때는 `removed`를 씁니다.

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 주소가 바뀌면 삭제+생성 | 이름 정리·모듈 분리만 해도 실제 객체 교체 | 리팩터링 때 항상 `moved`, plan에 `has moved`만 있는지 확인 |
| `count` 중간 삭제 | 뒤 항목이 당겨져 엉뚱한 객체 수정·삭제 | 이름 있는 묶음은 `for_each` |
| `for_each` 키는 plan 때 알아야 함 | `Invalid for_each argument` | 키는 코드·변수로 고정(01강) |
| `prevent_destroy`는 코드에 있을 때만 동작 | resource 블록을 통째로 지우면 보호도 사라짐 | 중요한 자원은 클라우드 쪽 삭제 보호도 함께 |
| `ignore_changes`는 모든 변경을 숨김 | 의도한 코드 변경도 반영 안 됨 | 외부 도구가 바꾸는 속성에만 좁게 |
| `create_before_destroy`는 이름 충돌 가능 | 고유 이름 자원은 새것을 먼저 못 만듦 | `name_prefix` 등 고유 이름 생성 |
| import는 state만 채움 | 코드가 실제와 다르면 다음 apply가 실제를 코드대로 바꿈 | import 후 plan이 변경 없음인지 확인 |
| `moved`는 같은 state 안에서만 | 다른 state(다른 root module)로 옮길 수 없음 | `removed` + 새 쪽 `import` 조합 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 이름만 바꿨는데 destroy/create 계획 | `moved` 블록 누락, from/to 주소 오타 |
| `Module not installed` | 모듈 추가·이름 변경 후 `terraform init` |
| `Instance cannot be destroyed` | 정말 지울 것인지 확인, 맞으면 `prevent_destroy`를 먼저 제거하는 별도 변경 |
| plan에 계속 같은 변경 | 외부 도구가 바꾸는 속성인지 → `ignore_changes` 검토 |
| import 후 plan에 변경이 생김 | 생성된 코드와 실제 값 차이. 코드 수정 후 재plan |
| `deposed object`가 state에 남음 | CBD 교체의 삭제 단계 실패. 원인 해결 후 다시 apply |

## 8. 공식 문서·소스로 더 보기

- 모듈: [Modules](https://developer.hashicorp.com/terraform/language/modules) · [Module composition](https://developer.hashicorp.com/terraform/language/modules/develop/composition)
- `count`·`for_each`: [count](https://developer.hashicorp.com/terraform/language/meta-arguments/count) · [for_each](https://developer.hashicorp.com/terraform/language/meta-arguments/for_each)
- 리팩터링: [moved 블록](https://developer.hashicorp.com/terraform/language/modules/develop/refactoring) · [import 블록](https://developer.hashicorp.com/terraform/language/import) · [removed 블록](https://developer.hashicorp.com/terraform/language/block/removed)
- [lifecycle](https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle) · [terraform_data와 triggers_replace](https://developer.hashicorp.com/terraform/language/resources/terraform-data)
- 소스: `internal/refactoring`(moved 처리) — [소스 지도](../source-reading.md)

## 확인 문제

1. `count = 3`인 서버 목록에서 첫 번째를 빼면 plan은 어떻게 나오나요?
2. resource 이름을 `server`에서 `web_server`로 바꿨습니다. 실제 객체를 그대로 두려면?
3. `create_before_destroy`를 web에만 줬는데 release도 새것을 먼저 만든 이유는?
4. resource 블록을 지우는 것과 `removed { destroy = false }`의 차이는?
5. import 직후 plan에 update가 나왔습니다. 무엇을 해야 하나요?

<details><summary>답 보기</summary>

1. 0번·1번이 뒤 항목 값으로 수정되고 마지막 2번이 삭제됩니다. 지우려던 것이 아닌 객체들이 바뀝니다.
2. `moved { from = terraform_data.server  to = terraform_data.web_server }`를 추가합니다.
3. CBD인 web이 release에 의존하므로, 순서가 꼬이지 않도록 release 교체도 "생성 먼저" 순서로 맞춰집니다.
4. 블록만 지우면 실제 객체 삭제가 계획됩니다. `removed { destroy = false }`는 state에서만 빼고 실제 객체는 남깁니다.
5. 코드가 실제 값과 다르다는 뜻입니다. 그대로 apply하면 실제 객체가 코드대로 바뀝니다. 코드를 실제에 맞게 고쳐 plan이 변경 없음이 되게 합니다.

</details>

---

[← 03 state와 plan](03-state-plan.md) · [학습 순서·지원 범위](../learning-path.md) · [다음 강의 →](05-testing-drift.md)
