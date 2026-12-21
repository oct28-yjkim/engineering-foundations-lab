# NATS LAB 환경 — 리포지토리 루트에서: source streaming/nats/labs/env.sh
# 규격: foundations/lab-standard.md (lab_up / lab_down / lab_check)
#   lab_up        격리 venv(nats-py 2.16.0)와 nats-server 2.15.0 바이너리 준비 (이미 있으면 그대로)
#   lab_check     native_lab.py --run-local: 자기 소유 loopback 서버로 Core·JetStream 정확성 검사 10개
#   lab_down      모든 LAB 서버 종료 + lab_up이 만든 venv·바이너리·데이터 삭제
#
# 강의에서 쓰는 함수
#   nats_up [설정파일]   단일 서버 시작: 클라이언트 4222, 모니터링 8222, JetStream 저장 $NATS_RUN/single
#   nats_down            단일 서버 종료 + 데이터 삭제   nats_stop  종료만(데이터 유지)
#   nats_reset           클러스터·단일 서버를 모두 내리고 빈 단일 서버로 다시 시작
#   cluster_up           3노드 클러스터 n1·n2·n3 시작(4222·4223·4224 / 모니터링 8222·8223·8224 / 클러스터 6222~6224)
#   cluster_down         클러스터 종료 + 데이터 삭제
#   node_stop N / node_start N / node_kill N   클러스터 노드 하나만 멈추기·다시 켜기·강제 종료
#   wait_leader 스트림 / wait_health N 상태 / cluster_msgs   리더 선출·헬스 상태·노드별 메시지 수 맞춰질 때까지 대기
#   nt ...               labs/ntcli.py (Core·JetStream·KV·Object Store 명령)
#   mon 경로 [jq 필터]   모니터링 HTTP 엔드포인트 조회(기본 포트 8222, MON_PORT로 바꿈)
#   bgrun 이름 명령...      명령을 백그라운드로 띄우고 --ready 파일이 생길 때까지 기다림
#   bgwait 이름          백그라운드 명령이 끝나기를 기다렸다가 출력 보기
#
# 바이너리는 공식 GitHub 릴리스 archive를 받아 SHA256을 확인한 뒤 풉니다.
# 다운로드가 막힌 환경에서는 같은 버전의 공식 Docker 이미지(nats:2.15.0)에서 꺼냅니다.

NATS_LAB_HOME=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
NATS_REPO=$(cd "$NATS_LAB_HOME/../.." && pwd)
NATS_SERVER_VERSION=2.15.0
NATS_SDK_VERSION=2.16.0
NATS_ARCH=$(uname -m | sed 's/x86_64/amd64/; s/aarch64/arm64/')
NATS_VENV=$NATS_REPO/lab-workspaces/nats-sdk-$NATS_SDK_VERSION
NATS_SRV_DIR=$NATS_REPO/lab-workspaces/nats-server-$NATS_SERVER_VERSION
NATS_BIN=$NATS_SRV_DIR/nats-server-v$NATS_SERVER_VERSION-linux-$NATS_ARCH/nats-server
NATS_RUN=$NATS_REPO/lab-workspaces/nats-run
export NATS_URL=${NATS_URL:-nats://127.0.0.1:4222}

natspy() { "$NATS_VENV/bin/python" "$@"; }
nt() { "$NATS_VENV/bin/python" -B "$NATS_LAB_HOME/labs/ntcli.py" "$@"; }
mon() { curl --noproxy '*' -sS "http://127.0.0.1:${MON_PORT:-8222}$1" | jq -rc "${2:-.}"; }

_nats_sha() {
  case $1 in
    amd64) echo 5d2c51caca950333aba84911df7d377f826f3a59ec36061c6539105084f65c92 ;;
    arm64) echo cdc208f5a3f42963a52b6ab06ef65626bb870315dc936e26ba571780c6351112 ;;
  esac
}

_nats_fetch_archive() {
  local tgz=nats-server-v$NATS_SERVER_VERSION-linux-$NATS_ARCH.tar.gz
  local url=https://github.com/nats-io/nats-server/releases/download/v$NATS_SERVER_VERSION/$tgz
  mkdir -p "$NATS_SRV_DIR"
  curl -fsSL -o "$NATS_SRV_DIR/$tgz" "$url" || return 1
  echo "$(_nats_sha "$NATS_ARCH")  $NATS_SRV_DIR/$tgz" | sha256sum -c --quiet - || { echo "SHA256 불일치"; return 1; }
  tar -xzf "$NATS_SRV_DIR/$tgz" -C "$NATS_SRV_DIR"
}

_nats_fetch_docker() {
  command -v docker > /dev/null || return 1
  local cid
  docker pull -q "nats:$NATS_SERVER_VERSION" > /dev/null || return 1
  cid=$(docker create "nats:$NATS_SERVER_VERSION") || return 1
  mkdir -p "$(dirname "$NATS_BIN")"
  docker cp "$cid:/nats-server" "$NATS_BIN" > /dev/null
  docker rm "$cid" > /dev/null
  [ -x "$NATS_BIN" ]
}

# 모니터링 포트의 /healthz가 ok를 줄 때까지(최대 10초)
_nats_wait() {
  local port=$1 i
  for i in $(seq 1 50); do
    curl --noproxy '*' -fsS "http://127.0.0.1:$port/healthz" > /dev/null 2>&1 && return 0
    sleep 0.2
  done
  echo "FAIL: 127.0.0.1:$port 서버가 준비되지 않음"; return 1
}

# 이름으로 서버 하나 시작: _nats_start 이름 모니터링포트 [nats-server 인자...]
_nats_start() {
  local name=$1 port=$2; shift 2
  mkdir -p "$NATS_RUN"
  if [ -f "$NATS_RUN/$name.pid" ] && kill -0 "$(cat "$NATS_RUN/$name.pid")" 2> /dev/null; then
    return 0
  fi
  nohup "$NATS_BIN" "$@" > "$NATS_RUN/$name.log" 2>&1 < /dev/null &
  echo $! > "$NATS_RUN/$name.pid"
  disown $! 2> /dev/null   # 강의 블록의 wait가 서버까지 기다리지 않게
  _nats_wait "$port"
}

# 이름으로 서버 하나 종료(SIGTERM, 끝날 때까지 최대 10초): _nats_stop_one 이름 [신호]
_nats_stop_one() {
  local f=$NATS_RUN/$1.pid pid i
  [ -f "$f" ] || return 0
  pid=$(cat "$f")
  kill "-${2:-TERM}" "$pid" 2> /dev/null
  for i in $(seq 1 50); do kill -0 "$pid" 2> /dev/null || break; sleep 0.2; done
  rm -f "$f"
}

nats_up() {
  if [ -n "$1" ]; then
    _nats_start single 8222 -c "$1"
  else
    mkdir -p "$NATS_RUN/single"
    _nats_start single 8222 -n lab -a 127.0.0.1 -p 4222 -m 8222 -js -sd "$NATS_RUN/single"
  fi
}
nats_stop() { _nats_stop_one single; }
nats_down() { _nats_stop_one single; rm -rf "$NATS_RUN/single" "$NATS_RUN/single.log"; }
nats_reset() { cluster_down; nats_down; nats_up; }   # 빈 단일 서버로 다시 시작

_nats_cluster_conf() {  # n번 노드 설정 파일 생성
  local n=$1
  cat > "$NATS_RUN/n$n.conf" <<EOF
server_name: n$n
listen: 127.0.0.1:$((4221 + n))
http: 127.0.0.1:$((8221 + n))
jetstream { store_dir: "$NATS_RUN/n$n" }
cluster {
  name: lab
  listen: 127.0.0.1:$((6221 + n))
  routes: [nats://127.0.0.1:6222, nats://127.0.0.1:6223, nats://127.0.0.1:6224]
}
EOF
}

node_start() { mkdir -p "$NATS_RUN"; _nats_cluster_conf "$1"; _nats_start "n$1" $((8221 + $1)) -c "$NATS_RUN/n$1.conf"; }
node_stop() { _nats_stop_one "n$1"; }
node_kill() { _nats_stop_one "n$1" KILL; }

cluster_up() {
  nats_stop
  local n
  mkdir -p "$NATS_RUN"
  for n in 1 2 3; do _nats_cluster_conf $n; mkdir -p "$NATS_RUN/n$n"; done
  for n in 1 2 3; do
    nohup "$NATS_BIN" -c "$NATS_RUN/n$n.conf" > "$NATS_RUN/n$n.log" 2>&1 < /dev/null &
    echo $! > "$NATS_RUN/n$n.pid"
    disown $! 2> /dev/null
  done
  for n in 1 2 3; do _nats_wait $((8221 + n)) || return 1; done
  # 메타 그룹 리더가 뽑힐 때까지(최대 15초)
  for n in $(seq 1 75); do
    [ "$(mon /jsz '.meta_cluster.leader // empty' 2> /dev/null)" != "" ] && break
    sleep 0.2
  done
  # 노드마다 라우트 8개(피어 2 × (pool 3 + $SYS 1))가 다 맺어질 때까지(최대 10초)
  for n in $(seq 1 50); do
    [ "$(for p in 8222 8223 8224; do MON_PORT=$p mon /varz '.routes' 2> /dev/null; done | sort -u)" = 8 ] && break
    sleep 0.2
  done
  echo "클러스터 lab: n1 n2 n3 준비"
}
# 스트림 리더가 뽑힐 때까지(최대 20초): wait_leader 스트림
wait_leader() {
  local i
  for i in $(seq 1 100); do nt stream info "$1" 2> /dev/null | grep -q 'leader=n' && return 0; sleep 0.2; done
  echo "FAIL: $1 리더 없음"; return 1
}
# 살아 있는 노드의 메시지 수가 모두 같아질 때까지(최대 20초) 기다렸다가 노드별로 출력
cluster_msgs() {
  local i n out
  for i in $(seq 1 100); do
    out=$(for n in 1 2 3; do [ -f "$NATS_RUN/n$n.pid" ] && MON_PORT=$((8221 + n)) mon /jsz '"n'$n': messages=\(.messages)"'; done)
    [ "$(echo "$out" | sed 's/.*=//' | sort -u | wc -l)" = 1 ] && break
    sleep 0.2
  done
  echo "$out"
}
# 노드 모니터링 /healthz 상태가 원하는 값이 될 때까지(최대 30초): wait_health 노드번호 ok|unavailable
wait_health() {
  local i
  for i in $(seq 1 150); do [ "$(MON_PORT=$((8221 + $1)) mon /healthz '.status' 2> /dev/null)" = "$2" ] && break; sleep 0.2; done
  MON_PORT=$((8221 + $1)) mon /healthz
}
cluster_down() {
  local n
  for n in 1 2 3; do _nats_stop_one "n$n"; rm -rf "$NATS_RUN/n$n" "$NATS_RUN/n$n.conf" "$NATS_RUN/n$n.log"; done
}

# 백그라운드 명령: bgrun 이름 nt sub ... (명령 뒤에 --ready 파일을 자동으로 붙임)
bgrun() {
  local name=$1; shift
  mkdir -p "$NATS_RUN"
  rm -f "$NATS_RUN/bg-$name.ready"
  "$@" --ready "$NATS_RUN/bg-$name.ready" > "$NATS_RUN/bg-$name.log" 2>&1 < /dev/null &
  echo $! > "$NATS_RUN/bg-$name.pid"
  disown $! 2> /dev/null
  local i
  for i in $(seq 1 50); do [ -f "$NATS_RUN/bg-$name.ready" ] && return 0; sleep 0.1; done
  echo "FAIL: $name 준비 안 됨"; cat "$NATS_RUN/bg-$name.log"; return 1
}
bgwait() {
  local pid
  pid=$(cat "$NATS_RUN/bg-$1.pid" 2> /dev/null) && while kill -0 "$pid" 2> /dev/null; do sleep 0.1; done
  cat "$NATS_RUN/bg-$1.log"
  rm -f "$NATS_RUN/bg-$1".*
}

lab_up() {
  if [ ! -x "$NATS_VENV/bin/python" ]; then
    python3 -m venv "$NATS_VENV" || { echo "FAIL: venv 생성 실패(python3-venv 필요)"; return 1; }
  fi
  natspy -c "import nats" 2> /dev/null || \
    natspy -m pip install -q --disable-pip-version-check --only-binary=:all: -r "$NATS_LAB_HOME/labs/requirements.txt" \
    || { echo "FAIL: nats-py 설치 실패"; return 1; }
  if [ ! -x "$NATS_BIN" ]; then
    _nats_fetch_archive || _nats_fetch_docker || { echo "FAIL: nats-server $NATS_SERVER_VERSION 준비 실패"; return 1; }
  fi
  "$NATS_BIN" --version
}

lab_check() {
  local out
  out=$(natspy -B "$NATS_LAB_HOME/labs/native_lab.py" --run-local --server-binary "$NATS_BIN" 2>&1)
  echo "$out" | jq -e '.mode == "verified-local"' > /dev/null 2>&1 || { echo "FAIL: native_lab 실패"; echo "$out" | tail -5; return 1; }
  echo "OK: native_lab --run-local 통과"
}

lab_down() {
  nats_down
  cluster_down
  rm -rf "$NATS_VENV" "$NATS_SRV_DIR" "$NATS_RUN"
  pgrep -f "$NATS_SRV_DIR" > /dev/null && { echo "FAIL: nats-server 프로세스가 남아 있음"; return 1; }
  echo "남은 NATS LAB 파일: $(ls -d "$NATS_VENV" "$NATS_SRV_DIR" "$NATS_RUN" 2>/dev/null | wc -l)"
}
