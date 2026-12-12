# Databricks LAB 환경 — 저장소 루트에서: source data-processing/databricks/labs/env.sh
# 규격: foundations/lab-standard.md (lab_up / lab_down / lab_check)
#
# 내 PC 한 대에 Databricks의 세 층을 작게 띄웁니다(비용 $0, 계정 불필요).
#   컨트롤 플레인 역할  Unity Catalog OSS 서버 컨테이너 efl-dbx-uc (127.0.0.1:18080, 권한 검사 켬)
#   컴퓨트 플레인 역할  Spark Connect 서버 프로세스 (127.0.0.1:15002) = SQL 웨어하우스·클러스터 자리
#                       Spark 4.1.1 + Delta Lake 4.2.0 (Databricks Runtime 18 LTS와 같은 Delta 버전)
#   스토리지 역할       lab-workspaces/databricks/{warehouse,storage} 폴더 = 클라우드 객체 스토리지 자리
#
#   lab_up      Java 확인 → venv 설치 → UC 컨테이너 → Spark Connect 서버 기동 (두 번 불러도 안전)
#   lab_check   Delta 테이블 쓰기·읽기와 UC 카탈로그 main 조회
#   lab_down    서버·컨테이너·작업 폴더·venv 삭제
#   dsql [--as EMAIL] [--param k=v] ["SQL;" | < 파일]   SQL 실행(노트북·SQL 편집기 자리). sql 블록은 dsql로 실행
#   dpy 파일.py                                       venv python(Spark Connect 클라이언트)
#   dlog 테이블폴더 [버전]                             _delta_log 커밋 요약
#   ucapi [--as EMAIL] METHOD 경로 [JSON]              UC REST API(/api/2.1/unity-catalog/…) 호출, 기본 관리자
#   uc_user EMAIL                                     UC 사용자 등록(SCIM)
#   dbx_tbl 스키마.테이블                              spark_catalog 관리형 테이블의 폴더 경로 출력
#   dprof                                             마지막 쿼리의 스캔 지표(읽은 파일·바이트·행) = 쿼리 프로필 자리
# Java가 없으면: Ubuntu  sudo apt-get install -y openjdk-21-jre-headless python3-venv
#                Amazon Linux  sudo dnf install -y java-21-amazon-corretto-headless

DBX_HOME=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
DBX_REPO=$(cd "$DBX_HOME/../.." && pwd)
DBX_PYSPARK=${VERSION_PYSPARK:-4.1.1}
DBX_DELTA=${VERSION_DELTA_SPARK:-4.2.0}
DBX_UC_IMAGE=unitycatalog/unitycatalog:v0.4.0
DBX_UC_SPARK=${VERSION_UNITYCATALOG_SPARK:-0.4.1}
DBX_VENV=$DBX_REPO/lab-workspaces/databricks-venv
DBX_WORK=$DBX_REPO/lab-workspaces/databricks
export DBX_WH=$DBX_WORK/warehouse        # spark_catalog 관리형 테이블 폴더
export DBX_STORAGE=$DBX_WORK/storage     # 외부 테이블·수집 원본 파일 폴더
export DBX_UC_KEYS=$DBX_WORK/uc-keys
export DBX_UC=http://127.0.0.1:18080
export DBX_REMOTE=sc://127.0.0.1:15002
if docker info > /dev/null 2>&1; then DBX_DOCKER="docker"; else DBX_DOCKER="sudo docker"; fi

dpy() { "$DBX_VENV/bin/python" "$@"; }
dsql() { dpy "$DBX_HOME/labs/dbx.py" sql "$@"; }
dlog() { python3 "$DBX_HOME/labs/dbx.py" log "$@"; }
dbx_tbl() { echo "$DBX_WH/${1%%.*}.db/${1#*.}"; }
dprof() { python3 "$DBX_HOME/labs/dbx.py" profile; }

_dbx_java_major() { "${1:-java}" -version 2>&1 | awk -F'"' '/version/ {split($2, v, "."); print v[1]; exit}'; }
case $(_dbx_java_major) in
  17|21) ;;
  *) for _j in "${JAVA_HOME_21_X64:-}" "${JAVA_HOME_17_X64:-}" /usr/lib/jvm/*-21-* /usr/lib/jvm/*-17-*; do
       if [ -n "$_j" ] && [ -x "$_j/bin/java" ]; then export JAVA_HOME=$_j PATH=$_j/bin:$PATH; break; fi
     done; unset _j ;;
esac

_dbx_admin_token() { $DBX_DOCKER exec efl-dbx-uc cat etc/conf/token.txt 2> /dev/null; }

ucapi() {
  local tok
  if [ "$1" = "--as" ]; then tok=$(dpy "$DBX_HOME/labs/dbx.py" token "$2"); shift 2; else tok=$(_dbx_admin_token); fi
  local method=$1 path=$2 body=${3:-}
  case $path in /api/*) ;; *) path=/api/2.1/unity-catalog/$path ;; esac
  curl -s --noproxy '*' -X "$method" "$DBX_UC$path" -H "Authorization: Bearer $tok" \
    -H 'Content-Type: application/json' ${body:+-d "$body"} | jq -c .
}

uc_user() {
  curl -s --noproxy '*' -X POST "$DBX_UC/api/1.0/unity-control/scim2/Users" \
    -H "Authorization: Bearer $(_dbx_admin_token)" -H 'Content-Type: application/scim+json' \
    -d "{\"schemas\":[\"urn:ietf:params:scim:schemas:core:2.0:User\"],\"displayName\":\"${1%@*}\",\"emails\":[{\"value\":\"$1\",\"primary\":true}]}" \
    | jq -r 'if type == "string" then fromjson else . end
             | if .emails or ((.detail // "") | test("already exists")) then "사용자 준비됨: '"$1"'" else "FAIL: \(.detail // .message)" end'
}

_dbx_wait() {  # _dbx_wait 설명 초 명령...
  local what=$1 secs=$2; shift 2
  for _ in $(seq 1 "$secs"); do "$@" > /dev/null 2>&1 && return 0; sleep 1; done
  echo "FAIL: $what 준비 안 됨(${secs}초)"; return 1
}
_dbx_uc_ready() { curl -s --noproxy '*' -o /dev/null -w '%{http_code}' "$DBX_UC/api/2.1/unity-catalog/catalogs" | grep -q 401; }
_dbx_connect_ready() { (echo > /dev/tcp/127.0.0.1/15002) 2> /dev/null; }

lab_up() {
  local jv
  jv=$(_dbx_java_major)
  case $jv in 17|21) ;; *) echo "FAIL: Java 17 또는 21 필요(현재: ${jv:-없음})"; return 1 ;; esac
  command -v jq > /dev/null || { echo "FAIL: jq 필요"; return 1; }
  mkdir -p "$DBX_WH" "$DBX_STORAGE" "$DBX_UC_KEYS"
  # 1) 클라이언트·서버 공용 venv
  [ -x "$DBX_VENV/bin/python" ] || python3 -m venv "$DBX_VENV" || { echo "FAIL: venv 생성 실패"; return 1; }
  [ "$(dpy -c 'import pyspark, delta; print(pyspark.__version__)' 2> /dev/null)" = "$DBX_PYSPARK" ] || \
    dpy -m pip install -q --disable-pip-version-check "pyspark[connect]==$DBX_PYSPARK" "delta-spark==$DBX_DELTA" \
      "cryptography==51.0.1" || { echo "FAIL: pip 설치 실패"; return 1; }
  # 2) 컨트롤 플레인: Unity Catalog OSS (권한 검사 켬)
  if ! $DBX_DOCKER ps -q --filter name=^efl-dbx-uc$ | grep -q .; then
    $DBX_DOCKER rm -f efl-dbx-uc > /dev/null 2>&1
    $DBX_DOCKER run -d --name efl-dbx-uc --label efl.course=databricks -p 127.0.0.1:18080:8080 \
      --entrypoint sh "$DBX_UC_IMAGE" -c \
      "sed -i 's/^server.authorization=disable/server.authorization=enable/' etc/conf/server.properties && exec ./bin/start-uc-server" \
      > /dev/null || { echo "FAIL: UC 컨테이너 시작 실패"; return 1; }
  fi
  _dbx_wait "Unity Catalog" 90 _dbx_uc_ready || return 1
  $DBX_DOCKER cp efl-dbx-uc:/home/unitycatalog/etc/conf/private_key.der "$DBX_UC_KEYS/" > /dev/null
  $DBX_DOCKER cp efl-dbx-uc:/home/unitycatalog/etc/conf/key_id.txt "$DBX_UC_KEYS/" > /dev/null
  chmod 600 "$DBX_UC_KEYS"/*
  ucapi GET catalogs/main | grep -q '"name":"main"' || ucapi POST catalogs '{"name":"main","comment":"LAB 기본 카탈로그"}' > /dev/null
  # 3) 컴퓨트 플레인: Spark Connect 서버(Delta + UC 커넥터). 처음 한 번 Maven에서 jar 약 90MB를 받습니다
  if ! _dbx_connect_ready; then
    local sh_home
    sh_home=$(dpy -c 'import pyspark, os; print(os.path.dirname(pyspark.__file__))')
    (SPARK_LOCAL_IP=127.0.0.1 PYSPARK_PYTHON="$DBX_VENV/bin/python" setsid nohup "$sh_home/bin/spark-submit" \
      --class org.apache.spark.sql.connect.service.SparkConnectServer --master 'local[2]' \
      --driver-memory 2g \
      --packages "io.delta:delta-spark_2.13:$DBX_DELTA,io.unitycatalog:unitycatalog-spark_2.13:$DBX_UC_SPARK" \
      --conf spark.sql.extensions=io.delta.sql.DeltaSparkSessionExtension \
      --conf spark.sql.catalog.spark_catalog=org.apache.spark.sql.delta.catalog.DeltaCatalog \
      --conf spark.sql.catalog.main=io.unitycatalog.spark.UCSingleCatalog \
      --conf spark.sql.catalog.main.uri="$DBX_UC" \
      --conf spark.sql.catalog.main.token="$(_dbx_admin_token)" \
      --conf spark.sql.warehouse.dir="$DBX_WH" \
      --conf spark.sql.session.timeZone=UTC \
      --conf spark.ui.port=4040 \
      --conf spark.connect.grpc.binding.address=127.0.0.1 \
      --conf spark.connect.grpc.binding.port=15002 \
      > "$DBX_WORK/connect.log" 2>&1 < /dev/null &)
  fi
  _dbx_wait "Spark Connect" 240 _dbx_connect_ready || { tail -5 "$DBX_WORK/connect.log"; return 1; }
  dsql "SELECT 'Spark ' || version() AS engine" | tail -1 | cut -d' ' -f1-2
  echo "Unity Catalog: $DBX_UC (컨테이너 efl-dbx-uc), 저장 폴더: lab-workspaces/databricks/"
}

lab_check() {
  local out
  out=$(dsql "CREATE SCHEMA IF NOT EXISTS lab_check;
CREATE OR REPLACE TABLE lab_check.ping (id INT) USING DELTA;
INSERT INTO lab_check.ping VALUES (1), (2);
SELECT count(*) AS n FROM lab_check.ping;
DROP SCHEMA lab_check CASCADE;
SHOW CATALOGS;" 2>&1)
  echo "$out" | grep -qx '2' || { echo "FAIL: Delta 쓰기·읽기 실패"; echo "$out" | tail -5; return 1; }
  ucapi GET catalogs | grep -q '"name":"main"' || { echo "FAIL: UC 카탈로그 main 없음"; return 1; }
  echo "OK: Delta 테이블 쓰기·읽기, UC 카탈로그 main 응답"
}

lab_down() {
  pkill -f 'SparkConnectServer.*grpc.binding.port=15002' 2> /dev/null && sleep 2
  $DBX_DOCKER ps -aq --filter label=efl.course=databricks | xargs -r $DBX_DOCKER rm -f > /dev/null
  rm -rf "$DBX_WORK" "$DBX_VENV"
  echo "남은 것: 컨테이너 $($DBX_DOCKER ps -aq --filter label=efl.course=databricks | wc -l)개, 폴더 $(ls -d "$DBX_WORK" "$DBX_VENV" 2> /dev/null | wc -l)개"
}

# ---------------------------------------------------------------- 선택: 실제 Databricks 작업 공간
# Free Edition(무료) 또는 회사 학습용 작업 공간에서 같은 SQL을 돌릴 때만 씁니다. Databricks CLI 로그인 필요.
#   export DATABRICKS_WAREHOUSE_ID=<SQL 웨어하우스 ID>
#   dbx_cloud_sql "SQL"   Statement Execution API로 한 문장 실행, 결과 행을 JSON으로 출력
#   dbx_cloud_stop        웨어하우스 정지(유료 작업 공간의 과금 중단)
dbx_cloud_sql() {
  databricks api post /api/2.0/sql/statements --json "$(jq -nc \
    --arg w "$DATABRICKS_WAREHOUSE_ID" --arg s "$1" \
    '{warehouse_id: $w, statement: $s, wait_timeout: "30s"}')" \
    | jq -c '{state: .status.state, error: .status.error.message, rows: .result.data_array}'
}
dbx_cloud_stop() {
  databricks warehouses stop "$DATABRICKS_WAREHOUSE_ID" > /dev/null 2>&1
  databricks warehouses get "$DATABRICKS_WAREHOUSE_ID" | jq -r '"warehouse \(.name): \(.state)"'
}
