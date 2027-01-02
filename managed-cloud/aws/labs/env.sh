# AWS LAB 공통 설정. 모든 AWS 강의는 셸마다 먼저 실행합니다.
#   source managed-cloud/aws/labs/env.sh
# 값을 바꾸려면 source 전에 export 하세요. 예: export AWS_REGION=ap-northeast-2

export AWS_REGION="${AWS_REGION:-us-east-1}"
export AWS_DEFAULT_REGION="$AWS_REGION"
export AWS_PAGER=""                        # 결과를 less로 열지 않음

# 실행마다 다른 이름을 쓰면 같은 계정에서 여러 번 실습해도 충돌하지 않습니다.
# 한 번 정한 LAB_ID는 파일에 저장해 두고 다음 셸에서 재사용합니다.
LAB_STATE="${LAB_STATE:-$HOME/.efl-aws-lab}"
if [ -z "${LAB_ID:-}" ]; then
  if [ -f "$LAB_STATE" ]; then
    LAB_ID=$(cat "$LAB_STATE")
  else
    LAB_ID="efl$(od -An -N3 -tx1 /dev/urandom | tr -d ' \n')"
    echo "$LAB_ID" > "$LAB_STATE"
  fi
fi
export LAB_ID
export PREFIX="$LAB_ID"
export TAG_KEY="Project" TAG_VALUE="efl-managed-cloud"

# --tags / --tag-specifications 에 넣을 공통 태그
export TAGS_KV="Key=$TAG_KEY,Value=$TAG_VALUE Key=LabId,Value=$LAB_ID"
tagspec() {  # tagspec <resource-type> [Name]  → --tag-specifications 값
  local name="${2:-$PREFIX-$1}"
  echo "ResourceType=$1,Tags=[{Key=$TAG_KEY,Value=$TAG_VALUE},{Key=LabId,Value=$LAB_ID},{Key=Name,Value=$name}]"
}

export ACCOUNT_ID
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text 2>/dev/null || echo "000000000000")

# 강의 사이에 이어 쓰는 ID(VPC, 서브넷 등)는 상태 파일에 저장하고 다음 셸에서 다시 읽습니다.
LAB_VARS="$LAB_STATE.vars"
[ -f "$LAB_VARS" ] && . "$LAB_VARS"
lab_save() {  # lab_save NAME VALUE
  export "$1=$2"
  grep -v "^export $1=" "$LAB_VARS" 2>/dev/null > "$LAB_VARS.tmp" || true
  echo "export $1='$2'" >> "$LAB_VARS.tmp" && mv "$LAB_VARS.tmp" "$LAB_VARS"
}

# 코드·JSON 같은 임시 파일을 두는 곳 (저장소 밖)
export LAB_DIR="${TMPDIR:-/tmp}/$LAB_ID"; mkdir -p "$LAB_DIR"

myip() { curl -s --max-time 5 https://checkip.amazonaws.com | tr -d '\n'; }

# 이 LAB 태그가 붙은 리소스 목록 (비용 확인·정리 전 점검)
lab_resources() {
  aws resourcegroupstaggingapi get-resources \
    --tag-filters "Key=LabId,Values=$LAB_ID" \
    --query 'ResourceTagMappingList[].ResourceARN' --output text | tr '\t' '\n'
}

echo "AWS LAB: region=$AWS_REGION account=$ACCOUNT_ID LAB_ID=$LAB_ID"

# ---- LAB 표준 함수 (foundations/lab-standard.md) -----------------------------
#   lab_up     자격 증명·리전 확인(리소스는 각 강의가 만듦)
#   lab_check  계정 호출 한 묶음(STS·EC2·태그 API)이 되는지 확인
#   lab_down   cleanup-services.sh → cleanup-scenarios.sh → cleanup.sh 순서로 정리 후 남은 태그 리소스 수
_AWS_LABS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

lab_up() {
  command -v aws > /dev/null || { echo "FAIL: aws CLI 없음"; return 1; }
  local arn
  arn=$(aws sts get-caller-identity --query Arn --output text 2>/dev/null) \
    || { echo "FAIL: AWS 자격 증명 없음 — aws configure sso 후 aws sso login"; return 1; }
  ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
  echo "AWS LAB: $arn region=$AWS_REGION LAB_ID=$LAB_ID"
}

lab_check() {
  aws sts get-caller-identity > /dev/null 2>&1 || { echo "FAIL: STS 호출 실패(자격 증명 만료?)"; return 1; }
  aws ec2 describe-availability-zones --query 'AvailabilityZones[0].ZoneName' --output text > /dev/null 2>&1 \
    || { echo "FAIL: $AWS_REGION EC2 API 호출 실패"; return 1; }
  aws resourcegroupstaggingapi get-resources --max-items 1 > /dev/null 2>&1 \
    || { echo "FAIL: 태그 API 호출 실패(lab_resources·정리에 필요)"; return 1; }
  echo "OK: 계정 $ACCOUNT_ID, $AWS_REGION EC2·태그 API 호출 가능"
}

lab_down() {
  bash "$_AWS_LABS/cleanup-services.sh" --yes
  bash "$_AWS_LABS/cleanup-scenarios.sh" --yes
  bash "$_AWS_LABS/cleanup.sh" --yes
  echo "남은 LabId=$LAB_ID 태그 리소스: $(lab_resources 2>/dev/null | grep -c .)개 (태그 API 반영에 몇 분 걸릴 수 있음)"
}
