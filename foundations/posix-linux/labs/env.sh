# shellcheck shell=bash

POSIX_LAB_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

lab_up() {
    local tool
    if [[ $(uname -s) != Linux || ! -d /proc/self/fd ]]; then
        printf 'FAIL: Linux와 procfs가 필요합니다.\n' >&2
        return 1
    fi
    if [[ $(id -u) -eq 0 ]]; then
        printf 'FAIL: 일반 사용자로 실행하세요.\n' >&2
        return 1
    fi
    for tool in bash dash cc python3 curl ss findmnt mktemp cmp; do
        if ! command -v "$tool" >/dev/null; then
            printf 'FAIL: %s 도구가 필요합니다.\n' "$tool" >&2
            return 1
        fi
    done
}

lab_check() (
    set -eo pipefail
    local work
    work=$(mktemp -d)
    trap 'rm -f -- "$work/input" "$work/fd-demo" "$work/process-demo"; rmdir -- "$work"' EXIT

    printf 'abcdef' > "$work/input"
    posix_build fd-demo "$work/fd-demo"
    "$work/fd-demo" "$work/input" | cmp - <(printf 'offset=shared original=ab duplicate=cd\n')
    posix_build process-demo "$work/process-demo"
    "$work/process-demo" | cmp - <(printf 'pipe=hello status=0\n')
    printf 'PASS: 파일 디스크립터 공유 오프셋, 파이프, 자식 종료 상태\n'
)

lab_down() {
    printf 'LAB 기본 환경에 상시 리소스가 없습니다. 각 강의가 임시 리소스를 정리합니다.\n'
}

posix_build() {
    cc -std=c17 -D_POSIX_C_SOURCE=200809L -Wall -Wextra -Werror \
        "$POSIX_LAB_DIR/fixtures/$1.c" -o "$2"
}

posix_http_start() {
    local work=$1 attempt
    if [[ -n ${POSIX_HTTP_PID:-} ]]; then
        printf 'FAIL: 먼저 실습 서버를 정리하세요.\n' >&2
        return 1
    fi
    rm -f -- "$work/http.ready" "$work/http.tmp" || return 1
    python3 "$POSIX_LAB_DIR/fixtures/http-demo.py" \
        --config "$work/config" --ready-file "$work/http.ready" > "$work/http.log" 2>&1 &
    POSIX_HTTP_PID=$!
    for ((attempt = 0; attempt < 50; attempt++)); do
        if [[ -s "$work/http.ready" ]]; then
            read -r POSIX_HTTP_PORT < "$work/http.ready"
            return 0
        fi
        if ! kill -0 "$POSIX_HTTP_PID" 2>/dev/null; then
            posix_http_stop
            return 1
        fi
        sleep 0.1
    done
    printf 'FAIL: 5초 안에 실습 서버가 준비되지 않았습니다.\n' >&2
    posix_http_stop
    return 1
}

posix_http_stop() {
    if [[ -n ${POSIX_HTTP_PID:-} ]]; then
        kill "$POSIX_HTTP_PID" 2>/dev/null || true
        wait "$POSIX_HTTP_PID" 2>/dev/null || true
        unset POSIX_HTTP_PID
    fi
}
