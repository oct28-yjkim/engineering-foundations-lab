# Terraform·Terragrunt LAB 공통 함수. 코스의 labs/env.sh가 불러옵니다.
#   source provisioning/terraform/labs/env.sh     # 저장소 루트에서
# 규격: foundations/lab-standard.md
#
#   iac_install    Terraform·Terragrunt를 lab-workspaces/bin에 설치(SHA256 확인, 이미 있으면 건너뜀)
#   iac_workspace  HEAD의 provisioning/ 폴더로 새 실습 사본을 만들고 IAC_RUN·TERRAFORM·TERRAGRUNT를 export
#   iac_down       이 저장소의 lab-workspaces/iac-* 사본을 모두 지움(state는 로컬 파일뿐)

IAC_REPO="${REPO:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)}"
IAC_TF_VERSION="${VERSION_TERRAFORM:-1.16.5}"
IAC_TG_VERSION="${VERSION_TERRAGRUNT:-1.1.6}"
IAC_BIN="$IAC_REPO/lab-workspaces/bin"
export TERRAFORM="${TERRAFORM:-$IAC_BIN/terraform}"
export TERRAGRUNT="${TERRAGRUNT:-$IAC_BIN/terragrunt}"

_iac_has() {  # _iac_has <바이너리> <버전 문자열>
  [ -x "$1" ] && "$1" --version 2>/dev/null | head -1 | grep -q "v$2\$"
}

iac_install() {  # iac_install [terraform] [terragrunt] — 인자가 없으면 둘 다
  local want="${*:-terraform terragrunt}" arch dl
  arch=$(uname -m | sed 's/x86_64/amd64/; s/aarch64/arm64/')
  mkdir -p "$IAC_BIN" "$IAC_REPO/lab-workspaces/downloads"
  dl="$IAC_REPO/lab-workspaces/downloads"
  case " $want " in *" terraform "*)
    if ! _iac_has "$IAC_BIN/terraform" "$IAC_TF_VERSION"; then
      local zip="terraform_${IAC_TF_VERSION}_linux_${arch}.zip"
      ( cd "$dl" \
        && curl -fsSLO "https://releases.hashicorp.com/terraform/${IAC_TF_VERSION}/$zip" \
        && curl -fsSLO "https://releases.hashicorp.com/terraform/${IAC_TF_VERSION}/terraform_${IAC_TF_VERSION}_SHA256SUMS" \
        && grep " $zip\$" "terraform_${IAC_TF_VERSION}_SHA256SUMS" | sha256sum -c --quiet - \
        && python3 -c 'import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extract("terraform", sys.argv[2])' "$zip" "$IAC_BIN" \
        && chmod 0755 "$IAC_BIN/terraform" ) || { echo "FAIL: Terraform $IAC_TF_VERSION 설치 실패"; return 1; }
    fi ;;
  esac
  case " $want " in *" terragrunt "*)
    if ! _iac_has "$IAC_BIN/terragrunt" "$IAC_TG_VERSION"; then
      local bin="terragrunt_linux_${arch}"
      ( cd "$dl" \
        && curl -fsSLO "https://github.com/gruntwork-io/terragrunt/releases/download/v${IAC_TG_VERSION}/$bin" \
        && curl -fsSL -o "terragrunt_${IAC_TG_VERSION}_SHA256SUMS" "https://github.com/gruntwork-io/terragrunt/releases/download/v${IAC_TG_VERSION}/SHA256SUMS" \
        && grep " $bin\$" "terragrunt_${IAC_TG_VERSION}_SHA256SUMS" | sha256sum -c --quiet - \
        && install -m 0755 "$bin" "$IAC_BIN/terragrunt" ) || { echo "FAIL: Terragrunt $IAC_TG_VERSION 설치 실패"; return 1; }
    fi ;;
  esac
  "$IAC_BIN/terraform" version 2>/dev/null | head -1
  case " $want " in *" terragrunt "*) "$IAC_BIN/terragrunt" --version 2>/dev/null | head -1 ;; esac
}

iac_workspace() {  # 새 실습 사본. 이 셸에 IAC_RUN·TF_CLI_CONFIG_FILE 등을 export
  if env | grep -vE '^(TF_CLI_CONFIG_FILE|TF_INPUT)=' | grep -qE '^(TF_|TG_|TERRAGRUNT_)'; then
    echo "FAIL: 기존 TF_/TG_/TERRAGRUNT_ 설정이 없는 셸에서 실행하세요"; return 1
  fi
  IAC_RUN="$IAC_REPO/lab-workspaces/iac-$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')"
  mkdir -p "$IAC_RUN"
  git -C "$IAC_REPO" archive --format=tar HEAD provisioning | tar -x -C "$IAC_RUN" \
    || { echo "FAIL: git archive 실패"; return 1; }
  export IAC_RUN
  export TF_CLI_CONFIG_FILE="$IAC_RUN/provisioning/shared/terraform.rc"
  export CHECKPOINT_DISABLE=1 TF_INPUT=0
  echo "IAC_RUN=$IAC_RUN"
}

iac_down() {
  local n
  n=$(find "$IAC_REPO/lab-workspaces" -maxdepth 1 -name 'iac-*' -type d 2>/dev/null | wc -l)
  find "$IAC_REPO/lab-workspaces" -maxdepth 1 -name 'iac-*' -type d -exec rm -rf {} + 2>/dev/null
  echo "실습 사본 ${n}개 삭제, 남은 사본 $(find "$IAC_REPO/lab-workspaces" -maxdepth 1 -name 'iac-*' -type d 2>/dev/null | wc -l)개"
}
