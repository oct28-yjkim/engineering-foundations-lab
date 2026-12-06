# NATS LAB 환경 — 저장소 루트에서: source streaming/nats/labs/env.sh
# 규격: foundations/lab-standard.md (lab_up / lab_down / lab_check)
#   lab_up      격리 venv(nats-py 2.16.0)와 nats-server 2.15.0 바이너리 준비 (이미 있으면 그대로)
#   lab_check   native_lab.py --run-local: 자기 소유 loopback 서버로 Core·JetStream 정확성 검사
#   lab_down    lab_up이 만든 venv·바이너리 삭제 (서버는 runner가 스스로 종료)
#   natspy      준비된 venv의 python
#   NATS_BIN    nats-server 절대 경로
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

natspy() { "$NATS_VENV/bin/python" "$@"; }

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
  rm -rf "$NATS_VENV" "$NATS_SRV_DIR"
  pgrep -f "$NATS_SRV_DIR" > /dev/null && { echo "FAIL: nats-server 프로세스가 남아 있음"; return 1; }
  echo "남은 NATS LAB 파일: $(ls -d "$NATS_VENV" "$NATS_SRV_DIR" 2>/dev/null | wc -l)"
}
