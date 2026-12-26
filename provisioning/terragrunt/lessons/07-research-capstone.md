# 07. Terragrunt 내부 구조 딥다이브 — 소스와 debug 로그로 실행 경로 따라가기, 그리고 미니 캡스톤

[← 이전 강의](06-delivery-recovery.md) · [학습 순서·지원 범위](../learning-path.md) · [평가·완료 확인 →](../assessment.md)

[과정](../README.md) · [소스 지도](../source-reading.md) · [평가표](../assessment.md) · [공식 문서: Debugging](https://docs.terragrunt.com/troubleshooting/debugging)

오류가 Terraform을 실행하기 전에 발생했다면 어떤 설정을 읽다가 멈췄는지부터 살펴봅니다. `--log-level debug`로 설정 읽기, 작업 순서 결정, 캐시 준비, Terraform 실행 기록을 남기고 각 기록을 출력한 함수를 소스에서 찾아봅니다.

이 강의를 마치면:

- Terragrunt v1.1.6 소스를 커밋으로 고정해 받고, 실행 경로의 핵심 함수 위치를 직접 찾습니다.
- debug 로그로 dependency output을 읽는 두 가지 경로(아직 init 안 됨 / 이미 init됨)를 구별합니다.
- 지금까지 배운 것을 모아 2주 미니 캡스톤을 만들고, 검사 스크립트로 완료 여부를 판정합니다.

<a id="tg13"></a>
## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 파싱(parse) | 설명서 읽기 | `terragrunt.hcl`과 이 파일이 불러온 설정을 읽고 각 항목의 값을 계산합니다. |
| 부분 파싱(partial parse) | 목차만 읽기 | 작업 순서를 정하는 데 필요한 `dependency`, `include` 같은 일부 블록부터 읽습니다. |
| discovery | 출석 확인 | 폴더를 돌며 unit을 찾고 의존 관계를 모음 |
| queue | 줄 세우기 | 의존 순서대로 실행 순번과 상태를 관리 |
| cache 폴더 | 작업대 | `.terragrunt-cache/<해시>/<해시>`. 모듈 복사 + `backend.tf` 생성 후 Terraform 실행 |
| dependency output | 앞 unit의 결과표 | 앞 unit에서 `terraform output -json`을 실행해 읽은 값 |
| debug 로그 | 블랙박스 | `--log-level debug`로 확인하는 상세 기록입니다. 실행한 명령과 만든 파일, 읽은 출력값을 보여 줍니다. |
| 커밋 고정 | 판본 표시 | "v1.1.6"이라는 태그 대신 커밋 해시로 읽은 소스를 특정 |

## 2. 구조

**그림 7-1. 논리 구조: 소스 패키지와 호출 관계**

```mermaid
flowchart TB
    M["main.go"] --> CLI["internal/cli<br/>명령·플래그 해석"]
    CLI --> RUN["internal/cli/commands/run<br/>run 명령"]
    RUN -->|--all| RA["internal/runner/runall<br/>여러 unit"]
    RUN -->|단일 unit| R1["internal/runner/run<br/>Run → runTerragruntWithConfig"]
    RA --> DISC["internal/discovery<br/>unit 찾기 + DAG"]
    DISC --> CFG["pkg/config<br/>ParseConfigFile · dependency · run_cmd"]
    RA --> Q["internal/queue<br/>상태·실패 전파"]
    Q --> R1
    R1 --> SRC["download_source.go<br/>cache 폴더 준비"]
    R1 --> HOOK["RunActionWithHooks<br/>before → 명령 → after → error"]
    HOOK --> TF["internal/tf<br/>RunCommandWithOutput → terraform"]
    TF --> EXIT["detailed_exitcode.go<br/>합계 exit code"]
```

**그림 7-2. 물리 구조: 프로세스 트리와 캐시 폴더**

```mermaid
flowchart TB
    subgraph PC["작업 PC"]
        TG["terragrunt 프로세스 (Go)<br/>큐 고루틴"]
        TF1["terraform 자식 프로세스<br/>unit A"]
        TF2["terraform 자식 프로세스<br/>unit B"]
        PROV["provider 프로세스<br/>terraform의 자식"]
        C1[(".terragrunt-cache/<br/>unit A 작업 폴더")]
        C2[(".terragrunt-cache/<br/>unit B 작업 폴더")]
        LOG[("--log-level debug 로그<br/>stderr")]
    end
    TG -->|"exec, cwd=캐시"| TF1
    TG -->|"exec, cwd=캐시"| TF2
    TF1 -->|"gRPC"| PROV
    TF1 -->|"읽기·쓰기"| C1
    TF2 -->|"읽기·쓰기"| C2
    TG -.->|"기록"| LOG
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class TG,TF1,TF2,PROV proc
    class C1,C2,LOG store
```

| 위치 (v1.1.6) | 하는 일 | 이 코스에서 본 현상 |
| --- | --- | --- |
| `pkg/config/config.go` `ParseConfigFile` | 설정 파일 파싱 | 05강: `render`에서도 `run_cmd` 실행 |
| `pkg/config/config_helpers.go` `runCommandImpl` | `run_cmd` 실행과 캐시 | 05강: 폴더+인자 캐시, `--terragrunt-quiet` |
| `pkg/config/dependency.go` | dependency output 읽기, mock 판단 | 06강: mock 값이 plan에 들어감 |
| `internal/discovery` | unit 탐색, DAG | 06강: `list --dag --tree` |
| `internal/queue/queue.go` `FailEntry` | 실패 시 Early Exit 전파 | 06강: web Early Exit |
| `internal/runner/run/run.go` `RunActionWithHooks` | hook 순서 | 05강: before → after → error |
| `internal/runner/run/run.go` `SetTerragruntInputsAsEnvVars` | inputs → `TF_VAR_*` | 05강: 비밀 전달 경로 |
| `internal/tf/detailed_exitcode.go` | 합계 exit code | 06강: 0/1/2 합치기 |

## 3. 동작 흐름: `cd application && terragrunt run -- plan`

**그림 7-3. 동작 흐름: `cd application && terragrunt plan`**

```mermaid
sequenceDiagram
    autonumber
    participant TG as terragrunt
    participant CFG as pkg/config
    participant DEP as foundation (의존)
    participant C as cache 폴더
    participant TF as terraform
    TG->>TF: terraform -version (버전 제약 확인)
    TG->>CFG: application/terragrunt.hcl 파싱
    CFG->>CFG: foundation/terragrunt.hcl 읽기
    alt foundation이 아직 init 안 됨
        CFG->>DEP: 임시 폴더에 backend.tf 생성
        CFG->>TF: init -get=false → output -json
    else 이미 init됨
        CFG->>TF: foundation cache에서 output -json
    end
    TF-->>CFG: output JSON (비어 있으면 mock 사용)
    TG->>C: 모듈 복사, backend.tf 생성
    TG->>TF: init → plan (cache 폴더에서)
    TF-->>TG: exit code, 보고서 기록
```

- 4~6단계는 소스 `pkg/config/dependency.go`의 `getTerragruntOutputJSONFromRemoteState` 주석에 그대로 적혀 있습니다: 임시 폴더 생성 → backend.tf 생성 → lock 파일 복사 → init·output → 정리.
- **dependency output을 읽는 것도 Terraform 실행**입니다. 의존 unit이 많으면 plan 전에 `init`·`output`이 여러 번 돕니다. 느린 원인을 찾을 때 debug 로그에서 이 줄을 셉니다.

## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 단계별 로그 | `terragrunt --log-level debug run -- plan` |
| 더 자세히(trace) | `terragrunt --log-level trace run -- plan` |
| 로그 형식 바꾸기 | `--log-format json`, `--log-show-abs-paths` |
| 최종 설정 보기 | `terragrunt render --format json` |
| inputs 확인 파일 | `terragrunt run --inputs-debug -- plan` |
| DAG 보기 | `terragrunt dag graph`, `terragrunt list --dag --tree` |
| unit별 시간 | `terragrunt run --all --summary-per-unit -- plan` |
| 소스 고정 받기 | `git clone --depth 1 --branch v1.1.6 https://github.com/gruntwork-io/terragrunt` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　원본 모듈의 버전 → 캐시에 받은 코드와 실제 실행 위치

1. **Skydive에 요청** “이 실습에서 ‘원본 모듈의 버전’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 디렉터리와 상태 파일 위치를 확인하고 첫 명령 묶음을 실행하세요. 변경 대상과 범위를 설명한 뒤 다음 단계로 가세요. 첫 실습은 ‘LAB 7-1. 소스를 커밋으로 고정해 받기’입니다.
3. **결과 확인** **캐시에 받은 코드와 실제 실행 위치**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** debug 로그에 Resolving dependency by pulling remote state가 보이면, 의존 unit에서 어떤 일이 일어나고 있나요?

실행기 계획 · 출력 대조 7 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[환경 준비](../../shared/environment.md)의 터미널(`$IAC_RUN`, `$TERRAFORM`, `$TERRAGRUNT`)에서 실행합니다. LAB 7-3부터는 [기본 실습](../labs/README.md)의 두-unit fixture(foundation → application)를 그대로 씁니다. 기본 실습을 이미 같은 사본에서 끝냈다면 [환경 준비](../../shared/environment.md#새-실습-사본-만들기--bash)로 새 사본을 만든 뒤 시작합니다.

### LAB 7-1. 소스를 커밋으로 고정해 받기

```bash
mkdir -p "$IAC_RUN/src" && cd "$IAC_RUN/src"
git clone -q --depth 1 --branch v1.1.6 https://github.com/gruntwork-io/terragrunt terragrunt 2>/dev/null
cd terragrunt
git rev-parse HEAD
ls -d internal/* | wc -l
ls pkg
```

예상 출력:

<!-- lab: expect -->
```text
be24121b42597ca0ba9b311e76961927b91a5b30
63
config
log
options
pkg.go
```

보고서에는 "v1.1.6"과 함께 이 커밋 해시를 적습니다. 태그는 옮겨질 수 있지만 커밋 해시는 바뀌지 않습니다. `internal/` 아래 63개 패키지 중 이 강의에서 보는 것은 `cli`, `discovery`, `queue`, `runner`, `tf` 다섯 개와 `pkg/config`입니다.

### LAB 7-2. 실행 경로의 핵심 함수 위치 찾기

```bash
grep -n "^func Run(\|^func runTerragruntWithConfig\|^func RunActionWithHooks\|^func SetTerragruntInputsAsEnvVars" internal/runner/run/run.go
grep -n "^func NewQueue\|^func (q \*Queue) FailEntry" internal/queue/queue.go
grep -n "^func (m \*DetailedExitCodeMap) GetFinalDetailedExitCode" internal/tf/detailed_exitcode.go
grep -n "^func ParseConfigFile" pkg/config/config.go
grep -n "^func runCommandImpl" pkg/config/config_helpers.go
grep -n "Resolving dependency by pulling remote state\|is already init-ed" pkg/config/dependency.go
```

예상 출력:

<!-- lab: expect -->
```text
86:func Run(
279:func runTerragruntWithConfig(
435:func RunActionWithHooks(
496:func SetTerragruntInputsAsEnvVars(
221:func NewQueue(discovered component.Components) (*Queue, error) {
457:func (q *Queue) FailEntry(e *Entry) {
58:func (m *DetailedExitCodeMap) GetFinalDetailedExitCode() int {
1514:func ParseConfigFile(
573:func runCommandImpl(
2249:	// Terragrunt is already init-ed if its configured data directory exists in the working dir.
2270:		"Unit '%s' is already init-ed. "+
2331:		"Detected remote state block with generate config. Resolving dependency by pulling remote state.",
```

마지막 두 줄은 다음 LAB의 debug 로그 문장과 같습니다. **로그 문장을 grep하면 소스 위치가 나온다**는 것이 소스 읽기의 첫 도구입니다. `FailEntry`(457행)를 열어 `FailFast` → `IgnoreDependencyErrors` → `earlyExitDependents` 순서로 분기하는 것을 확인하고, 06강 LAB 6-3의 결과와 맞춰 봅니다.

```bash
sed -n 457,488p internal/queue/queue.go
```

### LAB 7-3. debug 로그 ① — 앞 unit이 아직 init되지 않았을 때

```bash
LIVE=$IAC_RUN/provisioning/terragrunt/labs/local/live
cd "$LIVE/application"
"$TERRAGRUNT" --no-color --no-tips --log-level debug run --tf-path "$TERRAFORM" --no-auto-provider-cache-dir \
  -- plan -input=false -no-color </dev/null 2>&1 \
  | grep -E 'Running command|Reading Terragrunt|Getting output|Resolving dependency|Retrieved output|Setting working directory|upstream_unit' \
  | sed 's/^[0-9:. ]*//' | sed "s|$IAC_RUN|\$IAC_RUN|g; s|$TERRAFORM|terraform|g" | cut -c1-120
```

예상 출력:

<!-- lab: expect -->
```text
DEBUG  Running command: terraform -version
DEBUG  Reading Terragrunt config file at ./terragrunt.hcl
DEBUG  Reading Terragrunt config file at ../foundation/terragrunt.hcl
DEBUG  Getting output of dependency ../foundation/terragrunt.hcl for config ./terragrunt.hcl
DEBUG  [../foundation] Detected remote state block with generate config. Resolving dependency by pulling remote state.
DEBUG  [../foundation] Running command: terraform init -get=false
DEBUG  [../foundation] Running command: terraform output -json
DEBUG  [../foundation] Retrieved output from $IAC_RUN/provisioning/terragrunt/labs/local/live/foundation/terragrunt.hcl
DEBUG  Setting working directory to ./.terragrunt-cache/pgcfyB_2X9gO3pyMwNvzZh3vlKk/0__Vv0pqSDuuRl_UMj5jdqHgkLQ
DEBUG  Running command: terraform init -no-color
DEBUG  Running command: terraform plan -input=false -no-color
STDOUT terraform:           + upstream_unit = "mock-foundation"
```

(cache 폴더의 해시 값은 환경마다 다릅니다.) 순서대로 읽으면: 버전 확인 → 설정 2개 읽기 → foundation의 output을 **임시 폴더에서 init·output으로** 가져옴 → 결과가 비어 있어(`{}`) mock 사용 → 자기 cache 폴더에서 init·plan. foundation은 아직 apply 전이라 `mock-foundation`이 들어갔습니다.

### LAB 7-4. debug 로그 ② — 앞 unit 적용 후, 그리고 render와의 차이

foundation을 적용합니다(합성 자원만 있으므로 `-auto-approve`).

```bash
cd "$LIVE/foundation"
"$TERRAGRUNT" --no-color --no-tips --log-level warn run --tf-path "$TERRAFORM" --no-auto-provider-cache-dir --tf-forward-stdout \
  -- apply -input=false -no-color -auto-approve </dev/null | grep 'Apply complete'
cd "$LIVE/application"
"$TERRAGRUNT" --no-color --no-tips --log-level debug run --tf-path "$TERRAFORM" --no-auto-provider-cache-dir \
  -- plan -input=false -no-color </dev/null 2>&1 \
  | grep -E 'already init-ed|\[\.\./foundation\] Running command|\+ upstream_unit' \
  | sed 's/^[0-9:. ]*//' | sed "s|$TERRAFORM|terraform|g"
"$TERRAGRUNT" --no-color --log-level warn render --format json </dev/null 2>/dev/null | jq -r '.inputs.upstream_unit'
```

예상 출력:

<!-- lab: expect -->
```text
Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
DEBUG  [../foundation] Unit '../foundation' is already init-ed. Retrieving outputs directly from working directory.
DEBUG  [../foundation] Running command: terraform output -json
STDOUT terraform:           + upstream_unit = "foundation"
mock-foundation
```

이번에는 foundation의 cache 폴더가 있으니 임시 폴더 없이 바로 `output -json`을 실행했고, plan에는 진짜 값 `foundation`이 들어갔습니다. 그런데 **`render`는 여전히 `mock-foundation`을 보여 줍니다.** render 결과는 "설정을 어떻게 읽었나"를 보는 도구이고, Terraform에 실제로 들어가는 값은 plan 출력(또는 `--inputs-debug` 파일)으로 확인해야 합니다.

마지막으로 application도 적용해 다음 LAB의 검사 대상으로 만듭니다.

```bash
PLAN=$PWD/reviewed.tfplan
"$TERRAGRUNT" --no-color --no-tips --log-level warn run --tf-path "$TERRAFORM" --no-auto-provider-cache-dir --tf-forward-stdout \
  -- plan -input=false -no-color -out="$PLAN" </dev/null | grep -E '\+ upstream_unit|Plan:'
"$TERRAGRUNT" --no-color --no-tips --log-level warn run --tf-path "$TERRAFORM" --no-auto-provider-cache-dir --tf-forward-stdout \
  -- apply -input=false -no-color "$PLAN" </dev/null | grep 'Apply complete'
```

예상 출력:

<!-- lab: expect -->
```text
          + upstream_unit = "foundation"
Plan: 3 to add, 0 to change, 0 to destroy.
Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
```

<a id="tg14"></a>
### LAB 7-5. 미니 캡스톤 검사 스크립트

캡스톤 결과물(아래 6절 과제)이 기준을 만족하는지 한 번에 판정하는 스크립트입니다. 먼저 방금 적용한 fixture에 돌려 봅니다.

```bash
cat > "$IAC_RUN/capstone-check.sh" <<'EOF'
#!/usr/bin/env bash
# 사용법: bash capstone-check.sh <스택 폴더>   (TERRAGRUNT, TERRAFORM 변수 필요)
STACK=$(cd "${1:-.}" && pwd); cd "$STACK" || exit 1
"$TERRAGRUNT" --no-color --no-tips run --all --tf-path "$TERRAFORM" --no-auto-provider-cache-dir \
  --report-file "$STACK/capstone-report.json" -- plan -input=false -no-color -detailed-exitcode </dev/null >/dev/null 2>&1
rc=$?
states=$(find . -name terraform.tfstate -not -path '*/.terragrunt-cache/*')
n_units=$(echo "$states" | grep -c .)
n_lineage=$(for s in $states; do jq -r .lineage "$s"; done | sort -u | grep -c .)
n_fail=$(jq '[.[] | select(.Result != "succeeded")] | length' capstone-report.json)
n_mock=$(grep -l '"mock-' $states 2>/dev/null | grep -c .)
n_debug=$(find . -name terragrunt-debug.tfvars.json | grep -c .)
n_signal=$(find . -name error-signals.json | grep -c .)
pass=0
check() { if [ "$2" = "$3" ]; then echo "PASS  $1 ($2)"; else echo "FAIL  $1 (값 $2, 기대 $3)"; pass=1; fi; }
check "최종 plan exit"                 "$rc"        0
check "실패·Early Exit unit 수"        "$n_fail"    0
check "state 안 mock 값이 있는 unit 수" "$n_mock"    0
check "남은 debug tfvars 파일 수"      "$n_debug"   0
check "남은 error-signals.json 수"     "$n_signal"  0
check "unit 수 = 서로 다른 lineage 수" "$n_lineage" "$n_units"
echo "units=$n_units"; exit $pass
EOF
export TERRAGRUNT TERRAFORM
bash "$IAC_RUN/capstone-check.sh" "$LIVE"; echo "exit=$?"
```

예상 출력:

<!-- lab: expect -->
```text
PASS  최종 plan exit (0)
PASS  실패·Early Exit unit 수 (0)
PASS  state 안 mock 값이 있는 unit 수 (0)
PASS  남은 debug tfvars 파일 수 (0)
PASS  남은 error-signals.json 수 (0)
PASS  unit 수 = 서로 다른 lineage 수 (2)
units=2
exit=0
```

검사가 FAIL을 잡아내는지도 확인합니다. application 입력을 바꿔 "변경 있음" 상태를 만들고 다시 돌립니다.

```bash
sed -i 's/unit_name     = "application"/unit_name     = "application-v2"/' "$LIVE/application/terragrunt.hcl"
bash "$IAC_RUN/capstone-check.sh" "$LIVE" > check.out; echo "exit=$?"; head -1 check.out
sed -i 's/unit_name     = "application-v2"/unit_name     = "application"/' "$LIVE/application/terragrunt.hcl"
```

예상 출력:

<!-- lab: expect -->
```text
exit=1
FAIL  최종 plan exit (값 2, 기대 0)
```

### 정리

```bash
rm -rf "$IAC_RUN/src"
```

fixture의 state는 다른 강의에서 다시 쓰지 않으므로 새 사본으로 시작하면 됩니다.

## 6. 미니 캡스톤 (2주)

**과제:** 새 폴더에 3개 이상 unit을 가진 스택을 직접 만들고, 이 코스에서 배운 기능을 넣어 "깨뜨리고 → 진단하고 → 고치는" 기록을 남깁니다.

| 주차 | 할 일 | 남길 증거 |
| --- | --- | --- |
| 1주차 전반 | `root.hcl`(local backend, unit 폴더에 state) + unit 3개 이상, 의존 체인 1개 이상(A → B → C) | `list --dag --tree` 출력 |
| 1주차 후반 | 05강 기능 넣기: before/after hook(기록만), `errors.retry` 1개, `get_env`로 받는 가짜 비밀 1개 | hook 로그, `--log-level debug`의 retry 줄 |
| 2주차 전반 | 일부러 중간 unit을 실패시켜 부분 적용 만들기 → unit별 state 점검 → 남은 범위만 재계획·적용 | `--report-file` JSON, state 점검 결과 |
| 2주차 후반 | mock 함정 재현 또는 회피 증명, 소스 근거 1개 이상(로그 문장 → 함수 위치) | 재계획 diff, `grep -n` 결과 |
| 마감 | `capstone-check.sh` 전부 PASS | 스크립트 출력 |

**구술 확인 질문:** "실패 직후 무엇이 바뀌었는지 어떻게 증명했나?", "mock 값이 실제 state에 들어갈 수 있는 경로는?", "`run_cmd`와 hook 중 무엇을 썼고 왜?" 세 질문에 자기 로그로 답할 수 있으면 완료입니다. 평가 기준은 [평가표](../assessment.md)를 따릅니다.

## 7. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 함수 위치·로그 문장은 버전마다 바뀜 | 다른 버전에서 행 번호·문장이 다름 | 커밋 해시를 적고, 행 번호 대신 함수 이름으로 찾기 |
| `render`는 dependency 실제 output을 보여 주지 않을 수 있음 | mock 값이 보여 혼란 | 실제 입력은 plan 출력이나 `--inputs-debug`로 확인 |
| debug 로그에 output 값이 그대로 찍힘 | 의존 unit의 output(비밀 포함 가능)이 로그에 남음 | debug 로그는 공유 전에 검토, CI에서는 기본 info |
| dependency output 읽기도 Terraform 실행 | 의존 unit 수만큼 init·output이 돌아 느려짐 | `--summary-per-unit`으로 시간 확인, 의존을 최소화 |
| 캡스톤 검사는 로컬 state 기준 | 원격 backend·권한·실제 클라우드 자원은 검사하지 않음 | 원격 backend를 쓰면 state 경로 검사 부분을 바꿔야 함 |

## 8. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 오류가 어느 단계에서 났는지 모름 | `--log-level debug`에서 마지막 `Running command:` 줄. 그 전이면 파싱 단계, 그 후면 Terraform 단계 |
| plan 전에 이상하게 오래 걸림 | debug 로그에서 `[../<의존>] Running command: terraform init -get=false` 반복 여부 |
| 로그 문장의 의미를 모름 | 문장 일부를 고정 소스에서 `grep -rn` → 함수 주석 읽기 |
| `render` 값과 plan 값이 다름 | dependency 값이면 정상(LAB 7-4). plan 값을 기준으로 판단 |
| 캡스톤 검사에서 lineage 수가 unit 수보다 적음 | state 파일을 복사해 만든 unit이 있는가. 각 unit은 처음부터 apply해야 함 |

## 9. 소스·공식 문서로 더 보기

- 로그 수준·형식: [Debugging](https://docs.terragrunt.com/troubleshooting/debugging), [Logging](https://docs.terragrunt.com/reference/logging/overview)
- 최종 설정 출력: [render 명령](https://docs.terragrunt.com/reference/cli/commands/render)
- 고정 소스: [gruntwork-io/terragrunt v1.1.6](https://github.com/gruntwork-io/terragrunt/tree/v1.1.6) (커밋 `be24121b42597ca0ba9b311e76961927b91a5b30`)
- 이 코스의 소스 읽기 순서: [소스 지도](../source-reading.md)

## 확인 문제

1. debug 로그에 `Resolving dependency by pulling remote state`가 보이면, 의존 unit에서 어떤 일이 일어나고 있나요?
2. 같은 application에서 `render`는 `mock-foundation`, plan은 `foundation`을 보여 줬습니다. 승인 판단에는 무엇을 써야 하나요?
3. 소스 행 번호 대신 함수 이름과 커밋 해시를 기록하는 이유는?
4. 캡스톤 검사에서 "unit 수 = 서로 다른 lineage 수"를 확인하는 이유는?

<details><summary>답 보기</summary>

1. 의존 unit의 cache가 아직 없어서, 임시 폴더에 `backend.tf`만 만들고 `terraform init -get=false` → `terraform output -json`으로 state에서 output을 읽고 있습니다(`getTerragruntOutputJSONFromRemoteState`).
2. plan 출력(또는 `--inputs-debug` 파일)입니다. Terraform에 실제로 들어간 값이기 때문입니다.
3. 행 번호는 작은 수정에도 바뀌고, 태그는 다시 붙일 수 있습니다. 커밋 해시 + 함수 이름이면 누구나 같은 코드를 다시 찾을 수 있습니다.
4. 각 unit이 자기만의 state를 처음부터 만들었는지 확인하려는 것입니다. state 파일을 복사해 만든 unit은 lineage가 같아서, 서로 다른 unit이 같은 계보를 공유하는 사고를 잡아냅니다.

</details>

---

[← 이전 강의](06-delivery-recovery.md) · [학습 순서·지원 범위](../learning-path.md) · [평가·완료 확인 →](../assessment.md)
