# 03. state와 plan 딥다이브 — 장부, 잠금, 저장된 견적서

[← 02 그래프와 provider](02-graph-provider.md) · [학습 순서·지원 범위](../learning-path.md) · [다음: 04 모듈과 lifecycle →](04-modules-lifecycle.md)

[과정](../curriculum.md) · [workspace 실습](../labs/workspaces.md) · [공통 CPU 실험](../../shared/labs/README.md) · [환경 준비](../../shared/environment.md)

Terraform은 코드에 적은 주소와 실제 자원의 ID를 **state**에 함께 저장합니다. 여러 사람이 동시에 이 기록을 바꾸지 못하게 잠금을 걸고, 검토한 변경 계획을 파일로 저장해 적용합니다.

이 강의를 마치면:

- `terraform.tfstate`를 열어 `version`, `serial`, `lineage`, `resources`가 무엇인지 설명합니다.
- 잠금 충돌을 직접 만들고, `-lock-timeout`으로 기다리는 방법을 확인합니다.
- 저장된 plan을 `show -json`으로 읽고, 장부가 바뀌면 오래된 plan이 거부되는 것을 봅니다.
- `sensitive`가 화면만 가리고 state에는 평문으로 남는다는 것을 확인합니다.

같은 코드로 state를 여러 개 두는 방법은 [workspace별 state·입력 비교 실습](../labs/workspaces.md)에서 이어서 다룹니다.

<a id="tf05"></a>
## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| State | 장부 | 코드의 주소와 실제 자원의 ID, 마지막으로 확인한 속성값을 연결한 기록입니다. 기본 파일은 `terraform.tfstate`입니다. |
| Backend | 장부 보관 장소 | state를 저장하고 잠그는 방법을 정합니다. 기본은 `local`이며 S3, GCS, HCP Terraform 등도 사용합니다. |
| `lineage` | 장부 고유번호 | state를 처음 만들 때 부여하는 고유 ID입니다. 서로 다른 state를 구분합니다. |
| `serial` | 장부 개정 번호 | 쓸 때마다 올라가는 숫자. 같은 lineage 안에서 순서 비교 |
| State lock | 장부 대출 중 표시 | 쓰기 작업 중 다른 실행이 같은 state를 못 쓰게 막음 |
| `terraform.tfstate.backup` | 직전 장부 사본 | local backend가 덮어쓰기 전 남기는 바로 전 버전 |
| Saved plan | 서명한 견적서 | `-out`으로 저장한 plan 파일. 그대로만 실행됨 |
| Stale plan | 유효기간 지난 견적서 | plan 이후 장부가 바뀌어 더 이상 적용할 수 없는 plan |
| `sensitive` | 화면 가림 테이프 | 출력에서 `(sensitive value)`로 가림. **암호화 아님** |

## 2. 구조

**그림 3-1. 논리 구조: state 파일 안의 구조와 plan·apply가 만지는 파일**

```mermaid
flowchart TB
    subgraph SF["terraform.tfstate (JSON)"]
        M["version: 4<br/>terraform_version<br/>serial · lineage"]
        O["outputs"]
        RS["resources[]<br/>module · mode · type · name"]
        IN["instances[]<br/>index_key · attributes · sensitive_attributes"]
        RS --> IN
    end
    T["terraform plan/apply"] -->|1. 잠금| LK[".terraform.tfstate.lock.info"]
    T -->|2. 읽기| SF
    T -->|3. 쓰기 전 백업| BK["terraform.tfstate.backup"]
    T -->|4. 새 serial로 쓰기| SF
    T -->|-out| PL["saved plan 파일<br/>변경 목록 + 당시 state + 설정"]
```

**그림 3-2. 물리 구조: local backend와 원격 backend의 저장 위치**

```mermaid
flowchart TB
    subgraph PC["작업 PC (local backend, 이 강의 LAB)"]
        CLI["terraform 프로세스"]
        ST[("terraform.tfstate")]
        BK[("terraform.tfstate.backup")]
        LK[(".terraform.tfstate.lock.info<br/>fcntl 파일 잠금")]
        PL[("v1.tfplan<br/>저장된 plan")]
    end
    subgraph REMOTE["원격 backend (팀 운영 예: S3)"]
        BUCKET[("버킷 객체<br/>env/terraform.tfstate<br/>버전 관리")]
        RLOCK[("잠금 객체<br/>.tflock")]
    end
    CLI -->|"1 잠금"| LK
    CLI -->|"2 읽기 · 4 쓰기"| ST
    CLI -->|"3 쓰기 전 복사"| BK
    CLI -->|"-out 저장"| PL
    CLI -.->|"backend 설정 시 HTTPS"| BUCKET
    CLI -.->|"조건부 쓰기로 잠금"| RLOCK
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class CLI proc
    class ST,BK,LK,PL,BUCKET,RLOCK store
```

| 필드 | 뜻 | 예 |
| --- | --- | --- |
| `version` | state 파일 형식 버전 | `4` |
| `terraform_version` | 마지막으로 쓴 Terraform | `"1.16.5"` |
| `serial` | 쓸 때마다 증가 | `4` → `7` |
| `lineage` | 이 장부의 고유 ID, 바뀌지 않음 | `"19576ca5-..."` |
| `resources[].module` / `type` / `name` | 주소 조각 | `module.contract` / `terraform_data` / `unit` |
| `instances[].index_key` | `count`·`for_each` 키 | `"ingest"`, `0`, 없으면 `null` |
| `instances[].attributes` | provider가 돌려준 속성 전체 | `id`, `input`, `output` |
| `sensitive_attributes` | 민감 표시된 경로(값은 attributes에 평문) | `input.password` |

## 3. 동작 흐름: 잠금 → 비교 → 저장된 plan 적용

**그림 3-3. 동작 흐름: 잠금 → 비교 → 저장된 plan 적용**

```mermaid
sequenceDiagram
    autonumber
    participant A as 작업자 A
    participant B as 작업자 B
    participant L as lock
    participant S as state (serial 7)
    A->>L: 잠금 획득
    A->>S: 읽기
    A-->>A: plan -out=r3.tfplan (serial 7 기준)
    A->>L: 잠금 해제
    B->>L: 잠금 획득
    B->>S: apply → serial 10
    B->>L: 잠금 해제
    A->>L: 잠금 획득
    A->>S: r3.tfplan 적용 시도
    S-->>A: 거부: Saved plan is stale
    Note over A,B: 같은 시간에 B가 잠금을 원하면<br/>"Error acquiring the state lock" (또는 -lock-timeout 동안 대기)
```

- **잠금은 동시에 쓰는 것을 막고, stale 검사는 "내가 본 장부가 아직 최신인가"를 확인합니다.** 둘은 다른 보호 장치입니다. [Locking](https://developer.hashicorp.com/terraform/language/state/locking)
- **apply 중에도 state는 여러 번 쓰입니다.** 처음 apply 하나로 serial이 1이 아니라 4가 되는 이유입니다. 중간에 죽어도 끝난 작업까지는 장부에 남습니다.
- **state 파일은 직접 편집하지 않습니다.** `terraform state` 명령, `moved`·`import`·`removed` 블록(04강)을 씁니다. [State 목적](https://developer.hashicorp.com/terraform/language/state/purpose)

<a id="tf06"></a>
## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 관리 중인 주소 목록 | `terraform state list` |
| 한 객체 자세히 | `terraform state show 'module.contract.terraform_data.unit'` |
| state 전체 JSON | `terraform show -json \| jq .values` |
| 잠금 대기 | `terraform plan -lock-timeout=30s` |
| 남은 잠금 강제 해제 (주인 확인 후) | `terraform force-unlock <LOCK_ID>` |
| plan 저장 | `terraform plan -out=r3.tfplan` |
| 저장된 plan 읽기 | `terraform show r3.tfplan`, `terraform show -json r3.tfplan` |
| 저장된 plan 적용 | `terraform apply r3.tfplan` |
| 민감 output 꺼내기 | `terraform output -raw db_password` |
| 실제와 장부만 맞추기 | `terraform plan -refresh-only` (05강) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　설정과 저장된 상태 → 새 계획에서 추가·변경·삭제할 개수

1. **Skydive에 요청** “이 실습에서 ‘설정과 저장된 상태’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 디렉터리와 상태 파일 위치를 확인하고 첫 명령 묶음을 실행하세요. 변경 대상과 범위를 설명한 뒤 다음 단계로 가세요. 첫 실습은 ‘LAB 3-1. 장부 열어 보기’입니다.
3. **결과 확인** **새 계획에서 추가·변경·삭제할 개수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 변경 없는 plan을 여러 번 실행하면 serial은 어떻게 되나요?

실행기 계획 · 출력 대조 8 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[환경 준비](../../shared/environment.md)의 새 사본 터미널(`$IAC_RUN`, `$TERRAFORM`)에서 진행합니다. LAB 3-1~3-5는 저장소의 [로컬 fixture](../labs/README.md)(`terraform_data` 3개)를 씁니다. 기본 LAB을 이미 적용한 사본이라면 serial 숫자만 다르게 나옵니다.

### LAB 3-1. 장부 열어 보기

```bash
cd "$IAC_RUN/provisioning/terraform/labs/local"
"$TERRAFORM" init -input=false -no-color > /dev/null
"$TERRAFORM" apply -input=false -no-color -auto-approve > /dev/null
ls
jq '{version, terraform_version, serial, lineage}' terraform.tfstate
jq -r '.resources[] | "\(.module).\(.type).\(.name)  instances=\([.instances[].index_key] | tostring)"' terraform.tfstate
jq '.resources[] | select(.name=="unit") | .instances[0].attributes | {id, input: .input.value}' terraform.tfstate
```

예상 출력(ID·lineage는 실행마다 다름):

<!-- lab: expect -->
```text
main.tf
terraform.tfstate
tests
{
  "version": 4,
  "terraform_version": "1.16.5",
  "serial": 4,
  "lineage": "53a6818b-63b1-4e1e-43d8-82842d920ef5"
}
module.contract.terraform_data.component  instances=["ingest","serve"]
module.contract.terraform_data.unit  instances=[null]
{
  "id": "3bc3d073-8de3-e91e-fe8d-36f61cd745bd",
  "input": {
    "revision": 1,
    "unit_name": "terraform-lab",
    "upstream_unit": "none"
  }
}
```

처음 apply인데 serial이 4입니다. apply는 resource 하나가 끝날 때마다 장부를 씁니다.

### LAB 3-2. serial, lineage, backup의 변화

```bash
L1=$(jq -r .lineage terraform.tfstate)
"$TERRAFORM" plan -input=false -no-color -var=revision=2 | grep -E '^  # |Plan:'
"$TERRAFORM" apply -input=false -no-color -auto-approve -var=revision=2 | grep 'Apply complete'
jq '{serial, lineage}' terraform.tfstate
jq .serial terraform.tfstate.backup
[ "$(jq -r .lineage terraform.tfstate)" = "$L1" ] && echo "lineage 같음"
"$TERRAFORM" plan -input=false -no-color -var=revision=2 -detailed-exitcode > /dev/null; echo "exit=$?"
jq .serial terraform.tfstate
```

예상 출력:

<!-- lab: expect -->
```text
  # module.contract.terraform_data.component["ingest"] will be updated in-place
  # module.contract.terraform_data.component["serve"] will be updated in-place
  # module.contract.terraform_data.unit must be replaced
Plan: 1 to add, 2 to change, 1 to destroy.
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
{
  "serial": 7,
  "lineage": "53a6818b-63b1-4e1e-43d8-82842d920ef5"
}
4
lineage 같음
exit=0
7
```

읽을 점:

- plan은 "2 to change"였는데 apply는 "0 changed"입니다. plan 때 component의 `unit_name`은 새 unit에서 오는 **unknown**이라 바뀔 수도 있다고 표시했고, apply해 보니 값이 같아서 실제 수정이 없었습니다.
- serial은 4 → 7로 올랐고, backup에는 직전 serial 4가 남았습니다. lineage는 그대로입니다.
- 변경 없는 plan은 serial을 올리지 않습니다.

### LAB 3-3. state 명령으로 읽기

```bash
"$TERRAFORM" state list
"$TERRAFORM" state show -no-color 'module.contract.terraform_data.component["serve"]'
```

예상 출력:

<!-- lab: expect -->
```text
module.contract.terraform_data.component["ingest"]
module.contract.terraform_data.component["serve"]
module.contract.terraform_data.unit
# module.contract.terraform_data.component["serve"]:
resource "terraform_data" "component" {
    id     = "d87233bc-10ad-df95-a1cc-ff4443fd1dcb"
    input  = {
        capacity  = 2
        key       = "serve"
        unit_name = "terraform-lab"
    }
    output = {
        capacity  = 2
        key       = "serve"
        unit_name = "terraform-lab"
    }
}
```

`for_each` 키가 있는 주소는 셸에서 작은따옴표로 감쌉니다.

### LAB 3-4. 잠금 충돌 만들기

확인 질문(`Enter a value:`)에서 기다리는 apply는 잠금을 쥐고 있습니다. 10초 뒤 `no`를 입력하는 apply를 뒤에서 돌리고, 그 사이에 plan을 실행합니다.

```bash
( (sleep 10; echo no) | TF_INPUT=1 "$TERRAFORM" apply -no-color -var=revision=3 > /tmp/holder.txt 2>&1 & )
sleep 3
ls -a | grep lock
jq . .terraform.tfstate.lock.info
"$TERRAFORM" plan -input=false -no-color -var=revision=2 2>&1 | sed -n '/Error/,/Created/p'
sleep 9; tail -1 /tmp/holder.txt
```

예상 출력:

<!-- lab: expect -->
```text
.terraform.tfstate.lock.info
{
  "ID": "fd70a12c-738a-326f-e368-c1119150a7c4",
  "Operation": "OperationTypeApply",
  "Info": "",
  "Who": "root@vm",
  "Version": "1.16.5",
  "Created": "2026-12-06T08:16:21.462881466Z",
  "Path": "terraform.tfstate"
}
Error: Error acquiring the state lock

Error message: resource temporarily unavailable
Lock Info:
  ID:        fd70a12c-738a-326f-e368-c1119150a7c4
  Path:      terraform.tfstate
  Operation: OperationTypeApply
  Who:       root@vm
  Version:   1.16.5
  Created:   2026-12-06 08:16:21.462881466 +0000 UTC
Apply cancelled.
```

`Who`와 `Created`로 **누가 언제** 잠갔는지 알 수 있습니다. 이번에는 기다려 봅니다.

```bash
( (sleep 10; echo no) | TF_INPUT=1 "$TERRAFORM" apply -no-color -var=revision=3 > /dev/null 2>&1 & )
sleep 2; SECONDS=0
"$TERRAFORM" plan -input=false -no-color -var=revision=2 -lock-timeout=30s -detailed-exitcode > /dev/null; echo "exit=$? waited=${SECONDS}s"
```

예상 출력: `exit=0 waited=15s` 전후. 잠금이 풀릴 때까지 기다렸다가 정상 실행됩니다. CI에서는 `-lock-timeout`을 주는 것이 `force-unlock`보다 안전합니다.

### LAB 3-5. 저장된 plan을 JSON으로 읽고, stale plan 만들기

```bash
"$TERRAFORM" plan -input=false -no-color -var=revision=3 -out=r3.tfplan > /dev/null
"$TERRAFORM" show -json r3.tfplan | jq -r '.resource_changes[] | "\(.address)  \(.change.actions | join(","))"'
"$TERRAFORM" show -json r3.tfplan | jq '.resource_changes[] | select(.address | test("ingest")) | .change.after_unknown'
"$TERRAFORM" show -json r3.tfplan | jq '{format_version, terraform_version, applyable, errored}'
```

예상 출력:

<!-- lab: expect -->
```text
module.contract.terraform_data.component["ingest"]  update
module.contract.terraform_data.component["serve"]  update
module.contract.terraform_data.unit  delete,create
{
  "input": {
    "unit_name": true
  },
  "output": true
}
{
  "format_version": "1.2",
  "terraform_version": "1.16.5",
  "applyable": true,
  "errored": false
}
```

교체는 `delete,create` 두 동작의 배열입니다. 정책 스크립트에서 `actions == ["update"]` 같은 문자열 비교만 하면 교체를 놓칩니다. 이제 다른 사람이 먼저 apply한 상황을 만듭니다.

```bash
"$TERRAFORM" apply -input=false -no-color -auto-approve -var=revision=4 > /dev/null
"$TERRAFORM" apply -input=false -no-color r3.tfplan 2>&1 | sed -n '/Error/,/created/p'
```

예상 출력:

<!-- lab: expect -->
```text
Error: Saved plan is stale

The given plan file can no longer be applied because the state was changed by
another operation after the plan was created.
```

plan을 새로 만들고 다시 검토해야 합니다.

### LAB 3-6. sensitive는 화면만 가린다

```bash
mkdir -p "$IAC_RUN/tf-lab/sensitive" && cd "$IAC_RUN/tf-lab/sensitive"
cat > main.tf <<'EOF'
variable "db_password" {
  type      = string
  sensitive = true
  default   = "lab-only-not-a-secret"
}

resource "terraform_data" "db" {
  input = {
    user     = "app"
    password = var.db_password
  }
}

output "db_password" {
  value     = var.db_password
  sensitive = true
}
EOF
"$TERRAFORM" init -input=false -no-color > /dev/null
"$TERRAFORM" apply -input=false -no-color -auto-approve | grep -E 'password|db_password'
"$TERRAFORM" output
"$TERRAFORM" output -raw db_password; echo
grep -c 'lab-only-not-a-secret' terraform.tfstate
jq -c '.resources[0].instances[0].sensitive_attributes' terraform.tfstate
```

예상 출력:

<!-- lab: expect -->
```text
          + password = (sensitive value)
  + db_password = (sensitive value)
db_password = <sensitive>
db_password = <sensitive>
lab-only-not-a-secret
3
[[{"type":"get_attr","value":"input"},{"type":"get_attr","value":"password"}]]
```

화면에는 가려졌지만 `-raw`로 바로 꺼낼 수 있고, state 파일에는 평문으로 3번 들어 있습니다. state를 읽을 수 있는 사람은 비밀을 읽을 수 있습니다.

state에 아예 남기지 않으려면 `ephemeral` 변수를 씁니다. 대신 state에 저장되는 속성에는 넣을 수 없습니다.

```bash
cat > main.tf <<'EOF'
variable "token" {
  type      = string
  ephemeral = true
  default   = "lab-ephemeral"
}

resource "terraform_data" "t" {
  input = var.token
}
EOF
"$TERRAFORM" validate -no-color 2>&1 | sed -n '/Error/,$p'
```

예상 출력:

<!-- lab: expect -->
```text
Error: Invalid use of ephemeral value

  with terraform_data.t,
  on main.tf line 8, in resource "terraform_data" "t":
   8:   input = var.token

Ephemeral values are not valid for "input", because it is not a write-only
attribute and must be persisted to state.
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| state에 비밀이 평문으로 저장 | state 파일·백업을 읽으면 비밀 노출 | 암호화·접근 제어되는 원격 backend, Git 커밋 금지, 가능하면 ephemeral·write-only |
| local backend 잠금은 같은 컴퓨터 안에서만 의미 | 두 사람이 각자 PC에서 실행하면 막지 못함 | 팀은 잠금을 지원하는 원격 backend 사용 |
| 잠금 지원은 backend마다 다름 | 잠금 없는 backend에서는 동시 실행 시 장부 손상 | backend 문서에서 locking 지원 확인 |
| `force-unlock`은 살아 있는 작업도 풀어 버림 | 두 작업이 같이 써서 장부 꼬임 | `Who`·`Created`로 주인 확인, 끝난 게 확실할 때만 |
| 저장된 plan에도 비밀이 들어 있음 | plan 파일 유출 = 비밀 유출 | CI artifact 접근 제한, 적용 후 삭제 |
| plan과 apply 사이 실제 시스템은 바뀔 수 있음 | 승인 내용과 다른 결과 | plan 유효 시간을 짧게, 오래되면 다시 plan |
| apply는 전체가 한 번에 성공/실패하지 않음 | 중간 실패 시 일부만 반영 | 실패 후 바로 plan으로 남은 차이 확인 (06강) |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `Error acquiring the state lock` | Lock Info의 `Who`·`Created`·`Operation`. 그 작업이 아직 도는지 |
| `Saved plan is stale` | plan 이후 누가 apply했는지. 새로 plan 후 재검토 |
| plan의 change 수와 apply 결과가 다름 | plan에 unknown(`known after apply`)이 있었는지 |
| state에 없는데 실제로는 있는 객체 | 다른 state가 관리 중인지, import 필요(04강) |
| `terraform.tfstate`를 실수로 덮어씀 | `terraform.tfstate.backup`, 원격 backend의 버전 기록 |
| output이 `<sensitive>`로만 보임 | `terraform output -raw 이름` 또는 `-json` |

## 8. 공식 문서·소스로 더 보기

- state: [Purpose of state](https://developer.hashicorp.com/terraform/language/state/purpose) · [Locking](https://developer.hashicorp.com/terraform/language/state/locking) · [Backend 설정](https://developer.hashicorp.com/terraform/language/backend) · [Workspaces](https://developer.hashicorp.com/terraform/language/state/workspaces)
- plan JSON: [JSON output format](https://developer.hashicorp.com/terraform/internals/json-format)
- 민감 값: [Manage sensitive data](https://developer.hashicorp.com/terraform/language/manage-sensitive-data)
- 소스: `internal/states/statemgr`(잠금·스냅샷), `internal/plans/planfile`(저장된 plan) — [소스 지도](../source-reading.md)

## 확인 문제

1. 변경 없는 plan을 여러 번 실행하면 serial은 어떻게 되나요?
2. 잠금 오류가 났습니다. `force-unlock` 전에 확인할 것은?
3. 저장된 plan이 "stale"로 거부되는 조건은?
4. `sensitive = true`를 주면 state 파일에서 값이 암호화되나요?
5. plan의 `actions`가 `["delete","create"]`입니다. 무슨 뜻인가요?

<details><summary>답 보기</summary>

1. 그대로입니다. 장부를 쓰지 않기 때문입니다.
2. Lock Info의 `Who`·`Created`·`Operation`으로 누가 무엇을 하는 중인지, 그 프로세스가 정말 끝났는지 확인합니다. 살아 있으면 기다리거나 `-lock-timeout`을 씁니다.
3. plan을 만든 뒤 다른 작업이 같은 state를 바꿨을 때입니다(serial/lineage가 plan 당시와 다름).
4. 아닙니다. 화면 출력만 가립니다. state에는 평문이고 `sensitive_attributes`에 경로만 표시됩니다.
5. 교체(replace)입니다. 먼저 지우고 새로 만듭니다. `create_before_destroy`면 `["create","delete"]`가 됩니다(04강).

</details>

---

[← 02 그래프와 provider](02-graph-provider.md) · [학습 순서·지원 범위](../learning-path.md) · [다음: 04 모듈과 lifecycle →](04-modules-lifecycle.md)
