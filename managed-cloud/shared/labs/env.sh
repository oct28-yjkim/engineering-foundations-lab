# 관리형 클라우드 공통 LAB 환경. 저장소 루트의 bash에서 불러옵니다.
#   source managed-cloud/shared/labs/env.sh
#   lab_up     설치된 CLI(aws·gcloud·az)와 버전 확인
#   lab_check  check_cli.py로 세 클라우드 강의의 CLI 인자 해석 검사(계정·요금 없음, 10분 이상)
#   lab_down   만든 리소스 없음
# 규격: foundations/lab-standard.md
_MC_SHARED_LABS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

lab_up() {
  local found=0
  command -v aws > /dev/null && { aws --version 2>&1 | head -1; found=$((found + 1)); }
  command -v gcloud > /dev/null && { gcloud version 2>/dev/null | head -1; found=$((found + 1)); }
  command -v az > /dev/null && { az version --query '"azure-cli"' -o tsv 2>/dev/null | sed 's/^/azure-cli /'; found=$((found + 1)); }
  [ "$found" -gt 0 ] || { echo "FAIL: aws·gcloud·az 중 설치된 CLI가 없음"; return 1; }
  echo "CLI ${found}개 확인(없는 CLI의 명령은 검사에서 SKIP)"
}

lab_check() {
  local out
  out=$(python3 "$_MC_SHARED_LABS/check_cli.py" 2>&1)
  echo "$out" | tail -1
  echo "$out" | grep -q '문법 오류 0개' || { echo "$out" | grep '^FAIL' | head -5; echo "FAIL: CLI 문법 오류가 있음"; return 1; }
  echo "OK: 강의 CLI 호출 문법 오류 0개"
}

lab_down() { echo "만든 리소스 없음(가짜 자격 증명·로컬 검사)"; }
