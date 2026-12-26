# 02. 의존 그래프와 provider 딥다이브 — 순서는 누가 정하고, 실제 일은 누가 하나

[← 01 HCL과 값](01-language-values.md) · [학습 순서·지원 범위](../learning-path.md) · [다음: 03 state와 plan →](03-state-plan.md)

[과정](../curriculum.md) · [소스 지도](../source-reading.md) · [환경 준비](../../shared/environment.md)

네트워크 주소를 받아야 서버를 만들 수 있다면 어떤 작업이 먼저 실행될까요? Terraform은 코드에서 다른 자원의 값을 참조하는 부분을 찾아 작업 순서를 정합니다. 서로 기다릴 필요가 없는 작업은 동시에 실행하고, 실제 서비스의 API 호출은 **프로바이더**에 맡깁니다.

이 강의를 마치면:

- 참조(암묵 의존)와 `depends_on`(명시 의존)이 그래프에 어떻게 그려지는지 `terraform graph`로 확인합니다.
- 생성 순서와 삭제 순서가 반대인 이유, `-parallelism`이 무엇을 바꾸는지 설명합니다.
- provider가 설치·검증·실행되는 흐름과 `.terraform.lock.hcl`의 역할을 오프라인 실험으로 확인합니다.

<a id="tf03"></a>
## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 의존 그래프 (DAG) | 공정표 | 다음 작업을 시작하려면 먼저 끝나야 할 작업을 선으로 연결한 그림입니다. 서로가 서로를 기다리는 순환이 없어야 합니다. |
| 암묵 의존 | 재료 받아 쓰기 | `terraform_data.network.output`처럼 다른 자원의 값을 읽으면 Terraform이 자동으로 정하는 실행 순서입니다. |
| `depends_on` | "저거 끝나면 시작해" 메모 | 값은 안 쓰지만 순서만 필요할 때 직접 적는 의존 |
| 병렬도 (`-parallelism`) | 동시에 일하는 작업자 수 | 동시에 진행할 resource 작업 수. 기본 10 |
| Provider | 현장 시공사 | AWS, Kubernetes 등 실제 서비스의 API를 호출해 자원을 조회하거나 변경하는 별도 프로그램입니다. |
| `required_providers` | 시공사 지정 | 어떤 provider(주소 `호스트/네임스페이스/이름`)를 어떤 버전 범위로 쓸지 선언 |
| `.terraform.lock.hcl` | 시공사 계약서 사본 | 실제로 고른 provider 버전과 파일 체크섬 기록. Git에 커밋 |
| gRPC / plugin protocol | 무전기 규약 | Terraform 본체와 provider 프로세스가 대화하는 방식 |

## 2. 구조

**그림 2-1. 물리 구조: terraform 본체와 provider 프로세스**

```mermaid
flowchart LR
    subgraph Core["terraform (본체)"]
        C["구성 읽기"] --> G["그래프 만들기"]
        G --> W["그래프 순회<br/>병렬 작업자"]
    end
    W <-->|gRPC| P1["provider 프로세스<br/>terraform-provider-aws 등"]
    W <-->|프로세스 안 호출| B["built-in provider<br/>terraform.io/builtin/terraform"]
    P1 --> API[("클라우드 API")]
    I["terraform init"] --> D[".terraform/providers/"]
    I --> LK[".terraform.lock.hcl"]
    D -.실행.-> P1
```

**그림 2-2. 논리 구조: 설정이 그래프의 노드와 선이 되는 방식**

```mermaid
flowchart LR
    REQ["required_providers<br/>주소·버전 범위"] -->|"고름"| PCFG["provider 설정 블록"]
    PCFG -->|"담당"| RN["resource 노드<br/>network · db · cache · app"]
    REF["값 참조<br/>a.output"] -->|"암묵 의존 선"| RN
    DEP["depends_on"] -->|"명시 의존 선"| RN
    RN -->|"순환 없는 그래프(DAG)"| WALK["순회 순서<br/>생성은 앞→뒤, 삭제는 뒤→앞"]
    PAR["-parallelism=10"] -.->|"동시 작업 수 제한"| WALK
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class PAR ctrl
```

| 구성 | 하는 일 | 어디에 |
| --- | --- | --- |
| 그래프 빌더 | resource·provider·output을 노드로, 참조를 화살표로 | Terraform 본체 (`internal/terraform`) |
| 그래프 순회기 | 선행 작업이 끝난 노드부터 병렬 실행 | 본체, `-parallelism`만큼 동시 실행 |
| provider 설치기 | registry·mirror에서 찾고 체크섬 검증 후 설치 | `terraform init` → `.terraform/providers/` |
| 잠금 파일 | 고른 버전 + 해시 기록, 다음 init 때 대조 | `.terraform.lock.hcl` (작업 폴더) |
| provider 프로세스 | 스키마 제공, plan 계산 보조, 실제 생성·수정·삭제 | 별도 실행 파일, gRPC로 연결 |
| built-in provider | `terraform_data` 등 | 본체에 내장, 설치·잠금 없음 |

## 3. 동작 흐름: init부터 그래프 순회까지

**그림 2-3a. 동작 흐름: 초기화 중 provider 설치와 버전 고정**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant T as terraform
    participant R as registry / mirror
    participant L as .terraform.lock.hcl
    U->>T: terraform init
    T->>L: 기록된 버전·해시가 있나?
    T->>R: 버전 목록 조회 (제약 ~> 1.0 에 맞는 것)
    R-->>T: 패키지
    T->>T: 해시 계산 → 잠금 파일과 대조
    T->>L: 새로 고른 버전·해시 기록
```

설치된 provider를 실행해 리소스별로 어떤 변경이 필요한지 확인합니다.

**그림 2-3b. 동작 흐름: 실행 그래프를 따라 변경 계획 계산**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant T as terraform
    participant P as provider 프로세스
    U->>T: terraform plan / apply
    T->>P: 실행 + 핸드셰이크 (stdout 한 줄로 주소 알림)
    T->>P: GetProviderSchema (gRPC)
    T->>T: 그래프 생성, 선행 작업 끝난 노드부터 병렬 실행
    T->>P: PlanResourceChange / ApplyResourceChange
    P-->>T: 결과 (새 ID 등)
```

- **잠금 파일이 있으면 그 버전만 씁니다.** 체크섬이 다르면 설치를 거부합니다. 버전을 올릴 때만 `terraform init -upgrade`를 씁니다. [잠금 파일](https://developer.hashicorp.com/terraform/language/files/dependency-lock)
- **provider는 별도 프로세스입니다.** 실행 파일이 핸드셰이크를 못 하면 "Failed to load plugin schemas"가 납니다. [Terraform과 플러그인](https://developer.hashicorp.com/terraform/plugin/how-terraform-works)
- **삭제는 생성의 역순입니다.** 쓰는 쪽(app)을 먼저 지우고 쓰이는 쪽(network)을 나중에 지웁니다. [그래프 내부](https://developer.hashicorp.com/terraform/internals/graph)

<a id="tf04"></a>
## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 그래프(DOT 형식) | `terraform graph`, `terraform graph -type=plan-destroy` |
| 그림으로 보기 | `terraform graph \| dot -Tsvg > graph.svg` (graphviz 설치 시) |
| 동시 작업 수 조절 | `terraform apply -parallelism=1` |
| 필요한 provider 보기 | `terraform providers` |
| provider 스키마 | `terraform providers schema -json \| jq '.provider_schemas \| keys'` |
| 선택된 버전 | `terraform version -json \| jq .provider_selections` |
| 버전 올리기 | `terraform init -upgrade` |
| 다른 OS용 해시 추가 | `terraform providers lock -platform=linux_arm64 -platform=linux_amd64` |
| 설치 경로 바꾸기 | CLI 설정 `provider_installation { filesystem_mirror {...} }` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　리소스 간 참조 → 초기화한 공급자와 생성 순서

1. **Skydive에 요청** “이 실습에서 ‘리소스 간 참조’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 디렉터리와 상태 파일 위치를 확인하고 첫 명령 묶음을 실행하세요. 변경 대상과 범위를 설명한 뒤 다음 단계로 가세요. 첫 실습은 ‘LAB 2-1. 참조로 생기는 그래프 읽기’입니다.
3. **결과 확인** **초기화한 공급자와 생성 순서**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** audit은 app의 값을 쓰지 않는데 왜 app 다음에 만들어지나요?

실행기 계획 · 출력 대조 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[환경 준비](../../shared/environment.md)의 새 사본 터미널(`$IAC_RUN`, `$TERRAFORM`)에서 진행합니다.

### LAB 2-1. 참조로 생기는 그래프 읽기

```bash
mkdir -p "$IAC_RUN/tf-lab/graph" && cd "$IAC_RUN/tf-lab/graph"
cat > main.tf <<'EOF'
resource "terraform_data" "network" {
  input = "net-1"
}

resource "terraform_data" "db" {
  input = "db on ${terraform_data.network.output}"
}

resource "terraform_data" "cache" {
  input = "cache on ${terraform_data.network.output}"
}

resource "terraform_data" "app" {
  input = {
    db    = terraform_data.db.output
    cache = terraform_data.cache.output
  }
}

resource "terraform_data" "audit" {
  input      = "audit"
  depends_on = [terraform_data.app]
}
EOF
"$TERRAFORM" init -input=false -no-color > /dev/null
"$TERRAFORM" graph | grep -- '->' | sed 's/[";]//g; s/terraform_data\.//g'
```

예상 출력(화살표는 "왼쪽이 오른쪽을 기다린다"):

<!-- lab: expect -->
```text
  app -> cache
  app -> db
  audit -> app
  cache -> network
  db -> network
```

**그림 2-4. 논리 구조: LAB 2-1 의존 그래프**

```mermaid
flowchart RL
    app --> db --> network
    app --> cache --> network
    audit -. depends_on .-> app
```

`audit`은 app의 값을 쓰지 않지만 `depends_on` 때문에 app 뒤에 실행됩니다.

### LAB 2-2. 생성 순서, 병렬 실행, 삭제 순서

```bash
"$TERRAFORM" apply -input=false -no-color -auto-approve | grep -E 'Creating|Apply complete'
"$TERRAFORM" destroy -input=false -no-color -auto-approve | grep -E 'Destroying|Destroy complete'
"$TERRAFORM" apply -input=false -no-color -auto-approve -parallelism=1 | grep -E 'Creating'
```

예상 출력(`db`·`cache`처럼 서로 기다리지 않는 줄의 순서는 실행마다 다름):

<!-- lab: expect match=lines -->
```text
terraform_data.network: Creating...
terraform_data.db: Creating...
terraform_data.cache: Creating...
terraform_data.app: Creating...
terraform_data.audit: Creating...
Apply complete! Resources: 5 added, 0 changed, 0 destroyed.
terraform_data.audit: Destroying... [id=288e8fa1-744e-d463-dd5f-1d386def96d1]
terraform_data.app: Destroying... [id=217627f2-6f25-087f-7847-60b922968309]
terraform_data.db: Destroying... [id=7cc2fd87-669a-9978-51c0-8b5d56e4ff95]
terraform_data.cache: Destroying... [id=8727828a-5c12-e5e0-a7ac-38810a4712ec]
terraform_data.network: Destroying... [id=74cfe685-24e5-2c1d-198b-8a30eaaee11b]
Destroy complete! Resources: 5 destroyed.
terraform_data.network: Creating...
terraform_data.cache: Creating...
terraform_data.db: Creating...
terraform_data.app: Creating...
terraform_data.audit: Creating...
```

destroy는 `audit → app → cache, db → network` 순서입니다. `db`와 `cache`는 서로 기다리지 않으므로 기본 설정에서는 동시에 `Creating...`이 찍힙니다. `-parallelism=1`이면 한 번에 하나씩 진행합니다. 실제 클라우드에서는 API 호출 제한(rate limit)에 걸릴 때 이 값을 낮춥니다.

삭제 그래프도 볼 수 있습니다.

```bash
"$TERRAFORM" graph -type=plan-destroy | grep -- '->' | grep -v provider | sed 's/\[root\] //g; s/[";]//g; s/terraform_data\.//g'
```

예상 출력:

<!-- lab: expect -->
```text
		app (destroy) -> audit (destroy)
		cache (destroy) -> app (destroy)
		db (destroy) -> app (destroy)
		network (destroy) -> cache (destroy)
		network (destroy) -> db (destroy)
```

화살표 방향이 생성 때와 반대입니다.

### LAB 2-3. 순환 의존 만들기

<!-- lab: expect-fail -->
```bash
mkdir -p "$IAC_RUN/tf-lab/cycle" && cd "$IAC_RUN/tf-lab/cycle"
cat > main.tf <<'EOF'
resource "terraform_data" "a" {
  input = terraform_data.b.output
}

resource "terraform_data" "b" {
  input = terraform_data.a.output
}
EOF
"$TERRAFORM" init -input=false -no-color > /dev/null
"$TERRAFORM" validate -no-color
```

예상 출력:

<!-- lab: expect -->
```text
Error: Cycle:
  terraform_data.a
  terraform_data.b
```

순환은 plan 전에 validate 단계에서 바로 걸립니다. 실무에서는 보안 그룹 두 개가 서로를 참조할 때 자주 나옵니다. 규칙을 별도 resource로 빼서 끊습니다.

### LAB 2-4. built-in provider 확인

```bash
cd "$IAC_RUN/tf-lab/graph"
"$TERRAFORM" providers
"$TERRAFORM" providers schema -json | jq '.provider_schemas | keys, (.[] .resource_schemas | keys)'
"$TERRAFORM" version -json | jq .
```

예상 출력:

<!-- lab: expect -->
```text
Providers required by configuration:
.
└── provider[terraform.io/builtin/terraform]

Providers required by state:

    provider[terraform.io/builtin/terraform]

[
  "terraform.io/builtin/terraform"
]
[
  "terraform_data"
]
{
  "terraform_version": "1.16.5",
  "platform": "linux_amd64",
  "provider_selections": {},
  "terraform_outdated": false
}
```

`provider_selections`가 비어 있습니다. 내장 provider는 설치·잠금 대상이 아니기 때문입니다.

### LAB 2-5. 인터넷 없이 provider 설치 흐름 관찰

로컬 폴더를 provider 창고(filesystem mirror)로 지정하고, 먼저 창고가 비어 있을 때를 봅니다.

```bash
mkdir -p "$IAC_RUN/tf-lab/provider-offline/mirror" && cd "$IAC_RUN/tf-lab/provider-offline"
cat > offline.tfrc <<EOF
provider_installation {
  filesystem_mirror {
    path    = "$PWD/mirror"
    include = ["*/*/*"]
  }
}
EOF
cat > main.tf <<'EOF'
terraform {
  required_providers {
    hello = {
      source  = "example.local/lab/hello"
      version = "~> 1.0"
    }
  }
}

provider "hello" {}
EOF
TF_CLI_CONFIG_FILE=$PWD/offline.tfrc "$TERRAFORM" init -input=false -no-color 2>&1 | sed -n '/Error/,/search locations/p'
```

예상 출력:

<!-- lab: expect -->
```text
Error: Failed to query available provider packages

Could not retrieve the list of available versions for provider
example.local/lab/hello: provider example.local/lab/hello was not found in
any of the search locations
```

이제 창고에 **가짜 provider**(핸드셰이크를 못 하는 셸 스크립트)를 넣습니다. 폴더 이름 규칙은 `호스트/네임스페이스/이름/버전/OS_ARCH/`입니다.

```bash
ARCH=$(uname -m | sed 's/x86_64/amd64/; s/aarch64/arm64/')
PDIR=mirror/example.local/lab/hello/1.0.0/linux_${ARCH}
mkdir -p "$PDIR"
printf '#!/bin/sh\necho "I am not a real provider" >&2\nexit 1\n' > "$PDIR/terraform-provider-hello_v1.0.0"
chmod +x "$PDIR/terraform-provider-hello_v1.0.0"
TF_CLI_CONFIG_FILE=$PWD/offline.tfrc "$TERRAFORM" init -input=false -no-color | grep -E 'Installing|Installed|successfully'
cat .terraform.lock.hcl
```

예상 출력(해시 값은 파일 내용에 따라 다름):

<!-- lab: expect -->
```text
- Installing example.local/lab/hello v1.0.0...
- Installed example.local/lab/hello v1.0.0 (unauthenticated)
Terraform has been successfully initialized!
# This file is maintained automatically by "terraform init".
# Manual edits may be lost in future updates.

provider "example.local/lab/hello" {
  version     = "1.0.0"
  constraints = "~> 1.0"
  hashes = [
    "h1:tw5fSATGSSXKFDPbyj9v8xSZtySYON7bnkZvqCuXkzk=",
  ]
}
```

```hcl
provider "example.local/lab/hello" {
  version     = "1.0.0"
  constraints = "~> 1.0"
  hashes = [
    "h1:tw5fSATGSSXKFDPbyj9v8xSZtySYON7bnkZvqCuXkzk=",
  ]
}
```

설치는 성공했습니다. 하지만 plan에서 provider를 **실행**하면 핸드셰이크가 실패합니다.

```bash
TF_CLI_CONFIG_FILE=$PWD/offline.tfrc "$TERRAFORM" plan -input=false -no-color 2>&1 | sed -n '/Error/,/handshake/p'
```

예상 출력:

<!-- lab: expect -->
```text
Error: Failed to load plugin schemas

Error while loading schemas for plugin components: Failed to obtain provider
schema: Could not load the schema for provider example.local/lab/hello:
failed to instantiate provider "example.local/lab/hello" to obtain schema:
Unrecognized remote plugin message:
Failed to read any lines from plugin's stdout
This usually means
  the plugin was not compiled for this architecture,
  the plugin is missing dynamic-link libraries necessary to run,
  the plugin is not executable by this process due to file permissions, or
  the plugin failed to negotiate the initial go-plugin protocol handshake
```

진짜 provider는 실행되면 stdout에 연결 정보 한 줄을 찍고 gRPC 서버를 엽니다. 이 스크립트는 아무것도 찍지 않아 연결이 안 됩니다.

### LAB 2-6. 파일이 바뀌면 잠금 파일이 막는다

```bash
echo '# changed' >> "$PDIR/terraform-provider-hello_v1.0.0"
rm -rf .terraform
TF_CLI_CONFIG_FILE=$PWD/offline.tfrc "$TERRAFORM" init -input=false -no-color 2>&1 | sed -n '/Error/,/lock file/p'
```

예상 출력:

<!-- lab: expect -->
```text
Error: Failed to install provider

Error while installing example.local/lab/hello v1.0.0: the local package for
example.local/lab/hello 1.0.0 doesn't match any of the checksums previously
recorded in the dependency lock file (this might be because the available
```

`.terraform.lock.hcl`을 Git에 커밋하는 이유입니다. 팀원·CI가 **같은 파일**만 쓰게 됩니다. 이 잠금 파일은 동시 실행을 막는 **state lock과 전혀 다른 것**입니다(03강).

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 그래프는 코드에 보이는 참조만 앎 | 클라우드 안의 숨은 의존(IAM 전파 지연 등)은 모름 | 꼭 필요할 때만 `depends_on`, 또는 provider의 대기 기능 사용 |
| `depends_on` 남용 | 그 resource의 값이 plan 때 unknown이 되어 data source가 apply까지 미뤄짐 | 값 참조로 표현할 수 있으면 참조 사용 |
| 순환 의존 금지 | `Error: Cycle` | 서로 참조하는 설정을 별도 resource로 분리 |
| 병렬 작업 수 기본 10 | 큰 구성에서 API rate limit 오류 | `-parallelism` 낮추기 |
| 잠금 파일은 처음 init한 OS 해시만 담을 수 있음 | 맥에서 만든 잠금 파일로 리눅스 CI가 실패 | `terraform providers lock -platform=...` 로 여러 플랫폼 해시 추가 |
| provider 버전 범위만 쓰고 잠금 파일 미커밋 | 사람마다 다른 버전 → 다른 plan | 잠금 파일 커밋, 업그레이드는 `init -upgrade` + 리뷰 |
| provider는 내 권한으로 실행되는 프로그램 | 출처 모르는 provider는 자격 증명을 볼 수 있음 | 공식·검증된 namespace만, mirror 사용 시 해시 확인 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `Error: Cycle:` | 나열된 resource 사이의 참조. 서로 참조하는 속성을 분리 |
| 순서가 예상과 다름 | `terraform graph`에서 화살표가 있는지. 값 참조가 없으면 순서 보장 없음 |
| `Failed to query available provider packages` | `source` 주소 오타, 네트워크/프록시, CLI 설정의 `provider_installation` |
| `doesn't match any of the checksums ... lock file` | 다른 OS에서 만든 잠금 파일인지, mirror 파일이 바뀌었는지 |
| `Failed to load plugin schemas` / handshake | provider 파일의 OS·아키텍처, 실행 권한, 손상 여부 |
| API `429`/`Throttling` | `-parallelism` 낮추기, provider의 재시도 설정 |

## 8. 공식 문서·소스로 더 보기

- 그래프: [Resource graph](https://developer.hashicorp.com/terraform/internals/graph) · [`terraform graph`](https://developer.hashicorp.com/terraform/cli/commands/graph) · [`depends_on`](https://developer.hashicorp.com/terraform/language/meta-arguments/depends_on)
- provider: [Provider requirements](https://developer.hashicorp.com/terraform/language/providers/requirements) · [잠금 파일](https://developer.hashicorp.com/terraform/language/files/dependency-lock) · [CLI 설정의 provider_installation](https://developer.hashicorp.com/terraform/cli/config/config-file#provider-installation)
- 플러그인 프로토콜: [How Terraform works with plugins](https://developer.hashicorp.com/terraform/plugin/how-terraform-works) · [Plugin protocol](https://developer.hashicorp.com/terraform/plugin/terraform-plugin-protocol)
- 소스에서 따라가기: [소스 지도](../source-reading.md)

## 확인 문제

1. `audit`은 `app`의 값을 쓰지 않는데 왜 `app` 다음에 만들어지나요?
2. `db`와 `cache`는 어떤 순서로 만들어지나요?
3. `.terraform.lock.hcl`과 state lock의 차이는?
4. init은 성공했는데 plan에서 "Failed to load plugin schemas"가 났습니다. init과 plan은 provider를 어떻게 다르게 다루나요?

<details><summary>답 보기</summary>

1. `depends_on = [terraform_data.app]`으로 명시 의존을 걸었기 때문입니다.
2. 정해진 순서가 없습니다. 둘 다 `network`만 기다리므로 동시에 진행될 수 있습니다.
3. 잠금 파일은 "어떤 provider 버전·파일을 쓸지" 기록이고, state lock은 "같은 state를 두 명이 동시에 쓰지 못하게" 막는 장치입니다.
4. init은 파일을 찾고 체크섬을 확인해 설치만 합니다. plan은 provider를 실제로 실행해 gRPC로 스키마를 받아야 하므로, 실행 파일이 깨졌거나 아키텍처가 다르면 그때 실패합니다.

</details>

---

[← 01 HCL과 값](01-language-values.md) · [학습 순서·지원 범위](../learning-path.md) · [다음: 03 state와 plan →](03-state-plan.md)
