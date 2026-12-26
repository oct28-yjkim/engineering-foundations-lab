# 06. 배포 파이프라인·복구 딥다이브 — 검토한 계획만 적용하고, 중간에 실패하면 state부터 본다

[← 이전 강의](05-testing-drift.md) · [학습 순서·지원 범위](../learning-path.md) · [다음 강의 →](07-research-capstone.md)

[과정](../curriculum.md) · [Terragrunt 확장](../../terragrunt/README.md) · [공식: 자동화 가이드](https://developer.hashicorp.com/terraform/tutorials/automation/automate-terraform)

`apply`가 중간에 실패해도 앞에서 성공한 변경은 남습니다. 배포 전에는 `plan -out`으로 저장한 계획을 검토해 그대로 적용하고, 실패한 뒤에는 **state에 기록된 변경**을 확인한 다음 남은 작업을 다시 계획합니다.

이 강의를 마치면:

- `-detailed-exitcode`의 0/1/2로 분기하는 배포 스크립트를 직접 만들고, 삭제가 섞인 계획을 자동으로 멈춥니다.
- 오래된(stale) plan 파일 적용, 중간 실패, state lock 충돌을 실제로 재현합니다.
- `state list/show/pull/mv/rm/push`, `terraform.tfstate.backup`, `-replace`, `import`로 복구하는 방법과 각각의 위험을 설명합니다.

<a id="tf11"></a>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| saved plan (`-out`) | 결재받은 작업 지시서 | 변경 계획과 그 시점의 state, 설정을 함께 저장한 파일입니다. `apply`에 이 파일을 주면 검토한 계획을 실행합니다. |
| `-detailed-exitcode` | 신호등 | 계획 결과를 종료 코드로 구분합니다. 0은 변경 없음, 1은 오류, 2는 변경 있음을 뜻합니다. |
| stale plan | 유통기한 지난 지시서 | 계획을 저장한 뒤 state가 바뀌면 Terraform은 그 계획의 적용을 거부합니다. |
| 부분 실패 | 이사 도중 트럭 고장 | 일부 리소스만 만들어진 채 apply가 멈춤. 자동 되돌리기 없음 |
| state lock | 회의실 사용 중 팻말 | 한 번에 한 명만 state를 쓰도록 잠금. local은 파일 잠금, S3·GCS 등은 backend별 방식 |
| `force-unlock` | 팻말 강제로 떼기 | 남은 잠금 해제. 실제로 작업 중인 사람이 있으면 state가 망가짐 |
| `terraform.tfstate.backup` | 직전 저장본 | local backend가 state를 쓸 때마다 바로 앞 버전을 남김 |
| state 수술 (`mv`/`rm`) | 장부 정정 | 실제 자원은 그대로 두고 장부(state)의 주소만 바꾸거나 지움 |
| `-replace` | 강제 교체 주문 | 설정 변화가 없어도 특정 리소스를 지우고 새로 만들도록 계획 |

## 2. 구조

**그림 6-1. 논리 구조: 배포 파이프라인의 판단 순서**

```mermaid
flowchart LR
    DEV["코드 변경"] --> FMT["fmt -check"]
    FMT --> VAL["validate"]
    VAL --> PLAN["plan -detailed-exitcode -out"]
    PLAN -- 0 --> DONE["배포 없음"]
    PLAN -- 1 --> STOP["중단"]
    PLAN -- 2 --> GATE{"show -json 정책 검사"}
    GATE -- 삭제/교체 있음 --> HUMAN["사람 승인"]
    GATE -- 생성/수정만 --> APPLY
    HUMAN --> APPLY["apply 저장된 plan"]
    APPLY -- 성공 --> VERIFY["재계획 exit 0 확인"]
    APPLY -- 실패 --> RECOVER["state list/show로 현황 파악 후 재계획"]
```

**그림 6-2. 물리 구조: CI 러너, plan 아티팩트, 원격 state의 위치**

```mermaid
flowchart TB
    DEVPC["개발자 PC<br/>git push"]
    subgraph CI["CI 러너 (VM·컨테이너, 작업마다 새로 만듦)"]
        JOB["terraform plan / apply 작업"]
        WS[("작업 폴더<br/>errored.tfstate가 남을 수 있음")]
    end
    ART[("CI 아티팩트 저장소<br/>tfplan (비밀 포함)")]
    APPROVER["승인자<br/>삭제·교체가 있을 때"]
    subgraph BACKEND["원격 backend"]
        ST[("state + 버전 기록")]
        LK[("잠금")]
    end
    API["클라우드 API"]
    DEVPC -->|"트리거"| JOB
    JOB -->|"plan 업로드"| ART
    APPROVER -.->|"승인"| JOB
    JOB -->|"같은 plan 내려받아 apply"| ART
    JOB -->|"잠금·읽기·쓰기"| ST
    JOB -->|"잠금"| LK
    JOB -->|"쓰기 실패 시 저장"| WS
    JOB -->|"생성·수정·삭제"| API
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class JOB proc
    class WS,ART,ST,LK store
    class APPROVER ctrl
    class DEVPC,API ext
```

| 단계 | 사용하는 것 | 막는 실수 |
| --- | --- | --- |
| fmt / validate | 설정 파일 | 문법·참조 오류, 리뷰 잡음 |
| plan -out | state + provider 읽기 | 검토한 것과 다른 내용이 적용되는 것 |
| 정책 검사 | `terraform show -json` + jq | 삭제·교체를 사람이 못 보고 지나가는 것 |
| apply plan 파일 | 저장된 plan | 승인 후 state가 바뀐 경우(stale이면 거부) |
| 재계획 | 같은 입력 | 적용이 반쯤 끝났는데 성공으로 착각하는 것 |

## 3. 동작 흐름: 적용 중 실패하면 무엇이 남나

**그림 6-3a. 동작 흐름: 앞선 리소스의 성공 기록**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant C as Terraform Core
    participant L as state lock
    participant P as provider
    participant S as state 파일
    U->>C: apply
    C->>L: 잠금 획득 (다른 apply가 있으면 여기서 실패)
    C->>P: network 생성
    P-->>C: 성공
    C->>S: network 기록
```

네트워크 생성 결과가 상태 파일에 기록됐습니다. 이후 작업이 실패해도 이 기록은 남습니다.

**그림 6-3b. 동작 흐름: 다음 작업의 실패와 재실행 범위**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant C as Terraform Core
    participant L as state lock
    participant P as provider
    participant S as state 파일
    C->>P: database 생성
    P-->>C: 성공 (그러나 postcondition 실패)
    C->>S: database 기록 (이미 만들어졌으므로)
    Note over C: app은 database에 의존하므로 건너뜀
    C->>L: 잠금 해제
    C-->>U: Error, exit 1
    U->>C: 원인 수정 후 다시 plan
    C-->>U: 남은 app만 create
```

- **Terraform은 트랜잭션이 아닙니다.** 성공한 리소스는 성공한 대로 state에 쓰고, 실패한 곳에서 멈춥니다. 다시 plan하면 "남은 작업"만 나옵니다.
- **state 쓰기가 실패하면**(디스크 가득, 원격 backend 끊김) Terraform은 작업 폴더에 `errored.tfstate`를 남깁니다. 이 파일은 지우지 말고 `terraform state push errored.tfstate`로 올립니다.
- **잠금은 state를 지키는 것**이지 실제 자원을 지키는 것이 아닙니다. 콘솔에서 누가 바꾸는 것은 막지 못합니다.

## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 형식 검사 | `terraform fmt -check -recursive` |
| 계획 저장 + 신호 | `terraform plan -detailed-exitcode -out=ci.tfplan` |
| 계획을 JSON으로 | `terraform show -json ci.tfplan \| jq '.resource_changes[].change.actions'` |
| 저장된 계획 적용 | `terraform apply ci.tfplan` |
| state 목록·상세 | `terraform state list`, `terraform state show <주소>` |
| state 사본 받기 | `terraform state pull > backup.tfstate` |
| 주소 바꾸기 | `terraform state mv <옛 주소> <새 주소>` (설정으로 하려면 `moved` 블록, 04강) |
| 관리 대상에서 빼기 | `terraform state rm <주소>` (실제 자원은 남음) |
| state 올리기 | `terraform state push <파일>` (serial이 낮으면 거부, `-force`로 강제) |
| 강제 교체 | `terraform plan -replace=<주소>` |
| 잠금 대기 | `terraform plan -lock-timeout=60s` |
| 남은 잠금 해제 | `terraform force-unlock <LOCK_ID>` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　승인한 계획과 실행 중단 위치 → 재시작 전에 확인할 상태

1. **Skydive에 요청** “이 실습에서 ‘승인한 계획과 실행 중단 위치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 디렉터리와 상태 파일 위치를 확인하고 첫 명령 묶음을 실행하세요. 변경 대상과 범위를 설명한 뒤 다음 단계로 가세요. 첫 실습은 ‘LAB 6-1. 배포 스크립트 만들기’입니다.
3. **결과 확인** **재시작 전에 확인할 상태**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** -detailed-exitcode가 2를 돌려줬습니다. 바로 apply해도 될까요? 무엇을 더 확인해야 하나요?

실행기 계획 · 출력 대조 9 / 실행 후 직접 확인 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[환경 준비](../../shared/environment.md)의 새 실습 사본에서 `$IAC_RUN`, `$TERRAFORM`이 설정된 bash 터미널로 진행합니다. 모든 리소스는 내장 `terraform_data`입니다.

### LAB 6-1. 배포 스크립트 만들기

기본 fixture의 `main.tf`만 옆 폴더로 복사해 씁니다(모듈 상대 경로가 그대로 맞습니다).

```bash
mkdir -p "$IAC_RUN/provisioning/terraform/labs/pipeline"
cd "$IAC_RUN/provisioning/terraform/labs/pipeline"
cp ../local/main.tf .
cat > pipeline.sh <<'EOF'
#!/usr/bin/env bash
# 사용법: TERRAFORM=... ./pipeline.sh [추가 plan 인자...]
set -u
TF=${TERRAFORM:-terraform}

"$TF" fmt -check -recursive || { echo "STOP: fmt 필요 (terraform fmt 실행)"; exit 1; }
"$TF" init -input=false -no-color >/dev/null || { echo "STOP: init 실패"; exit 1; }
"$TF" validate -no-color >/dev/null || { echo "STOP: validate 실패"; exit 1; }

"$TF" plan -input=false -no-color -detailed-exitcode -out=ci.tfplan "$@" >plan.log
code=$?
case $code in
  0) echo "RESULT: 변경 없음 - 배포할 것이 없습니다"; exit 0 ;;
  1) echo "STOP: plan 오류"; tail -20 plan.log; exit 1 ;;
  2) echo "RESULT: 변경 있음 - 검토 필요" ;;
esac

"$TF" show -json ci.tfplan > ci.json
jq -r '.resource_changes[] | select(.change.actions != ["no-op"])
       | "\(.change.actions | join("/"))\t\(.address)"' ci.json
deletes=$(jq '[.resource_changes[] | select(.change.actions | index("delete"))] | length' ci.json)
if [ "$deletes" -gt 0 ]; then
  echo "GATE: 삭제/교체 ${deletes}건 - 사람 승인 없이는 적용하지 않습니다"
  exit 3
fi
echo "GATE: 생성/수정만 있음 - 'terraform apply ci.tfplan'으로 적용 가능"
EOF
chmod +x pipeline.sh
TERRAFORM=$TERRAFORM ./pipeline.sh; echo "exit=$?"
```

예상 출력(실측):

<!-- lab: expect -->
```text
RESULT: 변경 있음 - 검토 필요
create	module.contract.terraform_data.component["ingest"]
create	module.contract.terraform_data.component["serve"]
create	module.contract.terraform_data.unit
GATE: 생성/수정만 있음 - 'terraform apply ci.tfplan'으로 적용 가능
exit=0
```

검토했으니 그 plan 파일을 적용하고, 나머지 세 갈래도 확인합니다.

```bash
"$TERRAFORM" apply -input=false -no-color ci.tfplan | tail -1
TERRAFORM=$TERRAFORM ./pipeline.sh; echo "exit=$?"
TERRAFORM=$TERRAFORM ./pipeline.sh -var=revision=2; echo "exit=$?"
echo 'variable "x"   {}' >> main.tf
TERRAFORM=$TERRAFORM ./pipeline.sh; echo "exit=$?"
sed -i '$d' main.tf
```

예상 출력(실측, ID는 매번 다름):

<!-- lab: expect -->
```text
unit_id = "d5f0bb60-623a-7c14-958e-bc40592a72c6"
RESULT: 변경 없음 - 배포할 것이 없습니다
exit=0
RESULT: 변경 있음 - 검토 필요
update	module.contract.terraform_data.component["ingest"]
update	module.contract.terraform_data.component["serve"]
delete/create	module.contract.terraform_data.unit
GATE: 삭제/교체 1건 - 사람 승인 없이는 적용하지 않습니다
exit=3
main.tf
STOP: fmt 필요 (terraform fmt 실행)
exit=1
```

교체는 JSON에서 `["delete","create"]`(먼저 지우고 생성) 또는 `["create","delete"]`(`create_before_destroy`)로 나옵니다. 그래서 정책은 `index("delete")`처럼 **배열 안에 delete가 있는지**로 검사합니다. 마지막 출력의 `main.tf`는 fmt가 고쳐야 할 파일 이름입니다.

### LAB 6-2. 오래된 plan 파일은 거부된다

```bash
"$TERRAFORM" plan -no-color -input=false -var=revision=2 -out=old.tfplan >/dev/null
"$TERRAFORM" apply -no-color -input=false -auto-approve -var=revision=3 | tail -1
"$TERRAFORM" apply -no-color -input=false old.tfplan 2>&1 | head -5
```

예상 출력(실측):

<!-- lab: expect -->
```text
unit_id = "94fd0de4-bfdf-903a-c77a-ea6c75f35c4d"

Error: Saved plan is stale

The given plan file can no longer be applied because the state was changed by
another operation after the plan was created.
```

plan 파일에는 만들 때의 state가 들어 있어서, 그 사이 다른 apply가 state를 바꾸면 적용을 거부합니다. 승인된 plan이 거부되면 **새로 plan하고 다시 검토**합니다.

<a id="tf12"></a>

### LAB 6-3. 중간 실패 재현과 이어서 적용하기

```bash
mkdir -p "$IAC_RUN/tf-lab/recover" && cd "$IAC_RUN/tf-lab/recover"
cat > main.tf <<'EOF'
variable "id_prefix" {
  type    = string
  default = ""
}

resource "terraform_data" "network" {
  input = "net-1"
}

resource "terraform_data" "database" {
  input = terraform_data.network.output
  lifecycle {
    postcondition {
      condition     = startswith(self.id, var.id_prefix)
      error_message = "database ID가 기대한 접두사로 시작하지 않습니다."
    }
  }
}

resource "terraform_data" "app" {
  input = terraform_data.database.id
}
EOF
"$TERRAFORM" init -no-color >/dev/null
"$TERRAFORM" apply -auto-approve -no-color -var=id_prefix=zzz 2>&1 | grep -E 'Creat|Error:'
"$TERRAFORM" state list
```

예상 출력(실측):

<!-- lab: expect -->
```text
terraform_data.network: Creating...
terraform_data.network: Creation complete after 0s [id=4e637d29-c9d8-f547-453c-dba829eafc95]
terraform_data.database: Creating...
terraform_data.database: Creation complete after 0s [id=fd294df9-acd0-fee2-1e8d-f44a9a9a2753]
Error: Resource postcondition failed
terraform_data.database
terraform_data.network
```

database는 만들어진 뒤 검사에 걸렸기 때문에 **state에 남았고**, app은 시작도 못 했습니다. 원인(잘못된 접두사)을 없애고 다시 계획합니다.

```bash
"$TERRAFORM" plan -no-color -detailed-exitcode 2>&1 | grep -E '^  #|Plan:'; echo "exit=${PIPESTATUS[0]}"
"$TERRAFORM" apply -auto-approve -no-color 2>&1 | grep -E 'Apply complete'
```

예상: `# terraform_data.app will be created`, `Plan: 1 to add, 0 to change, 0 to destroy.`, `exit=2`, 그리고 `Apply complete! Resources: 1 added`. 이미 있는 두 리소스는 다시 만들지 않습니다.

### LAB 6-4. state 들여다보기와 backup 파일

```bash
ls
jq '{serial, lineage, resources: (.resources | length)}' terraform.tfstate
jq '{serial, resources: (.resources | length)}' terraform.tfstate.backup
"$TERRAFORM" state show -no-color terraform_data.app
```

예상 출력(실측, 값은 다름):

<!-- lab: expect -->
```text
main.tf
terraform.tfstate
terraform.tfstate.backup
{
  "serial": 5,
  "lineage": "9ab74a5b-6620-e940-9f80-732462da97a1",
  "resources": 3
}
{
  "serial": 3,
  "resources": 2
}
# terraform_data.app:
resource "terraform_data" "app" {
    id     = "83b682a9-fcf4-3f7d-96ce-433a22cd1a57"
    input  = "fd294df9-acd0-fee2-1e8d-f44a9a9a2753"
    output = "fd294df9-acd0-fee2-1e8d-f44a9a9a2753"
}
```

`serial`은 state를 쓸 때마다 올라가는 번호, `lineage`는 이 state의 족보 ID입니다. backup은 **바로 앞 저장본 하나**뿐이라 몇 단계 전으로 돌아갈 수는 없습니다. 원격 backend(S3 등)에서는 이 파일 대신 버킷 버전 관리를 켜 둡니다.

### LAB 6-5. state 수술과 되돌리기

수술 전에는 반드시 사본을 받습니다.

```bash
"$TERRAFORM" state pull > before-surgery.tfstate
"$TERRAFORM" state mv -no-color terraform_data.app terraform_data.web
"$TERRAFORM" plan -no-color 2>&1 | grep -E '^  #|Plan:'
```

예상 출력(실측):

<!-- lab: expect -->
```text
Move "terraform_data.app" to "terraform_data.web"
Successfully moved 1 object(s).
  # terraform_data.app will be created
  # terraform_data.web will be destroyed
  # (because terraform_data.web is not in configuration)
Plan: 1 to add, 0 to change, 1 to destroy.
```

**state만 바꾸고 설정을 안 바꾸면** 옛 이름은 새로 만들고 새 이름은 지우려 합니다. 설정도 맞춰야 변경 없음이 됩니다. 이 실수를 막으려고 실무에서는 `moved` 블록(04강)을 씁니다.

```bash
sed -i 's/resource "terraform_data" "app"/resource "terraform_data" "web"/' main.tf
"$TERRAFORM" plan -no-color -detailed-exitcode >/dev/null; echo "exit=$?"
"$TERRAFORM" state rm -no-color terraform_data.web
"$TERRAFORM" plan -no-color 2>&1 | grep -E '^  #|Plan:'
```

예상: `exit=0`, 그다음 `Removed terraform_data.web`, `# terraform_data.web will be created`. `state rm`은 장부에서만 지웁니다. 클라우드 자원이었다면 실제 자원은 그대로 남아 **같은 것을 하나 더 만들게** 됩니다.

사본으로 되돌립니다.

```bash
"$TERRAFORM" state push -no-color before-surgery.tfstate; echo "exit=$?"
"$TERRAFORM" state push -force before-surgery.tfstate; echo "exit=$?"
sed -i 's/resource "terraform_data" "web"/resource "terraform_data" "app"/' main.tf
"$TERRAFORM" state list
"$TERRAFORM" plan -no-color -detailed-exitcode >/dev/null; echo "exit=$?"
```

예상 출력(실측):

<!-- lab: expect -->
```text
Failed to write state: cannot import state with serial 5 over newer state with serial 7
exit=1
exit=0
terraform_data.app
terraform_data.database
terraform_data.network
exit=0
```

`state push`는 **serial이 더 낮은(오래된) state를 거부**합니다. 누가 그 사이에 쓴 내용을 덮어쓰지 않도록 막는 장치입니다. 다른 writer가 없다는 것을 확인한 뒤에만 `-force`를 씁니다.

`state rm`으로 빠진 자원을 사본 없이 되찾으려면 `import`로 ID를 다시 연결합니다. `terraform import terraform_data.app <ID>`를 해 보면 ID만 연결되고 `input`은 비어 있어, 다음 plan에서 update가 나옵니다. import는 "누구 것인지"만 되찾고 속성은 provider가 읽어 오는 만큼만 채워집니다.

### LAB 6-6. 강제 교체

```bash
"$TERRAFORM" plan -no-color -replace=terraform_data.database 2>&1 | grep -E '^  #|Plan:'
```

예상 출력(실측):

<!-- lab: expect -->
```text
  # terraform_data.app will be updated in-place
  # terraform_data.database will be replaced, as requested
Plan: 1 to add, 1 to change, 1 to destroy.
```

설정은 그대로지만 database를 새로 만들고, 그 ID를 쓰는 app이 따라서 바뀝니다. 실제 서버가 망가졌는데 설정상으로는 멀쩡해 보일 때 씁니다(예전 `terraform taint`의 대체).

### LAB 6-7. state lock 충돌

느린 apply를 하나 띄우고, 그 사이에 다른 plan을 실행합니다. `local-exec`는 Terraform에 내장된 provisioner라 다운로드가 없습니다.

```bash
mkdir -p "$IAC_RUN/tf-lab/lock" && cd "$IAC_RUN/tf-lab/lock"
cat > main.tf <<'EOF'
resource "terraform_data" "slow" {
  triggers_replace = timestamp()
  provisioner "local-exec" {
    command = "sleep 20"
  }
}
EOF
"$TERRAFORM" init -no-color >/dev/null
"$TERRAFORM" apply -auto-approve -no-color > apply.log 2>&1 &
sleep 4
"$TERRAFORM" plan -no-color 2>&1 | head -10; echo "exit=${PIPESTATUS[0]}"
```

예상 출력(실측):

<!-- lab: expect -->
```text
Error: Error acquiring the state lock

Error message: resource temporarily unavailable
Lock Info:
  ID:        1ac2fb02-9331-2aff-64cf-8e849899da48
  Path:      terraform.tfstate
  Operation: OperationTypeApply
  Who:       root@vm
  Version:   1.16.5
exit=1
```

`head -20`으로 늘리면 `Created:`(잠금 시각) 줄까지 보입니다. 잠금 정보에 **누가(Who), 무엇을(Operation), 언제(Created)** 하는지 나옵니다. 기다리면 되는 상황이므로 대기 옵션을 씁니다.

```bash
"$TERRAFORM" plan -no-color -lock-timeout=60s 2>&1 | grep -E 'Acquiring|Plan:'
wait; tail -1 apply.log
```

예상: `Acquiring state lock. This may take a few moments...` 후 apply가 끝나면 `Plan: 1 to add, 0 to change, 1 to destroy.`(timestamp 때문에 매번 교체), 그리고 `Apply complete! ...`.

`force-unlock <ID>`는 **Who의 프로세스가 정말 죽었는지 확인한 뒤에만** 씁니다. local backend는 OS 파일 잠금이라 프로세스가 죽으면 잠금도 풀립니다. S3·Consul 같은 원격 backend에서는 CI 작업이 강제 종료되면 잠금 기록이 남을 수 있어 그때 force-unlock이 필요합니다.

### 정리

```bash
rm -rf "$IAC_RUN/tf-lab/recover" "$IAC_RUN/tf-lab/lock" "$IAC_RUN/provisioning/terraform/labs/pipeline"
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| apply는 되돌리지 않음 | 중간 실패 시 일부 자원만 존재 | 실패 후 바로 `state list` + 재계획. 롤백은 "이전 설정으로 새 plan" |
| plan 파일에 state·설정 사본이 들어 있음 | 비밀 값이 그대로 담긴 파일이 CI 아티팩트로 남음 | 아티팩트 접근 제한, 짧은 보존 기간, 적용 후 삭제 |
| plan 파일은 같은 버전·같은 폴더 조건 필요 | 다른 Terraform 버전·provider로 적용하면 거부 | plan과 apply를 같은 이미지·같은 lock 파일로 실행 |
| 승인 후 바깥 세상이 바뀔 수 있음 | stale 검사는 state 변경만 잡고 콘솔 변경은 못 잡음 | 승인 유효 기간을 짧게, 오래된 승인은 재계획 |
| backup은 직전 1개뿐(local) | 두 단계 이상 전으로는 못 돌아감 | 수술 전 `state pull` 사본, 원격 backend 버전 관리 |
| `state rm`은 실제 자원을 지우지 않음 | 다음 apply가 같은 자원을 하나 더 만듦 | 정말 관리에서 뺄 때만, 설정에서도 제거하거나 `removed` 블록 사용 |
| `-lock=false` | 동시에 두 명이 쓰면 state가 덮어써짐 | 쓰지 않음. 대기는 `-lock-timeout` |
| `-target` 남용 | 의존 관계 일부만 적용되어 state와 설정이 어긋남 | 장애 대응 같은 예외에만, 끝나면 전체 plan으로 확인 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `Saved plan is stale` | 다른 apply가 끼어들었는지. 새로 plan하고 다시 검토 |
| `Error acquiring the state lock` | Lock Info의 Who·Operation·Created. 진행 중이면 `-lock-timeout`으로 대기 |
| 잠금이 몇 시간째 안 풀림 | 해당 CI 작업·프로세스가 살아 있는지 확인 후 `force-unlock <ID>` |
| apply 실패 후 다시 plan하니 예상보다 적음 | 정상. 성공한 리소스는 이미 state에 있음(`state list`) |
| `errored.tfstate` 파일이 생김 | state 저장 실패. 지우지 말고 원인 해결 후 `state push errored.tfstate` |
| `cannot import state with serial N over newer state` | 올리려는 파일이 오래됨. 최신 state와 비교 후, 다른 writer가 없을 때만 `-force` |
| state 수술 후 plan에 create+destroy | 설정 이름과 state 주소가 다름. 설정도 같이 바꾸거나 `moved` 블록 사용 |

## 8. 소스·공식 문서로 더 보기

- [plan](https://developer.hashicorp.com/terraform/cli/commands/plan)·[apply](https://developer.hashicorp.com/terraform/cli/commands/apply)·[자동화에서 실행하기](https://developer.hashicorp.com/terraform/tutorials/automation/automate-terraform)
- [state 명령](https://developer.hashicorp.com/terraform/cli/commands/state)·[state push](https://developer.hashicorp.com/terraform/cli/commands/state/push)·[force-unlock](https://developer.hashicorp.com/terraform/cli/commands/force-unlock)·[locking](https://developer.hashicorp.com/terraform/language/state/locking)
- [-replace](https://developer.hashicorp.com/terraform/cli/commands/plan#replace-address)·[import](https://developer.hashicorp.com/terraform/cli/commands/import)·[JSON 출력 형식](https://developer.hashicorp.com/terraform/internals/json-format)
- 소스(v1.16.5): [backend/local/backend_apply.go](https://github.com/hashicorp/terraform/blob/ef47237fd0e03d6e93bdc510b526287f06e94c03/internal/backend/local/backend_apply.go)의 `opApply`·`backupStateForError`(errored.tfstate), [statemgr/filesystem.go](https://github.com/hashicorp/terraform/blob/ef47237fd0e03d6e93bdc510b526287f06e94c03/internal/states/statemgr/filesystem.go)의 `Lock`·`WriteState`

## 확인 문제

1. `-detailed-exitcode`가 2를 돌려줬습니다. 바로 apply해도 될까요? 무엇을 더 확인해야 하나요?
2. 승인받은 plan 파일을 적용하려는데 `Saved plan is stale`이 나왔습니다. 무슨 뜻이고 어떻게 해야 하나요?
3. apply가 세 리소스 중 두 번째에서 실패했습니다. 첫 번째 리소스는 어떻게 되나요?
4. 클라우드 자원을 `terraform state rm`한 뒤 그대로 apply하면 무슨 일이 생길까요?
5. lock 오류가 났을 때 `force-unlock`을 하기 전에 반드시 확인할 것은?

<details><summary>답 보기</summary>

1. 2는 "변경이 있다"는 뜻일 뿐입니다. `show -json`으로 어떤 주소에 어떤 action(특히 delete가 들어간 교체)이 있는지 확인하고, 검토한 그 plan 파일만 적용합니다.
2. plan 이후 다른 작업이 state를 바꿨습니다. 그 plan 파일은 버리고 새로 plan해서 다시 검토합니다.
3. 자동으로 지워지지 않습니다. 성공한 만큼 state에 기록되어 있고, 원인을 고친 뒤 다시 plan하면 남은 리소스만 계획됩니다.
4. state에서만 빠졌고 실제 자원은 남아 있으므로, Terraform은 같은 자원을 새로 하나 더 만들려고 합니다(이름 중복 오류 또는 중복 자원).
5. Lock Info의 Who·Operation에 해당하는 작업(사람·CI 작업)이 정말 끝났거나 죽었는지입니다. 살아 있는 작업의 잠금을 풀면 두 작업이 동시에 state를 써서 망가집니다.

</details>

---

[← 이전 강의](05-testing-drift.md) · [학습 순서·지원 범위](../learning-path.md) · [다음 강의 →](07-research-capstone.md)
