# shellcheck shell=bash
# eBPF LAB 공통 함수. 매 터미널에서 한 번 실행합니다:
#   source observability/ebpf/labs/env.sh
#
# bt   : bpftrace 실행. bpftrace 0.19 미만(예: Amazon Linux 2023의 0.17, Ubuntu 22.04의 0.14)에서는
#        강의의 args.필드 문법을 옛 문법 args->필드 로 자동 변환합니다.
# bcc  : BCC 도구 실행. Ubuntu(execsnoop-bpfcc)와 Amazon Linux(/usr/share/bcc/tools/execsnoop)의
#        이름 차이를 숨깁니다. 예: bcc execsnoop -T
#        커널 헤더가 없고 libbpf-tools가 설치돼 있으면 CO-RE 버전으로 대신 실행합니다.
#        EBPF_TOOLS=core 로 두면 항상 libbpf-tools 버전을 사용합니다.

EBPF_LAB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export EBPF_LAB_DIR

_bt_version() {
  bpftrace --version 2>/dev/null | sed -E 's/^bpftrace v?([0-9]+\.[0-9]+).*/\1/'
}

_bt_old_args() {
  local v
  v=$(_bt_version)
  [ -n "$v" ] && [ "$(printf '%s\n%s\n' "$v" 0.19 | sort -V | head -1)" != "0.19" ]
}

bt() {
  if ! _bt_old_args; then
    sudo bpftrace "$@"
    return
  fi
  local out=() a tmp
  for a in "$@"; do
    if [[ "$a" == *.bt && -f "$a" ]]; then
      tmp=$(mktemp --suffix=.bt)
      sed 's/args\./args->/g' "$a" > "$tmp"
      out+=("$tmp")
    else
      out+=("${a//args./args->}")
    fi
  done
  sudo bpftrace "${out[@]}"
}

_has_kheaders() {
  [ -d "/lib/modules/$(uname -r)/build" ] || [ -d "/usr/src/kernels/$(uname -r)" ]
}

_core_tool() {  # libbpf-tools(CO-RE 버전): 커널 헤더 없이 BTF만으로 동작
  local name=$1
  if [ -x "/usr/sbin/${name}" ] && [ ! -L "/usr/sbin/${name}" ] && dpkg -S "/usr/sbin/${name}" 2>/dev/null | grep -q libbpf-tools; then
    echo "/usr/sbin/${name}"            # Ubuntu libbpf-tools 패키지
  elif command -v "bpf-${name}" >/dev/null 2>&1; then
    command -v "bpf-${name}"            # Fedora 계열 libbpf-tools 이름 규칙
  fi
}

bcc() {
  local name=$1 core; shift
  core=$(_core_tool "$name")
  if [ "${EBPF_TOOLS:-}" = "core" ] || { ! _has_kheaders && [ -n "$core" ]; }; then
    if [ -n "$core" ]; then
      [ "${EBPF_TOOLS:-}" = "core" ] || echo "(커널 헤더가 없어 libbpf-tools 버전으로 실행: ${core})" >&2
      sudo "$core" "$@"
      return
    fi
  fi
  if command -v "${name}-bpfcc" >/dev/null 2>&1; then
    sudo "${name}-bpfcc" "$@"           # Ubuntu bpfcc-tools
  elif [ -x "/usr/share/bcc/tools/${name}" ]; then
    sudo "/usr/share/bcc/tools/${name}" "$@"   # Amazon Linux bcc-tools
  else
    echo "BCC 도구를 찾지 못했습니다: ${name}. setup.sh를 먼저 실행하세요." >&2
    return 127
  fi
}

echo "eBPF LAB 환경: bpftrace $(_bt_version || echo '미설치'), 도구 디렉터리 ${EBPF_LAB_DIR}"
if _bt_old_args; then
  echo "  bpftrace 0.19 미만입니다. bt 함수가 args. 문법을 args-> 로 바꿔 실행합니다."
fi
