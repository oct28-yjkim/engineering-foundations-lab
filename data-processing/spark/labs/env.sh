# Spark LAB 환경 — 저장소 루트에서: source data-processing/spark/labs/env.sh
# 규격: foundations/lab-standard.md (lab_up / lab_down / lab_check)
#   lab_up         Java 17/21 확인(기본 java가 다르면 source 때 설치된 21·17로 JAVA_HOME 전환)
#                  + 격리 venv에 PySpark 4.3.0과 Connect·pandas UDF 의존성 설치(이미 있으면 그대로)
#   lab_check      spark_runner.py --lab all: local[2] 배치 집계·조인과 file 스트리밍 재시작 정답 비교
#   lab_down       아래 함수가 띄운 프로세스를 멈추고 venv와 lab-workspaces/spark 실행 폴더 삭제
#   spy            표준 입력의 PySpark 코드를 실행(labs/lab_session.py import 가능, JVM 로그는 파일로)
#   sparkpy        준비된 venv의 python
#   cluster_up / cluster_down    standalone master 1 + worker 2 (127.0.0.1:7077, 웹 UI 8080·8081·8082)
#   connect_up / connect_down    Spark Connect 서버 (127.0.0.1:15002)
#   history_up / history_down    History Server (127.0.0.1:18080, 이벤트 로그 $SPARK_EVENTS)
# Java가 없으면: Ubuntu  sudo apt-get install -y openjdk-17-jre-headless python3-venv
#                Amazon Linux  sudo dnf install -y java-17-amazon-corretto-headless

SPARK_LAB_HOME=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
SPARK_REPO=$(cd "$SPARK_LAB_HOME/../.." && pwd)
PYSPARK_VERSION=${VERSION_PYSPARK:-4.3.0}
SPARK_VENV=$SPARK_REPO/lab-workspaces/spark-venv
SPARK_RUNS=$SPARK_REPO/lab-workspaces/spark
SPARK_EVENTS=$SPARK_RUNS/events

sparkpy() { "$SPARK_VENV/bin/python" "$@"; }

# 강의 블록용: 표준 입력의 PySpark 코드를 실행합니다. labs/lab_session.py를 import 할 수 있고,
# JVM 시작 로그(stderr)는 $SPARK_RUNS/spy-stderr.log로 보냅니다. 실패하면 그 끝부분을 보여 줍니다.
spy() {
  mkdir -p "$SPARK_RUNS"
  PYTHONPATH="$SPARK_LAB_HOME/labs${PYTHONPATH:+:$PYTHONPATH}" SPARK_RUNS="$SPARK_RUNS" PYTHONUNBUFFERED=1 \
    "$SPARK_VENV/bin/python" - "$@" 2>"$SPARK_RUNS/spy-stderr.log"
  local rc=$?
  [ $rc -eq 0 ] || { echo "FAIL: exit $rc (stderr 끝부분)"; grep -v -E '^(Picked up|WARNING: Using incubator)' "$SPARK_RUNS/spy-stderr.log" | tail -15; }
  return $rc
}

_spark_java_major() { "${1:-java}" -version 2>&1 | awk -F'"' '/version/ {split($2, v, "."); print v[1]; exit}'; }
# 기본 java가 17/21이 아니면(예: GitHub ubuntu-latest 기본 Java 25) 설치된 21·17을 찾아 JAVA_HOME으로 씀
case $(_spark_java_major) in
  17|21) ;;
  *) for _j in "${JAVA_HOME_21_X64:-}" "${JAVA_HOME_17_X64:-}" /usr/lib/jvm/*-21-* /usr/lib/jvm/*-17-*; do
       if [ -n "$_j" ] && [ -x "$_j/bin/java" ]; then export JAVA_HOME=$_j PATH=$_j/bin:$PATH; break; fi
     done; unset _j ;;
esac

lab_up() {
  local jv
  jv=$(_spark_java_major)
  case $jv in 17|21) ;; *) echo "FAIL: Java 17 또는 21 필요(현재: ${jv:-없음})"; return 1 ;; esac
  [ -x "$SPARK_VENV/bin/python" ] || python3 -m venv "$SPARK_VENV" || { echo "FAIL: venv 생성 실패"; return 1; }
  [ "$(sparkpy -c 'import pyspark, pyarrow, grpc; print(pyspark.__version__)' 2>/dev/null)" = "$PYSPARK_VERSION" ] || \
    sparkpy -m pip install -q --disable-pip-version-check "pyspark[connect]==$PYSPARK_VERSION" "pandas<3" \
      || { echo "FAIL: pyspark 설치 실패"; return 1; }
  mkdir -p "$SPARK_RUNS" "$SPARK_EVENTS"
  echo "Java $jv, PySpark $(sparkpy -c 'import pyspark; print(pyspark.__version__)')"
}

lab_check() {
  local out
  [ -x "$SPARK_VENV/bin/python" ] || lab_up >/dev/null || return 1
  out=$(sparkpy "$SPARK_LAB_HOME/labs/spark_runner.py" --lab all 2>&1)
  echo "$out" | grep -q '"status": "PASS"' || { echo "FAIL: spark_runner 실패"; echo "$out" | tail -8; return 1; }
  echo "OK: spark_runner --lab all PASS"
}

# ---- 별도 프로세스(standalone 클러스터 · Connect · History Server) ----
_spark_home() { "$SPARK_VENV/bin/python" -c 'import pyspark, os; print(os.path.dirname(pyspark.__file__))'; }
_spark_daemon_env() {
  export SPARK_HOME=$(_spark_home) SPARK_CONF_DIR=$SPARK_RUNS/conf-empty \
         SPARK_LOG_DIR=$SPARK_RUNS/logs SPARK_PID_DIR=$SPARK_RUNS/pids PYSPARK_PYTHON=$SPARK_VENV/bin/python
  mkdir -p "$SPARK_CONF_DIR" "$SPARK_LOG_DIR" "$SPARK_PID_DIR"
}
_wait_http() {  # _wait_http URL 초
  local i
  for i in $(seq 1 "${2:-30}"); do curl -sf --noproxy '*' -o /dev/null "$1" && return 0; sleep 1; done
  echo "FAIL: $1 응답 없음"; return 1
}
_start_bg() {  # _start_bg 이름 명령...  (pid는 $SPARK_RUNS/pids/이름.pid)
  local name=$1; shift
  ( _spark_daemon_env; nohup "$@" > "$SPARK_LOG_DIR/$name.log" 2>&1 < /dev/null & echo $! > "$SPARK_PID_DIR/$name.pid" )
}
_stop_bg() {
  local f
  for f in "$@"; do
    f=$SPARK_RUNS/pids/$f.pid
    [ -f "$f" ] && { kill "$(cat "$f")" 2>/dev/null; rm -f "$f"; }
  done
  return 0
}

cluster_up() {
  _spark_daemon_env
  if ! curl -sf --noproxy '*' -o /dev/null http://127.0.0.1:8080/json/; then
    _start_bg master "$SPARK_HOME/bin/spark-class" org.apache.spark.deploy.master.Master \
      --host 127.0.0.1 --port 7077 --webui-port 8080
    _wait_http http://127.0.0.1:8080/json/ 40 || return 1
    local i
    for i in 1 2; do
      _start_bg "worker$i" "$SPARK_HOME/bin/spark-class" org.apache.spark.deploy.worker.Worker \
        --host 127.0.0.1 --cores 1 --memory 1g --webui-port "808$i" --work-dir "$SPARK_RUNS/worker$i" \
        spark://127.0.0.1:7077
    done
  fi
  for i in $(seq 1 40); do
    [ "$(curl -s --noproxy '*' http://127.0.0.1:8080/json/ | jq .aliveworkers)" = 2 ] && { echo "master ALIVE, workers 2"; return 0; }
    sleep 1
  done
  echo "FAIL: worker 2개가 붙지 않음"; return 1
}
cluster_down() { _stop_bg worker1 worker2 master; sleep 1; echo "standalone 프로세스: $(pgrep -fc 'deploy\.(master|worker)\.' || true)"; }

connect_up() {
  _spark_daemon_env
  [ -f "$SPARK_PID_DIR/connect.pid" ] && kill -0 "$(cat "$SPARK_PID_DIR/connect.pid")" 2>/dev/null && { echo "connect 이미 실행 중"; return 0; }
  _start_bg connect "$SPARK_HOME/bin/spark-submit" --class org.apache.spark.sql.connect.service.SparkConnectServer \
    --name connect-server --master 'local[2]' \
    --conf spark.connect.grpc.binding.address=127.0.0.1 --conf spark.ui.enabled=false spark-internal
  local i
  for i in $(seq 1 40); do
    grep -q "Spark Connect server started" "$SPARK_LOG_DIR/connect.log" 2>/dev/null && { echo "connect 서버 127.0.0.1:15002"; return 0; }
    sleep 1
  done
  echo "FAIL: connect 서버 시작 안 됨"; tail -5 "$SPARK_LOG_DIR/connect.log"; return 1
}
connect_down() { _stop_bg connect; sleep 1; echo "connect 프로세스: $(pgrep -fc 'SparkConnectServer' || true)"; }
# Connect 클라이언트(gRPC)는 프록시 변수를 따르므로 로컬 서버에 붙을 때는 지웁니다.
cpy() ( unset https_proxy HTTPS_PROXY http_proxy HTTP_PROXY grpc_proxy SPARK_HOME; spy "$@" )

history_up() {
  _spark_daemon_env; mkdir -p "$SPARK_EVENTS"
  curl -sf --noproxy '*' -o /dev/null http://127.0.0.1:18080/api/v1/applications && { echo "history 이미 실행 중"; return 0; }
  _start_bg history "$SPARK_HOME/bin/spark-class" \
    -Dspark.history.fs.logDirectory="file://$SPARK_EVENTS" -Dspark.history.fs.update.interval=1s \
    -Dspark.history.ui.port=18080 org.apache.spark.deploy.history.HistoryServer
  _wait_http http://127.0.0.1:18080/api/v1/applications 40 && echo "history 서버 127.0.0.1:18080"
}
history_down() { _stop_bg history; sleep 1; echo "history 프로세스: $(pgrep -fc 'HistoryServer' || true)"; }

lab_down() {
  _stop_bg connect history worker1 worker2 master
  rm -rf "$SPARK_VENV" "$SPARK_RUNS"
  echo "남은 Spark LAB 폴더: $(ls -d "$SPARK_VENV" "$SPARK_RUNS" 2>/dev/null | wc -l)"
}
