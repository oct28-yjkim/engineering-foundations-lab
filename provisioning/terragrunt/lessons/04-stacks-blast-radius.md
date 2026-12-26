# 04. stack과 실행 범위 딥다이브 — 찍어 내는 설계도, 좁게 쏘는 실행

[← 03 cache와 backend](03-cache-backend.md) · [학습 순서](../learning-path.md) · [다음 강의 →](05-effects-security.md)

[과정](../README.md) · [공식 문서: stack 블록](https://docs.terragrunt.com/features/stacks/explicit/) · [filter](https://docs.terragrunt.com/features/filter/graph/)

개발 환경과 운영 환경의 설정을 함께 만들더라도 한 번에 바꿀 범위는 따로 정할 수 있습니다. `terragrunt.stack.hcl`에 구성을 적고 `stack generate`로 실행할 폴더를 만듭니다. `--filter`로 대상만 골라 변경 계획을 확인합니다.

이 강의를 마치면:

- `unit`·`stack` 블록과 `values`가 생성된 unit으로 바뀌는 과정을 파일로 확인합니다.
- dev·prod 환경을 같은 틀로 찍어 내고 `stack run`·`stack output`·`stack clean`을 씁니다.
- `--filter`로 실행 대상을 좁히고, 부정 필터·의존 확장(`...`)의 결과를 미리 확인합니다.
- 변경 하나가 몇 개 unit·state에 닿는지 설계 단계에서 따져 봅니다.

<a id="tg07"></a>
## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| `terragrunt.stack.hcl` | 찍어 내기 주문서 | 어떤 설정을 바탕으로 어느 폴더에 어떤 입력값을 가진 작업을 만들지 지정합니다. |
| `unit` 블록 | 틀 하나 + 붙일 이름표 | 설정을 가져올 곳(`source`), 폴더를 만들 위치(`path`), 전달할 값(`values`)을 지정합니다. |
| `stack` 블록 | 주문서 묶음 | 다른 `terragrunt.stack.hcl`을 통째로 불러옴. 환경(dev·prod) 단위로 쓰기 좋음 |
| `values` | 이름표에 적는 값 | 생성된 unit 폴더의 `terragrunt.values.hcl`에 기록, unit에서 `values.x`로 읽음 |
| `.terragrunt-stack/` | 찍어 낸 결과물 창고 | `stack generate`가 만드는 폴더. 사람이 고치지 않음 |
| `stack run` | 결과물 전체 실행 | 생성(자동) 후 그 아래 unit 전부에 `run --all` |
| `--filter` | 과녁 고르기 | 이름, 경로, 속성, 의존 관계에 맞는 작업만 골라 실행하는 옵션입니다. |
| blast radius | 폭발 반경 | 명령 한 번, 변경 하나로 영향받는 unit·state·리소스 범위 |

## 2. 구조

**그림 4-1. 물리 구조: catalog·live 폴더와 생성물**

```mermaid
flowchart TB
    subgraph catalog["catalog/ (틀)"]
        UT["units/service/terragrunt.hcl<br/>values.name, values.module ..."]
        ST["stacks/env/<br/>terragrunt.stack.hcl<br/>unit network, unit api"]
    end
    L["live/terragrunt.stack.hcl<br/>stack dev, stack prod"]
    L -- "stack generate" --> G
    ST -.불러옴.-> L
    UT -.복사.-> G
    subgraph G["live/.terragrunt-stack/ (생성물)"]
        D["dev/.terragrunt-stack/<br/>network, api"]
        P["prod/.terragrunt-stack/<br/>network, api"]
    end
    D --> S[("live/state/<br/>dev-*.tfstate, prod-*.tfstate")]
    P --> S
```

**그림 4-2. 논리 구조: stack·unit 계층과 values 전달**

```mermaid
flowchart LR
    LIVE["live stack"] -->|"stack dev"| DEV["env stack (dev)"]
    LIVE -->|"stack prod"| PROD["env stack (prod)"]
    DEV -->|"unit network · api"| UD["unit 2개<br/>values.name=dev-*"]
    PROD -->|"unit network · api"| UP["unit 2개<br/>values.name=prod-*"]
    UD -->|"각자"| SD[("dev state 2개")]
    UP -->|"각자"| SP[("prod state 2개")]
    UD -.->|"폭발 반경: dev 안"| SD
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class SD,SP store
```

| 구성 | 하는 일 | 이 LAB에서 |
| --- | --- | --- |
| unit 틀 | 실제 `terragrunt.hcl`. `values.*`로 값을 받음 | `catalog/units/service` |
| 환경 stack 틀 | 한 환경에 들어갈 unit 목록 | `catalog/stacks/env` (network, api) |
| 최상위 stack 파일 | 환경별로 틀을 찍어 냄 | `live/terragrunt.stack.hcl` (dev, prod) |
| 생성물 | 진짜 unit 폴더 + `terragrunt.values.hcl` | `live/.terragrunt-stack/...` |
| state | 생성물 **밖**에 둬서 `stack clean`에도 유지 | `live/state/<이름>.tfstate` |

## 3. 동작 흐름: stack run plan

**그림 4-3. 동작 흐름: stack run plan**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant TG as Terragrunt
    participant SF as terragrunt.stack.hcl
    participant G as .terragrunt-stack/
    participant Q as 실행 큐
    U->>TG: terragrunt stack run --filter ... -- plan
    TG->>SF: 최상위 stack 파일 읽기 (locals, stack 블록)
    TG->>G: stack 블록마다 하위 stack 파일 복사 + values 기록
    TG->>G: 하위 unit 블록마다 unit 틀 복사 + terragrunt.values.hcl 기록
    TG->>Q: 생성된 unit을 찾아 DAG 구성
    TG->>Q: --filter로 대상 줄이기
    Q->>Q: 남은 unit만 run --all 방식으로 실행
    Q-->>U: unit별 plan + Run Summary
```

- **생성은 매번 다시 합니다.** `stack run`은 실행 전에 자동으로 `stack generate`를 합니다(`--no-stack-generate`로 끔). 그래서 `.terragrunt-stack/` 안을 손으로 고쳐도 다음 실행에서 사라집니다.
- **`values`는 실행 순서를 만들지 않습니다.** `upstream = "dev-network"` 같은 문자열은 그냥 값입니다. 순서가 필요하면 unit 틀 안에 `dependency` 블록을 둡니다. LAB에서 network와 api가 동시에 적용되는 것을 볼 수 있습니다.
- **`stack run apply`는 `run --all apply`와 같습니다.** 확인창 없이 `-auto-approve`가 붙습니다.

<a id="tg08"></a>
## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 생성만 | `terragrunt stack generate` |
| 생성 + 전체 실행 | `terragrunt stack run --tf-path "$TERRAFORM" -- plan` |
| 생성물의 output 모아 보기 | `terragrunt stack output --json` |
| 생성물 지우기 | `terragrunt stack clean` |
| 대상 목록 미리 보기 | `terragrunt list --filter '<필터>'` |
| 이름으로 고르기 | `--filter api` 또는 `--filter name=api` |
| 경로(glob)로 고르기 | `--filter './.terragrunt-stack/prod/**'` |
| 빼기 | `--filter '!./.terragrunt-stack/prod/**'` |
| 의존하는 쪽까지 | `--filter '...network'` (network + network에 의존하는 unit) |
| 의존받는 쪽까지 | `--filter 'app...'` (app + app이 의존하는 unit) |
| 종류로 고르기 | `--filter type=unit` |
| Git 변경분만 | `--filter-affected` (= `--filter '[main...HEAD]'`) |
| 필터를 파일로 | `.terragrunt-filters` (한 줄에 하나) 또는 `--filters-file` |

`--filter`를 여러 번 주면 **합집합**이고, `!`로 시작하는 필터는 그 결과에서 **빼는** 역할을 합니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　stack에 포함한 unit → 실행 큐에 들어간 대상

1. **Skydive에 요청** “이 실습에서 ‘stack에 포함한 unit’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 디렉터리와 상태 파일 위치를 확인하고 첫 명령 묶음을 실행하세요. 변경 대상과 범위를 설명한 뒤 다음 단계로 가세요. 첫 실습은 ‘LAB 4-1. unit 틀, 환경 stack 틀, 최상위 stack 파일’입니다.
3. **결과 확인** **실행 큐에 들어간 대상**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** .terragrunt-stack/prod/.terragrunt-stack/api/terragrunt.hcl을 직접 고쳤습니다. 다음 stack run에서 어떻게 되나요?

실행기 계획 · 출력 대조 7 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[환경 준비](../../shared/environment.md)의 새 실습 사본 터미널에서 진행합니다. built-in `terraform_data`만 쓰며 state는 `live/state/`에 둡니다.

### LAB 4-1. unit 틀, 환경 stack 틀, 최상위 stack 파일

```bash
S=$IAC_RUN/tg-lab/stack
mkdir -p "$S/catalog/units/service" "$S/catalog/stacks/env" "$S/live" && cd "$S"

cat > catalog/units/service/terragrunt.hcl <<'EOF'
terraform {
  source = values.module
}
remote_state {
  backend = "local"
  generate = {
    path      = "backend.tf"
    if_exists = "overwrite_terragrunt"
  }
  config = {
    path = "${values.state_dir}/${values.name}.tfstate"
  }
}
inputs = {
  unit_name     = values.name
  upstream_unit = try(values.upstream, "none")
  revision      = try(values.revision, 1)
}
EOF

cat > catalog/stacks/env/terragrunt.stack.hcl <<'EOF'
unit "network" {
  source = "${values.catalog}/units/service"
  path   = "network"
  values = {
    module    = values.module
    state_dir = values.state_dir
    name      = "${values.env}-network"
  }
}
unit "api" {
  source = "${values.catalog}/units/service"
  path   = "api"
  values = {
    module    = values.module
    state_dir = values.state_dir
    name      = "${values.env}-api"
    upstream  = "${values.env}-network"
    revision  = values.api_revision
  }
}
EOF

cat > live/terragrunt.stack.hcl <<'EOF'
locals {
  catalog   = "${get_terragrunt_dir()}/../catalog"
  module    = "${get_terragrunt_dir()}/../../../provisioning/shared/modules/contract"
  state_dir = "${get_terragrunt_dir()}/state"
}
stack "dev" {
  source = "${local.catalog}/stacks/env"
  path   = "dev"
  values = {
    env          = "dev"
    api_revision = 1
    catalog      = local.catalog
    module       = local.module
    state_dir    = local.state_dir
  }
}
stack "prod" {
  source = "${local.catalog}/stacks/env"
  path   = "prod"
  values = {
    env          = "prod"
    api_revision = 1
    catalog      = local.catalog
    module       = local.module
    state_dir    = local.state_dir
  }
}
EOF
```

모듈과 state 경로를 최상위 파일에서 **절대 경로로 계산해 values로 내려보냅니다.** 생성된 unit은 `.terragrunt-stack/.../` 깊숙이 복사되므로, 틀 안에 상대 경로를 쓰면 기준점이 바뀌어 깨지기 쉽습니다.

### LAB 4-2. 찍어 내고 결과 보기

```bash
cd "$S/live"
"$TERRAGRUNT" --no-color stack generate 2>&1 | cut -d' ' -f3-
find .terragrunt-stack -name 'terragrunt*.hcl' | sort
cat .terragrunt-stack/prod/.terragrunt-stack/api/terragrunt.values.hcl
"$TERRAGRUNT" list --filter type=unit
```

예상 출력(경로 일부는 `...`로 줄임):

<!-- lab: expect match=lines -->
```text
  Generating stack prod from ./terragrunt.stack.hcl
  Generating stack dev from ./terragrunt.stack.hcl
  [.terragrunt-stack/prod] Generating unit api from ./.terragrunt-stack/prod/terragrunt.stack.hcl
  [.terragrunt-stack/prod] Generating unit network from ./.terragrunt-stack/prod/terragrunt.stack.hcl
  [.terragrunt-stack/dev] Generating unit api from ./.terragrunt-stack/dev/terragrunt.stack.hcl
  [.terragrunt-stack/dev] Generating unit network from ./.terragrunt-stack/dev/terragrunt.stack.hcl
.terragrunt-stack/dev/.terragrunt-stack/api/terragrunt.hcl
.terragrunt-stack/dev/.terragrunt-stack/api/terragrunt.values.hcl
.terragrunt-stack/dev/.terragrunt-stack/network/terragrunt.hcl
.terragrunt-stack/dev/.terragrunt-stack/network/terragrunt.values.hcl
.terragrunt-stack/dev/terragrunt.stack.hcl
.terragrunt-stack/dev/terragrunt.values.hcl
.terragrunt-stack/prod/.terragrunt-stack/api/terragrunt.hcl
.terragrunt-stack/prod/.terragrunt-stack/api/terragrunt.values.hcl
.terragrunt-stack/prod/.terragrunt-stack/network/terragrunt.hcl
.terragrunt-stack/prod/.terragrunt-stack/network/terragrunt.values.hcl
.terragrunt-stack/prod/terragrunt.stack.hcl
.terragrunt-stack/prod/terragrunt.values.hcl
# Auto-generated by the terragrunt.stack.hcl file by Terragrunt. Do not edit manually
module    = "$IAC_RUN/tg-lab/stack/live/../../../provisioning/shared/modules/contract"
name      = "prod-api"
revision  = 1
state_dir = "$IAC_RUN/tg-lab/stack/live/state"
upstream  = "prod-network"
.terragrunt-stack/dev/.terragrunt-stack/api
.terragrunt-stack/dev/.terragrunt-stack/network
.terragrunt-stack/prod/.terragrunt-stack/api
.terragrunt-stack/prod/.terragrunt-stack/network
```

stack 2개 × unit 2개 = unit 4개가 생겼습니다. 각 unit 폴더의 `terragrunt.hcl`은 틀을 그대로 복사한 것이고, 차이는 `terragrunt.values.hcl`뿐입니다.

### LAB 4-3. 전체 적용 (확인창 없음에 주의)

```bash
TG_RUN="--tf-path $TERRAFORM --no-auto-provider-cache-dir"
"$TERRAGRUNT" --no-color stack run $TG_RUN -- apply -input=false -no-color > apply.log 2>&1; echo "exit=$?"
grep -E 'Apply complete' apply.log | cut -d' ' -f3-
sed -n '/Run Summary/,/Succeeded/p' apply.log
ls state
```

예상 출력(순서는 매번 다를 수 있음):

<!-- lab: expect match=lines -->
```text
exit=0
[.terragrunt-stack/dev/.terragrunt-stack/api] terraform: Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
[.terragrunt-stack/prod/.terragrunt-stack/api] terraform: Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
[.terragrunt-stack/prod/.terragrunt-stack/network] terraform: Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
[.terragrunt-stack/dev/.terragrunt-stack/network] terraform: Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
❯❯ Run Summary  4 units  127ms
   ────────────────────────────
   Succeeded    4
dev-api.tfstate
dev-network.tfstate
prod-api.tfstate
prod-network.tfstate
```

- 명령 하나로 dev와 prod가 **함께, 확인 없이** 적용됐습니다. 이것이 stack의 blast radius입니다.
- network와 api가 정해진 순서 없이 동시에 실행됩니다(위 출력에서는 dev-api가 dev-network보다 먼저 끝남). `values`의 `upstream` 문자열은 순서를 만들지 않기 때문입니다.

### LAB 4-4. 생성물 output을 한 번에

```bash
"$TERRAGRUNT" stack output --json --tf-path "$TERRAFORM" 2>/dev/null \
  | jq -c 'paths(objects) as $p | select(getpath($p) | has("unit_name") and has("unit_id")) | {unit: ($p | join(".")), name: getpath($p).unit_name}'
```

예상 출력:

<!-- lab: expect -->
```text
{"unit":"dev.api","name":"dev-api"}
{"unit":"dev.network","name":"dev-network"}
{"unit":"prod.api","name":"prod-api"}
{"unit":"prod.network","name":"prod-network"}
```

output이 stack 구조(`dev.api` 등) 그대로 묶여 나옵니다.

### LAB 4-5. prod api만 바꾸면 어디까지 영향이 가나

```bash
sed -i '/stack "prod"/,/^}/ s/api_revision = 1/api_revision = 2/' terragrunt.stack.hcl
"$TERRAGRUNT" --no-color stack run $TG_RUN -- plan -input=false -no-color -detailed-exitcode > plan.log 2>&1; echo "exit=$?"
grep -E 'terraform: (Plan:|No changes)' plan.log | cut -d' ' -f3- | sort
```

예상 출력:

<!-- lab: expect -->
```text
exit=2
[.terragrunt-stack/dev/.terragrunt-stack/api] terraform: No changes. Your infrastructure matches the configuration.
[.terragrunt-stack/dev/.terragrunt-stack/network] terraform: No changes. Your infrastructure matches the configuration.
[.terragrunt-stack/prod/.terragrunt-stack/api] terraform: Plan: 1 to add, 2 to change, 1 to destroy.
[.terragrunt-stack/prod/.terragrunt-stack/network] terraform: No changes. Your infrastructure matches the configuration.
```

실제 변경은 prod api 하나(교체 1 + 수정 2)지만, 명령은 unit 4개를 모두 건드렸습니다(init, state 읽기·잠금). 이걸 apply로 했다면 4개 state 전부가 실행 대상이었습니다.

### LAB 4-6. 필터로 과녁 미리 보기

```bash
for f in 'api' 'name=api' './.terragrunt-stack/prod/**' '...network'; do
  printf '%-30s → ' "$f"; "$TERRAGRUNT" list --filter "$f" | tr -s ' \n' ' '; echo
done
"$TERRAGRUNT" list --filter type=unit --filter '!./.terragrunt-stack/prod/**'
```

예상 출력:

<!-- lab: expect -->
```text
api                            → .terragrunt-stack/dev/.terragrunt-stack/api .terragrunt-stack/prod/.terragrunt-stack/api
name=api                       → .terragrunt-stack/dev/.terragrunt-stack/api .terragrunt-stack/prod/.terragrunt-stack/api
./.terragrunt-stack/prod/**    → .terragrunt-stack/prod/.terragrunt-stack/api .terragrunt-stack/prod/.terragrunt-stack/network
...network                     → .terragrunt-stack/dev/.terragrunt-stack/network .terragrunt-stack/prod/.terragrunt-stack/network
.terragrunt-stack/dev/.terragrunt-stack/api
.terragrunt-stack/dev/.terragrunt-stack/network
```

- 이름 `api`는 dev·prod 양쪽에 걸립니다. **이름만으로 고르면 다른 환경까지 맞습니다.**
- 마지막 줄들: 합집합(type=unit) 뒤에 `!` 필터가 prod를 뺐습니다.
- `...network`에 api가 없는 것은 api가 network에 `dependency`로 연결되지 않았기 때문입니다.

### LAB 4-7. prod만 실행하기

```bash
"$TERRAGRUNT" --no-color stack run --filter './.terragrunt-stack/prod/**' $TG_RUN \
  -- plan -input=false -no-color -detailed-exitcode > plan.log 2>&1; echo "exit=$?"
grep -E 'terraform: (Plan:|No changes)' plan.log | cut -d' ' -f3- | sort
sed -n '/Run Summary/p' plan.log
```

예상 출력:

<!-- lab: expect -->
```text
exit=2
[.terragrunt-stack/prod/.terragrunt-stack/api] terraform: Plan: 1 to add, 2 to change, 1 to destroy.
[.terragrunt-stack/prod/.terragrunt-stack/network] terraform: No changes. Your infrastructure matches the configuration.
❯❯ Run Summary  2 units  76ms
```

더 좁히려면 필터를 겹칩니다: `--filter name=api --filter '!./.terragrunt-stack/dev/**'` → prod api 하나만 실행됩니다.

### LAB 4-8. stack clean 뒤에도 state는 남는다

```bash
"$TERRAGRUNT" --no-color stack clean 2>&1 | cut -d' ' -f3-
ls -A
sed -i '/stack "prod"/,/^}/ s/api_revision = 2/api_revision = 1/' terragrunt.stack.hcl
"$TERRAGRUNT" --no-color stack run $TG_RUN -- plan -input=false -no-color -detailed-exitcode > plan.log 2>&1; echo "exit=$?"
grep -cE 'terraform: No changes' plan.log
```

예상 출력:

<!-- lab: expect -->
```text
  Deleting stack directory: .terragrunt-stack
apply.log
plan.log
state
terragrunt.stack.hcl
exit=0
4
```

생성물이 모두 지워졌다가 다시 생성됐고, state가 `live/state/`에 있었기 때문에 4개 unit 모두 "변경 없음"입니다. state를 생성물 안(cache)에 뒀다면 `stack clean`이 곧 state 삭제였습니다.

### 정리

```bash
cd "$IAC_RUN" && rm -rf "$S"
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| `.terragrunt-stack/`은 매번 재생성 | 생성물을 손으로 고쳐도 사라짐 | 고칠 곳은 틀(catalog)이나 stack 파일 |
| `values`는 순서를 만들지 않음 | 의존 unit이 동시에 실행됨 | 틀 안에 `dependency` 블록 (경로도 values로) |
| `stack run apply` = 전체 자동 승인 | dev·prod가 한 명령으로 함께 바뀜 | 환경마다 별도 stack 파일, `--filter`로 좁히기, `--no-auto-approve` |
| 이름 필터는 환경을 가리지 않음 | `--filter api`가 dev·prod 모두 선택 | 경로 glob과 함께 쓰고 `list --filter`로 먼저 확인 |
| 틀 안의 상대 경로 | 생성 위치가 깊어져 source·state 경로가 깨짐 | 최상위에서 절대 경로를 계산해 values로 전달 |
| state를 생성물 안에 두면 | `stack clean`이 state 삭제가 됨 | `remote_state`로 생성물 밖(원격 backend)에 |
| 1.x에서 바뀐 옵션 | 예전 `--queue-include-dir`류는 도움말에서 빠짐 | 새 설정은 `--filter`로 작성 |
| stack이 커질수록 | plan 한 번에 init·state 잠금 수십 개 | 환경·소유 팀 단위로 stack을 나누기 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `values.x` 관련 오류 | 생성된 unit의 `terragrunt.values.hcl`에 그 키가 있는가. 선택 값은 `try(values.x, 기본값)` |
| 모듈을 못 찾음 | 생성 위치 기준 경로인가. `cat .terragrunt-stack/.../terragrunt.values.hcl`로 실제 값 확인 |
| 필터가 아무것도 안 고름 | `list --filter '<필터>'`로 먼저 확인. 경로 필터는 `./`로 시작, glob은 따옴표로 감싸기 |
| 순서대로 실행되지 않음 | 틀에 `dependency`가 있는가. `list --dag -l --dependencies`로 확인 |
| `stack clean` 후 전부 새로 만든다고 함 | state가 생성물 안(cache)에 있었음. `remote_state` 경로 확인 |

## 8. 소스·공식 문서로 더 보기

- [stack 블록과 생성 과정](https://docs.terragrunt.com/features/stacks/explicit/) · [실행 큐](https://docs.terragrunt.com/features/stacks/run-queue/)
- [filter 문법](https://docs.terragrunt.com/features/filter/graph/) · [run 명령](https://docs.terragrunt.com/reference/cli/commands/run/)
- [HCL 블록: unit·stack](https://docs.terragrunt.com/reference/hcl/blocks/)
- 소스: [Terragrunt v1.1.6](https://github.com/gruntwork-io/terragrunt/tree/v1.1.6)의 stack 생성·filter 부분, 이 코스의 [소스 지도](../source-reading.md)

## 확인 문제

1. `.terragrunt-stack/prod/.terragrunt-stack/api/terragrunt.hcl`을 직접 고쳤습니다. 다음 `stack run`에서 어떻게 되나요?
2. `--filter api -- apply`를 실행하면 LAB 구조에서 몇 개 unit이 바뀔 수 있나요? 더 안전하게 쓰려면?
3. network를 바꾸면 api도 같이 다시 계획되게 하려면 무엇을 추가해야 하나요?

<details><summary>답 보기</summary>

1. `stack run`이 실행 전에 다시 생성하므로 수정이 사라집니다. 틀(`catalog/units/service`)이나 stack 파일을 고칩니다.
2. dev api와 prod api 2개입니다. `list --filter`로 먼저 확인하고, 경로 glob(`./.terragrunt-stack/prod/**`)이나 `!` 필터를 겹쳐 하나로 좁힙니다.
3. api 틀에 network를 가리키는 `dependency` 블록을 넣습니다. 그러면 DAG에 화살표가 생겨 `...network` 필터나 실행 순서에 api가 포함됩니다.

</details>

---

[← 03 cache와 backend](03-cache-backend.md) · [학습 순서](../learning-path.md) · [다음 강의 →](05-effects-security.md)
