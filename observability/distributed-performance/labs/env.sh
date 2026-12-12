#!/usr/bin/env bash
# 저장소 루트에서 source observability/distributed-performance/labs/env.sh
_dp_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

dp_lab() {
    python3 -B "$_dp_dir/study.py" "$@"
}

lab_up() {
    python3 -B -c 'import sys; sys.exit(sys.version_info < (3, 10))' || {
        echo "Python 3.10 이상이 필요합니다."; return 1;
    }
    echo "OK: 분산 주문 실습 준비 완료"
}

lab_check() {
    dp_lab trace
}

lab_down() {
    echo "로컬 실습의 임시 프로세스는 명령마다 종료됩니다. 선택 실습은 dp_stack down으로 종료하세요."
}

dp_stack() (
    cd "$_dp_dir" || exit 1
    case "${1:-}" in
        up)
            docker compose build api1 &&
            docker compose up -d --wait --wait-timeout 120 &&
            docker compose exec -T api1 python - ready < probe.py &&
            docker compose port grafana 3000 ;;
        ready|signals|balance|incident|queue)
            docker compose exec -T api1 python - "$1" < probe.py ;;
        load)
            docker compose run --rm --no-deps load ;;
        ps)
            docker compose ps -a ;;
        down)
            docker compose down --volumes ;;
        *)
            echo "dp_stack up|ready|signals|balance|incident|queue|load|ps|down"; exit 2 ;;
    esac
)
