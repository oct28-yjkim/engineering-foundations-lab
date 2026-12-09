# Hadoop LAB 환경 — 저장소 루트에서: source data-processing/hadoop/labs/env.sh
# 규격: foundations/lab-standard.md (lab_up / lab_down / lab_check)
#   lab_up        compose.yaml의 7개 컨테이너(namenode·resourcemanager·historyserver·worker1~3·client)를 띄우고
#                 DataNode 3개·NodeManager 3개가 붙고 안전 모드가 풀릴 때까지 기다림
#   lab_check     HDFS 쓰기·읽기(복제 2) + YARN 위 MapReduce 작업 1개가 끝나는지 확인
#   lab_down      컨테이너·네트워크·볼륨(spark-dist 포함) 삭제
#   hx 명령...     게이트웨이 노드(client)에서 명령 실행. 파이프·glob은 hx bash -c '...'
#   hon 노드 명령... 지정 노드(namenode·worker1 등)에서 명령 실행
#   hjmx 노드 쿼리   데몬 JMX(JSON)에서 값 읽기. 예: hjmx namenode 'Hadoop:service=NameNode,name=FSNamesystem'
#   hwait_dn N     살아 있는 DataNode가 N개가 될 때까지 대기(최대 120초)
#   hwait_repl 경로 [초]  경로 아래 블록이 복제 부족·손상 없이 회복될 때까지 대기(기본 120초)
#   yrm 경로 [jq]   ResourceManager REST(/ws/v1/cluster/경로)를 호스트의 127.0.0.1:8088에서 읽기
#   ywatch 앱이름    그 이름의 YARN 앱이 끝날 때까지 0.5초마다 보고 상태 변화와 최대 동시 컨테이너·메모리·vCPU 출력
#   hwait_admin 워커 상태 [초]  DataNode 관리 상태(Decommissioned·In Service)가 될 때까지 대기
#   hlog 노드 [패턴]  데몬 로그 보기(namenode·resourcemanager·historyserver는 컨테이너 로그, worker는 DataNode 로그 파일)
#   spark_up      (06 강의) Spark 4.3.0 배포본을 client의 /opt/spark에 준비
# 필요한 것: Docker(Compose v2), 메모리 여유 약 6GB, curl, jq. 이미지: apache/hadoop:3.5.0(약 800MB)

HADOOP_LAB_HOME=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
HADOOP_COMPOSE=(docker compose -f "$HADOOP_LAB_HOME/labs/compose.yaml")

hx()  { "${HADOOP_COMPOSE[@]}" exec -T client "$@"; }
hon() { local n=$1; shift; "${HADOOP_COMPOSE[@]}" exec -T "$n" "$@"; }

# hjmx 노드 'JMX 이름' [jq 필터]  — 노드 웹 포트의 /jmx를 컨테이너 안에서 읽습니다.
hjmx() {
  local port
  case $1 in namenode) port=9870 ;; resourcemanager) port=8088 ;; historyserver) port=19888 ;; worker*) port=9864 ;; esac
  hon "$1" curl -s "http://localhost:$port/jmx?qry=$2" | jq "${3:-.beans[0]}"
}

hwait_dn() {
  local i live
  for i in $(seq 1 120); do
    live=$(hjmx namenode 'Hadoop:service=NameNode,name=FSNamesystemState' '.beans[0].NumLiveDataNodes' 2>/dev/null)
    [ "$live" = "$1" ] && { echo "live DataNode $live"; return 0; }
    sleep 1
  done
  echo "FAIL: live DataNode ${live:-?} (기대 $1)"; return 1
}

hwait_repl() {
  local i out q
  for i in $(seq 1 "${2:-120}"); do
    q=$(hjmx namenode 'Hadoop:service=NameNode,name=FSNamesystem' \
      '.beans[0] | .UnderReplicatedBlocks + .PendingReconstructionBlocks + .CorruptBlocks + .MissingBlocks + .ExcessBlocks' 2>/dev/null)
    if [ "$q" = 0 ] && hx python3 /opt/efl/tools/hview.py ok "$1" >/dev/null 2>&1; then
      echo "회복 완료: $(hx python3 /opt/efl/tools/hview.py health "$1" 2>/dev/null)"; return 0
    fi
    sleep 1
  done
  echo "FAIL: 회복 안 됨: $(hx python3 /opt/efl/tools/hview.py health "$1" 2>/dev/null)"; return 1
}

yrm() { curl -s --noproxy '*' "http://127.0.0.1:8088/ws/v1/cluster/$1" | jq -r "${2:-.}"; }

# hwait_admin 워커 상태 [초]  — NameNode가 본 DataNode 관리 상태(In Service·Decommissioned 등)가 될 때까지 기다림
hwait_admin() {
  local i st
  for i in $(seq 1 "${3:-300}"); do
    st=$(hjmx namenode 'Hadoop:service=NameNode,name=NameNodeInfo' ".beans[0].LiveNodes | fromjson | .[\"$1:9866\"].adminState" 2>/dev/null | tr -d '"')
    [ "$st" = "$2" ] && { echo "$1: $st"; return 0; }
    sleep 1
  done
  echo "FAIL: $1 상태 ${st:-?} (기대 $2)"; return 1
}

ywatch() {
  local name=$1 i app state last="" seq="" peak=0 mem=0 vc=0 c m v t0
  t0=$(( $(date +%s) * 1000 - 3000 ))   # 이 함수를 부르기 직전(3초 이내)에 제출된 앱만 봄
  for i in $(seq 1 1200); do
    app=$(yrm "apps?applicationTypes=MAPREDUCE,SPARK&startedTimeBegin=$t0" ".apps.app // [] | map(select(.name == \"$name\")) | max_by(.startedTime) // empty | \"\(.state) \(.runningContainers) \(.allocatedMB) \(.allocatedVCores)\"")
    [ -z "$app" ] && { [ -z "$last" ] && [ "$i" -gt 180 ] && { echo "FAIL: 90초 안에 앱 \"$name\"이 제출되지 않음"; return 1; }; sleep 0.5; continue; }
    read -r state c m v <<< "$app"
    [ "$state" != "$last" ] && { seq="${seq:+$seq → }$state"; last=$state; }
    [ "${c:-0}" -gt "$peak" ] 2>/dev/null && { peak=$c; mem=$m; vc=$v; }
    case $state in FINISHED|FAILED|KILLED) break ;; esac
    sleep 0.5
  done
  echo "상태 변화: $seq"
  echo "최대 동시 컨테이너 $peak (메모리 ${mem}MB, vCPU $vc)"
}

hlog() {
  local n=$1 pat=${2:-.}
  case $n in
    worker*) hon "$n" bash -c "grep -E -- '$pat' /var/log/hadoop/hadoop-hadoop-datanode-$n.log" ;;
    *) "${HADOOP_COMPOSE[@]}" logs --no-log-prefix "$n" 2>&1 | grep -E -- "$pat" ;;
  esac
}

_hwait_nm() {
  local i n
  for i in $(seq 1 90); do
    n=$(curl -s --noproxy '*' http://127.0.0.1:8088/ws/v1/cluster/metrics 2>/dev/null | jq -r '.clusterMetrics.activeNodes // 0')
    [ "$n" = "$1" ] && return 0
    sleep 1
  done
  echo "FAIL: active NodeManager ${n:-?} (기대 $1)"; return 1
}

lab_up() {
  "${HADOOP_COMPOSE[@]}" up -d --wait namenode >/dev/null 2>&1 || { echo "FAIL: namenode 기동 실패"; "${HADOOP_COMPOSE[@]}" logs --tail 20 namenode; return 1; }
  "${HADOOP_COMPOSE[@]}" up -d >/dev/null 2>&1 || { echo "FAIL: compose up 실패"; return 1; }
  hwait_dn 3 >/dev/null || { echo "FAIL: DataNode 3개가 붙지 않음"; return 1; }
  _hwait_nm 3 || return 1
  hx hdfs dfsadmin -safemode wait >/dev/null 2>&1
  hx bash -c 'hdfs dfs -mkdir -p /user/hadoop /tmp /app-logs && hdfs dfs -chmod 1777 /tmp /app-logs' 2>/dev/null
  echo "Hadoop $(hx hadoop version 2>/dev/null | awk 'NR==1{print $2}'): DataNode 3, NodeManager 3, 안전 모드 OFF"
}

lab_check() {
  local out
  hx true 2>/dev/null || lab_up >/dev/null || return 1
  hwait_dn 3 >/dev/null || { echo "FAIL: DataNode 3개 아님"; return 1; }
  out=$(hx bash -c 'set -e
    seq 1 50000 > /tmp/check.txt
    hdfs dfs -put -f /tmp/check.txt /tmp/lab-check.txt
    hdfs dfs -cat /tmp/lab-check.txt | wc -l
    hdfs dfs -stat "%r" /tmp/lab-check.txt
    hdfs dfs -rm -r -f -skipTrash /tmp/lab-check-out >/dev/null
    hadoop jar /opt/hadoop/share/hadoop/mapreduce/hadoop-mapreduce-examples-*.jar wordcount \
      /tmp/lab-check.txt /tmp/lab-check-out >/dev/null 2>&1
    hdfs dfs -cat "/tmp/lab-check-out/part-r-*" | wc -l' 2>&1)
  [ "$(echo "$out" | tr '\n' ' ')" = "50000 2 50000 " ] || { echo "FAIL: HDFS·MapReduce 확인 실패: $(echo "$out" | tail -3 | tr '\n' ' ')"; return 1; }
  echo "OK: HDFS 쓰기·읽기(복제 2) + YARN MapReduce wordcount 50000줄"
}

spark_up() {
  hx test -x /opt/spark/bin/spark-submit 2>/dev/null || "${HADOOP_COMPOSE[@]}" --profile spark up spark-dist >/dev/null 2>&1
  hx test -x /opt/spark/bin/spark-submit || { echo "FAIL: /opt/spark 준비 실패"; return 1; }
  echo "Spark $(hx bash -c 'ls /opt/spark/jars/spark-core_*.jar' | sed -E 's/.*spark-core_[0-9.]+-(.*)\.jar/\1/') 준비: client:/opt/spark"
}

lab_down() {
  "${HADOOP_COMPOSE[@]}" --profile spark down -v --remove-orphans >/dev/null 2>&1
  echo "남은 컨테이너: $(docker ps -aq --filter label=efl.course=hadoop | wc -l), 볼륨: $(docker volume ls -q --filter label=efl.course=hadoop | wc -l)"
}
