# 05. Hook·run_cmd·errors 딥다이브 — 설정 파일이 명령을 실행하는 순간들

[← 이전 강의](04-stacks-blast-radius.md) · [학습 순서·지원 범위](../learning-path.md) · [다음 강의 →](06-delivery-recovery.md)

[과정](../README.md) · [소스 지도](../source-reading.md) · [공식 문서: Hooks](https://docs.terragrunt.com/features/units/hooks)

설정 파일을 읽기만 해도 `run_cmd`에 적은 셸 명령이 실행될 수 있습니다. Terraform 명령 전후에 실행되는 **훅**과 실행 시점을 비교하고, `errors` 설정이 어떤 실패를 재시도하거나 무시하는지 확인합니다.

이 강의를 마치면:

- before/after/error hook이 실행되는 순서와 작업 폴더를 직접 기록으로 확인합니다.
- `run_cmd`가 `plan`뿐 아니라 `render`, `hcl validate`처럼 "읽기만 하는" 명령에서도 실행된다는 것을 숫자로 확인합니다.
- `errors { retry / ignore }`가 exit code를 어떻게 바꾸는지 보고, 비밀 값이 `TF_VAR_`·state·debug 파일로 흘러가는 경로를 추적합니다.

<a id="tg09"></a>
## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| before_hook | 출발 전 점검표 | `plan`이나 `apply`처럼 지정한 Terraform 명령을 실행하기 직전에 실행할 셸 명령입니다. |
| after_hook | 도착 후 기록 | 지정한 명령이 끝난 직후 실행합니다. `run_on_error = true`로 설정하면 명령이 실패해도 실행합니다. |
| error_hook | 사고 보고서 | 명령이 실패하고 오류 메시지가 `on_errors` 정규식과 맞을 때만 실행 |
| run_cmd | 설정 파일 속 계산기 | 설정을 읽어 값을 계산할 때 셸 명령을 실행하고 그 명령의 표준 출력을 사용합니다. |
| errors.retry | 다시 걸기 | 오류 메시지가 정규식과 맞으면 몇 번 더 시도 |
| errors.ignore | 못 본 척 | 오류 메시지가 맞으면 **실패를 성공(exit 0)으로 바꿈** |
| error-signals.json | 쪽지 | ignore 블록의 `signals` 값을 파일로 남겨 CI가 읽게 함 |
| iam_role | 출입증 바꿔 달기 | Terraform 실행 전에 AWS 역할(AssumeRole)로 전환 |
| TF_VAR_ 환경 변수 | 택배 상자 | Terragrunt가 `inputs`를 Terraform에 넘기는 통로 |

## 2. 구조

**그림 5-1. 논리 구조: 설정 읽기와 실행 단계**

```mermaid
flowchart LR
    subgraph Parse["① 설정 읽기 (모든 명령)"]
        H["terragrunt.hcl"] --> L["locals 평가"]
        L --> RC["run_cmd 실행"]
        L --> D["dependency output 읽기"]
    end
    subgraph Run["② 실행 (run 명령만)"]
        BH["before_hook"] --> TF["terraform plan/apply"]
        TF --> AH["after_hook"]
        TF -->|실패| EB{"errors 블록"}
        EB -->|retry 정규식 일치| TF
        EB -->|ignore 정규식 일치| OK["exit 0 + error-signals.json"]
        AH --> EH["error_hook<br/>실패했을 때만"]
    end
    Parse --> Run
    Run --> ENV["inputs → TF_VAR_* 환경 변수"]
```

**그림 5-2. 물리 구조: 명령 하나가 띄우는 자식 프로세스와 남기는 파일**

```mermaid
flowchart TB
    subgraph PC["작업 PC (unit 폴더)"]
        TG["terragrunt 프로세스"]
        RC["run_cmd 셸<br/>설정 읽을 때마다 실행"]
        DEPTF["terraform output<br/>dependency unit 폴더에서"]
        HOOK["before·after·error hook<br/>셸 명령"]
        TF["terraform plan/apply"]
        SIG[("error-signals.json")]
        ENV[("환경 변수<br/>TF_VAR_* · 비밀 포함 가능")]
    end
    TG -->|"fork·exec"| RC
    TG -->|"fork·exec"| DEPTF
    TG -->|"fork·exec"| HOOK
    TG -->|"fork·exec"| TF
    TG -->|"inputs 전달"| ENV
    TF -->|"상속"| ENV
    TG -->|"ignore 일치 시 쓰기"| SIG
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class TG,RC,DEPTF,HOOK,TF proc
    class SIG,ENV store
```

| 기능 | 언제 실행되나 | 작업 폴더 | 실행을 막는 방법 |
| --- | --- | --- | --- |
| `run_cmd` | 설정을 파싱할 때마다 (`render`, `hcl validate`, `run`, `run --all`) | `terragrunt.hcl`이 있는 폴더 | 없음. 파싱하면 실행됨 |
| before/after hook | `commands`에 적은 Terraform 명령 직전·직후 | `.terragrunt-cache/<해시>/<해시>` (Terraform 작업 폴더) | `--no-hooks` (1.1.6에서는 `optional-hooks` 실험 기능) |
| error_hook | 명령 실패 + `on_errors` 일치 | 위와 같음 | 위와 같음 |
| `errors` 블록 | Terraform 명령이 실패했을 때 | - | `--no-auto-retry`는 내장 자동 재시도만 끔 |
| `iam_role` / `--iam-assume-role` | Terraform 실행 전, 자격 증명 준비 단계 | - | 설정에서 제거 |

## 3. 동작 흐름: `terragrunt run -- plan` 한 번에 일어나는 일

**그림 5-3a. 동작 흐름: 실행 전 입력 준비와 훅 호출**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant TG as terragrunt
    participant SH as 셸
    U->>TG: run -- plan
    TG->>TG: terragrunt.hcl 파싱
    TG->>SH: run_cmd (locals 안)
    SH-->>TG: stdout → 값
    TG->>TG: inputs를 TF_VAR_* 로 변환
    TG->>SH: before_hook (cache 폴더에서)
```

실행 전 훅이 끝나면 Terraform의 종료 코드에 따라 다음 작업이 갈립니다.

**그림 5-3b. 동작 흐름: 실행 결과에 따른 후속 훅과 종료 코드**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant TG as terragrunt
    participant SH as 셸
    participant TF as terraform
    TG->>TF: terraform plan
    alt 성공
        TF-->>TG: exit 0/2
        TG->>SH: after_hook
    else 실패
        TF-->>TG: exit 1 + 오류 메시지
        TG->>TG: errors.ignore / retry 정규식 검사
        TG->>SH: after_hook (run_on_error = true일 때)
        TG->>SH: error_hook (on_errors 일치)
    end
    TG-->>U: 최종 exit code
```

- **2~4단계는 `run`이 아닌 명령에서도 일어납니다.** `render`나 `hcl validate`도 설정을 파싱하므로 `run_cmd`가 실행됩니다. `run_cmd` 안에서 파일을 쓰거나 API를 부르면, "설정 확인만 했는데" 부수효과가 생깁니다.
- **hook은 Terraform 작업 폴더(cache)에서 실행됩니다.** 상대 경로로 파일을 쓰면 cache 안에 생기므로, 남겨야 할 기록은 `${get_terragrunt_dir()}` 같은 절대 경로로 씁니다.
- 실행 순서는 소스 [`RunActionWithHooks`](https://github.com/gruntwork-io/terragrunt/blob/v1.1.6/internal/runner/run/run.go#L435)에 그대로 있습니다: before → (before가 성공했을 때만) 명령 → after → error.

## 4. 기능 한눈에

| 기능 | 설정 예 |
| --- | --- |
| 명령 전 hook | `before_hook "x" { commands = ["plan"]  execute = ["bash", "-c", "..."] }` |
| 실패해도 도는 after hook | `after_hook "x" { ... run_on_error = true }` |
| 오류 전용 hook | `error_hook "x" { commands = ["apply"]  execute = [...]  on_errors = [".*"] }` |
| 설정 안에서 명령 실행 | `run_cmd("bash", "-c", "echo hi")` |
| 로그에 출력 숨김 | `run_cmd("--terragrunt-quiet", "./get-secret.sh")` |
| 캐시 끄기 / 전역 캐시 | `run_cmd("--terragrunt-no-cache", "date", "+%s")`, `run_cmd("--terragrunt-global-cache", ...)` |
| 재시도 | `errors { retry "net" { retryable_errors = [".*timeout.*"]  max_attempts = 3  sleep_interval_sec = 5 } }` |
| 실패 무시 + CI 신호 | `errors { ignore "x" { ignorable_errors = [".*"]  message = "..."  signals = { safe_to_revert = true } } }` |
| AWS 역할 전환 | `iam_role = "arn:aws:iam::<계정>:role/<역할>"` 또는 `--iam-assume-role` |
| inputs 확인용 파일 | `terragrunt run --inputs-debug -- plan` → `terragrunt-debug.tfvars.json` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　명령 실행 시점과 오류 조건 → Hook 호출 순서와 재시도 여부

1. **Skydive에 요청** “이 실습에서 ‘명령 실행 시점과 오류 조건’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 디렉터리와 상태 파일 위치를 확인하고 첫 명령 묶음을 실행하세요. 변경 대상과 범위를 설명한 뒤 다음 단계로 가세요. 첫 실습은 ‘LAB 5-1. hook 세 종류의 실행 순서와 작업 폴더’입니다.
3. **결과 확인** **Hook 호출 순서와 재시도 여부**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** locals에 run&#95;cmd("./notify-slack.sh")를 넣으면 terragrunt render만 해도 알림이 갈까요?

실행기 계획 · 출력 대조 8 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[환경 준비](../../shared/environment.md)에서 만든 터미널(`$IAC_RUN`, `$TERRAFORM`, `$TERRAGRUNT`)에서 이어서 실행합니다. 모든 hook과 `run_cmd`는 실습 사본 안에 기록 파일을 쓰는 `echo`/`date`만 합니다. 명령을 짧게 쓰려고 함수 하나를 만듭니다.

```bash
tgrun() { "$TERRAGRUNT" --no-color --no-tips --log-level warn run --tf-path "$TERRAFORM" --no-auto-provider-cache-dir --tf-forward-stdout "$@" </dev/null; }
TG_LAB=$IAC_RUN/tg-lab
mkdir -p "$TG_LAB"
```

### LAB 5-1. hook 세 종류의 실행 순서와 작업 폴더

```bash
mkdir -p "$TG_LAB/hooks" && cd "$TG_LAB/hooks"
cat > terragrunt.hcl <<'EOF'
terraform {
  source = "${get_terragrunt_dir()}/../../provisioning/shared/modules/contract"

  before_hook "log_start" {
    commands = ["plan", "apply"]
    execute  = ["bash", "-c", "echo \"before cwd=$(basename $PWD)\" >> ${get_terragrunt_dir()}/hook.log"]
  }

  after_hook "log_end" {
    commands     = ["plan", "apply"]
    execute      = ["bash", "-c", "echo after >> ${get_terragrunt_dir()}/hook.log"]
    run_on_error = true
  }

  error_hook "log_error" {
    commands  = ["plan", "apply"]
    execute   = ["bash", "-c", "echo error-hook >> ${get_terragrunt_dir()}/hook.log"]
    on_errors = [".*"]
  }
}

inputs = {
  unit_name = get_env("LAB_UNIT_NAME", "hooks-lab")
}
EOF
tgrun -- plan -input=false -no-color | grep '^Plan:'
cat hook.log
```

예상 출력:

<!-- lab: expect -->
```text
Plan: 3 to add, 0 to change, 0 to destroy.
before cwd=pspwyY4Ewy2y6qDEGOUVBZAP05A
after
```

`cwd`가 unit 폴더(`hooks`)가 아니라 `.terragrunt-cache` 안의 해시 폴더입니다(해시 값은 환경마다 다름). 성공했으므로 error hook은 없습니다. 이제 일부러 실패시킵니다. 모듈의 변수 검사(소문자·숫자·하이픈만)를 어기는 이름을 넣습니다.

```bash
rm -f hook.log
LAB_UNIT_NAME="BAD NAME" tgrun -- plan -input=false -no-color 2>&1 | grep -o 'Error: Invalid value for variable' | sort -u; echo "exit=${PIPESTATUS[0]}"
cat hook.log
```

예상 출력:

<!-- lab: expect -->
```text
Error: Invalid value for variable
exit=1
before cwd=pspwyY4Ewy2y6qDEGOUVBZAP05A
after
error-hook
```

`run_on_error = true`인 after hook과 error hook이 모두 실행됐고, 최종 exit는 그대로 1입니다. hook은 실패를 고치지 않고 기록만 합니다.

### LAB 5-2. run_cmd는 "읽기만 하는" 명령에서도 실행된다

```bash
mkdir -p "$TG_LAB/runcmd" && cd "$TG_LAB/runcmd"
cat > terragrunt.hcl <<'EOF'
terraform {
  source = "${get_terragrunt_dir()}/../../provisioning/shared/modules/contract"
}

locals {
  stamp = run_cmd("--terragrunt-quiet", "bash", "-c", "echo parsed >> ${get_terragrunt_dir()}/run_cmd.log; echo runcmd-lab")
}

inputs = {
  unit_name = local.stamp
}
EOF
count() { wc -l < run_cmd.log 2>/dev/null || echo 0; }
"$TERRAGRUNT" --no-color --log-level warn render --format json >/dev/null 2>&1; echo "render 후: $(count)"
"$TERRAGRUNT" --no-color --log-level warn hcl validate >/dev/null 2>&1;     echo "hcl validate 후: $(count)"
tgrun -- plan -input=false -no-color >/dev/null 2>&1;                       echo "plan 후: $(count)"
tgrun -- plan -input=false -no-color | grep 'unit_name     ='
```

예상 출력:

<!-- lab: expect -->
```text
render 후: 1
hcl validate 후: 2
plan 후: 3
          + unit_name     = "runcmd-lab"
```

명령 하나마다 `run_cmd`가 한 번씩 실행됐습니다. `render`와 `hcl validate`는 Terraform을 부르지 않지만 설정을 파싱하므로 실행됩니다. 같은 프로세스 안에서는 "폴더 + 인자"를 키로 캐시하므로 한 명령 안에서 여러 번 참조해도 한 번만 실행됩니다. `--terragrunt-quiet`가 없으면 stdout(`runcmd-lab`)이 로그에도 찍힙니다.

### LAB 5-3. errors 블록: retry는 다시 하고, ignore는 성공으로 바꾼다

```bash
mkdir -p "$TG_LAB/errors" && cd "$TG_LAB/errors"
cat > terragrunt.hcl <<'EOF'
terraform {
  source = "${get_terragrunt_dir()}/../../provisioning/shared/modules/contract"
}

inputs = {
  unit_name = get_env("LAB_UNIT_NAME", "errors-lab")
}

errors {
  retry "invalid_name" {
    retryable_errors   = [".*Invalid value for variable.*"]
    max_attempts       = 3
    sleep_interval_sec = 1
  }
}
EOF
LAB_UNIT_NAME="BAD NAME" "$TERRAGRUNT" --no-color --no-tips run --tf-path "$TERRAFORM" --no-auto-provider-cache-dir -- plan -input=false -no-color </dev/null 2>&1 \
  | grep -E 'retryable|Attempt|max retry' | sed 's/^[0-9:. ]*//'; echo "exit=${PIPESTATUS[0]}"
```

예상 출력:

<!-- lab: expect -->
```text
WARN   Encountered retryable error: invalid_name
Attempt 1 of 3. Waiting 1 second(s) before retrying...
WARN   Encountered retryable error: invalid_name
Attempt 2 of 3. Waiting 1 second(s) before retrying...
ERROR  max retry attempts (3) reached for error: error occurred:
exit=1
```

입력이 잘못된 오류는 몇 번을 다시 해도 똑같이 실패합니다. retry는 네트워크 끊김·API 속도 제한처럼 **기다리면 풀리는 오류**에만 씁니다. 이제 ignore 블록을 앞에 추가합니다.

```bash
python3 - <<'PY'
p = "terragrunt.hcl"
s = open(p).read()
s = s.replace("errors {", '''errors {
  ignore "known_bad_name" {
    ignorable_errors = [".*Invalid value for variable.*"]
    message          = "lab: invalid name ignored"
    signals = {
      lab_ignored = true
    }
  }
''', 1)
open(p, "w").write(s)
PY
LAB_UNIT_NAME="BAD NAME" "$TERRAGRUNT" --no-color --no-tips run --tf-path "$TERRAFORM" --no-auto-provider-cache-dir -- plan -input=false -no-color </dev/null 2>&1 \
  | grep -E 'Ignoring|signals' | sed 's/^[0-9:. ]*//'; echo "exit=${PIPESTATUS[0]}"
cat error-signals.json
```

예상 출력:

<!-- lab: expect -->
```text
WARN   Ignoring error, reason: lab: invalid name ignored
WARN   Writing error signals to $IAC_RUN/tg-lab/errors/error-signals.json
exit=0
{
  "lab_ignored": true
}
```

**Terraform plan은 실패했는데 exit는 0입니다.** CI가 exit code만 보면 "성공"으로 기록합니다. ignore를 쓰는 unit은 CI에서 `error-signals.json`이 생겼는지 반드시 따로 검사해야 합니다. 정규식 앞에 `!`를 붙이면 "이 오류는 무시하지 말 것"을 지정할 수 있습니다.

<a id="tg10"></a>
### LAB 5-4. 비밀 값이 지나가는 길: 환경 변수 → TF_VAR → state → debug 파일

`sensitive = true`인 변수 하나만 가진 작은 모듈을 만들고, 가짜 토큰을 환경 변수로 넘깁니다.

```bash
mkdir -p "$TG_LAB/secret/module" && cd "$TG_LAB/secret"
cat > module/main.tf <<'EOF'
variable "token" {
  type      = string
  sensitive = true
}

resource "terraform_data" "consumer" {
  input = var.token
}

output "token_length" {
  value     = length(var.token)
  sensitive = true
}
EOF
cat > terragrunt.hcl <<'EOF'
terraform {
  source = "${get_terragrunt_dir()}/module"
}

inputs = {
  token = get_env("LAB_TOKEN")
}
EOF
export LAB_TOKEN="fake-$(od -An -N4 -tx1 /dev/urandom | tr -d ' \n')"
tgrun -- apply -input=false -no-color -auto-approve | grep -E 'Apply complete|token_length'
STATE=$(find .terragrunt-cache -name terraform.tfstate | head -1)
echo "state 안 토큰 등장 횟수: $(grep -c "$LAB_TOKEN" "$STATE")"
jq -c '.resources[0].instances[0].attributes.input' "$STATE"
```

예상 출력(토큰 값은 매번 다름):

<!-- lab: expect -->
```text
  + token_length = (sensitive value)
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
token_length = <sensitive>
state 안 토큰 등장 횟수: 2
{"value":"fake-3ea968ae","type":"string"}
```

화면에는 `<sensitive>`로 가려졌지만 **state 파일에는 평문**으로 들어 있습니다. 그리고 이 unit은 `remote_state`가 없어서 state가 `.terragrunt-cache` 안에 생겼습니다. cache를 지우면 state도 사라집니다. 이번에는 inputs 확인용 debug 파일을 만듭니다.

```bash
tgrun --inputs-debug -- plan -input=false -no-color >/dev/null 2>&1
ls -l terragrunt-debug.tfvars.json
cat terragrunt-debug.tfvars.json
unset LAB_TOKEN
tgrun -- plan -input=false -no-color 2>&1 | grep -m1 -o 'Required environment variable LAB_TOKEN - not found'
```

예상 출력:

<!-- lab: expect -->
```text
-rw------- 1 root root 31 Dec  6 08:17 terragrunt-debug.tfvars.json
{
  "token": "fake-3ea968ae"
}
Required environment variable LAB_TOKEN - not found
```

`--inputs-debug`는 inputs를 **unit 폴더(cache 밖)**에 평문 JSON으로 씁니다. 권한은 `600`이지만 Git에 올리거나 CI 아티팩트로 남기면 유출됩니다. 기본값 없는 `get_env("LAB_TOKEN")`는 값이 없을 때 파싱 단계에서 바로 실패하므로, "빈 비밀로 apply"하는 사고를 막아 줍니다.

### LAB 5-5. AWS 역할 전환 설정 읽기 (계정 없이)

실제 AWS 호출 없이, `iam_role`이 설정에 어떻게 들어가는지만 확인합니다.

```bash
cd "$TG_LAB/hooks"
printf '\niam_role = "arn:aws:iam::111122223333:role/lab-readonly"\n' >> terragrunt.hcl
"$TERRAGRUNT" --no-color --log-level warn render --format json 2>/dev/null | jq -r '.iam_role'
sed -i '/iam_role/d' terragrunt.hcl
```

예상 출력:

<!-- lab: expect -->
```text
arn:aws:iam::111122223333:role/lab-readonly
```

이 상태로 `run -- plan`을 하면 Terragrunt가 Terraform을 부르기 전에 AWS STS AssumeRole을 호출하고, 받은 임시 자격 증명을 환경 변수로 넘깁니다. 자격 증명이 없는 이 실습 환경에서는 그 단계에서 실패하므로 `render`까지만 합니다.

### 정리

```bash
cd "$IAC_RUN" && rm -rf "$TG_LAB/hooks" "$TG_LAB/runcmd" "$TG_LAB/errors" "$TG_LAB/secret"
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| `run_cmd`는 파싱마다 실행 | `render`, `hcl validate`, `list --dag`, 의존 unit 파싱에서도 명령이 돈다 | `run_cmd`는 값을 **읽기만** 하는 명령(조회)으로 제한. 쓰기·배포는 hook으로 |
| `run --all`에서는 unit마다 실행 | `root.hcl`의 `run_cmd`가 unit 수만큼 실행(4 unit → 4번 실측) | 폴더와 무관한 값이면 `--terragrunt-global-cache` |
| hook은 cache 폴더에서 실행 | 상대 경로로 쓴 파일이 `.terragrunt-cache` 안에 생겨 사라짐 | `${get_terragrunt_dir()}` 절대 경로, 또는 `working_dir` 속성 |
| before hook 실패 시 명령 생략 | Terraform이 아예 실행되지 않음, after/error hook은 실행 | before hook은 점검(포맷·lint)만 넣고 빠르게 실패 |
| `errors.ignore`는 exit 0 | CI가 성공으로 착각 | `error-signals.json` 존재 검사를 CI 단계로 추가 |
| `errors.retry`는 같은 입력으로 재실행 | 입력 오류·권한 오류는 시간만 낭비 | 일시적 오류 메시지(timeout, throttling)만 정규식에 넣기 |
| `--no-hooks`는 실험 기능 | 1.1.6에서는 `--experiment optional-hooks` 없이 쓸 수 없음 | hook이 문제면 설정에서 직접 제거 |
| `sensitive`는 화면만 가림 | state·plan 파일·debug 파일에는 평문 | state backend 암호화와 접근 제어, `--inputs-debug` 파일 즉시 삭제 |
| inputs는 `TF_VAR_*` 환경 변수로 전달 | 같은 프로세스의 hook·하위 명령이 값을 볼 수 있음 | hook에 비밀이 필요 없으면 hook에서 쓰지 않기 |
| `iam_role`은 Terraform 실행 전 STS 호출 | 자격 증명이 없으면 plan 전에 실패 | CI에서는 `--iam-assume-role-web-identity-token`(OIDC) 사용 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| hook이 쓴 파일이 안 보임 | 상대 경로를 썼는가 → `.terragrunt-cache/*/*/` 안을 확인 |
| `render`만 했는데 외부 시스템에 흔적이 남음 | `locals`의 `run_cmd`. `--log-level debug`로 `run_cmd output` 줄 확인 |
| plan이 실패했는데 CI가 초록색 | `errors.ignore` 블록, unit 폴더의 `error-signals.json` |
| 같은 오류로 몇 분씩 멈춤 | `errors.retry`의 `max_attempts × sleep_interval_sec`, 내장 자동 재시도(`--no-auto-retry`로 비교) |
| `Required environment variable ... not found` | 기본값 없는 `get_env`. CI 비밀 주입 단계가 Terragrunt보다 먼저 실행됐는가 |
| 비밀이 로그에 찍힘 | `run_cmd`에 `--terragrunt-quiet`가 있는가, Terraform output에 `sensitive = true`가 있는가 |

## 8. 소스·공식 문서로 더 보기

- hook 설정과 `run_on_error`, `working_dir`: [Hooks](https://docs.terragrunt.com/features/units/hooks)
- `run_cmd`의 특수 인자와 캐시 규칙: [Functions — run_cmd](https://docs.terragrunt.com/reference/hcl/functions#run_cmd)
- `errors` 블록(retry/ignore/signals): [Blocks — errors](https://docs.terragrunt.com/reference/hcl/blocks#errors)
- `iam_role`, OIDC, `--auth-provider-cmd`: [Authentication](https://docs.terragrunt.com/features/units/authentication), [Attributes — iam_role](https://docs.terragrunt.com/reference/hcl/attributes#iam_role)
- 소스(v1.1.6): hook 순서 `internal/runner/run/run.go`의 `RunActionWithHooks`, hook 실행 `internal/runner/run/hook.go`, `run_cmd` 캐시 `pkg/config/config_helpers.go`의 `runCommandImpl`, inputs → `TF_VAR_` 변환 `SetTerragruntInputsAsEnvVars`

## 확인 문제

1. `locals`에 `run_cmd("./notify-slack.sh")`를 넣으면 `terragrunt render`만 해도 알림이 갈까요?
2. after hook에 `run_on_error = true`가 없으면 plan 실패 시 after hook은 실행될까요? error hook은요?
3. `errors.ignore`로 무시한 unit이 있는 파이프라인에서 exit code 0만 보고 다음 단계(apply)로 넘어가면 어떤 위험이 있나요?
4. `sensitive = true` 변수의 값이 디스크에 평문으로 남는 곳 세 군데를 LAB에서 찾은 대로 적으세요.

<details><summary>답 보기</summary>

1. 갑니다. `render`도 설정을 파싱하고, 파싱 중에 `run_cmd`가 실행됩니다(LAB 5-2에서 render 후 카운트 1). 알림 같은 부수효과는 `after_hook`으로 옮깁니다.
2. after hook은 실행되지 않습니다. error hook은 `on_errors` 정규식이 오류 메시지와 맞으면 실행됩니다.
3. plan이 실제로 만들어지지 않았거나 일부 unit이 실패했는데도 "검토 완료"로 기록됩니다. 다음 단계가 이전 계획이나 다른 상태를 적용할 수 있습니다. `error-signals.json`을 검사해 멈춰야 합니다.
4. state 파일(`terraform.tfstate`, 여기서는 cache 안), `--inputs-debug`가 만든 `terragrunt-debug.tfvars.json`, 저장한 plan 파일(`-out`). 화면 출력에서만 `<sensitive>`로 가려집니다.

</details>

---

[← 이전 강의](04-stacks-blast-radius.md) · [학습 순서·지원 범위](../learning-path.md) · [다음 강의 →](06-delivery-recovery.md)
