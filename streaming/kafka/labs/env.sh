# Kafka LAB 환경 — 저장소 루트에서: source streaming/kafka/labs/env.sh
# 규격: foundations/lab-standard.md (lab_up / lab_down / lab_check)
#
# 이 파일을 source하면 호스트 터미널에서 kafka-*.sh 명령을 그대로 쓸 수 있습니다.
# 같은 이름의 셸 함수가 명령을 kafka-1 컨테이너 안에서 실행합니다(KAFKA_NODE로 노드 변경).
#   lab_up      3노드 클러스터(compose.cluster.yaml) 기동, healthy까지 대기
#   lab_check   quorum 3대 + 토픽 생성·쓰기·읽기·삭제 한 바퀴
#   lab_down    컨테이너·볼륨·네트워크 삭제(단일 노드 compose.yaml 포함)
#   kx N 명령   kafka-N 컨테이너 안에서 명령 실행 (예: kx 1 ls /var/lib/kafka/data/logs)
#   B           컨테이너 안에서 쓰는 bootstrap 주소 3개

KAFKA_LAB_HOME=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
KC="docker compose -f $KAFKA_LAB_HOME/compose.cluster.yaml"
KAFKA_SINGLE="docker compose -f $KAFKA_LAB_HOME/compose.yaml"
B=kafka-1:19092,kafka-2:19092,kafka-3:19092
# CLI(JVM) 힙을 작게: broker 힙 설정을 물려받으면 consumer 여러 개에서 컨테이너 OOM(exit 137)
KAFKA_CLI_HEAP=${KAFKA_CLI_HEAP:-"-Xms32m -Xmx128m"}

# kx 노드번호 명령... : kafka-N 컨테이너 안에서 실행. 파이프 입력은 그대로 전달하고,
# 터미널에서 직접 부르거나 &로 띄울 때는 입력을 막아 백그라운드 실행이 멈추지 않게 합니다.
kx() {
  local n=$1; shift
  if [ -t 0 ]; then
    $KC exec -T -e KAFKA_HEAP_OPTS="$KAFKA_CLI_HEAP" "kafka-$n" \
      bash -c 'export PATH=/opt/kafka/bin:$PATH; "$@"' _ "$@" < /dev/null
  else
    $KC exec -T -e KAFKA_HEAP_OPTS="$KAFKA_CLI_HEAP" "kafka-$n" \
      bash -c 'export PATH=/opt/kafka/bin:$PATH; "$@"' _ "$@"
  fi
}

# kafka-*.sh 이름 그대로 쓰는 함수(기본 kafka-1에서 실행)
for _t in kafka-topics.sh kafka-console-producer.sh kafka-console-consumer.sh \
          kafka-console-share-consumer.sh kafka-get-offsets.sh kafka-dump-log.sh \
          kafka-producer-perf-test.sh kafka-consumer-perf-test.sh kafka-log-dirs.sh \
          kafka-delete-records.sh kafka-configs.sh kafka-leader-election.sh \
          kafka-consumer-groups.sh kafka-share-groups.sh kafka-transactions.sh \
          kafka-features.sh kafka-metadata-quorum.sh kafka-broker-api-versions.sh \
          kafka-reassign-partitions.sh kafka-acls.sh; do
  eval "$_t() { kx \"\${KAFKA_NODE:-1}\" $_t \"\$@\"; }"
done
unset _t

lab_up() {
  $KC up -d --wait --quiet-pull || { echo "FAIL: 클러스터 기동 실패 — $KC logs kafka-1 | tail -50"; return 1; }
}

lab_check() {
  local voters topic out
  voters=$(kx 1 kafka-metadata-quorum.sh --bootstrap-server "$B" describe --status 2>/dev/null \
    | grep '^CurrentVoters' | grep -o '"id": [0-9]*' | wc -l)
  [ "$voters" = 3 ] || { echo "FAIL: controller voter가 3대가 아님($voters)"; return 1; }
  topic=lab-check-$(od -An -N4 -tx1 /dev/urandom | tr -d ' \n')
  kx 1 kafka-topics.sh --bootstrap-server "$B" --create --topic "$topic" \
    --partitions 1 --replication-factor 3 > /dev/null || { echo "FAIL: 토픽 생성 실패"; return 1; }
  echo ping | kx 1 kafka-console-producer.sh --bootstrap-server "$B" --topic "$topic" \
    --command-property acks=all || { echo "FAIL: 쓰기 실패"; return 1; }
  out=$(kx 2 kafka-console-consumer.sh --bootstrap-server "$B" --topic "$topic" \
    --from-beginning --max-messages 1 --timeout-ms 15000 2>/dev/null)
  kx 1 kafka-topics.sh --bootstrap-server "$B" --delete --topic "$topic" > /dev/null
  [ "$out" = ping ] || { echo "FAIL: 읽기 결과가 다름($out)"; return 1; }
  echo "OK: voter 3대, $topic 쓰기·읽기·삭제"
}

lab_down() {
  $KC down -v --remove-orphans --timeout 30 > /dev/null 2>&1
  $KAFKA_SINGLE down -v --remove-orphans --timeout 30 > /dev/null 2>&1
  local p left=0
  for p in engineering-foundations-kafka-cluster engineering-foundations-kafka-lab; do
    left=$(( left + $(docker ps -aq --filter "label=com.docker.compose.project=$p" | wc -l) \
                  + $(docker volume ls -q --filter "label=com.docker.compose.project=$p" | wc -l) ))
  done
  echo "남은 Kafka LAB 컨테이너·볼륨: $left"
  [ "$left" = 0 ]
}
