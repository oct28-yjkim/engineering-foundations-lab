# 03. cache와 backend 딥다이브 — Terraform은 사실 다른 폴더에서 실행된다

[← 02 dependency와 실행 큐](02-dependency-queue.md) · [학습 순서](../learning-path.md) · [다음: 04 stack과 실행 범위 →](04-stacks-blast-radius.md)

[과정](../README.md) · [로컬 실습](../labs/README.md) · [공식 문서: .terragrunt-cache](https://docs.terragrunt.com/features/units/terragrunt-cache/) · [state backend](https://docs.terragrunt.com/features/units/state-backend/)

`terraform.source`를 지정하면 Terragrunt는 모듈을 `.terragrunt-cache`에 복사하고 그 안에서 Terraform을 실행합니다. 이 임시 폴더를 지울 때 상태 파일까지 사라지지 않도록 `backend.tf`가 만들어지는 위치와 실제 state 저장 위치를 구분합니다.

이 강의를 마치면:

- `.terragrunt-cache` 폴더 구조와 그 안에 무엇이 복사·생성되는지 설명합니다.
- `generate`와 `remote_state`가 파일을 만드는 방식과 `if_exists` 규칙을 구분합니다.
- state를 cache 안에 두면 cache 삭제와 함께 state가 사라지는 것을 직접 확인합니다.
- 모듈 소스가 바뀌었을 때 cache가 어떻게 갱신되는지, provider cache가 무엇을 아끼는지 설명합니다.

<a id="tg05"></a>
## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| `terraform.source` | 설계도 원본 위치 | 가져올 모듈의 위치입니다. 로컬 경로, Git URL(`git::https://...//modules/vpc?ref=v1.2.0`), 레지스트리 등을 지정합니다. |
| `.terragrunt-cache` | 작업대 | 모듈 사본과 생성된 파일, `.terraform` 등이 들어 있는 임시 작업 폴더입니다. |
| 작업 폴더 (working dir) | 실제로 공사하는 자리 | `.terragrunt-cache/<해시1>/<해시2>/`. Terraform이 여기서 실행됨 |
| `generate` 블록 | 현장에서 쪽지 써 붙이기 | 작업 폴더에 임의의 `.tf` 파일을 만들어 넣음 (provider·버전 설정 등) |
| `remote_state` 블록 | 장부 보관소 지정 | backend 설정. `generate`를 쓰면 `backend.tf`를 만들어 넣음 |
| `if_exists` | 같은 이름 파일이 있으면? | `overwrite_terragrunt`(Terragrunt가 만든 파일만 덮어씀) / `overwrite` / `skip` / `error` |
| state | 장부 | Terraform이 관리하는 자원과 실제 ID를 연결한 기록입니다. backend에 지정한 곳에 저장합니다. |
| provider cache | 공구 창고 공유 | 여러 unit이 같은 provider 바이너리를 한 번만 받아 공유 (`--provider-cache`) |

## 2. 구조

**그림 3-1. 물리 구조: unit 폴더와 캐시 작업 폴더의 파일**

```mermaid
flowchart LR
    subgraph unit["with-state/ (unit 폴더)"]
        H["terragrunt.hcl"]
        ST[("terraform.tfstate<br/>진짜 state")]
        subgraph cache[".terragrunt-cache/해시1/해시2/ (작업 폴더)"]
            MT["main.tf<br/>(모듈 사본)"]
            BT["backend.tf<br/>(remote_state가 생성)"]
            VT["versions_override.tf<br/>(generate가 생성)"]
            HC["terragrunt.hcl 등<br/>(unit 폴더 파일도 복사)"]
            DT[".terraform/<br/>(init 결과)"]
        end
    end
    SRC["modules/contract<br/>(source)"] -- 복사 --> MT
    H -- 생성 --> BT
    H -- 생성 --> VT
    BT -- "path = .../terraform.tfstate" --> ST
```

**그림 3-2. 논리 구조: 설정 블록과 생성 결과**

```mermaid
flowchart LR
    HCL["terragrunt.hcl"]
    HCL -->|"terraform.source"| SRC["모듈 복사<br/>main.tf"]
    HCL -->|"remote_state"| BE["backend.tf<br/>state 위치"]
    HCL -->|"generate"| GEN["*.tf 생성<br/>versions_override.tf"]
    HCL -->|"inputs"| VARS["TF_VAR_* 환경 변수"]
    SRC -->|"함께 실행"| RUN["terraform init · plan"]
    BE -->|"함께 실행"| RUN
    GEN -->|"함께 실행"| RUN
    VARS -->|"함께 실행"| RUN
    RUN -->|"backend가 가리키는 곳에"| STATE[("state")]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class STATE store
```

| 위치 | 들어 있는 것 | 지워도 되나 |
| --- | --- | --- |
| unit 폴더 | `terragrunt.hcl`, (설정했다면) `terraform.tfstate` | 아니요. 설정의 원본 |
| `.terragrunt-cache/해시1/해시2/` | 모듈 사본, 생성 파일, unit 폴더 파일 사본, `.terraform` | **state가 여기 없다면** 예. 다음 실행 때 다시 만들어짐 |
| `.terragrunt-source-version` 등 manifest | 어떤 소스를 복사했는지 기록 | cache와 함께 지워짐 |
| backend 위치 (local 경로, S3 버킷 등) | 진짜 state | 아니요 |

해시 두 단계는 각각 **unit 위치**와 **source 주소**로 정해집니다. 같은 모듈을 쓰는 두 unit의 두 번째 해시가 같은 이유입니다(LAB 3-1).

<a id="tg06"></a>
## 3. 동작 흐름: terragrunt plan 한 번에 일어나는 일

**그림 3-3a. 동작 흐름: 소스와 설정을 캐시에 모으기**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant TG as Terragrunt
    participant S as source (모듈)
    participant C as 작업 폴더 (cache)
    U->>TG: terragrunt run -- plan
    TG->>TG: 설정 파싱, source 주소로 작업 폴더 경로 계산
    TG->>S: 모듈 파일 가져오기 (로컬은 매번 복사, 원격은 버전이 바뀔 때만)
    S-->>C: main.tf 등 복사
    TG->>C: unit 폴더의 파일도 복사 (숨김 파일 제외)
```

파일을 모은 캐시 디렉터리가 Terraform의 작업 위치가 됩니다.

**그림 3-3b. 동작 흐름: 캐시 안에서 초기화와 계획 실행**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant TG as Terragrunt
    participant C as 작업 폴더 (cache)
    participant TF as Terraform
    participant B as backend (state 위치)
    TG->>C: generate → versions_override.tf, remote_state → backend.tf
    TG->>TF: (필요하면) terraform init 자동 실행
    TF->>B: backend.tf가 가리키는 곳에서 state 읽기·잠금
    TG->>TF: terraform plan (작업 폴더에서, TF_VAR_* 와 함께)
    TF-->>U: 결과
```

- **Terraform 입장에서는 작업 폴더가 root module입니다.** 그래서 `remote_state`를 설정하지 않으면 local backend 기본값에 따라 state가 **작업 폴더 안**(`terraform.tfstate`)에 생깁니다. cache를 지우면 state도 사라집니다(LAB 3-3).
- **unit 폴더의 파일도 작업 폴더로 복사됩니다.** unit 폴더에 state를 둔 경우 cache 안에 `terraform.tfstate` **사본**이 보일 수 있습니다. 진짜는 `backend.tf`의 `path`가 가리키는 파일입니다.
- **로컬 경로 source는 실행할 때마다 다시 복사**되므로 모듈을 고치면 바로 반영됩니다. 원격 source(Git 태그 등)는 주소가 같으면 다시 받지 않으므로 강제로 받으려면 `--source-update`를 씁니다.
- **자동 init**: 작업 폴더가 새로 생겼거나 backend 설정이 바뀌면 Terragrunt가 `init`을 먼저 실행합니다(끄려면 `--no-auto-init`).

## 4. 기능 한눈에

| 기능 | 명령·문법 예 |
| --- | --- |
| 작업 폴더에서 명령 실행 | `terragrunt exec --in-download-dir -- ls -A` |
| cache 위치 바꾸기 | `terragrunt run --download-dir /tmp/tg -- plan` (`TG_DOWNLOAD_DIR`) |
| 원격 소스 강제 재다운로드 | `terragrunt run --source-update -- plan` |
| 소스를 로컬 사본으로 바꿔 시험 | `terragrunt run --source ../my-module-fork -- plan` |
| 여러 unit의 소스 주소 일괄 치환 | `--source-map git::https://github.com/org/modules.git=../modules` |
| 파일 생성 | `generate "provider" { path = "provider.tf", if_exists = "overwrite_terragrunt", contents = "..." }` |
| backend 설정 생성 | `remote_state { backend = "s3", generate = { path = "backend.tf", if_exists = "overwrite_terragrunt" }, config = {...} }` |
| backend 저장소 만들기 (S3 버킷 등) | `terragrunt backend bootstrap` 또는 `run --backend-bootstrap` |
| state 위치 옮기기 | `terragrunt backend migrate <from-unit> <to-unit>` |
| provider 공유 캐시 | `terragrunt run --all --provider-cache -- plan` |

S3 backend는 아래처럼 씁니다. **이 강의 LAB에서는 실행하지 않습니다**(클라우드 계정 필요). `key`에 `path_relative_to_include()`를 넣어 unit마다 다른 state 파일이 되게 하는 것이 핵심입니다.

```hcl
# root.hcl (예시)
remote_state {
  backend = "s3"
  generate = {
    path      = "backend.tf"
    if_exists = "overwrite_terragrunt"
  }
  config = {
    bucket       = "my-company-tfstate"
    key          = "${path_relative_to_include()}/terraform.tfstate"
    region       = "ap-northeast-2"
    encrypt      = true
    use_lockfile = true
  }
}
```

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　소스 복사 위치와 backend 설정 → 다시 실행해도 유지되는 상태 위치

1. **Skydive에 요청** “이 실습에서 ‘소스 복사 위치와 backend 설정’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 디렉터리와 상태 파일 위치를 확인하고 첫 명령 묶음을 실행하세요. 변경 대상과 범위를 설명한 뒤 다음 단계로 가세요. 첫 실습은 ‘LAB 3-1. state 위치만 다른 unit 두 개’입니다.
3. **결과 확인** **다시 실행해도 유지되는 상태 위치**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** remote&#95;state가 없는 unit에서 CI가 매번 새 컨테이너로 terragrunt apply를 하면 두 번째 실행에서 무슨 일이 생기나요?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[환경 준비](../../shared/environment.md)의 새 실습 사본 터미널에서 진행합니다. 모듈 원본을 건드리지 않도록 `tg-lab/cache/modules`에 사본을 만들어 씁니다.

### LAB 3-1. state 위치만 다른 unit 두 개

```bash
C=$IAC_RUN/tg-lab/cache
mkdir -p "$C/modules" "$C/no-state" "$C/with-state" && cd "$C"
cp -r "$IAC_RUN/provisioning/shared/modules/contract" modules/

cat > no-state/terragrunt.hcl <<'EOF'
terraform {
  source = "../modules/contract"
}
inputs = { unit_name = "no-state" }
EOF

cat > with-state/terragrunt.hcl <<'EOF'
terraform {
  source = "../modules/contract"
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
generate "versions" {
  path      = "versions_override.tf"
  if_exists = "overwrite_terragrunt"
  contents  = <<-HCL
    terraform {
      required_version = ">= 1.16.0"
    }
  HCL
}
inputs = { unit_name = "with-state" }
EOF

TG_RUN="--tf-path $TERRAFORM --no-auto-provider-cache-dir"
for u in no-state with-state; do
  (cd "$u" && "$TERRAGRUNT" --log-format bare run $TG_RUN -- apply -input=false -no-color -auto-approve 2>&1 | grep 'Apply complete')
done
find no-state with-state -name '.terraform' -prune -o -type f -print | sort
```

예상 출력(해시는 실행 위치마다 다름):

<!-- lab: expect -->
```text
Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
no-state/.terragrunt-cache/rLzm-24LhGszzdgR2vBPprAEWeI/6SigMt_JAztyXKHR3CD9ySUIcHU/.terragrunt-module-manifest
no-state/.terragrunt-cache/rLzm-24LhGszzdgR2vBPprAEWeI/6SigMt_JAztyXKHR3CD9ySUIcHU/.terragrunt-source-manifest
no-state/.terragrunt-cache/rLzm-24LhGszzdgR2vBPprAEWeI/6SigMt_JAztyXKHR3CD9ySUIcHU/.terragrunt-source-version
no-state/.terragrunt-cache/rLzm-24LhGszzdgR2vBPprAEWeI/6SigMt_JAztyXKHR3CD9ySUIcHU/main.tf
no-state/.terragrunt-cache/rLzm-24LhGszzdgR2vBPprAEWeI/6SigMt_JAztyXKHR3CD9ySUIcHU/terraform.tfstate
no-state/.terragrunt-cache/rLzm-24LhGszzdgR2vBPprAEWeI/6SigMt_JAztyXKHR3CD9ySUIcHU/terragrunt.hcl
no-state/terragrunt.hcl
with-state/.terragrunt-cache/ZtTO5j0GUD865d4vYS0Dx_krlfQ/6SigMt_JAztyXKHR3CD9ySUIcHU/.terragrunt-module-manifest
with-state/.terragrunt-cache/ZtTO5j0GUD865d4vYS0Dx_krlfQ/6SigMt_JAztyXKHR3CD9ySUIcHU/.terragrunt-source-manifest
with-state/.terragrunt-cache/ZtTO5j0GUD865d4vYS0Dx_krlfQ/6SigMt_JAztyXKHR3CD9ySUIcHU/.terragrunt-source-version
with-state/.terragrunt-cache/ZtTO5j0GUD865d4vYS0Dx_krlfQ/6SigMt_JAztyXKHR3CD9ySUIcHU/backend.tf
with-state/.terragrunt-cache/ZtTO5j0GUD865d4vYS0Dx_krlfQ/6SigMt_JAztyXKHR3CD9ySUIcHU/main.tf
with-state/.terragrunt-cache/ZtTO5j0GUD865d4vYS0Dx_krlfQ/6SigMt_JAztyXKHR3CD9ySUIcHU/terragrunt.hcl
with-state/.terragrunt-cache/ZtTO5j0GUD865d4vYS0Dx_krlfQ/6SigMt_JAztyXKHR3CD9ySUIcHU/versions_override.tf
with-state/terraform.tfstate
with-state/terragrunt.hcl
```

- no-state의 state는 **cache 안**에 있습니다. with-state의 state는 unit 폴더에 있습니다.
- 두 unit의 두 번째 해시(`ZpvD7...`)가 같습니다. 같은 source 주소이기 때문입니다.
- `terragrunt.hcl`도 작업 폴더로 복사되어 있습니다.

### LAB 3-2. 작업 폴더 안을 들여다보기

```bash
cd "$C/with-state"
"$TERRAGRUNT" --log-format bare exec --in-download-dir --tf-path "$TERRAFORM" \
  -- sh -c 'pwd; ls -A; cat backend.tf versions_override.tf' 2>/dev/null
```

예상 출력:

<!-- lab: expect -->
```text
$IAC_RUN/tg-lab/cache/with-state/.terragrunt-cache/ZtTO5j0GUD865d4vYS0Dx_krlfQ/6SigMt_JAztyXKHR3CD9ySUIcHU
.terraform
.terragrunt-module-manifest
.terragrunt-source-manifest
.terragrunt-source-version
backend.tf
main.tf
terraform.tfstate
terragrunt.hcl
versions_override.tf
# Generated by Terragrunt. Sig: nIlQXj57tbuaRZEa
terraform {
  backend "local" {
    path = "$IAC_RUN/tg-lab/cache/with-state/terraform.tfstate"
  }
}
# Generated by Terragrunt. Sig: nIlQXj57tbuaRZEa
terraform {
  required_version = ">= 1.16.0"
}
```

- 생성된 파일 첫 줄의 `Generated by Terragrunt. Sig:`가 표시입니다. `overwrite_terragrunt`는 이 표시가 있는 파일만 덮어씁니다.
- 이번에는 `terraform.tfstate`가 작업 폴더에도 보입니다. 3-1 이후 unit 폴더에 생긴 state가 **복사된 사본**입니다. Terraform은 `backend.tf`의 `path`(unit 폴더)를 씁니다.

### LAB 3-3. cache를 지우면

```bash
cd "$C"
for u in no-state with-state; do
  rm -rf "$u/.terragrunt-cache"
  (cd "$u" && "$TERRAGRUNT" --log-format bare run $TG_RUN -- plan -input=false -no-color -detailed-exitcode 2>&1 \
     | grep -E '^Plan:|^No changes'; echo "$u exit=${PIPESTATUS[0]}")
done
```

예상 출력:

<!-- lab: expect -->
```text
Plan: 3 to add, 0 to change, 0 to destroy.
no-state exit=2
No changes. Your infrastructure matches the configuration.
with-state exit=0
```

no-state는 장부를 잃어버려서 "이미 만든 3개"를 모르고 **다시 만들겠다**고 합니다. 실제 클라우드라면 같은 리소스가 중복 생성되거나 이름 충돌로 실패합니다. with-state는 그대로입니다. **state는 항상 cache 밖(remote_state)에 둡니다.**

### LAB 3-4. 로컬 모듈을 고치면 바로 반영된다

```bash
printf '\noutput "lab_marker" {\n  value = "v2"\n}\n' >> "$C/modules/contract/main.tf"
cd "$C/with-state"
"$TERRAGRUNT" --log-format bare run $TG_RUN -- plan -input=false -no-color 2>&1 | grep -E 'lab_marker'
ls .terragrunt-cache/*/
```

예상 출력:

<!-- lab: expect -->
```text
  + lab_marker = "v2"
6SigMt_JAztyXKHR3CD9ySUIcHU
```

로컬 경로 source는 매번 다시 복사되므로 `--source-update` 없이 새 output이 보입니다. 작업 폴더는 같은 해시 그대로 하나입니다.

### LAB 3-5. generate의 if_exists 규칙

모듈에 같은 이름 파일이 이미 있는 상황을 만들고 `if_exists = "error"`로 바꿉니다.

```bash
printf 'terraform {\n}\n' > "$C/modules/contract/versions_override.tf"
sed -i '/generate "versions"/,/contents/ s/overwrite_terragrunt/error/' terragrunt.hcl
grep -A2 'generate "versions"' terragrunt.hcl
"$TERRAGRUNT" --log-format bare run $TG_RUN -- plan -input=false -no-color 2>&1 | grep -m1 'already exists'
sed -i '/generate "versions"/,/contents/ s/"error"/"skip"/' terragrunt.hcl
"$TERRAGRUNT" --log-format bare exec --in-download-dir --tf-path "$TERRAFORM" -- cat versions_override.tf 2>/dev/null
```

예상 출력:

<!-- lab: expect -->
```text
generate "versions" {
  path      = "versions_override.tf"
  if_exists = "error"
ERRO[0000] Can not generate terraform file: $IAC_RUN/tg-lab/cache/with-state/.terragrunt-cache/ZtTO5j0GUD865d4vYS0Dx_krlfQ/6SigMt_JAztyXKHR3CD9ySUIcHU/versions_override.tf already exists
terraform {
}
```

`error`는 충돌 시 멈추고, `skip`은 모듈 파일을 그대로 둡니다(생성 안 함). `overwrite_terragrunt`는 Terragrunt 표시가 없는 이 파일을 만나면 덮어쓰지 않고 오류를 냅니다. 모듈 작성자의 파일을 몰래 덮어쓰지 않도록 기본값으로 이것을 씁니다.

### LAB 3-6. cache 위치 옮기기

```bash
"$TERRAGRUNT" --log-format bare run --download-dir "$C/.tg-download" $TG_RUN -- plan -input=false -no-color >/dev/null 2>&1; echo "exit=$?"
find "$C/.tg-download" -maxdepth 2 -type d | sed "s|$C/||"
```

예상 출력:

<!-- lab: expect -->
```text
exit=0
.tg-download
.tg-download/ZtTO5j0GUD865d4vYS0Dx_krlfQ
.tg-download/ZtTO5j0GUD865d4vYS0Dx_krlfQ/6SigMt_JAztyXKHR3CD9ySUIcHU
```

CI에서 cache를 빠른 디스크나 정리하기 쉬운 곳에 둘 때 씁니다. 위치가 바뀌어도 해시 구조는 같습니다.

### 정리

```bash
cd "$IAC_RUN" && rm -rf "$C"
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| `remote_state` 없으면 state가 cache 안 | cache 삭제·CI 새 작업대에서 state 유실 → 중복 생성 | 모든 unit에 `remote_state` (보통 root.hcl에 한 번) |
| unit 폴더 파일도 복사됨 | 큰 파일·비밀 파일이 cache로 복사, state 사본이 헷갈림 | unit 폴더에는 설정만, 진짜 state 위치는 `backend.tf`로 확인 |
| 원격 source는 같은 주소면 재다운로드 안 함 | 브랜치(`ref=main`)를 쓰면 예전 코드가 계속 쓰일 수 있음 | 태그로 고정(`ref=v1.2.0`), 필요하면 `--source-update` |
| `key`가 겹치면 state 공유 | 서로 다른 unit이 같은 state를 덮어씀 | `key = "${path_relative_to_include()}/terraform.tfstate"` |
| `generate` 파일과 모듈 파일 이름 충돌 | `already exists` 오류 또는 의도치 않은 skip | `_override.tf` 접미사나 고유한 파일 이름 사용 |
| cache가 계속 쌓임 | unit마다 `.terraform` 포함 수십 MB | `find . -type d -name .terragrunt-cache -prune -exec rm -rf {} +` (state가 밖에 있을 때만) |
| provider cache 서버는 레지스트리 provider용 | built-in provider만 쓰는 이 LAB에서는 효과 없음 | 실제 provider를 여러 unit이 쓸 때 `--provider-cache` |
| backend 버킷 자동 생성 | `--backend-bootstrap`은 실제 S3 버킷·DynamoDB 등을 만들 수 있음 | 권한·태그·암호화 정책 확인 후 사용 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| cache를 지웠더니 전부 새로 만든다고 함 | `exec --in-download-dir -- cat backend.tf`. backend가 없거나 cache 안을 가리킴 |
| 모듈을 고쳤는데 반영 안 됨 | 원격 source인가 → `--source-update`. 로컬이면 source 경로가 맞는가 |
| `Can not generate terraform file ... already exists` | 모듈에 같은 이름 파일이 있음. `if_exists` 값이나 파일 이름 변경 |
| `already exists and was not generated by terragrunt` | `overwrite_terragrunt`가 Terragrunt 표시 없는 모듈 파일을 보호한 것. 파일 이름을 바꾸기 |
| `Backend initialization required` | backend 설정이 바뀜. `terragrunt run -- init -reconfigure` 또는 `-migrate-state` |
| 디스크가 가득 참 | `du -sh $(find . -type d -name .terragrunt-cache)`, `--download-dir`로 한곳에 모으기 |

## 8. 소스·공식 문서로 더 보기

- [.terragrunt-cache 동작](https://docs.terragrunt.com/features/units/terragrunt-cache/) · [state backend 설정](https://docs.terragrunt.com/features/units/state-backend/)
- [HCL 블록: terraform·remote_state·generate](https://docs.terragrunt.com/reference/hcl/blocks/) · [backend bootstrap](https://docs.terragrunt.com/reference/cli/commands/backend/bootstrap/)
- [lock 파일 처리](https://docs.terragrunt.com/features/units/lock-files/) · [Terraform local backend](https://developer.hashicorp.com/terraform/language/backend/local)
- 소스: [Terragrunt v1.1.6](https://github.com/gruntwork-io/terragrunt/tree/v1.1.6)의 소스 다운로드·`codegen` 부분, 이 코스의 [소스 지도](../source-reading.md)

## 확인 문제

1. `remote_state`가 없는 unit에서 CI가 매번 새 컨테이너로 `terragrunt apply`를 하면 두 번째 실행에서 무슨 일이 생기나요?
2. 작업 폴더에 `terraform.tfstate`가 보이는데 이게 진짜 state인지 어떻게 확인하나요?
3. `source = "git::https://...//vpc?ref=main"`으로 쓰면 어떤 문제가 생길 수 있나요?

<details><summary>답 보기</summary>

1. 새 컨테이너에는 이전 cache(=state)가 없으니 Terraform은 리소스가 하나도 없다고 보고 모두 다시 만들려 합니다. 중복 생성이나 이름 충돌이 납니다.
2. 같은 폴더의 `backend.tf`를 봅니다. backend의 `path`(또는 S3 `key`)가 가리키는 곳이 진짜 state입니다. unit 폴더에서 복사된 사본일 수 있습니다.
3. 주소가 같으면 다시 받지 않으므로 main 브랜치가 바뀌어도 예전 코드가 쓰이거나, 반대로 사람마다 다른 시점의 코드를 쓰게 됩니다. 태그로 고정합니다.

</details>

---

[← 02 dependency와 실행 큐](02-dependency-queue.md) · [학습 순서](../learning-path.md) · [다음: 04 stack과 실행 범위 →](04-stacks-blast-radius.md)
