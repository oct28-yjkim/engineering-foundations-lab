# 01. unit·include·inputs 딥다이브 — 설정 파일 여러 개가 하나의 실행값이 되기까지

[학습 순서·지원 범위](../learning-path.md) · [다음: 02 dependency와 실행 큐 →](02-dependency-queue.md)

공통 설정에 데이터 수집용 프로세스 한 개(`ingest`)와 요청 처리용 두 개(`serve`)를 적어 두었습니다. 개발 환경에서만 요청 처리용을 세 개로 늘렸는데, 완성된 설정을 보니 수집용 항목까지 사라졌습니다.

Terragrunt는 여러 파일의 설정을 합쳐서 Terraform에 넘깁니다. 이때 두 항목이 `components`라는 이름 아래 함께 들어 있다면, 기본 규칙은 개발 환경에서 적은 값으로 **`components` 전체를 교체**합니다. 한 항목만 바꿀 생각이었는데 묶음 전체를 바꾼 셈입니다.

먼저 `render`로 합친 결과를 꺼내 봅시다. 이어서 안쪽 항목까지 하나씩 합치는 `deep`으로 규칙을 바꾸면 `ingest`와 `serve`가 각각 어떤 값으로 남는지 확인할 수 있습니다.

[과정](../README.md) · [로컬 실습](../labs/README.md) · [공식 문서: HCL 블록](https://docs.terragrunt.com/reference/hcl/blocks/)

이 강의를 마치면:

- unit, `terragrunt.hcl`, `root.hcl`, `include`, `locals`, `inputs`가 각각 무엇인지 설명합니다.
- 공통 설정이 자식 설정과 합쳐지는 규칙(shallow·deep)을 실제 결과로 비교합니다.
- `inputs`가 `TF_VAR_*`로 바뀌어 Terraform 변수에 들어가는 경로를 직접 확인합니다.
- 설정이 어떤 순서로 평가되는지 알고, 순서 때문에 생기는 오류를 읽습니다.

<a id="tg01"></a>
## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| unit | 작업 지시서 한 장 | `terragrunt.hcl`이 있는 폴더 하나입니다. Terraform 루트 모듈을 실행하고 별도의 state를 관리하는 단위입니다. |
| `terragrunt.hcl` | 지시서 본문 | 어떤 모듈을(`terraform.source`), 어떤 값으로(`inputs`), 어디에 state를 둘지(`remote_state`) 적는 파일 |
| `root.hcl` | 회사 공통 양식 | 여러 unit이 함께 쓰는 설정. 스스로는 실행되지 않고 `include`로 불려 들어감 |
| `include` | "공통 양식 붙여 넣기" | 공통 설정을 현재 작업의 설정과 합칩니다. 여러 설정을 불러올 때는 이름으로 구분합니다. |
| `expose = true` | 공통 양식 내용 들여다보기 | 부모의 `locals`·`inputs`를 `include.<이름>.locals.x`로 읽을 수 있게 함 |
| `merge_strategy` | 붙여 넣을 때 덮어쓰기 규칙 | `shallow`(기본): 같은 키는 통째로 교체 / `deep`: map 안쪽까지 합침 / `no_merge` |
| `locals` | 메모장 | 이 파일 안에서만 쓰는 이름 붙은 값. Terraform에 전달되지 않음 |
| `inputs` | Terraform에 넘길 값 | Terraform에 넘길 입력값입니다. 실행 직전에 `TF_VAR_<이름>` 환경 변수로 바뀝니다. |
| `render` | 최종 지시서 미리 보기 | include·함수·locals를 모두 계산한 최종 설정을 출력 |

## 2. 구조

**그림 1-1. 논리 구조: 설정 파일이 합쳐지는 관계**

```mermaid
flowchart TB
    subgraph files["설정 파일"]
        R["root.hcl<br/>공통 inputs·locals"]
        E["dev/env.hcl<br/>환경 locals"]
        U["dev/app/terragrunt.hcl<br/>unit 설정"]
    end
    R -- include --> U
    E -- read_terragrunt_config --> U
    U --> M["병합된 최종 설정<br/>(terragrunt render로 확인)"]
    M -- "inputs → TF_VAR_*" --> T["terraform plan/apply<br/>(.terragrunt-cache 안에서 실행)"]
    T --> S[("unit의 state")]
```

**그림 1-2. 물리 구조: terragrunt가 terraform을 부르는 곳**

```mermaid
flowchart TB
    USER["사용자 셸<br/>cd dev/app"]
    subgraph PC["작업 PC"]
        TG["terragrunt 프로세스"]
        subgraph UNIT["dev/app/ (unit 폴더)"]
            HCL[("terragrunt.hcl")]
            subgraph CACHE[".terragrunt-cache/해시/해시/"]
                TF["terraform 자식 프로세스<br/>여기서 실행"]
                MOD[("모듈 사본 *.tf")]
            end
        end
        ROOT[("root.hcl · dev/env.hcl<br/>상위 폴더")]
        ST[("unit의 state")]
    end
    USER -->|"terragrunt plan"| TG
    TG -->|"읽기"| HCL
    TG -->|"include·read로 읽기"| ROOT
    TG -->|"source 복사"| MOD
    TG -->|"TF_VAR_* 넣고 실행"| TF
    TF -->|"읽기"| MOD
    TF -->|"읽기·쓰기"| ST
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class TG,TF proc
    class HCL,MOD,ROOT,ST store
    class USER ext
```

| 구성 | 하는 일 | 이 강의 LAB에서 |
| --- | --- | --- |
| `root.hcl` | 모든 unit에 공통인 입력·버전 제약·backend | `revision`, `components`, `locals.owner` |
| `env.hcl` | 환경별(dev·prod) 값 | `locals.env = "dev"` |
| unit `terragrunt.hcl` | 모듈 위치와 unit 고유 입력 | `unit_name`, `components.serve` 덮어쓰기 |
| Terraform 모듈 | 실제 리소스 정의, `variable` 선언 | `provisioning/shared/modules/contract` |

`include`는 **설정 블록을 합치는 것**, `read_terragrunt_config()`는 **다른 파일을 값처럼 읽기만 하는 것**입니다. 앞은 `inputs`가 자동으로 합쳐지고, 뒤는 꺼내 쓴 값만 반영됩니다.

<a id="tg02"></a>
## 3. 동작 흐름: 설정 파일이 Terraform 변수가 되기까지

**그림 1-3. 동작 흐름: 설정 파일이 Terraform 실행이 되기까지**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant TG as Terragrunt
    participant FS as 설정 파일들
    participant C as .terragrunt-cache
    participant TF as Terraform
    U->>TG: terragrunt run -- plan
    TG->>FS: include 블록 먼저 읽기 (root.hcl 위치 찾기)
    TG->>FS: locals 계산 (read_terragrunt_config 포함)
    TG->>FS: dependency 블록 해석 (다른 unit output 읽기)
    TG->>TG: 나머지 블록(terraform, remote_state, inputs) 계산
    TG->>TG: 부모·자식 설정 병합 (merge_strategy)
    TG->>C: 모듈 복사 + backend.tf 등 generate
    TG->>TF: TF_VAR_unit_name=... 환경 변수와 함께 실행
    TF->>TF: variable 선언된 것만 받아 들임
    TF-->>U: plan 결과
```

- **평가 순서가 정해져 있습니다.** `include` → `locals` → `dependency` → 나머지 순서입니다. 그래서 `locals` 안에서 `dependency.x.outputs`를 쓰면 아직 값이 없어 실패합니다(LAB 1-6).
- **Terraform에 직접 전달되는 것은 `inputs`뿐입니다.** `locals`는 Terragrunt 내부 메모입니다.
- **선언되지 않은 입력은 조용히 버려집니다.** Terraform은 모르는 `TF_VAR_*`를 경고 없이 무시합니다. 오타를 낸 입력 이름은 에러 없이 기본값이 쓰이는 원인이 됩니다.
- **명령줄 `-var`가 `TF_VAR_*`보다 우선입니다.** Terraform의 변수 우선순위 규칙 그대로입니다.

## 4. 기능 한눈에

| 기능 | 명령·문법 예 |
| --- | --- |
| 공통 설정 붙이기 | `include "root" { path = find_in_parent_folders("root.hcl") }` |
| 부모 값 읽기 | `expose = true` 후 `include.root.locals.owner` |
| 합치는 규칙 바꾸기 | `merge_strategy = "deep"` |
| 다른 설정을 값으로 읽기 | `read_terragrunt_config(find_in_parent_folders("env.hcl"))` |
| 최종 설정 보기 | `terragrunt render --json` (HCL은 `--format hcl`) |
| 실제 넘어간 입력 파일 보기 | `terragrunt run --inputs-debug -- plan` → `terragrunt-debug.tfvars.json` |
| Terragrunt 환경으로 아무 명령 실행 | `terragrunt exec -- env` |
| 현재 unit 위치 | `get_terragrunt_dir()`, 부모 파일 위치는 `get_parent_terragrunt_dir()` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　상위 설정과 unit별 입력 → 최종 모듈에 전달되는 값

1. **Skydive에 요청** “이 실습에서 ‘상위 설정과 unit별 입력’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 디렉터리와 상태 파일 위치를 확인하고 첫 명령 묶음을 실행하세요. 변경 대상과 범위를 설명한 뒤 다음 단계로 가세요. 첫 실습은 ‘LAB 1-1. 공통 설정과 unit 설정 만들기’입니다.
3. **결과 확인** **최종 모듈에 전달되는 값**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 부모 inputs = { tags = { team = "a", env = "dev" } }, 자식 inputs = { tags = { env = "prod" } }일 때 기본 설정에서 최종 tags는?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[환경 준비](../../shared/environment.md)의 "새 실습 사본 만들기"를 끝낸 터미널에서 진행합니다. `$IAC_RUN`, `$TERRAFORM`, `$TERRAGRUNT`가 설정되어 있어야 합니다. 리소스는 built-in `terraform_data`뿐이라 외부 다운로드가 없습니다.

```bash
"$TERRAGRUNT" --version     # terragrunt version v1.1.6
L=$IAC_RUN/tg-lab/compose
mkdir -p "$L/dev/app" && cd "$L"
```

### LAB 1-1. 공통 설정과 unit 설정 만들기

```bash
cat > root.hcl <<'EOF'
locals {
  owner = "platform-team"
}
inputs = {
  revision   = 1
  components = { ingest = 1, serve = 2 }
}
EOF

cat > dev/env.hcl <<'EOF'
locals {
  env = "dev"
}
EOF

cat > dev/app/terragrunt.hcl <<'EOF'
include "root" {
  path   = find_in_parent_folders("root.hcl")
  expose = true
}
locals {
  env_vars = read_terragrunt_config(find_in_parent_folders("env.hcl"))
  env      = local.env_vars.locals.env
}
terraform {
  source = "${get_terragrunt_dir()}/../../../../provisioning/shared/modules/contract"
}
inputs = {
  unit_name  = "app-${local.env}"
  components = { serve = 3 }
  owner_note = include.root.locals.owner
}
EOF

cd dev/app
"$TERRAGRUNT" render --json --tf-path "$TERRAFORM" | jq -c .inputs
```

예상 출력:

<!-- lab: expect -->
```text
{"components":{"serve":3},"owner_note":"platform-team","revision":1,"unit_name":"app-dev"}
```

`components`에서 `ingest`가 사라졌습니다. 기본 규칙 `shallow`는 **같은 키(`components`)를 통째로 자식 값으로 교체**합니다. `revision`처럼 자식에 없는 키는 부모 값이 남습니다.

### LAB 1-2. deep 병합으로 바꾸기

```bash
sed -i 's/^  expose = true$/  expose         = true\n  merge_strategy = "deep"/' terragrunt.hcl
"$TERRAGRUNT" render --json --tf-path "$TERRAFORM" | jq -c .inputs
```

예상 출력:

<!-- lab: expect -->
```text
{"components":{"ingest":1,"serve":3},"owner_note":"platform-team","revision":1,"unit_name":"app-dev"}
```

`deep`은 map 안쪽까지 합쳐 `ingest=1`을 살리고 `serve`만 3으로 바꿉니다. 공통 map에 기본값을 두고 unit에서 일부만 바꾸고 싶을 때 씁니다.

### LAB 1-3. inputs가 TF_VAR_로 바뀌는 것 보기

```bash
"$TERRAGRUNT" --log-format bare exec --tf-path "$TERRAFORM" -- env | grep '^TF_VAR_' | sort
```

예상 출력:

<!-- lab: expect -->
```text
INFO[0000] Downloading Terraform configurations from ../../../../provisioning/shared/modules/contract into ./.terragrunt-cache/hhAy90MJN-WPkWWW0DxB_EoPt1g/0jwQJY2ItViGrInKzANNKmqBrUQ
TF_VAR_components={"ingest":1,"serve":3}
TF_VAR_owner_note=platform-team
TF_VAR_revision=1
TF_VAR_unit_name=app-dev
```

map은 JSON 문자열로 바뀌어 들어갑니다. Terraform이 변수 `type`을 보고 다시 map으로 해석합니다.

### LAB 1-4. Terraform이 실제로 받은 입력만 보기

```bash
"$TERRAGRUNT" --log-format bare run --inputs-debug --tf-path "$TERRAFORM" --no-auto-provider-cache-dir \
  -- plan -input=false -no-color | grep -E '^Plan:'
jq -c . terragrunt-debug.tfvars.json
```

예상 출력:

<!-- lab: expect -->
```text
INFO[0000] Debug mode requested: generating debug file terragrunt-debug.tfvars.json in working dir $IAC_RUN/tg-lab/compose/dev/app/.terragrunt-cache/hhAy90MJN-WPkWWW0DxB_EoPt1g/0jwQJY2ItViGrInKzANNKmqBrUQ
Plan: 3 to add, 0 to change, 0 to destroy.
{"components":{"ingest":1,"serve":3},"revision":1,"unit_name":"app-dev"}
```

`owner_note`가 빠졌습니다. 모듈에 `variable "owner_note"`가 없으니 Terraform이 받지 않은 것입니다. 에러도 경고도 없다는 점을 기억합니다. 입력 이름 오타를 찾을 때 이 파일을 봅니다.

### LAB 1-5. 명령줄 -var가 이긴다

```bash
"$TERRAGRUNT" --log-format bare run --tf-path "$TERRAFORM" --no-auto-provider-cache-dir \
  -- plan -input=false -no-color -var unit_name=cli-wins | grep -m1 'unit_name     ='
```

예상 출력:

<!-- lab: expect -->
```text
          + unit_name     = "cli-wins"
```

`inputs`의 `app-dev`(환경 변수)보다 `-var`가 우선합니다. CI에서 누군가 `-var`를 덧붙이면 `terragrunt.hcl`에 적힌 값이 무시된다는 뜻입니다.

### LAB 1-6. 평가 순서 때문에 실패하는 설정

```bash
mkdir -p "$L/order/a" "$L/order/b" && cd "$L/order"
echo 'terraform { source = "." }' > b/terragrunt.hcl
cat > a/terragrunt.hcl <<'EOF'
locals {
  x = dependency.b.outputs.y
}
dependency "b" {
  config_path  = "../b"
  mock_outputs = { y = "mock" }
}
inputs = { v = local.x }
EOF
cd a && "$TERRAGRUNT" --log-format bare render --tf-path "$TERRAFORM" 2>&1 | tail -2
```

예상 출력:

<!-- lab: expect -->
```text
ERRO[0000] Could not evaluate all locals in block.
Could not evaluate all locals in block.
```

`locals`는 `dependency`보다 먼저 계산되므로 `dependency.b`를 아직 모릅니다. 고치는 법: `locals`에서 빼고 `inputs = { v = dependency.b.outputs.y }`처럼 나머지 블록에서 직접 씁니다.

### 정리

```bash
cd "$IAC_RUN" && rm -rf "$L"
```

state는 각 unit의 `.terragrunt-cache` 안에만 있었고 실제 리소스는 없습니다(plan만 실행).

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 기본 병합은 shallow | 자식이 map 키 하나만 바꾸려다 부모 map 전체가 사라짐 | `merge_strategy = "deep"` 또는 자식에서 map 전체를 다시 적기 |
| 선언 안 된 입력은 무시 | 입력 이름 오타가 에러 없이 기본값으로 실행됨 | `--inputs-debug` 파일 확인, 모듈 변수에 `default`를 두지 않아 누락 시 실패하게 |
| `locals`에서 `dependency` 사용 불가 | `Could not evaluate all locals in block.` | dependency 값은 `inputs` 등 나머지 블록에서 사용 |
| include는 한 단계만 | include된 파일이 또 다른 파일을 include할 수 없음 | 공통 값은 `read_terragrunt_config()`로 읽어 조합 |
| `-var`, `*.auto.tfvars`가 `TF_VAR_`보다 우선 | `inputs`에 적은 값이 덮어써짐 | CI의 `extra_arguments`·명령줄 인수를 같이 검토 |
| 함수는 파싱 중 실행됨 | `run_cmd()`·`get_env()`는 `render`·`plan`에서도 실행 | 공통 설정에 부작용 있는 함수를 넣지 않기 (05강) |
| `root.hcl`은 실행 대상이 아님 | 루트 폴더에서 `terragrunt plan`을 하면 unit이 아니라서 실패 | 실행은 unit 폴더나 `run --all`로 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `find_in_parent_folders` 오류 | 상위 폴더에 그 파일 이름이 정확히 있는가. 인수로 파일 이름(`"root.hcl"`)을 꼭 적기 |
| 입력이 반영되지 않음 | `terragrunt render --json | jq .inputs`로 최종값, `--inputs-debug`로 실제 전달값 비교 |
| map 일부가 사라짐 | include의 `merge_strategy`가 shallow인지 |
| `There is no variable named "include"` | 해당 include에 `expose = true`가 있는가 |
| `Could not evaluate all locals in block.` | locals 안에서 dependency나 아직 없는 local을 참조했는가 |
| `Only one level of includes is allowed.` | include된 파일 안에 또 include가 있는가. 둘째 단계는 `read_terragrunt_config()`로 |

## 8. 소스·공식 문서로 더 보기

- [HCL 블록 레퍼런스: include·locals·inputs](https://docs.terragrunt.com/reference/hcl/blocks/) · [내장 함수](https://docs.terragrunt.com/reference/hcl/functions/)
- [render 명령](https://docs.terragrunt.com/reference/cli/commands/render/) · [Terraform 변수 우선순위](https://developer.hashicorp.com/terraform/language/values/variables#variable-definition-precedence)
- 소스: [Terragrunt v1.1.6](https://github.com/gruntwork-io/terragrunt/tree/v1.1.6)의 `config/` 폴더(파싱 단계·include 병합). 이 코스의 [소스 지도](../source-reading.md)도 함께 봅니다.

## 확인 문제

1. 부모 `inputs = { tags = { team = "a", env = "dev" } }`, 자식 `inputs = { tags = { env = "prod" } }`일 때 기본 설정에서 최종 `tags`는?
2. `inputs`에 `regoin = "ap-northeast-2"`라고 오타를 냈습니다. 어떤 일이 생기고, 어떻게 발견하나요?
3. `locals`와 `inputs`의 차이를 Terraform 쪽에서 보면?

<details><summary>답 보기</summary>

1. `{ env = "prod" }`. shallow 병합은 `tags` 키를 통째로 교체합니다. `deep`이면 `{ team = "a", env = "prod" }`.
2. Terraform이 `TF_VAR_regoin`을 무시하고 `region` 변수의 기본값(없으면 오류)으로 실행합니다. `--inputs-debug`로 만든 `terragrunt-debug.tfvars.json`에 `regoin`이 없는 것으로 발견합니다.
3. Terraform은 `locals`를 전혀 모릅니다. `inputs`만 `TF_VAR_*` 환경 변수로 받습니다.

</details>

---

[학습 순서·지원 범위](../learning-path.md) · [다음: 02 dependency와 실행 큐 →](02-dependency-queue.md)
