# Databricks LAB 환경 — 저장소 루트에서: source data-processing/databricks/labs/env.sh
# 규격: foundations/lab-standard.md (lab_up / lab_down / lab_check)
# 비용 발생: SQL warehouse 사용 시간만큼 DBU 과금. 허가된 학습 workspace에서만 실행합니다.
#
# 준비(학습자가 직접): Databricks CLI 0.2xx 이상 설치·로그인, 그리고
#   export DATABRICKS_WAREHOUSE_ID=<학습용 SQL warehouse ID>
#   export EFL_DBX_TABLE=<catalog>.<schema>.efl_dbx_<실행이름>   # delta-contract.sql의 lab_table
#
#   lab_up      CLI 로그인 확인 + warehouse 시작(이미 켜져 있으면 그대로)
#   lab_check   warehouse에서 SELECT 1 실행
#   lab_down    EFL_DBX_TABLE 테이블 삭제(efl_dbx_ 이름만) + warehouse 정지
#   dbx_sql "SQL"   Statement Execution API로 한 문장 실행, 결과 행을 JSON으로 출력

dbx_sql() {
  databricks api post /api/2.0/sql/statements --json "$(jq -nc \
    --arg w "$DATABRICKS_WAREHOUSE_ID" --arg s "$1" \
    '{warehouse_id: $w, statement: $s, wait_timeout: "30s"}')" \
    | jq -c '{state: .status.state, error: .status.error.message, rows: .result.data_array}'
}

_dbx_ready() {
  command -v databricks > /dev/null || { echo "FAIL: databricks CLI 없음"; return 1; }
  databricks current-user me > /dev/null 2>&1 || { echo "FAIL: databricks auth login 필요"; return 1; }
  [ -n "$DATABRICKS_WAREHOUSE_ID" ] || { echo "FAIL: DATABRICKS_WAREHOUSE_ID 미설정"; return 1; }
}

lab_up() {
  _dbx_ready || return 1
  databricks warehouses start "$DATABRICKS_WAREHOUSE_ID" > /dev/null 2>&1
  databricks warehouses get "$DATABRICKS_WAREHOUSE_ID" | jq -r '"warehouse \(.name): \(.state)"'
}

lab_check() {
  _dbx_ready || return 1
  local out
  out=$(dbx_sql "SELECT 1 AS ok")
  echo "$out" | jq -e '.state == "SUCCEEDED" and .rows[0][0] == "1"' > /dev/null \
    || { echo "FAIL: SELECT 1 실패 $out"; return 1; }
  echo "OK: warehouse $DATABRICKS_WAREHOUSE_ID 응답"
}

lab_down() {
  _dbx_ready || return 1
  if [[ ${EFL_DBX_TABLE:-} =~ ^[A-Za-z_][A-Za-z0-9_]*\.[A-Za-z_][A-Za-z0-9_]*\.efl_dbx_[A-Za-z0-9_]+$ ]]; then
    dbx_sql "DROP TABLE IF EXISTS $EFL_DBX_TABLE"
  fi
  databricks warehouses stop "$DATABRICKS_WAREHOUSE_ID" > /dev/null 2>&1
  databricks warehouses get "$DATABRICKS_WAREHOUSE_ID" | jq -r '"warehouse \(.name): \(.state)"'
}
