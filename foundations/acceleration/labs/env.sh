# shellcheck shell=bash
ACCEL_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

lab_up() {
    local tool
    if [[ $(uname -s) != Linux || ! -r /proc/self/status ]]; then
        printf 'Linux와 procfs가 필요합니다.\n' >&2
        return 1
    fi
    for tool in cc python3 bash awk lscpu lsblk findmnt getconf; do
        if ! command -v "$tool" >/dev/null; then
            printf '%s 도구가 필요합니다.\n' "$tool" >&2
            return 1
        fi
    done
}

lab_check() (
    set -euo pipefail
    python3 "$ACCEL_DIR/compare.py" --software-only
    python3 "$ACCEL_DIR/compare.py" --replay "$ACCEL_DIR/evidence/crc/runs.csv"
)

lab_down() {
    printf '자동 실습용 프로세스가 종료되었습니다. 수동 LAB의 복구와 저장한 결과는 별도로 확인하세요.\n'
}
