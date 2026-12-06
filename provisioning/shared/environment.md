# IaC 실습 환경과 변경 범위

기본 실습은 아래 **실제 CLI 실행·관측 경로**입니다. 합성 `terraform_data`와 로컬 state만 사용하며 AWS/GCP/Azure 계정·backend·원격 리소스는 만들지 않습니다. [Terraform](../terraform/operations.md)·[Terragrunt](../terragrunt/operations.md)에서 실행 로그·plan/state·실패/회복을 진단합니다. [원리 모형](labs/README.md)은 선택 보조자료이며 실제 CLI 검증을 대신하지 않습니다. 다른 module/provider/hook을 추가하면 이 안전 범위는 더 이상 성립하지 않습니다.

## 고정 기준

- Terraform **1.16.5**: [공식 release](https://github.com/hashicorp/terraform/releases/tag/v1.16.5), [공식 설치](https://developer.hashicorp.com/terraform/install).
- Terragrunt **1.1.6**: [공식 release](https://github.com/gruntwork-io/terragrunt/releases/tag/v1.1.6), [공식 설치](https://docs.terragrunt.com/getting-started/install/).
- 실습에는 built-in `terraform_data`만 있습니다. 외부 provider/module registry에서 package를 가져오지 않습니다. [공식 리소스 계약](https://developer.hashicorp.com/terraform/language/resources/terraform-data).
- 최신이라는 표현 대신 실행한 정확한 CLI·OS·arch·source commit·checksum을 기록합니다. OpenTofu를 자동 대체하지 않습니다.

학습자가 CLI 설치를 선택할 때는 공식 배포 경로와 해당 OS/arch의 checksum·조직 서명 검증 정책을 따릅니다. 설치/다운로드는 Python 실험의 선행 조건이 아닙니다. 아래 설치 블록은 공식 HTTPS 배포 파일을 SHA256SUMS와 대조한 뒤 저장소의 ignored 폴더 `lab-workspaces/bin/`에 풀어 쓰므로 시스템 PATH를 바꾸지 않습니다. [검증 기록](validation.md).

## 빠른 경로 — env.sh

아래 두 절(CLI 설치, 새 실습 사본)을 함수로 묶어 두었습니다. 저장소 루트의 bash에서 실행합니다.

```bash
source provisioning/terragrunt/labs/env.sh   # Terraform만 쓸 때는 provisioning/terraform/labs/env.sh
lab_up          # Terraform 1.16.5·Terragrunt 1.1.6을 SHA256 확인 후 lab-workspaces/bin에 설치(이미 있으면 건너뜀)
iac_workspace   # 새 실습 사본 → $IAC_RUN, $TERRAFORM, $TERRAGRUNT
lab_check       # 정상 기능 한 묶음 확인(통과하면 OK: 한 줄)
# 끝나면: lab_down  (lab-workspaces/iac-* 사본 삭제)
```

함수 본문은 [iac.sh](labs/iac.sh)에 있고, 아래 두 절과 같은 명령입니다. `python3 scripts/lab_run.py provisioning/terraform`(또는 `provisioning/terragrunt`)은 이 함수로 강의 LAB 전체를 실행해 예상 출력과 비교합니다.

## CLI 설치 — Ubuntu · Amazon Linux (bash)

Ubuntu 22.04/24.04, Amazon Linux 2023에서 같은 블록을 씁니다. Windows는 WSL2 Ubuntu 터미널에서 실행합니다. 저장소 루트에서 실행합니다.

```bash
# 준비물: Ubuntu는 sudo apt-get install -y unzip jq, Amazon Linux는 sudo dnf install -y unzip jq
ARCH=$(uname -m | sed 's/x86_64/amd64/; s/aarch64/arm64/')
mkdir -p lab-workspaces/bin lab-workspaces/downloads && cd lab-workspaces/downloads

curl -fLO "https://releases.hashicorp.com/terraform/1.16.5/terraform_1.16.5_linux_${ARCH}.zip"
curl -fLO https://releases.hashicorp.com/terraform/1.16.5/terraform_1.16.5_SHA256SUMS
grep " terraform_1.16.5_linux_${ARCH}.zip\$" terraform_1.16.5_SHA256SUMS | sha256sum -c -
unzip -o "terraform_1.16.5_linux_${ARCH}.zip" terraform -d ../bin

curl -fLO "https://github.com/gruntwork-io/terragrunt/releases/download/v1.1.6/terragrunt_linux_${ARCH}"
curl -fL -o terragrunt_SHA256SUMS https://github.com/gruntwork-io/terragrunt/releases/download/v1.1.6/SHA256SUMS
grep " terragrunt_linux_${ARCH}\$" terragrunt_SHA256SUMS | sha256sum -c -
install -m 0755 "terragrunt_linux_${ARCH}" ../bin/terragrunt
cd ../..

lab-workspaces/bin/terraform version
lab-workspaces/bin/terragrunt --version
```

예상 출력: 두 `sha256sum -c` 줄이 `OK`, 그 다음 `Terraform v1.16.5`와 `terragrunt version v1.1.6`. `OK`가 아니면 파일을 지우고 다시 받습니다.

## 새 실습 사본 만들기 — bash

**저장소 루트의 새 전용 터미널**에서 시작합니다. HEAD에 저장된 검토한 소스만 복사합니다. 아직 커밋하지 않은 편집 내용은 포함되지 않습니다. 기존 state/cache/secret을 재귀 복사하지 않도록 `git archive`를 사용합니다.

```bash
IAC_REPO=$(pwd)
if env | grep -qE '^(TF_|TG_|TERRAGRUNT_)'; then
  echo 'STOP: 기존 TF_/TG_/TERRAGRUNT_ 설정이 없는 전용 셸을 사용하세요.'
else
  IAC_RUN=$IAC_REPO/lab-workspaces/iac-$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')
  mkdir -p "$IAC_RUN"
  git archive --format=tar HEAD provisioning | tar -x -C "$IAC_RUN" || echo 'STOP: 소스 archive 실패. 다음 단계로 진행하지 마세요.'
  export TF_CLI_CONFIG_FILE=$IAC_RUN/provisioning/shared/terraform.rc
  export CHECKPOINT_DISABLE=1 TF_INPUT=0
  TERRAFORM=$IAC_REPO/lab-workspaces/bin/terraform      # PATH에 설치했다면 TERRAFORM=$(command -v terraform)
  TERRAGRUNT=$IAC_REPO/lab-workspaces/bin/terragrunt    # Terragrunt 실습 때만 사용
  "$TERRAFORM" version
  echo "IAC_RUN=$IAC_RUN"
fi
```

출력이 Terraform 1.16.5가 아니면 멈춥니다. 이후 블록은 같은 터미널에서 `$IAC_RUN`, `$TERRAFORM`, `$TERRAGRUNT` 변수를 이어서 씁니다. 환경 설정은 이 터미널에 한정하며 터미널을 닫으면 사라집니다. 기존 셸 설정을 임의 삭제하지 않습니다.

## 어느 명령까지 무엇을 바꾸는가

| 작업 | 이 fixture의 변경 | 일반 구성에서의 추가 위험 |
| --- | --- | --- |
| Python 원리 모형 | 메모리의 합성 값만 계산 | 실제 backend/정책 엔진으로 사용하지 않음 |
| init/validate/plan | 사본의 metadata·cache·계획 파일; state 읽기·잠금 가능 | backend 초기화, provider 실행, data source, hook, 외부 API 가능 |
| Terraform test | 별도 test state로 built-in 자원 생성·정리 | 기본 apply 실행, 실제 cloud 자원 생성/삭제 가능 |
| 단위별 saved-plan apply | 지정된 사본의 로컬 state에 합성 자원 기록 | 확인창 없이 적용; 다른 provider에서는 실제 인프라 변경 |
| state/plan/output JSON 열람 | 합성 fixture 값 읽기 | sensitive 값이 포함될 수 있어 로그/공유에 부적절 |

`plan`이나 HCL 검증이라는 이름만으로 무부작용이라고 가정하지 않습니다. 제공 파일에는 provisioner, hook, `run_cmd`, external data, cloud provider가 없습니다. 검토하지 않은 설정에 본 안내의 명령을 재사용하지 않습니다.

## 상태·비밀·정리

`.tfstate`, backup, plan, `.terraform`, `.terragrunt-cache`, `.tfvars`는 Git에서 제외합니다. provider 선택을 기록하는 `.terraform.lock.hcl`은 제외하지 않습니다. 이 fixture는 built-in provider뿐이므로 외부 provider 잠금 항목이 없는 것이 정상입니다. `.gitignore`는 비밀 암호화나 이미 추적된 파일 제거 기능이 아닙니다.

이 실습은 자동 `destroy`, 강제 unlock, state push 또는 state migration을 수행하지 않습니다. 결과와 코드·CLI 지문을 보존한 뒤 **본인이 생성한 정확한 사본**만 정리합니다. state 삭제를 실제 cloud 자원 삭제와 혼동하지 않습니다. 테스트가 자신의 합성 자원을 teardown하는 것과 사용자의 기존 state 삭제는 다릅니다.

[Terraform 순서](../terraform/labs/README.md) · [Terragrunt 순서](../terragrunt/labs/README.md)
