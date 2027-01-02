# Azure LAB 공통 설정. 모든 Azure 강의는 셸마다 먼저 실행합니다.
#   source managed-cloud/azure/labs/env.sh
# 값을 바꾸려면 source 전에 export 하세요. 예: export LOCATION=koreacentral

export LOCATION="${LOCATION:-eastus}"

LAB_STATE="${LAB_STATE:-$HOME/.efl-azure-lab}"
if [ -z "${LAB_ID:-}" ]; then
  if [ -f "$LAB_STATE" ]; then LAB_ID=$(cat "$LAB_STATE")
  else LAB_ID="efl$(od -An -N3 -tx1 /dev/urandom | tr -d ' \n')"; echo "$LAB_ID" > "$LAB_STATE"; fi
fi
export LAB_ID PREFIX="$LAB_ID"

LAB_VARS="$LAB_STATE.vars"
[ -f "$LAB_VARS" ] && . "$LAB_VARS"
lab_save() {  # lab_save NAME VALUE
  export "$1=$2"
  grep -v "^export $1=" "$LAB_VARS" 2>/dev/null > "$LAB_VARS.tmp" || true
  echo "export $1='$2'" >> "$LAB_VARS.tmp" && mv "$LAB_VARS.tmp" "$LAB_VARS"
}

# 실습 전용 리소스 그룹. 코스 끝에 RG를 지우면 안의 리소스가 모두 정리됩니다.
export RG="${RG:-$PREFIX-rg}"
export TAGS="project=efl-managed-cloud labid=$LAB_ID"     # --tags $TAGS (따옴표 없이)
export SUB_ID
SUB_ID=$(az account show --query id -o tsv 2>/dev/null || echo "00000000-0000-0000-0000-000000000000")
export AZURE_CORE_ONLY_SHOW_ERRORS=true

myip() { curl -s --max-time 5 https://checkip.amazonaws.com | tr -d '\n'; }

# 이 LAB 태그가 붙은 리소스 (구독 전체: AKS가 만든 MC_ 리소스 그룹 포함)
lab_resources() {
  az resource list --tag "labid=$LAB_ID" --query '[].{name:name, type:type, rg:resourceGroup}' -o table
  az resource list --resource-group "$RG" --query '[].{name:name, type:type}' -o table 2>/dev/null
}

echo "Azure LAB: subscription=$SUB_ID location=$LOCATION rg=$RG LAB_ID=$LAB_ID"

# ---- LAB 표준 함수 (foundations/lab-standard.md) -----------------------------
#   lab_up     로그인·구독 확인(리소스 그룹은 00강이 만듦)
#   lab_check  구독에서 리소스 그룹 목록 호출이 되는지 확인
#   lab_down   NSG 흐름 로그(RG 밖) → 리소스 그룹 삭제, 남은 그룹 목록
lab_up() {
  command -v az > /dev/null || { echo "FAIL: az CLI 없음"; return 1; }
  az account show > /dev/null 2>&1 || { echo "FAIL: az 로그인 안 됨 — az login"; return 1; }
  SUB_ID=$(az account show --query id -o tsv)
  echo "Azure LAB: subscription=$SUB_ID location=$LOCATION rg=$RG LAB_ID=$LAB_ID"
}

lab_check() {
  az group list --query 'length(@)' -o tsv > /dev/null 2>&1 || { echo "FAIL: 리소스 그룹 목록 호출 실패(권한·로그인 확인)"; return 1; }
  az provider show -n Microsoft.Compute --query registrationState -o tsv 2>/dev/null | grep -q Registered \
    || { echo "FAIL: Microsoft.Compute 공급자 미등록(00강의 provider register)"; return 1; }
  echo "OK: 구독 $SUB_ID 호출 가능, Compute 공급자 등록됨"
}

lab_down() {
  az network watcher flow-log delete --location "$LOCATION" -n "$PREFIX-vnet-flow" 2>/dev/null || true
  if [ "$(az group exists --name "$RG" 2>/dev/null)" = "true" ]; then
    az group delete --name "$RG" --yes
  fi
  echo "남은 LAB 리소스 그룹: $(az group list --query "[?starts_with(name,'$PREFIX') || starts_with(name,'MC_$PREFIX')].name" -o tsv 2>/dev/null | grep -c .)개"
  echo "예산은 구독 소속이라 남습니다(az consumption budget list)."
}
