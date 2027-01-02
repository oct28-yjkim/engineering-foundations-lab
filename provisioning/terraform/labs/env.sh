# Terraform LAB 환경. 저장소 루트의 bash에서 불러옵니다.
#   source provisioning/terraform/labs/env.sh
#   lab_up           # Terraform을 lab-workspaces/bin에 설치(처음 한 번)
#   iac_workspace    # 새 실습 사본 → $IAC_RUN, $TERRAFORM (강의마다 새 터미널에서 한 번)
#   lab_check        # 로컬 fixture로 init → validate → test
#   lab_down         # lab-workspaces/iac-* 사본 삭제
# 규격: foundations/lab-standard.md · 공통 함수: provisioning/shared/labs/iac.sh

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../../shared/labs/iac.sh"

lab_up() { iac_install terraform; }

lab_check() {
  ( iac_workspace > /dev/null || exit 1
    cd "$IAC_RUN/provisioning/terraform/labs/local" || exit 1
    "$TERRAFORM" init -input=false -no-color > /dev/null || { echo "FAIL: terraform init"; exit 1; }
    "$TERRAFORM" validate -no-color > /dev/null || { echo "FAIL: terraform validate"; exit 1; }
    out=$("$TERRAFORM" test -no-color 2>&1)
    echo "$out" | grep -q '3 passed, 0 failed' || { echo "$out" | tail -5; echo "FAIL: terraform test (3개 run 통과 아님)"; exit 1; }
    echo "OK: init·validate·test 3 passed" )
}

lab_down() { iac_down; }
