# IaC 원리 모형 LAB 환경. 저장소 루트의 bash에서 불러옵니다.
#   source provisioning/shared/labs/env.sh
#   lab_up / lab_check / lab_down — 규격: foundations/lab-standard.md
# Terraform·Terragrunt CLI 함수(iac_install, iac_workspace)는 iac.sh에 있고
# provisioning/terraform·terragrunt 코스의 env.sh가 불러옵니다.

_IAC_SHARED_LABS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

lab_up() {  # 표준 라이브러리만 쓰므로 python3 버전만 확인
  python3 -c 'import sys; assert sys.version_info >= (3, 10), sys.version' \
    || { echo "FAIL: Python 3.10 이상이 필요합니다"; return 1; }
  python3 --version
}

lab_check() {  # 모형 4개가 모두 PASS인지
  local out n
  out=$(python3 -B "$_IAC_SHARED_LABS/offline_lab.py" --lab all) || { echo "FAIL: offline_lab.py 실행 오류"; return 1; }
  n=$(echo "$out" | grep -c '"status": "PASS"')
  [ "$n" = 4 ] || { echo "FAIL: PASS 4개가 아님($n개)"; return 1; }
  echo "OK: 원리 모형 4개 PASS"
}

lab_down() { echo "만든 리소스 없음(메모리 계산만)"; }
