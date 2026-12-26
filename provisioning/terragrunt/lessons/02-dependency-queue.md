# 02. dependency와 실행 큐 딥다이브 — unit 여러 개를 어떤 순서로 돌리나

[← 01 unit·include·inputs](01-evaluation-composition.md) · [학습 순서](../learning-path.md) · [다음: 03 cache와 backend →](03-cache-backend.md)

[과정](../README.md) · [공식 문서: dependency 블록](https://docs.terragrunt.com/reference/hcl/blocks/#dependency) · [실행 큐](https://docs.terragrunt.com/features/stacks/run-queue/)

한 작업의 결과가 다음 작업에 필요하면 `dependency`에 그 관계를 적습니다. Terragrunt는 이 정보를 보고 실행 순서를 정합니다. `run --all`로 작업 네 개를 실행해 어떤 작업이 동시에 시작되고 어떤 작업이 결과를 기다리는지 로그에서 확인합니다.

이 강의를 마치면:

- `dependency`, `mock_outputs`, `dependencies` 블록의 차이를 설명합니다.
- `list --dag`, `dag graph`로 실행 순서를 미리 확인합니다.
- `run --all`이 unit을 언제 병렬로, 언제 기다렸다 실행하는지 로그로 확인합니다.
- 한 unit이 실패하면 나머지가 어떻게 되는지(early exit, `--queue-ignore-errors`) 실행 보고서로 확인합니다.

<a id="tg03"></a>
## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| `dependency "x"` | "x팀 결과물을 받아 쓴다" | `config_path`가 가리키는 작업의 결과를 `terraform output -json`으로 읽어 `dependency.x.outputs.*`로 제공합니다. 실행 순서도 정해집니다. |
| `dependencies { paths = [...] }` | "x팀 다음에 하겠다" | 다른 작업의 결과값을 가져오지 않고 그 작업이 끝난 뒤에 실행하도록 지정합니다. |
| `mock_outputs` | 견본품 | 상대 unit이 아직 적용 전이라 output이 없을 때 쓸 가짜 값 |
| `mock_outputs_allowed_terraform_commands` | 견본품 허용 범위 | 가짜 값을 쓸 수 있는 명령. 보통 `["validate", "plan"]`. apply에서는 진짜 값 필수 |
| DAG | 선후 관계 화살표 그림 | 순환 없는 의존 그래프. Terraform 리소스 그래프와 별개로 **unit 단위** |
| 실행 큐 | 은행 번호표 | `run --all`이 먼저 필요한 작업이 끝난 순서에 따라 실행할 대상을 고르는 대기열입니다. |
| `--parallelism N` | 창구 수 | 동시에 실행할 unit 최대 개수 |
| early exit | 앞사람 실패로 접수 취소 | 의존하는 unit이 실패해서 실행하지 않고 끝난 상태 |

## 2. 구조

이 강의 LAB에서 만드는 unit 4개입니다. 화살표는 "먼저 실행돼야 하는 쪽"을 향합니다.

**그림 2-1. 논리 구조: unit 의존 그래프**

```mermaid
flowchart BT
    app["app<br/>dependency: database, cache"] --> database["database<br/>dependency: network"]
    app --> cache["cache<br/>dependency: network"]
    database --> network["network<br/>(의존 없음)"]
    cache --> network
```

**그림 2-2. 물리 구조: run --all이 띄우는 프로세스와 state**

```mermaid
flowchart TB
    subgraph PC["작업 PC (live/ 폴더)"]
        TG["terragrunt run --all<br/>큐 관리 프로세스 1개"]
        subgraph NET["network/"]
            TF1["terraform"]
            S1[("state")]
        end
        subgraph DB["database/"]
            TF2["terraform"]
            S2[("state")]
        end
        subgraph APP["app/"]
            TF3["terraform"]
            S3[("state")]
        end
    end
    TG -->|"1 먼저 실행"| TF1
    TG -->|"2 network 끝난 뒤"| TF2
    TG -->|"3 마지막"| TF3
    TF2 -.->|"dependency output 읽기"| S1
    TF3 -.->|"dependency output 읽기"| S2
    TF1 -->|"쓰기"| S1
    TF2 -->|"쓰기"| S2
    TF3 -->|"쓰기"| S3
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class TG ctrl
    class TF1,TF2,TF3 proc
    class S1,S2,S3 store
```

| 구성 | 하는 일 | 확인 명령 |
| --- | --- | --- |
| discovery | 현재 폴더 아래 `terragrunt.hcl`을 모두 찾음 | `terragrunt list` |
| DAG 구성 | 각 unit의 `dependency`·`dependencies`를 화살표로 연결 | `terragrunt list --dag --tree`, `terragrunt dag graph` |
| 실행 큐 | 앞 unit이 끝나야 다음 unit을 꺼냄. 동시 실행 수는 `--parallelism` | `run --all` 로그의 실행 순서 |
| output 읽기 | 실행 직전에 의존 unit에서 `terraform output -json` | 로그의 `mock outputs provided` 경고 |
| 실행 보고서 | unit별 결과(succeeded/failed/early exit)와 원인 | `--report-file report.json --report-format json` |

## 3. 동작 흐름: run --all plan이 4개 unit을 처리하는 과정

**그림 2-3a. 동작 흐름: 먼저 network 계획 계산**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant Q as Terragrunt 큐
    participant N as network
    U->>Q: terragrunt run --all -- plan
    Q->>Q: unit 찾기 → DAG 만들기 → 순환 검사
    Q->>N: plan (의존 없음, 가장 먼저)
    N-->>Q: 끝
```

network가 끝나면 database와 cache는 서로를 기다릴 필요가 없습니다.

**그림 2-3b. 동작 흐름: 독립 작업을 병렬로 마치고 app 실행**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant Q as Terragrunt 큐
    participant D as database
    participant C as cache
    participant A as app
    par network가 끝나면 둘 다 출발
        Q->>D: network output 읽기 → plan
        Q->>C: network output 읽기 → plan
    end
    D-->>Q: 끝
    C-->>Q: 끝
    Q->>A: database·cache output 읽기 → plan
    A-->>Q: 끝
    Q-->>U: Run Summary + 종료 코드
```

- **output은 "지금 state에 있는 값"입니다.** plan 단계에서 network가 아직 적용 전이면 output이 없으므로 database는 `mock-network`라는 가짜 값으로 계획합니다. network의 plan 결과(미래 값)를 받아 오는 것이 아닙니다.
- **mock으로 만든 plan은 검토용입니다.** 앞 unit을 적용한 뒤에는 뒤 unit을 반드시 다시 plan합니다.
- **실패는 아래쪽으로 번집니다.** database가 실패하면 database에 의존하는 app은 실행하지 않습니다(early exit). 상관없는 cache는 계속 실행됩니다.

<a id="tg04"></a>
## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| unit 목록 | `terragrunt list` |
| 실행 순서를 트리로 | `terragrunt list --dag --tree` |
| 의존 관계 표 | `terragrunt list --dag -l --dependencies` |
| DOT 그래프 (Graphviz용) | `terragrunt dag graph \| dot -Tpng > dag.png` |
| destroy 때 순서 미리 보기 | `terragrunt list --dag --as destroy` |
| JSON으로 (스크립트용) | `terragrunt find --dag --json --dependencies` |
| 전체 실행 | `terragrunt run --all --tf-path "$TERRAFORM" -- plan` |
| 동시 실행 수 제한 | `run --all --parallelism 2 -- plan` |
| 실패해도 의존 unit 계속 | `run --all --queue-ignore-errors -- plan` |
| 하나라도 실패하면 즉시 중단 | `run --all --fail-fast -- plan` |
| 실행 보고서 | `run --all --report-file report.json --report-format json -- plan` |
| apply 확인창 유지 | `run --all --no-auto-approve -- apply` (기본은 `-auto-approve`가 자동으로 붙음) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　unit 사이의 의존 관계 → 먼저 실행할 작업과 병렬 실행할 작업

1. **Skydive에 요청** “이 실습에서 ‘unit 사이의 의존 관계’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 디렉터리와 상태 파일 위치를 확인하고 첫 명령 묶음을 실행하세요. 변경 대상과 범위를 설명한 뒤 다음 단계로 가세요. 첫 실습은 ‘LAB 2-1. unit 4개 만들기’입니다.
3. **결과 확인** **먼저 실행할 작업과 병렬 실행할 작업**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** LAB 구조에서 --parallelism 4로 run --all plan을 하면 동시에 실행될 수 있는 unit 조합은?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[환경 준비](../../shared/environment.md)의 새 실습 사본 터미널에서 진행합니다(`$IAC_RUN`, `$TERRAFORM`, `$TERRAGRUNT`). built-in `terraform_data`만 쓰고, state는 각 unit 폴더의 `terraform.tfstate`에 둡니다.

### LAB 2-1. unit 4개 만들기

```bash
Q=$IAC_RUN/tg-lab/queue
mkdir -p "$Q" && cd "$Q"
cat > root.hcl <<'EOF'
terraform {
  source = "${get_parent_terragrunt_dir()}/../../provisioning/shared/modules/contract"
}
remote_state {
  backend = "local"
  generate = {
    path      = "backend.tf"
    if_exists = "overwrite_terragrunt"
  }
  config = {
    path = "${get_terragrunt_dir()}/terraform.tfstate"
  }
}
EOF

# mkunit <이름> [의존 unit...] : terragrunt.hcl을 만들어 주는 작은 함수
mkunit() {
  local name=$1; shift; mkdir -p "$name"
  {
    printf 'include "root" {\n  path = find_in_parent_folders("root.hcl")\n}\n'
    for d in "$@"; do
      printf 'dependency "%s" {\n  config_path  = "../%s"\n  mock_outputs = { unit_name = "mock-%s" }\n  mock_outputs_allowed_terraform_commands = ["validate", "plan"]\n}\n' "$d" "$d" "$d"
    done
    if [ $# -gt 0 ]; then up="\${dependency.$1.outputs.unit_name}"; else up=none; fi
    printf 'inputs = {\n  unit_name     = "%s"\n  upstream_unit = "%s"\n}\n' "$name" "$up"
  } > "$name/terragrunt.hcl"
}
mkunit network
mkunit database network
mkunit cache network
mkunit app database cache
cat app/terragrunt.hcl
```

예상 출력(app):

```hcl
include "root" {
  path = find_in_parent_folders("root.hcl")
}
dependency "database" {
  config_path  = "../database"
  mock_outputs = { unit_name = "mock-database" }
  mock_outputs_allowed_terraform_commands = ["validate", "plan"]
}
dependency "cache" {
  config_path  = "../cache"
  mock_outputs = { unit_name = "mock-cache" }
  mock_outputs_allowed_terraform_commands = ["validate", "plan"]
}
inputs = {
  unit_name     = "app"
  upstream_unit = "${dependency.database.outputs.unit_name}"
}
```

`root.hcl`의 `get_parent_terragrunt_dir()`는 root.hcl이 있는 폴더, `get_terragrunt_dir()`는 이 설정을 include한 **unit 폴더**입니다. 그래서 state 경로가 unit마다 달라집니다.

### LAB 2-2. 실행 전에 순서 보기

```bash
"$TERRAGRUNT" list --dag --tree
"$TERRAGRUNT" list --dag -l --dependencies
"$TERRAGRUNT" dag graph
"$TERRAGRUNT" list --dag --as destroy
```

예상 출력:

<!-- lab: expect -->
```text
.
╰── network
    ├── cache
    │   ╰── app
    ╰── database
        ╰── app
Type  Path      Dependencies
unit  network
unit  cache     network
unit  database  network
unit  app       cache, database
digraph {
	"app" ;
	"app" -> "cache";
	"app" -> "database";
	"cache" ;
	"cache" -> "network";
	"database" ;
	"database" -> "network";
	"network" ;
}
app       cache     database  network
```

마지막 줄은 destroy 순서입니다. 만들 때와 **반대**로, 의존하는 쪽(app)부터 지웁니다. 이 명령들은 Terraform을 실행하지 않고 설정만 읽습니다.

### LAB 2-3. run --all plan과 mock 값

```bash
TG_RUN="--tf-path $TERRAFORM --no-auto-provider-cache-dir"
"$TERRAGRUNT" --no-color run --all --parallelism 1 $TG_RUN \
  -- plan -input=false -no-color -detailed-exitcode > plan-all.log 2>&1; echo "exit=$?"
grep -E 'terraform: Plan:|upstream_unit +=' plan-all.log | cut -d' ' -f3-
sed -n '/Run Summary/,/Succeeded/p' plan-all.log
```

예상 출력:

<!-- lab: expect -->
```text
exit=2
[network] terraform:           + upstream_unit = "none"
[network] terraform: Plan: 3 to add, 0 to change, 0 to destroy.
[cache] terraform:           + upstream_unit = "mock-network"
[cache] terraform: Plan: 3 to add, 0 to change, 0 to destroy.
[database] terraform:           + upstream_unit = "mock-network"
[database] terraform: Plan: 3 to add, 0 to change, 0 to destroy.
[app] terraform:           + upstream_unit = "mock-database"
[app] terraform: Plan: 3 to add, 0 to change, 0 to destroy.
❯❯ Run Summary  4 units  332ms
   ────────────────────────────
   Succeeded    4
```

- 아직 아무것도 적용하지 않았으니 모든 dependency가 mock 값입니다.
- `--parallelism 1`이라 network → cache → database → app 순으로 하나씩 실행됐습니다. 숫자를 빼면 cache와 database가 동시에 실행됩니다.
- `exit=2`는 "변경 있음"입니다. `-detailed-exitcode`의 의미(0 변경 없음, 1 오류, 2 변경 있음)를 unit 전체로 모은 값입니다.

### LAB 2-4. apply에서는 mock이 허용되지 않는다

```bash
cd "$Q/app"
"$TERRAGRUNT" --log-format bare run $TG_RUN -- apply -input=false -no-color -auto-approve 2>&1 | grep -m1 'detected no outputs'
```

예상 출력(cache와 database 중 먼저 검사한 dependency 이름이 앞에 나오므로 뒷부분만 비교):

<!-- lab: expect -->
```text
is a dependency of $IAC_RUN/tg-lab/queue/app/terragrunt.hcl but detected no outputs.
```

전체 줄은 `ERRO[0000] resolving dependency "database" outputs: $IAC_RUN/tg-lab/queue/database/terragrunt.hcl is a dependency of ... but detected no outputs. Either the target module has not been applied yet, or the module has no outputs.`입니다.

`mock_outputs_allowed_terraform_commands`에 apply가 없으므로 가짜 값으로 적용하지 않고 멈춥니다. 이제 network만 적용하고 다시 봅니다.

```bash
cd "$Q/network"
"$TERRAGRUNT" --log-format bare run $TG_RUN -- apply -input=false -no-color -auto-approve 2>&1 | grep 'Apply complete'
cd "$Q/database"
"$TERRAGRUNT" render --json $TG_RUN 2>/dev/null | jq -r .inputs.upstream_unit
cd "$Q"
"$TERRAGRUNT" --no-color run --all $TG_RUN -- plan -input=false -no-color > plan-all.log 2>&1
grep -E 'upstream_unit +=|No changes' plan-all.log | cut -d' ' -f3-
```

예상 출력:

<!-- lab: expect match=lines -->
```text
Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
network
[network] terraform: No changes. Your infrastructure matches the configuration.
[cache] terraform:           + upstream_unit = "network"
[database] terraform:           + upstream_unit = "network"
[app] terraform:           + upstream_unit = "mock-database"
```

network의 state에 output이 생기자 database·cache는 진짜 값 `network`를 받았습니다. app은 database가 아직 적용 전이라 여전히 mock입니다. **적용은 한 층씩, 적용할 때마다 다음 층을 다시 plan**하는 이유가 이것입니다.

### LAB 2-5. 가운데 unit이 실패하면

database에 규칙에 맞지 않는 이름을 넣어 일부러 실패시킵니다.

```bash
cd "$Q"
sed -i 's/unit_name     = "database"/unit_name     = "BAD NAME"/' database/terragrunt.hcl
"$TERRAGRUNT" run --all $TG_RUN --report-file report.json --report-format json \
  -- plan -input=false -no-color > fail.log 2>&1; echo "exit=$?"
jq -r '.[] | [.Name, .Result, (.Reason // "-"), (.Cause // "-" | .[0:20])] | @tsv' report.json
```

예상 출력:

<!-- lab: expect match=lines -->
```text
exit=1
network	succeeded	-	-
database	failed	run error	error occurred:\n\n* F
cache	succeeded	-	-
app	early exit	ancestor error	database
```

- database: Terraform 변수 검증 실패(`fail.log`에 `Use a synthetic unit name` 메시지).
- app: 실행 자체를 하지 않았고, 원인(`Cause`)이 database로 기록됩니다.
- cache: database와 무관하므로 정상 실행됐습니다.

같은 상황에서 의존 unit도 계속 실행해 봅니다.

```bash
"$TERRAGRUNT" run --all $TG_RUN --queue-ignore-errors --report-file report.json --report-format json \
  -- plan -input=false -no-color > fail.log 2>&1; echo "exit=$?"
jq -r '.[] | [.Name, .Result, (.Reason // "-")] | @tsv' report.json
```

예상 출력:

<!-- lab: expect match=lines -->
```text
exit=1
network	succeeded	-
cache	succeeded	-
database	failed	run error
app	succeeded	-
```

app이 실행되긴 했지만 **database의 output이 없어 mock 값으로** 계획했습니다. 전체 결과를 한 번에 보고 싶은 plan에는 쓸 만하지만, apply에서 이 옵션을 쓰면 앞 unit이 실패한 상태로 뒤 unit을 바꾸게 됩니다.

### 정리

```bash
cd "$IAC_RUN" && rm -rf "$Q"
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| output은 현재 state 값 | 앞 unit의 plan이 바뀌어도 뒤 unit은 옛 output(또는 mock)으로 계획 | 앞 unit apply 후 뒤 unit을 다시 plan |
| mock이 plan을 통과시킴 | 진짜 값에서는 실패할 계획이 초록불로 보임 | mock은 실제와 같은 타입·형식으로, apply에는 허용하지 않기 |
| `run --all apply`에 `-auto-approve` 자동 추가 | 여러 unit이 확인 없이 바뀜 | unit별 saved plan 적용, 또는 `--no-auto-approve` |
| 자동 rollback 없음 | 중간 unit 실패 시 앞 unit 변경은 그대로 남음 | 보고서로 어디까지 적용됐는지 확인 후 이어서 실행 |
| 순환 의존 금지 | `run --all`이 시작하지 못함 | 공통 값은 별도 unit으로 빼서 한 방향으로 |
| 의존 unit output마다 `terraform output` 실행 | unit 수가 많으면 느림 | 꼭 필요한 값만 dependency로, 순서만 필요하면 `dependencies` |
| `--queue-ignore-errors` | 실패한 unit 뒤를 mock·옛 값으로 진행 | plan 점검용으로만 |
| 병렬 실행 | 로그가 섞이고 공유 자원(API 한도, lock)에 동시 접근 | `--parallelism`으로 제한, 로그는 `[unit]` 접두어로 구분 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `detected no outputs` | 의존 unit을 apply했는가, 그 모듈에 `output`이 있는가, 이 명령이 mock 허용 목록에 있는가 |
| 계획에 `mock-...` 값이 보임 | 의존 unit의 state가 비어 있음. 앞 unit 적용 후 다시 plan |
| 순서가 예상과 다름 | `terragrunt list --dag -l --dependencies`로 실제 화살표 확인. `config_path` 오타 |
| `early exit` / `ancestor error` | 보고서의 `Cause`에 적힌 unit의 오류부터 해결 |
| `unknown command: "run-all"` | 1.x에서는 `terragrunt run --all -- <명령>` |

## 8. 소스·공식 문서로 더 보기

- [dependency·dependencies 블록](https://docs.terragrunt.com/reference/hcl/blocks/#dependency)
- [실행 큐(run queue)](https://docs.terragrunt.com/features/stacks/run-queue/) · [실행 보고서](https://docs.terragrunt.com/features/stacks/run-report/)
- [run 명령과 --all](https://docs.terragrunt.com/reference/cli/commands/run/) · [CLI 개편 안내(run-all → run --all)](https://docs.terragrunt.com/migrate/cli-redesign/)
- 소스: [Terragrunt v1.1.6](https://github.com/gruntwork-io/terragrunt/tree/v1.1.6)의 discovery·runner 패키지, 이 코스의 [소스 지도](../source-reading.md)

## 확인 문제

1. LAB 구조에서 `--parallelism 4`로 `run --all plan`을 하면 동시에 실행될 수 있는 unit 조합은?
2. network만 적용한 상태에서 app의 계획에 `mock-database`가 나오는 이유는?
3. VPC ID만 필요하고 순서는 상관없는 경우와, 값은 필요 없고 순서만 필요한 경우 각각 어떤 블록을 쓰나요?

<details><summary>답 보기</summary>

1. network는 혼자, 그다음 cache와 database가 동시에, 마지막에 app 혼자입니다. 창구가 4개여도 DAG가 허락하는 만큼만 병렬입니다.
2. dependency는 database의 **현재 state output**을 읽는데, database는 아직 적용 전이라 output이 없어 mock 값을 썼습니다.
3. 값이 필요하면 `dependency`(순서도 함께 생김), 순서만 필요하면 `dependencies { paths = [...] }`.

</details>

---

[← 01 unit·include·inputs](01-evaluation-composition.md) · [학습 순서](../learning-path.md) · [다음: 03 cache와 backend →](03-cache-backend.md)
