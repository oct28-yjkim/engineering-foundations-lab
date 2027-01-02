# Envoy LAB 공용 함수. 사용: cd ~/netlab && source env.sh  (리포에서 바로 source해도 됨)
#   lab_up     ~/netlab 준비(실습 파일 복사) + 이미지 받기 + backend v1·v2 실행
#   lab_check  01 설정으로 Envoy를 띄워 프록시 요청 한 번 확인
#   lab_down   Envoy 컨테이너·backend 프로세스 정리
export ENVOY_IMAGE=${ENVOY_IMAGE:-envoyproxy/envoy:v${VERSION_ENVOY:-1.40.2}}
export NETLAB=${NETLAB:-$HOME/netlab}
ENVOY_LAB_SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export NO_PROXY=localhost,127.0.0.1,shop.local no_proxy=localhost,127.0.0.1,shop.local

backends_up() {   # v1(18081)·v2(18082) backend 실행 (이미 떠 있으면 그대로)
  local n p
  for n in v1:18081 v2:18082; do
    p=${n#*:}; n=${n%%:*}
    if ! pgrep -f "backend.py --name $n" >/dev/null; then
      nohup python3 backend.py --name "$n" --port "$p" > "$n.log" 2>&1 < /dev/null &
    fi
  done
  sleep 1
}
backends_down() { pkill -f 'backend.py --name' || true; }

tls_up() {        # E-05용 실습 CA·서버 인증서(공통 기초 LAB 0-1과 같은 명령). 이미 있으면 그대로
  [ -f tls/ca.crt ] && [ -f tls/other-ca.crt ] && return 0
  ( mkdir -p tls && cd tls || exit 1
    openssl req -x509 -newkey rsa:2048 -nodes -keyout ca.key -out ca.crt -days 30 -subj "/CN=lab-ca"
    openssl req -newkey rsa:2048 -nodes -keyout server.key -out server.csr -subj "/CN=shop.local"
    printf 'subjectAltName=DNS:shop.local\n' > san.ext
    openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out server.crt -days 30 -extfile san.ext
    openssl req -x509 -newkey rsa:2048 -nodes -keyout other-ca.key -out other-ca.crt -days 30 -subj "/CN=other-ca"
    chmod 644 ./*.key ) >/dev/null 2>&1
}

envoy_check() {   # 설정 검사만: envoy_check 01-static.yaml
  docker run --rm -v "$PWD":/lab "$ENVOY_IMAGE" --mode validate -c "/lab/$1" 2>&1 | grep -E "OK$|rror|xception" | tail -3
}
envoy_up() {      # 실행(기존 envoy-lab 교체): envoy_up 01-static.yaml
  docker rm -f envoy-lab >/dev/null 2>&1
  docker run -d --name envoy-lab --network host -v "$PWD":/lab "$ENVOY_IMAGE" -c "/lab/$1" --file-flush-interval-msec 200 >/dev/null
  for _ in $(seq 20); do curl -s -o /dev/null localhost:9901/ready && break; sleep 0.5; done
  curl -s localhost:9901/ready
}
envoy_down() { docker rm -f envoy-lab >/dev/null 2>&1 || true; }
access_log() {    # access log 마지막 N줄 (기본 5)
  sleep 1; docker logs envoy-lab 2>&1 | grep -v '^\[' | tail -n "${1:-5}"
}
stat() { curl -s "localhost:9901/stats?filter=$1"; }

lab_up() {        # 두 번 불러도 안전: 파일 복사 → 이미지 → backend
  mkdir -p "$NETLAB" || return 1
  [ "$ENVOY_LAB_SRC" -ef "$NETLAB" ] || cp -r "$ENVOY_LAB_SRC"/. "$NETLAB"/
  cd "$NETLAB" || return 1
  docker image inspect "$ENVOY_IMAGE" >/dev/null 2>&1 || docker pull -q "$ENVOY_IMAGE" >/dev/null || return 1
  backends_up
  for _ in $(seq 20); do
    curl -s -o /dev/null localhost:18081/version && curl -s -o /dev/null localhost:18082/version && break
    sleep 0.5
  done
  echo "backend: $(curl -s localhost:18081/version | jq -r .version) $(curl -s localhost:18082/version | jq -r .version) · $ENVOY_IMAGE"
}
lab_check() {     # 통과 exit 0, 실패면 FAIL: 이유
  ( cd "$NETLAB" || exit 1
    backends_up
    envoy_check 01-static.yaml | grep -q 'OK$' || { echo "FAIL: 01-static.yaml 설정 검사 실패"; exit 1; }
    [ "$(envoy_up 01-static.yaml)" = LIVE ] || { echo "FAIL: Envoy가 LIVE가 아님"; exit 1; }
    v=$(curl -s -H 'Host: shop.local' localhost:10000/version | jq -r .version)
    envoy_down
    [ "$v" = v1 ] || { echo "FAIL: 프록시 응답이 v1이 아님($v)"; exit 1; }
    echo "OK: shop.local → Envoy → v1" )
}
lab_down() {      # 컨테이너·프로세스 삭제 후 남은 것 출력(~/netlab 파일은 남김)
  envoy_down; backends_down; sleep 0.5
  echo "남은 envoy-lab 컨테이너: $(docker ps -aq --filter name='^envoy-lab$' | wc -l) · backend 프로세스: $(pgrep -fc 'backend.py --name' || true)"
}
