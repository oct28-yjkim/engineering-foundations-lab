# Terragrunt LAB 환경. 저장소 루트의 bash에서 불러옵니다.
#   source provisioning/terragrunt/labs/env.sh
#   lab_up           # Terraform·Terragrunt를 lab-workspaces/bin에 설치(처음 한 번)
#   iac_workspace    # 새 실습 사본 → $IAC_RUN, $TERRAFORM, $TERRAGRUNT (강의마다 새 터미널에서 한 번)
#   lab_check        # foundation → application 순서로 apply, upstream 확인, run --all 재계획 no-op
#   lab_down         # lab-workspaces/iac-* 사본 삭제
# 규격: foundations/lab-standard.md · 공통 함수: provisioning/shared/labs/iac.sh

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../../shared/labs/iac.sh"

lab_up() { iac_install terraform terragrunt; }

lab_check() {
  ( iac_workspace > /dev/null || exit 1
    live="$IAC_RUN/provisioning/terragrunt/labs/local/live"
    tg() { "$TERRAGRUNT" run --tf-path "$TERRAFORM" --no-auto-provider-cache-dir "$@"; }
    cd "$live/foundation" && tg -- apply -input=false -no-color -auto-approve > /dev/null 2>&1 \
      || { echo "FAIL: foundation apply"; exit 1; }
    cd "$live/application" && tg -- apply -input=false -no-color -auto-approve > /dev/null 2>&1 \
      || { echo "FAIL: application apply"; exit 1; }
    up=$(tg -- output -json manifest 2>/dev/null | jq -r .unit.upstream_unit)
    echo "$up" | grep -q foundation || { echo "FAIL: application의 upstream이 foundation이 아님($up)"; exit 1; }
    cd "$live" && tg --all -- plan -input=false -no-color -detailed-exitcode > /dev/null 2>&1
    rc=$?; [ "$rc" = 0 ] || { echo "FAIL: 적용 후 재계획 exit=$rc (0이어야 함)"; exit 1; }
    echo "OK: foundation → application 적용, upstream=foundation, 재계획 exit=0" )
}

lab_down() { iac_down; }
