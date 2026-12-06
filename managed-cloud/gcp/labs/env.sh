# GCP LAB 공통 설정. 모든 GCP 강의는 셸마다 먼저 실행합니다.
#   source managed-cloud/gcp/labs/env.sh
# 값을 바꾸려면 source 전에 export 하세요. 예: export REGION=asia-northeast3 ZONE=asia-northeast3-a

export REGION="${REGION:-us-central1}"
export ZONE="${ZONE:-us-central1-a}"

LAB_STATE="${LAB_STATE:-$HOME/.efl-gcp-lab}"
if [ -z "${LAB_ID:-}" ]; then
  if [ -f "$LAB_STATE" ]; then LAB_ID=$(cat "$LAB_STATE")
  else LAB_ID="efl$(od -An -N3 -tx1 /dev/urandom | tr -d ' \n')"; echo "$LAB_ID" > "$LAB_STATE"; fi
fi
export LAB_ID PREFIX="$LAB_ID"

# 강의 사이에 이어 쓰는 값은 상태 파일에 저장
LAB_VARS="$LAB_STATE.vars"
[ -f "$LAB_VARS" ] && . "$LAB_VARS"
lab_save() {  # lab_save NAME VALUE
  export "$1=$2"
  grep -v "^export $1=" "$LAB_VARS" 2>/dev/null > "$LAB_VARS.tmp" || true
  echo "export $1='$2'" >> "$LAB_VARS.tmp" && mv "$LAB_VARS.tmp" "$LAB_VARS"
}

# 실습 전용 프로젝트. 코스 끝에 프로젝트를 지우면 안의 리소스가 모두 정리됩니다.
export PROJECT="${PROJECT:-$LAB_ID-lab}"
export LABELS="project=efl-managed-cloud,labid=$LAB_ID"
export CLOUDSDK_CORE_PROJECT="$PROJECT"       # gcloud 기본 프로젝트
export CLOUDSDK_COMPUTE_REGION="$REGION" CLOUDSDK_COMPUTE_ZONE="$ZONE"

myip() { curl -s --max-time 5 https://checkip.amazonaws.com | tr -d '\n'; }
token() { gcloud auth print-access-token; }

# 이 프로젝트에 남아 있는 리소스 (Cloud Asset API, 무료)
lab_resources() {
  gcloud asset search-all-resources --scope="projects/$PROJECT" \
    --format="table(assetType.basename(), name.basename(), location)" 2>/dev/null \
    | grep -vE 'Service$|ServiceAccount|Role$|Bucket.*_cloudbuild' || true
}

echo "GCP LAB: project=$PROJECT region=$REGION zone=$ZONE LAB_ID=$LAB_ID billing=${BILLING_ACCOUNT:-미설정}"

# ---- LAB 표준 함수 (foundations/lab-standard.md) -----------------------------
#   lab_up     로그인·결제 계정 확인(프로젝트는 00강이 만듦)
#   lab_check  토큰 발급과, 프로젝트가 있으면 Compute API 호출 확인
#   lab_down   실습 프로젝트 삭제(안의 리소스 전부 종료, 30일 뒤 완전 삭제)
lab_up() {
  command -v gcloud > /dev/null || { echo "FAIL: gcloud CLI 없음"; return 1; }
  local acct
  acct=$(gcloud config get-value account 2>/dev/null)
  [ -n "$acct" ] || { echo "FAIL: gcloud 로그인 안 됨 — gcloud auth login"; return 1; }
  [ -n "${BILLING_ACCOUNT:-}" ] || echo "주의: BILLING_ACCOUNT 미설정(00강에서 프로젝트에 결제 계정을 연결할 때 필요)"
  echo "GCP LAB: account=$acct project=$PROJECT region=$REGION LAB_ID=$LAB_ID"
}

lab_check() {
  gcloud auth print-access-token > /dev/null 2>&1 || { echo "FAIL: 액세스 토큰 발급 실패(gcloud auth login)"; return 1; }
  if gcloud projects describe "$PROJECT" --format='value(lifecycleState)' 2>/dev/null | grep -q ACTIVE; then
    gcloud compute regions describe "$REGION" --format='value(name)' > /dev/null 2>&1 \
      || { echo "FAIL: $PROJECT 에서 Compute API 호출 실패(API 사용 설정·결제 연결 확인)"; return 1; }
    echo "OK: 토큰 발급, 프로젝트 $PROJECT ACTIVE, Compute API 호출 가능"
  else
    echo "OK: 토큰 발급 (프로젝트 $PROJECT 는 아직 없음 — 00강에서 만듦)"
  fi
}

lab_down() {
  if gcloud projects describe "$PROJECT" --format='value(lifecycleState)' 2>/dev/null | grep -q ACTIVE; then
    gcloud projects delete "$PROJECT" --quiet
  fi
  echo "프로젝트 $PROJECT 상태: $(gcloud projects describe "$PROJECT" --format='value(lifecycleState)' 2>/dev/null || echo 없음)"
  echo "예산은 결제 계정 소속이라 남습니다(gcloud billing budgets list)."
}
