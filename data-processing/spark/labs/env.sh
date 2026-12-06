# Spark LAB 환경 — 저장소 루트에서: source data-processing/spark/labs/env.sh
# 규격: foundations/lab-standard.md (lab_up / lab_down / lab_check)
#   lab_up      Java 17/21 확인(기본 java가 다르면 source 때 설치된 21·17로 JAVA_HOME 전환) + 격리 venv에 PySpark 4.0.4 설치 (이미 있으면 그대로)
#   lab_check   spark_runner.py --lab all: local[2] 배치 집계·조인과 file 스트리밍 재시작 정답 비교
#   lab_down    lab_up이 만든 venv와 lab-workspaces/spark 실행 폴더 삭제
#   sparkpy     준비된 venv의 python
# Java가 없으면: Ubuntu  sudo apt-get install -y openjdk-17-jre-headless python3-venv
#                Amazon Linux  sudo dnf install -y java-17-amazon-corretto-headless

SPARK_LAB_HOME=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
SPARK_REPO=$(cd "$SPARK_LAB_HOME/../.." && pwd)
PYSPARK_VERSION=${VERSION_PYSPARK:-4.0.4}
SPARK_VENV=$SPARK_REPO/lab-workspaces/spark-venv
SPARK_RUNS=$SPARK_REPO/lab-workspaces/spark

sparkpy() { "$SPARK_VENV/bin/python" "$@"; }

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
  [ "$(sparkpy -c 'import pyspark; print(pyspark.__version__)' 2>/dev/null)" = "$PYSPARK_VERSION" ] || \
    sparkpy -m pip install -q --disable-pip-version-check "pyspark==$PYSPARK_VERSION" || { echo "FAIL: pyspark 설치 실패"; return 1; }
  echo "Java $jv, PySpark $(sparkpy -c 'import pyspark; print(pyspark.__version__)')"
}

lab_check() {
  local out
  out=$(sparkpy "$SPARK_LAB_HOME/labs/spark_runner.py" --lab all 2>&1)
  echo "$out" | grep -q '"status": "PASS"' || { echo "FAIL: spark_runner 실패"; echo "$out" | tail -8; return 1; }
  echo "OK: spark_runner --lab all PASS"
}

lab_down() {
  rm -rf "$SPARK_VENV" "$SPARK_RUNS"
  echo "남은 Spark LAB 폴더: $(ls -d "$SPARK_VENV" "$SPARK_RUNS" 2>/dev/null | wc -l)"
}
