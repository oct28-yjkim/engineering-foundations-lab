# shellcheck shell=bash

NUMA_LAB_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

lab_up() {
    local tool
    if [[ $(uname -s) != Linux || ! -r /proc/self/status ]]; then
        printf 'FAIL: Linux와 procfs가 필요합니다.\n' >&2
        return 1
    fi
    for tool in cc lscpu taskset awk mktemp; do
        if ! command -v "$tool" >/dev/null; then
            printf 'FAIL: %s 도구가 필요합니다.\n' "$tool" >&2
            return 1
        fi
    done
}

lab_down() {
    printf 'NUMA LAB 기본 경로에 상시 리소스가 없습니다.\n'
}

numa_build() {
    cc -std=c17 -O2 -Wall -Wextra -Werror \
        "$NUMA_LAB_DIR/fixtures/numa-demo.c" -o "$1"
}

lab_check() (
    set -euo pipefail
    work=$(mktemp -d)
    trap 'rm -f -- "$work/numa-demo"; rmdir -- "$work"' EXIT
    numa_build "$work/numa-demo"
    "$work/numa-demo" 8 | awk '
        /^checksum=verified$/ {ok = 1}
        {print}
        END {exit !ok}
    '
)
