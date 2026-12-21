#!/usr/bin/env bash
# eBPF 실행 조건 점검. 사용법: bash observability/ebpf/labs/check.sh
set -u

ok()   { printf '  [OK]   %s\n' "$*"; }
warn() { printf '  [주의] %s\n' "$*"; }
fail() { printf '  [실패] %s\n' "$*"; }

KREL=$(uname -r)
echo "커널: ${KREL} ($(uname -m))"

# 1. 커널 버전: bpftrace·BCC·CO-RE 예제는 5.x 이상, 이 LAB 기준은 5.15 이상
major=${KREL%%.*}; rest=${KREL#*.}; minor=${rest%%.*}
if [ "$major" -gt 5 ] || { [ "$major" -eq 5 ] && [ "$minor" -ge 15 ]; }; then
  ok "커널 5.15 이상"
else
  warn "커널 5.15 미만: 일부 도구·문법이 다르게 동작할 수 있습니다"
fi

# 2. BTF: 커널 자료형 정보. 있으면 헤더 없이 bpftrace 구조체 접근·CO-RE 프로그램이 동작
if [ -r /sys/kernel/btf/vmlinux ]; then
  ok "BTF 있음 (/sys/kernel/btf/vmlinux)"
else
  warn "BTF 없음: 커널 헤더가 필요하고 ebpf_exporter 예제는 --btf.path가 필요합니다"
fi

# 3. 커널 설정
cfg=""
for f in "/boot/config-${KREL}" /proc/config.gz; do [ -r "$f" ] && cfg=$f && break; done
if [ -n "$cfg" ]; then
  for opt in CONFIG_BPF_SYSCALL CONFIG_BPF_JIT CONFIG_DEBUG_INFO_BTF CONFIG_KPROBES CONFIG_UPROBES; do
    if { [[ "$cfg" == *.gz ]] && zgrep -q "^${opt}=y" "$cfg"; } || { [[ "$cfg" != *.gz ]] && grep -q "^${opt}=y" "$cfg"; }; then
      ok "$opt=y"
    else
      warn "$opt 꺼짐 또는 확인 불가"
    fi
  done
else
  warn "커널 설정 파일을 찾지 못해 CONFIG_BPF_* 확인을 건너뜁니다"
fi

# 4. 커널 헤더 (BCC가 사용)
if [ -d "/lib/modules/${KREL}/build" ] || [ -d "/usr/src/kernels/${KREL}" ]; then
  ok "커널 헤더 있음"
else
  warn "커널 헤더 없음: BCC 도구가 컴파일 오류를 낼 수 있습니다"
fi

# 5. 도구
for t in bpftrace bpftool; do
  if command -v "$t" >/dev/null 2>&1; then ok "$t: $(command -v "$t")"; else warn "$t 없음"; fi
done
if command -v execsnoop-bpfcc >/dev/null 2>&1; then ok "BCC 도구: *-bpfcc (Ubuntu)"
elif [ -x /usr/share/bcc/tools/execsnoop ]; then ok "BCC 도구: /usr/share/bcc/tools (Amazon Linux)"
else warn "BCC 도구 없음"; fi

# 6. 권한·tracefs·보안 설정
if [ "$(id -u)" -eq 0 ] || sudo -n true 2>/dev/null; then ok "root/sudo 사용 가능"; else warn "sudo 비밀번호 입력이 필요합니다"; fi
if [ -d /sys/kernel/tracing/events ] || [ -d /sys/kernel/debug/tracing/events ]; then
  ok "tracefs 마운트됨 (tracepoint 목록 접근 가능)"
else
  warn "tracefs 미마운트: sudo mount -t tracefs tracefs /sys/kernel/tracing"
fi
if [ -r /sys/kernel/security/lockdown ]; then
  lock=$(grep -o '\[[a-z]*\]' /sys/kernel/security/lockdown | tr -d '[]')
  if [ "$lock" = "none" ]; then ok "lockdown: none"; else warn "lockdown: ${lock} (Secure Boot 등으로 일부 eBPF 기능 제한)"; fi
fi
unpriv=$(cat /proc/sys/kernel/unprivileged_bpf_disabled 2>/dev/null || echo "?")
echo "  [정보] kernel.unprivileged_bpf_disabled=${unpriv} (1·2면 일반 사용자 BPF 금지, sudo로 실행)"

# 7. 실제 로드 시험
if command -v bpftrace >/dev/null 2>&1; then
  if out=$(sudo timeout 20 bpftrace -e 'BEGIN { printf("ebpf-ok\n"); exit(); }' 2>&1) && grep -q ebpf-ok <<<"$out"; then
    ok "bpftrace로 BPF 프로그램 로드 성공"
  else
    fail "bpftrace 로드 실패:"; echo "$out" | sed 's/^/         /'
  fi
fi
