# 06. 배포 흐름과 부분 실패 복구 딥다이브 — 여러 unit 중 하나가 깨졌을 때

[← 이전 강의](05-effects-security.md) · [학습 순서·지원 범위](../learning-path.md) · [다음 강의 →](07-research-capstone.md)

[과정](../README.md) · [로컬 실습](../labs/README.md) · [공식 문서: Run Queue](https://docs.terragrunt.com/features/stacks/run-queue)

`run --all`로 여러 작업을 실행하다 하나가 실패하면 그 결과를 기다리던 작업도 멈춥니다. 독립적인 작업은 이미 끝났을 수 있습니다. 실행 보고서와 작업별 state를 대조해 다시 적용할 범위를 정합니다.

이 강의를 마치면:

- `run --all plan`의 합계 exit code(0/1/2) 규칙과 실행 보고서(`--report-file`)를 읽습니다.
- 일부러 실패하는 unit으로 Succeeded / Failed / Early Exit을 재현하고, `--queue-ignore-errors`와의 차이를 봅니다.
- 부분 apply 후 state를 unit별로 점검하고, mock 값이 실제 state에 들어가는 함정을 직접 겪고 고칩니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Run queue | 줄 서기 | `run --all`이 작업 간 의존 관계를 바탕으로 정한 실행 순서입니다. |
| Succeeded | 통과 | 해당 작업의 Terraform 명령이 성공적으로 끝났습니다. |
| Failed | 탈락 | 해당 작업을 실행하는 중 오류가 발생해 명령이 실패했습니다. |
| Early Exit | 앞사람이 넘어져서 못 감 | 의존하는 unit이 실패해서 **아예 실행하지 않음** |
| 합계 exit code | 반 전체 성적표 | unit별 exit code를 하나로 합친 값. 하나라도 1이면 1 |
| `--report-file` | 출석부 | unit별 결과·이유·시간을 JSON/CSV로 저장 |
| `--out-dir` | 계획서 보관함 | unit별 saved plan을 `<폴더>/<unit>/tfplan.tfplan`으로 저장하고 apply 때 다시 사용 |
| mock_outputs | 임시 번호표 | 의존 unit에 아직 output이 없을 때 plan용으로 쓰는 가짜 값 |
| `--filter` | 명단 고르기 | `app...`(app과 그 의존 대상), `...app`(app과 app에 기대는 unit)처럼 대상 선택 |

## 2. 구조

이 강의 LAB에서 만드는 4-unit 구성입니다. `side`는 아무와도 연결되지 않은 unit입니다.

**그림 6-1. 논리 구조: 의존 관계와 실패 전파 예시**

```mermaid
flowchart LR
    base["base<br/>state: base/terraform.tfstate"] --> app["app<br/>dependency base"]
    app --> web["web<br/>dependency app"]
    side["side<br/>독립"]
    subgraph 실행 결과 예시: app 실패
        direction LR
        s1["base ✓ Succeeded"]
        s2["side ✓ Succeeded"]
        s3["app ✗ Failed"]
        s4["web ⏭ Early Exit"]
    end
```

**그림 6-2. 물리 구조: unit별 state 파일과 실패 후 남는 것**

```mermaid
flowchart TB
    subgraph PC["작업 PC 또는 CI 러너"]
        TG["terragrunt run --all apply"]
        subgraph U1["base/"]
            S1[("terraform.tfstate<br/>적용 완료")]
        end
        subgraph U2["app/"]
            S2[("terraform.tfstate<br/>일부만 적용될 수 있음")]
            LK[("잠금 파일<br/>강제 종료 시 남음")]
        end
        subgraph U3["web/"]
            S3[("terraform.tfstate<br/>그대로")]
        end
        REP[("실행 보고서<br/>--report-file")]
    end
    TG -->|"apply 성공"| S1
    TG -->|"apply 실패"| S2
    TG -.->|"잠금"| LK
    TG -.->|"Early Exit, 실행 안 함"| S3
    TG -->|"unit별 결과"| REP
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class TG proc
    class S1,S2,S3,LK,REP store
```

| 구성 | 하는 일 | 위치 |
| --- | --- | --- |
| discovery | 폴더에서 `terragrunt.hcl`을 찾고 dependency를 읽어 DAG 생성 | `internal/discovery` |
| queue | unit마다 상태(pending → running → succeeded/failed/early exit) 관리 | `internal/queue/queue.go` |
| runner pool | `--parallelism` 개수만큼 unit을 동시에 실행 | `internal/runner` |
| 합계 exit code | unit별 `-detailed-exitcode`를 합침 | `internal/tf/detailed_exitcode.go` |
| state | **unit마다 따로** 존재. 여러 unit을 한 번에 되돌리는 기능 없음 | 각 unit의 backend |

<a id="tg11"></a>
## 3. 동작 흐름: `run --all apply` 중 app이 실패하면

**그림 6-3. 동작 흐름: `run --all apply`가 실패를 전파하는 순서**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant Q as queue
    participant B as base
    participant S as side
    participant A as app
    participant W as web
    U->>Q: run --all -- apply
    Q->>Q: DAG 계산 (base→app→web, side)
    par 의존 없는 unit 동시 실행
        Q->>B: apply
        B-->>Q: 성공 (state 기록)
    and
        Q->>S: apply
        S-->>Q: 성공 (state 기록)
    end
    Q->>A: apply (base output 읽음)
    A-->>Q: 실패
    Q->>Q: FailEntry: app에 기대는 unit을 Early Exit 처리
    Q--xW: 실행 안 함
    Q-->>U: Succeeded 2 · Failed 1 · Early Exits 1, exit 1
```

- **base와 side의 변경은 그대로 남습니다.** Terragrunt는 성공한 unit을 되돌리지 않습니다. 다시 실행하면 base·side는 "변경 없음", app·web만 계획됩니다.
- 7단계 규칙은 소스 [`FailEntry`](https://github.com/gruntwork-io/terragrunt/blob/v1.1.6/internal/queue/queue.go#L457)에 있습니다. `--fail-fast`면 아직 시작 안 한 **모든** unit을 Early Exit, `--queue-ignore-errors`면 아무도 Early Exit 처리하지 않습니다.
- 합계 exit code 규칙([`GetFinalDetailedExitCode`](https://github.com/gruntwork-io/terragrunt/blob/v1.1.6/internal/tf/detailed_exitcode.go#L58)): 하나라도 1 이상 오류면 그 값, 오류 없이 하나라도 2면 2, 모두 0이면 0.

## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 실행 순서 보기 | `terragrunt list --dag --tree`, `terragrunt dag graph` |
| 전체 계획 + 변경 여부 | `terragrunt run --all -- plan -detailed-exitcode` |
| 대상 좁히기 | `terragrunt run --all --filter 'app...' -- plan` |
| 실행 보고서 | `terragrunt run --all --report-file report.json -- plan` |
| 실패해도 계속 | `terragrunt run --all --queue-ignore-errors -- plan` |
| 첫 실패에 전부 중단 | `terragrunt run --all --fail-fast -- plan` |
| 동시 실행 수 제한 | `terragrunt run --all --parallelism 1 -- plan` |
| unit별 saved plan 저장/적용 | `run --all --out-dir plans -- plan` → `run --all --out-dir plans -- apply` |
| 한 unit만 검토 후 적용 | `cd app && terragrunt run -- plan -out=$PWD/x.tfplan` → `terragrunt run -- apply $PWD/x.tfplan` |
| 자동 승인 끄기 | `run --all --no-auto-approve -- apply` (`run --all apply`는 기본으로 `-auto-approve`를 붙임) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　중간 unit의 실패 → 완료된 작업과 다시 실행할 범위

1. **Skydive에 요청** “이 실습에서 ‘중간 unit의 실패’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 디렉터리와 상태 파일 위치를 확인하고 첫 명령 묶음을 실행하세요. 변경 대상과 범위를 설명한 뒤 다음 단계로 가세요. 첫 실습은 ‘LAB 6-1. 4-unit 스택 만들고 실행 순서 확인’입니다.
3. **결과 확인** **완료된 작업과 다시 실행할 범위**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** run --all plan -detailed-exitcode 결과 unit별 exit가 0, 2, 0, 2라면 합계는? 0, 2, 1, 0이라면?

실행기 계획 · 출력 대조 9 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[환경 준비](../../shared/environment.md)의 터미널(`$IAC_RUN`, `$TERRAFORM`, `$TERRAGRUNT`)에서 실행합니다. 모든 unit은 built-in `terraform_data`만 쓰는 공용 모듈을 사용하고 state는 각 unit 폴더에 둡니다.

```bash
TGF=(--no-color --no-tips run --tf-path "$TERRAFORM" --no-auto-provider-cache-dir)
D=$IAC_RUN/tg-lab/deploy
mkdir -p "$D"/{base,app,web,side} && cd "$D"
```

### LAB 6-1. 4-unit 스택 만들고 실행 순서 확인

```bash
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
for u in base side; do
cat > $u/terragrunt.hcl <<EOF
include "root" {
  path = find_in_parent_folders("root.hcl")
}

inputs = {
  unit_name = "$u"
}
EOF
done
cat > app/terragrunt.hcl <<'EOF'
include "root" {
  path = find_in_parent_folders("root.hcl")
}

dependency "base" {
  config_path                             = "../base"
  mock_outputs                            = { unit_name = "mock-base" }
  mock_outputs_allowed_terraform_commands = ["plan"]
}

inputs = {
  unit_name     = get_env("APP_NAME", "app")
  upstream_unit = dependency.base.outputs.unit_name
}
EOF
cat > web/terragrunt.hcl <<'EOF'
include "root" {
  path = find_in_parent_folders("root.hcl")
}

dependency "app" {
  config_path                             = "../app"
  mock_outputs                            = { unit_name = "mock-app" }
  mock_outputs_allowed_terraform_commands = ["plan"]
}

inputs = {
  unit_name     = "web"
  upstream_unit = dependency.app.outputs.unit_name
}
EOF
"$TERRAGRUNT" --no-color list --dag --tree
for f in 'app...' '...app'; do echo "$f → $("$TERRAGRUNT" --no-color list --filter "$f" | xargs)"; done
```

예상 출력:

<!-- lab: expect -->
```text
.
├── side
╰── base
    ╰── app
        ╰── web
app... → app base
...app → app web
```

`app...`은 "app과 app이 기대는 것", `...app`은 "app과 app에 기대는 것"입니다. app을 고쳤을 때 다시 계획할 범위는 `...app`입니다.

### LAB 6-2. 전체 계획과 합계 exit code

```bash
"$TERRAGRUNT" "${TGF[@]}" --all -- plan -input=false -no-color -detailed-exitcode </dev/null > plan-all.log 2>&1; echo "exit=$?"
grep -A4 'Run Summary' plan-all.log
grep -E 'upstream_unit = ' plan-all.log | sed 's/^[0-9:. ]*//'
```

예상 출력:

<!-- lab: expect match=lines -->
```text
exit=2
❯❯ Run Summary  4 units  309ms
   ────────────────────────────
   Succeeded    4

STDOUT [base] terraform:           + upstream_unit = "none"
STDOUT [side] terraform:           + upstream_unit = "none"
STDOUT [app] terraform:           + upstream_unit = "mock-base"
STDOUT [web] terraform:           + upstream_unit = "mock-app"
```

(base·side의 `upstream_unit = "none"` 줄도 함께 나옵니다. 시간 값은 환경마다 다릅니다.) 네 unit 모두 "변경 있음(2)"이라 합계도 2입니다. app·web은 앞 unit이 아직 apply되지 않아 **mock 값으로 계획**됐습니다. 이 계획은 미리보기일 뿐 그대로 적용할 계획이 아닙니다.

### LAB 6-3. plan 단계의 실패: 보고서와 Early Exit

app 이름을 모듈 검사에 걸리는 값으로 바꿔 실패시킵니다.

```bash
export APP_NAME="BAD NAME"
"$TERRAGRUNT" "${TGF[@]}" --all --report-file "$D/report.json" -- plan -input=false -no-color -detailed-exitcode </dev/null > plan-bad.log 2>&1; echo "exit=$?"
grep -A6 'Run Summary' plan-bad.log
jq -r '.[] | "\(.Name)\t\(.Result)\t\(.Reason // "-")\t\(.Cause // "-" | split("\n")[0])"' report.json
```

예상 출력:

<!-- lab: expect match=lines -->
```text
exit=1
❯❯ Run Summary  4 units  187ms
   ────────────────────────────
   Succeeded    2
   Failed       1
   Early Exits  1

08:17:43.627 ERROR  2 errors occurred:
side	succeeded	-	-
base	succeeded	-	-
app	failed	run error	error occurred:
web	early exit	ancestor error	app
```

동시에 실행되는 base·side의 순서는 바뀔 수 있습니다. web은 실행조차 되지 않았고, 보고서에 원인(`Cause: app`)이 남았습니다. 같은 실패를 `--queue-ignore-errors`로 돌려 봅니다.

```bash
"$TERRAGRUNT" "${TGF[@]}" --all --queue-ignore-errors -- plan -input=false -no-color -detailed-exitcode </dev/null > plan-ign.log 2>&1; echo "exit=$?"
grep -A4 'Run Summary' plan-ign.log
grep -E '\[web\].*upstream_unit' plan-ign.log | sed 's/^[0-9:. ]*//'
```

예상 출력:

<!-- lab: expect -->
```text
exit=1
❯❯ Run Summary  4 units  277ms
   ────────────────────────────
   Succeeded    3
   Failed       1

STDOUT [web] terraform:           + upstream_unit = "mock-app"
```

web이 실행됐지만 **실패한 app 대신 mock 값**으로 계획했습니다. `--queue-ignore-errors`는 "나머지 unit의 오류도 한 번에 모아 보기"에 쓰고, 그 결과를 승인용 계획으로 쓰지 않습니다. 이 구성에서 `--fail-fast`와 `--parallelism 1`을 붙여도 결과(2/1/1)는 같습니다. base·side가 app보다 먼저 끝나기 때문입니다.

<a id="tg12"></a>
### LAB 6-4. 부분 apply 실패 재현과 unit별 state 점검

`run --all apply`는 각 unit에 `-auto-approve`를 자동으로 붙입니다. 합성 자원만 있는 이 실습에서만 일부러 그대로 씁니다.

```bash
"$TERRAGRUNT" "${TGF[@]}" --all -- apply -input=false -no-color </dev/null > apply-bad.log 2>&1; echo "exit=$?"
grep -A6 'Run Summary' apply-bad.log
grep 'Apply complete' apply-bad.log | sed 's/^[0-9:. ]*//'
for u in base app web side; do
  if [ -f $u/terraform.tfstate ]; then echo "$u: 객체 $(jq '[.resources[].instances[]]|length' $u/terraform.tfstate)개, serial $(jq .serial $u/terraform.tfstate)"
  else echo "$u: state 없음"; fi
done
```

예상 출력:

<!-- lab: expect match=lines -->
```text
exit=1
❯❯ Run Summary  4 units  162ms
   ────────────────────────────
   Succeeded    2
   Failed       1
   Early Exits  1

08:17:44.270 ERROR  2 errors occurred:
STDOUT [side] terraform: Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
STDOUT [base] terraform: Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
base: 객체 3개, serial 4
app: state 없음
web: state 없음
side: 객체 3개, serial 4
```

명령은 실패(exit 1)했지만 **base와 side는 이미 적용**됐습니다. "실패했으니 아무것도 안 바뀌었다"고 보고하면 틀립니다.

### LAB 6-5. 복구: 남은 부분만 다시 계획하기 — 그리고 mock 함정

원인(잘못된 이름)을 고치고 unit별 saved plan을 만듭니다.

```bash
unset APP_NAME
"$TERRAGRUNT" "${TGF[@]}" --all --out-dir "$D/plans" -- plan -input=false -no-color -detailed-exitcode </dev/null > plan-fix.log 2>&1; echo "exit=$?"
grep -E 'Plan:|No changes|\[(app|web)\].*upstream_unit' plan-fix.log | sed 's/^[0-9:. ]*//'
find plans -type f | sort
```

예상 출력:

<!-- lab: expect match=lines -->
```text
exit=2
STDOUT [side] terraform: No changes. Your infrastructure matches the configuration.
STDOUT [base] terraform: No changes. Your infrastructure matches the configuration.
STDOUT [app] terraform:           + upstream_unit = "base"
STDOUT [app] terraform: Plan: 3 to add, 0 to change, 0 to destroy.
STDOUT [web] terraform:           + upstream_unit = "mock-app"
STDOUT [web] terraform: Plan: 3 to add, 0 to change, 0 to destroy.
plans/app/tfplan.tfplan
plans/base/tfplan.tfplan
plans/side/tfplan.tfplan
plans/web/tfplan.tfplan
```

base·side는 이미 반영돼 "변경 없음"입니다. app은 진짜 base output을 받았지만, **web 계획에는 `mock-app`이 들어 있습니다.** app이 아직 apply 전이기 때문입니다. 이 계획 묶음을 그대로 적용하면 어떻게 되는지 확인합니다.

```bash
"$TERRAGRUNT" "${TGF[@]}" --all --out-dir "$D/plans" -- apply -input=false -no-color </dev/null > apply-plans.log 2>&1; echo "exit=$?"
grep 'Apply complete' apply-plans.log | sed 's/^[0-9:. ]*//'
jq -c '.resources[] | select(.name=="unit") | .instances[0].attributes.input.value' web/terraform.tfstate
```

예상 출력:

<!-- lab: expect match=lines -->
```text
exit=0
STDOUT [side] terraform: Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
STDOUT [base] terraform: Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
STDOUT [app] terraform: Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
STDOUT [web] terraform: Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
{"revision":1,"unit_name":"web","upstream_unit":"mock-app"}
```

모두 성공(exit 0)인데 **web의 실제 state에 가짜 값 `mock-app`이 저장**됐습니다. `mock_outputs_allowed_terraform_commands = ["plan"]`은 apply 단계에서 mock을 막지만, plan 단계에 이미 mock이 들어간 saved plan은 막지 못합니다. 다시 계획하면 드러납니다.

```bash
"$TERRAGRUNT" "${TGF[@]}" --all -- plan -input=false -no-color -detailed-exitcode </dev/null > plan-after.log 2>&1; echo "exit=$?"
grep -E '\[web\].*(~ upstream_unit|Plan:)' plan-after.log | sed 's/^[0-9:. ]*//'
```

예상 출력:

<!-- lab: expect -->
```text
exit=2
STDOUT [web] terraform:           ~ upstream_unit = "mock-app" -> "app"
STDOUT [web] terraform: Plan: 0 to add, 3 to change, 0 to destroy.
```

web 하나만 새로 계획·검토·적용해 고칩니다.

```bash
cd "$D/web"
"$TERRAGRUNT" --no-color --no-tips --log-level warn run --tf-path "$TERRAFORM" --no-auto-provider-cache-dir --tf-forward-stdout \
  -- plan -input=false -no-color -out="$PWD/fix.tfplan" </dev/null | grep -E '~ upstream_unit|Plan:'
"$TERRAGRUNT" --no-color --no-tips --log-level warn run --tf-path "$TERRAFORM" --no-auto-provider-cache-dir --tf-forward-stdout \
  -- apply -input=false -no-color "$PWD/fix.tfplan" </dev/null | grep 'Apply complete'
cd "$D"
"$TERRAGRUNT" "${TGF[@]}" --all -- plan -input=false -no-color -detailed-exitcode </dev/null >/dev/null 2>&1; echo "최종 exit=$?"
for u in base app web side; do echo "$u lineage=$(jq -r .lineage $u/terraform.tfstate | cut -c1-8) serial=$(jq .serial $u/terraform.tfstate)"; done
```

예상 출력(lineage 값은 실행마다 다르고, serial은 병렬 실행 순서에 따라 1씩 달라질 수 있어 비교하지 않음):

<!-- lab: expect -->
```text
          ~ upstream_unit = "mock-app" -> "app"
Plan: 0 to add, 3 to change, 0 to destroy.
Apply complete! Resources: 0 added, 1 changed, 0 destroyed.
최종 exit=0
base lineage=71661948
app lineage=75c2deb4
web lineage=4926dd5e
side lineage=98a4c0bd
```

plan은 "3 to change"였는데 실제 변경은 1개입니다. 두 component는 unit의 output을 참조해 "바뀔 수도 있음"으로 표시됐지만, apply 후 실제 값이 같아 변경되지 않았습니다. 최종 exit 0이면 네 unit 모두 코드와 state가 일치합니다. lineage가 모두 다른 것은 state가 unit마다 독립이라는 뜻입니다.

**올바른 순서:** 의존 체인이 있으면 `run --all --out-dir`로 한 번에 계획·적용하지 말고, 앞 unit(app) 적용 → 뒤 unit(web) **새로** 계획 → 검토 → 적용 순으로 갑니다.

### 정리

```bash
cd "$IAC_RUN" && rm -rf "$IAC_RUN/tg-lab/deploy"
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| unit 간 rollback 없음 | 실패해도 앞서 성공한 unit의 변경은 남음 | 실패 후 unit별 state·`report.json` 확인, 남은 범위만 재계획 |
| `run --all apply`는 자동 승인 | 각 unit에 `-auto-approve`가 붙어 확인 없이 적용 | 운영은 unit별 saved plan, 또는 `--no-auto-approve` |
| mock이 saved plan에 남음 | 성공(exit 0)인데 state에 가짜 값 | 의존 체인은 앞 unit apply 후 뒤 unit 재계획, plan에서 `mock-` 문자열 검사 |
| `--queue-ignore-errors` | 실패한 unit 뒤도 실행, mock이나 옛 output으로 계획 | 오류 수집용으로만, 승인 계획으로 쓰지 않기 |
| 합계 exit code | 0/2가 섞이면 2, 하나라도 오류면 1 → 어느 unit인지 모름 | `--report-file`로 unit별 결과 저장 |
| plan 표시와 실제 변경 수 차이 | unknown 전파로 "3 to change"가 실제 1개 | apply 결과의 `Resources:` 줄과 재계획 exit 0으로 확인 |
| state는 unit마다 따로 | 여러 unit을 한 번에 원자적으로 바꿀 수 없음 | 같이 바뀌어야 하는 자원은 같은 unit에 둠 |
| `--fail-fast`의 효과는 타이밍에 좌우 | 이미 끝난 unit은 그대로 성공 | 중단 범위를 기대하지 말고 결과 보고서로 판단 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `run --all`이 exit 1인데 어떤 unit이 문제인지 모름 | `Run Summary`, `--report-file` JSON의 `Result`·`Reason`·`Cause` |
| unit이 실행되지 않음(Early Exit) | `Cause`에 적힌 앞 unit의 실패, `list --dag --tree`로 의존 경로 |
| 다시 실행했더니 일부 unit이 "No changes" | 정상. 이전 실행에서 이미 적용된 unit |
| state에 `mock-` 값이 보임 | mock이 들어간 saved plan을 적용했는가. 해당 unit 재계획 후 적용 |
| apply 후에도 재계획이 계속 2 | 의존 output이 바뀌어 뒤 unit이 갱신 필요. `...<unit>` 필터로 영향 범위 재계획 |
| 계획 파일이 어디 있는지 모름 | `--out-dir` 사용 시 `<폴더>/<unit 경로>/tfplan.tfplan` |

## 8. 소스·공식 문서로 더 보기

- queue 동작과 실패 전파: [Run Queue](https://docs.terragrunt.com/features/stacks/run-queue)
- 실행 보고서 형식: [Run Report](https://docs.terragrunt.com/features/stacks/run-report)
- `--all`, `--out-dir`, `--queue-ignore-errors`, `--fail-fast`, `--no-auto-approve`: [run 명령](https://docs.terragrunt.com/reference/cli/commands/run)
- 대상 선택: [Filter — graph](https://docs.terragrunt.com/features/filter/graph)
- mock 사용 범위: [Blocks — dependency](https://docs.terragrunt.com/reference/hcl/blocks#dependency)
- 소스(v1.1.6): `internal/queue/queue.go`(`FailEntry`, `earlyExitDependents`), `internal/tf/detailed_exitcode.go`(합계 규칙), `internal/runner/runall/runall.go`

## 확인 문제

1. `run --all plan -detailed-exitcode` 결과 unit별 exit가 0, 2, 0, 2라면 합계는? 0, 2, 1, 0이라면?
2. LAB 6-4에서 exit 1이 나온 직후 "배포 실패, 변경 없음"이라고 보고하면 무엇이 틀렸나요?
3. LAB 6-5에서 모든 명령이 exit 0인데도 web state가 틀린 이유는?
4. app 코드를 바꿨을 때 다시 계획해야 하는 unit 목록을 뽑는 `list` 명령은?

<details><summary>답 보기</summary>

1. 첫 번째는 2(오류 없음, 변경 있음). 두 번째는 1(오류가 하나라도 있음).
2. base와 side는 이미 적용돼 state가 바뀌었습니다. unit별 state와 보고서를 근거로 "base·side 적용, app 실패, web 미실행"이라고 보고해야 합니다.
3. web의 saved plan이 app 적용 **전**에 만들어져 `mock-app`이 들어 있었습니다. apply는 저장된 계획을 그대로 실행하므로 mock 값이 실제 state에 기록됐습니다.
4. `terragrunt list --filter '...app'` (app과 app에 기대는 unit: app, web).

</details>

---

[← 이전 강의](05-effects-security.md) · [학습 순서·지원 범위](../learning-path.md) · [다음 강의 →](07-research-capstone.md)
