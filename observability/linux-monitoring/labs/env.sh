#!/usr/bin/env bash
# source observability/linux-monitoring/labs/env.sh
_linux_lab_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

lab_up() {
    local tool
    for tool in python3 awk grep sed date nproc uptime ps top free vmstat df ss; do
        command -v "$tool" >/dev/null || { echo "FAIL: $tool 필요"; return 1; }
    done
    [[ -r /proc/self/io && -r /proc/meminfo ]] || { echo 'FAIL: Linux /proc 필요'; return 1; }
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' || {
        echo 'FAIL: Python 3.9 이상 필요'; return 1;
    }
    echo 'OK: Linux 도구 준비 완료'
}

orders_lab() {
    python3 -B "$_linux_lab_dir/orders.py" "$@"
}

systems_lab() {
    python3 -B "$_linux_lab_dir/systems.py" "$@"
}

lab_check() {
    orders_lab normal || { echo 'FAIL: 주문 합계와 로컬 TCP 연결 확인'; return 1; }
}

lab_down() {
    echo '별도 서버 없음. 파일과 소켓은 각 실습이 끝날 때 닫힙니다.'
}
