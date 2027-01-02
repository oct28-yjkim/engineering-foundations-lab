# shellcheck shell=bash
# eBPF LAB 공통 함수. 매 터미널에서 한 번 실행합니다:
#   source observability/ebpf/labs/env.sh
#
# bt   : bpftrace 실행. bpftrace 0.19 미만(예: Amazon Linux 2023의 0.17, Ubuntu 22.04의 0.14)에서는
#        강의의 args.필드 문법을 옛 문법 args->필드 로 자동 변환합니다.
# bcc  : BCC 도구 실행. Ubuntu(execsnoop-bpfcc)와 Amazon Linux(/usr/share/bcc/tools/execsnoop)의
#        이름 차이를 숨깁니다. 예: bcc execsnoop -T
#        libbpf-tools(CO-RE 버전)가 설치돼 있으면 그쪽을 먼저 씁니다(컴파일 없이 바로 시작,
#        새 커널에서 BCC 파이썬 컴파일이 깨지는 문제를 피함). 없으면 BCC 파이썬 버전으로 실행합니다.
#        EBPF_TOOLS=bcc 로 두면 항상 BCC 파이썬 버전, EBPF_TOOLS=core 면 항상 libbpf-tools 버전.

EBPF_LAB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export EBPF_LAB_DIR

# sudo로 실행. EBPF_TIMEOUT(초)이 있으면 그 시간 뒤 Ctrl-C(SIGINT)를 보낸 것처럼 멈춥니다.
_run() {
  local rc
  if [ -n "${EBPF_TIMEOUT:-}" ]; then
    sudo timeout --preserve-status -s INT "$EBPF_TIMEOUT" "$@"; rc=$?
    [ "$rc" -eq 130 ] && rc=0   # SIGINT로 끝난 것은 정상 종료로 봄
    return "$rc"
  fi
  sudo "$@"
}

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
    _run bpftrace "$@"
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
  _run bpftrace "${out[@]}"
}

_has_kheaders() {
  [ -d "/lib/modules/$(uname -r)/build" ] || [ -d "/usr/src/kernels/$(uname -r)" ]
}

_core_tool() {  # libbpf-tools(CO-RE 버전): 커널 헤더 없이 BTF만으로 동작
  local name=$1
  if command -v "${name}-libbpf" >/dev/null 2>&1; then
    command -v "${name}-libbpf"         # Ubuntu 26.04+ libbpf-tools 0.35 이름 규칙
  elif [ -x "/usr/sbin/${name}" ] && [ ! -L "/usr/sbin/${name}" ] && dpkg -S "/usr/sbin/${name}" 2>/dev/null | grep -q libbpf-tools; then
    echo "/usr/sbin/${name}"            # Ubuntu 24.04 libbpf-tools 0.29 패키지
  elif command -v "bpf-${name}" >/dev/null 2>&1; then
    command -v "bpf-${name}"            # Fedora 계열 libbpf-tools 이름 규칙
  fi
}

bcc() {
  local name=$1 core; shift
  core=$(_core_tool "$name")
  if [ "${EBPF_TOOLS:-}" != "bcc" ] && [ -n "$core" ]; then
    _run "$core" "$@"                    # libbpf-tools (CO-RE)
    return
  fi
  if [ "${EBPF_TOOLS:-}" = "core" ]; then
    echo "libbpf-tools에 ${name}이 없습니다. EBPF_TOOLS를 비우면 BCC 파이썬 버전으로 실행합니다." >&2
    return 127
  fi
  if ! _has_kheaders; then
    echo "(커널 헤더가 없어 BCC 파이썬 버전이 실패할 수 있습니다. libbpf-tools 설치를 권장합니다.)" >&2
  fi
  if command -v "${name}-bpfcc" >/dev/null 2>&1; then
    _run "${name}-bpfcc" "$@"           # Ubuntu bpfcc-tools
  elif [ -x "/usr/share/bcc/tools/${name}" ]; then
    _run "/usr/share/bcc/tools/${name}" "$@"   # Amazon Linux bcc-tools
  else
    echo "BCC 도구를 찾지 못했습니다: ${name}. setup.sh를 먼저 실행하세요." >&2
    return 127
  fi
}

# 부하와 함께 N초 관측: with_load <load.sh 종류> <초> <명령...>
#   부하(load.sh)를 1초 뒤 같은 터미널에서 돌리고, 끝나면 도구를 Ctrl-C처럼 멈춥니다.
#   예: with_load files 5 bcc opensnoop -x
with_load() {
  local kind=$1 secs=$2 rc; shift 2
  ( sleep 1; bash "$EBPF_LAB_DIR/load.sh" "$kind" "$secs" >/dev/null 2>&1 ) &
  EBPF_TIMEOUT=$((secs + 3)) "$@"; rc=$?
  wait
  return "$rc"
}

# 문제 앱과 함께 N초 관측: with_scenario <scenarios.sh 이름> <초> <명령...>
with_scenario() {
  local name=$1 secs=$2 rc; shift 2
  bash "$EBPF_LAB_DIR/scenarios.sh" "$name" "$((secs + 3))" >/dev/null 2>&1 &
  sleep 1
  EBPF_TIMEOUT=$secs "$@"; rc=$?
  wait
  return "$rc"
}

lab_up() {        # 도구 설치 확인 + BPF 프로그램 로드 시험(설치는 sudo bash labs/setup.sh)
  command -v bpftrace >/dev/null || { echo "bpftrace 없음: sudo bash $EBPF_LAB_DIR/setup.sh" >&2; return 1; }
  [ -r /sys/kernel/btf/vmlinux ] || echo "주의: BTF 없음(/sys/kernel/btf/vmlinux)" >&2
  [ -d /sys/kernel/tracing/events/syscalls ] || [ -d /sys/kernel/debug/tracing/events/syscalls ] \
    || sudo mount -t tracefs tracefs /sys/kernel/tracing 2>/dev/null   # tracepoint 목록이 안 보이면 tracefs 마운트
  sudo timeout 20 bpftrace -e 'BEGIN { printf("ebpf-ok\n"); exit(); }' 2>&1 | grep -q ebpf-ok \
    || { echo "bpftrace 로드 실패: bash $EBPF_LAB_DIR/check.sh" >&2; return 1; }
  echo "bpftrace $(_bt_version) · 커널 $(uname -r) · BPF 로드 OK"
}
lab_check() {     # 부하를 주며 tracepoint 집계가 실제로 잡히는지. 통과 exit 0, 실패면 FAIL: 이유
  local out
  # bpftrace 부착에 수 초가 걸릴 수 있어(GitHub 러너, 앞 강의의 디스크 부하) 부하를 10초 줍니다.
  out=$(with_load files 10 bt -e 'tracepoint:syscalls:sys_enter_openat /comm == "cat"/ { @opens = count(); }' 2>&1)
  grep -Eq '^@opens: [1-9]' <<<"$out" || { echo "FAIL: cat의 openat을 세지 못함"; return 1; }
  echo "OK: $(grep -E '^@opens' <<<"$out")"
}
lab_down() {      # 남은 bpftrace·부하·문제 앱·Prometheus 스택 정리
  sudo pkill -INT -x bpftrace 2>/dev/null
  pkill -f "$EBPF_LAB_DIR/(load|scenarios).sh" 2>/dev/null
  docker compose -f "$EBPF_LAB_DIR/prometheus/compose.yaml" down -v >/dev/null 2>&1
  sleep 1
  echo "남은 bpftrace 프로세스: $(pgrep -xc bpftrace || true) · 부하 스크립트: $(pgrep -fc "$EBPF_LAB_DIR/(load|scenarios).sh" || true)"
}

echo "eBPF LAB 환경: bpftrace $(_bt_version || echo '미설치'), 도구 디렉터리 ${EBPF_LAB_DIR}"
if _bt_old_args; then
  echo "  bpftrace 0.19 미만입니다. bt 함수가 args. 문법을 args-> 로 바꿔 실행합니다."
fi
