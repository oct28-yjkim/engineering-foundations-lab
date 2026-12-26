# 07. Terraform 내부 구조 딥다이브 — 명령 한 번이 소스 코드 어디를 지나가나, 그리고 2주 캡스톤

[← 이전 강의](06-delivery-recovery.md) · [학습 순서·지원 범위](../learning-path.md) · [평가·완료 확인 →](../assessment.md)

[과정](../curriculum.md) · [소스 지도](../source-reading.md) · [평가](../assessment.md) · [소스 v1.16.5](https://github.com/hashicorp/terraform/tree/ef47237fd0e03d6e93bdc510b526287f06e94c03)

`terraform plan`을 실행하면 Terraform은 설정과 저장된 상태를 읽고 작업 순서를 정한 뒤 필요한 정보를 프로바이더에 요청합니다. `TF_LOG=TRACE`로 상세 로그를 남겨 계획 파일이 만들어지기까지 각 단계를 소스 코드와 대조합니다.

이 강의를 마치면:

- plan 한 번의 단계를 TRACE 로그 줄과 소스 파일(v1.16.5, commit `ef47237f`)에 짝지어 설명합니다.
- saved plan 파일을 열어 무엇이 들어 있는지 확인하고, 내장 provider와 외부 provider가 실행되는 방식의 차이를 설명합니다.
- 작은 root module 하나로 "한 변경, 두 실패"를 재현·설명하는 2주 캡스톤을 진행합니다.

<a id="tf13"></a>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Core | 공사 총감독 | 설정과 state를 읽고 작업 순서와 변경 계획을 정하는 `terraform` 프로그램 본체입니다. |
| provider | 협력 업체 | Core와 gRPC로 통신하며 실제 서비스의 API를 호출하는 별도 프로그램입니다. |
| graph builder | 공정표 작성자 | 설정과 state에서 자원, 변수, 프로바이더 사이의 의존 관계를 찾아 작업 순서를 정합니다. |
| transformer | 공정표 수정 단계 | 그래프에 노드·edge를 하나씩 추가하는 작은 단계. 수십 개가 순서대로 실행 |
| walk | 공정 진행 | 그래프를 따라 노드를 실행. 서로 의존이 없으면 동시에(기본 10개) |
| walkValidate / walkPlan / walkApply | 공정 종류 | 같은 설정으로 목적별 그래프를 따로 만들어 걷는다 |
| state manager (statemgr) | 장부 관리인 | state를 읽고, 잠그고, 쓰는 부분. local은 파일 + OS 파일 잠금 |
| planfile | 결재 서류 봉투 | plan 결과 + 그 시점의 state·설정 사본을 담은 zip 파일 |
| tfplugin5/6 | 협력 업체와의 계약서 | Core와 provider 사이 gRPC 프로토콜 정의(.proto) |

## 2. 구조

**그림 7-1a. 논리 구조: 명령에서 실행 계획을 만들기까지**

```mermaid
flowchart TB
    C["internal/command<br/>plan.go · apply.go"] -->|"모듈 읽기"| H["internal/configs"]
    C -->|"opPlan · opApply"| B["internal/backend/local"]
    B -->|"잠금 · 읽기 · 쓰기"| S["internal/states/statemgr"]
    B -->|"실행"| T["internal/terraform<br/>Context.Plan · Apply"]
```

계획을 만드는 쪽은 `internal/plans`에 변경 목록을 담고, 저장을 요청하면 `plans/planfile`을 통해 파일로 씁니다.

**그림 7-1b. 논리 구조: 의존 관계를 따라 provider를 호출할 때**

```mermaid
flowchart TB
    B["계획 그래프 생성"] -->|"병렬 순회"| W["internal/dag"]
    W -->|"리소스별 실행"| P["internal/providers"]
    P -->|"gRPC"| G["외부 provider 프로세스"]
    P -->|"직접 호출"| I["내장 terraform_data"]
```

외부 provider는 별도 프로세스에서 실행됩니다. 내장 provider는 Terraform과 같은 프로세스에서 실행됩니다.

| 추적할 작업 | 소스 파일 또는 패키지 |
| --- | --- |
| 그래프 생성 | `graph_builder_plan.go`, `transform_*.go` |
| 계획과 적용 | `node_resource_plan_instance.go`, `node_resource_apply_instance.go` |
| 외부 provider 호출 | `internal/plugin6`의 `GRPCProvider` |
| 내장 provider 호출 | `internal/builtin/providers/terraform` |

**그림 7-2. 물리 구조: plan 한 번에 뜨는 프로세스와 파일**

```mermaid
flowchart TB
    subgraph PC["작업 PC"]
        subgraph TFP["terraform 프로세스 (Go)"]
            CORE["Core<br/>그래프 walk 고루틴 N개"]
            BUILTIN["builtin provider<br/>terraform_data"]
        end
        EXTP["외부 provider 프로세스<br/>terraform-provider-*"]
        ST[("terraform.tfstate<br/>flock 잠금")]
        PLAN[("plan 파일 (zip)<br/>tfplan · tfstate · tfconfig/")]
        LOG[("TF_LOG=trace 로그<br/>stderr")]
    end
    CORE -->|"함수 호출"| BUILTIN
    CORE -->|"gRPC (로컬 소켓)"| EXTP
    CORE -->|"잠금·읽기"| ST
    CORE -->|"-out 쓰기"| PLAN
    CORE -.->|"추적 기록"| LOG
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class CORE,BUILTIN,EXTP proc
    class ST,PLAN,LOG store
```

| 폴더(v1.16.5) | 하는 일 | 먼저 읽을 곳 |
| --- | --- | --- |
| `internal/command` | CLI 인자 처리, 화면 출력 | `plan.go`의 `PlanCommand.Run` |
| `internal/configs` | `.tf` 파일 → `Module`, 모듈 트리 → `Config` | `parser_config_dir.go`의 `LoadConfigDir`, `config_build.go`의 `BuildConfig` |
| `internal/backend/local` | 작업 실행 틀: 잠금 → state 읽기 → Core 호출 → 저장 | `backend_plan.go`의 `opPlan`, `backend_apply.go`의 `opApply` |
| `internal/states`, `statemgr` | state 자료구조, 파일 잠금·쓰기 | `state.go`의 `State`, `statemgr/filesystem.go`의 `Lock`·`WriteState` |
| `internal/terraform` | 그래프 만들기·걷기, 리소스별 계획·적용 | `context_plan.go`의 `Plan`·`planWalk`, `graph_builder_plan.go`의 `Steps` |
| `internal/dag` | 범용 그래프와 병렬 walker | `walk.go`의 `Walker` |
| `internal/providers`, `internal/plugin6` | provider 계약과 gRPC 클라이언트 | `provider.go`의 `Interface`, `grpc_provider.go`의 `PlanResourceChange` |
| `internal/plans`, `plans/planfile` | 변경 목록, plan 파일 읽기·쓰기 | `plan.go`, `planfile/writer.go`의 `Create` |
| `internal/moduletest` | `terraform test` 실행기 | `run.go`, `suite.go` |

## 3. 동작 흐름: `terraform plan -out` 한 번

**그림 7-3a. 동작 흐름: 설정 검사와 잠금 획득**

```mermaid
sequenceDiagram
    autonumber
    participant CMD as command (PlanCommand.Run)
    participant BE as backend/local (opPlan)
    participant SM as statemgr.Filesystem
    participant CTX as terraform.Context
    participant G as graph builder + dag walker
    CMD->>CMD: 인자 해석, configs로 .tf 읽기
    CMD->>BE: 작업 실행 요청
    BE->>SM: 잠금(fcntl flock) + 최신 snapshot 읽기
    BE->>CTX: Validate
    CTX->>G: walkValidate 그래프 만들고 걷기
```

검증을 통과한 설정을 바탕으로 각 리소스의 변경을 계산합니다.

**그림 7-3b. 동작 흐름: 리소스별 계획을 모아 파일로 저장**

```mermaid
sequenceDiagram
    autonumber
    participant BE as backend/local (opPlan)
    participant SM as statemgr.Filesystem
    participant CTX as terraform.Context
    participant G as graph builder + dag walker
    participant P as provider
    participant PF as planfile
    BE->>CTX: Plan
    CTX->>G: walkPlan 그래프 (transformer 수십 개)
    loop 리소스 노드마다 (의존 없으면 병렬)
        G->>P: ReadResource (refresh)
        G->>P: PlanResourceChange (무엇을 바꿀지)
    end
    CTX-->>BE: plans.Plan
    BE->>PF: plan 파일 쓰기 (plan + state + 설정 사본)
    BE->>SM: 잠금 해제
```

- **Core는 "무엇을 바꿀지"를 정하지 않습니다.** 리소스마다 provider의 `PlanResourceChange`에 "이전 상태, 원하는 설정"을 보내고, provider가 "이렇게 바뀐다(교체 필요 여부 포함)"를 돌려줍니다. 그래서 같은 설정 변경이라도 provider에 따라 update냐 replace냐가 달라집니다.
- **그래프는 목적마다 새로 만듭니다.** plan 한 번에 walkInit·walkValidate·walkPlan 그래프가 따로 만들어지는 것이 로그로 보입니다(LAB 7-1).
- **apply는 plan 파일을 다시 열어** apply 그래프를 만들고, 노드마다 `ApplyResourceChange`를 부른 뒤 state를 씁니다.

## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 단계별 내부 로그 | `TF_LOG=TRACE TF_LOG_PATH=trace.log terraform plan` |
| Core·provider 로그 분리 | `TF_LOG_CORE=TRACE`, `TF_LOG_PROVIDER=TRACE` |
| 의존 그래프(DOT) | `terraform graph`, `terraform graph -type=plan` |
| 동시 실행 수 | `terraform plan -parallelism=10` (기본 10) |
| 사용 provider | `terraform providers`, `terraform providers schema -json` |
| 버전·provider 선택 | `terraform version -json` |
| plan 파일 내부 | `python3 -c "import zipfile; ..."` (LAB 7-4) |
| 소스 받기 | `git clone --depth 1 --branch v1.16.5 https://github.com/hashicorp/terraform` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　설정 해석부터 적용까지의 순서 → 각 단계에서 확정되는 값

1. **Skydive에 요청** “이 실습에서 ‘설정 해석부터 적용까지의 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 디렉터리와 상태 파일 위치를 확인하고 첫 명령 묶음을 실행하세요. 변경 대상과 범위를 설명한 뒤 다음 단계로 가세요. 첫 실습은 ‘LAB 7-1. TRACE 로그로 단계 보기’입니다.
3. **결과 확인** **각 단계에서 확정되는 값**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** plan 한 번에 그래프가 몇 번 만들어지나요? 각각 무엇을 위한 것인가요?

실행기 계획 · 출력 대조 7 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[환경 준비](../../shared/environment.md)의 새 실습 사본에서 `$IAC_RUN`, `$TERRAFORM`이 설정된 bash 터미널로 진행합니다. 06강의 3단 의존 구성을 다시 만들어 씁니다.

```bash
mkdir -p "$IAC_RUN/tf-lab/engine" && cd "$IAC_RUN/tf-lab/engine"
cat > main.tf <<'EOF'
resource "terraform_data" "network" {
  input = "net-1"
}

resource "terraform_data" "database" {
  input = terraform_data.network.output
}

resource "terraform_data" "app" {
  input = terraform_data.database.id
}
EOF
"$TERRAFORM" init -no-color >/dev/null
"$TERRAFORM" apply -auto-approve -no-color | tail -1
```

예상: `Apply complete! Resources: 3 added, 0 changed, 0 destroyed.`

### LAB 7-1. TRACE 로그로 단계 보기

```bash
TF_LOG=TRACE TF_LOG_PATH=trace.log "$TERRAFORM" plan -no-color -out=t.tfplan >/dev/null
wc -l < trace.log
grep -oE 'backend/local: (starting Plan operation|requesting state lock.*)|statemgr.Filesystem: (locking|unlocking) [^ ]+ using fcntl flock|building graph for [a-zA-Z ]+|Starting graph walk: [a-zA-Z]+' trace.log
```

예상 출력(첫 줄은 trace.log 줄 수로 약 500줄이며 실행 환경마다 달라 `...`로 둠):

<!-- lab: expect -->
```text
...
backend/local: starting Plan operation
backend/local: requesting state lock for workspace "default"
statemgr.Filesystem: locking terraform.tfstate using fcntl flock
building graph for terraform dependencies
Starting graph walk: walkInit
building graph for walkValidate
Starting graph walk: walkValidate
building graph for walkPlan
Starting graph walk: walkPlan
statemgr.Filesystem: unlocking terraform.tfstate using fcntl flock
```

3절 시퀀스 그대로입니다. 잠금 → 그래프 3종(init·validate·plan) → 잠금 해제. 리소스 노드가 실제로 방문되는 순서도 볼 수 있습니다.

```bash
grep -oE 'vertex "[^"]+": starting visit \(\*?terraform\.[A-Za-z]+\)' trace.log | grep terraform_data | tail -6
```

예상 출력(실측):

<!-- lab: expect -->
```text
vertex "terraform_data.network (expand)": starting visit (*terraform.nodeExpandPlannableResource)
vertex "terraform_data.network": starting visit (*terraform.NodePlannableResourceInstance)
vertex "terraform_data.database (expand)": starting visit (*terraform.nodeExpandPlannableResource)
vertex "terraform_data.database": starting visit (*terraform.NodePlannableResourceInstance)
vertex "terraform_data.app (expand)": starting visit (*terraform.nodeExpandPlannableResource)
vertex "terraform_data.app": starting visit (*terraform.NodePlannableResourceInstance)
```

`(expand)` 노드가 먼저 `count`/`for_each`를 펼쳐 인스턴스 노드를 만들고, 인스턴스 노드(`NodePlannableResourceInstance`)가 실제 계획을 합니다. 이 타입 이름이 곧 소스 파일 `node_resource_plan_instance.go`의 타입입니다.

### LAB 7-2. transformer 목록 = 그래프가 만들어지는 단계

```bash
grep -c 'Executing graph transform' trace.log
grep -oE 'Executing graph transform \*terraform\.[A-Za-z]+' trace.log | awk '{print $4}' | awk '!seen[$0]++' | head -12
```

예상 출력(실측):

<!-- lab: expect -->
```text
95
*terraform.RootVariableTransformer
*terraform.ModuleTransformer
*terraform.LocalTransformer
*terraform.ReferenceTransformer
*terraform.TransformFilter
*terraform.variableValidationTransformer
*terraform.RootTransformer
*terraform.TransitiveReductionTransformer
*terraform.ConfigTransformer
*terraform.ModuleVariableTransformer
*terraform.OutputTransformer
*terraform.checkTransformer
```

이 이름들은 [graph_builder_plan.go](https://github.com/hashicorp/terraform/blob/ef47237fd0e03d6e93bdc510b526287f06e94c03/internal/terraform/graph_builder_plan.go)의 `PlanGraphBuilder.Steps()`에 순서대로 적혀 있습니다. `ReferenceTransformer`([transform_reference.go](https://github.com/hashicorp/terraform/blob/ef47237fd0e03d6e93bdc510b526287f06e94c03/internal/terraform/transform_reference.go))가 `terraform_data.network.output` 같은 참조를 찾아 edge를 긋는 단계입니다.

### LAB 7-3. 요약 그래프와 실제 plan 그래프

```bash
"$TERRAFORM" graph
"$TERRAFORM" graph -type=plan | grep -c -- '->'
```

예상 출력(실측):

<!-- lab: expect -->
```text
digraph G {
  rankdir = "RL";
  node [shape = rect, fontname = "sans-serif"];
  "terraform_data.app" [label="terraform_data.app"];
  "terraform_data.database" [label="terraform_data.database"];
  "terraform_data.network" [label="terraform_data.network"];
  "terraform_data.app" -> "terraform_data.database";
  "terraform_data.database" -> "terraform_data.network";
}
5
```

기본 `graph`는 리소스끼리의 관계만 요약합니다. `-type=plan`은 provider 노드·닫기 노드까지 포함한 **실제 walkPlan 그래프**라 edge가 더 많습니다. 출력을 [Graphviz](https://graphviz.org/)의 `dot -Tsvg`에 넣으면 그림으로 볼 수 있습니다.

### LAB 7-4. plan 파일 열어 보기

```bash
python3 - <<'EOF'
import zipfile
for item in zipfile.ZipFile("t.tfplan").infolist():
    print(f"{item.file_size:6d}  {item.filename}")
EOF
```

예상 출력(실측, 크기는 다름):

<!-- lab: expect -->
```text
   717  tfplan
  2483  tfstate
  2447  tfstate-prev
   214  tfconfig/m-/main.tf
    41  tfconfig/modules.json
   107  .terraform.lock.hcl
```

plan 파일은 zip이고, 계획(`tfplan`, protobuf) 외에 **state 두 벌과 설정 파일 원본**이 들어 있습니다. 그래서 06강에서 "plan 파일은 비밀이 담긴 아티팩트"라고 한 것입니다. 쓰는 코드는 [planfile/writer.go](https://github.com/hashicorp/terraform/blob/ef47237fd0e03d6e93bdc510b526287f06e94c03/internal/plans/planfile/writer.go)의 `Create`입니다. `tfstate-prev`는 refresh 전 state로, apply 때 "그 사이 state가 바뀌었나(stale)"를 비교하는 데 쓰입니다.

### LAB 7-5. 내장 provider는 별도 프로세스가 아니다

```bash
"$TERRAFORM" providers -no-color
"$TERRAFORM" providers schema -json | jq -r '.provider_schemas | to_entries[] | .key, (.value.resource_schemas | keys[]), (.value.data_source_schemas | keys[])'
"$TERRAFORM" version -json | jq -c .
ls -1
```

예상 출력(실측):

<!-- lab: expect -->
```text
Providers required by configuration:
.
└── provider[terraform.io/builtin/terraform]

Providers required by state:

    provider[terraform.io/builtin/terraform]

terraform.io/builtin/terraform
terraform_data
terraform_remote_state
{"terraform_version":"1.16.5","platform":"linux_amd64","provider_selections":{},"terraform_outdated":false}
main.tf
t.tfplan
terraform.tfstate
trace.log
```

내장 provider는 `terraform.io/builtin/terraform` 주소를 쓰고, `.terraform/` 폴더도 lock 파일 항목도 없습니다. 바이너리 안에 들어 있어(`internal/command/meta_providers.go`의 `internalProviders`) **같은 프로세스에서 함수 호출**로 실행됩니다. AWS 같은 외부 provider는 `init`이 `.terraform/providers/`에 실행 파일을 받아 두고, plan 때 그 프로그램을 **자식 프로세스로 띄워 gRPC**([plugin6/grpc_provider.go](https://github.com/hashicorp/terraform/blob/ef47237fd0e03d6e93bdc510b526287f06e94c03/internal/plugin6/grpc_provider.go))로 대화합니다. TRACE 로그에서 외부 provider를 쓰면 `plugin: starting plugin` 줄이 보이는 것이 그 차이입니다.

### LAB 7-6. 소스에서 같은 이름 찾기 (선택, git만 필요)

```bash
cd "$IAC_RUN"
git -c advice.detachedHead=false clone -q --depth 1 --branch v1.16.5 https://github.com/hashicorp/terraform tf-src
cd tf-src && git rev-parse HEAD
grep -n 'func (b \*PlanGraphBuilder) Steps' internal/terraform/graph_builder_plan.go
grep -n 'func (s \*Filesystem) Lock' internal/states/statemgr/filesystem.go
grep -n 'FcntlFlock' internal/states/statemgr/filesystem_lock_unix.go
grep -n 'NewFilesystem("errored.tfstate")' internal/backend/local/backend_apply.go
```

예상 출력(실측):

<!-- lab: expect -->
```text
ef47237fd0e03d6e93bdc510b526287f06e94c03
149:func (b *PlanGraphBuilder) Steps() []GraphTransformer {
314:func (s *Filesystem) Lock(info *LockInfo) (string, error) {
27:	return syscall.FcntlFlock(fd, syscall.F_SETLK, flock)
40:	return syscall.FcntlFlock(fd, syscall.F_SETLK, flock)
496:	local := statemgr.NewFilesystem("errored.tfstate")
```

TRACE 로그의 `using fcntl flock`가 이 `FcntlFlock` 호출이고, 06강의 `errored.tfstate`가 496번째 줄입니다. Go 테스트를 돌려 보고 싶으면 이 소스의 `go.mod`가 요구하는 **Go 1.26.8**을 설치한 뒤 `go test ./internal/dag -run '^TestAcyclicGraphWalk$' -count=1`처럼 작은 테스트 하나부터 실행합니다. 처음 실행은 의존 모듈 다운로드로 몇 분 걸립니다.

### 정리

```bash
rm -rf "$IAC_RUN/tf-lab/engine" "$IAC_RUN/tf-src"
```

<a id="tf14"></a>

## 6. 2주 캡스톤 — 한 root module, 한 변경, 두 실패

앞 강의 LAB을 조합해 작은 연구 하나를 끝까지 해 봅니다. 클라우드 계정 없이 내장 리소스만으로 충분합니다.

| 기간 | 할 일 | 끝났다는 증거 |
| --- | --- | --- |
| 1주 전반 | 3~6개 `terraform_data`로 root module 작성, 주소·입력·출력 표를 **먼저 손으로** 작성 | 손으로 쓴 표와 `terraform show -json` 결과가 일치 |
| 1주 후반 | 변경 하나 선택: 리소스 이름 바꾸기(`moved`) 또는 입력 구조 바꾸기 | plan에 의도한 action만 있음, 예상 밖 delete 없음 |
| 2주 전반 | 실패 두 개 재현: 예) precondition 위반, 삭제가 섞인 plan을 06강 스크립트가 거부 | 두 실패의 출력과 exit 코드 |
| 2주 후반 | 고친 뒤 재적용, 재계획 exit 0, TRACE 로그·소스 한 곳 연결, 보고서 | 동료가 README만 보고 같은 결과 재현 |

보고서 형식: **질문 → 예상 → 실행 명령 → 실제 출력 → 소스 위치(파일·함수) → 다르게 나온 점 → 클라우드라면 추가로 확인할 것.** 연구 질문 예시는 아래와 같습니다.

- 의존 관계가 없는 리소스 10개를 `-parallelism=1`과 `10`으로 적용하면 TRACE 로그의 방문 순서가 어떻게 달라지나?
- `create_before_destroy`를 켜면 JSON의 action 순서와 apply 그래프(`graph -type=apply`)가 어떻게 바뀌나?
- state를 쓰는 중 프로세스를 죽이면(`kill`) 무엇이 남나? `terraform.tfstate`, backup, `errored.tfstate` 중 무엇이 생기나?
- unknown 값이 `for_each` 키에 들어가면 어느 소스 함수가 오류를 내나?([eval_for_each.go](https://github.com/hashicorp/terraform/blob/ef47237fd0e03d6e93bdc510b526287f06e94c03/internal/terraform/eval_for_each.go))

이후 [Terragrunt 과정](../../terragrunt/README.md)과 [8주 통합 캡스톤](../../../capstones/reproducible-infrastructure.md)으로 확장할 수 있습니다.

## 7. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| TRACE 로그에 값이 그대로 찍힘 | 변수·state 값, 외부 provider의 요청 본문까지 파일에 남음 | 실습 값만 사용, 로그를 공유·커밋하지 않음 |
| 로그 형식은 공식 계약이 아님 | 버전이 바뀌면 줄 문구·transformer 이름이 바뀜 | 버전(`terraform version -json`)을 함께 기록 |
| 내장 provider는 gRPC를 거치지 않음 | 플러그인 프로세스·gRPC 오류는 이 LAB에서 재현 안 됨 | 외부 provider 동작은 `TF_LOG_PROVIDER`로 따로 관찰 |
| plan 파일 형식은 내부용 | 직접 해석하는 도구는 버전이 바뀌면 깨짐 | 자동화는 `terraform show -json`을 사용 |
| 소스 이해 ≠ provider 이해 | update/replace 판단, API 재시도는 provider 코드에 있음 | 해당 provider 저장소를 따로 읽음 |
| 병렬 walk 순서는 매번 다를 수 있음 | 의존 없는 노드의 로그 순서가 실행마다 바뀜 | 순서가 중요하면 의존 관계(참조, `depends_on`)로 표현 |

## 8. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `trace.log`가 안 생김 | `TF_LOG_PATH`를 같은 명령 줄(또는 export)로 줬는지, 쓰기 권한 |
| 로그가 너무 많음 | `TF_LOG=DEBUG`로 낮추거나 `grep 'Starting graph walk\|statemgr'`로 단계만 보기 |
| `Cycle:` 오류 | `terraform graph -type=plan`에서 서로를 참조하는 노드 찾기, 참조 하나를 끊기 |
| 외부 provider 시작 실패 | TRACE의 `plugin:` 줄, `.terraform/providers/` 파일 실행 권한, lock 파일 checksum |
| 소스 줄 번호가 안 맞음 | `git rev-parse HEAD`가 `ef47237f...`인지(태그 v1.16.5) |

## 9. 소스·공식 문서로 더 보기

- [디버깅(TF_LOG)](https://developer.hashicorp.com/terraform/internals/debugging)·[graph 명령](https://developer.hashicorp.com/terraform/cli/commands/graph)·[의존 그래프 설명](https://developer.hashicorp.com/terraform/internals/graph)
- [Terraform이 provider와 일하는 방식](https://developer.hashicorp.com/terraform/plugin/how-terraform-works)·[plugin protocol](https://developer.hashicorp.com/terraform/plugin/terraform-plugin-protocol)·[tfplugin6.proto](https://github.com/hashicorp/terraform/blob/ef47237fd0e03d6e93bdc510b526287f06e94c03/docs/plugin-protocol/tfplugin6.proto)
- 소스 진입점: [command/plan.go](https://github.com/hashicorp/terraform/blob/ef47237fd0e03d6e93bdc510b526287f06e94c03/internal/command/plan.go), [backend/local/backend_plan.go](https://github.com/hashicorp/terraform/blob/ef47237fd0e03d6e93bdc510b526287f06e94c03/internal/backend/local/backend_plan.go), [terraform/context_plan.go](https://github.com/hashicorp/terraform/blob/ef47237fd0e03d6e93bdc510b526287f06e94c03/internal/terraform/context_plan.go), [providers/provider.go](https://github.com/hashicorp/terraform/blob/ef47237fd0e03d6e93bdc510b526287f06e94c03/internal/providers/provider.go), [dag/walk.go](https://github.com/hashicorp/terraform/blob/ef47237fd0e03d6e93bdc510b526287f06e94c03/internal/dag/walk.go)
- 질문별 상세 경로와 회귀 테스트: [소스 지도](../source-reading.md)

## 확인 문제

1. plan 한 번에 그래프가 몇 번 만들어지나요? 각각 무엇을 위한 것인가요?
2. 같은 속성 변경인데 어떤 provider는 update, 어떤 provider는 replace로 계획합니다. Core와 provider 중 누가 정하나요?
3. plan 파일을 CI 아티팩트로 오래 보관하면 안 되는 이유를 파일 내용으로 설명하세요.
4. `terraform_data`만 쓰는 구성에 `.terraform/providers/` 폴더가 없는 이유는?
5. TRACE 로그의 `using fcntl flock`는 어느 소스 함수와 연결되나요?

<details><summary>답 보기</summary>

1. 세 번입니다(LAB 7-1). walkInit(초기 의존 확인), walkValidate(설정 검증), walkPlan(실제 계획). apply 때는 plan 파일로 apply 그래프를 따로 만듭니다.
2. provider입니다. Core는 `PlanResourceChange`로 이전 상태와 원하는 설정을 보내고, provider가 교체 필요 여부(`RequiresReplace`)를 담아 돌려줍니다.
3. zip 안에 `tfstate`, `tfstate-prev`(state 두 벌)와 설정 원본이 들어 있어 비밀 값이 그대로 담길 수 있기 때문입니다.
4. 내장 provider는 terraform 바이너리 안에 들어 있어 다운로드할 실행 파일이 없고, 같은 프로세스에서 함수로 호출되기 때문입니다.
5. `internal/states/statemgr/filesystem.go`의 `Filesystem.Lock`이 부르는 `filesystem_lock_unix.go`의 `lock()`, 그 안의 `syscall.FcntlFlock` 호출입니다.

</details>

---

[← 이전 강의](06-delivery-recovery.md) · [학습 순서·지원 범위](../learning-path.md) · [평가·완료 확인 →](../assessment.md)
