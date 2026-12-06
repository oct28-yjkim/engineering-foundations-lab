# Envoy LAB 공용 함수. 사용: cd ~/envoy-lab && source env.sh
export ENVOY_IMAGE=${ENVOY_IMAGE:-envoyproxy/envoy:v1.40.2}
export NO_PROXY=localhost,127.0.0.1,shop.local no_proxy=localhost,127.0.0.1,shop.local

backends_up() {   # v1(18081)·v2(18082) backend 실행
  pgrep -f 'backend.py --name v1' >/dev/null || nohup python3 backend.py --name v1 --port 18081 > v1.log 2>&1 &
  pgrep -f 'backend.py --name v2' >/dev/null || nohup python3 backend.py --name v2 --port 18082 > v2.log 2>&1 &
  sleep 1
}
backends_down() { pkill -f 'backend.py --name' || true; }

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
